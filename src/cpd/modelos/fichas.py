"""Fichas técnicas de los modelos para el panel «Modelos» del mapa.

Cada ficha explica un modelo (o una familia de filas de la tabla de acierto): qué pregunta responde, para qué se usa en
la decisión, con qué datos se entrena (fuente, periodo, observaciones y series, **medidos sobre los datos curados**),
cómo se calcula, cómo se evalúa, qué candidatos se probaron y con qué acierto, y sus limitaciones.

Los textos describen el código del proyecto; las cifras salen de los ficheros que genera `python -m cpd.modelos`
(`data/curated/modelos/`) y de las tablas curadas. Nada se inventa: si falta un fichero, la parte que depende de él
queda vacía.

Uso:
    python -m cpd.modelos.fichas      → data/curated/modelos/fichas_modelos.json
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pandas as pd

from cpd.config import RUTA_DEMANDA_LIMPIA, RUTA_RAIZ

CURADO: Path = RUTA_RAIZ / "data" / "curated"
SALIDA: Path = CURADO / "modelos" / "fichas_modelos.json"

EVAL_1_ANIO = (
    "Backtesting: 48 orígenes de validación (cada uno prevé los 12 meses siguientes solo con el pasado) y 1 origen de "
    "prueba con los últimos 12 meses reales. El modelo se elige solo con la validación; la prueba se publica tal cual. "
    "Se combinan los tres mejores salvo que uno solo los supere en más de un 5 %."
)
FORMULA_WAPE = "Acierto = 100 × (1 − Σ|real − previsto| ÷ Σ|real|)  (100 − WAPE)"
# Marca en «calculo»: se sustituye por la previsión del modelo que de verdad se usa (texto_prevision).
PREVISION_ELEGIDO = "{prevision_elegido}"

# Para qué se usa cada modelo en la decisión. Coincide con lo que hace frontend/scripts/simular_provincias.py.
USOS: dict[str, str] = {
    "decision": "Cambia la clase del mapa",
    "contexto": "Se muestra en la ficha (no cambia la clase)",
    "operar": "Sirve para operar el CPD (no cambia la clase)",
    "comparar": "Solo para comparar: no se usa",
}

DATOS_LUZ: list[dict[str, Any]] = [
    {"fuente": "Red Eléctrica (REData)", "variable": "Precio spot medio del día", "unidad": "€/MWh",
     "tabla": "precios_diarios", "columna": "precio_spot_eur_mwh", "fecha": "fecha", "serie": None},
    {"fuente": "MIBGAS", "variable": "Precio diario del gas", "unidad": "€/MWh",
     "tabla": "gas_diario", "columna": "gas_mibgas_es_eur_mwh", "fecha": "fecha", "serie": None},
    {"fuente": "NASA POWER (MERRA-2)", "variable": "Viento, sol, temperatura y lluvia de cada día", "unidad": "varias",
     "tabla": "clima_diario", "columna": "tmedia_c", "fecha": "fecha", "serie": "codigo_provincia"},
    {"fuente": "Red Eléctrica (REData)", "variable": "Parte solar, eólica e hidráulica de la generación", "unidad": "MWh",
     "tabla": "generacion_nacional_detalle", "columna": "total", "fecha": "fecha", "serie": None},
]
EVAL_LUZ = (
    "Reentrena cada trimestre solo con el pasado. Validación: los precios de cada día desde 2022 hasta hace un año. Prueba: los "
    "últimos 365 días. El modelo se elige con la validación y se compara con la mejor regla sin entrenar."
)

# Cada dato: tabla curada (o «panel»), columna, columna de fecha, columna que identifica la serie (None = una sola).
CATALOGO: list[dict[str, Any]] = [
    {
        "id": "demanda",
        "nombre": "Demanda eléctrica por comunidad a 1 año",
        "filas": ["Demanda por comunidad a 1 año"],
        "pregunta": "¿Cuánta electricidad consumirá cada comunidad en los próximos 12 meses?",
        "uso": "decision",
        "uso_texto": "Es el denominador de la cobertura renovable prevista (generación renovable ÷ demanda), que entra "
                     "en el bloque de energía del score. La ficha muestra la previsión con su banda.",
        "importancia": ["cobertura_renovable", "cobertura_renovable_real"],
        "datos": [{"fuente": "Red Eléctrica (REData)", "variable": "Demanda mensual de la comunidad", "unidad": "MWh",
                   "tabla": "panel", "columna": "demanda_ccaa_mwh", "fecha": "mes", "serie": "codigo_ccaa"}],
        "grupos": [(None, ("anual", "demanda"), ("anual", "demanda"))],
        "metodo": "Candidatos de series temporales (suavizado exponencial ETS, mismo mes del año anterior, regresión "
                  "ridge con el historial y el calendario…) ajustados sobre el logaritmo de la demanda.",
        "calculo": [PREVISION_ELEGIDO, FORMULA_WAPE],
        "evaluacion": EVAL_1_ANIO,
        "limitaciones": "Los meses provisionales o anómalos de REData se descartan en el control de calidad; no "
                        "anticipa cambios estructurales (nuevos grandes consumos).",
    },
    {
        "id": "generacion_renovable",
        "nombre": "Generación renovable por comunidad a 1 año",
        "filas": ["Generación renovable por comunidad a 1 año (mes a mes)", "Generación renovable por comunidad: total de 12 meses"],
        "pregunta": "¿Cuánta energía renovable producirá cada comunidad en los próximos 12 meses?",
        "uso": "decision",
        "uso_texto": "Es el numerador de la cobertura renovable prevista, que entra en el bloque de energía del score: "
                     "una comunidad que produce más renovable de la que consume puede abastecer el CPD con energía verde.",
        "importancia": ["cobertura_renovable", "cobertura_renovable_real"],
        "datos": [
            {"fuente": "Red Eléctrica (REData)", "variable": "Generación renovable mensual de la comunidad", "unidad": "MWh",
             "tabla": "panel", "columna": "generacion_renovable_ccaa_mwh", "fecha": "mes", "serie": "codigo_ccaa"},
            {"fuente": "MITECO (embalses)", "variable": "Reserva de los embalses del ámbito", "unidad": "%",
             "tabla": "reservas_ambito_mensual", "columna": "reserva_pct_media_mes", "fecha": "mes", "serie": "ambito"},
        ],
        "grupos": [(None, ("anual", "generacion_renovable"), ("anual", "cobertura_renovable"))],
        "metodo": "Candidatos: suma de previsiones por tecnología (con la hidráulica ajustada con las reservas de los "
                  "embalses o sin ajustar), ETS y persistencia de la anomalía.",
        "calculo": ["Cobertura renovable (%) = 100 × generación renovable prevista ÷ demanda prevista", FORMULA_WAPE],
        "evaluacion": EVAL_1_ANIO,
        "limitaciones": "La hidráulica depende de la lluvia del año, que no se puede prever con precisión.",
    },
    {
        "id": "temperatura",
        "nombre": "Temperatura por provincia a 1 año",
        "filas": ["Temperatura por provincia a 1 año"],
        "pregunta": "¿Qué temperatura media habrá cada mes en cada provincia?",
        "uso": "contexto",
        "uso_texto": "Se muestra en la ficha. El PUE del score se calcula con la temperatura real de los últimos 12 "
                     "meses (dato medido), no con la previsión.",
        "importancia": [],
        "datos": [{"fuente": "NASA POWER (MERRA-2)", "variable": "Temperatura media mensual", "unidad": "°C",
                   "tabla": "panel", "columna": "tmedia_mes_c", "fecha": "mes", "serie": "codigo_provincia"}],
        "grupos": [(None, ("anual", "temperatura"), ("anual", "temperatura"))],
        "metodo": "Candidatos: ETS, climatología (patrón medio del mes) y persistencia de la anomalía mensual sobre "
                  "ese patrón (global, por comunidad o por provincia).",
        "calculo": ["Previsión = patrón del mes + anomalía reciente × persistencia (combinada con ETS)", FORMULA_WAPE],
        "evaluacion": EVAL_1_ANIO + " En °C el WAPE depende de la escala; por eso también se publica el MAE.",
        "limitaciones": "No prevé olas de calor concretas; sí el nivel medio de cada mes.",
    },
    {
        "id": "reservas",
        "nombre": "Reservas de agua a 1 año",
        "filas": ["Reservas de agua a 1 año"],
        "pregunta": "¿Qué porcentaje de agua tendrán los embalses de cada cuenca?",
        "uso": "contexto",
        "uso_texto": "Se muestra en la ficha (riesgo de agua para la refrigeración). El score usa el estrés hídrico "
                     "de referencia (WRI Aqueduct).",
        "importancia": [],
        "datos": [{"fuente": "MITECO (boletín de embalses, semanal)", "variable": "Reserva media mensual del ámbito",
                   "unidad": "%", "tabla": "reservas_ambito_mensual", "columna": "reserva_pct_media_mes",
                   "fecha": "mes", "serie": "ambito"}],
        "grupos": [(None, ("anual", "reservas"), ("anual", "reservas"))],
        "metodo": "Candidatos: ETS, climatología y persistencia de la anomalía mensual (global o por cuenca).",
        "calculo": ["Previsión = patrón del mes + anomalía reciente × persistencia", FORMULA_WAPE],
        "evaluacion": EVAL_1_ANIO,
        "limitaciones": "Cumple por poco (≥ 85 %): la lluvia del año siguiente no se conoce.",
    },
    {
        "id": "operacion",
        "nombre": "Operación del CPD (consumo y emisiones)",
        "filas": ["Operación del CPD a 1 año: consumo"],
        "pregunta": "¿Cuánta electricidad consumirá el CPD y cuánto CO2 emitirá en cada provincia?",
        "uso": "decision",
        "uso_texto": "Es el cálculo que convierte el clima en coste: el PUE depende de la temperatura, el consumo del "
                     "PUE, y el OPEX, el VAN y el bloque de impacto del consumo y las emisiones.",
        "importancia": ["pue_clima"],
        "datos": [
            {"fuente": "NASA POWER (MERRA-2)", "variable": "Temperatura media mensual", "unidad": "°C",
             "tabla": "panel", "columna": "tmedia_mes_c", "fecha": "mes", "serie": "codigo_provincia"},
            {"fuente": "Red Eléctrica (REData)", "variable": "Porcentaje renovable de la generación", "unidad": "%",
             "tabla": "panel", "columna": "pct_renovable_ccaa", "fecha": "mes", "serie": "codigo_ccaa"},
        ],
        "grupos": [],
        "metodo": "Cálculo físico (simulador del proyecto) evaluado con la temperatura prevista frente a la real. Las "
                  "emisiones usan el mix renovable real de los últimos 12 meses.",
        "calculo": [
            "PUE = PUE base de la refrigeración + 0,01 × (temperatura media − 15 °C), ajuste acotado a [−0,10; +0,15]",
            "Consumo anual (MWh) = potencia TI (MW) × factor de carga × PUE × 8.760 h",
            "Emisiones (t CO2) = consumo × (1 − fracción renovable) × factor de emisión",
            FORMULA_WAPE,
        ],
        "evaluacion": "Se compara el consumo calculado con la previsión de temperatura frente al calculado con la real, en los "
                      "48 orígenes del modelo de temperatura. Si no mejora a repetir el clima del último año, se publica este.",
        "limitaciones": "Acierto muy alto porque el PUE cambia poco con la temperatura; la fórmula del PUE es una "
                        "heurística del proyecto (supuesto a calibrar).",
    },
    {
        "id": "precio_luz_dia",
        "nombre": "Precio de la luz de mañana",
        "filas": ["Precio de la luz de mañana"],
        "pregunta": "¿Cuánto costará la electricidad mañana y en los próximos 7 días?",
        "uso": "operar",
        "uso_texto": "Sirve para decidir qué días de la semana hacer el trabajo que puede esperar (copias, entrenamiento de IA). "
                     "No cambia la clase: el VAN mira 20 años y usa el precio real de 12 meses.",
        "importancia": [],
        "datos": DATOS_LUZ,
        "grupos": [(None, ("precio_luz", "1"), ("precio_luz", "1"))],
        "metodo": "Aprende cuánto se separa el precio de cada día de la media de la última semana, con el precio reciente, el gas, el "
                  "calendario y el tiempo del día que se prevé. Compara una regresión ridge, gradient boosting y extra trees con "
                  "cuatro reglas sin entrenar.",
        "calculo": ["Precio previsto = media de los últimos 7 días + f(precio reciente, gas, calendario, viento, sol, temperatura, parte solar y eólica)", FORMULA_WAPE],
        "evaluacion": EVAL_LUZ,
        "limitaciones": "Se examina con el tiempo que hizo de verdad, porque no guardamos las previsiones meteorológicas pasadas: en la "
                        "práctica acertará algo menos. Además, el mercado publica el precio de mañana hoy sobre las 13 h; lo que no "
                        "publica nadie son los días siguientes.",
    },
    {
        "id": "precio_luz_anio",
        "nombre": "Precio de la luz a 1 año",
        "filas": ["Precio de la luz a 1 año (solo para comparar)"],
        "pregunta": "¿Y el precio de la luz dentro de un año, con el mismo método y los mismos datos?",
        "uso": "comparar",
        "uso_texto": "No entra en ningún cálculo. Enseña el límite del modelo anterior: con los mismos datos y el mismo método, a un año "
                     "no acierta más que una media reciente.",
        "importancia": [],
        "datos": DATOS_LUZ,
        "grupos": [(None, ("precio_luz", "365"), ("precio_luz", "365"))],
        "metodo": "El mismo que el del precio de mañana, entrenado para 365 días vista y sin el tiempo de ese día, que nadie conoce con un "
                  "año de antelación.",
        "calculo": ["Precio previsto = media de los últimos 28 días + f(precio reciente, gas, calendario, parte solar y eólica)", FORMULA_WAPE],
        "evaluacion": EVAL_LUZ,
        "limitaciones": "El precio de un día concreto depende del gas y del tiempo de ese día. A un año no se conoce ninguno de los dos: el gas "
                        "tampoco se deja prever mejor que repitiendo el último precio.",
    },
    {
        "id": "sismico",
        "nombre": "Zonas con terremotos en los próximos 12 meses",
        "filas": [],
        "pregunta": "¿En qué zonas de 25 km habrá algún terremoto de magnitud 3 o más en los próximos 12 meses?",
        "uso": "contexto",
        "uso_texto": "Ayuda a elegir la zona dentro de la provincia. No cambia la clase: para eso el mapa usa la norma sísmica oficial "
                     "(NCSE-02), que mide con qué fuerza puede temblar el suelo.",
        "importancia": [],
        "datos": [
            {"fuente": "EMSC (Centro Sismológico Euromediterráneo)", "variable": "Terremotos con su día, posición y magnitud", "unidad": "nº",
             "tabla": "terremotos", "columna": "magnitud", "fecha": "fecha", "serie": None},
            {"fuente": "BOE (norma NCSE-02)", "variable": "Aceleración sísmica máxima de la provincia, para comparar", "unidad": "g",
             "tabla": "peligrosidad_sismica", "columna": "aceleracion_sismica_max_g", "fecha": None, "serie": "codigo_provincia"},
        ],
        "grupos": [(None, ("sismico", None), ("sismico", None))],
        "metodo": "Divide el mapa en celdas de 0,25° y aprende, con los terremotos pasados de la celda y de alrededor, cuáles tendrán alguno "
                  "en los 12 meses siguientes. Compara regresión logística, random forest, gradient boosting y su media con tres "
                  "reglas sin entrenar.",
        "calculo": ["P(algún terremoto) = f(terremotos en la zona, alrededor a 15-120 km, los del último año, distancia a uno de magnitud 4 o más, posición)",
                    "Log-loss = −media de [real × ln(P) + (1 − real) × ln(1 − P)]  (menos es mejor)",
                    "Probabilidad de la provincia = 1 − Π(1 − P de cada zona × parte de la zona que es de la provincia)"],
        "evaluacion": "Ventanas de 12 meses: se entrena con las anteriores y se examina en la siguiente, solo en las zonas con suelo "
                      "español. La última ventana es la de prueba.",
        "limitaciones": "Dice dónde son más frecuentes los terremotos pequeños, no cuándo ni con qué fuerza habrá uno grande: desde 2015 hay muy "
                        "pocos de magnitud 5 o más para aprenderlo. No sustituye a la norma ni a un estudio del terreno.",
    },
    {
        "id": "cpd_municipal",
        "nombre": "CPD nuevos por municipio (aprende de Europa)",
        "filas": [],
        "pregunta": "¿En qué municipios se darán de alta los próximos centros de datos?",
        "uso": "contexto",
        "uso_texto": "Se muestra en este panel, con su examen. No cambia la clase de ninguna provincia: aprende dónde se "
                     "registran los CPD de interconexión, no dónde conviene un campus.",
        "importancia": [],
        "datos": [
            {"fuente": "PeeringDB", "variable": "Centros de datos de Europa con su año de alta", "unidad": "nº",
             "tabla": "cpd_europa", "columna": "codigo", "fecha": "anio_alta", "serie": "codigo"},
            {"fuente": "Eurostat (GISCO LAU 2024)", "variable": "Población, superficie y posición de los municipios de Europa",
             "unidad": "habitantes y km²", "tabla": "municipios_europa", "columna": "poblacion_gisco_2024", "fecha": None, "serie": "codigo"},
            {"fuente": "INE (padrón)", "variable": "Población de los municipios de España en 2019 y 2025", "unidad": "habitantes",
             "tabla": "municipios_europa", "columna": "poblacion_padron_2019", "fecha": None, "serie": "codigo"},
        ],
        "grupos": [(None, ("cpd_municipal", None), ("cpd_municipal", None))],
        "metodo": "Modelo de conteo: una fila por municipio y año, y como objetivo los CPD que se dan de alta el año "
                  "siguiente. Compara regresiones de Poisson, bosques de árboles y gradient boosting con dos "
                  "referencias: ordenar por población y la regla «donde ya hay CPD».",
        "calculo": ["Altas previstas = f(población, densidad, población alrededor, distancia a grandes ciudades, CPD propios, recientes y cercanos)",
                    "Devianza de Poisson = 2 × Σ(real × ln(real ÷ previsto) − real + previsto)  (menos es mejor)",
                    "Captura = CPD nuevos en los 50 primeros municipios ÷ CPD nuevos"],
        "evaluacion": "Validación año a año (2015-2019) en Europa sin España: gana el candidato con menos devianza. "
                      "Después, un examen con los CPD dados de alta en España en 2020-2026, que el modelo no ha visto: se "
                      "entrena hasta 2019 con los demás países.",
        "limitaciones": "PeeringDB registra sobre todo centros de interconexión y colocation: casi no hay campus de "
                        "hiperescala, así que no los puede aprender. La fecha es la del alta en el registro, no la de "
                        "apertura. Con pocos CPD nuevos en España, uno más o menos cambia el resultado unos 3 puntos.",
    },
]


def _leer_tabla(nombre: str, curado: Path) -> pd.DataFrame | None:
    """Lee una tabla curada: «panel», «demanda_limpia» o una de data/curated/tablas (parquet o csv)."""
    if nombre == "panel":
        rutas = [curado / "panel_provincia_mes.parquet", curado / "panel_provincia_mes.csv"]
    elif nombre == "demanda_limpia":
        rutas = [RUTA_DEMANDA_LIMPIA]
    else:
        rutas = [curado / "tablas" / f"{nombre}.parquet", curado / "tablas" / f"{nombre}.csv"]
    for ruta in rutas:
        if ruta.exists():
            return pd.read_parquet(ruta) if ruta.suffix == ".parquet" else pd.read_csv(ruta)
    return None


def _texto_fecha(valor: Any, columna: str) -> str:
    """AAAA para columnas de año; AAAA-MM para fechas mensuales o diarias."""
    if columna == "anio":
        return str(int(valor))
    return pd.Timestamp(valor).strftime("%Y-%m")


def periodo(dato: dict[str, Any], curado: Path = CURADO, cache: dict[str, pd.DataFrame | None] | None = None) -> dict[str, Any]:
    """Periodo, observaciones y series de un dato, medidos sobre la tabla curada (no se escriben a mano).

    Args:
        dato: entrada de `datos` del catálogo (tabla, columna, fecha, serie).
        curado: carpeta de datos curados.
        cache: tablas ya leídas (opcional).

    Returns:
        desde y hasta (AAAA-MM o AAAA), observaciones (valores no nulos; en el panel, los datos nacionales o de
        comunidad se cuentan una vez por mes y serie) y series (provincias, comunidades o cuencas). Vacío si no hay tabla.
    """
    cache = {} if cache is None else cache
    if dato["tabla"] not in cache:
        cache[dato["tabla"]] = _leer_tabla(dato["tabla"], curado)
    tabla = cache[dato["tabla"]]
    if tabla is None:
        return {}
    columna, fecha, serie = dato.get("columna"), dato.get("fecha"), dato.get("serie")
    filas = tabla.dropna(subset=[columna]) if columna and columna in tabla else tabla
    claves = [c for c in (fecha, serie) if c and c in filas]
    if dato["tabla"] == "panel" and claves:  # el panel repite el dato de la comunidad o nacional en cada provincia
        filas = filas.drop_duplicates(subset=claves)
    salida: dict[str, Any] = {"observaciones": int(len(filas))}
    if serie and serie in filas:
        salida["series"] = int(filas[serie].nunique())
    if fecha and fecha in filas and len(filas):
        valores = filas[fecha] if fecha == "anio" else pd.to_datetime(filas[fecha].astype(str), errors="coerce")
        salida["desde"] = _texto_fecha(valores.min(), fecha)
        salida["hasta"] = _texto_fecha(valores.max(), fecha)
    return salida


def candidatos(clave: tuple[str, str | None] | None, elegido: str | None, miembros: list[str], carpeta: Path) -> list[dict[str, Any]]:
    """Modelos candidatos probados con su acierto de validación y de prueba, del mejor al peor en validación.

    Las cifras salen de los ficheros de métricas de `python -m cpd.modelos`. En el modelo municipal se dan el ROC-AUC (no
    depende del umbral) y la devianza; en el sísmico, el ROC-AUC y la log-loss. Marca el elegido y los que forman parte de la combinación.
    """
    if clave is None:
        return []
    familia, sub = clave
    filas: list[dict[str, Any]] = []
    if familia == "anual":
        ruta = carpeta / f"anual_metricas_{sub}.csv"
        if not ruta.exists():
            return []
        m = pd.read_csv(ruta).pivot_table(index="modelo", columns="particion", values="acierto_pct")
        filas = [{"modelo": mo, "validacion": _r(f.get("validacion")), "prueba": _r(f.get("test"))} for mo, f in m.iterrows()]
    elif familia == "cpd_municipal":
        ruta = carpeta / "metricas_cpd_municipal.csv"
        if not ruta.exists():
            return []
        # Un conteo no tiene «acierto» en %: se publica su error (devianza) y cuántos CPD nuevos pone arriba.
        filas = [{"modelo": f.modelo, "validacion": None, "prueba": None, "roc_auc": _r(f.roc_auc, 3), "devianza": _r(f.devianza_x1000, 2),
                  "captura": _r(f.captura_top1pct_pct)} for f in pd.read_csv(ruta).itertuples()]
    elif familia == "precio_luz":
        ruta = carpeta / "metricas_precio_luz.csv"
        if not ruta.exists():
            return []
        m = pd.read_csv(ruta)
        m = m[m["horizonte_dias"] == int(sub)].pivot(index="modelo", columns="particion", values="acierto_pct")
        filas = [{"modelo": mo, "validacion": _r(f.get("validacion")), "prueba": _r(f.get("test"))} for mo, f in m.iterrows()]
    elif familia == "sismico":
        ruta = carpeta / "metricas_sismico.csv"
        if not ruta.exists():
            return []
        # Casi ninguna zona tiembla: en vez de un % de acierto se publica el error de la probabilidad (log-loss).
        m = pd.read_csv(ruta)
        filas = [{"modelo": f.modelo, "validacion": None, "prueba": None, "roc_auc": _r(f.roc_auc, 3), "devianza": _r(f.log_loss_x1000, 1),
                  "captura": _r(f.captura_top_pct)} for f in m[m["particion"] == "validacion"].itertuples()]
    for f in filas:
        f["elegido"] = f["modelo"] == elegido
        f["en_combinacion"] = f["modelo"] in miembros
    if familia in ("cpd_municipal", "sismico"):
        return sorted(filas, key=lambda f: (not f["elegido"], f["devianza"] if f["devianza"] is not None else 9e9))
    return sorted(filas, key=lambda f: (f["elegido"], f["validacion"] if f["validacion"] is not None else -1), reverse=True)


def clave_contraste(clave: tuple[str, str | None] | None) -> str | None:
    """Clave de `significancia_modelos.json` de un grupo: «anual/demanda», «cpd_municipal»…"""
    if clave is None:
        return None
    familia, sub = clave
    return f"{familia}/{sub}" if sub else familia


def _r(valor: Any, decimales: int = 1) -> float | None:
    """Redondea si es un número finito; si no, None."""
    try:
        v = float(valor)
    except (TypeError, ValueError):
        return None
    return None if pd.isna(v) else round(v, decimales)


def _elegido(clave: tuple[str, str | None] | None, carpeta: Path) -> tuple[str | None, list[str]]:
    """Modelo elegido y miembros de la combinación, leídos de las salidas de `python -m cpd.modelos`."""
    if clave is None:
        return None, []
    familia, sub = clave

    def json_de(nombre: str) -> dict[str, Any]:
        ruta = carpeta / nombre
        return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}

    if familia == "anual":
        d = json_de("previsiones_1_anio.json").get(sub, {})
    elif familia == "cpd_municipal":
        return json_de("cpd_municipal.json").get("modelo"), []
    elif familia == "sismico":
        from cpd.modelos.sismico import CANDIDATOS  # la combinación es la media de los tres

        modelo = json_de("sismico.json").get("modelo")
        return modelo, list(CANDIDATOS) if modelo == "combinacion" else []
    elif familia == "precio_luz":
        plazo = next((h for h in json_de("precio_luz.json").get("horizontes", []) if h["dias"] == int(sub)), {})
        return plazo.get("modelo"), []
    else:
        d = {}
    return d.get("modelo"), list(d.get("miembros") or [])


def texto_prevision(elegido: str | None, contraste: dict[str, Any] | None) -> str:
    """Cómo sale la previsión publicada: la media de la combinación, el modelo elegido solo o la referencia ingenua
    (si el elegido no la supera con significación, regla «o significativo, o la referencia»)."""
    from cpd.modelos.informe import NOMBRES_MODELO

    usado = contraste["referencia"] if contraste and contraste.get("usa_referencia") and contraste.get("referencia") else elegido
    if usado == "combinacion":
        return "Previsión = media de las previsiones de los modelos combinados"
    if usado:
        return f"Previsión = la del modelo elegido, sin combinar: {NOMBRES_MODELO.get(usado, usado)}"
    return "Previsión = la del modelo elegido con la validación"


def _periodos_guardados(carpeta: Path) -> dict[tuple[str, str], dict[str, Any]]:
    """Periodos que se midieron al entrenar, por modelo y variable (de `fichas_modelos.json`). Vacío si no está."""
    ruta = carpeta / SALIDA.name
    if not ruta.exists():
        return {}
    return {(ficha["id"], d["variable"]): {k: d[k] for k in ("observaciones", "series", "desde", "hasta") if k in d}
            for ficha in json.loads(ruta.read_text(encoding="utf-8"))["fichas"] for d in ficha["datos"]}


def construir(curado: Path = CURADO) -> dict[str, Any]:
    """Fichas de todos los modelos del catálogo, con los periodos y los candidatos medidos sobre los datos.

    Si falta una tabla (la copia pública de los datos no lleva las de PeeringDB y EMSC), se usa el periodo que se midió
    al entrenar.
    """
    from cpd.modelos import significancia

    carpeta = curado / "modelos"
    contrastes = significancia.leer(carpeta)  # significancia frente a la referencia ingenua (cpd.modelos.significancia)
    cache: dict[str, pd.DataFrame | None] = {}
    guardados = _periodos_guardados(carpeta)
    fichas = []
    for entrada in CATALOGO:
        ficha = {k: v for k, v in entrada.items() if k not in ("grupos", "datos")}
        ficha["uso_etiqueta"] = USOS[entrada["uso"]]
        ficha["datos"] = [
            {k: d.get(k) for k in ("fuente", "variable", "unidad")}
            | (periodo(d, curado, cache) or guardados.get((entrada["id"], d["variable"]), {})) for d in entrada["datos"]
        ]
        ficha["grupos"] = []
        for etiqueta, clave_metricas, clave_elegido in entrada["grupos"]:
            elegido, miembros = _elegido(clave_elegido, carpeta)
            ficha["grupos"].append({
                "etiqueta": etiqueta, "elegido": elegido, "miembros": miembros,
                "candidatos": candidatos(clave_metricas, elegido, miembros, carpeta),
                "contraste": contrastes.get(clave_contraste(clave_metricas)),
            })
        if PREVISION_ELEGIDO in ficha["calculo"]:
            grupo = ficha["grupos"][0] if ficha["grupos"] else {}
            texto = texto_prevision(grupo.get("elegido"), grupo.get("contraste"))
            ficha["calculo"] = [texto if c == PREVISION_ELEGIDO else c for c in ficha["calculo"]]
        # Las cadenas sin candidatos propios (operación) se contrastan enteras frente a las referencias.
        ficha["contraste"] = contrastes.get(entrada["id"]) if not entrada["grupos"] else None
        fichas.append(ficha)
    from cpd.modelos.informe import NOMBRES_MODELO

    usados = {c["modelo"] for f in fichas for g in f["grupos"] for c in g["candidatos"]}
    return {
        "generado": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "usos": USOS,
        # Nombre legible de cada candidato, el mismo que usan los informes de docs/analisis.
        "nombres": {k: v for k, v in NOMBRES_MODELO.items() if k in usados},
        "fichas": fichas,
    }


def escribir(curado: Path = CURADO, salida: Path = SALIDA) -> Path:
    """Escribe las fichas en `salida` (JSON)."""
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(json.dumps(construir(curado), ensure_ascii=False, indent=1), encoding="utf-8")
    return salida


if __name__ == "__main__":
    print(f"OK: fichas de los modelos -> {escribir()}")
