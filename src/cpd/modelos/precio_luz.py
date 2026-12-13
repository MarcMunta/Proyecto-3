"""Precio diario de la luz con aprendizaje automático: el mismo método, de mañana a dentro de un año.

Pregunta: ¿cuánto costará la electricidad (mercado spot, €/MWh) dentro de 1, 7, 30… 365 días? Se entrena **el mismo
método con los mismos datos** para cada plazo y se compara con la mejor regla sin entrenar (repetir el precio de hoy, el
del mismo día de la semana pasada o la media reciente). Así se ve hasta dónde llega: acierta mucho para mañana y no sirve
a un año.

Datos (tablas de `data/curated/tablas/`):
- `precios_diarios`: precio spot medio del día (€/MWh, REData/OMIE);
- `gas_diario`: precio del gas en MIBGAS (€/MWh), con un día de retraso;
- `clima_diario`: viento, radiación, temperatura y lluvia de las provincias peninsulares, resumidos en una serie por
  variable. El viento pesa por la generación eólica de cada comunidad, el sol por la solar, y la temperatura y la lluvia
  por la población (pesos anteriores a 2020, que no miran la validación);
- `generacion_nacional_detalle`: parte solar, eólica e hidráulica de la generación, con dos meses de retraso.

Origen de la previsión: el día `r`, con el precio de `r` conocido. Objetivo: el precio del día `r + h`.

**El tiempo del día que se prevé.** Hasta 7 días hay previsión meteorológica, pero el proyecto no guarda el archivo de
previsiones pasadas: se usa el tiempo **que hizo de verdad** ese día. Es una ventaja que en la práctica no es perfecta, así
que se publica también el acierto sin ese dato y con un tiempo equivocado a propósito (`FRACCION_ERROR_TIEMPO`).

Validación: precios desde 2022 hasta un año antes del último dato, reentrenando cada trimestre solo con el pasado. Prueba:
los últimos 365 días. El modelo se elige con la validación y debe superar a la mejor regla con significación
(Diebold-Mariano HLN, `cpd.modelos.significancia`).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from cpd.features.demanda import DefinicionFeature
from cpd.modelos import significancia as sig
from cpd.modelos.metricas import acierto_pct

SEMILLA: int = 42
INICIO_VALIDACION = pd.Timestamp("2022-01-01")
DIAS_PRUEBA: int = 365
HORIZONTES_CON_TIEMPO: tuple[int, ...] = (1, 2, 3, 4, 5, 6, 7)  # días con previsión meteorológica
HORIZONTES_LARGOS: tuple[int, ...] = (14, 30, 90, 180, 365)
HORIZONTES_GAS: tuple[int, ...] = (1, 7, 30, 90, 365)
DIAS_ENTRENAMIENTO: int = 1095  # hasta 7 días vista se entrena con los 3 últimos años; más lejos, con todo el pasado
FRACCION_ERROR_TIEMPO: float = 0.5  # prueba de resistencia: error del tiempo, en partes del cambio de un día a otro
PCT_CARGA_MOVIBLE: float = 10.0  # supuesto a calibrar: parte del consumo que puede esperar unos días

CANDIDATOS: tuple[str, ...] = ("ridge", "gradient_boosting", "extra_trees")
REGLAS: tuple[str, ...] = ("precio_hoy", "mismo_dia_semana", "media_7d", "media_28d")
COMUNIDADES_FUERA: tuple[str, ...] = ("04", "05", "18", "19")  # Baleares, Canarias, Ceuta y Melilla: otro sistema
FESTIVOS: frozenset[tuple[int, int]] = frozenset({(1, 1), (1, 6), (5, 1), (8, 15), (10, 12), (11, 1), (12, 6), (12, 8), (12, 25)})


@dataclass(frozen=True)
class Datos:
    """Series diarias alineadas con el precio (un valor por día, sin huecos de calendario)."""

    precio: pd.Series  # €/MWh
    gas: pd.Series  # €/MWh
    tiempo: pd.DataFrame  # viento (km/h), sol (kWh/m² y día), temp (°C), lluvia (mm)
    mezcla: pd.DataFrame  # parte de la generación (0-1): solar, eolica, hidraulica, hidraulica_reciente


# ---------------------------------------------------------------- datos


def _fechas(tabla: pd.DataFrame) -> pd.DataFrame:
    return tabla.assign(fecha=pd.to_datetime(tabla["fecha"])).sort_values("fecha")


def _codigo(serie: pd.Series) -> pd.Series:
    return serie.astype(str).str.zfill(2)


def _media_ponderada(clima: pd.DataFrame, columna: str, pesos: pd.Series) -> pd.Series:
    """Media diaria de `columna` entre provincias con `pesos` (índice: código de provincia)."""
    ancha = clima.pivot(index="fecha", columns="codigo_provincia", values=columna)
    p = pesos.reindex(ancha.columns).fillna(0.0)
    return (ancha * p).sum(axis=1, min_count=1) / float(p.sum())


def construir_datos(tablas: dict[str, pd.DataFrame]) -> Datos:
    """Series de precio, gas, tiempo y mezcla de generación a partir de las tablas curadas.

    Args:
        tablas: `precios_diarios`, `gas_diario`, `clima_diario`, `provincias`, `poblacion`, `ccaa_generacion_tecnologia` y
            `generacion_nacional_detalle`.
    """
    precio = _fechas(tablas["precios_diarios"]).set_index("fecha")["precio_spot_eur_mwh"].asfreq("D")
    dias = precio.index
    gas = _fechas(tablas["gas_diario"]).set_index("fecha")["gas_mibgas_es_eur_mwh"].reindex(dias).ffill()

    provincias = tablas["provincias"].assign(codigo_provincia=lambda d: _codigo(d["codigo_provincia"]), codigo_ccaa=lambda d: _codigo(d["codigo_ccaa"]))
    peninsula = provincias[~provincias["codigo_ccaa"].isin(COMUNIDADES_FUERA)]
    generacion = _fechas(tablas["ccaa_generacion_tecnologia"]).assign(codigo_ccaa=lambda d: _codigo(d["codigo_ccaa"]))
    previa = generacion[generacion["fecha"] < "2020-01-01"]

    def por_generacion(grupo: str) -> pd.Series:
        """Generación de la comunidad repartida a partes iguales entre sus provincias."""
        mwh = previa[previa["grupo"] == grupo].groupby("codigo_ccaa")["generacion_mwh"].sum()
        reparto = peninsula["codigo_ccaa"].map(mwh).fillna(0.0) / peninsula.groupby("codigo_ccaa")["codigo_provincia"].transform("size")
        return pd.Series(reparto.to_numpy(), index=peninsula["codigo_provincia"])

    poblacion = tablas["poblacion"].assign(codigo_provincia=lambda d: _codigo(d["codigo_provincia"]))
    habitantes = poblacion[poblacion["anio"] == 2019].set_index("codigo_provincia")["poblacion"].reindex(peninsula["codigo_provincia"])
    clima = _fechas(tablas["clima_diario"]).assign(codigo_provincia=lambda d: _codigo(d["codigo_provincia"]))
    tiempo = pd.DataFrame({
        "viento": _media_ponderada(clima, "viento_medio_kmh", por_generacion("eolica")),
        "sol": _media_ponderada(clima, "radiacion_solar_kwh_m2_dia", por_generacion("solar")),
        "temp": _media_ponderada(clima, "tmedia_c", habitantes),
        "lluvia": _media_ponderada(clima, "precipitacion_mm", habitantes),
    }).reindex(dias)

    nacional = _fechas(tablas["generacion_nacional_detalle"]).set_index("fecha")
    mezcla = pd.DataFrame({t: nacional[t].rolling(12).sum() / nacional["total"].rolling(12).sum() for t in ("solar", "eolica", "hidraulica")})
    mezcla["hidraulica_reciente"] = nacional["hidraulica"].rolling(2).sum() / nacional["total"].rolling(2).sum()
    mezcla.index = mezcla.index + pd.DateOffset(months=2)  # el mes m no se conoce hasta que está cerrado y publicado
    return Datos(precio, gas, tiempo, mezcla.reindex(dias, method="ffill"))


def _con_derivadas(tiempo: pd.DataFrame) -> pd.DataFrame:
    """Añade viento² (la potencia eólica crece más que el viento) y los grados de frío y de calor."""
    return tiempo.assign(viento2=tiempo["viento"] ** 2, frio=(15 - tiempo["temp"]).clip(lower=0), calor=(tiempo["temp"] - 22).clip(lower=0))


def tiempo_con_error(tiempo: pd.DataFrame, horizonte: int, fraccion: float) -> pd.DataFrame:
    """Tiempo del día `r + horizonte` visto desde `r`, con un error a propósito.

    El error de cada día es `fraccion` × lo que cambió el tiempo entre otros dos días separados `horizonte` días, elegidos
    al azar: con 1 se falla tanto como suponiendo que hará el mismo tiempo que hoy; con 0 se acierta siempre.
    """
    futuro = tiempo.shift(-horizonte)
    cambio = (futuro - tiempo).dropna()
    sorteo = np.random.default_rng(SEMILLA).integers(0, len(cambio), len(tiempo))
    ruidoso = futuro + fraccion * cambio.to_numpy()[sorteo]
    return ruidoso.assign(**{c: ruidoso[c].clip(lower=0) for c in ("viento", "sol", "lluvia")})


def variables(datos: Datos, horizonte: int, con_tiempo: bool, con_gas: bool = True, tiempo_objetivo: pd.DataFrame | None = None) -> pd.DataFrame:
    """Variables de cada origen `r` para prever el precio de `r + horizonte`; todas se conocen en `r`.

    Args:
        datos: series diarias.
        horizonte: días entre el origen y el día que se prevé.
        con_tiempo: añade el tiempo del día que se prevé.
        con_gas: añade el precio del gas (de ayer y sus medias).
        tiempo_objetivo: tiempo del día previsto (por defecto, el que hizo de verdad).
    """
    p, dias = datos.precio, datos.precio.index
    objetivo = dias + pd.Timedelta(days=horizonte)
    x: dict[str, Any] = {f"precio_{k}": p.shift(k) for k in (0, 1, 2, 6, 7, 13)}
    x |= {f"precio_media_{n}": p.rolling(n).mean() for n in (7, 28, 91, 365)}
    x |= {"precio_desviacion_7": p.rolling(7).std(), "precio_minimo_7": p.rolling(7).min(),
          "precio_mismo_dia": p.shift((7 - horizonte % 7) % 7)}
    nivel = x["precio_media_28"]
    if con_gas:
        gas_ayer = datos.gas.shift(1)
        x |= {"gas": gas_ayer, "gas_media_7": gas_ayer.rolling(7).mean(), "gas_media_28": gas_ayer.rolling(28).mean()}
        x["precio_entre_gas"] = nivel / x["gas_media_28"]
    hoy = _con_derivadas(datos.tiempo)
    ayer = hoy.shift(1)
    semana = ayer.rolling(7).mean()
    for c in hoy:
        x[f"ayer_{c}"], x[f"semana_{c}"] = ayer[c], semana[c]
    if con_tiempo:
        futuro = _con_derivadas(datos.tiempo.shift(-horizonte) if tiempo_objetivo is None else tiempo_objetivo)
        for c in hoy:
            x[f"dia_{c}"], x[f"dia_semana_{c}"] = futuro[c], futuro[c] - semana[c]
            x[f"hoy_{c}"], x[f"cambio_{c}"] = hoy[c], futuro[c] - hoy[c]
        x["solar_esperada"] = futuro["sol"] * datos.mezcla["solar"]
        x["eolica_esperada"] = futuro["viento"] * datos.mezcla["eolica"]
        x["cambio_solar"] = x["cambio_sol"] * datos.mezcla["solar"]
        x["cambio_sol_nivel"], x["cambio_viento_nivel"] = x["cambio_sol"] * nivel, x["cambio_viento"] * nivel
    for c in datos.mezcla:
        x[f"parte_{c}"] = datos.mezcla[c]

    def marca(condicion: Any) -> pd.Series:
        return pd.Series(np.asarray(condicion, dtype=float), dias)

    for nombre, condicion in (("lunes", objetivo.day_of_week == 0), ("sabado", objetivo.day_of_week == 5), ("domingo", objetivo.day_of_week == 6),
                              ("finde", objetivo.day_of_week >= 5), ("hoy_finde", dias.day_of_week >= 5), ("hoy_domingo", dias.day_of_week == 6)):
        x[nombre] = marca(condicion)
        if nombre != "sabado":
            x[f"{nombre}_nivel"] = x[nombre] * nivel  # el fin de semana baja más cuando la luz está cara
    x["dia_de_la_semana"] = marca(objetivo.day_of_week)
    x["festivo"] = marca([(d.month, d.day) in FESTIVOS for d in objetivo])
    angulo = 2 * np.pi * objetivo.day_of_year / 365.25
    x["anio_seno"], x["anio_coseno"] = marca(np.sin(angulo)), marca(np.cos(angulo))
    return pd.DataFrame(x)


def diccionario_variables() -> list[DefinicionFeature]:
    """Definición de las variables por grupos (R-3): `*` agrupa las que se calculan igual."""
    ree, nasa = "REData (precio spot OMIE)", "NASA POWER (MERRA-2), media peninsular ponderada"
    nulo = "Ninguno: se conoce el día del origen"
    tramposo = "Vigilado: es el tiempo que hizo de verdad, no el previsto; se publica también el acierto sin él y con errores"
    return [
        DefinicionFeature("precio_*", "precio del día del origen y de 1, 2, 6, 7 y 13 días antes; medias de 7, 28, 91 y 365 días; desviación y mínimo de 7 días", "0-365 días", ree, nulo),
        DefinicionFeature("gas, gas_media_*, precio_entre_gas", "precio del gas de ayer, medias de 7 y 28 días, y precio de la luz ÷ precio del gas", "1-28 días", "MIBGAS", nulo),
        DefinicionFeature("ayer_*, semana_*", "viento, sol, temperatura, lluvia, viento², grados de frío y de calor de ayer y de la última semana", "1-7 días", nasa, nulo),
        DefinicionFeature("dia_*, cambio_*, dia_semana_*", "lo mismo en el día que se prevé, y su cambio frente a hoy y a la última semana (hasta 7 días vista)", "día previsto", nasa, tramposo),
        DefinicionFeature("solar_esperada, eolica_esperada, cambio_solar", "sol o viento del día previsto × parte solar o eólica de la generación", "día previsto", "NASA POWER y REData", tramposo),
        DefinicionFeature("parte_*", "parte solar, eólica e hidráulica de la generación de 12 meses (y de 2 meses la hidráulica)", "2-14 meses", "REData", "Ninguno: se retrasa dos meses, hasta que está publicada"),
        DefinicionFeature("lunes, sabado, domingo, finde, festivo, anio_*", "calendario del día previsto, y su producto con el nivel de precio de 28 días", "día previsto", "Calendario", "Ninguno"),
    ]


# ---------------------------------------------------------------- modelos


def _modelo(nombre: str) -> Any:
    """Candidato sin entrenar. El gradient boosting minimiza el error absoluto, la misma medida que el acierto."""
    if nombre == "ridge":
        return make_pipeline(StandardScaler(), Ridge(50))
    if nombre == "gradient_boosting":
        return HistGradientBoostingRegressor(loss="absolute_error", max_iter=250, learning_rate=0.05, max_leaf_nodes=15, min_samples_leaf=30,
                                             l2_regularization=1.0, random_state=SEMILLA)
    if nombre == "extra_trees":
        return ExtraTreesRegressor(250, min_samples_leaf=4, max_features=0.5, n_jobs=-1, random_state=SEMILLA)
    raise ValueError(f"candidato desconocido: {nombre}")


def _pliegues(dias: pd.DatetimeIndex, horizonte: int) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """Trimestres de días previstos desde `INICIO_VALIDACION`, pasados a orígenes (el día previsto menos `horizonte`)."""
    cortes = [*pd.date_range(INICIO_VALIDACION, dias[-1], freq="QS"), dias[-1] + pd.Timedelta(days=1)]
    salto = pd.Timedelta(days=horizonte)
    return [(a - salto, b - salto) for a, b in zip(cortes, cortes[1:]) if b > a]


def _validar(serie: pd.Series, x: pd.DataFrame, base: pd.Series, horizonte: int, modelos: tuple[str, ...], reglas: dict[str, pd.Series],
             ventana: int | None, x_prueba: pd.DataFrame | None = None) -> pd.DataFrame:
    """Validación hacia delante: reentrena en cada trimestre solo con días ya conocidos y prevé el trimestre.

    El modelo aprende la diferencia con `base` (el nivel reciente), no el precio: así no confunde subidas generales con
    el efecto del tiempo o del calendario.

    Returns:
        Índice: origen. Columnas: `fecha` (día previsto), `real`, una por regla y una por modelo (y `combinacion`).
    """
    dias = serie.index
    real = serie.shift(-horizonte)
    fecha = pd.Series(dias + pd.Timedelta(days=horizonte), dias)
    x_prueba = x if x_prueba is None else x_prueba
    entrenables = x.notna().all(axis=1) & real.notna() & base.notna()
    evaluables = x_prueba.notna().all(axis=1) & real.notna() & base.notna()
    trozos = []
    for desde, hasta in _pliegues(dias, horizonte):
        pasado = entrenables & (fecha < desde)
        if ventana:
            pasado &= dias >= desde - pd.Timedelta(days=ventana)
        filas = evaluables & (dias >= desde) & (dias < hasta)
        if not filas.any() or pasado.sum() < 200:
            continue
        trozo = pd.DataFrame({"fecha": fecha[filas], "real": real[filas], **{k: v[filas] for k, v in reglas.items()}})
        for m in modelos:
            ajuste = _modelo(m).fit(x[pasado], (real - base)[pasado])
            trozo[m] = np.clip(ajuste.predict(x_prueba[filas]) + base[filas], 0, None)
        trozos.append(trozo)
    tabla = pd.concat(trozos)
    if len(modelos) > 1:
        tabla["combinacion"] = tabla[list(modelos)].mean(axis=1)
    return tabla


def prever_precio(datos: Datos, horizonte: int, con_tiempo: bool, modelos: tuple[str, ...] = CANDIDATOS, con_gas: bool = True,
                  error_tiempo: float = 0.0) -> pd.DataFrame:
    """Previsiones hacia delante del precio a `horizonte` días: candidatos y reglas sin entrenar (ver `_validar`)."""
    x = variables(datos, horizonte, con_tiempo, con_gas)
    x_prueba = None
    if con_tiempo and error_tiempo > 0:  # se entrena con el tiempo real y se prueba con el equivocado
        x_prueba = variables(datos, horizonte, True, con_gas, tiempo_con_error(datos.tiempo, horizonte, error_tiempo))
    corto = horizonte <= max(HORIZONTES_CON_TIEMPO)
    reglas = {"precio_hoy": x["precio_0"], "mismo_dia_semana": x["precio_mismo_dia"], "media_7d": x["precio_media_7"], "media_28d": x["precio_media_28"]}
    base = x["precio_media_7"] if horizonte <= 60 else x["precio_media_28"]
    return _validar(datos.precio, x, base, horizonte, modelos, reglas, DIAS_ENTRENAMIENTO if corto else None, x_prueba)


def prever_gas(datos: Datos, horizonte: int) -> pd.DataFrame:
    """Previsiones hacia delante del precio del gas con su historia, la temperatura y la época del año."""
    g, dias = datos.gas, datos.gas.index
    angulo = 2 * np.pi * (dias.day_of_year + horizonte) / 365.25
    x = pd.DataFrame({**{f"gas_{k}": g.shift(k) for k in (0, 1, 2, 6)}, **{f"gas_media_{n}": g.rolling(n).mean() for n in (7, 28, 91)},
                      "temp": datos.tiempo["temp"].shift(1).rolling(7).mean(), "anio_seno": np.sin(angulo), "anio_coseno": np.cos(angulo)}, index=dias)
    return _validar(g, x, g, horizonte, ("ridge", "gradient_boosting"), {"precio_hoy": g, "media_28d": x["gas_media_28"]}, None)


# ---------------------------------------------------------------- evaluación


def metricas(previsiones: pd.DataFrame, inicio_prueba: pd.Timestamp) -> pd.DataFrame:
    """Acierto (100 − WAPE, %) y error medio (€/MWh) de cada columna prevista en validación y en prueba."""
    columnas = [c for c in previsiones if c not in ("fecha", "real")]
    filas = []
    for particion, d in (("validacion", previsiones[previsiones["fecha"] < inicio_prueba]), ("test", previsiones[previsiones["fecha"] >= inicio_prueba])):
        filas += [{"modelo": c, "particion": particion, "dias": len(d), "acierto_pct": acierto_pct(d["real"], d[c]),
                   "mae_eur_mwh": float((d["real"] - d[c]).abs().mean())} for c in columnas]
    return pd.DataFrame(filas)


def _acierto(previsiones: pd.DataFrame, modelo: str, inicio_prueba: pd.Timestamp) -> dict[str, float]:
    """Acierto de una sola columna: {validacion, test}."""
    m = metricas(previsiones[["fecha", "real", modelo]], inicio_prueba)
    return {f.particion: float(f.acierto_pct) for f in m.itertuples()}


def elegir(previsiones: pd.DataFrame, horizonte: int, inicio_prueba: pd.Timestamp, reglas: tuple[str, ...] = REGLAS) -> dict[str, Any]:
    """Mejor modelo y mejor regla de la validación, y si el modelo gana con significación (Diebold-Mariano)."""
    m = metricas(previsiones, inicio_prueba)
    tabla = m.set_index(["modelo", "particion"])
    v = tabla["acierto_pct"].xs("validacion", level="particion")
    modelo, regla = str(v.drop(list(reglas)).idxmax()), str(v[list(reglas)].idxmax())
    largo = previsiones.rename_axis("origen").reset_index().melt(["origen", "fecha", "real"], [modelo, regla], "modelo", "prevision")
    largo["particion"] = np.where(largo["fecha"] < inicio_prueba, "validacion", "test")
    contraste = sig.contraste_backtesting(largo, modelo, horizonte=horizonte, referencia=regla)
    if contraste:
        contraste |= {"candidato": modelo, "usa_referencia": not contraste["significativo"]}
    return {
        "modelo": modelo, "regla": regla, "metricas": m, "contraste": contraste,
        **{f"acierto_{p}": float(tabla.at[(modelo, p), "acierto_pct"]) for p in ("validacion", "test")},
        **{f"regla_{p}": float(tabla.at[(regla, p), "acierto_pct"]) for p in ("validacion", "test")},
        **{f"error_{p}": float(tabla.at[(modelo, p), "mae_eur_mwh"]) for p in ("validacion", "test")},
    }


def ahorro_mover_carga(precio: pd.Series, estrategias: dict[str, dict[int, pd.Series]], inicio_prueba: pd.Timestamp) -> pd.DataFrame:
    """Cuánto se ahorra por cada MWh que se pasa de los 2 días más caros a los 2 más baratos de la semana siguiente.

    Cada domingo se ordenan los 7 días siguientes con la previsión de cada estrategia y el ahorro se calcula con los
    precios reales de esos días.

    Args:
        precio: precio real por día (€/MWh).
        estrategias: nombre → {días vista: previsión por origen}.
        inicio_prueba: primer día de la partición de prueba.

    Returns:
        Una fila por semana: `particion`, `perfecto` (con los precios ya sabidos), `fin_de_semana` (siempre de miércoles y
        jueves a sábado y domingo), `semana_pasada` (el orden de la semana anterior) y una columna por estrategia, en
        €/MWh movido.
    """
    filas = []
    for domingo in precio.index[(precio.index.day_of_week == 6) & (precio.index >= INICIO_VALIDACION)]:
        dias = [domingo + pd.Timedelta(days=h) for h in range(1, 8)]
        real = precio.reindex(dias).to_numpy(dtype=float)
        orden = {"perfecto": real, "fin_de_semana": np.array([5, 5, 5, 5, 4, 0, 0], dtype=float),
                 "semana_pasada": precio.reindex([d - pd.Timedelta(days=7) for d in dias]).to_numpy(dtype=float)}
        orden |= {k: np.array([v[h].get(domingo, np.nan) for h in range(1, 8)], dtype=float) for k, v in estrategias.items()}
        if any(np.isnan(o).any() for o in orden.values()):
            continue
        fila: dict[str, Any] = {"semana": dias[0], "particion": "validacion" if dias[-1] < inicio_prueba else "test"}
        for nombre, prevision in orden.items():
            puesto = np.argsort(prevision, kind="stable")
            fila[nombre] = float(real[puesto[-2:]].mean() - real[puesto[:2]].mean())
        filas.append(fila)
    return pd.DataFrame(filas)


def _resumen_ahorro(semanas: pd.DataFrame, consumo_diario_mwh: float) -> dict[str, Any]:
    """Medias del ahorro por estrategia (€/MWh movido) y un ejemplo con el CPD de referencia (€/año)."""
    nombres = [c for c in semanas if c not in ("semana", "particion")]
    media = semanas.groupby("particion")[nombres].mean()
    filas = [{"id": n, **{p: float(media.at[p, n]) for p in ("validacion", "test")},
              **{f"pct_posible_{p}": float(100 * media.at[p, n] / media.at[p, "perfecto"]) for p in ("validacion", "test")}} for n in nombres]
    v = semanas[semanas["particion"] == "validacion"]
    movido = consumo_diario_mwh * PCT_CARGA_MOVIBLE / 100 * 2 * 52
    return {
        "semanas_validacion": int(len(v)), "semanas_test": int(len(semanas) - len(v)), "filas": filas,
        "p_valor_fin_de_semana": float(stats.ttest_rel(v["modelo"], v["fin_de_semana"], alternative="greater").pvalue),
        "ejemplo": {"pct_movible": PCT_CARGA_MOVIBLE, "consumo_diario_mwh": consumo_diario_mwh, "mwh_anio": movido,
                    "eur_anio": movido * float(media.at["validacion", "modelo"]),
                    "eur_anio_con_error": movido * float(media.at["validacion", "modelo_con_error"])},
    }


def ejecutar(datos: Datos, consumo_diario_mwh: float, avisar: Callable[[str], None] = lambda texto: None) -> dict[str, Any]:
    """Entrena y examina el precio de la luz a todos los plazos, el del gas, y mide para qué sirve.

    Args:
        datos: salida de `construir_datos`.
        consumo_diario_mwh: consumo del CPD de referencia (MWh al día), para el ejemplo de mover carga.
        avisar: función que recibe una línea de progreso.

    Returns:
        `resumen` (lo que se publica en `precio_luz.json`), `metricas` (por plazo y candidato), `previsiones` (a 1 y a 365
        días), `contrastes` (por plazo) y `semanas` (ahorro semana a semana).
    """
    fin = datos.precio.dropna().index[-1]
    inicio_prueba = fin - pd.Timedelta(days=DIAS_PRUEBA - 1)
    horizontes, tablas = [], []
    guardadas: dict[int, pd.DataFrame] = {}
    contrastes: dict[int, dict[str, Any] | None] = {}
    estrategias: dict[str, dict[int, pd.Series]] = {"modelo": {}, "modelo_con_error": {}, "modelo_sin_tiempo": {}}
    necesarios = lambda modelo: (modelo,) if modelo in CANDIDATOS else CANDIDATOS  # noqa: E731  (la combinación los pide todos)
    for h in (*HORIZONTES_CON_TIEMPO, *HORIZONTES_LARGOS):
        con_tiempo = h in HORIZONTES_CON_TIEMPO
        previsiones = prever_precio(datos, h, con_tiempo)
        r = elegir(previsiones, h, inicio_prueba)
        modelo = r["modelo"]
        fila = {"dias": h, "con_tiempo": con_tiempo, **{k: v for k, v in r.items() if k != "metricas"}}
        if con_tiempo:
            ciego = prever_precio(datos, h, False, necesarios(modelo))
            equivocado = prever_precio(datos, h, True, necesarios(modelo), error_tiempo=FRACCION_ERROR_TIEMPO)
            for nombre, tabla in (("sin_tiempo", ciego), ("con_error", equivocado)):
                fila |= {f"{nombre}_{p}": v for p, v in _acierto(tabla, modelo, inicio_prueba).items()}
            for nombre, tabla in (("modelo", previsiones), ("modelo_con_error", equivocado), ("modelo_sin_tiempo", ciego)):
                estrategias[nombre][h] = tabla[modelo]
        horizontes.append(fila)
        contrastes[h] = r["contraste"]
        tablas.append(r["metricas"].assign(horizonte_dias=h))
        if h in (1, 365):
            guardadas[h] = previsiones.assign(elegido=previsiones[modelo])
        avisar(f"luz a {h} días: {modelo} {r['acierto_validacion']:.1f} / {r['acierto_test']:.1f} % · {r['regla']} {r['regla_validacion']:.1f} / {r['regla_test']:.1f} %")

    manana = horizontes[0]["modelo"]
    sin_gas = _acierto(prever_precio(datos, 1, True, necesarios(manana), con_gas=False), manana, inicio_prueba)

    gas = []
    for h in HORIZONTES_GAS:
        r = elegir(prever_gas(datos, h), h, inicio_prueba, ("precio_hoy", "media_28d"))
        gas.append({"dias": h, **{k: v for k, v in r.items() if k != "metricas"}})
        avisar(f"gas a {h} días: {r['modelo']} {r['acierto_validacion']:.1f} / {r['acierto_test']:.1f} % · {r['regla']} {r['regla_validacion']:.1f} / {r['regla_test']:.1f} %")

    semanas = ahorro_mover_carga(datos.precio, estrategias, inicio_prueba)
    dia, anio = guardadas[1].set_index("fecha"), guardadas[365].set_index("fecha")
    comun = dia.index.intersection(anio.index)[-90:]
    texto = lambda t: pd.Timestamp(t).strftime("%Y-%m-%d")  # noqa: E731
    resumen = {
        "unidad": "€/MWh",
        "datos": {"desde": texto(datos.precio.index[0]), "hasta": texto(fin), "dias": int(datos.precio.notna().sum()),
                  "variables": int(variables(datos, 1, True).shape[1])},
        "periodos": {"validacion": [texto(INICIO_VALIDACION), texto(inicio_prueba - pd.Timedelta(days=1))], "test": [texto(inicio_prueba), texto(fin)]},
        "horizontes": horizontes, "sin_gas": sin_gas, "fraccion_error_tiempo": FRACCION_ERROR_TIEMPO, "gas": gas,
        "ahorro": _resumen_ahorro(semanas, consumo_diario_mwh),
        "serie": [{"fecha": texto(f), "real": float(dia.at[f, "real"]), "dia": float(dia.at[f, "elegido"]), "anio": float(anio.at[f, "elegido"])} for f in comun],
    }
    return {"resumen": resumen, "metricas": pd.concat(tablas, ignore_index=True), "previsiones": guardadas, "contrastes": contrastes, "semanas": semanas}
