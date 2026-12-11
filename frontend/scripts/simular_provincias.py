"""Simulación determinista de un CPD en las 52 provincias con datos reales y el modelo del proyecto.

No entrena nada: pasa los indicadores reales de cada provincia (data/curated/provincias_actual y el panel
mensual panel_provincia_mes) por las mismas funciones que la app de Streamlit (cpd.scoring.evaluar y
cpd.simulator) y escribe frontend/public/data/provincias_simuladas.json para el mapa.

Entradas a escala provincial (últimos 12 meses del panel, salvo indicación):
  temperatura media → PUE (pue_estimado) y riesgo de calor · humedad · días ≥ 35 °C · horas de free cooling
  precio spot medio de 12 meses (nacional) → coste de la energía, OPEX, VAN, ROI y payback
  estrés hídrico WRI (comunidad) → filtro de agua (M6) · reservas de embalses del ámbito → aviso
  distancia al IXP más cercano → latencia (M3) · capacidad de acceso disponible (comunidad) → M1
  subestaciones 220/400 kV → tensión disponible · población y paro → mercado y talento
  demanda eléctrica anual de la comunidad → impacto local
Lo que solo existe por parcela (zona inundable, Red Natura de la parcela, distancia a subestación, sismicidad
en g, precio y superficie de suelo, fibra, carreteras, aeropuertos) no se evalúa a escala provincial.

Clase financiera (4 clases): VAN ≤ 0 → no_rentable; el resto, por tercios de su VAN (alta, media, baja).
Es independiente del estado de viabilidad: un filtro técnico pendiente o un KO no cambia el VAN simulado.

Uso: .venv\\Scripts\\python.exe frontend\\scripts\\simular_provincias.py   (o npm run data)
"""

from __future__ import annotations

import copy
import json
import math
import sys
from dataclasses import fields, replace
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "src"))  # usa el código de este checkout

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from cpd.config import cargar_settings  # noqa: E402
from cpd.scoring import INDICADORES_POR_BLOQUE, evaluar, normalizar_min_max, pesos_normalizados  # noqa: E402
from cpd.simulator import CPDParams, dimensionado, latencia_rtt_ms, pue_estimado  # noqa: E402
from cpd.modelos import significancia  # noqa: E402
from cpd import fases as cpd_fases  # noqa: E402

CURADO = RAIZ / "data" / "curated"
SALIDA = RAIZ / "frontend" / "public" / "data" / "provincias_simuladas.json"
META = RAIZ / "frontend" / "src" / "data" / "provincias.json"

CLASES = ("alta", "media", "baja", "no_rentable")

# Entradas del modelo que solo existen para una parcela o municipio concreto.
NO_PROVINCIALES = [
    "zona inundable",
    "parcela dentro de Red Natura 2000",
    "distancia a la subestación",
    "peligrosidad sísmica (g)",
    "precio y superficie de suelo industrial",
    "cobertura de fibra, autopista y aeropuerto",
]

# Entradas provinciales que pueden faltar en alguna provincia (se dicen en la ficha).
NOMBRE_ENTRADA = {
    "temp_media_c": "temperatura media",
    "estres_hidrico_idx": "estrés hídrico",
    "dist_ixp_km": "distancia al punto de intercambio (IXP)",
    "capacidad_acceso_mw": "capacidad de acceso a la red",
    "tension_subestacion_kv": "subestaciones de 220/400 kV",
    "consumo_electrico_municipal_mwh": "demanda eléctrica de la comunidad",
    "poblacion": "población",
    "tasa_paro": "paro registrado",
    "reserva_hidrica_pct": "reservas de los embalses",
    "horas_free_cooling_anual": "horas de free cooling",
}


# Provincias con grandes campus anunciados y fuente pública (contraste de hiperescala y campus de IA).
PROYECTOS_ANUNCIADOS = {
    "50": "AWS (El Burgo de Ebro, Villanueva de Gállego), Blackstone/QTS en Calatorao (7.500 M€), Microsoft",
    "22": "AWS (Huesca)",
    "06": "Nostrum Evergreen (1.900 M€)",
    # Castilla-La Mancha y el corredor de Guadalajara (prensa y administraciones, 2024-2026):
    "45": "Meta en Talavera de la Reina (~1.000 M€, 125 ha, PSI aprobado en 2024), EdgeMode y Bloom en Mora (300 MW, "
          "3.000 M€) y Box2bit de Capital Energy (con Guadalajara, 3.000 M€)",
    "19": "Nostrum GUA1 en El Ruiseñor (29 MW de TI, >1.000 M€) y Box2bit de Capital Energy (con Toledo)",
    "13": "Solaria en Puertollano (40 MW, hasta 200 MW, >150 M€)",
}

# Modelos que cada tipo de CPD tiene en cuenta (claves de tipos_cpd.tipos.<tipo>.modelos en settings.yaml).
NOMBRE_MODELO = {
    "precio_luz": "Precio de la luz a 1 año",
    "demanda": "Demanda eléctrica por comunidad",
    "prob_cpd": "Probabilidad de que la provincia tenga CPD",
    "temperatura": "Temperatura (PUE y free cooling)",
    "reservas": "Reservas de agua de los embalses",
    "renovables": "Generación renovable por comunidad",
    "gas": "Precio del gas (entrada del precio de la luz)",
    "red": "Capacidad de red y escenarios de demanda",
}
# Nombre de cada indicador del score (cpd.scoring.INDICADORES_POR_BLOQUE) para explicarlo en la web.
NOMBRE_INDICADOR = {
    "capacidad_acceso_mw": "Capacidad de acceso a la red (MW)",
    "dist_subestacion_km": "Distancia a la subestación (km)",
    "tension_subestacion_kv": "Tensión de la subestación (kV)",
    "cobertura_renovable_pct": "Renovable generada frente a la demanda (%)",
    "estres_hidrico_idx": "Estrés hídrico (0-1)",
    "pue_aplicado": "PUE según el clima",
    "humedad_media_pct": "Humedad media (%)",
    "latencia_rtt_ms": "Latencia al punto de intercambio (ms)",
    "cobertura_fibra_pct": "Cobertura de fibra (%)",
    "latencia_hubs_rtt_ms": "Latencia a Madrid y Barcelona (ms)",
    "peligrosidad_sismica_g": "Aceleración sísmica (g)",
    "temp_max_hist_c": "Temperatura máxima histórica (°C)",
    "dias_calor_extremo": "Días de calor extremo",
    "precio_suelo_eur_m2": "Precio del suelo industrial (€/m²)",
    "precio_suelo_urbano_eur_m2": "Precio del suelo urbano (€/m²)",
    "suelo_industrial_ha": "Suelo industrial disponible (ha)",
    "dist_autopista_km": "Distancia a la autopista (km)",
    "opex_eur": "Coste anual (OPEX)",
    "capex_total_eur": "Inversión total (CAPEX)",
    "poblacion": "Población",
    "tasa_paro": "Paro registrado",
    "pct_estudios_superiores": "Población con estudios superiores (%)",
    "dist_aeropuerto_km": "Distancia al aeropuerto (km)",
    "cpd_existentes": "Centros de datos que ya existen",
    "capacidad_demanda_otorgada_mw": "Red otorgada a nuevos grandes consumos (MW)",
    "impacto_local_pct": "Peso del CPD en el consumo local (%)",
    "co2_t": "Emisiones anuales (t CO₂)",
}
# Desglose anual del cálculo financiero (salidas de cpd.scoring.simular_municipio, en € o MWh).
FINANZAS = ("ingresos_alquiler_eur", "ingresos_energia_eur", "opex_energia_eur", "opex_agua_eur", "opex_personal_eur",
            "opex_mantenimiento_eur", "opex_impuestos_eur", "flujo_caja_anual_eur", "consumo_mwh", "coste_suelo_eur")
MANO_OBRA = ("paro_construccion", "paro_industria", "paro_servicios", "poblacion_15_mas", "estudios_superiores_15_mas",
             "pct_estudios_superiores_15_mas", "paro_desde", "paro_hasta", "anio_estudios")


def mano_obra(curado: Path = CURADO) -> pd.DataFrame:
    """Tabla data/curated/tablas/mano_obra.csv (cpd.fuentes.mano_obra) indexada por provincia; vacía si no existe."""
    ruta = curado / "tablas" / "mano_obra.csv"
    if not ruta.exists():
        return pd.DataFrame(columns=list(MANO_OBRA)).rename_axis("codigo_provincia")
    tabla = pd.read_csv(ruta, dtype={"codigo_provincia": str})
    tabla["codigo_provincia"] = tabla["codigo_provincia"].str.zfill(2)
    return tabla.set_index("codigo_provincia")


def tipos_cpd(settings: dict[str, Any]) -> tuple[str | None, dict[str, dict[str, Any]]]:
    """Tipos de CPD configurados (escala): (tipo por defecto, {id: ficha}). Sin sección, (None, {})."""
    bloque = settings.get("tipos_cpd") or {}
    return bloque.get("por_defecto"), dict(bloque.get("tipos") or {})


def _leer(nombre: str, curado: Path) -> pd.DataFrame:
    parquet, csv = curado / f"{nombre}.parquet", curado / f"{nombre}.csv"
    if parquet.exists():
        df = pd.read_parquet(parquet)
    elif csv.exists():
        df = pd.read_csv(csv, dtype={"codigo_provincia": str})
    else:
        raise FileNotFoundError(f"No encuentro {parquet} ni {csv}: ejecuta antes la actualización de datos")
    df["codigo_provincia"] = df["codigo_provincia"].astype(str).str.zfill(2)
    return df


def _num(v: Any) -> float | None:
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def _redondeo(v: Any, d: int = 6) -> float | None:
    x = _num(v)
    return None if x is None else round(x, d)


def cobertura_renovable(curado: Path = CURADO, clave: str = "cobertura_prevista_pct") -> dict[str, float]:
    """Cobertura renovable por comunidad (%, generación renovable / demanda), de `python -m cpd.modelos`.

    Args:
        curado: carpeta de datos curados.
        clave: «cobertura_prevista_pct» (próximos 12 meses, la que usa el mapa) o «cobertura_actual_pct» (últimos 12
            meses reales, para medir cuánto cambia el mapa por usar la previsión).

    Returns:
        Código de comunidad → cobertura (%). Sin el fichero, vacío: el indicador queda sin dato (no se inventa).
    """
    ruta = curado / "modelos" / "previsiones_1_anio.json"
    if not ruta.exists():
        return {}
    ccaa = json.loads(ruta.read_text(encoding="utf-8")).get("cobertura_renovable", {}).get("ccaa", {})
    return {codigo: c[clave] for codigo, c in ccaa.items() if c.get(clave) is not None}


def dimension_tipo(ficha: dict[str, Any], settings: dict[str, Any]) -> dict[str, Any]:
    """Densidad por rack, racks y superficie de sala de un tipo de CPD (D1, D3); vacío si falta la densidad."""
    densidad = _num(ficha.get("densidad_kw_rack"))
    m2 = _num((settings.get("tipos_cpd") or {}).get("m2_sala_por_rack"))
    potencia = _num(ficha.get("potencia_ti_mw"))
    if not densidad or not m2 or not potencia:
        return {}
    d = dimensionado(potencia, densidad, m2)
    return {"densidad_kw_rack": densidad, "m2_sala_por_rack": m2, "racks": int(d["racks"]),
            "superficie_sala_m2": round(d["superficie_sala_m2"])}


def indicadores_territorio(curado: Path = CURADO) -> dict[str, dict[str, Any]]:
    """Indicadores territoriales por provincia (`cpd.fuentes.indicadores_provincia`): superficie, densidad, población y
    su evolución, envejecimiento, subestación más cercana y máxima diaria. Sin la tabla, vacío (no se inventa)."""
    ruta = curado / "tablas" / "indicadores_provincia.parquet"
    if not ruta.exists():
        return {}
    tabla = pd.read_parquet(ruta).astype({"codigo_provincia": str}).set_index("codigo_provincia")
    salida: dict[str, dict[str, Any]] = {}
    for codigo, fila in tabla.iterrows():
        salida[codigo] = {
            columna: (None if pd.isna(valor) else (valor if isinstance(valor, str) else _redondeo(valor, 2)))
            for columna, valor in fila.items()
        }
    return salida


def comparar_clases(base: dict[str, str], idon_base: pd.Series, variante: dict[str, str], idon_variante: pd.Series,
                    nombres: dict[str, str]) -> dict[str, Any]:
    """Cuánto cambia el mapa entre el cálculo publicado y una variante (sin un modelo o con otra entrada).

    Args:
        base, variante: provincia → clase de idoneidad (alta, media, baja, no_rentable).
        idon_base, idon_variante: idoneidad 0-100 por provincia (para comparar el orden).
        nombres: provincia → nombre.

    Returns:
        cambian_clase (nº de provincias con otra clase), cambios (de qué clase a cuál), max_salto_puesto (mayor cambio
        de puesto en la lista de 52) y spearman (correlación de orden entre los dos cálculos; 1 = mismo orden).
    """
    cambios = [{"codigo": c, "provincia": nombres.get(c, c), "de": base[c], "a": variante.get(c)}
               for c in sorted(base) if variante.get(c) != base[c]]
    puestos_b = idon_base.rank(ascending=False, method="min")
    puestos_v = idon_variante.reindex(idon_base.index).rank(ascending=False, method="min")
    saltos = (puestos_b - puestos_v).abs().dropna()
    rho = idon_base.corr(idon_variante.reindex(idon_base.index), method="spearman")
    return {
        "cambian_clase": len(cambios),
        "cambios": cambios,
        "max_salto_puesto": int(saltos.max()) if len(saltos) else None,
        "spearman": None if pd.isna(rho) else round(float(rho), 3),
    }


def entradas(actual: pd.DataFrame, panel: pd.DataFrame, curado: Path = CURADO) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Tabla de entrada de cpd.scoring.evaluar con una fila por provincia, y metadatos del cálculo."""
    nombres = {p["codigo"]: p["nombre"] for p in json.loads(META.read_text(encoding="utf-8"))}
    ref = pd.to_datetime(actual["mes_referencia_panel"]).max()
    panel = panel.assign(mes=pd.to_datetime(panel["mes"]))
    ventana = panel[(panel["mes"] > ref - pd.DateOffset(months=12)) & (panel["mes"] <= ref)]
    anual = ventana.groupby("codigo_provincia").agg(
        temp_media_c=("tmedia_mes_c", "mean"),
        temp_max_hist_c=("tmax_media_c", "max"),
        humedad_media_pct=("humedad_relativa_media_pct", "mean"),
        dias_calor_extremo=("dias_mas_35c", "sum"),
        horas_free_cooling_anual=("horas_free_cooling", "sum"),
        meses=("mes", "nunique"),
    )
    # Demanda anual de la comunidad: suma de los 12 últimos meses con dato válido hasta la referencia. Los meses que
    # no pasan el control de calidad del curado (NaN, p. ej. jul-ago de 2026) no cuentan; con menos de 12 → sin dato.
    validos = panel[(panel["mes"] <= ref)].dropna(subset=["demanda_ccaa_mwh"]).sort_values("mes")
    ultimos = validos.groupby("codigo_provincia").tail(12).groupby("codigo_provincia")["demanda_ccaa_mwh"].agg(["sum", "count"])
    anual["consumo_electrico_municipal_mwh"] = ultimos["sum"].where(ultimos["count"] == 12)
    precio_12m = float(ventana.groupby("mes")["precio_spot_medio_mes_eur_mwh"].first().mean())

    a = actual.set_index("codigo_provincia")
    cobertura = cobertura_renovable(curado)
    trabajo = mano_obra(curado)
    tension = np.where(a["subestaciones_400kv"] > 0, 400.0, np.where(a["subestaciones_220_400kv"] > 0, 220.0, np.nan))
    df = pd.DataFrame(
        {
            "codigo_ine": [c + "000" for c in a.index],
            "codigo_provincia": a.index,
            "municipio": [nombres.get(c, n) for c, n in zip(a.index, a["provincia"])],
            "provincia": [nombres.get(c, n) for c, n in zip(a.index, a["provincia"])],
            "ccaa": a["ccaa"].values,
            "lat": a["lat_punto"].values,
            "lon": a["lon_punto"].values,
            "poblacion": a["poblacion"].values,
            "tasa_paro": (a["paro_por_1000_hab"] / 1000).values,
            "capacidad_acceso_mw": a["capacidad_demanda_rdt_disponible_mw"].values,
            "capacidad_demanda_otorgada_mw": a["capacidad_demanda_rdt_otorgada_mw"].values if "capacidad_demanda_rdt_otorgada_mw" in a else np.nan,
            "cpd_existentes": a["n_centros_datos"].values if "n_centros_datos" in a else np.nan,
            "cobertura_renovable_pct": [cobertura.get(c) for c in a["codigo_ccaa"].astype(str).str.zfill(2)],
            "precio_suelo_urbano_eur_m2": a["precio_suelo_urbano_eur_m2"].values if "precio_suelo_urbano_eur_m2" in a else np.nan,
            "peligrosidad_sismica_g": a["aceleracion_sismica_capital_g"].values if "aceleracion_sismica_capital_g" in a else np.nan,
            "latencia_hubs_rtt_ms": (
                [latencia_rtt_ms(v) if pd.notna(v) else np.nan for v in a["distancia_hubs_ixp_km"]] if "distancia_hubs_ixp_km" in a else np.nan
            ),
            "tension_subestacion_kv": tension,
            "estres_hidrico_idx": a["estres_hidrico_wri_0_1"].values,
            "dist_ixp_km": a["distancia_ixp_km"].values,
            "reserva_hidrica_pct": a["reserva_hidrica_pct"].values,
            # Formación superior de la población de 15 años o más (INE, Censo): talento para operar el CPD.
            "pct_estudios_superiores": [
                _num(trabajo.loc[c, "pct_estudios_superiores_15_mas"]) if c in trabajo.index else np.nan for c in a.index
            ],
        }
    ).merge(anual, left_on="codigo_provincia", right_index=True, how="left")
    observado = pd.to_datetime(actual["momento_observacion"], errors="coerce").max()
    meta = {
        "precio_12m": precio_12m,
        "mes_referencia": ref.strftime("%Y-%m"),
        "actualizado": observado.isoformat() if pd.notna(observado) else None,
    }
    return df.reset_index(drop=True), meta


def clases_idoneidad(score: list[float | None], van: list[float | None], estado: list[str | None],
                     red_ok: list[bool], obra_ok: list[bool] | None = None) -> list[str]:
    """Clase de idoneidad (color del mapa).

    «No viable» o VAN ≤ 0 → no_rentable (descartada); el resto, tercios del score de viabilidad, que combina red,
    agua, conectividad, mano de obra, riesgos y costes con los pesos del tipo de CPD. El VAN apenas cambia entre
    provincias (los ingresos son los mismos), así que no sirve para ordenar. Si ningún nudo de la red de transporte de
    la comunidad tiene la potencia que pide el CPD, o si la provincia no tiene parados de construcción e industria
    suficientes para el pico de la obra, queda como mucho en «baja».
    """
    obra_ok = obra_ok or [True] * len(score)
    salida = ["no_rentable"] * len(score)
    resto = [i for i in range(len(score))
             if estado[i] != "No viable" and van[i] is not None and van[i] > 0 and score[i] is not None]
    resto.sort(key=lambda i: score[i], reverse=True)
    n = len(resto)
    for pos, i in enumerate(resto):
        clase = "alta" if pos < n / 3 else "media" if pos < 2 * n / 3 else "baja"
        salida[i] = clase if red_ok[i] and obra_ok[i] else "baja"
    return salida


def capacidad_red_ccaa() -> dict[str, dict[str, float]]:
    """Por comunidad: nudo de la red de transporte con más capacidad libre para demanda y capacidad ya otorgada (MW).

    Lee el CSV de capacidad de acceso de REE más reciente de la capa Bronze. Sin fichero, vacío (no se inventa).
    """
    from cpd.config import RUTA_RAW
    from cpd.fuentes import territorio

    candidatos = sorted(RUTA_RAW.rglob("*GRT_demanda.csv"), key=lambda r: r.name)
    if not candidatos:
        return {}
    nudos = territorio.leer_nudos_ree_por_ccaa(candidatos[-1])
    salida: dict[str, dict[str, float]] = {}
    for codigo, grupo in nudos.groupby("codigo_ccaa"):
        salida[str(codigo).zfill(2)] = {
            "max_libre_mw": float(grupo["capacidad_demanda_rdt_disponible_mw"].max(skipna=True) or 0),
            "otorgada_mw": float(grupo["capacidad_demanda_rdt_otorgada_mw"].sum(skipna=True) or 0),
            "nudos": int(len(grupo)),
        }
    return salida


def capacidad_red_provincia(ccaa_de: dict[str, str]) -> dict[str, dict[str, Any]]:
    """Por provincia: nudo con más capacidad libre para demanda y capacidad ya otorgada (MW), con los nudos de REE
    asignados a cada provincia (``cpd.fuentes.red_provincia``: OSM, municipios del INE y código de subestación).

    Una provincia sin ningún nudo asignado usa el valor de su comunidad (``nivel`` = "ccaa"); no se reparte nada.
    Sin fichero de REE, vacío (no se inventa).

    Args:
        ccaa_de: código de provincia → código de comunidad.
    """
    from cpd.config import RUTA_RAW
    from cpd.fuentes import red_provincia

    candidatos = sorted(RUTA_RAW.rglob("*GRT_demanda.csv"), key=lambda r: r.name)
    if not candidatos:
        return {}
    nudos = red_provincia.nudos_con_provincia(candidatos[-1], RUTA_RAW)
    por_provincia = red_provincia.capacidad_por_provincia(nudos).set_index("codigo_provincia")
    por_ccaa = capacidad_red_ccaa()
    salida: dict[str, dict[str, Any]] = {}
    for codigo, ccaa in ccaa_de.items():
        if codigo in por_provincia.index:
            fila = por_provincia.loc[codigo]
            salida[codigo] = {"max_libre_mw": float(fila["max_libre_mw"]), "otorgada_mw": float(fila["otorgada_mw"]),
                              "nudos": int(fila["nudos"]), "nivel": "provincia"}
        elif ccaa in por_ccaa:
            salida[codigo] = {**por_ccaa[ccaa], "nivel": "ccaa"}
    return salida


def clases_rentabilidad(van: list[float | None]) -> list[str]:
    """Clase financiera: VAN ≤ 0 → no_rentable; el resto, tercios de VAN (alta, media, baja)."""
    salida = ["no_rentable"] * len(van)
    resto = [i for i, v in enumerate(van) if v is not None and v > 0]
    resto.sort(key=lambda i: van[i], reverse=True)
    n = len(resto)
    for pos, i in enumerate(resto):
        salida[i] = "alta" if pos < n / 3 else "media" if pos < 2 * n / 3 else "baja"
    return salida


def _motivos(fila: pd.Series, extra: pd.Series, faltan: list[str]) -> list[str]:
    """Motivos del embudo sin el aviso genérico de datos ausentes, más avisos provinciales con datos reales."""
    motivos = [m for m in fila["motivos"] if not m.startswith("Aviso: datos ausentes")]
    reserva = _num(extra.get("reserva_hidrica_pct"))
    if reserva is not None and reserva < 40:
        motivos.append(f"Reservas de los embalses del ámbito al {reserva:.0f} %: riesgo para refrigerar con agua")
    natura = _num(extra.get("pct_superficie_natura2000"))
    if natura is not None and natura >= 30:
        motivos.append(f"El {natura:.0f} % de la provincia es Red Natura 2000: menos suelo disponible")
    sismos = _num(extra.get("n_terremotos_m3_plus"))
    if sismos:
        motivos.append(f"{sismos:.0f} terremoto{'s' if sismos != 1 else ''} de magnitud ≥ 3 este año en la provincia")
    cpd = _num(extra.get("cpd_existentes"))
    if cpd and cpd >= 3:
        motivos.append(f"Ya hay {cpd:.0f} centros de datos en la provincia (ecosistema existente)")
    if faltan:
        motivos.append(f"Sin dato de {', '.join(faltan)}: esa parte no se ha evaluado")
    return motivos


def salidas_modelos(curado: Path, panel: pd.DataFrame) -> tuple[pd.DataFrame | None, pd.DataFrame | None, dict[str, Any]]:
    """Lee las salidas de `python -m cpd.modelos` si existen (probabilidad de CPD y demanda por comunidad).

    Returns:
        (prob_cpd por provincia, demanda por provincia vía su comunidad, resumen de los modelos para la ficha).
        Si no se han ejecutado los modelos, devuelve None y el mapa sigue funcionando sin esos campos.
    """
    carpeta = curado / "modelos"
    prob = demanda = None
    resumen: dict[str, Any] = {}
    ruta_prob = carpeta / "prob_cpd_provincia.csv"
    if ruta_prob.exists():
        prob = pd.read_csv(ruta_prob, dtype={"codigo_provincia": str}).set_index("codigo_provincia")
        metricas = pd.read_csv(carpeta / "metricas_prob_cpd.csv").set_index("modelo")
        elegido = str(prob["modelo"].iloc[0])
        resumen["prob_cpd"] = {
            "modelo": elegido,
            "roc_auc": round(float(metricas.loc[elegido, "roc_auc"]), 3),
            "provincias_con_cpd": int(prob["tiene_cpd"].sum()),
            "generado": str(prob["generado_en"].iloc[0]),
        }
    mapa_ccaa = panel.drop_duplicates("codigo_provincia").set_index("codigo_provincia")["codigo_ccaa"].astype(str).str.zfill(2)
    ruta_anual = carpeta / "previsiones_1_anio.json"
    if ruta_anual.exists():
        # Previsión a 1 año (cpd.modelos.anual): la que usa el mapa para el precio y la demanda.
        anual = json.loads(ruta_anual.read_text(encoding="utf-8"))
        p = anual["precio"]
        resumen["precio_luz"] = {
            "modelo": p["modelo"],
            "miembros": p["miembros"],
            "media_prevista_eur_mwh": p["media_prevista"],
            "inferior_eur_mwh": p["media_inferior"],
            "superior_eur_mwh": p["media_superior"],
            "ultimo_mes": p["ultimo_mes"],
            "ultimo_mes_eur_mwh": p["ultimo_mes_valor"],
            "mae_test_eur_mwh": round(p["error_test"], 2),
            "mae_validacion_eur_mwh": round(p["error_validacion"], 2),
            "futuro_gas_anio_eur_mwh": p.get("futuro_gas_anio"),
            "generado": anual["generado"],
        }
        filas = [
            {
                "codigo_ccaa": codigo,
                "ultimos_12m_mwh": c["ultimos_12m"],
                "prevision_12m_mwh": c["prevision_12m"],
                "prevision_12m_inferior_mwh": c["prevision_12m_inferior"],
                "prevision_12m_superior_mwh": c["prevision_12m_superior"],
                "ultimos_12m_hasta": c["hasta"],
            }
            for codigo, c in anual["demanda"]["ccaa"].items()
        ]
        demanda = mapa_ccaa.rename("codigo_ccaa").reset_index().merge(pd.DataFrame(filas), on="codigo_ccaa", how="left").set_index("codigo_provincia")
        resumen["demanda"] = {
            "modelo": anual["demanda"]["modelo"],
            "mape_test_pct": round(anual["demanda"]["error_test"], 2),
            "generado": anual["generado"],
        }
        return prob, demanda, resumen
    ruta_precio = carpeta / "resumen_precio_luz.json"
    if ruta_precio.exists():
        p = json.loads(ruta_precio.read_text(encoding="utf-8"))
        resumen["precio_luz"] = {
            "modelo": p["modelo"],
            "media_prevista_eur_mwh": round(p["media_prevista_eur_mwh"], 2),
            "inferior_eur_mwh": round(p["inferior_eur_mwh"], 2),
            "superior_eur_mwh": round(p["superior_eur_mwh"], 2),
            "ultimo_mes": p["ultimo_mes"],
            "ultimo_mes_eur_mwh": round(p["ultimo_mes_eur_mwh"], 2),
            "mae_test_eur_mwh": round(p["mae_test_eur_mwh"], 2),
            "generado": p["generado_en"],
        }
    ruta_dem = carpeta / "resumen_demanda_ccaa.csv"
    if ruta_dem.exists():
        por_ccaa = pd.read_csv(ruta_dem, dtype={"codigo_ccaa": str})
        demanda = mapa_ccaa.rename("codigo_ccaa").reset_index().merge(por_ccaa, on="codigo_ccaa", how="left").set_index("codigo_provincia")
        metricas = pd.read_csv(carpeta / "metricas_demanda.csv")
        prevision = pd.read_csv(carpeta / "prevision_demanda_ccaa.csv")
        modelo_12 = str(prevision["modelo"].iloc[0])
        fila = metricas[(metricas["horizonte_meses"] == 12) & (metricas["modelo"] == modelo_12) & (metricas["particion"] == "test")]
        resumen["demanda"] = {
            "modelo": modelo_12,
            "mape_test_pct": round(float(fila["mape_pct"].iloc[0]), 2) if not fila.empty else None,
            "generado": str(prevision["generado_en"].iloc[0]),
        }
    return prob, demanda, resumen


# Salida de cada modelo en cada provincia: la que se cruza con el VAN en la regresión de la rentabilidad.
VARIABLES_MODELO: dict[str, tuple[str, str]] = {
    "demanda": ("Demanda prevista de su comunidad (12 meses)", "GWh"),
    "generacion_renovable": ("Renovable generada frente a la demanda de su comunidad (prevista)", "%"),
    "renovables_pct": ("Cuota renovable prevista de su comunidad", "%"),
    "temperatura": ("Temperatura media prevista (12 meses)", "°C"),
    "reservas": ("Reserva media prevista de los embalses de su cuenca (12 meses)", "%"),
    "operacion": ("PUE previsto del CPD", ""),
    "impacto_local": ("Consumo del CPD sobre la demanda de su comunidad", "%"),
    "empresas": ("Sociedades creadas al año por 10.000 habitantes (previsión)", ""),
    "medio_plazo": ("Temperatura media prevista dentro de 10 años", "°C"),
    "prob_cpd": ("Probabilidad de tener CPD", "%"),
    "sismico": ("Probabilidad de algún terremoto M ≥ 3 el año siguiente", "%"),
}
# Modelos cuya salida es el propio clima (temperatura o PUE): su regresión del VAN no se controla por la temperatura.
MODELOS_CLIMA: frozenset[str] = frozenset({"temperatura", "operacion", "medio_plazo"})
# Modelos con una sola cifra para España: no se pueden cruzar con el VAN de cada provincia.
NACIONALES: dict[str, str] = {
    "entradas_precio": "Gas, eólica, solar e hidráulica son series nacionales: entran en el VAN solo a través del precio de la luz.",
    "demanda_10": "La demanda a 10 años es nacional: es la misma cifra para todas las provincias.",
}


def salidas_modelos_provincia(curado: Path, ccaa_de: dict[str, str], ambito_de: dict[str, str]) -> pd.DataFrame:
    """Salida publicada de cada modelo en cada provincia (columnas = id de la ficha, filas = código de provincia).

    Los modelos por comunidad o por cuenca dan a cada provincia el valor de la suya. Si falta una salida de
    `python -m cpd.modelos`, su columna queda vacía (no se inventa).
    """
    carpeta = curado / "modelos"

    def json_de(nombre: str) -> dict[str, Any]:
        ruta = carpeta / nombre
        return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}

    def csv_de(nombre: str, columna: str) -> dict[str, Any]:
        ruta = carpeta / nombre
        if not ruta.exists():
            return {}
        t = pd.read_csv(ruta, dtype={"codigo_provincia": str})
        return t.drop_duplicates("codigo_provincia", keep="last").set_index("codigo_provincia")[columna].to_dict()

    def escalar(valor: Any, escala: float = 1.0) -> float | None:
        v = _num(valor)
        return None if v is None else v * escala

    anual = json_de("previsiones_1_anio.json")
    medio = json_de("prevision_medio_plazo.json")
    codigos = sorted(ccaa_de)

    def de_ccaa(bloque: dict[str, Any], clave: str, escala: float = 1.0) -> dict[str, float | None]:
        return {c: escalar((bloque.get(ccaa_de[c]) or {}).get(clave), escala) for c in codigos}

    def de_provincia(bloque: dict[str, Any], clave: str, escala: float = 1.0) -> dict[str, float | None]:
        return {c: escalar((bloque.get(c) or {}).get(clave), escala) for c in codigos}

    reservas: dict[str, float | None] = {}
    for c in codigos:
        ambitos = (anual.get("reservas") or {}).get("ambitos") or {}
        valores = [v for v in (_num(x.get("valor")) for x in (ambitos.get(ambito_de.get(c, "")) or {}).get("prevision") or []) if v is not None]
        reservas[c] = float(np.mean(valores)) if valores else None
    prob = csv_de("prob_cpd_provincia.csv", "prob_cpd")
    sismo = csv_de("prevision_sismico.csv", "prob")
    columnas = {
        "demanda": de_ccaa((anual.get("demanda") or {}).get("ccaa") or {}, "prevision_12m", 1e-3),
        "generacion_renovable": de_ccaa((anual.get("cobertura_renovable") or {}).get("ccaa") or {}, "cobertura_prevista_pct"),
        "renovables_pct": de_ccaa((anual.get("renovables") or {}).get("ccaa") or {}, "media_prevista"),
        "temperatura": de_provincia((anual.get("temperatura") or {}).get("provincias") or {}, "media_prevista"),
        "reservas": reservas,
        "operacion": de_provincia((anual.get("operacion") or {}).get("provincias") or {}, "pue_previsto"),
        "impacto_local": de_provincia((anual.get("impacto_local") or {}).get("provincias") or {}, "pct_demanda_ccaa"),
        "empresas": de_provincia((anual.get("empresas") or {}).get("provincias") or {}, "por_10000_hab"),
        "medio_plazo": de_provincia(medio.get("provincias") or {}, "temp_final_c"),
        "prob_cpd": {c: escalar(prob.get(c), 100) for c in codigos},
        "sismico": {c: escalar(sismo.get(c), 100) for c in codigos},
    }
    return pd.DataFrame(columnas, index=codigos).astype(float)


def regresiones_van(van: pd.Series, salidas: pd.DataFrame, van_precio: dict[str, pd.Series], precios: dict[str, float],
                    temperatura: pd.Series | None = None) -> dict[str, Any]:
    """Regresión lineal del VAN (€) de las provincias sobre la salida de cada modelo (`cpd.modelos.significancia`).

    El precio de la luz es nacional: su regresión usa el VAN de cada provincia con cada precio (media de 12 meses del
    mapa y escenarios del modelo de precios). Los modelos solo nacionales llevan el motivo por el que no hay regresión.

    Con `temperatura` (°C, la que fija el PUE en el simulador), cada regresión lleva también `controlada`: la pendiente
    con la misma temperatura. Entre provincias el VAN depende casi solo del clima, así que una salida que se mueve con
    la temperatura (por ejemplo, la demanda de las comunidades más cálidas) puede salir significativa sin intervenir en
    el VAN. Los modelos que son el propio clima (`MODELOS_CLIMA`) no se controlan.
    """
    salida: dict[str, Any] = {}
    for modelo in salidas.columns:
        x = salidas[modelo].reindex(van.index)
        res = significancia.regresion_lineal(x, van)
        if res and temperatura is not None and modelo not in MODELOS_CLIMA:
            res["controlada"] = significancia.regresion_controlada(x, van, temperatura.reindex(van.index))
        salida[modelo] = res or {"motivo": "Sin datos suficientes o sin variación entre provincias."}
    pares = [(precios[clave], v) for clave, serie in van_precio.items() if clave in precios for v in serie]
    res = significancia.regresion_lineal([x for x, _ in pares], [y for _, y in pares])
    if res:
        res["nota"] = f"VAN de cada provincia con {len(van_precio)} precios de la luz (media de 12 meses y escenarios del modelo)"
    salida["precio"] = res or {"motivo": "Sin escenarios de precio."}
    salida.update({m: {"motivo": motivo} for m, motivo in NACIONALES.items()})
    return salida


# Filas de la vida del CPD por fases (cpd.fases). Primero, lo que mueve el flujo de caja entre provincias, con su dato
# de cada año; después, el resto de modelos, cada uno con el motivo por el que no lo mueve.
FACTORES_FASES: dict[str, tuple[str, str]] = {
    "mano_obra": ("Obreros que faltan en la provincia (frente a sus parados de construcción e industria)", "personas"),
    "suelo": ("Precio del suelo urbano", "€/m²"),
    "medio_plazo": ("Clima previsto para ese año (modelo de clima a 10 años): más calor, más PUE y más factura", "°C"),
}
MOTIVO_USO_FASES: dict[str, str] = {
    "decision": "Cambia la clase del mapa, no el flujo de caja: el mismo CPD paga y cobra lo mismo en cada provincia.",
    "contexto": "Se enseña en la ficha: no cambia ni la clase ni el flujo de caja.",
    "no_usado": "No se usa en la decisión.",
    "escenario": "Es nacional: mueve el flujo de todas las provincias por igual, así que no las separa.",
    "entrada": "Entra en el precio de la luz, que es nacional: no separa a las provincias.",
}
MOTIVO_MODELO_FASES: dict[str, str] = {
    "temperatura": "Prevé los 12 meses siguientes, que caen en la obra; en la operación manda el clima a 10 años.",
    "operacion": "El PUE sale del clima previsto: su efecto está en la fila del clima a 10 años.",
    "demanda_10": "Es nacional: la misma cifra en todas las provincias.",
}


def clima_previsto(curado: Path) -> pd.DataFrame:
    """Temperatura media anual prevista por provincia (filas) y años vista 1, 2… (columnas), del modelo de clima a
    10 años (`prevision_medio_plazo.json`). Vacía si no se ha ejecutado."""
    ruta = curado / "modelos" / "prevision_medio_plazo.json"
    if not ruta.exists():
        return pd.DataFrame()
    provincias = json.loads(ruta.read_text(encoding="utf-8")).get("provincias") or {}
    filas = {}
    for codigo, d in provincias.items():
        prevision = sorted((p for p in d.get("prevision") or [] if _num(p.get("valor")) is not None), key=lambda p: p["anio"])
        filas[codigo] = {h + 1: _num(p["valor"]) for h, p in enumerate(prevision)}
    return pd.DataFrame.from_dict(filas, orient="index")
FINANZAS_FASES = ("ingresos_alquiler_eur", "ingresos_energia_eur", "opex_energia_eur", "opex_agua_eur", "opex_personal_eur",
                  "opex_mantenimiento_eur", "opex_impuestos_eur")


def analisis_fases(r_t: pd.DataFrame, df: pd.DataFrame, trabajo: pd.DataFrame, obreros_pico: float | None, params_t: CPDParams,
                   ajustes_t: dict[str, Any], fases: cpd_fases.Fases, ha_por_mw: float, clima: pd.DataFrame,
                   catalogo: list[tuple[str, str, str]]) -> dict[str, Any]:
    """Vida del CPD por fases para un tipo: flujo de cada año (media y extremos entre provincias), VAN y recuperación
    con obra y arranque, y la significancia de cada factor en cada año (`cpd.fases`).

    El suelo se compra al precio medio del suelo urbano de la provincia (cota alta: el industrial suele ser más
    barato); sin dato, cuenta 0 €. Los obreros que la provincia no cubre con sus parados vienen de fuera con dieta.
    En la operación, la factura de la luz de cada año sigue el PUE del clima previsto para ese año (año de operación k
    = obra + k años vista; más allá del horizonte del modelo, su último año). Los demás modelos salen como filas con
    el motivo por el que no cambian el flujo entre provincias (`catalogo`: id, nombre y uso de cada ficha).
    """
    vida = int(params_t.vida_util_anos)
    horizonte = max(clima.columns) if len(clima.columns) else 0

    def clima_anio(codigo: str, j: int) -> float | None:
        """Temperatura prevista para el año de operación j (0 = primero) en la provincia."""
        if not horizonte or codigo not in clima.index:
            return None
        return _num(clima.loc[codigo, min(fases.obra_anios + j + 1, horizonte)])
    superficie_m2 = params_t.potencia_ti_mw * ha_por_mw * 10_000
    datos = df.set_index("codigo_provincia")
    disponibles = pd.Series({c: (sum(_num(trabajo.loc[c, k]) or 0 for k in ("paro_construccion", "paro_industria"))
                                 if c in trabajo.index else np.nan) for c in r_t.index}, dtype=float)
    suelo = pd.to_numeric(datos.get("precio_suelo_urbano_eur_m2"), errors="coerce").reindex(r_t.index)         if "precio_suelo_urbano_eur_m2" in datos else pd.Series(np.nan, index=r_t.index)
    flujos = {}
    clima_por_anio = {}
    for codigo in r_t.index:
        fin = {k: float(r_t.loc[codigo, k]) for k in FINANZAS_FASES}
        precio = _num(suelo.get(codigo))
        pue_base = _num(r_t.loc[codigo, "pue_aplicado"])
        temps = [clima_anio(codigo, j) for j in range(vida)]
        escala = ([pue_estimado(t, params_t.tipo_refrigeracion) / pue_base if t is not None else 1.0 for t in temps]
                  if pue_base else None)
        clima_por_anio[codigo] = [np.nan] * fases.obra_anios + [np.nan if t is None else t for t in temps]
        flujos[codigo] = cpd_fases.flujos_provincia(
            fin, fases, params_t.inversion_eur, (precio or 0.0) * superficie_m2, obreros_pico or 0.0,
            _num(disponibles.get(codigo)), float(ajustes_t["precios"]["ocupacion"]), vida, escala)
    tabla = pd.DataFrame.from_dict(flujos, orient="index")
    # Obreros que faltan cada año (0 cuando ya no hay obra): es lo que de verdad cuesta, no el número de parados.
    faltan = pd.DataFrame(0.0, index=r_t.index, columns=tabla.columns)
    for c in r_t.index:
        for k, v in enumerate(cpd_fases.obreros_desplazados(obreros_pico or 0.0, _num(disponibles.get(c)), fases)):
            faltan.loc[c, k] = v
    # Clima del año (solo en la operación; en la obra no entra en el flujo y vale lo mismo en todas: no separa).
    clima_tabla = pd.DataFrame.from_dict(clima_por_anio, orient="index").fillna(0.0) if clima_por_anio else faltan * 0
    clima_tabla.columns = tabla.columns
    importancia = cpd_fases.importancia_por_anio(tabla, pd.DataFrame({"suelo": suelo}),
                                                 {"mano_obra": faltan, "medio_plazo": clima_tabla})
    tasa = float(ajustes_t["precios"]["tasa_descuento"])
    vans = pd.Series({c: cpd_fases.van_fases(f, tasa) for c, f in flujos.items()})
    recuperacion = pd.Series({c: cpd_fases.payback_fases(f) for c, f in flujos.items()}, dtype=float)
    desplazados = {c: max(cpd_fases.obreros_desplazados(obreros_pico or 0.0, _num(disponibles.get(c)), fases)) for c in r_t.index}

    def rango(serie: pd.Series, decimales: int = 0) -> dict[str, float | None]:
        v = serie.dropna()
        return {"media": _redondeo(v.mean(), decimales), "min": _redondeo(v.min(), decimales), "max": _redondeo(v.max(), decimales)} if len(v) else {}

    return {
        "calendario": cpd_fases.calendario(fases, vida),
        "flujo": [rango(tabla[col]) for col in tabla.columns],
        # Por año: R² de los factores juntos y aporte único de cada uno (con su contraste F). Después, los demás
        # modelos con el motivo por el que no separan a las provincias en el flujo de caja.
        "r2": importancia["r2"],
        "factores": [
            {"id": f, "nombre": FACTORES_FASES[f][0], "unidad": FACTORES_FASES[f][1], "por_anio": importancia["factores"][f]}
            for f in FACTORES_FASES
        ] + [
            {"id": i, "nombre": nombre, "unidad": "", "por_anio": [], "motivo": MOTIVO_MODELO_FASES.get(i) or MOTIVO_USO_FASES.get(uso, "")}
            for i, nombre, uso in catalogo if i not in FACTORES_FASES
        ],
        "van": rango(vans), "recuperacion_anios": rango(recuperacion, 1),
        "provincias_con_desplazados": int(sum(v > 0 for v in desplazados.values())),
        "supuestos": {
            "obra_anios": fases.obra_anios, "reparto_inversion": list(fases.reparto_inversion),
            "obreros_pico": obreros_pico, "obreros_por_anio": list(fases.obreros_por_anio),
            "dieta_desplazado_eur_dia": fases.dieta_desplazado_eur_dia, "arranque_ocupacion": list(fases.arranque_ocupacion),
            "ocupacion": float(ajustes_t["precios"]["ocupacion"]), "superficie_m2": round(superficie_m2),
        },
    }


def simular(curado: Path = CURADO) -> dict[str, Any]:
    """Ejecuta la simulación para las 52 provincias y devuelve el JSON del mapa."""
    actual = _leer("provincias_actual", curado)
    panel = _leer("panel_provincia_mes", curado)
    settings = cargar_settings()
    validos = {f.name for f in fields(CPDParams)}
    params = CPDParams(**{k: v for k, v in settings.get("cpd_por_defecto", {}).items() if k in validos})

    df, meta = entradas(actual, panel, curado)
    prob, demanda, resumen_modelos = salidas_modelos(curado, panel)
    ambito_de = {k: v for k, v in panel.drop_duplicates("codigo_provincia").set_index("codigo_provincia")["ambito_hidrografico"].items() if isinstance(v, str)}
    ccaa_de = panel.drop_duplicates("codigo_provincia").set_index("codigo_provincia")["codigo_ccaa"].astype(str).str.zfill(2).to_dict()
    ajustes = copy.deepcopy(settings)
    ajustes["precios"]["precio_electricidad_eur_mwh"] = meta["precio_12m"]
    r = evaluar(df, params, ajustes).set_index("codigo_provincia", drop=False)
    a = actual.set_index("codigo_provincia")
    # Sensibilidad del VAN al precio de la luz (modelo precio_luz): extremos del rango probable y «último mes».
    van_con_precio: dict[str, pd.Series] = {}
    precio_luz = resumen_modelos.get("precio_luz")
    if precio_luz:
        escenarios = (
            ("previsto", precio_luz["media_prevista_eur_mwh"]),
            ("inferior", precio_luz["inferior_eur_mwh"]),
            ("superior", precio_luz["superior_eur_mwh"]),
            ("ultimo_mes", precio_luz["ultimo_mes_eur_mwh"]),
        )
        for clave, precio in escenarios:
            escenario = copy.deepcopy(settings)
            escenario["precios"]["precio_electricidad_eur_mwh"] = precio
            van_con_precio[clave] = evaluar(df, params, escenario).set_index("codigo_provincia")["van_eur"]

    orden = list(r.index)
    red = capacidad_red_provincia(ccaa_de)

    def red_suficiente(tabla: pd.DataFrame, potencia_ti: float) -> dict[str, bool]:
        """¿Hay en la provincia (o, sin nudos asignados, en su comunidad) algún nudo con capacidad libre para la
        potencia total del CPD (TI × PUE)?"""
        salida = {}
        for codigo in tabla.index:
            info = red.get(codigo)
            pue = _num(tabla.loc[codigo, "pue_aplicado"]) or 1.0
            pide = potencia_ti * pue
            # Vale la red libre o, como condición, la capacidad ya otorgada en la comunidad (misma regla que scoring M1).
            salida[codigo] = info is None or info["max_libre_mw"] >= pide or info["otorgada_mw"] >= pide
        return salida

    def motivo_red(codigo: str, tabla: pd.DataFrame, potencia_ti: float) -> list[str]:
        info = red.get(codigo)
        if info is None:
            return []
        pue = _num(tabla.loc[codigo, "pue_aplicado"]) or 1.0
        pide = potencia_ti * pue
        # Con nudos asignados a la provincia se habla de la provincia; si no, del dato de su comunidad.
        zona = tabla.loc[codigo, "provincia"] if info.get("nivel") == "provincia" else tabla.loc[codigo, "ccaa"]
        motivos = []
        if info["max_libre_mw"] < pide and info["otorgada_mw"] < pide:
            motivos.append(
                f"Red insuficiente: el nudo con más capacidad libre de {zona} tiene {info['max_libre_mw']:.0f} MW y "
                f"este CPD pide {pide:.0f} MW (habría que ampliar la red o comprar capacidad ya otorgada)"
            )
        if info["otorgada_mw"] >= 400:
            motivos.append(
                f"{zona} ya tiene {info['otorgada_mw']:.0f} MW de red otorgados a nuevos grandes consumos: allí se "
                f"concentran los proyectos de CPD que ya han reservado la red"
            )
        return motivos

    trabajo_base = mano_obra(curado)

    def obra_suficiente(tabla: pd.DataFrame, obreros: float | None) -> dict[str, bool]:
        """¿Tiene la provincia al menos tantos parados de construcción e industria como obreros pide la obra en su pico?"""
        salida = {}
        for codigo in tabla.index:
            if not obreros or codigo not in trabajo_base.index:
                salida[codigo] = True
                continue
            disponibles = sum(_num(trabajo_base.loc[codigo, c]) or 0 for c in ("paro_construccion", "paro_industria"))
            salida[codigo] = disponibles >= obreros
        return salida

    tipo_def, tipos_def = tipos_cpd(settings)
    # Demanda (log de la población, 0-100): lo que mejor explica dónde hay CPD hoy (validación fuera de muestra).
    demanda_pob = pd.Series(normalizar_min_max(np.log(df["poblacion"].astype(float)), 1).to_numpy(), index=df["codigo_provincia"])
    cpd_reales = pd.Series(df["cpd_existentes"].to_numpy(dtype=float), index=df["codigo_provincia"]).fillna(0)
    # Red otorgada a nuevos grandes consumos en la provincia (REE, log, 0-100): donde los campus ya reservan la red.
    otorgada_mw = pd.Series([red.get(c, {}).get("otorgada_mw", np.nan) for c in df["codigo_provincia"]],
                            index=df["codigo_provincia"], dtype=float)
    # Sin registro en REE (p. ej. Melilla) cuenta como 0 MW otorgados: no hay reservas de red conocidas.
    otorgada_pob = pd.Series(normalizar_min_max(np.log1p(otorgada_mw.fillna(0)), 1).to_numpy(), index=otorgada_mw.index)

    def idoneidad(tabla: pd.DataFrame, peso: float, peso_ot: float = 0.0) -> pd.Series:
        """Idoneidad 0-100 = peso × demanda + peso_ot × red otorgada + resto × viabilidad técnica del tipo."""
        tecnica = pd.to_numeric(tabla["score_global"], errors="coerce")
        return (peso * demanda_pob.reindex(tabla.index) + peso_ot * otorgada_pob.reindex(tabla.index)
                + (1 - peso - peso_ot) * tecnica)

    def contraste(params_x, ajustes_x, pesos_x, peso: float, peso_ot: float = 0.0) -> dict[str, float | None]:
        """Correlación de Spearman con los CPD existentes, sin el indicador de CPD existentes en el score."""
        sin = evaluar(df.drop(columns=["cpd_existentes"]), params_x, ajustes_x, pesos_x).set_index("codigo_provincia")
        reales = cpd_reales.reindex(sin.index)

        def rho(serie: pd.Series) -> float | None:
            return None if serie.isna().all() else round(float(serie.corr(reales, method="spearman")), 3)

        return {"spearman_idoneidad": rho(idoneidad(sin, peso, peso_ot)),
                "spearman_solo_tecnica": rho(pd.to_numeric(sin["score_global"], errors="coerce"))}

    obreros_base = _num((tipos_def.get(tipo_def or "") or {}).get("trabajadores_obra_pico"))
    peso_base = float((tipos_def.get(tipo_def or "") or {}).get("peso_demanda") or 0.0)
    idon_base = idoneidad(r, peso_base, float((tipos_def.get(tipo_def or "") or {}).get("peso_red_otorgada") or 0.0))
    obra_base = obra_suficiente(r, obreros_base)
    red_base = red_suficiente(r, params.potencia_ti_mw)
    clase = dict(zip(orden, clases_idoneidad([_num(idon_base.get(c)) for c in orden], [_num(v) for v in r["van_eur"]],
                                             list(r["estado"]), [red_base[c] for c in orden],
                                             [obra_base[c] for c in orden])))

    nombres_prov = dict(zip(df["codigo_provincia"], df["provincia"]))
    cobertura_real = df["codigo_provincia"].map(ccaa_de).map(cobertura_renovable(curado, "cobertura_actual_pct"))

    def clases_de(df_x: pd.DataFrame, params_x: CPDParams, ajustes_x: dict[str, Any], pesos_x: dict[str, float] | None,
                  peso: float, peso_ot: float, obreros: float | None) -> tuple[dict[str, str], pd.Series]:
        """Clase de idoneidad e idoneidad de cada provincia con unas entradas dadas (mismas reglas que el mapa)."""
        r_x = evaluar(df_x, params_x, ajustes_x, pesos_x).set_index("codigo_provincia", drop=False)
        red_x = red_suficiente(r_x, params_x.potencia_ti_mw)
        obra_x = obra_suficiente(r_x, obreros)
        idon_x = idoneidad(r_x, peso, peso_ot)
        clase_x = dict(zip(list(r_x.index), clases_idoneidad(
            [_num(idon_x.get(c)) for c in r_x.index], [_num(v) for v in r_x["van_eur"]], list(r_x["estado"]),
            [red_x[c] for c in r_x.index], [obra_x[c] for c in r_x.index])))
        return clase_x, idon_x

    def importancia_tipo(clase_t: dict[str, str], idon_t: pd.Series, params_t: CPDParams, ajustes_t: dict[str, Any],
                         pesos_t: dict[str, float] | None, peso_t: float, peso_ot_t: float,
                         obreros: float | None) -> list[dict[str, Any]]:
        """Importancia de cada modelo (y de los datos que pesan en la fórmula) para un tipo de CPD.

        Se repite el cálculo completo del mapa quitando o cambiando una sola entrada y se cuenta cuántas de las 52
        provincias cambian de clase. Es un análisis de ablación: mide lo que el modelo decide de verdad, no su acierto.
        """
        def variante(id_: str, nombre: str, tipo: str, uso: str, texto: str, *, df_x: pd.DataFrame = df,
                     params_x: CPDParams = params_t, ajustes_x: dict[str, Any] = ajustes_t, peso: float = peso_t,
                     peso_ot: float = peso_ot_t) -> dict[str, Any]:
            clase_x, idon_x = clases_de(df_x, params_x, ajustes_x, pesos_t, peso, peso_ot, obreros)
            return {"id": id_, "nombre": nombre, "tipo": tipo, "uso": uso, "variante": texto,
                    **comparar_clases(clase_t, idon_t, clase_x, idon_x, nombres_prov)}

        filas = [
            variante("cobertura_renovable", "Sin la cobertura renovable prevista", "modelo",
                     "decision", "Sin este indicador: el bloque de energía se calcula con la red y las subestaciones",
                     df_x=df.assign(cobertura_renovable_pct=np.nan)),
            variante("cobertura_renovable_real", "Cobertura renovable real en vez de prevista", "modelo",
                     "decision", "Con la cobertura real de los últimos 12 meses en lugar de la prevista",
                     df_x=df.assign(cobertura_renovable_pct=cobertura_real.to_numpy())),
            variante("pue_clima", "Sin el PUE según el clima (modelo de operación)", "modelo", "decision",
                     f"Con el mismo PUE ({params_t.pue:.2f}) en todas las provincias, sin tener en cuenta el clima",
                     params_x=replace(params_t, usar_pue_estimado=False)),
        ]
        if precio_luz:
            for clave, precio, etiqueta, corto in (
                    ("previsto", precio_luz["media_prevista_eur_mwh"], "la media prevista", "media prevista"),
                    ("inferior", precio_luz["inferior_eur_mwh"], "el límite bajo de la banda", "límite bajo"),
                    ("superior", precio_luz["superior_eur_mwh"], "el límite alto de la banda", "límite alto")):
                escenario = copy.deepcopy(ajustes_t)
                escenario["precios"]["precio_electricidad_eur_mwh"] = precio
                filas.append(variante(
                    f"precio_luz_{clave}", f"Precio de la luz previsto: {corto}", "modelo", "escenario",
                    f"VAN con {etiqueta} ({precio:.1f} €/MWh) en lugar de la media real de 12 meses "
                    f"({meta['precio_12m']:.1f} €/MWh)", ajustes_x=escenario))
        if peso_t > 0:
            filas.append(variante("demanda_clientes", "Sin la demanda de clientes (población, INE)", "dato", "decision",
                                  "Sin la demanda: idoneidad = solo viabilidad técnica", peso=0.0))
        if peso_ot_t > 0:
            filas.append(variante("red_otorgada", "Sin la red ya otorgada a grandes consumos (REE)", "dato", "decision",
                                  "Sin la red otorgada: idoneidad = solo viabilidad técnica", peso_ot=0.0))
        return filas

    # Tipos de CPD (escala): misma simulación con la potencia, la inversión, el personal, la latencia y los pesos de
    # cada tipo. El tipo por defecto coincide con cpd_por_defecto, así que sus cifras son las de arriba.
    tipo_defecto, tipos = tipos_cpd(settings)
    trabajo = mano_obra(curado)
    perfiles: dict[str, dict[str, dict[str, Any]]] = {}
    validacion: dict[str, dict[str, float | None]] = {}
    anunciados: dict[str, list[dict[str, Any]]] = {}
    importancia: dict[str, list[dict[str, Any]]] = {}
    regresion: dict[str, dict[str, Any]] = {}
    salidas_prov = salidas_modelos_provincia(curado, ccaa_de, ambito_de)
    fases_cfg = cpd_fases.leer_fases(settings)
    fases_tipo: dict[str, dict[str, Any]] = {}
    clima_fases = clima_previsto(curado)
    from cpd.modelos.fichas import CATALOGO  # noqa: PLC0415  (id, nombre y uso de cada modelo)

    catalogo_fases = [(e["id"], e["nombre"], e["uso"]) for e in CATALOGO]
    for clave_tipo, ficha in tipos.items():
        campos = {k: ficha[k] for k in ("potencia_ti_mw", "inversion_eur", "personal", "latencia_max_ms") if k in ficha}
        params_t = replace(params, **campos)
        pesos_t = ficha.get("pesos")
        venta = ficha.get("precio_venta_eur_kw_mes")
        ajustes_t = copy.deepcopy(ajustes)
        if venta is not None:  # el alquiler por kW depende del tipo (minorista, mayorista): supuesto a calibrar
            ajustes_t["precios"]["precio_venta_eur_kw_mes"] = venta
        r_t = evaluar(df, params_t, ajustes_t, pesos_t).set_index("codigo_provincia", drop=False)
        red_t = red_suficiente(r_t, params_t.potencia_ti_mw)
        obra_t = obra_suficiente(r_t, _num(ficha.get("trabajadores_obra_pico")))
        peso_t = float(ficha.get("peso_demanda") or 0.0)
        peso_ot_t = float(ficha.get("peso_red_otorgada") or 0.0)
        idon_t = idoneidad(r_t, peso_t, peso_ot_t)
        validacion[clave_tipo] = contraste(params_t, ajustes_t, pesos_t, peso_t, peso_ot_t)
        puestos = idon_t.rank(ascending=False, method="min")
        anunciados[clave_tipo] = [
            {"codigo": c, "provincia": r_t.loc[c, "provincia"], "proyectos": texto, "puesto": int(puestos.get(c, 0))}
            for c, texto in PROYECTOS_ANUNCIADOS.items() if c in r_t.index
        ]
        clase_t = dict(zip(list(r_t.index), clases_idoneidad(
            [_num(idon_t.get(c)) for c in r_t.index], [_num(v) for v in r_t["van_eur"]], list(r_t["estado"]),
            [red_t[c] for c in r_t.index], [obra_t[c] for c in r_t.index])))
        importancia[clave_tipo] = importancia_tipo(
            clase_t, idon_t, params_t, ajustes_t, pesos_t, peso_t, peso_ot_t, _num(ficha.get("trabajadores_obra_pico")))
        van_t: dict[str, pd.Series] = {}
        if precio_luz:
            for clave, precio in escenarios:
                escenario = copy.deepcopy(ajustes_t)
                escenario["precios"]["precio_electricidad_eur_mwh"] = precio
                van_t[clave] = evaluar(df, params_t, escenario, pesos_t).set_index("codigo_provincia")["van_eur"]
        # Regresión lineal de la rentabilidad (VAN) sobre la salida de cada modelo, con el VAN de este tipo de CPD.
        van_base_t = pd.to_numeric(r_t["van_eur"], errors="coerce")
        precios_t = {"mapa": meta["precio_12m"], **(dict(escenarios) if precio_luz else {})}
        regresion[clave_tipo] = regresiones_van(van_base_t, salidas_prov, {"mapa": van_base_t, **van_t}, precios_t,
                                                pd.to_numeric(r_t["temp_media_c"], errors="coerce"))
        # Vida del CPD por fases: qué separa a las provincias en la obra, el arranque y la operación (cpd.fases).
        if fases_cfg:
            fases_tipo[clave_tipo] = analisis_fases(
                r_t, df, trabajo, _num(ficha.get("trabajadores_obra_pico")), params_t, ajustes_t, fases_cfg,
                float((settings.get("terreno") or {}).get("superficie_ha_por_mw", 0.1)), clima_fases, catalogo_fases)
        obreros = _num(ficha.get("trabajadores_obra_pico"))
        for codigo in r_t.index:
            fila_t = r_t.loc[codigo]
            disponibles = None
            if codigo in trabajo.index:
                disponibles = sum(_num(trabajo.loc[codigo, c]) or 0 for c in ("paro_construccion", "paro_industria"))
            cobertura_obra = round(disponibles / obreros, 1) if disponibles is not None and obreros else None
            faltan_t = [n for col, n in NOMBRE_ENTRADA.items() if _num(fila_t.get(col)) is None]
            motivos_t = _motivos(fila_t, a.loc[codigo], faltan_t) + motivo_red(codigo, r_t, params_t.potencia_ti_mw)
            if cobertura_obra is not None and cobertura_obra < 1:
                motivos_t.append(
                    f"Mano de obra local corta para la obra: {disponibles:.0f} parados en construcción e industria para "
                    f"{obreros:.0f} trabajadores en el pico (habrá que traer personal de fuera)"
                )
            perfiles.setdefault(codigo, {})[clave_tipo] = {
                "rentabilidad_clase": clase_t[codigo],
                "score_viabilidad": _redondeo(fila_t["score_global"], 1),
                "score_idoneidad": _redondeo(idon_t.get(codigo), 1),
                # Piezas de la idoneidad y de la viabilidad técnica (0-100) para explicar el cálculo en la ficha.
                "score_demanda": _redondeo(demanda_pob.get(codigo), 1),
                "score_red_otorgada": _redondeo(otorgada_pob.get(codigo), 1),
                "sub_scores": {b: _redondeo(fila_t.get(f"sub_{b}"), 1) for b in pesos_normalizados(pesos_t, settings)},
                "finanzas": {k: _redondeo(fila_t.get(k), 0) for k in FINANZAS},
                "estado": fila_t["estado"],
                "cobertura_score_pct": _redondeo(fila_t["cobertura_score_pct"], 1),
                "filtros_evaluados": int(fila_t["filtros_evaluados"]),
                "filtros_totales": int(fila_t["filtros_totales"]),
                "cobertura_filtros_pct": _redondeo(fila_t["cobertura_filtros_pct"], 1),
                "filtros_pendientes": list(fila_t["filtros_pendientes"]),
                "van_eur": _redondeo(fila_t["van_eur"], 0),
                "roi": _redondeo(fila_t["roi"], 4),
                "payback_anos": _redondeo(fila_t["payback_anos"], 2),
                "precio_equilibrio_electricidad_eur_mwh": _redondeo(fila_t["precio_equilibrio_electricidad_eur_mwh"], 2),
                "capex_eur": _redondeo(fila_t["capex_total_eur"], 0),
                "opex_eur_anual": _redondeo(fila_t["opex_eur"], 0),
                "pue": _redondeo(fila_t["pue_aplicado"], 3),
                **{f"van_eur_precio_{clave}": _redondeo(serie.get(codigo), 0) for clave, serie in van_t.items()},
                "trabajadores_obra_pico": obreros,
                "parados_construccion_industria": disponibles,
                "cobertura_mano_obra_obra": cobertura_obra,
                "red_suficiente": red_t[codigo],
                "motivos": motivos_t,
            }

    territorio = indicadores_territorio(curado)
    provincias = []
    for codigo in sorted(r.index):
        fila = r.loc[codigo]
        extra = a.loc[codigo]
        faltan = [nombre for col, nombre in NOMBRE_ENTRADA.items() if _num(fila.get(col)) is None]
        dem = demanda.loc[codigo] if demanda is not None and codigo in demanda.index else None
        provincias.append(
            {
                "codigo_provincia": codigo,
                "codigo_ccaa": ccaa_de.get(codigo),
                "ambito_hidrografico": ambito_de.get(codigo),
                "provincia": fila["provincia"],
                "ccaa": fila["ccaa"],
                "rentabilidad_financiera_clase": clase[codigo],
                "rentabilidad_clase": clase[codigo],
                "score_viabilidad": _redondeo(fila["score_global"], 1),
                "estado": fila["estado"],
                "cobertura_score_pct": _redondeo(fila["cobertura_score_pct"], 1),
                "filtros_evaluados": int(fila["filtros_evaluados"]),
                "filtros_totales": int(fila["filtros_totales"]),
                "cobertura_filtros_pct": _redondeo(fila["cobertura_filtros_pct"], 1),
                "filtros_pendientes": list(fila["filtros_pendientes"]),
                "van_eur": _redondeo(fila["van_eur"], 0),
                "roi": _redondeo(fila["roi"], 4),
                "payback_anos": _redondeo(fila["payback_anos"], 2),
                "precio_equilibrio_electricidad_eur_mwh": _redondeo(
                    fila["precio_equilibrio_electricidad_eur_mwh"], 2
                ),
                "capex_eur": _redondeo(fila["capex_total_eur"], 0),
                "opex_eur_anual": _redondeo(fila["opex_eur"], 0),
                "precio_luz_actual_eur_mwh": _redondeo(extra.get("precio_spot_actual_eur_mwh"), 2),
                "precio_luz_previsto_eur_mwh": _redondeo(extra.get("precio_spot_manana_medio_eur_mwh"), 2),
                "precio_luz_usado_eur_mwh": round(meta["precio_12m"], 2),
                "temp_media_anual_c": _redondeo(fila["temp_media_c"], 2),
                "horas_free_cooling_anual": _redondeo(fila["horas_free_cooling_anual"], 0),
                "reserva_hidrica_pct": _redondeo(fila["reserva_hidrica_pct"], 1),
                "estres_hidrico": _redondeo(fila["estres_hidrico_idx"], 3),
                "prob_cpd": _redondeo(prob.loc[codigo, "prob_cpd"], 4) if prob is not None and codigo in prob.index else None,
                "demanda_ccaa_ultimos_12m_mwh": _redondeo(dem["ultimos_12m_mwh"], 0) if dem is not None else None,
                "demanda_ccaa_prevision_12m_mwh": _redondeo(dem["prevision_12m_mwh"], 0) if dem is not None else None,
                "demanda_ccaa_prevision_inferior_mwh": _redondeo(dem["prevision_12m_inferior_mwh"], 0) if dem is not None else None,
                "demanda_ccaa_prevision_superior_mwh": _redondeo(dem["prevision_12m_superior_mwh"], 0) if dem is not None else None,
                "demanda_ccaa_hasta": str(dem["ultimos_12m_hasta"]) if dem is not None and pd.notna(dem["ultimos_12m_hasta"]) else None,
                **{f"van_eur_precio_{clave}": _redondeo(serie.get(codigo), 0) for clave, serie in van_con_precio.items()},
                "cpd_existentes": _redondeo(extra.get("cpd_existentes"), 0),
                "cobertura_renovable_pct": _redondeo(fila.get("cobertura_renovable_pct"), 1),
                "capacidad_demanda_otorgada_mw": _redondeo(fila.get("capacidad_demanda_otorgada_mw"), 0),
                "capacidad_demanda_pendiente_mw": _redondeo(a.loc[codigo].get("capacidad_demanda_rdt_pendiente_mw"), 0),
                "capacidad_acceso_disponible_mw": _redondeo(fila.get("capacidad_acceso_mw"), 0),
                "precio_suelo_urbano_eur_m2": _redondeo(fila.get("precio_suelo_urbano_eur_m2"), 0),
                "aceleracion_sismica_g": _redondeo(fila.get("peligrosidad_sismica_g"), 2),
                "latencia_hubs_rtt_ms": _redondeo(fila.get("latencia_hubs_rtt_ms"), 1),
                "pue": _redondeo(fila["pue_aplicado"], 3),
                "latencia_rtt_ms": _redondeo(fila["latencia_rtt_ms"], 2),
                "motivos": _motivos(fila, extra, faltan) + motivo_red(codigo, r, params.potencia_ti_mw),
                "red_suficiente": red_base[codigo],
                "red_nudo_max_libre_mw": red.get(codigo, {}).get("max_libre_mw"),
                "red_ccaa_otorgada_mw": red.get(codigo, {}).get("otorgada_mw"),  # nombre heredado: ya es de la provincia
                "red_nivel": red.get(codigo, {}).get("nivel"),
                "red_nudos": red.get(codigo, {}).get("nudos"),
                "faltan": faltan,
                "generado_en": meta["actualizado"],
                "mano_obra": (
                    {c: (str(trabajo.loc[codigo, c]) if c in ("paro_desde", "paro_hasta") else _num(trabajo.loc[codigo, c]))
                     for c in MANO_OBRA}
                    if codigo in trabajo.index else None
                ),
                "perfiles": perfiles.get(codigo, {}),
                "territorio": territorio.get(codigo),
            }
        )

    return {
        "tipo": "simulacion",
        "generado": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "actualizado": meta["actualizado"],
        "mes_referencia": meta["mes_referencia"],
        "precio_luz_usado_eur_mwh": round(meta["precio_12m"], 2),
        "metodo": (
            "Simulación determinista con cpd.scoring.evaluar() sobre datos reales por provincia; "
            "precio de la luz = media spot de 12 meses; clase de idoneidad (tercios de la idoneidad entre las provincias sin descarte y con VAN > 0; "
            "red o mano de obra insuficientes: como mucho baja)."
        ),
        # Supuestos del cálculo financiero (config/settings.yaml), comunes a todos los tipos de CPD.
        "supuestos_financieros": {
            "tasa_descuento": _num(settings["precios"].get("tasa_descuento")),
            "vida_util_anos": _num(params.vida_util_anos),
            "ocupacion": _num(settings["precios"].get("ocupacion")),
            "repercusion_energia_pct": _num(settings["precios"].get("repercusion_energia_pct")),
            "factor_carga": _num(params.factor_carga),
            "precio_luz_eur_mwh": round(meta["precio_12m"], 2),
        },
        # Indicadores de cada bloque del score: con qué dirección cuentan y si hay dato a escala provincial.
        "bloques": [
            {"id": bloque, "indicadores": [
                {"columna": col, "nombre": NOMBRE_INDICADOR.get(col, col), "mejor": "mayor" if signo > 0 else "menor",
                 "con_datos": bool(col in r.columns and pd.to_numeric(r[col], errors="coerce").notna().any())}
                for col, signo in indicadores]}
            for bloque, indicadores in INDICADORES_POR_BLOQUE.items()
        ],
        "granularidad_geografica": "provincia",
        "no_evaluado_a_escala_provincial": NO_PROVINCIALES,
        "modelos": resumen_modelos,
        "tipo_cpd_por_defecto": tipo_defecto,
        "tipos_cpd": [
            {
                "id": clave_tipo,
                "nombre": ficha.get("nombre", clave_tipo),
                "descripcion": ficha.get("descripcion", ""),
                **{k: ficha.get(k) for k in ("potencia_ti_mw", "inversion_eur", "personal", "latencia_max_ms",
                                             "trabajadores_obra_pico")},
                # Alquiler por kW del tipo o, si no lo fija, el general de precios.precio_venta_eur_kw_mes.
                "precio_venta_eur_kw_mes": _num(ficha.get("precio_venta_eur_kw_mes"))
                or _num(settings["precios"].get("precio_venta_eur_kw_mes")),
                "pesos": {k: round(v, 4) for k, v in pesos_normalizados(ficha.get("pesos"), settings).items()},
                "modelos": [{"id": m, "nombre": NOMBRE_MODELO.get(m, m)} for m in ficha.get("modelos", [])],
                "peso_demanda": float(ficha.get("peso_demanda") or 0.0),
                "validacion": validacion.get(clave_tipo, {}),
                "peso_red_otorgada": float(ficha.get("peso_red_otorgada") or 0.0),
                "proyectos_anunciados": [
                    {**x, "clase": perfiles.get(x["codigo"], {}).get(clave_tipo, {}).get("rentabilidad_clase")}
                    for x in anunciados.get(clave_tipo, [])
                ],
                "cpd_existentes_total": int(cpd_reales.sum()),
                "importancia": importancia.get(clave_tipo, []),
                "regresion_van": regresion.get(clave_tipo, {}),
                "fases": fases_tipo.get(clave_tipo),
                **dimension_tipo(ficha, settings),
            }
            for clave_tipo, ficha in tipos.items()
        ],
        # Salida de cada modelo por provincia: el eje x de la regresión del VAN en la ficha de cada modelo.
        "salidas_modelos": {
            m: {"variable": VARIABLES_MODELO[m][0], "unidad": VARIABLES_MODELO[m][1],
                "valores": {c: _redondeo(v, 4) for c, v in salidas_prov[m].items() if _num(v) is not None}}
            for m in salidas_prov.columns
        },
        "provincias": provincias,
    }


def escribir(datos: dict[str, Any], salida: Path = SALIDA) -> Path:
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return salida


def copiar_previsiones(curado: Path = CURADO, salida: Path = SALIDA.parent / "previsiones.json") -> Path | None:
    """Copia la previsión a 1 año (`python -m cpd.modelos`) al frontend para los gráficos de la ficha."""
    origen = curado / "modelos" / "previsiones_1_anio.json"
    if not origen.exists():
        return None
    datos = json.loads(origen.read_text(encoding="utf-8"))
    diez = curado / "modelos" / "prevision_10_anios.json"
    if diez.exists():
        datos["demanda_10_anios"] = json.loads(diez.read_text(encoding="utf-8"))
    medio = curado / "modelos" / "prevision_medio_plazo.json"
    if medio.exists():
        datos["medio_plazo"] = json.loads(medio.read_text(encoding="utf-8"))
    escenarios = curado / "modelos" / "escenarios_demanda.json"
    if escenarios.exists():
        datos["escenarios_demanda"] = json.loads(escenarios.read_text(encoding="utf-8"))
    socio = curado / "modelos" / "impacto_socioeconomico.json"
    if socio.exists():
        datos["impacto_socioeconomico"] = json.loads(socio.read_text(encoding="utf-8"))
    control = curado / "modelos" / "control_acierto.csv"
    if control.exists():
        datos["control_acierto"] = pd.read_csv(control).round(1).astype(object).where(lambda d: d.notna(), None).to_dict("records")
    # Fichas técnicas de los modelos (cpd.modelos.fichas): datos con su periodo, método, cálculo y candidatos. Se
    # regeneran aquí para que el periodo de los datos sea el de esta publicación.
    from cpd.modelos import fichas

    datos["fichas_modelos"] = fichas.construir(curado)
    salida.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return salida


def main() -> None:
    previsiones = copiar_previsiones()
    if previsiones:
        print(f"OK: previsión a 1 año -> {previsiones}")
    datos = escribir(simular())
    provincias = json.loads(datos.read_text(encoding="utf-8"))["provincias"]
    reparto = {c: sum(p["rentabilidad_clase"] == c for p in provincias) for c in CLASES}
    print(f"OK: {len(provincias)} provincias simuladas con datos reales {reparto} -> {datos}")


if __name__ == "__main__":
    main()
