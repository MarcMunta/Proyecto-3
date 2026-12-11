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
EVAL_10_ANIOS = (
    "Backtesting plurianual: orígenes de validación cuyo horizonte de 10 años termina antes del origen de prueba "
    "(2015) y prueba con los 10 años siguientes reales. Elección solo con la validación."
)
FORMULA_WAPE = "Acierto = 100 × (1 − Σ|real − previsto| ÷ Σ|real|)  (100 − WAPE)"
# Marca en «calculo»: se sustituye por la previsión del modelo que de verdad se usa (texto_prevision).
PREVISION_ELEGIDO = "{prevision_elegido}"

# Para qué se usa cada modelo en la decisión. Coincide con lo que hace frontend/scripts/simular_provincias.py.
USOS: dict[str, str] = {
    "decision": "Cambia la clase del mapa",
    "escenario": "Escenario del VAN (la clase usa el dato real)",
    "entrada": "Entrada de otro modelo",
    "contexto": "Se muestra en la ficha (no cambia la clase)",
    "no_usado": "No se usa en la decisión",
}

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
        "id": "renovables_pct",
        "nombre": "Porcentaje renovable por comunidad a 1 año",
        "filas": ["Renovables por comunidad a 1 año (mes a mes)", "Renovables por comunidad: % medio de 12 meses"],
        "pregunta": "¿Qué parte de la electricidad generada en cada comunidad será renovable?",
        "uso": "contexto",
        "uso_texto": "Se muestra en la ficha. La decisión usa la cobertura renovable (generación ÷ demanda), que dice "
                     "si sobra energía verde; el porcentaje del mix no lo dice.",
        "importancia": [],
        "datos": [{"fuente": "Red Eléctrica (REData)", "variable": "Porcentaje renovable de la generación", "unidad": "%",
                   "tabla": "panel", "columna": "pct_renovable_ccaa", "fecha": "mes", "serie": "codigo_ccaa"}],
        "grupos": [(None, ("anual", "renovables"), ("anual", "renovables"))],
        "metodo": "Candidatos: ETS (con y sin tendencia, de toda la serie o de los últimos cinco años) y regresiones "
                  "de las desviaciones sobre el patrón estacional.",
        "calculo": ["% renovable = 100 × generación renovable ÷ generación total", FORMULA_WAPE],
        "evaluacion": EVAL_1_ANIO,
        "limitaciones": "Mes a mes no llega al 85 % (orientativo); la media de 12 meses sí.",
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
        "filas": ["Operación del CPD a 1 año: consumo", "Operación del CPD a 1 año: emisiones", "Operación del CPD a 10 años: consumo"],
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
        "metodo": "Cálculo físico (simulador del proyecto) evaluado con la temperatura y el mix previstos frente a los reales.",
        "calculo": [
            "PUE = PUE base de la refrigeración + 0,01 × (temperatura media − 15 °C), ajuste acotado a [−0,10; +0,15]",
            "Consumo anual (MWh) = potencia TI (MW) × factor de carga × PUE × 8.760 h",
            "Emisiones (t CO2) = consumo × (1 − fracción renovable) × factor de emisión",
            FORMULA_WAPE,
        ],
        "evaluacion": "Se compara el consumo y las emisiones calculados con la previsión de temperatura y de mix frente "
                      "a los calculados con los datos reales, en los orígenes comunes de los modelos de entrada.",
        "limitaciones": "Acierto muy alto porque el PUE cambia poco con la temperatura; la fórmula del PUE es una "
                        "heurística del proyecto (supuesto a calibrar).",
    },
    {
        "id": "impacto_local",
        "nombre": "Impacto eléctrico local (P2)",
        "filas": ["Impacto eléctrico local a 1 año (P2)"],
        "pregunta": "¿Qué parte de la electricidad de su comunidad consumiría el CPD?",
        "uso": "contexto",
        "uso_texto": "Se muestra en la ficha («Impacto en su comunidad»). El bloque «Impacto» del score usa el mismo "
                     "cociente con la demanda real de los últimos 12 meses.",
        "importancia": [],
        "datos": [
            {"fuente": "Red Eléctrica (REData)", "variable": "Demanda mensual de la comunidad", "unidad": "MWh",
             "tabla": "panel", "columna": "demanda_ccaa_mwh", "fecha": "mes", "serie": "codigo_ccaa"},
            {"fuente": "INE (tabla 53447)", "variable": "Agua suministrada por comunidad", "unidad": "m³",
             "tabla": "agua_ccaa", "columna": None, "fecha": "anio", "serie": "codigo_ccaa"},
        ],
        "grupos": [],
        "metodo": "Consumo previsto del CPD dividido por la demanda prevista de la comunidad.",
        "calculo": ["Impacto (%) = 100 × consumo anual del CPD ÷ demanda anual de la comunidad", FORMULA_WAPE],
        "evaluacion": "Se compara el porcentaje calculado con las previsiones frente al calculado con los datos reales.",
        "limitaciones": "El agua solo tiene dato anual del INE (último año publicado).",
    },
    {
        "id": "empresas",
        "nombre": "Atracción empresarial (sociedades creadas)",
        "filas": ["Atracción empresarial: sociedades creadas a 1 año (mes a mes)", "Atracción empresarial: total de 12 meses"],
        "pregunta": "¿Cuántas empresas se crearán en cada provincia en los próximos 12 meses?",
        "uso": "contexto",
        "uso_texto": "Se muestra en la ficha («Atracción empresarial») como indicador del dinamismo económico.",
        "importancia": [],
        "datos": [{"fuente": "INE (tabla 6295)", "variable": "Sociedades mercantiles constituidas", "unidad": "nº",
                   "tabla": "sociedades_provincia", "columna": "sociedades_creadas", "fecha": "mes",
                   "serie": "codigo_provincia"}],
        "grupos": [(None, ("anual", "empresas"), ("anual", "empresas"))],
        "metodo": "Candidatos de series temporales sobre la cifra mensual y sobre la cifra por día hábil (días "
                  "laborables menos festivos nacionales, con el Viernes Santo).",
        "calculo": ["Previsión del mes = previsión por día hábil × días hábiles del mes", FORMULA_WAPE],
        "evaluacion": EVAL_1_ANIO,
        "limitaciones": "No usa los festivos autonómicos ni locales.",
    },
    {
        "id": "precio",
        "nombre": "Precio de la luz a 1 año",
        "filas": ["Precio de la luz a 1 año (evaluación retrospectiva)", "Precio de la luz: media de 12 meses"],
        "pregunta": "¿Cuánto costará la electricidad en el mercado mayorista los próximos 12 meses?",
        "uso": "escenario",
        "uso_texto": "El VAN del mapa usa la media real de los últimos 12 meses. La previsión y su banda dan el VAN en "
                     "tres escenarios en la ficha, porque no llega al 85 % de acierto.",
        "importancia": ["precio_luz_previsto", "precio_luz_inferior", "precio_luz_superior"],
        "datos": [
            {"fuente": "Red Eléctrica (REData, OMIE)", "variable": "Precio medio mensual del mercado spot", "unidad": "€/MWh",
             "tabla": "panel", "columna": "precio_spot_medio_mes_eur_mwh", "fecha": "mes", "serie": None},
            {"fuente": "MIBGAS", "variable": "Precio diario del gas natural", "unidad": "€/MWh",
             "tabla": "gas_diario", "columna": "gas_mibgas_es_eur_mwh", "fecha": "fecha", "serie": None},
            {"fuente": "Red Eléctrica (REData)", "variable": "Generación nacional eólica, solar e hidráulica", "unidad": "MWh",
             "tabla": "generacion_nacional_detalle", "columna": "eolica", "fecha": "fecha", "serie": None},
        ],
        "grupos": [(None, ("anual", "precio"), ("anual", "precio"))],
        "metodo": "Candidatos: modelos estructurales (el precio explicado por el gas, el mix de generación y la "
                  "demanda previstos), ETS, mismo mes del año anterior, media de 12 meses y gradient boosting.",
        "calculo": [
            "Estructural: regresión ridge de log(precio) con log(gas), la cuota de cada tecnología (eólica, solar, "
            "hidráulica, nuclear, ciclo combinado y carbón), ciclo combinado × log(gas), el mes (seno y coseno) y "
            "log(demanda)",
            FORMULA_WAPE,
        ],
        "evaluacion": EVAL_1_ANIO,
        "limitaciones": "No llega al 85 %: el precio depende del gas y del CO2 (sin dato abierto reutilizable) y de "
                        "crisis imprevisibles. Por eso no cambia la clase del mapa.",
    },
    {
        "id": "entradas_precio",
        "nombre": "Gas y tiempo (entradas del precio)",
        "filas": [
            "Gas natural (MIBGAS) a 1 año · entrada del precio, inestable",
            "Eólica de España (tiempo) a 1 año · entrada del precio, inestable",
            "Solar de España (tiempo) a 1 año · entrada del precio, inestable",
            "Hidráulica de España (tiempo) a 1 año · entrada del precio, inestable",
        ],
        "pregunta": "¿Qué precio tendrá el gas y cuánta energía eólica, solar e hidráulica habrá?",
        "uso": "entrada",
        "uso_texto": "Solo alimentan el modelo estructural del precio de la luz.",
        "importancia": [],
        "datos": [
            {"fuente": "MIBGAS", "variable": "Precio diario del gas natural", "unidad": "€/MWh",
             "tabla": "gas_diario", "columna": "gas_mibgas_es_eur_mwh", "fecha": "fecha", "serie": None},
            {"fuente": "Red Eléctrica (REData)", "variable": "Generación nacional por tecnología", "unidad": "MWh",
             "tabla": "generacion_nacional_detalle", "columna": "total", "fecha": "fecha", "serie": None},
        ],
        "grupos": [(n, ("anual", s), ("gas_tiempo", s)) for n, s in (("Gas", "gas"), ("Eólica", "eolica"), ("Solar", "solar"), ("Hidráulica", "hidraulica"))],
        "metodo": "Gas: ETS, «sin cambio» y futuros de MIBGAS. Eólica, solar e hidráulica: ETS (de toda la serie, de "
                  "cinco años o sobre el logaritmo), climatología y persistencia de la anomalía.",
        "calculo": [FORMULA_WAPE],
        "evaluacion": EVAL_1_ANIO,
        "limitaciones": "Marcados como inestables: el gas y la hidráulica no llegan al 85 %.",
    },
    {
        "id": "demanda_10",
        "nombre": "Demanda eléctrica nacional a 10 años",
        "filas": ["Demanda nacional a 10 años (backtesting histórico)"],
        "pregunta": "¿Cuánta electricidad consumirá España dentro de 10 años?",
        "uso": "contexto",
        "uso_texto": "Base de los escenarios de demanda con los nuevos CPD (P5) del panel «Modelos».",
        "importancia": [],
        "datos": [{"fuente": "Red Eléctrica (REData)", "variable": "Demanda nacional mensual (sumada por año)",
                   "unidad": "MWh", "tabla": "demanda_limpia", "columna": "demanda_mwh", "fecha": "fecha", "serie": None}],
        "grupos": [(None, ("diez", None), ("diez", None))],
        "metodo": "Candidatos sobre la demanda anual (TWh): Holt amortiguado, tendencia lineal, deriva, media de 3 "
                  "años y «sin cambio».",
        "calculo": ["Demanda anual (TWh) = Σ demanda mensual ÷ 1.000.000", FORMULA_WAPE],
        "evaluacion": "Backtesting con orígenes de 2012 en adelante y horizontes de 1 a 10 años. No hay prueba aparte: "
                      "la serie anual es corta.",
        "limitaciones": "No incluye los nuevos grandes consumos (CPD, electrolizadores): eso lo hacen los escenarios P5.",
    },
    {
        "id": "medio_plazo",
        "nombre": "Clima y agua a 10 años",
        "filas": ["Temperatura por provincia a 10 años", "Reservas de agua a 10 años: media de la década", "Reservas de agua a 10 años: año a año"],
        "pregunta": "¿Qué temperatura y qué reservas de agua habrá de media en la próxima década?",
        "uso": "contexto",
        "uso_texto": "Se muestra en la ficha («A 10 años») con su banda; el consumo a 10 años usa esta temperatura.",
        "importancia": [],
        "datos": [
            {"fuente": "NASA POWER (mensual)", "variable": "Temperatura media mensual", "unidad": "°C",
             "tabla": "clima_mensual_largo", "columna": "tmedia_c", "fecha": "mes", "serie": "codigo_provincia"},
            {"fuente": "MITECO (boletín de embalses)", "variable": "Reserva media mensual del ámbito", "unidad": "%",
             "tabla": "reservas_ambito_mensual", "columna": "reserva_pct_media_mes", "fecha": "mes", "serie": "ambito"},
        ],
        "grupos": [("Temperatura", ("medio", "temperatura"), ("medio", "temperatura")), ("Reservas", ("medio", "reservas"), ("medio", "reservas"))],
        "metodo": "Candidatos anuales: «sin cambio», media de 10 años, media larga, tendencia de 30 años, media de 10 "
                  "años con tendencia y Holt amortiguado.",
        "calculo": ["Previsión anual de cada año de la década; la banda (10-90 %) sale de los errores del backtesting",
                    FORMULA_WAPE],
        "evaluacion": EVAL_10_ANIOS,
        "limitaciones": "Las reservas año a año no llegan al 85 % (orientativo); la media de la década sí.",
    },
    {
        "id": "prob_cpd",
        "nombre": "Presencia actual de CPD (probabilidad)",
        "filas": ["Presencia actual de CPD (prob_cpd)"],
        "pregunta": "¿Se parece la provincia a las que ya tienen centros de datos?",
        "uso": "contexto",
        "uso_texto": "Se muestra en la ficha. El score usa directamente los CPD existentes (PeeringDB) y la demanda.",
        "importancia": [],
        "datos": [
            {"fuente": "PeeringDB", "variable": "Centros de datos por provincia", "unidad": "nº",
             "tabla": "conectividad", "columna": "n_centros_datos", "fecha": None, "serie": "codigo_provincia"},
            {"fuente": "INE (padrón)", "variable": "Población por provincia", "unidad": "habitantes",
             "tabla": "poblacion", "columna": "poblacion", "fecha": "anio", "serie": "codigo_provincia"},
        ],
        "grupos": [(None, ("prob_cpd", None), ("prob_cpd", None))],
        "metodo": "Clasificación (regresión logística y variantes con población, codificación de la comunidad y "
                  "bosque aleatorio).",
        "calculo": ["P(CPD) = 1 ÷ (1 + e^−(b0 + b1·x1 + …))",
                    "Acierto = 100 × clasificaciones correctas ÷ casos (validación cruzada dejando fuera una comunidad entera)"],
        "evaluacion": "Validación cruzada geográfica: en cada pliegue se deja fuera una comunidad autónoma completa, así "
                      "el modelo no ve provincias vecinas de la que predice. Se elige el candidato con menor log-loss "
                      "(la probabilidad mejor calibrada); el acierto publicado usa el umbral calculado también fuera de "
                      "pliegue. La tabla de candidatos da el acierto con el umbral fijo de 0,5.",
        "limitaciones": "Solo 52 provincias, y pocas tienen CPD: muestra pequeña. Con la validación geográfica "
                        "(comunidades enteras fuera) su acierto baja mucho, así que se usa solo como orientación. Aprende "
                        "dónde están hoy, no dónde convendría construir.",
    },
    {
        "id": "sismico",
        "nombre": "Riesgo sísmico anual",
        "filas": ["Riesgo sísmico: algún M ≥ 3 el año siguiente"],
        "pregunta": "¿Habrá algún terremoto de magnitud 3 o más en la provincia el año que viene?",
        "uso": "no_usado",
        "uso_texto": "No se usa: no llega al 85 %. El riesgo sísmico del score sale de la norma oficial (NCSE-02).",
        "importancia": [],
        "datos": [
            {"fuente": "EMSC (FDSN)", "variable": "Terremotos M ≥ 3 por provincia y año", "unidad": "nº",
             "tabla": "sismos", "columna": "n_terremotos_m3_plus", "fecha": "anio", "serie": "codigo_provincia"},
            {"fuente": "BOE (NCSE-02)", "variable": "Aceleración sísmica básica", "unidad": "g",
             "tabla": "peligrosidad_sismica", "columna": None, "fecha": None, "serie": "codigo_provincia"},
        ],
        "grupos": [(None, ("sismico", None), ("sismico", None))],
        "metodo": "Clasificación anual con la actividad pasada y la aceleración de la norma; se elige por log-loss.",
        "calculo": ["Acierto = 100 × clasificaciones correctas ÷ casos"],
        "evaluacion": "Validación 2018-2024 y prueba 2025. Se elige el candidato con menor log-loss en validación.",
        "limitaciones": "Los terremotos no se pueden prever año a año; por eso manda la norma.",
    },
]

# Ficheros de métricas de los modelos a 1 año (anual_metricas_<clave>.csv).
METRICAS_ANUAL = {"demanda", "reservas", "temperatura", "renovables", "generacion_renovable", "empresas", "precio",
                  "gas", "eolica", "solar", "hidraulica"}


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


def _wape_por_modelo(backtesting: pd.DataFrame) -> pd.Series:
    """Acierto (100 − WAPE) de cada modelo del backtesting a 10 años."""
    error = (backtesting["prevision_twh"] - backtesting["real_twh"]).abs()
    tabla = backtesting.assign(error=error).groupby("modelo")[["error", "real_twh"]].sum()
    return 100 * (1 - tabla["error"] / tabla["real_twh"])


def candidatos(clave: tuple[str, str | None] | None, elegido: str | None, miembros: list[str], carpeta: Path) -> list[dict[str, Any]]:
    """Modelos candidatos probados con su acierto de validación y de prueba, del mejor al peor en validación.

    Las cifras salen de los ficheros de métricas de `python -m cpd.modelos`. En los clasificadores se da también el
    ROC-AUC (no depende del umbral). Marca el elegido y los que forman parte de la combinación.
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
    elif familia == "medio":
        ruta = carpeta / f"medio_plazo_metricas_{sub}.csv"
        if not ruta.exists():
            return []
        m = pd.read_csv(ruta).pivot_table(index="modelo", columns="particion", values="acierto")
        filas = [{"modelo": mo, "validacion": _r(f.get("validacion")), "prueba": _r(f.get("test"))} for mo, f in m.iterrows()]
    elif familia == "diez":
        ruta = carpeta / "backtesting_10_anios.csv"
        if not ruta.exists():
            return []
        filas = [{"modelo": mo, "validacion": _r(v), "prueba": None} for mo, v in _wape_por_modelo(pd.read_csv(ruta)).items()]
    elif familia in ("prob_cpd", "sismico"):
        ruta = carpeta / ("metricas_prob_cpd.csv" if familia == "prob_cpd" else "metricas_sismico.csv")
        if not ruta.exists():
            return []
        m = pd.read_csv(ruta)
        if familia == "prob_cpd":
            filas = [{"modelo": f.modelo, "validacion": _r(100 * f.accuracy), "prueba": None, "roc_auc": _r(f.roc_auc, 3),
                      "log_loss": _r(f.log_loss, 3)} for f in m.itertuples()]
        else:
            v = m[m["particion"] == "validacion"].set_index("modelo")
            t = m[m["particion"] == "test"].set_index("modelo")
            filas = [{"modelo": mo, "validacion": _r(100 * v.loc[mo, "accuracy"]),
                      "prueba": _r(100 * t.loc[mo, "accuracy"]) if mo in t.index else None,
                      "roc_auc": _r(v.loc[mo, "roc_auc"], 3), "log_loss": _r(v.loc[mo, "log_loss"], 3)} for mo in v.index]
    for f in filas:
        f["elegido"] = f["modelo"] == elegido
        f["en_combinacion"] = f["modelo"] in miembros
    if familia in ("prob_cpd", "sismico"):  # los clasificadores se eligen por log-loss (menor es mejor)
        return sorted(filas, key=lambda f: (not f["elegido"], f["log_loss"] if f["log_loss"] is not None else 9e9))
    return sorted(filas, key=lambda f: (f["elegido"], f["validacion"] if f["validacion"] is not None else -1), reverse=True)


def clave_contraste(clave: tuple[str, str | None] | None) -> str | None:
    """Clave de `significancia_modelos.json` de un grupo: «anual/precio», «medio/reservas», «diez», «prob_cpd»…"""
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
    elif familia == "gas_tiempo":
        d = json_de("previsiones_1_anio.json").get("gas_tiempo", {}).get("modelos", {}).get(sub, {})
    elif familia == "medio":
        d = json_de("prevision_medio_plazo.json").get(sub, {})
    elif familia == "diez":
        d = json_de("prevision_10_anios.json")
    elif familia == "prob_cpd":
        ruta = carpeta / "prob_cpd_provincia.csv"
        return (str(pd.read_csv(ruta)["modelo"].iloc[0]) if ruta.exists() else None), []
    elif familia == "sismico":
        ruta = carpeta / "metricas_sismico.csv"
        if not ruta.exists():
            return None, []
        m = pd.read_csv(ruta)
        return str(m[m["particion"] == "validacion"].set_index("modelo")["log_loss"].idxmin()), []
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


def construir(curado: Path = CURADO) -> dict[str, Any]:
    """Fichas de todos los modelos del catálogo, con los periodos y los candidatos medidos sobre los datos."""
    from cpd.modelos import significancia

    carpeta = curado / "modelos"
    contrastes = significancia.leer(carpeta)  # significancia frente a la referencia ingenua (cpd.modelos.significancia)
    cache: dict[str, pd.DataFrame | None] = {}
    fichas = []
    for entrada in CATALOGO:
        ficha = {k: v for k, v in entrada.items() if k not in ("grupos", "datos")}
        ficha["uso_etiqueta"] = USOS[entrada["uso"]]
        ficha["datos"] = [
            {k: d.get(k) for k in ("fuente", "variable", "unidad")} | periodo(d, curado, cache) for d in entrada["datos"]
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
        # Las cadenas sin candidatos propios (operación, impacto) se contrastan enteras frente a las referencias.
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
