---
tags: [metodologia, checklist, entrega, p3]
estado: borrador
actualizado: 2026-12-14
---

# 06 · Checklist de entrega

Volver a [[00_Indice]]. Ver también [[07_Estado_actual]] (resumen y plan) y [[03_Flujo_de_trabajo]] (cómo cerrar cada fila).

**Leyenda:** ✅ hecho (hay evidencia verificable) · 🟡 parcial (existe algo incompleto o sin validar) · ❌ pendiente (no encontrado en el repositorio).
**Evidencia:** ruta de archivo en el repo, o "—" si no hay.
**Responsable:** vacío hasta asignar en la fase 0.
**Estado verificado:** 17/11/2026, rama `fix/mapa-revision` (EDA, features, modelos y métricas; sin commit todavía).

Las filas marcadas con `C1`…`C5` son técnicas de las clases (ver [[Clase_2026-10-02_Data_Relation_Modelling]], [[Clase_2026-10-09_Data_Visualization_Correlation]], [[Clase_2026-10-23_Forecasting_Metricas]], [[Clase_2026-11-13_Advanced_Feature_Engineering]], [[Clase_2026-11-27_Data_Engineering]]).

> Cómo se actualiza: al cerrar una tarea, cambiar el estado, poner la evidencia (ruta o commit) y escribir la siguiente acción.
> La columna "Siguiente acción" dice qué hace falta para pasar a ✅.

## Resumen de conteos

| Sección | ✅ | 🟡 | ❌ | Total |
|---|---|---|---|---|
| A. Objetivo general | 0 | 3 | 0 | 3 |
| B. Objetivos específicos (1-10) | 5 | 5 | 0 | 10 |
| C. Preguntas funcionales (P1-P8) | 5 | 3 | 0 | 8 |
| D. Variables del CPD (enunciado) | 16 | 4 | 6 | 26 |
| E. Variables del entorno territorial (enunciado) | 24 | 15 | 9 | 48 |
| F. Entregables y evidencias | 5 | 4 | 0 | 9 |
| G. Rúbrica (nivel 6) | 1 | 2 | 0 | 3 |
| H. Resultados de aprendizaje (RA) | 0 | 4 | 5 | 9 |
| I. Técnicas de clase y de calidad de datos | 74 | 13 | 13 | 100 |
| **Total** | **130** | **53** | **33** | **216** |

Conteos verificados el 12/12/2026 contando las celdas de estado de cada fila (con un script). Si se añaden filas, recalcular.

---

## A. Objetivo general (enunciado, p. 2)

| ID | Requisito | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| A1 | Plataforma Big Data para analizar y predecir la viabilidad de instalar un CPD en cualquier municipio español | 🟡 | `src/cpd/`, `app/streamlit_app.py`, `frontend/` | | Contexto municipal INE/GISCO en DuckDB y mapa. Quedan pendientes elegibilidad y ranking municipal. |
| A2 | Proporcionar una puntuación global de viabilidad | 🟡 | `src/cpd/scoring.py` (`calcular_score_global`) | | Calibrar pesos y umbrales (`config/settings.yaml`) |
| A3 | Generar previsiones a corto y medio plazo sobre la sostenibilidad operativa del CPD | 🟡 | Corto plazo: `src/cpd/modelos/operacion.py` (PUE, consumo, emisiones, agua y reserva mínima del ámbito a 1 año por provincia; consumo 99,6 % en validación), con la temperatura (93,3 % / 92,8 %) y las reservas (86,4 % / 83,7 %) previstas a 1 año en `src/cpd/modelos/anual.py`; `docs/analisis/previsiones_1_anio.md`, `tests/test_modelos.py`. Medio plazo: solo los escenarios de demanda a 10 años (`src/cpd/modelos/escenarios.py`), sin acierto medido | | El 12/12/2026 se quitaron los modelos a 10 años porque no superaban a «no cambia» (`docs/analisis/seleccion_modelos.md`). Para volver a ✅ haría falta uno que lo supere, por ejemplo a 2-3 años |

## B. Objetivos específicos (enunciado, p. 2-3)

| ID | Requisito | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| B1 | Identificar y recopilar fuentes de datos relevantes | ✅ | `docs/datos/README.md`, `docs/datos/tablas_api.md`, `src/cpd/fuentes/`; MIBGAS; `docs/entrega/informe_origen_datos.md` (todas las fuentes con licencia y justificación de las sustituidas: AEMET pide clave → NASA POWER y Open-Meteo; Confederaciones Hidrográficas → boletín de embalses de MITECO, que agrega sus datos; fibra y 5G sin fichero provincial descargable localizado) | | — |
| B2 | Diseñar procesos ETL para integrar datos heterogéneos | 🟡 | `src/ingesta/01_…04_*.py`, `src/cpd/fuentes/actualizar.py`, `src/cpd/etl/ree.py` | | Publicación versionada en src/cpd/publicar.py y prueba de rechazo en tests/test_publicar.py. |
| B3 | Limpiar, transformar y validar los datos obtenidos | ✅ | `src/cpd/fuentes/curado.py`, `calidad.py`, `validacion.py`, tests de datos; `docs/entrega/informe_origen_datos.md` §calidad: nulos del panel por columna con su causa medida, imputación y atípicos | | — |
| B4 | Diseñar un Data Lake y un Data Warehouse | 🟡 | `data/raw/`, `data/almacen/p3_cpd.duckdb`, `src/cpd/almacen.py` | | Vistas por CCAA, cuenca y ámbito nacional en src/cpd/almacen.py. Documento docs/datos/almacenamiento.md. |
| B5 | Realizar análisis exploratorio de datos | 🟡 | `docs/analisis/eda_panel.md`, `src/cpd/modelos/eda.py` (histogramas, box plots, series, barras, dispersión, correlaciones, pair plot; `python -m cpd.modelos`) | | Notebook `notebooks/01_eda_panel.ipynb` que llame a `cpd.modelos.eda` (la fase 4 lo pide) |
| B6 | Detectar correlaciones entre variables territoriales y la viabilidad | ✅ | `docs/analisis/eda_panel.md`, `src/cpd/modelos/eda.py` §5: Pearson y Spearman frente a nº de CPD, score y VAN simulados | | — |
| B7 | Construir modelos predictivos mediante Machine Learning | ✅ | Ocho modelos, los que aciertan más que su referencia y sirven para algo, y uno más que se enseña solo para comparar (`docs/analisis/seleccion_modelos.md`): `src/cpd/modelos/anual.py` (demanda, generación renovable, temperatura y reservas a 1 año: ETS, Ridge, gradient boosting y combinación frente a baselines), `src/cpd/modelos/operacion.py` y `src/cpd/modelos/cpd_municipal.py` (random forest con 62.260 municipios de Europa, examinado con 33 CPD reales, I98), `src/cpd/modelos/precio_luz.py` (precio diario de 1 a 365 días) y `src/cpd/modelos/sismico.py` (terremotos en 967 zonas), I100; `docs/modelos/precio_luz.md`, `docs/modelos/sismico.md`, `docs/modelos/demanda_ccaa.md`, `docs/modelos/cpd_municipal.md`, `docs/analisis/metricas.md` | | — |
| B8 | Diseñar un simulador capaz de evaluar distintos escenarios | 🟡 | `src/cpd/simulator.py`, `scoring.preparar_escenario`, `app/streamlit_app.py`; 30/11/2026: ablación por modelo y tipo de CPD (`simular_provincias.importancia_tipo`, `comparar_clases`): repite el mapa sin cada modelo o con precios de la luz que ya han ocurrido y cuenta las provincias que cambian de clase (colocation: cobertura renovable 6, PUE según el clima 6, demanda de clientes 34, los 12 meses más baratos 0 y los 12 más caros 49 de 52), panel «Modelos» del mapa | | Estado técnico pendiente, auditoría de filtros y punto de equilibrio. Queda ampliar escenarios reales con datos de emplazamiento. |
| B9 | Crear dashboards interactivos para la toma de decisiones | 🟡 | `app/streamlit_app.py` (6 pestañas), `frontend/` (mapa, con selector de tipo de CPD, mano de obra en la ficha y modo daltónico) | | Panel derecho con dictamen, finanzas y modelos de la zona. Catálogo de 25 evaluaciones en el mismo panel. Queda validar con un usuario. |
| B10 | Elaborar predicciones de evolución futura mediante series temporales | ✅ | `docs/analisis/previsiones_1_anio.md`, `src/cpd/modelos/anual.py` (previsión a 1 año de la demanda y la generación renovable por comunidad, la temperatura por provincia y las reservas por ámbito; backtesting con 48 orígenes, ETS, ML y combinación); `docs/modelos/demanda_ccaa.md`; control de acierto D8 (`data/curated/modelos/control_acierto.csv`); precio diario de la luz (`src/cpd/modelos/precio_luz.py`, `docs/modelos/precio_luz.md`) | | A un año el precio de la luz no se puede prever (30,4 % y 45,0 %, no supera a una media reciente): se enseña solo para comparar y el VAN usa el real |

## C. Preguntas funcionales (enunciado, p. 3; ver [[01_Objetivo_y_alcance]])

| ID | Pregunta | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| P1 | ¿Qué municipios son los más adecuados? | 🟡 | `src/cpd/scoring.py` (`evaluar`, ranking por provincia); 12/12/2026: `src/cpd/modelos/cpd_municipal.py` ordena los 8.132 municipios por los CPD que se esperan (`data/curated/modelos/cpd_municipal_espana.csv`; los 20 primeros en la web) | | El modelo dice dónde se registrarán CPD, no dónde es más viable: falta llevar la viabilidad (red, suelo y agua) al municipio |
| P2 | ¿Qué impacto tendrá el CPD sobre los recursos locales? | ✅ | `src/cpd/impacto_local.py`: consumo del CPD sobre la demanda real de su comunidad en los últimos 12 meses, potencia máxima sobre la capacidad de acceso libre (REE; 0 MW en Madrid, Navarra y Ceuta: no cabe) y agua sobre la distribuida por la red pública de su comunidad (INE tabla 53447, 2024), con habitantes equivalentes; figura 17, ficha del mapa; `tests/test_modelos.py` | | Escala de comunidad: no hay consumo eléctrico ni de agua abierto por municipio (E8, E14) |
| P3 | ¿Existe suficiente disponibilidad energética? | 🟡 | `panel`: `nudos_acceso_ccaa`, `capacidad_demanda_rdt_disponible_mw`, `capacidad_demanda_rdt_otorgada_mw` y `_pendiente_mw` (REE, por comunidad) y por provincia (`src/cpd/fuentes/red_provincia.py`: nudos asignados con OSM y municipios del INE, 88 % de los nudos peninsulares; `red_nivel` en el mapa); cobertura renovable prevista (generación renovable / demanda, `docs/analisis/previsiones_1_anio.md`), en el bloque de energía del score | | Nudos REE en DuckDB cuando están los CSV. Enlace a parcelas pendiente. |
| P4 | ¿Existe riesgo hídrico? | ✅ | `panel`: `estres_hidrico_wri_0_1`, `reserva_hidrica_pct`, `indice_sequia_12m`; previsión de reservas a 1 año por ámbito (acierto 86,4 % en validación y 83,7 % en test; supera a «el mismo mes del año pasado» con p < 0,001) en `docs/analisis/previsiones_1_anio.md` | | Afinar la asignación provincia → ámbito; el test queda por debajo del 85 % |
| P5 | ¿Cómo evolucionará la demanda eléctrica en los próximos 10 años? | ✅ | Escenarios (`src/cpd/modelos/escenarios.py`, figura 19, campo `escenarios_demanda`): la demanda del último año completo (256,3 TWh) más la red otorgada (18.535 MW) y en trámite (23.500 MW) de REE, con el 25 %, 50 % y 100 % de lo otorgado; Aragón tiene otorgado el 243 % de su demanda. Es un cálculo con supuestos, no una previsión: el modelo a 10 años se quitó porque no superaba a «la demanda no cambia» (p = 0,159; `docs/analisis/seleccion_modelos.md`) | | Calibrar la realización de lo otorgado (sin dato abierto) |
| P6 | ¿Cuál será el coste operativo esperado? | ✅ | `simulator.opex_eur`, `desglose_opex`; `tests/test_simulator.py`; precio real de la luz de 12 meses y VAN con los 12 meses más baratos, los 12 más caros y el último mes (`cpd.features.precio`, `escenarios_precio` en `provincias_simuladas.json`); temperatura media por provincia a 1 año (acierto 93,3 % / 92,8 %) en `docs/analisis/previsiones_1_anio.md` | | Calibrar precios en `config/settings.yaml` y documentar |
| P7 | ¿Cuál será el retorno de inversión estimado? | ✅ | `simulator.van`, `roi`, `payback_anos`; tests; sensibilidad del VAN al precio de la luz en la ficha del mapa (`frontend/scripts/simular_provincias.py`) | | Sensibilidad del VAN y precio de equilibrio en mapa y Streamlit. Documentar supuestos comerciales. |
| P8 | ¿Qué zonas presentan menor riesgo regulatorio o ambiental? | 🟡 | `scoring.aplicar_filtros` (Natura 2000, inundación, sísmico); NCSE-02 por provincia; probabilidad de terremoto en 967 zonas de 25 km (`src/cpd/modelos/sismico.py`, I100); `docs/entrega/informe_origen_datos.md`: la zona inundable solo tiene valores en la demo; la fuente oficial es el SNCZI de MITECO (uso libre con cita, cubre solo parte de los cauces) | | Integrar el SNCZI por emplazamiento (no aplica a escala provincial) |

## D. Variables del CPD (enunciado, p. 2-4)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| D1 | Superficie construida (m²) | 🟡 | `simulator.dimensionado`: sala de TI = racks × 3 m² por rack con pasillos (supuesto, ejemplo de AKCP); en «Qué tiene en cuenta» (colocation: 20.001 m²) | | Superficie construida total: depende del proyecto de arquitectura |
| D2 | Número de salas técnicas | ❌ | — | | Depende del hardware y del diseño del cliente: no se estima para no inventar (se dice en «Qué tiene en cuenta») |
| D3 | Número de racks | ✅ | `simulator.dimensionado`: racks = potencia TI ÷ kW por rack (7,5 kW, Uptime Institute 2025; IA 120 kW, NVIDIA DGX GB200); `config/settings.yaml` (`densidad_kw_rack`); colocation 6.667 racks; `tests/test_simulator.py` | | — |
| D4 | Número de servidores | ❌ | — | | Depende del hardware y del diseño del cliente: no se estima para no inventar (se dice en «Qué tiene en cuenta») |
| D5 | Potencia TI instalada (MW) | ✅ | `simulator.CPDParams.potencia_ti_mw`; tipos de CPD con 5, 50 y 150 MW (D26) | | — |
| D6 | Capacidad de almacenamiento (PB) | ❌ | — | | Depende del hardware y del diseño del cliente: no se estima para no inventar (se dice en «Qué tiene en cuenta») |
| D7 | Capacidad de proceso (TFLOPS) | ❌ | — | | Depende del hardware y del diseño del cliente: no se estima para no inventar (se dice en «Qué tiene en cuenta») |
| D8 | Nivel de redundancia (Tier I-IV) | 🟡 | `CPDParams.tier` (solo informativo) | | Usar el tier en un cálculo o en un filtro |
| D9 | Consumo anual previsto (MWh) | ✅ | `simulator.consumo_anual_mwh` | | — |
| D10 | Potencia máxima demandada | ✅ | `simulator.potencia_total_mw` | | — |
| D11 | PUE | ✅ | `CPDParams.pue`, `simulator.pue_estimado` | | — |
| D12 | Porcentaje de energía renovable requerida | ✅ | `CPDParams.pct_renovable` | | — |
| D13 | Producción fotovoltaica propia | 🟡 | `CPDParams.autoproduccion_mwh` (una sola cifra) | | Separar FV y eólica o documentar que es agregada |
| D14 | Producción eólica propia | 🟡 | `CPDParams.autoproduccion_mwh` (una sola cifra) | | Igual que D13 |
| D15 | Litros/día para refrigeración | ✅ | `simulator.agua_l_dia` | | — |
| D16 | Tipo de refrigeración (aire, evaporativa, adiabática, inmersión líquida) | ✅ | `CPDParams.tipo_refrigeracion` | | Convertir en `enum` (I9) |
| D17 | WUE | ✅ | `CPDParams.wue_l_kwh` | | — |
| D18 | Tráfico medio esperado (Gbps) | ❌ | — | | Depende del hardware y del diseño del cliente: no se estima para no inventar (se dice en «Qué tiene en cuenta») |
| D19 | Tráfico pico esperado | ❌ | — | | Depende del hardware y del diseño del cliente: no se estima para no inventar (se dice en «Qué tiene en cuenta») |
| D20 | Número de operadores requeridos | ✅ | Personal fijo por tipo de CPD (`config/settings.yaml`, `personal`: 15, 60, 120 y 200), en «Qué tiene en cuenta» y en el OPEX | | Supuesto a calibrar |
| D21 | Latencia máxima admisible | ✅ | `CPDParams.latencia_max_ms`, `simulator.latencia_rtt_ms`, filtro | | — |
| D22 | Inversión inicial | ✅ | `CPDParams.inversion_eur` | | — |
| D23 | Costes operativos esperados | ✅ | `simulator.opex_eur` | | — |
| D24 | Vida útil prevista | ✅ | `CPDParams.vida_util_anos` | | — |
| D25 | Personal necesario | ✅ | `CPDParams.personal` | | — |
| D26 | Tipo de CPD (escala): edge, colocation, hiperescala y campus de IA (tipo Colossus, 300 MW) | ✅ | Clase de idoneidad con topes por red (nudos de REE) y mano de obra (`clases_idoneidad`); `config/settings.yaml` (`tipos_cpd`: potencia, inversión, personal, latencia, obreros de la obra, pesos y modelos activos de cada tipo; supuestos a calibrar), `frontend/scripts/simular_provincias.py` (perfiles por provincia), selector «Tipo de CPD» del mapa (`frontend/src/components/TipoCpd.tsx`, `conTipo`); colocation = CPD de referencia; `frontend/src/data/tipos.test.ts`, `frontend/scripts/test_simular_provincias.py` | | CAPEX con fuente (Turner & Townsend 2025-26, Madrid 10,0 US$/W; IA +8,5 %) y alquiler del edge minorista (CBRE); alquiler mayorista calibrado con Madrid (sin precio abierto): sustituirlo si se consigue un informe |


## E. Variables del entorno territorial (enunciado, p. 4-6)

### E.1 Demografía (fuentes: INE, datos abiertos de CCAA)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E1 | Población | ✅ | `panel`: `poblacion` | | — |
| E2 | Densidad de población | ✅ | Densidad provincial (hab/km²) = población INE ÷ superficie (suma de municipios GISCO LAU 2024): `src/cpd/fuentes/indicadores_provincia.py` (`data/curated/tablas/indicadores_provincia.csv`, `tests/test_indicadores_provincia.py`), bloque «Población y territorio» de la ficha | | — |
| E3 | Evolución demográfica | ✅ | Variación de la población en 1 y en 10 años (INE): `src/cpd/fuentes/indicadores_provincia.py` (`data/curated/tablas/indicadores_provincia.csv`, `tests/test_indicadores_provincia.py`), bloque «Población y territorio» de la ficha | | — |
| E4 | Tasa de envejecimiento | ✅ | % de 65 años o más y edad media por provincia, ponderados por la población municipal (INE ADRH, tabla 30832; 2015-2024): `src/cpd/fuentes/indicadores_provincia.py` (`data/curated/tablas/indicadores_provincia.csv`, `tests/test_indicadores_provincia.py`), bloque «Población y territorio» de la ficha | | — |
| E5 | Tasa de desempleo | 🟡 | `paro_registrado`, `paro_por_1000_hab`; paro por sector (construcción, industria, servicios; media de 12 meses) en `cpd.fuentes.mano_obra` y `data/curated/tablas/mano_obra.csv` (no es tasa de paro sobre activos) | | Documentar la diferencia o calcular la tasa |
| E6 | Nivel educativo | ✅ | `cpd.fuentes.mano_obra.estudios_superiores`: población de 15 años o más con educación superior por provincia (INE, Censo, último año 2024; tablas 66620 y 66623) en `mano_obra.csv`; entra en el bloque de talento del score (`pct_estudios_superiores`) y en la ficha del mapa; `tests/test_mano_obra.py` | | — |
| E48 | Mano de obra disponible para construir y operar (recomendación) | ✅ | `cpd.fuentes.mano_obra` (SEPE: paro en construcción, industria y servicios por provincia; INE: estudios superiores), paso `mano_obra` de `actualizar`; cobertura de la obra = parados de construcción e industria / obreros en el pico de cada tipo, con aviso en los motivos si es < 1 (p. ej. Soria con hiperescala: 417 frente a 1.500); bloque «Mano de obra» de la ficha | | Calibrar los obreros por tipo de CPD |

### E.2 Energía (fuentes: Red Eléctrica, MITECO)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E7 | Producción eléctrica disponible | 🟡 | `generacion_total_ccaa_mwh` (CCAA, no provincia); generación de España por tecnología (`generacion_nacional_detalle`, eólica, solar, hidráulica, nuclear, ciclo combinado, carbón); generación renovable prevista a 1 año por comunidad (mes a mes 84,6 % / 88,2 % y total de 12 meses 90,7 % / 93,5 %, con la suma de tecnologías y la hidráulica desde los embalses) | | Documentar nivel CCAA |
| E8 | Consumo eléctrico municipal | 🟡 | `demanda_ccaa_mwh` (CCAA); sin dato municipal abierto (ver `docs/datos/README.md`) | | Documentar la limitación |
| E9 | Capacidad de la red | 🟡 | `nudos_acceso_ccaa`, `capacidad_demanda_rdt_disponible_mw`; por provincia con `src/cpd/fuentes/red_provincia.py` (`tests/test_red_provincia.py`) | | 12 % de nudos sin provincia (sobre todo Canarias): usan el dato de su comunidad |
| E10 | Subestaciones cercanas | ✅ | Conteo de 220/400 kV (OSM) y distancia desde la capital a la subestación de 220-400 kV y de 400 kV más cercanas, solo en España (las islas, Ceuta y Melilla con las suyas): `src/cpd/fuentes/indicadores_provincia.py` (`data/curated/tablas/indicadores_provincia.csv`, `tests/test_indicadores_provincia.py`), bloque «Población y territorio» de la ficha | | Distancia desde el emplazamiento, no desde la capital |
| E11 | Capacidad de transporte | 🟡 | `capacidad_demanda_rdt_disponible_mw` | | Aclarar si es transporte o acceso |
| E12 | Porcentaje de renovables | ✅ | `pct_renovable_ccaa`; previsión a 1 año por comunidad en `docs/analisis/previsiones_1_anio.md` (% medio de 12 meses: acierto 89,4-92,2 %; mes a mes 84,8 %, orientativo) | | Mejorar el mes a mes (viento, lluvia y sol del mes no se pueden prever a 1 año) |

### E.3 Agua (fuentes: Confederaciones Hidrográficas, MITECO, AEMET)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E13 | Disponibilidad hídrica | 🟡 | `reserva_hidrica_pct`, `reserva_hidrica_hm3` (por ámbito) | | Explicar relación con disponibilidad real |
| E14 | Consumo hídrico municipal | 🟡 | Por comunidad: INE «Estadística sobre el suministro y saneamiento del agua» (tabla 53447, bienal 2014-2024: suministrada, registrada y distribuida, pérdidas), `ine.agua_ccaa`, `agua_ccaa.csv` | | No hay dato municipal abierto: documentado |
| E15 | Embalses cercanos | 🟡 | Reserva por ámbito hidrográfico (MITECO) | | Asociar embalse al municipio o provincia |
| E16 | Estrés hídrico | ✅ | `estres_hidrico_wri_0_1` (WRI Aqueduct) | | — |
| E17 | Sequías históricas | 🟡 | `indice_sequia_12m` (suma de 12 meses, no índice oficial) | | Documentar que no es SPI oficial |
| E18 | Calidad del agua | ✅ | % de masas de agua en buen estado global por provincia (superficiales y subterráneas), planes hidrológicos 2022-2027. MITECO, WFS oficial (CC BY 4.0), `cpd.fuentes.masas_agua`; cada masa cuenta en todas las provincias que toca. Ficha de provincia, bloque «Población y territorio». Tests: `tests/test_masas_agua.py` | | Dato, no entra en el score. La calidad del agua de consumo (SINAC) sigue sin dato por provincia: solicitud 6 enviada a Sanidad el 30/11/2026 (`docs/entrega/propuestas_datos.md`) |

### E.4 Climatología (fuentes: AEMET en el enunciado; NASA POWER y Open-Meteo en el repo)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E19 | Temperatura media anual | ✅ | `tmedia_mes_c` (mensual); media de los últimos 12 meses y de los 12 previstos por provincia en `data/curated/modelos/previsiones_1_anio.json` (`temperatura`); `temp_media_anual_c` en `provincias_simuladas.json` y en la ficha del mapa («Clima y agua»: temperatura media anual, la que usa el PUE) | | — |
| E20 | Temperatura máxima histórica | ✅ | `tmax_media_c` y máxima diaria más alta de la serie diaria de NASA POWER (2015-2026) con su fecha, en «Clima y agua»: `src/cpd/fuentes/indicadores_provincia.py` (`data/curated/tablas/indicadores_provincia.csv`, `tests/test_indicadores_provincia.py`), bloque «Población y territorio» de la ficha | | No es el récord de una estación: la celda de NASA POWER suaviza los extremos |
| E21 | Humedad relativa | ✅ | `humedad_relativa_media_pct` | | — |
| E22 | Número de días de calor extremo | ✅ | `dias_mas_35c` (umbral 35 °C) | | Justificar el umbral de "extremo" |
| E23 | Velocidad media del viento | ✅ | `viento_medio_kmh` | | — |
| E24 | Horas de free cooling (justificación del brief: un clima frío reduce costes de refrigeración) | ✅ | `horas_free_cooling`, `pct_horas_free_cooling` | | — |

### E.5 Infraestructuras de telecomunicaciones (fuentes: CNMC, Secretaría de Estado de Telecomunicaciones)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E25 | Cobertura de fibra óptica | ❌ | — | | Solo cifras nacionales (SETELECO 2025: FTTH 95,92 %); los Excel provinciales de datos.gob.es están caídos. Solicitud 4 en `docs/entrega/propuestas_datos.md` |
| E26 | Troncales de comunicaciones | ❌ | — | | Buscar fuente (OSM, Secretaría de Estado) |
| E27 | Puntos neutros de Internet | 🟡 | `n_ixp`, `distancia_ixp_km` (PeeringDB) | | Documentar fuente alternativa |
| E28 | Distancia a nodos principales | 🟡 | `distancia_ixp_km` (IXP más cercano) y `distancia_hubs_ixp_km` (al más lejano de los dos grandes nodos: las provincias con más IXP en PeeringDB, hoy Madrid y Barcelona), en el bloque de conectividad del score | | Rutas reales de fibra (hoy, línea recta × 1,5) |
| E29 | Cobertura 5G | ❌ | — | | Solo cifras nacionales (SETELECO 2025: 5G 99,27 %). Solicitud 4 en `docs/entrega/propuestas_datos.md` |

### E.6 Transporte y logística (fuentes: OSM u otras)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E30 | Distancia a autopistas | ❌ | — (en la lista de pendientes de `docs/datos/README.md`) | | Descargar OSM y calcular distancia |
| E31 | Distancia a puertos | ❌ | — | | Igual |
| E32 | Distancia a aeropuertos | ❌ | — | | Igual |
| E33 | Accesibilidad logística | ❌ | — | | Definir índice (recomendación) |

### E.7 Suelo disponible (enunciado, p. 6-7)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E34 | Precio del suelo industrial | 🟡 | `precio_suelo_urbano_eur_m2` (Transportes) en el score; además, inmuebles de uso industrial y su valor catastral medio por provincia. Catastro, estadística por municipio de 2026 (`URBANA2026.xls` y `PARCELAS2026.xls`, datos a 31/12/2025) agregada en `cpd.fuentes.indicadores_provincia.catastro_suelo`; bloque «Población y territorio» de la ficha; `tests/test_indicadores_provincia.py` | | El valor catastral no es precio de mercado por m²: no hay precio de suelo industrial abierto |
| E35 | Disponibilidad de parcelas | ✅ | Solares urbanos sin edificar por provincia: de 1 ha o más, de 0,1 a 1 ha y superficie total (ha). Catastro, estadística por municipio de 2026 (`URBANA2026.xls` y `PARCELAS2026.xls`, datos a 31/12/2025) agregada en `cpd.fuentes.indicadores_provincia.catastro_suelo`; bloque «Población y territorio» de la ficha; `tests/test_indicadores_provincia.py` | | Son solares urbanos de cualquier uso (no solo industrial); sin País Vasco ni Navarra (catastro foral) |
| E36 | Calificación urbanística | ❌ | — | | SIU del Ministerio de Vivienda con la descarga caída: solicitud 5 en `docs/entrega/propuestas_datos.md` |
| E37 | Riesgos de inundación | 🟡 | Filtro «zona inundable» en `scoring.py`; solo con valores en la demo; fuente oficial verificada: SNCZI de MITECO (`docs/entrega/informe_origen_datos.md`) | | Integrar el SNCZI por emplazamiento |
| E38 | Riesgo sísmico | ✅ | `aceleracion_sismica_capital_g`, `aceleracion_sismica_max_g`, `municipios_ab_008_o_mas` (norma NCSE-02, BOE, anejo 1; `src/cpd/fuentes/norma_sismica.py`) en el filtro de 0,16 g y el bloque de riesgos; `n_terremotos`, `magnitud_max`, `n_terremotos_m3_plus` (EMSC) | | Mapa del IGN 2015 si se publica por municipio |

### E.8 Impacto socioeconómico (enunciado, p. 7)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E39 | Empleo generado | ✅ | `src/cpd/modelos/socioeconomico.py`: modelo input-output de Leontief (tipo I) con las Tablas Input-Output 2022 del INE (`src/cpd/fuentes/ine_tio.py`, inversa interior y empleo ETC por rama): con el CAPEX de 435 M€ (8,7 M€/MW, Turner & Townsend) obra 3.700 empleos-año; operación 60 directos + 224 indirectos al año (×4,7), regenerado el 30/11/2026; figura 18, ficha del mapa; tests con una economía sintética | | Calibrar el reparto del CAPEX (`config/settings.yaml`, supuesto) |
| E40 | Inversión inducida | ✅ | Mismo modelo: de 435 M€ de CAPEX se quedan en España 321 M€ (cuota de importación real por producto) y generan 611 M€ de producción y 236 M€ de VAB; operación 80,5 M€ de VAB al año (30/11/2026) | | Tipo II (gasto de los salarios), si se pide |
| E41 | PIB municipal | 🟡 | No hay PIB municipal abierto; PIB por provincia del INE (Contabilidad Regional, tabla 82284, `ine.pib_provincias`, `pib_provincia.csv`): VAB directo del CPD sobre el PIB provincial (de 0,01 % en Madrid a 2,5 % en Melilla) | | Documentado: el dato municipal no existe en abierto |
| E42 | Atracción empresarial | ✅ | Sociedades mercantiles constituidas por provincia y mes (INE, tabla 6295, 2008-2025; `ine.sociedades_provincias`): las de los últimos 12 meses, por 10.000 habitantes y su cambio en un año (`src/cpd/indicador_empresas.py`), en la ficha del mapa | | Indicador de dinamismo con el dato real (recomendación, no viene de clase), fuera del score. Su previsión se quitó: no decidía nada |

### E.9 Impacto ambiental (enunciado, p. 7)

| ID | Variable | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| E43 | Incremento del consumo energético local | ✅ | % del consumo del CPD sobre la demanda real de su comunidad y habitantes equivalentes (`src/cpd/impacto_local.py`); `simulator.impacto_local_pct` queda para el dato municipal | | Municipal sin fuente abierta (E8) |
| E44 | Incremento del consumo hídrico | ✅ | % del agua anual del CPD sobre el agua registrada y distribuida de su comunidad (INE, tabla 53447) y habitantes equivalentes (`src/cpd/impacto_local.py`) | | — |
| E45 | Huella de carbono | ✅ | `simulator.co2_t` | | Documentar factor de emisión y alcance |
| E46 | Emisiones indirectas | 🟡 | `co2_t` (solo energía comprada) | | Aclarar alcance 2 y 3 |
| E47 | Ocupación del suelo | ❌ | — | | Calcular a partir de superficie (D1) |

## F. Entregables y evidencias (enunciado, p. 8)

| ID | Entregable / evidencia | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| F1 | Informe de origen de datos (M4RA1) | ✅ | `docs/entrega/informe_origen_datos.md` (21 entradas del catálogo y 5 fuentes más, licencias, calidad, sustituciones) y `docs/datos/README.md`; licencias confirmadas en §1.4 (SEPE, EEA y BOE abiertas; REE y PeeringDB con condiciones) y atribución en el pie del mapa | | Autorización escrita de REE y confirmación de PeeringDB (solicitudes 1 y 2 en `docs/entrega/propuestas_datos.md`) |
| F2 | Informe de cuadro de mandos (M4RA2) | 🟡 | `docs/entrega/cuadro-de-mandos.md` | | Revisar con el equipo y adjuntar capturas. |
| F3 | Informe de análisis de los datos (M4RA2) | ✅ | `docs/entrega/informe_analisis.md` (informe final integrado: EDA, modelos y acierto, previsiones, resultados por tipo de CPD, importancia de cada modelo, sensibilidad al precio de la luz, impacto y limitaciones); `docs/analisis/` (generados) | | — |
| F4 | Informe de visualización de datos (M4RA4) | ✅ | `docs/entrega/informe_visualizacion.md` con capturas de escritorio y móvil en `docs/figuras/mapa/`; panel «Modelos» (`FichasModelos.tsx`); 01/12/2026: Modelos y Datos a pantalla completa y cálculos dibujados (idoneidad apilada, bloques, cascada del VAN, VAN frente al precio, pesos por tipo, acierto en eje común, frescura) en `frontend/src/components/Calculos.tsx`; ranking de lo que más pesa en la clase y por fuente (`Importancia.tsx`) y gráficos por modelo (serie, provincias, candidatos; `GraficosModelo.tsx`) | | Medir el contraste de `texto-3`, probar con lector de pantalla y añadir capturas de las páginas nuevas al informe |
| F5 | Documentación descriptiva del sistema de gestión y almacenamiento de datos (M4RA3) | ✅ | `src/cpd/almacen.py`, `docs/datos/tablas_api.md`, diccionarios en `data/curated/` | | Documento y esquema en `docs/datos/almacenamiento.md` |
| F6 | Código fuente con comentarios en las funciones principales, en control de versiones (M4RA1-M4RA4) | 🟡 | Git (`main`, commits); comentarios por función sin verificar | | Auditar docstrings de funciones principales |
| F7 | Vídeo del sistema funcional con diversos casos de prueba (M4RA1-M4RA4) | 🟡 | `docs/entrega/cuadro-de-mandos.md` (guion con tres casos de uso y sus cifras) | | Grabar el vídeo |
| F8 | Manual de instalación y despliegue (M4RA1, M4RA3) | ✅ | `Manual/1_Manual_de_instalacion_y_despliegue.md` (y PDF): tres niveles, pasos con lo que se tiene que ver, prueba de humo, publicar y volver atrás, despliegue con `scripts/publicar_web.ps1`, errores frecuentes y pruebas del 14/12/2026 (clon nuevo, 86 vitest, build; pytest en Windows limpio en la integración continua). Camino completo desde la copia de datos `datos-2026-12-14` en un clon nuevo: descarga, publicación en 41 s, 287 tests y `--actualizar` en 34 min | | Instalarlo en otro ordenador (recomendación, no viene de clase) |
| F9 | Manual de usuario final (M4RA2, M4RA4) | 🟡 | `Manual/2_Manual_de_uso.md` (y PDF) y `Manual/3_Guia_rapida.md`: pantallas numeradas, cómo leer la ficha, dos ejemplos completos (Madrid o Zaragoza; campus de IA), avisos, límites, preguntas y glosario; 19 capturas y 3 diagramas (14/12/2026) | | Que alguien de fuera del proyecto siga la guía rápida |

## G. Rúbrica (enunciado, p. 9-10; nivel 6 = excelente)

| ID | Criterio de nivel 6 | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| G1 | Documentación: descripción exhaustiva, detallada y profesional de todos los requisitos funcionales y no funcionales y del prototipo | ✅ | `docs/entrega/requisitos.md` (funcionales del enunciado y P1-P8; no funcionales: rendimiento medido, seguridad, usabilidad, accesibilidad, mantenibilidad, portabilidad y reproducibilidad, con estado y evidencia) | | — |
| G2 | Código fuente: repositorio completo, mantenible y perfectamente organizado, con buenas prácticas | 🟡 | `src/`, `tests/`, `config/`; 226 tests pytest, 14 del script del mapa y 41 vitest (30/11/2026) | | Lint, tipos, docstrings, eliminar `app/` antiguo si no se usa |
| G3 | Vídeo: variedad de casos de uso que demuestren funcionalidad y eficacia | 🟡 | Tres casos de uso con pasos y conclusión en `docs/entrega/cuadro-de-mandos.md` | | Grabar el vídeo |

## H. Resultados de aprendizaje (RA) citados en el enunciado

Las descripciones de los RA **no aparecen en el enunciado**; solo sus códigos. Antes de cerrar estas filas, pedir la
descripción oficial al profesor o a la guía de la asignatura.

| ID | RA | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| H1 | M4RA1 | 🟡 | Ingesta y origen de datos (F1, F6); `docs/entrega/resultados_aprendizaje.md` (el enunciado no define el texto del RA) | | Confirmar el texto del RA con el profesor |
| H2 | M4RA2 | 🟡 | Informes de análisis (F3, `docs/entrega/informe_analisis.md`) y de cuadro de mandos (F2) | | Confirmar el texto del RA |
| H3 | M4RA3 | 🟡 | Almacenamiento (F5) | | Documento de almacenamiento |
| H4 | M4RA4 | 🟡 | Informe de visualización (F4) y manual de usuario (F9) | | Confirmar el texto del RA |
| H5 | M1RA5 | ❌ | Solo el vídeo como evidencia según la rúbrica (p. 11 del enunciado); `docs/entrega/resultados_aprendizaje.md` | | Grabar el vídeo y confirmar el texto del RA (el enunciado no lo define) |
| H6 | M1RA6 | ❌ | Solo el vídeo como evidencia según la rúbrica (p. 11 del enunciado); `docs/entrega/resultados_aprendizaje.md` | | Grabar el vídeo y confirmar el texto del RA (el enunciado no lo define) |
| H7 | M2RA3 | ❌ | Solo el vídeo como evidencia según la rúbrica (p. 11 del enunciado); `docs/entrega/resultados_aprendizaje.md` | | Grabar el vídeo y confirmar el texto del RA (el enunciado no lo define) |
| H8 | M2RA4 | ❌ | Solo el vídeo como evidencia según la rúbrica (p. 11 del enunciado); `docs/entrega/resultados_aprendizaje.md` | | Grabar el vídeo y confirmar el texto del RA (el enunciado no lo define) |
| H9 | M2RA5 | ❌ | Solo el vídeo como evidencia según la rúbrica (p. 11 del enunciado); `docs/entrega/resultados_aprendizaje.md` | | Grabar el vídeo y confirmar el texto del RA (el enunciado no lo define) |

## I. Técnicas de las clases y de la calidad de datos

Cada fila cita la clase y la página de la diapositiva (`C1 p.x`…`C4 p.x`). Las técnicas que el equipo considera
necesarias y que no vienen de clase aparecen marcadas como **(recomendación)**.

### I.1 Clase 02/10 · Data Modelling

| ID | Técnica | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| I1 | Tipos de datos: relacional, no relacional, tabular, no tabular (C1 p.3) | 🟡 | Tipos por fuente en `docs/datos/README.md` | | Añadir tabla de tipos en el informe de origen |
| I2 | Datos cualitativos y cuantitativos (C1 p.4) | ❌ | — | | Marcar cada variable del diccionario |
| I3 | Adquisición de datos desde open data (C1 p.5) | ✅ | INE, REE, MITECO, WRI, NASA POWER, Open-Meteo (`docs/datos/`) | | — |
| I4 | Adquisición de datos propios: foto, encuesta, registro (C1 p.5) | ❌ | — | | Decidir si se usa (no lo exige el enunciado) |
| I5 | Convertir todos los datos a un formato común (C1 p.5) | ✅ | `data/curated/panel_provincia_mes.csv` (51 columnas), `provincias_actual.csv` (66) | | — |
| I6 | Git: `fetch`, ramas `feature/…`, `pull --rebase`, `checkout -b` (C1 p.10-11) | 🟡 | Commits en `main`; sin PR ni ramas documentadas | | Aplicar [[05_Reglas_de_codigo_y_git]] desde ya |
| I7 | Equipo con roles: Dirección, Data Cleaners, Data Visualization, Data Filters, R&D (C1 p.9-10) | ❌ | — | | Asignar roles en fase 0 |
| I8 | Estructura: `data/`, `utils/`, `config/` (C1 p.12-13) | 🟡 | `data/`, `config/` existen; no hay `utils/` (las utilidades están en `src/`) | | Decidir y documentar (ver [[05_Reglas_de_codigo_y_git]]) |
| I9 | Enumeraciones (enums) (C1 p.13) | ❌ | Ninguna en `src/`, `app/`, `tests/` | | Crear enums para refrigeración, tier, estado de viabilidad |
| I10 | Justificar modelo relacional frente a no relacional (C1 p.3; examen C2 p.4) | ❌ | — | | Párrafo en la fase 5 |
| I11 | Grafos: nodos, aristas, influencers (examen C2 p.4) | ❌ | — (no es requisito) | | Decidir si se incluye (recomendación: no) |

### I.2 Clase 09/10 · Visualización y correlación

| ID | Técnica | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| I12 | Gráfico de líneas: evolución temporal (C2 p.6) | ✅ | `docs/figuras/eda/03_serie_demanda.png`, `04_series_precio_agua.png` | | — |
| I13 | Gráfico de barras: comparar categorías (C2 p.7) | ✅ | `docs/figuras/eda/05_barras_cpd.png` | | — |
| I14 | Histograma de variables numéricas (C2 p.8) | ✅ | `docs/figuras/eda/01_histogramas.png` | | — |
| I15 | Diagrama de dispersión (C2 p.9) | ✅ | `docs/figuras/eda/06_dispersion.png` | | — |
| I16 | Box plot: outliers, mediana y cuartiles (C2 p.10) | 🟡 | `docs/figuras/eda/02_boxplots.png` (temperatura y precio) | | Box plot del resto de variables en el informe de calidad (fase 2) |
| I17 | Mapa de calor de correlación (C2 p.11) | ✅ | `docs/figuras/eda/07_correlacion_pearson.png`, `08_correlacion_spearman.png` | | — |
| I18 | Gráfico de sectores (C2 p.12) | ❌ | — (no hay uso; recomendación: evitar) | | No aplica salvo caso puntual |
| I19 | Pair plot (C2 p.13) | ✅ | `docs/figuras/eda/09_pair_plot.png` | | — |
| I20 | Correlación de −1 a 1 y su interpretación (C2 p.15) | ✅ | `docs/analisis/eda_panel.md`, `src/cpd/modelos/eda.py` §5 | | — |
| I21 | Pearson: lineal, sensible a outliers (C2 p.23) | ✅ | `docs/analisis/eda_panel.md`, `src/cpd/modelos/eda.py` §5 | | — |
| I22 | Spearman: monótona, robusta (C2 p.23) | ✅ | `docs/analisis/eda_panel.md`, `src/cpd/modelos/eda.py` §5 (con comparación Pearson − Spearman) | | — |
| I23 | Kendall: muestras pequeñas (C2 p.23-24) | 🟡 | `cpd.modelos.eda.correlaciones` (calcula Kendall) | | Mostrar la tabla de Kendall en el informe |
| I24 | Correlación no implica causalidad (C2 p.18-21) | ✅ | `docs/analisis/eda_panel.md`, `src/cpd/modelos/eda.py` §5 y §8 | | — |
| I25 | Ejercicio de examen (Q1 a Q4) (C2 p.4) | ❌ | Ejercicio de clase, no entregable de P3 (sin hacer) | | Repasar preguntas 3 y 4 para el informe de modelado |
| I26 | Practicar con datasets de ejemplo (penguins, tips, breast cancer, student dropout) (C2 p.25) | ❌ | — | | Practicar EDA con uno antes de usar datos propios (recomendación) |
| I90 | Accesibilidad del color: modo daltónico del mapa (recomendación; complementa C2) | ✅ | Selector de colores de la cabecera con cuatro opciones (09/12/2026), en una lista desplegable propia que enseña los cuatro colores de cada paleta antes de elegirla (`components/Controles.tsx`, teclado WAI-ARIA, `components/listas.test.ts`): normal, rojo-verde (protanopia y deuteranopia), azul-amarillo (tritanopia) y un solo tono (`OPCIONES_PALETA` y `paletaValida` en `model/colores.ts`; las dos nuevas, validadas con el validador de paletas: banda de claridad, croma ≥ 0,10, contraste ≥ 3:1 y ΔE ≥ 8 con daltonismo; `src/i18n/i18n.test.ts`). Antes: botón «Modo daltónico» de la cabecera (`frontend/src/components/Franja.tsx`, `model/colores.ts`, `aplicarPaleta`): rampa de un solo tono azul de claro (alta) a oscuro (no rentable), validada con el validador de paletas (ordinal sobre #111214: claridad monótona, saltos ≥ 0,06, tono 6°); se recuerda en el navegador; iconos y nombres siguen junto al color; `frontend/src/data/tipos.test.ts` | | — |

### I.3 Clase 23/10 · Forecasting y métricas

| ID | Técnica | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| I27 | Causas de fallo de previsión: checklist (C3 p.4) | 🟡 | `docs/modelos/demanda_ccaa.md`, `src/cpd/features/demanda.py`, `src/cpd/modelos/anual.py` (fuga, estacionalidad, atípicos, horizonte) | | Lista explícita de las causas de C3 p.4 en el informe |
| I28 | Evitar fuga de información (C3 p.4) | ✅ | `src/cpd/features/demanda.py`, `tests/test_modelos.py` (`test_features_no_usan_datos_posteriores_a_t_menos_h`); `n_ixp` excluida en `src/cpd/features/provincia.py` | | — |
| I29 | Horizonte de previsión justificado (C3 p.4) | ✅ | 1 año, el plazo en el que se puede demostrar que el modelo mejora a su referencia (`docs/analisis/previsiones_1_anio.md`). A 10 años no se pudo demostrar y por eso no se publica (`docs/analisis/seleccion_modelos.md`) | | — |
| I30 | Ventana temporal de entrenamiento y validación (C3 p.4) | ✅ | `docs/modelos/demanda_ccaa.md`, `src/cpd/modelos/anual.py` (`Origenes`: 48 orígenes de validación y un test posterior); `tests/test_modelos.py`; en el municipal, validación 2015-2019 y examen 2020-2026 (`tests/test_cpd_municipal.py`) | | — |
| I31 | Estacionalidad (C3 p.4) | ✅ | Baseline estacional y features de mes en `docs/modelos/demanda_ccaa.md`, `src/cpd/features/demanda.py`, `src/cpd/modelos/anual.py`; `docs/figuras/eda/02_boxplots.png` | | — |
| I32 | Calidad de la previsión frente a baseline (C3 p.5-6) | ✅ | `docs/analisis/metricas.md`, `docs/analisis/previsiones_1_anio.md` (figuras 4 y 5); 01/12/2026: **significancia** de cada modelo frente a su referencia ingenua (Diebold-Mariano con corrección HLN y varianza HAC en las series, Mann-Whitney en los clasificadores; `src/cpd/modelos/significancia.py`, `tests/test_significancia.py`, `data/curated/modelos/significancia_modelos.json`) y **regresión lineal del VAN** sobre la salida de cada modelo por tipo de CPD (`regresiones_van` en `frontend/scripts/simular_provincias.py`); se ven en la ficha de cada modelo (`frontend/src/components/EstadisticaModelo.tsx`); regla «o significativo, o la referencia» con 48 orígenes de validación (`significancia.elegir_con_significancia`; tabla en `docs/analisis/metricas.md`); significancia **a lo largo de la vida del CPD** (obra, arranque, operación: `src/cpd/fases.py`, `tests/test_fases.py`, `FasesCpd.tsx`) | | — |
| I33 | Métricas de regresión: distancia al valor real (C3 p.9-11) | ✅ | `docs/analisis/metricas.md` (MAE, RMSE, MAPE); `src/cpd/modelos/metricas.py` | | — |
| I34 | Métricas de clasificación (C3 p.13) | ✅ | `docs/modelos/cpd_municipal.md` (precision, recall, F1 y exactitud del examen con CPD reales), `cpd_municipal.metricas_como_clasificador`; `tests/test_cpd_municipal.py` | | — |
| I35 | Accuracy (C3 p.14) | ✅ | `docs/analisis/metricas.md` (con clase mayoritaria) | | — |
| I36 | Precision (C3 p.14, 23) | ✅ | `docs/analisis/metricas.md` | | — |
| I37 | Recall (C3 p.14, 19) | ✅ | `docs/analisis/metricas.md` | | — |
| I38 | F-Score (C3 p.14) | ✅ | `docs/analisis/metricas.md` | | — |
| I39 | ROC-AUC: la métrica que siempre hay que mirar (C3 p.14, 19) | ✅ | `docs/modelos/cpd_municipal.md` y `docs/figuras/modelos/cpd_municipal_roc.png`; `docs/analisis/metricas.md` | | — |
| I40 | Log-Loss (C3 p.14) | ✅ | `docs/analisis/metricas.md` | | — |
| I41 | Matriz de confusión: TP, TN, FP, FN (C3 p.15-17) | ✅ | `docs/modelos/cpd_municipal.md` y web (ficha «CPD nuevos por municipio»): marcar los 50 primeros municipios, con VP, FP, FN y VN | | — |
| I42 | Errores de tipo I y tipo II (C3 p.16) | ✅ | `docs/modelos/cpd_municipal.md`: error de tipo I (municipio marcado sin CPD nuevos) y de tipo II (CPD nuevos en un municipio sin marcar), con su número y su coste | | — |
| I43 | TPR y FPR (C3 p.19) | ✅ | `docs/modelos/cpd_municipal.md` (TPR y FPR de cada orden y curva ROC) | | — |
| I44 | Umbral de decisión (C3 p.19) | ✅ | `docs/modelos/cpd_municipal.md`: el umbral es el puesto 50 de la lista, el número de municipios que se podrían estudiar a mano; la curva ROC enseña los demás | | — |
| I45 | Paradoja de la exactitud (C3 p.23) | ✅ | `docs/modelos/cpd_municipal.md`: responder siempre «no» tiene más exactitud que el modelo y no encuentra ningún CPD; `tests/test_cpd_municipal.py` | | — |
| I46 | Coste de un error no es igual para todos (C3 p.8) | ✅ | `docs/modelos/demanda_ccaa.md`, `docs/modelos/cpd_municipal.md` (coste del error de tipo I y de tipo II) | | — |
| I47 | Sesgos de los datos y cómo comprobarlos (C3 p.22-24) | ✅ | `docs/modelos/cpd_municipal.md` (tamaño del municipio, CPD previos y campus de hiperescala que el registro no recoge), `docs/modelos/demanda_ccaa.md` (por comunidad) | | — |
| I48 | Ejercicio AutoPredict (hoja de cálculo con precision y accuracy) (C3 p.18) | ❌ | Hoja de Google Sheets "PREDICTION" (lectura parcial; ver [[Clase_2026-10-23_Forecasting_Metricas]]) | | Ejercicio de clase, no entregable |

### I.4 Clase 13/11 · Advanced Feature Engineering

| ID | Técnica | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| I49 | Lags (retardos) (C4 p.7, 12-14) | ✅ | `src/cpd/features/demanda.py`, `tests/test_modelos.py` | | — |
| I50 | Ventanas móviles: media, máximo, mínimo, desviación (C4 p.7, 15) | ✅ | `src/cpd/features/demanda.py`, `tests/test_modelos.py` (medias de 3, 6 y 12 meses y desviación de 12) | | — |
| I51 | Estacionariedad y estacionalidad (C4 p.16) | ✅ | `src/cpd/modelos/estacionariedad.py`: media y desviación por año y test ADF de la demanda de las 19 comunidades (2015-2025) en nivel, log, diferencia estacional y doble diferencia: 0/19, 0/19, 3/19 y 19/19 estacionarias; figura 21 y sección del informe; `tests/test_modelos.py` | | — |
| I52 | Diferencias (C4 p.7, 17) | ✅ | `f_desv_12m` (Ridge) y `estacional_tendencia` sobre la diferencia estacional; modelo sobre diferencias `anual._ar_diferencias` (AR(1) sobre Δ₁₂ log): 96,1 % / 95,0 %, como el estacional, pero no mejora la combinación de la demanda y no se usa (documentado) | | — |
| I53 | Transformación logarítmica (log, log1p) (C4 p.8, 25-26) | ✅ | `src/cpd/features/demanda.py`, `tests/test_modelos.py`; `src/cpd/features/provincia.py` (`log_poblacion`) | | — |
| I54 | Eventos puntuales (DANA, Black Friday) (C4 p.18) | ✅ | `src/cpd/features/demanda.py`, `tests/test_modelos.py` (`f_confinamiento`) | | Añadir más eventos si se conocen |
| I55 | Escalado (scaling) (C4 p.8, 23) | ✅ | `StandardScaler` dentro del pipeline en `src/cpd/modelos/anual.py` y `src/cpd/modelos/cpd_municipal.py` (solo con entrenamiento) | | — |
| I56 | Normalización min-max (MAX-MIN) (C4 p.23) | ✅ | `src/cpd/scoring.py` (`normalizar_min_max`) | | Verificar que no altera la columna original (R-7) |
| I57 | Estandarización z-score (C4 p.23) | ✅ | `StandardScaler` (z-score) en los pipelines de `src/cpd/modelos/` | | — |
| I58 | Winsorizing (C4 p.8) | ✅ | `cpd_municipal.Winsorizador` (percentiles calculados solo con el entrenamiento de cada año) y candidato `poisson_winsor`, comparado en `docs/modelos/cpd_municipal.md`; `tests/test_cpd_municipal.py` | | — |
| I59 | Transformaciones polinómicas (C4 p.8) | ✅ | `cpd_municipal`, candidato `poisson_polinomica` (`PolynomialFeatures` de grado 2), comparado en `docs/modelos/cpd_municipal.md` | | — |
| I60 | One-hot encoding (C4 p.9, 20) | ✅ | `src/cpd/features/demanda.py`, `tests/test_modelos.py` (mes del año `f_mes_02`…`f_mes_12`) | | — |
| I61 | Frequency encoding (C4 p.9, 21) | ✅ | `frecuencia_pais` (parte de los municipios que es de cada país) en `src/cpd/features/municipal.py` y candidato `poisson_frecuencia_pais`, comparado en `docs/modelos/cpd_municipal.md`; `tests/test_cpd_municipal.py` | | — |
| I62 | Target encoding (C4 p.9) | ✅ | `log_cpd_pais_por_millon` en `src/cpd/features/municipal.py`: CPD por habitante del país, contando solo los años anteriores (sin fuga), en todos los candidatos del modelo municipal salvo los de población; `docs/modelos/cpd_municipal.md` | | — |
| I63 | Embeddings (C4 p.9) | ❌ | — (opcional, "super-ultra-advanced") | | No prioritario |
| I64 | Variables semánticas: zona climática, región, ranking, extracciones (C4 p.10, 27-28) | 🟡 | `ccaa`, `ambito_hidrografico`, `extrapeninsular` (`src/cpd/features/provincia.py`), ranking en `scoring.evaluar` | | Añadir zona climática y extracciones |
| I65 | Rankings como variable (C4 p.10) | ✅ | `src/cpd/scoring.py` (ranking) | | — |
| I66 | Presentar ideas, debilidades y oportunidades (IDEA, WEAKNESS, OPORTUNITY) (C4 p.30) | ❌ | — | | Registrar un DAFO por equipo (recomendación) |

### I.5 Calidad de datos y tratamiento (énfasis del encargo)

| ID | Técnica | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| I67 | Limpieza: tipos, duplicados, codificación (recomendación) | 🟡 | `src/cpd/fuentes/curado.py`, `src/ingesta/utils.py`, tests de datos | | Informe de calidad (fase 2) |
| I68 | Valores ausentes: política explícita (recomendación) | 🟡 | `curado.py` (NaN); demanda imposible → NaN con registro en `data/curated/calidad_demanda_ccaa.csv`; imputación solo como entrada de modelos en `src/cpd/features/demanda.py` | | Tabla de nulos y decisiones por variable |
| I69 | Atípicos (outliers): detección y decisión (recomendación; box plot C2 p.10) | 🟡 | Demanda por CCAA: `src/cpd/fuentes/calidad.py` (regla y causa comprobada en REData), `data/curated/calidad_demanda_ccaa.csv`, `docs/datos/tablas_api.md` §9, `docs/analisis/eda_panel.md` §7 | | Detección y registro en el resto de variables |
| I70 | Escalar y normalizar sin perder datos (recomendación; C4 p.23 y R-7) | ✅ | R-7 en los modelos: columnas originales intactas y escalador ajustado solo con entrenamiento | | — |

### I.6 Clase 27/11 · Data Mining & Data Engineering

| ID | Técnica | Estado | Evidencia | Responsable | Siguiente acción |
|---|---|---|---|---|---|
| I71 | Ingesta batch frente a continua; polling frente a streaming (C5 p.4-6) | ✅ | `src/cpd/fuentes/actualizar.py` (batch completo e incremental; `--rapido` para tiempo real); polling en `frontend/src/live/usePolling.ts`. Streaming no hace falta (ninguna variable cambia en segundos) | | — |
| I72 | ETL frente a ELT (C5 p.4) | ✅ | ETL en `src/cpd/fuentes/` (raw → `data/curated/tablas`); ELT con SQL dentro de DuckDB en `src/cpd/almacen.py` (`dw`, `gold`) | | — |
| I73 | Filtrar en la API antes de descargar (C5 p.13) | ✅ | `country=ES` (PeeringDB), cajas geográficas (EMSC, Overpass, Natura 2000), solo las variables necesarias (NASA POWER, Open-Meteo) | | — |
| I74 | Paginación: offset, página, cursor (C5 p.12) | 🟡 | Ninguna API usada pagina; las series largas se piden por bloques de años (`ree.py`, `sismicidad.py`, `nasa_power.py`) | | Aplicarla si se añade una API paginada |
| I75 | Batching: varios elementos por petición (C5 p.14) | ✅ | `src/cpd/fuentes/meteo.py` (`TAMANO_LOTE = 52`: las 52 provincias en una petición) | | — |
| I76 | Paralelización con límite de simultaneidad (C5 p.15-16) | ✅ | `http.en_paralelo` (hilos, orden conservado); NASA POWER con 4 hilos (`nasa_power.HILOS`); `tests/test_fuentes.py` | | Medir el tiempo de una actualización completa |
| I77 | Rate limiting y HTTP 429 (C5 p.17) | ✅ | `http._esperar_turno` (pausa mínima con cerrojo, también entre hilos); 429 → `Retry-After` o 65 s; `tests/test_fuentes.py` | | — |
| I78 | Reintentos con backoff exponencial y jitter (C5 p.18-19) | ✅ | `http.espera_backoff` (2, 4, 8… s, tope 60 s, +25 % de jitter) en `http.pedir`; `tests/test_fuentes.py` | | — |
| I79 | Caché: estático frente a dinámico, TTL (C5 p.20) | ✅ | `http.leer_cache_json(ruta, ttl_horas)`; PeeringDB con TTL de 7 días; años cerrados siempre de caché; `tests/test_fuentes.py` | | — |
| I80 | Parquet: formato columnar, binario y con tipos (C5 p.23-25) | ✅ | `capas.tablas_a_parquet` (Silver en Parquet zstd si el CSV cambió); `panel_provincia_mes.parquet`; `tests/test_capas.py` | | — |
| I81 | DuckDB frente a pandas (C5 p.27-28) | ✅ | Almacén `data/almacen/p3_cpd.duckdb`; comparación medida en `gold.formatos` (Parquet 3,9× más pequeño; DuckDB sobre Parquet ~57× más rápido que sobre CSV) | | — |
| I82 | OLTP frente a OLAP (C5 p.29-31) | ✅ | Decisión en [[Clase_2026-11-27_Data_Engineering]] y R-21: P3 es OLAP (DuckDB) | | — |
| I83 | ORM / SQLAlchemy (C5 p.32) | ❌ | — (no aplica: no hay datos transaccionales; ver R-21) | | No prioritario |
| I84 | Data lake por capas Bronze / Silver / Gold (C5 p.34) | ✅ | `src/cpd/capas.py` (`CAPAS`), esquema `gold` del almacén, R-20; `tests/test_capas.py` | | — |
| I85 | Calidad de datos en el paso de Bronze a Silver (C5 p.35) | 🟡 | `src/cpd/fuentes/calidad.py`, `curado.py`; ver I67-I69 | | Informe de calidad (I67-I69) |
| I86 | Trazabilidad y no descargar dos veces (C5 p.36) | ✅ | `data/raw/_registro_descargas.csv`, `meta.carga`, caché de `data/raw/api/`; R-17 y R-18 | | — |
| I87 | Watermarks y carga incremental (C5 p.36) | ✅ | `capas.watermarks` y `guardar_historial` (`data/almacen/historial_watermarks.csv`), `gold.watermark`; `tests/test_capas.py` | | Usar el watermark para decidir qué pedir en `actualizar` |
| I88 | At least once frente a exactly once (C5 p.36) | ✅ | Escrituras atómicas e idempotentes: `.part` en `http.descargar_archivo` y `capas.tablas_a_parquet`, `.tmp.duckdb` en `almacen.construir`; repetir no duplica | | — |
| I89 | Dashboard sobre DuckDB que solo lee (C5 p.36) | ✅ | Panel «Datos» del mapa (`#/datos`, `frontend/src/components/CatalogoDatos.tsx`): fuentes y APIs con su origen, descargas, base de datos por esquema, capas, frescura, Bronze y CSV frente a Parquet; lee `datos.json` (`cpd.capas.exportar_web`, en modo lectura) de la versión publicada; `frontend/src/data/datosApis.test.ts`, `tests/test_publicar.py` | | Informe de cuadro de mandos (F) |
| I91 | Validación externa del mapa contra la realidad (recomendación) | ✅ | `frontend/scripts/simular_provincias.py` (`contraste`: Spearman de la idoneidad con los 70 CPD de PeeringDB sin ese indicador en el score; colocation +0,56, edge +0,57); mezcla demanda/viabilidad elegida por validación (`peso_demanda` en `settings.yaml`); red otorgada como condición en M1; explicado en «Qué tiene en cuenta» del mapa; `frontend/scripts/test_simular_provincias.py` | | Hecho: Zaragoza, Huesca y Badajoz (fijan el peso) y Toledo, Guadalajara y Ciudad Real (fuera de muestra, 16.º-20.º de 52) |
| I92 | Selector de idioma español / inglés en la web (recomendación; para presentar en inglés) | ✅ | Botones ES | EN de la cabecera (`frontend/src/components/Franja.tsx`); núcleo en `frontend/src/i18n/` (`t()` para los textos de la interfaz, `td()` con diccionarios por panel para los textos que vienen de los JSON); números y meses según el idioma (`format.ts`); se recuerda en el navegador y acepta `?lang=en`; cambia sin recargar (comprobado en el navegador en mapa, ficha, Modelos y Datos, 1.440 y 375 px); `src/i18n/i18n.test.ts` | | Revisar con el equipo la redacción inglesa de los textos largos |
| I93 | Presentación sencilla en inglés con figuras isométricas (recomendación) | 🟡 | Deck de 11 diapositivas (artefacto privado de Claude, enlace en [[07_Estado_actual]]); figuras en `docs/presentacion/figuras/`: `viga-idoneidad` (idoneidad = 0,7 × demanda + 0,3 × técnica), `balanza-van` (VAN), `banco-entrenamiento` (cómo aprende y se elige un modelo) y `banco-backtesting` (`--en`); cada figura lee sus cifras de un JSON sacado de los datos publicados | | Poner los nombres del equipo en la portada y ensayar con la web en directo |
| I94 | Controles propios: listas desplegables, buscadores y tipo de CPD con teclado (recomendación; complementa I90 e I92) | ✅ | `frontend/src/components/Controles.tsx` (`Desplegable` en lugar del `<select>` nativo, con filtro sin tildes para las 52 provincias; `Buscador` con lupa y botón de borrar) y flechas en el tipo de CPD (`TipoCpd.tsx`); lógica de teclado y filtro en `components/listas.ts` con 10 tests; comprobado en el navegador con ratón y teclado a 1.024 y 375 px, en español e inglés | | |
| I95 | Ficha de la demanda sin afirmaciones engañosas: texto del cálculo y regresión del VAN con la temperatura fija (recomendación; complementa I32) | ✅ | 11/12/2026, rama `fix/ficha-demanda`. (1) El «Cálculo» de cada ficha dice el modelo que se publica (`fichas.texto_prevision`): en la demanda, «la del modelo elegido, sin combinar: ETS», no «la media de los modelos combinados». (2) «¿Cuánto mueve la rentabilidad?» añade la misma regresión con la temperatura de la provincia como control (`significancia.regresion_controlada`, en `regresion_van.<modelo>.controlada` de `provincias_simuladas.json`; no se aplica a temperatura, operación ni medio plazo, que son el propio clima). Con la temperatura fija el VAN de los cuatro tipos de CPD no cambia (depende solo del PUE, que sale de la temperatura), así que la asociación de la demanda (−0,33 M€ por cada 10.000 GWh, p = 0,02) y la de los demás modelos se marca «no significativa con la misma temperatura». Tests: 260 de Python (3 nuevos en `test_significancia.py` y `test_fichas.py`) y 74 del frontend; comprobado en el navegador en español e inglés | | |
| I96 | Demanda eléctrica por provincia en la capa Gold (recomendación; REData solo publica por comunidad) | ✅ | 11/12/2026, rama `feature/gold-demanda-provincia`. `cpd.almacen._demanda_provincia_estimada` crea `gold.demanda_provincia_mes` en DuckDB (7.384 filas: 52 provincias × 142 meses, 2015-01 a 2026-10). Las 9 provincias que son su propia comunidad llevan el dato de REData; las otras 43, la demanda de la comunidad × su cuota de población del INE (`es_estimacion`, `metodo`; en 2026 se usa la población de 2025, `anio_poblacion`). Las provincias suman la demanda de la comunidad (diferencia < 0,001 MWh; 254,89 TWh en 2025 en las dos tablas). Test en `tests/test_almacen.py`; 276 tests de Python. Documentado en `docs/datos/almacenamiento.md` | | |
| I97 | Bronze, Silver y Gold de todos los datos en DuckDB y catálogo para abrirlos a mano (recomendación; complementa F5/B4 e I96) | ✅ | 11/12/2026, rama `feature/gold-demanda-provincia`. `cpd.linaje.cargar_capas` crea en el almacén (y en cada publicación) los esquemas `bronze` (52 objetos de `data/raw`: 41 vistas SQL con 7,4 millones de filas crudas y 11 Excel/ZIP/PDF con las columnas leídas con Python), `silver` (36 tablas, 321.000 filas) y `gold` (96 tablas: panel, salidas de los 15 modelos, tablas del panel de datos y `dw`), más `meta.catalogo`, `meta.columnas` (≈3.000 columnas con tipo y descripción) y `meta.linaje` (qué usa y produce cada modelo en cada capa). `python -m cpd.catalogo --abrir` genera `data/almacen/catalogo/` con la vista por modelo y por capa, el visor de filas de cada tabla y su CSV para Excel. Corrige `scripts/abrir_datos.ps1`, que pasaba `--publicado` a `cpd.almacen` sin que existiera. Tests en `tests/test_linaje.py`; 284 tests de Python. Documentado en `docs/datos/almacenamiento.md` | | |
| I98 | Modelos comparados con CPD reales: modelo municipal y PUE publicado (recomendación; complementa B7, P1 e I91) | ✅ | 12/12/2026, rama `feature/modelo-municipal-cpd`. (1) `cpd.modelos.cpd_municipal`: 8 candidatos, elegido con validación anual 2015-2019 en Europa sin España; examen con los 33 CPD registrados en España en 2020-2026: 19 caen en los 50 primeros municipios (57,6 %; población 42,4 %; regla «donde ya hay CPD» 57,6 %). **Empata con la regla sencilla** y la ventaja sobre la población no es concluyente (IC95 0,0 a 34,5 puntos); la ficha explica cada acierto y cada fallo. (2) `cpd.modelos.pue_real`: PUE de hiperescala e IA corregido con `config/pue_publicado.csv` (error medio en 32 centros de Google: de +0,35 a +0,02); alquiler recalibrado con la misma regla (125→120 y 135→130 €/kW·mes); cambian de clase Albacete (hiperescala) y Cádiz (IA), de baja a media. (3) Web: sección «Los modelos frente a los CPD reales» en Modelos, ES/EN, comprobada en el navegador a 1.440 y 375 px. `tests/test_cpd_municipal.py`, `tests/test_pue_real.py`, `frontend/src/data/examen.test.ts` | | Decidir si colocation usa el PUE publicado del sector (1,38); no cambia ninguna clase. Buscar una fuente con fechas de apertura de campus de hiperescala |
| I99 | Solo los modelos que sirven: análisis de utilidad y limpieza (recomendación; complementa B7, B10 e I98) | ✅ | 12/12/2026, rama `feature/modelo-municipal-cpd`. Un modelo se queda si acierta más que su referencia y, además, cambia la clase de alguna provincia o responde a una pregunta que nadie más responde. Quedan seis: demanda, generación renovable, temperatura y reservas a 1 año, operación (PUE por clima; excepción: no gana a repetir el último año, p = 0,614, pero es el cálculo que fija el consumo) y CPD por municipio. Se quitan los de 10 años (demanda, temperatura y agua), el precio de la luz con el gas y la eólica, solar e hidráulica, el % renovable, las sociedades creadas, la probabilidad de CPD por provincia y el sísmico; el impacto local queda como cálculo con datos reales. Comprobado con el mapa de antes y el de después: 0 de 52 provincias cambian de clase, idoneidad o VAN en los cuatro tipos de CPD. El VAN según el precio de la luz usa los 12 meses reales más baratos y más caros. `docs/analisis/seleccion_modelos.md`; tabla «Modelos que se han quitado» en la página Modelos, ES/EN, revisada a 1.440 y 375 px; 274 tests de Python y 80 del frontend | | A3 baja a 🟡: sin modelo a medio plazo |
| I100 | Un modelo que acierta y otro que no (precio de la luz) y terremotos por zonas, con machine learning (recomendación; complementa B7, B10, P6, P8 e I99) | ✅ | 13/12/2026, rama `feature/modelo-municipal-cpd`. (1) `cpd.modelos.precio_luz`: el mismo método (ridge, gradient boosting, extra trees y su media, reentrenados cada trimestre) con 83 variables diarias de precio, gas, tiempo y calendario, a 12 plazos. Mañana: 86,6 % en validación y 88,4 % en prueba, frente a 82,2 y 81,1 % de repetir el precio de hoy (p < 0,001); gana hasta 7 días vista. A un año: 30,4 y 45,0 %, **no gana** (p = 0,416) y solo se enseña para comparar. Se mide qué pasa sin el tiempo (82,3 y 82,4 %), con el tiempo mal previsto (85,5 y 86,5 %) y sin el gas, y cuánto ahorra mover trabajo a los días baratos (31,3 y 35,4 €/MWh movido; el 10 % de carga movible es un supuesto). (2) `cpd.modelos.sismico`: 46.039 terremotos del EMSC en celdas de 0,25°; un 8,0 % menos de error que la mejor regla (p = 0,001, 6 ventanas) y un 11,4 % en la prueba; 19 de las 38 zonas que temblaron estaban en sus 100 primeras, las mismas que con la regla «igual que el último año», y así se dice. Tabla curada nueva `terremotos`. **Ninguno cambia la clase ni el VAN:** comparado el mapa de antes y el de después, 0 de 52 provincias cambian. Web: dos secciones nuevas en Modelos y tres fichas, ES/EN, revisadas a 1.440 y 375 px. `tests/test_precio_luz.py`, `tests/test_sismico.py`, `frontend/src/data/luz.test.ts` y `sismico.test.ts`; 278 tests de Python y 86 del frontend | | El precio se examina con el tiempo que hizo de verdad: guardar a partir de ahora las previsiones de Open-Meteo permitiría medirlo con el previsto |
| I101 | Todas las tablas en páginas .html para la presentación (recomendación; complementa I97) | ✅ | 14/12/2026, rama `post-presentacion`. `src/cpd/tablas_html/` y `python -m cpd.tablas_html --abrir`: portada y 157 páginas en `data/almacen/tablas_html/` (fuera de git) con todas las filas y columnas, que se cargan al bajar; buscar, ordenar e ir a una fila. Incluye Excel, Access, shapefile, PDF y JSON. Contactos de PeeringDB ocultos (R-14). Comprobado en Chrome desde el disco y con DuckDB valor a valor en 113 tablas; originales con la misma huella. Pruebas: `tests/test_tablas_html.py`. Guía: `docs/datos/almacenamiento.md` |
| I102 | Documento «Por qué A Coruña» para defender el resultado en la presentación (recomendación; complementa I93) | ✅ | 16/12/2026, rama `post-presentacion`, commit `644cc89`. `docs/presentacion/a-coruna/generar.py` crea `por_que_a_coruna.html` y `Por_que_A_Coruna.pdf` (18 páginas A4): orden de la web (clase y VAN), demanda, técnica por bloques e indicadores, idoneidad, tercios y topes, VAN paso a paso, precios y escenarios de la luz, campus de IA, hiperescala y edge, robustez, puntos débiles, preguntas y fuentes, con 9 gráficos. `datos.py` vuelve a calcular sub-scores, técnica, demanda y VAN con `cpd.scoring`, `cpd.simulator` y `simular_provincias.py` y para el script si algo no cuadra con la publicación `20261213T173224Z`. Revisado página a página. Pruebas: `tests/test_por_que_a_coruna.py` | | Ensayar la explicación con la web abierta |
| I103 | Diapositiva Full HD «Por qué A Coruña sale la primera» para presentar (recomendación; complementa I102) | ✅ | 16/12/2026, rama `post-presentacion`, commit `644cc89`. `docs/presentacion/a-coruna/resumen.py` crea `resumen_a_coruna.html`: una página de 1920 × 1080, tema oscuro del mapa web, 5 gráficos SVG (idoneidad = 0,7 × demanda + 0,3 × técnica, VAN de las 17 de clase alta, temperatura y VAN de 52 provincias, VAN según el precio de la luz, tercio alto del campus de IA) y 8 pasos con →, ← y A. Usa `datos.reunir()` y se para si alguna frase deja de ser cierta. Revisada a 1920 × 1080 y 1366 × 768 en Chrome; teclas probadas en el navegador. Pruebas: `tests/test_por_que_a_coruna.py` | | Ensayar con la diapositiva a pantalla completa (F11) |
| I104 | Página por capa en las tablas .html: qué se hizo, gráficos y columnas (recomendación; complementa I101) | ✅ | 16/12/2026, rama `post-presentacion`, commit `550960a`. En la portada de `data/almacen/tablas_html/` el nombre de cada capa abre `bronze.html`, `silver.html` o `gold.html`: pasos de lo que se hizo con sus reglas (R-1, R-2, R-4, R-5, R-10, R-17, R-21), cifras, dos gráficos de barras y debajo todas las tablas de la capa; cada una abre su página con las filas y despliega sus columnas con tipo y, si existe, descripción. Buscador por tabla o columna. La portada tiene además la vista «Por modelo» (por defecto): los 14 grupos de `meta.linaje` con lo que cada modelo usa en Bronze, Silver y Gold y lo que escribe, cada tabla enlazada a sus filas. Cifras y barras salen de `meta.catalogo`, `meta.linaje` y `meta.columnas` (`src/cpd/tablas_html/resumen.py`). Probado en el navegador (1440 × 900 y móvil, tema oscuro y claro, buscador, abrir tabla y volver), sin errores en consola. Pruebas: `tests/test_tablas_html.py` (313 en total) | | Enseñarla en la presentación desde la portada |
| I105 | PDF «Bronze, Silver y Gold»: qué es cada capa y qué limpieza se hizo en cada una para la demanda por comunidad y el precio de mañana (recomendación; complementa I104) | ✅ | 17/12/2026, rama `post-presentacion`, commit `965267f`. `python docs/presentacion/capas-y-limpieza/generar.py` escribe `Capas_y_limpieza.pdf` (10 páginas) y su HTML. Responde que el precio de mañana es ML (Ridge, 88,4 % en la prueba frente al 81,1 % de repetir el precio de hoy) y que la demanda la gana el ETS, estadístico. Explica las tres capas (R-20) y sigue un dato real por cada capa: Madrid en julio de 2026 (JSON de REData → `ccaa_demanda` → vacío en el panel, cociente 0,048) y los 96 cuartos de hora del 14/11/2026 → su media en `precios_diarios`. Gráficos SVG: camino de un dato, demanda de Madrid, mapa de los 37 meses apartados por motivo, validación y prueba, precio diario con máximo y mínimo, qué sabe el modelo hoy, real frente a previsto y acierto por horizonte. Todas las cifras salen del almacén publicado, de `data/curated/modelos/` y de `data/raw/` (solo lectura); el script se para si el ejemplo Bronze no coincide con Silver. Revisado página a página | | Regenerar si se vuelve a publicar el almacén |
| I106 | Diapositivas Full HD «Bronze, Silver y Gold» para presentar: las tres capas, la limpieza de cada modelo y las reglas (recomendación; resume I105) | ✅ | 17/12/2026, rama `post-presentacion`. `python docs/presentacion/capas-y-limpieza/resumen.py` escribe dos HTML de 1920 × 1080: `diapositiva_1_capas.html` y `diapositiva_2_limpieza.html` (sustituyen a `resumen_capas.html`). Tema oscuro de la web, letras dentro del fichero (sin internet) y presentación por partes: → muestra el bloque siguiente y, al acabar la primera, abre la segunda; ← vuelve (desde la segunda, a la primera); A todo; Inicio. Diapositiva 1: qué se hace y qué no en cada capa (53, 39 y 65 tablas), el camino de un dato, Madrid en julio de 2026 capa a capa y las reglas R-1, R-2, R-4, R-5, R-8, R-9, R-10, R-17, R-18, R-20 y R-21. Diapositiva 2: los 37 meses de demanda apartados por motivo, los 96 precios del 14/11/2026 y su media, por qué baja la luz a mediodía (64 €/MWh de 12 a 15 h frente a 214 de 18 a 22 h; la explicación del mercado va marcada como no sacada de los datos), qué ve el modelo (con el aviso del tiempo real de mañana: 82,4 % sin él), el precio diario de la luz con máximo y mínimo (aclara que es solo la luz, en €/MWh con 1 MWh = 1.000 kWh, y explica los dos extremos con datos: el gas a 224 €/MWh el 8/3/2022 y 42 de 92 cuartos de hora bajo cero el 29/3/2026), y el examen con fechas no vistas. Textos simplificados. Reutiliza `generar.reunir()` y se para si el ejemplo ya no tiene el valle de mediodía. Revisado con capturas a 1920 × 1080 y con el teclado en Chrome (ida y vuelta entre los dos ficheros) | | Regenerar si se vuelve a publicar el almacén |
| I107 | «Cómo puntúa el mapa»: PDF que explica la arquitectura del scoring y diapositiva Full HD con la estética de las nuestras (recomendación; corrige `arquitectura-cpd.html`) | ✅ | 17/12/2026, rama `post-presentacion`. `docs/presentacion/arquitectura/`: `datos.py` lee el código, `config/settings.yaml` y la versión publicada del mapa (2026-10) y lo comprueba con `assert` (pesos de cada tipo, idoneidad y técnica de A Coruña, nota de demanda con el logaritmo de la población, conectividad 71,0 + 67,8 → 69,4, PUE según el clima, 3 de 9 modelos que cambian la clase). `resumen.py` escribe `diapositiva_arquitectura.html` (1920 × 1080, tema oscuro, por partes con →): embudo de 5 pasos, mapa de calor de pesos, pendiente de edge a campus de IA, reparto de la idoneidad y las 9 provincias con más idoneidad que A Coruña en IA, todas en «baja» por red u obra. `generar.py` escribe `Arquitectura_scoring.pdf` (A4, 9 páginas): filtros, 0-100 por indicador, pesos, idoneidad, clase, modelos (significancia y ablación), escenarios de precio y preguntas. Corrige tres errores del HTML original: filtros, «la mejor saca 100 en cada bloque» y las reglas de la clase. Revisado con capturas | | Regenerar si se vuelve a publicar el mapa. Mejora: el docstring de `clases_idoneidad` dice «score de viabilidad» pero recibe la idoneidad |
| I108 | «Las fórmulas del mapa y de los modelos»: PDF y presentación HTML (recomendación) | ✅ | 17/12/2026, rama `post-presentacion`. `docs/presentacion/formulas/generar.py` escribe `formulas.html` y `Formulas_del_mapa_y_los_modelos.pdf` (A4, 23 páginas): cada fórmula con su pregunta, símbolos y unidades, `fichero:función` y un ejemplo con cifras de A Coruña recalculado con el código del proyecto y comprobado con `assert`. `presentacion.py` escribe tres HTML de 1920 × 1080 (MathML, sin internet): `Formulas_diapositivas.html` (las 38), `Formulas_esenciales.html` (las que dan la nota y el color) y `Formulas_clave.html` (2 diapositivas: técnica e idoneidad; VAN y regla de decisión). Hecho en una sesión paralela | | Regenerar si se vuelve a publicar el mapa |

---

## Cómo mantener esta checklist

1. Cada tarea cierra al menos una fila: cambiar estado, poner evidencia (ruta o commit corto) y dejar la siguiente acción.
2. Una fila solo pasa a ✅ si la evidencia **se puede verificar** por un tercero.
3. Revisar esta tabla en la reunión semanal ([[07_Estado_actual]], plan).
4. Las filas nuevas se añaden al final de su sección, con el siguiente ID libre.
