"""Informes en Markdown generados a partir de los resultados (R-15: cada cifra se regenera con un comando).

Escribe `docs/analisis/eda_panel.md`, `docs/analisis/metricas.md`, `docs/analisis/previsiones_1_anio.md`,
`docs/modelos/demanda_ccaa.md`, `docs/modelos/cpd_municipal.md`, `docs/modelos/precio_luz.md` y `docs/modelos/sismico.md`.
No editar a mano: se sobrescriben con `python -m cpd.modelos`.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

AVISO = "> Generado por `python -m cpd.modelos` el {fecha}. No editar a mano: se sobrescribe al volver a ejecutar."


def _n(valor: float | None, decimales: int = 1) -> str:
    """Número en formato español (punto de miles, coma decimal)."""
    if valor is None or (isinstance(valor, float) and np.isnan(valor)):
        return "—"
    texto = f"{valor:,.{decimales}f}"
    return texto.replace(",", "X").replace(".", ",").replace("X", ".")


def _tabla(df: pd.DataFrame) -> str:
    """DataFrame → tabla Markdown (sin dependencias extra)."""
    cabecera = "| " + " | ".join(str(c) for c in df.columns) + " |"
    separador = "|" + "|".join("---" for _ in df.columns) + "|"
    filas = ["| " + " | ".join("" if pd.isna(v) else str(v) for v in fila) + " |" for fila in df.itertuples(index=False)]
    return "\n".join([cabecera, separador, *filas])


NOMBRES_MODELO = {
    "naive": "Último valor (naive)",
    "estacional": "Mismo mes del año anterior (estacional)",
    "media_12m": "Media de los últimos 12 meses",
    "ets": "ETS (Holt-Winters amortiguado)",
    "estacional_tendencia": "Mismo mes del año anterior × tendencia",
    "combinacion": "Combinación de los 3 mejores",
    "climatologia": "Climatología (media del mes en los años anteriores)",
    "anomalia_persistente": "Anomalía persistente (φ común)",
    "anomalia_por_cuenca": "Anomalía persistente (φ de cada cuenca)",
    "anomalia_por_provincia": "Anomalía persistente (φ de cada provincia)",
    "anomalia_por_comunidad": "Anomalía persistente (φ de cada comunidad)",
    "ets_5_anios": "ETS de 5 años con tendencia amortiguada",
    "ets_5_anios_sin_tendencia": "ETS de 5 años sin tendencia",
    "ets_5_anios_log": "ETS de 5 años sobre el logaritmo",
    "persistencia": "Persistencia (como el año anterior)",
    "ridge_anomalias": "Ridge sobre anomalías con la reserva de los embalses (ML)",
    "suma_tecnologias": "Suma de tecnologías (ETS de solar, eólica, hidráulica y resto)",
    "tecnologias_hidro_embalses": "Suma de tecnologías con la hidráulica desde los embalses",
    "ridge": "Ridge (ML)",
    "gradient_boosting": "Gradient boosting (ML)",
    "ar_diferencias": "AR(1) sobre la diferencia estacional (modelo sobre diferencias)",
    "poisson_poblacion": "Solo población (Poisson, referencia)",
    "donde_ya_hay": "Regla «donde ya hay CPD» (sin entrenar)",
    "poisson_poblacion_propios": "Poisson con población y CPD del municipio (ML)",
    "poisson": "Poisson con todas las variables (ML)",
    "poisson_polinomica": "Poisson polinómica (ML)",
    "poisson_winsor": "Poisson con winsorizing (percentiles 1-99, ML)",
    "poisson_frecuencia_pais": "Poisson con frequency encoding del país (ML)",
    "siempre_no": "Responder siempre «no»",
    "random_forest": "Random forest (ML)",
    "extra_trees": "Extra trees (ML)",
    "precio_hoy": "Repetir el precio de hoy",
    "mismo_dia_semana": "Mismo día de la semana pasada",
    "media_7d": "Media de los últimos 7 días",
    "media_28d": "Media de los últimos 28 días",
    "logistica": "Regresión logística (ML)",
    "frecuencia_historica": "Frecuencia histórica de la zona",
    "como_ultimo_anio": "Igual que el último año",
    "densidad_30km": "Terremotos pasados a 30 km",
}


def informe_eda(eda: dict[str, Any], fecha: str) -> str:
    """Informe de análisis exploratorio (`docs/analisis/eda_panel.md`)."""
    fig = {k: "../../" + v for k, v in eda["figuras"].items()}
    resumen = eda["resumen"].copy()
    resumen["nulos_pct"] = resumen["nulos_pct"].map(lambda v: f"{_n(v, 1)} %")
    resumen = resumen.rename(columns={"columna": "Columna", "tipo": "Tipo", "nulos_pct": "Nulos", "minimo": "Mínimo", "maximo": "Máximo", "distintos": "Distintos"})
    sp = eda["correlaciones"]["spearman"]
    pe = eda["correlaciones"]["pearson"]
    et = eda["etiquetas"]
    filas_corr = []
    for col in [c for c in sp.columns if c not in ("n_centros_datos", "van_meur", "score_viabilidad")]:
        fila = {"Variable": et[col], "Spearman con nº CPD": _n(sp.loc[col, "n_centros_datos"], 2), "Pearson con nº CPD": _n(pe.loc[col, "n_centros_datos"], 2)}
        if "score_viabilidad" in sp.columns:
            fila["Spearman con score"] = _n(sp.loc[col, "score_viabilidad"], 2)
            fila["Spearman con VAN"] = _n(sp.loc[col, "van_meur"], 2)
        filas_corr.append(fila)
    colineales = "\n".join(f"- {et.get(a, a)} y {et.get(b, b)}: Spearman {_n(r, 2)}" for a, b, r in eda["colineales"]) or "- Ninguno."
    diferencias = "\n".join(f"- {et.get(a, a)} y {et.get(b, b)}: |Pearson − Spearman| = {_n(r, 2)}" for a, b, r in eda["diferencias_pearson_spearman"][:6]) or "- Ninguna."
    atipicos = eda["atipicos_demanda"].assign(
        mes=lambda d: d["mes"].dt.strftime("%Y-%m"),
        demanda_gwh=lambda d: (d["demanda_mwh"] / 1e3).map(lambda v: _n(v, 1)),
        cociente_interanual=lambda d: d["cociente_interanual"].map(lambda v: _n(v, 2)),
    )[["ccaa", "mes", "demanda_gwh", "cociente_interanual", "motivo_atipico"]]
    atipicos.columns = ["Comunidad", "Mes", "Demanda (GWh)", "Cociente interanual", "Motivo"]
    tabla_prov = eda["tabla_provincias"]
    n_cpd = int(tabla_prov["n_centros_datos"].sum())
    con = int((tabla_prov["n_centros_datos"] > 0).sum())
    corr_temp_van = sp.loc["tmedia_anual_c", "van_meur"] if "van_meur" in sp.columns else float("nan")
    corr_cpd_van = sp.loc["n_centros_datos", "van_meur"] if "van_meur" in sp.columns else float("nan")
    c = eda["cifras"]
    meses = ["", "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre"]
    precio = c["precio_anual"]
    asim = c["asimetria"]
    dem = c["demanda_anual_twh"]
    reservas = "; ".join(f"{a}: mínimo del {_n(v, 1)} % en {m}" for a, (m, v) in c["minimos_reserva"].items())
    rango_pre = (min(precio[a] for a in range(2015, 2020) if a in precio), max(precio[a] for a in range(2015, 2020) if a in precio))
    rango_post = (min(v for a, v in precio.items() if a >= 2024), max(v for a, v in precio.items() if a >= 2024))
    return f"""# Informe de análisis exploratorio · panel provincia × mes

{AVISO.format(fecha=fecha)}

Fase 4 de [la metodología](../metodologia/03_Flujo_de_trabajo.md). Responde a B5 (EDA) y B6 (correlaciones con la
viabilidad) de la [checklist](../metodologia/06_Checklist_entrega.md). Código: `src/cpd/modelos/eda.py`.

## 1. Resumen general

**Datos.** `data/curated/panel_provincia_mes`: {_n(eda['filas_panel'], 0)} filas (52 provincias × meses de
{eda['rango_meses'][0]} a {eda['rango_meses'][1]}) y {eda['columnas_panel']} columnas. Una fila = provincia × mes (R-11).
Las variables de comunidad (demanda, capacidad de acceso, estrés hídrico) se repiten en cada provincia de la comunidad.

<details><summary>Tabla de una página: tipo, nulos, rango y cardinalidad de cada columna</summary>

{_tabla(resumen)}

</details>

**Nulos que importan.** El PVPC solo existe desde junio de 2021; la renta del INE llega hasta 2024; las reservas de
embalses no cubren Baleares, Canarias, Ceuta ni Melilla; el índice de sequía necesita 12 meses previos. No se imputa
nada en el panel (R-1); los modelos tratan los huecos a su manera y lo documentan.

## 2. Distribuciones (univariante)

![Histogramas]({fig['histogramas']})

**Figura 1.** Histogramas de las variables mensuales. Las horas de free cooling tienen forma de U: muchos meses con
el 100 % (invierno) o casi el 0 % (verano en el sur). La precipitación (asimetría {_n(asim['precipitacion_mes_mm'], 2)}) y el
precio spot ({_n(asim['precio_spot_medio_mes_eur_mwh'], 2)}) tienen una cola larga a la derecha; la renta
({_n(asim['renta_neta_media_persona_eur'], 2)}) y el paro ({_n(asim['paro_por_1000_hab'], 2)}) son algo asimétricos. En las
variables con cola larga conviene el logaritmo o Spearman (C4 p.25; C2 p.23).

![Box plots]({fig['boxplots']})

**Figura 2.** Box plots. La temperatura tiene una estacionalidad clara: la mediana va de {_n(c['temp_mediana_min'][1], 1)} °C en
{meses[c['temp_mediana_min'][0]]} a {_n(c['temp_mediana_max'][1], 1)} °C en {meses[c['temp_mediana_max'][0]]}. El precio spot
cambia de nivel por años: media de {_n(precio.get(2022), 1)} €/MWh en 2022 frente a {_n(precio.get(2019), 1)} en 2019. 2022
es un atípico real (crisis del gas), no un error, y se conserva (R-10).

## 3. Series temporales

![Demanda por comunidad]({fig['serie_demanda']})

**Figura 3.** Demanda eléctrica mensual de las seis comunidades con más consumo. Se ven la estacionalidad (picos en
invierno y verano), la caída del confinamiento (abril de 2020) y una bajada lenta después: la suma de las 19
comunidades pasa de {_n(dem.get(2021), 1)} TWh en 2021 a {_n(dem.get(2023), 1)} TWh en 2023. Las cruces son datos atípicos que
se excluyen del modelado (ver el apartado 7).

![Precio y agua]({fig['series_precio_agua']})

**Figura 4.** Precio spot mensual y reserva de los embalses de cuatro ámbitos ({reservas}). El precio baja desde el
máximo de 2022 a una media anual de {_n(rango_post[0], 0)}-{_n(rango_post[1], 0)} €/MWh en 2024-2026, todavía por encima de
2015-2019 ({_n(rango_pre[0], 0)}-{_n(rango_pre[1], 0)} €/MWh).

## 4. Centros de datos y variables por provincia

![CPD por provincia]({fig['barras_cpd']})

**Figura 5.** {n_cpd} centros de datos en {con} provincias (PeeringDB). Madrid y Barcelona concentran el
{_n(100 * tabla_prov['n_centros_datos'].nlargest(2).sum() / max(n_cpd, 1), 0)} %. Con solo {con} provincias de 52 no hay ejemplos para
aprender dónde aparece un CPD: por eso el modelo `cpd_municipal` aprende con los municipios de toda Europa.

![Dispersión]({fig['dispersion']})

**Figura 6.** Izquierda: los CPD aparecen en las provincias más pobladas (relación monótona pero no lineal: por eso se
usa Spearman y el logaritmo de la población). Derecha: el score de viabilidad simulado sube con el free cooling.

## 5. Correlaciones (Pearson, Spearman y Kendall)

**Método.** Matrices de correlación por provincia (n = 52) con Pearson (lineal, sensible a atípicos) y Spearman
(monótona, por rangos) [C2 p.23-24]. Kendall se calcula en el código (`cpd.modelos.eda.correlaciones`) para
comprobar la robustez con una muestra tan pequeña.

![Pearson]({fig['correlacion_pearson']})

![Spearman]({fig['correlacion_spearman']})

**Figuras 7 y 8.** Matrices de correlación de Pearson y Spearman.

{_tabla(pd.DataFrame(filas_corr))}

**Interpretación.**

- **Correlación no es causalidad** [C2 p.18-21]. Que las provincias con más población tengan más CPD no prueba que la
  población los atraiga: también se concentran allí la fibra, los IXP, las empresas clientes y la demanda.
- El **número de CPD** se relaciona sobre todo con la población (Spearman {_n(sp.loc['log_poblacion', 'n_centros_datos'], 2)}).
  El clima y el agua apenas se relacionan con dónde están hoy los CPD.
- El **VAN simulado** depende casi solo de la temperatura (Spearman {_n(corr_temp_van, 2)}): en el simulador, la única
  diferencia económica entre provincias es el PUE, que se estima a partir del clima. Por eso el VAN solo varía unos
  pocos millones entre provincias y la clase de rentabilidad del mapa es tan sensible.
- El VAN simulado y el número real de CPD van en **sentido contrario** (Spearman {_n(corr_cpd_van, 2)}): el simulador
  premia el clima frío, mientras que el mercado se ha instalado donde están la conectividad y los clientes. Es una
  limitación del simulador que hay que explicar en la memoria y que el examen del modelo `cpd_municipal` ayuda a ver.

**Multicolinealidad** (|Spearman| ≥ 0,8, recomendación, no viene de clase):

{colineales}

Decisión: dos variables que cuentan lo mismo no se interpretan por separado; su importancia se mide por grupos (ver
`GRUPOS_IMPORTANCIA` en `cpd.modelos.cpd_municipal`).

**Diferencias grandes entre Pearson y Spearman** (indican atípicos o relaciones no lineales):

{diferencias}

## 6. Pair plot

![Pair plot]({fig['pair_plot']})

**Figura 9.** Pair plot de cuatro variables por provincia, en naranja las que tienen CPD. Las provincias con CPD se
separan sobre todo por la población; en renta, free cooling y estrés hídrico se mezclan con las demás.

## 7. Datos atípicos de la demanda (R-10)

Regla (`cpd.fuentes.calidad.marcar_atipicos_demanda`, aplicada en el curado): demanda ≤ 0, cociente con el mismo mes
del año anterior fuera de [0,6; 1,6] o mes en el que fallan la mitad o más de las comunidades peninsulares (fallo de
la fuente). Los valores marcados quedan en NaN en el panel; el original y el motivo se guardan en
`data/curated/calidad_demanda_ccaa.csv`.

{_tabla(atipicos)}

**Causa (comprobada el 17/11/2026 con `balance/balance-electrico` de REData).** En julio y agosto de 2026 REData aún
no publica el *saldo de intercambios* de las comunidades peninsulares, y su "demanda en barras de central" es solo la
generación propia: Madrid sale con 72.822 + 50.297 = 123.120 MWh (lo habitual son unos 2.500.000), Cantabria en
negativo y Extremadura o Castilla-La Mancha con cifras de generación. En octubre de 2025 el saldo de intercambios de
Asturias (−289.536 MWh), Navarra y el País Vasco cambia de signo o se dispara y la demanda cae a la mitad. Son datos
provisionales de la fuente, no errores de nuestro proceso: el fichero raw ya los trae así.

**Decisión.** No se corrigen a mano ni se inventan (R-1): quedan en NaN y registrados. Los modelos recortan los huecos
del final y sustituyen los intermedios por el mismo mes del año anterior solo como entrada, marcados con `imputado`.
`cpd.fuentes.ree` vuelve a pedir la demanda de un año hasta 12 meses después de acabar, así que la próxima
actualización (`python -m cpd.fuentes.actualizar`) recogerá las correcciones cuando REData las publique.

## 8. Limitaciones

- n = 52 provincias: cualquier correlación por provincia tiene mucha incertidumbre (una correlación de 0,3 no es
  significativa con este tamaño).
- Las variables de comunidad autónoma se repiten en sus provincias: no aportan variación dentro de la comunidad.
- PeeringDB recoge los centros de datos que se registran para interconexión, no todos los CPD de España.
- El score y el VAN vienen de la simulación del mapa (`frontend/public/data/provincias_simuladas.json`), que usa
  supuestos a calibrar (R-16).

## 9. Decisiones que apoya

1. Modelo de demanda por comunidad con features relativas al nivel reciente (las comunidades tienen escalas muy
   distintas) y con los atípicos de REData excluidos.
2. Modelo `cpd_municipal` con el logaritmo de la población y sin los puntos de intercambio (IXP): un IXP vive dentro de un
   CPD, así que usarlo sería una fuga de la etiqueta (R-8).
3. Revisar el simulador: hoy solo distingue provincias por el clima.
"""


NOMBRES_CONTRASTE = {
    "anual/demanda": "Demanda por comunidad a 1 año",
    "anual/generacion_renovable": "Generación renovable a 1 año",
    "anual/temperatura": "Temperatura a 1 año",
    "anual/reservas": "Reservas de agua a 1 año",
    "operacion": "Operación del CPD (PUE y consumo)",
    "cpd_municipal": "CPD nuevos por municipio",
    "precio_luz/1": "Precio de la luz de mañana",
    "precio_luz/365": "Precio de la luz a 1 año (solo para comparar)",
    "sismico": "Zonas con terremotos en 12 meses",
}


def _texto_p(p: float | None) -> str:
    """p-valor con coma decimal; «< 0,001» si es menor."""
    if p is None:
        return "—"
    return "< 0,001" if p < 0.001 else _n(p, 3)


def _seccion_significancia(contrastes: dict[str, Any]) -> str:
    """Tabla de la regla «o significativo, o la referencia» con los contrastes de `significancia_modelos.json`."""
    if not contrastes:
        return ""
    filas = []
    for clave, c in sorted(contrastes.items(), key=lambda kv: list(NOMBRES_CONTRASTE).index(kv[0]) if kv[0] in NOMBRES_CONTRASTE else 99):
        if not c:
            continue
        if "usa_referencia" in c:
            decision = "no lo supera: se usa la referencia" if c["usa_referencia"] else "significativo: se usa el modelo"
        else:
            decision = "significativo: se usa el modelo" if c["significativo"] else "no supera al azar"
        candidato = c.get("candidato")
        filas.append(
            {
                "Modelo": NOMBRES_CONTRASTE.get(clave, clave),
                "Candidato": NOMBRES_MODELO.get(candidato, candidato) if candidato else "—",
                "Prueba": c["prueba"],
                "Referencia": NOMBRES_MODELO.get(c["referencia"], c["referencia"]),
                "Orígenes / casos": "—" if c.get("n") is None else str(c["n"]),
                "Menos error": "—" if c.get("mejora_pct") is None else f"{_n(c['mejora_pct'], 1)} %",
                "p-valor": _texto_p(c.get("p_valor")),
                "Decisión": decision + ("" if c.get("p_valor") is not None else f" — {c.get('motivo', 'sin contraste')}"),
            }
        )
    return f"""## Significancia estadística: o significativo, o la referencia

Cada candidato elegido por la validación se contrasta con su referencia ingenua (Diebold-Mariano con corrección HLN y
varianza HAC sobre el error de cada origen; t pareada por municipio en el modelo municipal y por ventana de 12 meses en el sísmico).
Nivel: 5 %. El precio de la luz a 1 año está a propósito: es el mismo método que el de mañana y no supera a la regla.
**Si no es significativo, el mapa usa la referencia**: un modelo que no demuestra mejorar a la regla simple no se pone.
Los modelos que no la superaban y no respondían a nada más se quitaron: [selección de modelos](seleccion_modelos.md).
Validación a 1 año: 48 orígenes. Detalle en [la metodología](../metodologia/03_Flujo_de_trabajo.md) (fase 8, paso 10).

{_tabla(pd.DataFrame(filas))}
"""


def _seccion_control(control: pd.DataFrame, figura: str) -> str:
    """Tabla y gráfico del requisito de acierto (85 % ≤ acierto < 99,9 %)."""
    tabla = pd.DataFrame(
        {
            "Modelo": control["modelo"],
            "Acierto validación / backtesting": control["acierto_validacion"].map(lambda v: f"{_n(v, 1)} %"),
            "Acierto test": control["acierto_test"].map(lambda v: "—" if pd.isna(v) else f"{_n(v, 1)} %"),
            "Cómo se mide": control["definicion"],
            "Estado": control["estado"],
        }
    )
    fallan = control[~control["estado"].str.startswith("cumple")]
    aviso = (
        "Todos los modelos cumplen el requisito."
        if fallan.empty
        else "**No cumplen:** "
        + "; ".join(f"{f.modelo} ({f.estado})" for f in fallan.itertuples())
        + ". El precio de la luz a 1 año no se usa: está para comparar con el de mañana. Lo demás se enseña como orientativo, con el "
        "aviso, y no cambia el color del mapa; de la generación renovable se usa el total de 12 meses."
    )
    return f"""## Control de acierto (requisito: 85 % ≤ acierto < 99,9 %)

**Acierto** = 100 × (1 − WAPE), con WAPE = Σ|real − previsto| / Σ|real|. Se usa el WAPE y no
100 − MAPE porque el MAPE se dispara en los meses con valores muy bajos: prever 30 GWh renovables en un mes que tuvo 10
cuenta como un 200 % de error. Un acierto de 99,9 % o más se marca como **sospechoso**: casi seguro
indica una fuga de información. `cpd_municipal` no está en la tabla: cuenta CPD en municipios donde casi siempre hay 0, y
responder «ninguno» acertaría más del 99 % sin servir de nada; se juzga con su [examen](../modelos/cpd_municipal.md). Lo mismo
pasa con las [zonas con terremotos](../modelos/sismico.md). El control se ejecuta en cada `python -m cpd.modelos` y avisa en la consola.

![Control de acierto]({figura})

{_tabla(tabla)}

{aviso}
"""


def _miembros(resultado: dict[str, Any]) -> str:
    """« (modelo A, modelo B…)» si se eligió la combinación; nada si se eligió un modelo solo."""
    if resultado["elegido"] != "combinacion":
        return ""
    return f" ({', '.join(NOMBRES_MODELO.get(m, m) for m in resultado['miembros'])})"


def _seccion_reservas(reservas: dict[str, Any], figura: str) -> str:
    r = reservas["resultado"]
    t = r["metricas"].pivot(index="modelo", columns="particion", values="acierto_pct").sort_values("validacion", ascending=False)
    m = r["metricas"].pivot(index="modelo", columns="particion", values="mae")
    filas = [
        {
            "Modelo": NOMBRES_MODELO.get(mo, mo) + (" **(elegido)**" if mo == r["elegido"] else (" (en la combinación)" if mo in r["miembros"] else "")),
            "Acierto validación": f"{_n(f['validacion'], 1)} %",
            "Acierto test": f"{_n(f['test'], 1)} %",
            "MAE test (puntos)": _n(m.loc[mo, "test"], 1),
        }
        for mo, f in t.iterrows()
    ]
    o = r["origenes"]
    acierto_test = t.loc[r["elegido"], "test"]
    return f"""## Reservas de agua por ámbito hidrográfico (riesgo hídrico, P4)

Reserva de los embalses (% de la capacidad) de los 16 ámbitos del Boletín Hidrológico (MITECO, desde 1987), mes a
mes, 1 año vista. Candidatos: se mantiene el último mes, mismo mes del año anterior, **climatología** (media del mes en
los 10 años anteriores), **anomalía persistente** (climatología + la anomalía actual, que se va diluyendo con un factor
φ por horizonte ajustado con los años anteriores), la misma con un **φ propio de cada cuenca**, y ETS. Se probó también
la lluvia reciente de la cuenca (NASA POWER): no mejoraba y se descartó.

**Transparencia.** El candidato con φ por cuenca se añadió después de una primera ejecución en la que la combinación
elegida (con «último mes») no llegaba al 85 % en test. La elección sigue siendo con la validación, pero el test de las
reservas ya no es del todo independiente. Su acierto, {_n(acierto_test, 1)} %, {'llega' if acierto_test >= 85 else 'no llega'} al 85 %.

![Reservas por ámbito]({figura})

**Figura 4.** Últimos 3 años y previsión a 1 año de cada ámbito.

{_tabla(pd.DataFrame(filas))}

Validación: orígenes {o['origenes_validacion']}. Test: meses {o['meses_test']}. Error en puntos porcentuales de reserva.
"""


def _seccion_temperatura(temperatura: dict[str, Any], figura: str, figura_mensual: str) -> str:
    """Temperatura media por provincia a 1 año: modelos, acierto (y su límite en °C) y efecto en el PUE."""
    from cpd.simulator import pue_estimado

    r, j = temperatura["resultado"], temperatura["resumen"]
    acierto = r["metricas"].pivot(index="modelo", columns="particion", values="acierto_pct").sort_values("validacion", ascending=False)
    mae = r["metricas"].pivot(index="modelo", columns="particion", values="mae")
    filas = [
        {
            "Modelo": NOMBRES_MODELO.get(mo, mo) + (" **(elegido)**" if mo == r["elegido"] else (" (en la combinación)" if mo in r["miembros"] else "")),
            "Acierto validación": f"{_n(f['validacion'], 1)} %",
            "Acierto test": f"{_n(f['test'], 1)} %",
            "MAE validación (°C)": _n(mae.loc[mo, "validacion"], 2),
            "MAE test (°C)": _n(mae.loc[mo, "test"], 2),
        }
        for mo, f in acierto.iterrows()
    ]
    pred = r["predicciones"].query("modelo == @r['elegido']")
    # Error de la media de 12 meses, que es la que entra en el PUE.
    anual = pred.groupby(["particion", "serie", "origen"]).agg(prevision=("prevision", "mean"), real=("real", "mean"), n=("real", "size"))
    anual = anual[anual["n"] == 12]
    mae_anual = (anual["prevision"] - anual["real"]).abs().groupby(level="particion").mean()
    val = pred.query("particion == 'validacion'")
    acierto_kelvin = 100 * (1 - (val["real"] - val["prevision"]).abs().sum() / (val["real"] + 273.15).sum())
    delta_pue = pue_estimado(15 + mae_anual["validacion"], "aire") - pue_estimado(15, "aire")
    provincias = pd.DataFrame.from_dict(j["provincias"], orient="index").sort_values("media_prevista")
    fria, calida = provincias.iloc[0], provincias.iloc[-1]
    pue_entre = pue_estimado(calida["media_prevista"], "aire") - pue_estimado(fria["media_prevista"], "aire")
    cambio = (provincias["media_prevista"] - provincias["media_12m_actual"]).mean()
    sentido = f"{_n(abs(cambio), 1)} °C {'menos' if cambio < 0 else 'más'} que el último año"
    o = r["origenes"]
    return f"""## Temperatura media por provincia (PUE)

Temperatura media mensual (°C) de las 52 provincias (NASA POWER, desde 2015), 1 año vista. Es la variable con la que
el simulador estima el PUE (`simulator.pue_estimado`) y, con él, el consumo, el OPEX y el VAN: según el EDA, el VAN
simulado depende casi solo de ella. Candidatos: los mismos que las reservas (último mes, mismo mes del año anterior,
climatología, anomalía persistente con un φ común y con un φ propio de cada provincia, y ETS) y la combinación de los 3
mejores. Como los datos empiezan en 2015, la climatología usa todos los años anteriores al origen (hasta 10) y se exige
un mínimo de 5 años de historia.

**Cómo leer el acierto.** Es 100 − WAPE con la temperatura en °C. El °C no tiene un cero natural, así que ese porcentaje
depende de la escala: con el mismo error, en kelvin saldría un {_n(acierto_kelvin, 1)} %, que parece casi perfecto sin decir nada
nuevo. Por eso la cifra que manda es el **error en °C** (MAE). El intervalo de la previsión también va en °C (aditivo),
no en porcentaje.

![Temperatura por provincia]({figura})

**Figura 5.** Temperatura media de las 52 provincias: el último año real (azul) y la previsión de los próximos 12 meses
(naranja) con su intervalo 10-90 % (barra).

{_tabla(pd.DataFrame(filas))}

Validación: orígenes {o['origenes_validacion']}. Test: meses {o['meses_test']}.

**Resultado.** Modelo elegido: **{NOMBRES_MODELO.get(r['elegido'], r['elegido'])}**{_miembros(r)}.
Error de un mes: {_n(mae.loc[r['elegido'], 'validacion'], 2)} °C en validación y {_n(mae.loc[r['elegido'], 'test'], 2)} °C en test. Error de la media de 12 meses, que es
la que usa el PUE: **{_n(mae_anual['validacion'], 2)} °C** en validación y {_n(mae_anual.get('test'), 2)} °C en test. Con la fórmula del simulador,
{_n(mae_anual['validacion'], 2)} °C mueven el PUE {_n(delta_pue, 3)} (un PUE de aire es 1,45), poco frente a los {_n(pue_entre, 3)} que separan la
provincia más fría de la más cálida. Previsión: de {_n(fria['media_prevista'], 1)} °C en {fria['nombre']} a {_n(calida['media_prevista'], 1)} °C en
{calida['nombre']}; de media, {sentido}.

![Temperatura mensual]({figura_mensual})

**Figura 6.** Serie mensual de las 4 provincias más frías y las 4 más cálidas según la previsión: últimos 3 años y
previsión a 1 año con su intervalo.
"""


def _seccion_cobertura(cobertura: dict[str, Any], figura: str) -> str:
    """Generación renovable (MWh) por comunidad a 1 año y cobertura renovable de la demanda."""
    r, j = cobertura["resultado"], cobertura["resumen"]
    acierto = r["metricas"].pivot(index="modelo", columns="particion", values="acierto_pct").sort_values("validacion", ascending=False)
    filas = [
        {
            "Modelo": NOMBRES_MODELO.get(mo, mo) + (" **(elegido)**" if mo == r["elegido"] else (" (en la combinación)" if mo in r["miembros"] else "")),
            "Acierto validación (mes a mes)": f"{_n(f['validacion'], 1)} %",
            "Acierto test (mes a mes)": f"{_n(f['test'], 1)} %",
        }
        for mo, f in acierto.iterrows()
    ]
    ccaa = pd.DataFrame.from_dict(j["ccaa"], orient="index").dropna(subset=["cobertura_prevista_pct"]).sort_values("cobertura_prevista_pct", ascending=False)
    tabla = pd.DataFrame(
        {
            "Comunidad": ccaa["nombre"],
            "Renovable último año (GWh)": (ccaa["renovable_12m_mwh"] / 1e3).map(lambda v: _n(v, 0)),
            "Demanda último año (GWh)": (ccaa["demanda_12m_mwh"] / 1e3).map(lambda v: _n(v, 0)),
            "Cobertura último año": ccaa["cobertura_actual_pct"].map(lambda v: f"{_n(v, 0)} %"),
            "Cobertura prevista": ccaa["cobertura_prevista_pct"].map(lambda v: f"{_n(v, 0)} %"),
        }
    )
    por_encima = ", ".join(ccaa.loc[ccaa["cobertura_prevista_pct"] > 100, "nombre"])
    o = r["origenes"]
    return f"""## Cobertura renovable por comunidad autónoma

Cuánta energía renovable genera cada comunidad frente a la que consume: **cobertura = generación renovable / demanda**.
Por encima del 100 %, la comunidad genera en renovables más de lo que consume: hay energía verde de sobra para un CPD
nuevo. La generación renovable (MWh, REData) se prevé con estacionales, anomalía persistente, ETS (también sobre el
logaritmo) y, desde el 18/11/2026, la **suma de tecnologías**: solar, eólica, hidráulica y resto se prevén por separado
(cada una con su estacionalidad y su tendencia) y se suman. La demanda, con su propio modelo (arriba). Comunidades por encima del 100 %: {por_encima}.

{_tabla(pd.DataFrame(filas))}

Validación: orígenes {o['origenes_validacion']}. Test: meses {o['meses_test']}. **Total de 12 meses** (la cifra que entra en
la cobertura): **{_n(j['acierto_anual_validacion'], 1)} %** en validación y **{_n(j['acierto_anual_test'], 1)} %** en test. El mes a mes depende del viento, la
lluvia y el sol de cada mes y se enseña solo como orientativo.

![Cobertura renovable]({figura})

**Figura 9.** Cobertura renovable de cada comunidad: último año real (azul) y previsión de los próximos 12 meses
(naranja). La línea discontinua marca el 100 %. La demanda de la península termina en junio de 2026 (ver limitaciones),
así que los dos periodos de 12 meses no coinciden del todo.

{_tabla(tabla)}
"""


def _seccion_operacion(operacion_res: dict[str, Any], figura: str) -> str:
    """Operación del CPD de referencia a 1 año (A3): consumo, emisiones, agua y reserva del ámbito por provincia."""
    j, bt = operacion_res["resumen"], operacion_res["backtesting"]
    tabla = operacion_res["tabla"].copy()
    tabla["nombre"] = tabla["codigo_provincia"].map(lambda c: operacion_res["nombres"].get(c, {}).get("nombre", c))
    menos, mas = tabla.nsmallest(5, "emisiones_t_previsto"), tabla.nlargest(5, "emisiones_t_previsto")
    lista = lambda d: ", ".join(f"{f.nombre} ({_n(f.emisiones_t_previsto / 1e3, 1)} mil t)" for f in d.itertuples())  # noqa: E731
    pue = tabla["pue_previsto"]
    cpd = j["cpd"]
    regla = (
        " Con la temperatura prevista no mejora de forma significativa a repetir el clima del último año, así que **se publica la\n"
        "operación con el clima real de los últimos 12 meses** (regla «o significativo, o la referencia»)." if j.get("usa_referencia") else ""
    )
    return f"""## Operación del CPD a 1 año (sostenibilidad operativa, objetivo A3)

Encadena los modelos anteriores con las fórmulas del simulador para un CPD de referencia ({_n(cpd['potencia_ti_mw'], 0)} MW de TI,
carga {_n(100 * cpd['factor_carga'], 0)} %, refrigeración por {cpd['tipo_refrigeracion']}): la **temperatura media prevista** de la provincia da el
PUE y el consumo, y el **% renovable real** de su comunidad en los últimos 12 meses da las emisiones si el CPD se abastece
con el mix de generación de esa comunidad ({_n(j['factor_emision_t_mwh'], 2)} t CO2 por MWh no renovable). El mercado eléctrico es único, así que
usar el mix de la comunidad es una aproximación (recomendación, no viene de clase). También se da la reserva mínima
prevista de los embalses del ámbito en los próximos 12 meses.

**Validación de punta a punta** ({j['origenes']} orígenes de validación, {bt['provincias']} provincias): el consumo del año siguiente
acierta un **{_n(j['acierto_consumo'], 1)} %**.{regla} El consumo acierta tanto porque el PUE apenas cambia con la temperatura en la fórmula del simulador (de {_n(pue.min(), 3)} a {_n(pue.max(), 3)}
entre provincias); no hay fuga de información: el dato real de cada año no se usa para prever ese año.

![Emisiones del CPD]({figura})

**Figura 10.** Emisiones anuales del CPD de referencia en cada provincia: con la temperatura del último año (azul) y con la
prevista (naranja).

Menos emisiones previstas: {lista(menos)}. Más: {lista(mas)}.
"""


def _seccion_impacto(impacto: dict[str, Any], figura: str) -> str:
    """Impacto del CPD sobre los recursos locales (P2): electricidad, red y agua de su comunidad."""
    j, tabla = impacto["resumen"], impacto["tabla"].copy()
    tabla["nombre"] = tabla["codigo_provincia"].map(lambda c: impacto["nombres"].get(c, {}).get("nombre", c))
    mayor = tabla.nlargest(4, "pct_demanda_ccaa")
    red = tabla[tabla["pct_capacidad_disponible"] >= 50].sort_values("pct_capacidad_disponible", ascending=False)
    sin_red = tabla[tabla["sin_capacidad_libre"]]
    lista = lambda d, col, dec: ", ".join(f"{f.nombre} ({_n(getattr(f, col), dec)} %)" for f in d.itertuples())  # noqa: E731
    med = tabla[["pct_demanda_ccaa", "habitantes_eq_electricidad", "pct_agua_ccaa", "habitantes_eq_agua"]].median()
    return f"""## Impacto del CPD sobre los recursos locales (pregunta P2)

No hay consumo eléctrico ni de agua abierto por municipio o provincia, así que el impacto del CPD de referencia se mide
frente a lo que sí se publica por **comunidad**. Código: `src/cpd/impacto_local.py`. Es un
cálculo con **datos reales** de los últimos 12 meses, no un modelo.

- **Electricidad:** consumo anual del CPD (temperatura de los últimos 12 meses → PUE) frente a la demanda de su comunidad
  en los últimos 12 meses.
- **Red:** potencia máxima del CPD (potencia TI × PUE) frente a la capacidad de acceso **libre** para nueva demanda en su
  comunidad (Red Eléctrica).
- **Agua:** agua anual del CPD frente al agua registrada y distribuida por la red pública de su comunidad (INE,
  «Estadística sobre el suministro y saneamiento del agua», {j['anio_agua']}; dato nuevo, tabla 53447). Ceuta y Melilla se
  publican juntas.
- **Habitantes equivalentes:** consumo del CPD entre el consumo por habitante de su comunidad (todos los usos: hogares,
  industria y servicios). Es una comparación de escala, no un número de hogares.

![Impacto local]({figura})

**Figura 17.** Impacto del CPD de referencia por comunidad (media de sus provincias). Las barras que se salen
de la escala llevan «▸».

En la provincia mediana el CPD supondría el **{_n(med['pct_demanda_ccaa'], 1)} %** de la electricidad de su comunidad (como
{_n(med['habitantes_eq_electricidad'], 0)} habitantes) y el **{_n(med['pct_agua_ccaa'], 2)} %** de su agua (como {_n(med['habitantes_eq_agua'], 0)} habitantes): el recurso que más
pesa es la electricidad, no el agua. Mayor peso eléctrico: {lista(mayor, 'pct_demanda_ccaa', 1)} (sistemas pequeños o aislados).
Red casi llena (≥ 50 % de la capacidad libre): {lista(red, 'pct_capacidad_disponible', 0) or 'ninguna'}. Sin capacidad libre (0 MW):
{', '.join(sin_red['nombre']) or 'ninguna'}; ahí el CPD no cabe hoy en la red de acceso de su comunidad.
"""


def _seccion_estacionariedad(est: dict[str, Any], figura: str) -> str:
    """Estacionariedad (I51), diferencias (I52) y winsorizing (I58): técnicas de clase aplicadas y medidas."""
    nombres = {"nivel": "Nivel (MWh)", "log": "Logaritmo", "dif_estacional_log": "Diferencia estacional Δ₁₂ log", "dif_doble_log": "Doble diferencia Δ₁ Δ₁₂ log"}
    filas = [
        {
            "Forma": nombres.get(f.forma, f.forma), "Estacionarias (ADF, p < 0,05)": f"{int(f.estacionarias)} de {int(f.series)}",
            "p mediano": "< 0,001" if f.p_mediana < 0.001 else _n(f.p_mediana, 3),
            "Deriva de la media anual": _n(f.deriva_mediana, 2), "Varianza máx./mín. por año": _n(f.ratio_varianza_mediano, 2),
        }
        for f in est["por_forma"].itertuples()
    ]
    return f"""## Técnicas de clase: estacionariedad, diferencias y winsorizing (I51, I52, I58)

**Estacionariedad (I51, C4 p.16).** Una serie es estacionaria si su media y su varianza no cambian con el tiempo. Se
comprueba con el criterio de la clase (media y desviación de cada año) y con el test **ADF** (Dickey-Fuller aumentado;
recomendación, no viene de clase) en la demanda mensual de las comunidades, 2015-2025, sin meses imputados. Código:
`src/cpd/modelos/estacionariedad.py`.

{_tabla(pd.DataFrame(filas))}

«Deriva de la media anual»: rango de las medias de cada año dividido por la desviación de toda la serie (cerca de 0 =
media estable). En nivel y en logaritmo **ninguna** comunidad es estacionaria (tendencia y estacionalidad); la diferencia
estacional quita la estacionalidad pero no del todo la tendencia (choques de 2020 y 2022); la **doble diferencia** es
estacionaria en **todas**. Por eso los modelos trabajan con el crecimiento frente al mismo mes del año anterior
(`f_desv_12m` del Ridge, `estacional_tendencia`) y se evalúan con backtesting.

![Estacionariedad]({figura})

**Figura 21.** Demanda de {est['nombre_ejemplo']} en sus cuatro formas, con la media de cada año (naranja) ± una desviación.

**Modelo sobre diferencias (I52, C4 p.7 y 17).** Se probó un AR(1) sobre la diferencia estacional del logaritmo
(`anual._ar_diferencias`, SARIMA(1,0,0)(0,1,0)₁₂ con constante) como candidato más de la demanda: por sí solo acierta
96,1 % en validación y 95,0 % en test, como el estacional y el Ridge, pero entra en los 3 mejores por 0,003 puntos de
MAPE, desplaza al Ridge y la combinación empeora un poco (MAPE de validación 3,93 % frente a 3,90 %). No se usa
(prueba del 18/11/2026; se repite con `candidatos_demanda(serie, con_diferencias=True)`).

**Winsorizing (I58, C4 p.8).** El modelo municipal tiene un candidato con winsorizing (`poisson_winsor`): recorta cada
variable a sus percentiles 1 y 99, calculados **solo con el entrenamiento** de cada año. El resultado está en la
[ficha del modelo](../modelos/cpd_municipal.md).
"""


def _seccion_escenarios(esc: dict[str, Any], figura: str) -> str:
    """Demanda a 10 años (P5): escenarios con la red otorgada y en trámite, sin modelo de previsión."""
    j = esc["json"]
    f = j["final"]
    ccaa = pd.DataFrame.from_dict(j["ccaa"], orient="index").sort_values("pct_otorgada", ascending=False)
    top = ", ".join(f"{r.ccaa} ({_n(r.pct_otorgada, 0)} %)" for r in ccaa.head(4).itertuples())
    real, historia = j["ultimo_real"], j["historia"]
    linea = lambda k: f"{_n(f[k]['demanda_twh'], 0)} TWh ({'+' if f[k]['cambio_pct'] >= 0 else ''}{_n(f[k]['cambio_pct'], 0)} %)"  # noqa: E731
    reals = [k for k in f if k.startswith("otorgada_")]
    return f"""## Demanda de España a 10 años: escenarios, no previsión (P5)

**No hay modelo a 10 años.** Hubo uno hasta el 12/12/2026: en el backtesting histórico no superó a «la demanda no
cambia» (p = 0,159) y publicaba esa misma línea plana, así que se quitó ([por qué](seleccion_modelos.md)). España consumió
{_n(historia[0]['valor'], 0)} TWh en {historia[0]['anio']} y {_n(real['valor'], 0)} TWh en {real['anio']}. Lo que puede cambiarla no está en el pasado: son los nuevos grandes consumos
(centros de datos, hidrógeno, industria electrificada).

De esos consumos sí hay un dato. Red Eléctrica publica la capacidad de acceso a la red de transporte ya **otorgada**
(**{_n(j['otorgada_mw'], 0)} MW** en España) y la que está **en trámite** (**{_n(j['pendiente_mw'], 0)} MW**). Usada al {_n(100 * j['factor_utilizacion'], 0)} % (factor de carga del CPD
de referencia), la otorgada serían **{_n(j['otorgada_twh_anio'], 0)} TWh al año**: la mitad de la demanda actual.
Código: `src/cpd/modelos/escenarios.py`.

No hay dato abierto de cuánto de lo otorgado llega a consumir (Red Eléctrica solo publica el último mes), así que se
dan **escenarios** con supuestos a la vista (`config/settings.yaml → escenarios_demanda`, a calibrar; recomendación, no
viene de clase), con la capacidad entrando de forma lineal en 10 años. **No es una previsión**: no tiene acierto que medir.

![Escenarios de demanda]({figura})

**Figura 19.** (a) Demanda de España: real y escenarios. (b) Energía de la red
otorgada y en trámite de cada comunidad frente a su demanda actual.

En {j['anio_final']}: sin nuevos consumos {linea('sin_nuevos')}; {'; '.join(f"con el {k.removeprefix('otorgada_')} % de lo otorgado {linea(k)}" for k in reals)}; techo (otorgada y en trámite enteras)
{linea('techo')}. Por comunidad, lo otorgado pesa más en {top}: en **Aragón** la red concedida equivale a más de dos veces su
demanda actual, la huella de los centros de datos anunciados allí. La capacidad incluye todos los grandes consumos,
no solo CPD.
"""


def _seccion_socioeconomico(socio: dict[str, Any], figura: str) -> str:
    """Impacto socioeconómico (E39-E41): empleo, inversión inducida y PIB con las tablas input-output del INE."""
    j = socio["json"]
    c, o = j["construccion"], j["operacion"]
    nombres = socio["ramas"].set_index("codigo")["nombre"] if "ramas" in socio else pd.Series(dtype=str)
    corto = lambda k: (str(nombres.get(k, f"producto {k}")).split(";")[0].split(",")[0]).lower()  # noqa: E731
    reparto = ", ".join(f"{corto(k)} {_n(100 * v, 0)} %" for k, v in j["reparto_capex"].items())
    prov = pd.DataFrame.from_dict(j["provincias"], orient="index")
    mas, menos = prov.nlargest(4, "pct_pib"), prov.nsmallest(3, "pct_pib")
    lista = lambda d: ", ".join(f"{f.nombre} ({_n(f.pct_pib, 2)} %)" for f in d.itertuples())  # noqa: E731
    cu = o["cuentas_meur"]
    return f"""## Impacto socioeconómico: empleo, inversión inducida y PIB (E39-E41)

Modelo **input-output de Leontief (tipo I)** con las **Tablas Input-Output 2022 del INE** (Revisión Estadística 2024;
dato nuevo): la matriz inversa **interior** de Leontief da la producción española que genera cada euro de demanda, y el
empleo (puestos equivalentes a tiempo completo) y el VAB por euro producido de cada rama la pasan a empleos y VAB.
Es el método estándar de la contabilidad nacional para efectos indirectos (recomendación, no viene de clase). Código:
`src/cpd/modelos/socioeconomico.py`.

- **Construcción (una vez):** el CAPEX del CPD de referencia ({_n(c['inversion_meur'], 0)} M€) repartido por productos
  ({reparto}; **supuesto a calibrar** en `config/settings.yaml`). A cada producto se le quita su cuota de importación
  real: de los {_n(c['inversion_meur'], 0)} M€ se quedan en España **{_n(c['en_espana_meur'], 0)} M€** (la mitad del equipo eléctrico y de la maquinaria se importa).
  Genera **{_n(c['empleo_anio'], 0)} empleos-año**, {_n(c['produccion_meur'], 0)} M€ de producción (**inversión inducida**, E40) y {_n(c['vab_meur'], 0)} M€ de VAB.
- **Operación (cada año):** **{_n(o['directo']['empleo_etc'], 0)} empleos directos** (plantilla del simulador) y **{_n(o['indirecto']['empleo_etc'], 0)} indirectos** en los
  proveedores de electricidad, agua y mantenimiento: **{_n(o['empleo_total'], 0)} empleos** (multiplicador ×{_n(o['multiplicador_empleo'], 1)}). VAB directo
  {_n(o['directo']['vab_meur'], 1)} M€ (ingresos {_n(cu['ingresos'], 1)} M€ − compras {_n(cu['compras'], 1)} M€, con las fórmulas del VAN) e indirecto {_n(o['indirecto']['vab_meur'], 1)} M€: **{_n(o['vab_total_meur'], 1)} M€ al año**.
- **PIB (E41):** no hay PIB municipal; el VAB directo se compara con el PIB de cada provincia (INE, Contabilidad
  Regional, {j['anio_pib']}). Pesa más en las provincias pequeñas: {lista(mas)}; menos en {lista(menos)}.

![Impacto socioeconómico]({figura})

**Figura 18.** (a) Empleo de la construcción por producto (empleos-año). (b) Empleo de un año de operación: plantilla
del CPD (azul) y proveedores (naranja). (c) VAB directo del CPD sobre el PIB de las 15 provincias donde más pesa.

**Límites.** Es un cálculo con coeficientes medios nacionales de 2022, no una previsión: no tiene acierto que medir
con backtesting. Tipo I (no incluye el gasto de los salarios, tipo II). El empleo indirecto y el de la obra se reparten
por toda España (proveedores), así que no se comparan con el paro de la provincia; solo los {_n(o['directo']['empleo_etc'], 0)} empleos directos
(en Soria serían el {_n(prov.loc['42', 'pct_paro_directo'], 1) if '42' in prov.index else '—'} % de su paro registrado, {j['mes_paro']}).
"""


def ficha_cpd_municipal(resultado: dict[str, Any], figuras: dict[str, str], fecha: str) -> str:
    """Model card de `cpd_municipal` (`docs/modelos/cpd_municipal.md`): validación, examen con CPD reales y por qué falla."""
    r, examen, validacion = resultado["resumen"], resultado["examen"], resultado["validacion"]
    datos, periodos, tope = r["datos"], r["periodos"], r["tope"]
    nombre = lambda m: NOMBRES_MODELO.get(m, m)  # noqa: E731
    entero = lambda v: _n(v, 0)  # noqa: E731
    v = validacion["metricas"]
    tabla_validacion = pd.DataFrame({
        "Modelo": v["modelo"].map(nombre),
        "Devianza de Poisson (×1000)": v["devianza_x1000"].map(lambda x: _n(x, 2)),
        "ROC-AUC": v["roc_auc"].map(lambda x: _n(x, 3)),
        "Precisión media": v["precision_media"].map(lambda x: _n(x, 3)),
        "CPD nuevos en el 1 % de municipios más altos": v["captura_top1pct_pct"].map(lambda x: f"{_n(x, 1)} %"),
    })
    m = examen["metricas"]
    tabla_examen = pd.DataFrame({
        "Zona": m["zona"], "Orden": m["modelo"].map(nombre), "CPD nuevos": m["cpd_nuevos"].map(entero), "Municipios": m["municipios"].map(entero),
        f"En los {tope} primeros": m["captura_top50_pct"].map(lambda x: f"{_n(x, 1)} %"),
        f"Al azar ({tope})": m["azar_top50_pct"].map(lambda x: f"{_n(x, 1)} %"),
        "En los 200 primeros": m["captura_top200_pct"].map(lambda x: f"{_n(x, 1)} %"),
        "Precisión media": m["precision_media"].map(lambda x: _n(x, 3)), "ROC-AUC": m["roc_auc"].map(lambda x: _n(x, 3)),
    })
    i = examen["intervalos"]
    tabla_intervalos = pd.DataFrame({
        "Zona": i["zona"], "Frente a": i["referencia"].map(nombre), "Diferencia (puntos)": i["diferencia_pp"].map(lambda x: _n(x, 1)),
        "Intervalo 95 %": [f"{_n(a, 1)} a {_n(b, 1)}" for a, b in zip(i["inferior_pp"], i["superior_pp"])],
        "¿Concluyente?": i["concluyente"].map({True: "sí", False: "no"}),
    })
    a = examen["aciertos"]
    tabla_aciertos = pd.DataFrame({
        "Municipio": a["nombre"], "CPD en 2019": a["cpd_2019"].map(entero), "CPD nuevos": a["altas"].map(entero), "Puesto del modelo": a["puesto_modelo"].map(entero),
        "Puesto por población": a["puesto_poblacion"].map(entero), "Por qué": a["motivo"],
    })
    c = examen["campus"]
    tabla_campus = pd.DataFrame({"Municipio": c["nombre"], "Operador": c["operador"], "Habitantes": c["poblacion"].map(entero), "Puesto del modelo": c["puesto_modelo"].map(entero)})
    q = examen["clasificacion"]
    tabla_confusion = pd.DataFrame({
        "Clasificador": q["modelo"].map(nombre), "Aciertos (VP)": q["vp"].map(entero), "Falsas alarmas (FP)": q["fp"].map(entero),
        "No vistos (FN)": q["fn"].map(entero), "Bien descartados (VN)": q["vn"].map(entero),
        "Precision": q["precision"].map(lambda x: f"{_n(100 * x, 1)} %"), "Recall (TPR)": q["recall"].map(lambda x: f"{_n(100 * x, 1)} %"),
        "FPR": q["fpr"].map(lambda x: f"{_n(100 * x, 2)} %"), "F1": q["f1"].map(lambda x: _n(x, 2)), "Exactitud": q["exactitud"].map(lambda x: f"{_n(100 * x, 2)} %"),
    })
    qm, qn = q.iloc[0], q[q["modelo"] == "siempre_no"].iloc[0]
    devianza = v.set_index("modelo")["devianza_x1000"]
    tecnica = lambda m: f"{_n(devianza[m], 2)}"  # noqa: E731
    imp = examen["importancia"]
    tabla_importancia = "" if imp is None else _tabla(pd.DataFrame({
        "Variables": imp["grupo"], "Empeora la previsión al desordenarlas": imp["empeora_pct"].map(lambda x: f"{_n(x, 1)} %")}))
    h = resultado["clasificacion"].head(15)
    tabla_hoy = pd.DataFrame({"Puesto": h["puesto"], "Municipio": h["municipio"], "CPD hoy": h["cpd_actuales"].map(entero), "Altas previstas al año": h["altas_previstas_anio"].map(lambda x: _n(x, 2))})
    espana = m[m["zona"] == "España"].set_index("modelo")["captura_top50_pct"]
    contraste = validacion["contraste"]
    texto_contraste = "El elegido es la propia referencia." if contraste is None else (
        f"Frente a «{nombre(contraste['referencia'])}», yerra un {_n(contraste['mejora_pct'], 1)} % menos "
        f"(t pareada con {entero(contraste['n'])} municipios, p {_texto_p(contraste['p_valor']) if contraste['p_valor'] < 0.001 else '= ' + _texto_p(contraste['p_valor'])}).")
    return f"""# Model card · CPD nuevos por municipio (`cpd_municipal`)

{AVISO.format(fecha=fecha)}

## En una frase

Aprende con los centros de datos de {datos['paises'] - 1} países de Europa dónde aparecen los siguientes y se examina en España con {entero(m.loc[0, 'cpd_nuevos'])} CPD
que no había visto: el {_n(espana[r['modelo']], 1)} % cayó en los {tope} municipios que ponía primero (de {entero(datos['municipios_espana'])}), frente al
{_n(espana['poisson_poblacion'], 1)} % de ordenar por población y al {_n(espana['donde_ya_hay'], 1)} % de la regla «donde ya hay CPD».

## Datos

- Una fila por municipio (LAU 2024 de Eurostat GISCO) y año: {entero(datos['municipios'])} municipios de {datos['paises']} países.
- Etiqueta: nº de CPD que se dan de alta en PeeringDB en el municipio **el año siguiente**. De {entero(datos['cpd'])} CPD de Europa se
  usan {entero(datos['cpd_en_modelo'])}: los demás están en países sin población municipal en GISCO (Reino Unido, Francia, Rusia o Ucrania) o no
  traen coordenadas.
- Clases muy desbalanceadas: solo {entero(datos['municipios_con_cpd'])} de {entero(datos['municipios'])} municipios tienen algún CPD.
- Features: 9 del territorio (población, superficie, densidad, población alrededor y distancia a grandes ciudades) y 6
  del estado del mercado (CPD propios, recientes, cercanos y por habitante del país). Escalado dentro del pipeline (R-7).
- **Sin fuga (R-8):** las variables de CPD solo cuentan los ya registrados en el año de corte; la etiqueta es posterior.

## Cómo se elige y cómo se examina (R-6)

1. **Validación {periodos['validacion']}, en Europa sin España.** Cada año se entrena con los anteriores y se prevé el siguiente. Gana
   el que tiene menos devianza de Poisson (el error propio de un conteo).
2. **Examen {periodos['examen']}.** El elegido se entrena hasta 2019, sin España, y ordena los municipios. Se publica sea cual sea el
   resultado.

Durante el diseño se probaron otras dos formas de plantear el problema (etiqueta fija «tiene CPD» y riesgo anual) y un
prototipo entrenado solo con España, cuyo resultado se vio antes que este examen. El modelo final se eligió solo con la
validación europea, pero el examen español no es del todo ciego para quien lo diseñó.

## Validación

{_tabla(tabla_validacion)}

**Elegido: {nombre(validacion['elegido'])}.** {texto_contraste} La regla solo ordena, no prevé un número: no tiene devianza.

Técnicas de clase probadas sobre la Poisson con todas las variables (devianza {tecnica('poisson')}; menos es mejor): **winsorizing**
(I58) {tecnica('poisson_winsor')}, **polinómica** (I59) {tecnica('poisson_polinomica')} y **frequency encoding** del país (I61) {tecnica('poisson_frecuencia_pais')}. El **target
encoding** del país (I62) es la variable «CPD por habitante del país», que solo cuenta el pasado.

## Examen con CPD reales

![Examen en España]({'../../' + figuras['examen']})

**Figura 1.** Parte de los CPD nuevos de España que cae en los primeros municipios de cada orden.

{_tabla(tabla_examen)}

Diferencia del modelo con cada referencia en los {tope} primeros (bootstrap por municipios, 2.000 repeticiones):

{_tabla(tabla_intervalos)}

**Lectura honesta.** En España el modelo adelanta a la población, pero con {entero(m.loc[0, 'cpd_nuevos'])} CPD nuevos el intervalo toca el cero. Con
la regla «donde ya hay CPD» **empata**, y en el resto de Europa empata con las dos; la regla tiene incluso mejor
precisión media, también en la validación. Lo que ha aprendido es real, pero sencillo: los CPD nuevos van a municipios
grandes donde ya hay otros. Donde no había ninguno acierta poco. Lo que aporta frente a la regla es un número: cuántas
altas se esperan al año en cada municipio.

## El examen como clasificador: matriz de confusión

«Marcar los {tope} primeros municipios» es un clasificador: positivo = tuvo algún CPD nuevo en {periodos['examen']}. Aquí se
cuentan **municipios**, no CPD (una ciudad con varios CPD nuevos es un solo acierto).

![Matriz de confusión y curva ROC]({'../../' + figuras['roc']})

**Figura 2.** Matriz de confusión del modelo y curva ROC de cada orden.

{_tabla(tabla_confusion)}

- **Error de tipo I** (falsa alarma): {entero(qm['fp'])} de los {tope} marcados no han tenido CPD nuevos (todavía). Cuesta poco: estudiar un
  municipio de más.
- **Error de tipo II** (no visto): {entero(qm['fn'])} municipios con CPD nuevos quedaron fuera. Es el caro: se pierde un sitio bueno.
- **Paradoja de la exactitud** [C3 p.23]: responder siempre «no» tiene un {_n(100 * qn['exactitud'], 2)} % de exactitud y no encuentra ni un CPD; el
  modelo tiene un {_n(100 * qm['exactitud'], 2)} %, menos, y encuentra {entero(qm['vp'])}. Por eso aquí no se mira la exactitud.
- **Curva ROC** [C3 p.19]: el AUC es la probabilidad de que un municipio con CPD nuevos quede por delante de uno sin ellos.

## Dónde acierta y dónde falla en España

{_tabla(tabla_aciertos)}

### Campus de hiperescala anunciados: el modelo no los ve

{_tabla(tabla_campus)}

PeeringDB registra centros de interconexión y colocation, que buscan ciudades y redes. Los campus de hiperescala buscan
suelo, potencia y agua en municipios pequeños y casi nunca se registran: el modelo no ha visto ejemplos y no los puede
aprender. Para esos campus manda el score del mapa (red, energía, agua y suelo), no este modelo.

## Qué variables usa

{tabla_importancia}

Cuánto sube la devianza del examen al desordenar cada grupo de variables ({entero(5)} repeticiones). Cerca de 0: no aporta.

## Clasificación de hoy (los 15 primeros)

{_tabla(tabla_hoy)}

Entrenado con toda Europa, España incluida, hasta 2025. Es una ordenación, no una probabilidad de éxito.

## Limitaciones

- La fecha es la del alta en PeeringDB, no la de apertura.
- Solo hay {entero(m.loc[0, 'cpd_nuevos'])} CPD nuevos en el examen español: uno más o menos mueve el resultado {_n(100 / m.loc[0, 'cpd_nuevos'], 0)} puntos.
- La población de fuera de España es la de 2024 en todos los años.
- Los métodos concretos (devianza de Poisson, importancia por permutación, bootstrap) son recomendación (no viene de clase).

## Uso previsto y uso no previsto

- Previsto: contexto en el panel «Modelos» y lista de municipios con más probabilidad de recibir CPD de interconexión.
- No previsto: cambiar la clase de una provincia ni decidir dónde poner un campus de hiperescala.

## Reproducción

`.\\.venv\\Scripts\\python.exe -m cpd.modelos --solo cpd_municipal` (semilla 42; unos 5 minutos). Las tablas `municipios_europa` y
`cpd_europa` salen de `python -m cpd.fuentes.actualizar --historia`. Salidas en `data/curated/modelos/*cpd_municipal*`; modelo en
`models/cpd_municipal.joblib` (fuera de git).
"""


def _tabla_plazos(luz: dict[str, Any]) -> str:
    """Acierto del precio de la luz por plazo: modelo, mejor regla, sin el tiempo y con el tiempo mal previsto."""
    par = lambda f, clave: "—" if f.get(f"{clave}_validacion") is None else f"{_n(f[f'{clave}_validacion'], 1)} / {_n(f[f'{clave}_test'], 1)} %"  # noqa: E731
    filas = []
    for f in luz["horizontes"]:
        c = f["contraste"] or {}
        filas.append({
            "Días vista": str(f["dias"]), "Modelo": NOMBRES_MODELO.get(f["modelo"], f["modelo"]), "Acierto": par(f, "acierto"),
            "Mejor regla sin entrenar": f"{NOMBRES_MODELO.get(f['regla'], f['regla'])}: {par(f, 'regla')}",
            "Sin el tiempo de ese día": par(f, "sin_tiempo"), "Con el tiempo mal previsto": par(f, "con_error"),
            "p-valor": _texto_p(c.get("p_valor")), "¿Gana a la regla?": "sí" if c.get("significativo") else "no",
        })
    return _tabla(pd.DataFrame(filas))


def ficha_precio_luz(r: dict[str, Any], metricas: pd.DataFrame, figura: str, fecha: str) -> str:
    """Model card de `precio_luz` (`docs/modelos/precio_luz.md`): hasta dónde llega el mismo método y para qué sirve."""
    h = {f["dias"]: f for f in r["horizontes"]}
    d, a, ahorro, gas = h[1], h[365], r["ahorro"], r["gas"]
    e = {f["id"]: f for f in ahorro["filas"]}
    nombres = {"perfecto": "Con los precios ya sabidos (el máximo posible)", "modelo": "**Modelo**", "modelo_con_error": "Modelo con el tiempo mal previsto",
               "fin_de_semana": "Regla: de miércoles y jueves a sábado y domingo", "modelo_sin_tiempo": "Modelo sin el tiempo de cada día",
               "semana_pasada": "Regla: el orden de la semana pasada"}
    tabla_ahorro = pd.DataFrame([{
        "Cómo se eligen los días": nombres[k], "Validación (€/MWh movido)": _n(e[k]["validacion"], 1), "Prueba (€/MWh movido)": _n(e[k]["test"], 1),
        "Parte del máximo": f"{_n(e[k]['pct_posible_validacion'], 0)} / {_n(e[k]['pct_posible_test'], 0)} %"} for k in nombres])
    tabla_gas = pd.DataFrame([{
        "Días vista": str(g["dias"]), "Modelo": f"{_n(g['acierto_validacion'], 1)} / {_n(g['acierto_test'], 1)} %",
        "Mejor regla": f"{_n(g['regla_validacion'], 1)} / {_n(g['regla_test'], 1)} %",
        "¿Gana a la regla?": "sí" if (g["contraste"] or {}).get("significativo") else "no"} for g in gas])
    candidatos = metricas[metricas["horizonte_dias"].isin([1, 365])].pivot(index="modelo", columns=["horizonte_dias", "particion"], values="acierto_pct")
    tabla_candidatos = pd.DataFrame([{
        "Candidato": NOMBRES_MODELO.get(m, m), "Mañana (validación)": f"{_n(f[(1, 'validacion')], 1)} %", "Mañana (prueba)": f"{_n(f[(1, 'test')], 1)} %",
        "A 1 año (validación)": f"{_n(f[(365, 'validacion')], 1)} %", "A 1 año (prueba)": f"{_n(f[(365, 'test')], 1)} %"}
        for m, f in candidatos.sort_values((1, "validacion"), ascending=False).iterrows()])
    ej, v, t = ahorro["ejemplo"], r["periodos"]["validacion"], r["periodos"]["test"]
    ultimo = max((f["dias"] for f in r["horizontes"] if (f["contraste"] or {}).get("significativo")), default=0)
    return f"""# Model card · Precio de la luz (`precio_luz`)

{AVISO.format(fecha=fecha)}

## En una frase

**El mismo método, con los mismos datos, acierta mucho para mañana y no sirve a un año.** Para mañana acierta un
**{_n(d['acierto_validacion'], 1)} %** en validación y un **{_n(d['acierto_test'], 1)} %** en la prueba (la mejor regla: {_n(d['regla_validacion'], 1)} y {_n(d['regla_test'], 1)} %). A un año, un
{_n(a['acierto_validacion'], 1)} % y un {_n(a['acierto_test'], 1)} %, y no gana a una media reciente (p = {_texto_p((a['contraste'] or {}).get('p_valor'))}).

![Acierto por plazo y últimos 90 días](../../{figura})

## Hasta dónde llega

Cifras en validación / prueba. El modelo gana a la mejor regla hasta **{ultimo} días vista**, justo hasta donde llega la previsión del tiempo.

{_tabla_plazos(r)}

## Por qué funciona para mañana

- **El tiempo.** Con viento y sol hay mucha electricidad barata. Sin el tiempo del día previsto, el acierto baja de {_n(d['acierto_validacion'], 1)} a
  {_n(d['sin_tiempo_validacion'], 1)} % en validación y de {_n(d['acierto_test'], 1)} a {_n(d['sin_tiempo_test'], 1)} % en la prueba: casi lo mismo que repetir el precio de hoy.
- **El calendario.** Los fines de semana y festivos se consume menos y la luz baja.
- **El gas no añade nada para mañana.** Sin él, el acierto es {_n(r['sin_gas']['validacion'], 1)} / {_n(r['sin_gas']['test'], 1)} %: el precio de hoy ya lo lleva dentro.

## Por qué falla a un año

Para saber el precio de un día hay que saber el tiempo de ese día y el precio del gas. El tiempo no se conoce con un año de
antelación, y **el gas tampoco se deja prever**: se probó con su propia historia, la temperatura y la época del año.

{_tabla(tabla_gas)}

El gas enseña otra cosa: para mañana acierta más de un 96 % y aun así **no vale nada**, porque repetir el precio de hoy
acierta lo mismo. Un porcentaje alto solo significa algo al lado de su referencia.

## Para qué le sirve a un CPD

Cada domingo se prevén los 7 días siguientes y el trabajo que puede esperar pasa de los 2 días más caros a los 2 más
baratos. Ahorro por cada MWh movido, calculado con los precios reales ({ahorro['semanas_validacion']} semanas de validación y {ahorro['semanas_test']} de prueba):

{_tabla(tabla_ahorro)}

El modelo gana a la regla del fin de semana con p {_texto_p(ahorro['p_valor_fin_de_semana']) if ahorro['p_valor_fin_de_semana'] < 0.001 else '= ' + _texto_p(ahorro['p_valor_fin_de_semana'])} (t pareada por semana). **Ejemplo:** si el CPD de referencia
({_n(ej['consumo_diario_mwh'], 0)} MWh al día) pudiera mover un {_n(ej['pct_movible'], 0)} % de su consumo, ahorraría unos **{_n(ej['eur_anio'] / 1e3, 0)} mil € al año**
({_n(ej['eur_anio_con_error'] / 1e3, 0)} mil con el tiempo mal previsto). El {_n(ej['pct_movible'], 0)} % es un **supuesto a calibrar**: vale para copias o entrenamiento de IA,
no para un CPD que alquila espacio, donde la carga la deciden los clientes. Este ahorro **no está en el VAN del mapa**.

## Datos y candidatos

{_n(r['datos']['dias'], 0)} días de precio ({r['datos']['desde']} a {r['datos']['hasta']}) y {r['datos']['variables']} variables: precio reciente (REData/OMIE), gas (MIBGAS), viento, sol,
temperatura y lluvia de la península (NASA POWER, ponderados por dónde hay eólica, solar y gente), parte solar, eólica e
hidráulica de la generación y calendario. El modelo aprende **cuánto se separa el precio de su media reciente**.

{_tabla(tabla_candidatos)}

Se elige el mejor de la validación ({v[0]} a {v[1]}), reentrenando cada trimestre solo con el pasado. La prueba ({t[0]} a
{t[1]}) no se usa para elegir.

## Limitaciones

- **El tiempo es el que hizo de verdad, no el previsto.** No guardamos las previsiones meteorológicas pasadas. Por eso se
  repite el examen con un tiempo equivocado a propósito (la mitad de lo que se falla suponiendo que hará el mismo tiempo
  que hoy): el acierto para mañana queda en {_n(d['con_error_validacion'], 1)} / {_n(d['con_error_test'], 1)} %.
- El mercado publica el precio de mañana hoy sobre las 13 h. La utilidad está en los días siguientes, que no publica nadie.
- Usa el precio medio del día, no el de cada hora. Con precios por horas se podría mover carga dentro del día.
- Es el precio del mercado, sin peajes, impuestos ni el contrato de cada empresa.

## Uso previsto y uso no previsto

Previsto: elegir qué días hacer el trabajo que puede esperar. **No previsto:** estimar el VAN o la factura de los próximos
años. El mapa sigue usando el precio real de los últimos 12 meses.

## Reproducción

`.\\.venv\\Scripts\\python.exe -m cpd.modelos --solo precio_luz` (semilla 42; unos 6 minutos). Código: `src/cpd/modelos/precio_luz.py`.
Salidas: `data/curated/modelos/precio_luz.json`, `metricas_precio_luz.csv`, `previsiones_precio_luz.csv` y `ahorro_precio_luz.csv`.
"""


def ficha_sismico(r: dict[str, Any], contraste: dict[str, Any], figura: str, fecha: str) -> str:
    """Model card de `sismico` (`docs/modelos/sismico.md`): examen por zonas, calibración y comparación con la norma."""
    nombre = lambda m: NOMBRES_MODELO.get(m, m)  # noqa: E731
    m = pd.DataFrame(r["metricas"]).pivot(index="modelo", columns="particion", values=["roc_auc", "log_loss_x1000", "captura_top_pct"])
    tabla = pd.DataFrame([{
        "Modelo": nombre(i) + (" **(elegido)**" if i == r["modelo"] else ""), "Log-loss ×1000 (validación / prueba)": f"{_n(f[('log_loss_x1000', 'validacion')], 1)} / {_n(f[('log_loss_x1000', 'test')], 1)}",
        "ROC-AUC": f"{_n(f[('roc_auc', 'validacion')], 3)} / {_n(f[('roc_auc', 'test')], 3)}",
        f"Zonas con terremoto entre las {r['tope']} primeras": f"{_n(f[('captura_top_pct', 'validacion')], 0)} / {_n(f[('captura_top_pct', 'test')], 0)} %"}
        for i, f in m.sort_values(("log_loss_x1000", "validacion")).iterrows()])
    ventanas = pd.DataFrame([{"12 meses": f"{w['desde']} a {w['hasta']}" + (" (prueba)" if w["particion"] == "test" else ""), "Zonas con terremoto": w["celdas_con_terremoto"],
                              "AUC del modelo": _n(w["auc_modelo"], 3), "AUC de la regla": _n(w["auc_referencia"], 3), "Menos error": f"{_n(w['mejora_pct'], 1)} %"} for w in r["ventanas"]])
    calibracion = pd.DataFrame([{"Probabilidad que dio": f"{c['desde_pct']}-{c['hasta_pct']} %", "Zonas": _n(c["celdas"], 0), "Media prevista": f"{_n(c['prevista_pct'], 1)} %",
                                 "Tuvieron alguno": f"{_n(c['observada_pct'], 1)} %"} for c in r["calibracion"]])
    provincias = pd.DataFrame([{"Provincia": p["nombre"], "Probabilidad de alguno": f"{_n(p['prob_pct'], 0)} %", "Superficie en zona tranquila": f"{_n(p['pct_tranquila'], 0)} %",
                                "Norma NCSE-02 (g)": _n(p["aceleracion_g"], 2)} for p in r["provincias"][:15]])
    importancia = pd.DataFrame([{"Grupo de variables": i["grupo"], "Empeora al barajarlo": f"{_n(i['empeora_pct'], 1)} %"} for i in r["importancia"]])
    d, per = r["datos"], r["periodos"]
    ganadas = sum(w["mejora_pct"] > 0 for w in r["ventanas"])
    test = m.loc[r["modelo"]]
    tiembla = 100 * sum(w["celdas_con_terremoto"] for w in r["ventanas"]) / (len(r["ventanas"]) * d["celdas_espana"])
    exagera = all(c["prevista_pct"] > c["observada_pct"] for c in r["calibracion"])
    lectura = "El orden es bueno, pero el modelo exagera un poco en todos los grupos: conviene leer la probabilidad como un máximo." if exagera else "Cuanto más se parecen las dos últimas columnas, más creíble es la probabilidad."
    return f"""# Model card · Zonas con terremotos (`sismico`)

{AVISO.format(fecha=fecha)}

## En una frase

Dice qué zonas de unos 25 km tendrán algún terremoto de magnitud {_n(r['magnitud'], 0)} o más en 12 meses, con un **{_n(contraste['mejora_pct'], 1)} % menos de error** que la
mejor regla sencilla (p {_texto_p(contraste['p_valor']) if contraste['p_valor'] < 0.001 else '= ' + _texto_p(contraste['p_valor'])}) y mejor en **{ganadas} de las {len(r['ventanas'])} ventanas** examinadas.

![Examen y calibración](../../{figura})

## Por qué ahora sí

La versión anterior, retirada el 12/12/2026, aprendía de 52 provincias al año y acertaba poco más que la historia de cada
una. Esta usa la posición de cada terremoto: {_n(d['celdas'], 0)} celdas de 0,25° y {_n(d['filas'], 0)} ejemplos. Sirve para **elegir la zona dentro de la
provincia**; para la provincia entera, la historia ya bastaba.

## Datos

- {_n(d['terremotos'], 0)} terremotos del EMSC ({d['desde']} a {d['hasta']}), de ellos {_n(d['terremotos_m3'], 0)} de magnitud {_n(r['magnitud'], 0)} o más. El {_n(100 * d['terremotos_la_palma'] / d['terremotos_m3'], 0)} % de estos
  son de la erupción de La Palma (septiembre-diciembre de 2021).
- Aprende de la península ibérica, el norte de África y Canarias; se examina solo en las **{_n(d['celdas_espana'], 0)} zonas con suelo español**.
- El tiempo se corta en ventanas de 12 meses que acaban el último día con datos. Cada ventana solo mira las anteriores.

## Candidatos

{_tabla(tabla)}

**Log-loss:** error de una probabilidad; castiga más estar muy seguro y fallar. **ROC-AUC:** si se toma una zona que tembló y otra que
no, con qué frecuencia el modelo pone más alta la primera ({_n(test[('roc_auc', 'test')], 2)} en la prueba). No se da un % de acierto: en 12 meses solo
tiembla el {_n(tiembla, 0)} % de las zonas, y decir siempre «no» acertaría un {_n(100 - tiembla, 0)} % sin servir de nada.

## Ventana a ventana

{_tabla(ventanas)}

La regla es «{nombre(r['referencia']).lower()}». En el orden de las zonas las dos se parecen; donde más gana el modelo es en **dar una probabilidad más ajustada**.

## ¿Se puede creer la probabilidad?

{_tabla(calibracion)}

{lectura}

## Qué mira

{_tabla(importancia)}

Lo que pesa son los terremotos de alrededor. La historia de la propia zona no añade nada más, porque la densidad a 15 km ya la contiene.

## Los próximos 12 meses ({per['prevision'][0]} a {per['prevision'][1]})

Zona tranquila: menos de un {_n(100 * r['prob_tranquila'], 0)} % de probabilidad (supuesto). Las 15 provincias con más probabilidad:

{_tabla(provincias)}

Comparada con la norma oficial, la probabilidad por provincia ordena parecido (Spearman {_n(r['spearman_norma'], 2)}) sin haberla visto.

## Limitaciones

- **No predice terremotos**: ni el día, ni la fuerza. Dice dónde son más frecuentes los pequeños.
- Un terremoto de magnitud 3 se nota, pero no daña un edificio. El peligro para la obra lo mide la norma NCSE-02, que es la que usa el mapa.
- Las zonas vecinas se parecen y no son casos independientes: por eso el contraste compara ventanas completas, no zonas.
- Desde 2015 solo hay {_n(d['terremotos_m5'], 0)} de magnitud 5 o más en toda la zona estudiada: no se puede aprender ni comprobar nada sobre ellos.
- La probabilidad de una provincia cuenta los epicentros dentro de su territorio. En Ceuta y Melilla sale muy baja porque son
  muy pequeñas, no porque no noten los terremotos de alrededor.

## Uso previsto y uso no previsto

Previsto: comparar zonas dentro de una provincia antes de pedir un estudio del terreno. **No previsto:** calcular la
estructura del edificio ni cambiar la clase de una provincia.

## Reproducción

`.\\.venv\\Scripts\\python.exe -m cpd.modelos --solo sismico` (semilla 42; menos de un minuto). Código: `src/cpd/modelos/sismico.py`. La tabla
`terremotos` sale de `python -m cpd.fuentes.actualizar --historia`. Salidas: `data/curated/modelos/sismico.json`, `metricas_sismico.csv`,
`sismico_celdas.csv` y `sismico_provincia.csv`.
"""


def informe_metricas(anual: dict[str, Any], municipal: dict[str, Any], luz: dict[str, Any], sismico: dict[str, Any], fecha: str,
                     contrastes: dict[str, Any] | None = None) -> str:
    """Métricas de todos los modelos y baselines (`docs/analisis/metricas.md`), con la significancia de cada uno."""
    series = (
        ("Demanda eléctrica por comunidad (MWh)", "demanda", 1e3, "GWh"), ("Generación renovable por comunidad (MWh)", "cobertura", 1e3, "GWh"),
        ("Temperatura media por provincia (°C)", "temperatura", 1.0, "°C"), ("Reserva de los embalses por ámbito (%)", "reservas", 1.0, "puntos"),
    )
    secciones = []
    for titulo, clave, divisor, unidad in series:
        r = anual[clave]["resultado"]
        por_modelo = r["metricas"].pivot(index="modelo", columns="particion", values=["acierto_pct", "mape_pct", "mae", "rmse"])
        filas = [
            {
                "Modelo": NOMBRES_MODELO.get(modelo, modelo) + (" **(elegido)**" if modelo == r["elegido"] else ""),
                "Acierto validación": f"{_n(f[('acierto_pct', 'validacion')], 1)} %", "Acierto test": f"{_n(f[('acierto_pct', 'test')], 1)} %",
                "MAPE test": "—" if pd.isna(f[("mape_pct", "test")]) else f"{_n(f[('mape_pct', 'test')], 2)} %",
                f"MAE test ({unidad})": _n(f[("mae", "test")] / divisor, 2), f"RMSE test ({unidad})": _n(f[("rmse", "test")] / divisor, 2),
            }
            for modelo, f in por_modelo.sort_values((r["metrica"], "validacion")).iterrows()
        ]
        o = r["origenes"]
        secciones.append(f"### {titulo}\n\n{_tabla(pd.DataFrame(filas))}\n\nValidación: orígenes {o['origenes_validacion']}. Test: meses {o['meses_test']}.")
    v, elegido = municipal["validacion"]["metricas"], municipal["validacion"]["elegido"]
    tabla_municipal = pd.DataFrame({
        "Modelo": v["modelo"].map(lambda m: NOMBRES_MODELO.get(m, m) + (" **(elegido)**" if m == elegido else "")),
        "Devianza de Poisson (×1000)": v["devianza_x1000"].map(lambda x: _n(x, 2)), "ROC-AUC": v["roc_auc"].map(lambda x: _n(x, 3)),
        "Precisión media": v["precision_media"].map(lambda x: _n(x, 3)),
    })
    s = sismico["metricas"]
    tabla_sismica = pd.DataFrame({
        "Partición": s["particion"].map({"validacion": "validación", "test": "prueba"}),
        "Modelo": s["modelo"].map(lambda m: NOMBRES_MODELO.get(m, m) + (" **(elegido)**" if m == sismico["resumen"]["modelo"] else "")),
        "Log-loss (×1000)": s["log_loss_x1000"].map(lambda x: _n(x, 1)), "ROC-AUC": s["roc_auc"].map(lambda x: _n(x, 3)),
        "Brier": s["brier"].map(lambda x: _n(x, 4)),
    })
    return f"""# Métricas de los modelos

{AVISO.format(fecha=fecha)}

Fase 8 de [la metodología](../metodologia/03_Flujo_de_trabajo.md). Por qué se quedan estos modelos y no otros:
[selección de modelos](seleccion_modelos.md). Gráficos: [previsiones a 1 año](previsiones_1_anio.md). Fichas:
[demanda por comunidad](../modelos/demanda_ccaa.md), [CPD nuevos por municipio](../modelos/cpd_municipal.md),
[precio de la luz](../modelos/precio_luz.md) y [zonas con terremotos](../modelos/sismico.md).

## Series a 1 año

Métricas (recomendación, no vienen de clase: la clase pide medir la distancia al valor real [C3 p.10-11]):

- **Acierto** = 100 × (1 − WAPE): es el requisito del proyecto (85 % ≤ acierto < 99,9 %).
- **MAPE**: error medio en % del valor real. No existe si algún mes vale 0.
- **MAE** y **RMSE**: error medio en la unidad de la serie; el RMSE castiga más los errores grandes.

{(chr(10) * 2).join(secciones)}

## CPD nuevos por municipio

Validación año a año en Europa sin España. El examen con los CPD reales de España y su matriz de confusión están en la
[ficha del modelo](../modelos/cpd_municipal.md).

{_tabla(tabla_municipal)}

## Precio de la luz, de mañana a 1 año

El mismo método a distintos plazos: acierto en validación / prueba. Detalle en la [ficha del modelo](../modelos/precio_luz.md).

{_tabla_plazos(luz["resumen"])}

## Zonas con terremotos en 12 meses

Zonas de 25 km de España. Detalle en la [ficha del modelo](../modelos/sismico.md).

{_tabla(tabla_sismica)}

{_seccion_significancia(contrastes or {})}"""


def informe_anual(anual: dict[str, Any], fecha: str, control: pd.DataFrame | None = None) -> str:
    """Informe de las previsiones a 1 año y de los cálculos que las usan (`docs/analisis/previsiones_1_anio.md`)."""
    fig = {k: "../../" + v for k, v in anual["figuras"].items()}
    rd, jd, jp = anual["demanda"]["resultado"], anual["demanda"]["resumen"], anual["json"]["precio"]

    def tabla_modelos(res: dict[str, Any], col: str, fmt: int, unidad: str) -> str:
        t = res["metricas"].pivot(index="modelo", columns="particion", values=col).sort_values("validacion")
        filas = []
        for modelo, fila in t.iterrows():
            marca = " **(elegido)**" if modelo == res["elegido"] else (" (en la combinación)" if modelo in res["miembros"] else "")
            filas.append({"Modelo": NOMBRES_MODELO.get(modelo, modelo) + marca, f"Validación ({unidad})": _n(fila["validacion"], fmt), f"Test ({unidad})": _n(fila["test"], fmt)})
        return _tabla(pd.DataFrame(filas))

    filas_ccaa = [
        {
            "Comunidad": c["nombre"],
            "Último año (GWh)": _n(c["ultimos_12m"] / 1e3, 0),
            "Previsión 1 año (GWh)": _n(c["prevision_12m"] / 1e3, 0),
            "Variación": f"{_n((c['prevision_12m'] / c['ultimos_12m'] - 1) * 100, 1)} %",
            "Rango (GWh)": f"{_n(c['prevision_12m_inferior'] / 1e3, 0)}-{_n(c['prevision_12m_superior'] / 1e3, 0)}",
            "Datos hasta": c["hasta"],
        }
        for c in sorted(jd["ccaa"].values(), key=lambda c: -c["prevision_12m"])
    ]
    o_d = rd["origenes"]
    extremo = lambda e: f"{_n(e['valor'], 0)} €/MWh ({e['desde']} a {e['hasta']})"  # noqa: E731
    seccion_control = _seccion_control(control, "../figuras/previsiones/08_control_acierto.png") if control is not None else ""
    return f"""# Previsiones a 1 año: demanda, reservas de agua, temperatura y generación renovable

{AVISO.format(fecha=fecha)}

Previsión mes a mes de los **12 meses siguientes** al último dato con el modelo que menos se equivoca a 1 año. Código:
`src/cpd/modelos/anual.py`. Este informe es el que alimenta el mapa. Qué modelos hubo, cuáles se quitaron y por qué:
[selección de modelos](seleccion_modelos.md).

{seccion_control}

## Cómo se ha buscado el menor error

1. **Backtesting a 1 año con 48 orígenes** (cuatro años; eran 24 hasta el 01/12/2026). En cada origen, cada modelo se entrena solo con lo que se sabía
   entonces y prevé los 12 meses siguientes. Se compara con lo que pasó. Así el error medido es el de una previsión a
   1 año de verdad, y no el de un único periodo.
2. **Candidatos:** baselines (mismo mes del año anterior, media de 12 meses, climatología), un modelo estadístico de
   series temporales (**ETS de Holt-Winters** con tendencia amortiguada, `statsmodels`), ML (Ridge con lags) y la
   **combinación** (media) de los 3 mejores.
3. **Elección:** la combinación, salvo que un modelo solo la mejore en validación en más de un 5 %. Combinar modelos
   reduce el error porque cada uno se equivoca en momentos distintos (recomendación, no viene de clase).
4. **Significancia:** el elegido se contrasta con la referencia ingenua. Si no la supera, se usa la referencia.
5. **Test:** un año entero que ningún modelo ha visto (origen {o_d['origen_test']} en la demanda).

**Transparencia.** La regla de la combinación y el paso de 12 a 24 orígenes se fijaron después de ver un primer test, así
que los resultados de test son orientativos y no una prueba totalmente independiente.

## Precio de la luz del VAN: datos reales, sin previsión

El VAN **no usa un precio previsto**: a un año ningún modelo gana a una media reciente ([ficha](../modelos/precio_luz.md)), aunque el
mismo método sí acierta de 1 a 7 días vista. El mapa usa la media real de los últimos 12 meses (**{_n(jp['media_12m'], 1)} €/MWh**, hasta {jp['media_12m_hasta']}) y prueba el VAN
con precios que sí han ocurrido desde {jp['desde']}: los 12 meses más baratos, {extremo(jp['minimo_12m'])}; los más caros,
{extremo(jp['maximo_12m'])}; y el último mes, {_n(jp['ultimo_mes_valor'], 0)} €/MWh ({jp['ultimo_mes']}).

## Demanda eléctrica por comunidad autónoma

![Demanda por comunidad]({fig['demanda']})

**Figura 3.** Últimos 3 años y previsión a 1 año de cada comunidad, con su intervalo (10-90 %).

{tabla_modelos(rd, 'mape_pct', 2, '% MAPE')}

Validación: orígenes {o_d['origenes_validacion']}, meses {o_d['meses_validacion']}. Test: meses {o_d['meses_test']}.

**Resultado.** Modelo elegido: **{NOMBRES_MODELO.get(rd['elegido'], rd['elegido'])}**{_miembros(rd)}. Error medio a 1 año: {_n(jd['error_validacion'], 2)} % en validación y
{_n(jd['error_test'], 2)} % en test, frente a {_n(rd['metricas'].query("modelo == 'estacional' and particion == 'test'")['mape_pct'].iloc[0], 2)} % de «mismo mes del año anterior» en test.

{_tabla(pd.DataFrame(filas_ccaa))}

Rango: cuantiles 10-90 % del error de la suma anual de cada comunidad en validación.

{_seccion_reservas(anual["reservas"], fig["reservas"])}

{_seccion_temperatura(anual["temperatura"], fig["temperatura"], fig["temperatura_mensual"])}

{_seccion_cobertura(anual["cobertura"], fig["cobertura"])}

{_seccion_operacion(anual["operacion"], fig["operacion"])}

{_seccion_impacto(anual["impacto"], fig["impacto"])}

{_seccion_escenarios(anual["escenarios"], "../../" + anual["escenarios"]["figura"])}

{_seccion_estacionariedad(anual["estacionariedad"], "../../" + anual["estacionariedad"]["figura"])}

{_seccion_socioeconomico(anual["socioeconomico"], "../../" + anual["socioeconomico"]["figura"])}

## Errores por horizonte y comparación de modelos

![Error por horizonte]({fig['horizonte']})

**Figura 12.** Error medio de cada modelo según los meses de antelación (validación), un gráfico por serie. El elegido
va en naranja y el resto en gris.

![Comparación]({fig['modelos']})

**Figura 13.** Error a 1 año de cada modelo en validación y en test, un gráfico por serie (el elegido, en negrita).

## Limitaciones

- Un solo año de test por serie: el error de test tiene mucha incertidumbre.
- A más de 1 año no hay previsiones: ningún modelo a 10 años superó a «sin cambio» y se quitaron.
- La demanda peninsular termina en junio de 2026 porque REData aún no ha publicado bien julio y agosto
  (ver [tablas_api.md](../datos/tablas_api.md)): su «año siguiente» empieza en julio de 2026.

## Reproducción

`.\\.venv\\Scripts\\python.exe -m cpd.modelos`. Salidas en `data/curated/modelos/previsiones_1_anio.json` y `anual_*.csv`.
"""


def ficha_demanda(demanda: dict[str, Any], fecha: str) -> str:
    """Model card de la previsión de demanda a 1 año (`docs/modelos/demanda_ccaa.md`)."""
    r, j, serie = demanda["resultado"], demanda["resumen"], demanda["serie"]
    o, elegido = r["origenes"], r["elegido"]
    nombre = lambda m: NOMBRES_MODELO.get(m, m)  # noqa: E731
    con_signo = lambda v: f"{'+' if v >= 0 else ''}{_n(v, 1)} %"  # noqa: E731
    ccaa = {c: v["nombre"] for c, v in j["ccaa"].items()}
    pred = r["predicciones"][r["predicciones"]["modelo"] == elegido]
    error = 100 * (pred["prevision"] - pred["real"]) / pred["real"]
    por_ccaa = pred.assign(sesgo=error, error_abs=error.abs()).pivot_table(index="serie", columns="particion", values=["error_abs", "sesgo"])
    por_ccaa = por_ccaa.sort_values(("error_abs", "validacion"), ascending=False)
    tabla_sesgos = pd.DataFrame({
        "Comunidad": por_ccaa.index.map(lambda c: ccaa.get(c, c)),
        "Error medio validación": por_ccaa[("error_abs", "validacion")].map(lambda v: f"{_n(v, 1)} %"),
        "Error medio test": por_ccaa[("error_abs", "test")].map(lambda v: f"{_n(v, 1)} %"),
        "Sesgo validación": por_ccaa[("sesgo", "validacion")].map(con_signo), "Sesgo test": por_ccaa[("sesgo", "test")].map(con_signo),
    })
    m = r["metricas"].pivot(index="modelo", columns="particion", values=["mape_pct", "acierto_pct"]).sort_values(("mape_pct", "validacion"))
    tabla_modelos = pd.DataFrame({
        "Modelo": [nombre(x) + (" **(elegido)**" if x == elegido else "") for x in m.index],
        "MAPE validación": m[("mape_pct", "validacion")].map(lambda v: f"{_n(v, 2)} %"), "MAPE test": m[("mape_pct", "test")].map(lambda v: f"{_n(v, 2)} %"),
        "Acierto validación": m[("acierto_pct", "validacion")].map(lambda v: f"{_n(v, 1)} %"), "Acierto test": m[("acierto_pct", "test")].map(lambda v: f"{_n(v, 1)} %"),
    })
    c = r.get("contraste")
    contraste = "" if not c else (
        f"Frente a «{nombre(c['referencia'])}» yerra un {_n(c['mejora_pct'], 1)} % menos en validación "
        f"({c['prueba']}, p {_texto_p(c['p_valor']) if c['p_valor'] < 0.001 else '= ' + _texto_p(c['p_valor'])}).")
    peores, mejores = (", ".join(ccaa.get(x, x) for x in d) for d in (por_ccaa.index[:3], por_ccaa.index[::-1][:3]))
    return f"""# Model card · Demanda eléctrica mensual por comunidad autónoma (`demanda`)

{AVISO.format(fecha=fecha)}

## Datos

- Fuente y tabla: `data/curated/panel_provincia_mes`, columna `demanda_ccaa_mwh` (Red Eléctrica REData).
- Granularidad: comunidad autónoma × mes (19 comunidades, incluidas Baleares, Canarias, Ceuta y Melilla), desde
  {serie['mes'].min():%Y-%m}.
- Particiones por tiempo, nunca al azar (R-6): validación con orígenes {o['origenes_validacion']} (meses {o['meses_validacion']}) y
  test con los meses {o['meses_test']}. En cada origen, el entrenamiento es todo lo anterior.
- Calidad: la demanda imposible de REData (jul-ago de 2026 sin saldo de intercambios; oct-2025 en tres comunidades del
  norte) llega en NaN desde el curado. Los huecos del final se recortan y {int(serie['imputado'].sum())} meses intermedios se sustituyen por
  el mismo mes del año anterior, solo como entrada y marcados (ver el
  [informe EDA](../analisis/eda_panel.md#7-datos-atípicos-de-la-demanda-r-10)).

## Objetivo

Demanda de cada comunidad en cada uno de los **12 meses siguientes** (MWh), con los datos conocidos hasta el origen. Es el
denominador de la cobertura renovable, que sí cambia la clase de algunas provincias en el mapa.

## Candidatos

- Baselines: «mismo mes del año anterior» (estacional) y el mismo mes corregido por la tendencia del último año.
- **ETS de Holt-Winters** (nivel, tendencia amortiguada y estacionalidad de 12 meses) por comunidad.
- **Ridge** (ML) con lags, medias y tendencia relativas al nivel de los 12 meses anteriores, mes del año (seno, coseno y
  variables binarias) y confinamiento de 2020. `StandardScaler` dentro del pipeline, ajustado solo con entrenamiento (R-7).
- Combinación (media) de los 3 mejores en validación.

## Resultados

{_tabla(tabla_modelos)}

**Elegido: {nombre(elegido)}.** {contraste}

**MAPE** = media de |real − previsión| / real × 100. Se elige porque las comunidades tienen escalas muy distintas.
Sobreestimar la demanda de la zona baja su cobertura renovable; infraestimarla la infla. El coste es simétrico.

## Sesgos por subgrupo (I47)

Error medio y sesgo de cada comunidad. Sesgo positivo: el modelo prevé de más. Más error en {peores}; menos en {mejores}.

{_tabla(tabla_sesgos)}

## Comprobaciones

- Fuga: un test (`tests/test_modelos.py`) comprueba que cambiar la demanda posterior al origen no cambia las features.
- Particiones: un test comprueba que entrenamiento < validación < test (R-6).
- Ningún acierto llega al 99,9 %: el control de acierto lo marcaría como sospechoso.

## Limitaciones

- Solo 12 meses. No hay previsión a 10 años: ningún modelo superó a «sin cambio»
  ([selección de modelos](../analisis/seleccion_modelos.md)); la pregunta P5 se responde con escenarios.
- No incluye el efecto de un CPD nuevo sobre la demanda ni variables externas (PIB, precios, autoconsumo).
- La demanda es de comunidad: no distingue provincias.

## Uso previsto y uso no previsto

- Previsto: cobertura renovable del mapa y contexto de la ficha de provincia.
- No previsto: planificar la red eléctrica o tomar decisiones de inversión sin revisión humana.

## Reproducción

`.\\.venv\\Scripts\\python.exe -m cpd.modelos --sin-eda`. Salidas en `data/curated/modelos/anual_*demanda.csv`.
"""
