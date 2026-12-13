# Informe final de análisis · Proyecto 3: ¿dónde construir un CPD en España?

> Borrador de entrega (F3 · M4RA2). Cada cifra se lee de un fichero del repositorio; la ruta va entre paréntesis.
> Fuentes de verdad: `data/curated/modelos/`, `docs/analisis/`, `frontend/public/data/`.
> Las recomendaciones que no vienen de clase se marcan «recomendación (no viene de clase)».

## 1. Pregunta y método

**Pregunta.** ¿En qué provincias de España sería viable y rentable instalar un centro de datos (CPD), y qué
incertidumbre tiene esa respuesta?

**Método, en cinco pasos.**

1. **Panel provincia × mes.** 52 provincias y meses de 2015-01 a 2026-10: 7.384 filas y 58 columnas. Una fila es
   una provincia y un mes (R-11). Fuente: `docs/analisis/eda_panel.md`, apartado 1.
2. **Análisis exploratorio.** Distribuciones, series, correlaciones de Pearson, Spearman y Kendall, y atípicos
   tratados según R-10 (`docs/analisis/eda_panel.md`, apartados 2-8).
3. **Modelos de previsión** con backtesting por origen, sin fuga de información (R-6, R-8). Se compara cada modelo
   con baselines y se mide el acierto como 100 − WAPE, con un mínimo del 85 % (criterio D8). Resultados en
   `data/curated/modelos/control_acierto.csv` y `docs/analisis/previsiones_1_anio.md`.
4. **Simulador determinista** por provincia (`cpd.scoring.evaluar`) que da una idoneidad de 0 a 100, un filtro
   eliminatorio, el VAN, el ROI y la recuperación. Salida en `frontend/public/data/provincias_simuladas.json`.
5. **Mapa web** que consume esos JSON en modo lectura (R-21). Ver el informe de visualización.

**Qué no es.** El simulador usa supuestos comerciales y técnicos a calibrar (R-16: `config/settings.yaml`). Solo hay
previsiones a 1 año, el plazo en el que se puede demostrar que aciertan más que una referencia sin modelo.

## 2. Análisis exploratorio (EDA)

Fuente principal: `docs/analisis/eda_panel.md`.

- **Estacionalidad y tendencia de precio.** El precio spot medio fue de 167,7 €/MWh en 2022 frente a 47,7 en 2019.
  El pico de 2022 es un atípico real (crisis del gas) y se conserva (R-10) (`eda_panel.md`, figura 2).
- **Demanda.** La suma de las 19 comunidades pasa de 256,5 TWh en 2021 a 246,7 TWh en 2023. Hay celdas
  comunidad-mes marcadas como atípicas por fallo de la fuente o cociente interanual fuera de [0,6; 1,6] (tabla del
  apartado 7 de `eda_panel.md`, sobre todo julio-agosto de 2026 y octubre de 2025). Quedan en NaN y se registran en
  `data/curated/calidad_demanda_ccaa.csv`.
- **Centros de datos.** 70 CPD en 14 provincias según PeeringDB. Madrid (31) y Barcelona (13) concentran el 63 % (`frontend/public/data/provincias_simuladas.json`,
  campo `cpd_existentes`).
- **Correlación con el número de CPD.** La población (log) tiene Spearman 0,63; la temperatura media 0,30; el %
  de free cooling −0,31 (`eda_panel.md`, apartado 5).
- **Correlación con el VAN simulado.** El VAN depende casi solo de la temperatura: Spearman −0,99 con la temperatura
  y +0,96 con el % de free cooling. En el simulador, la diferencia económica entre provincias es el PUE, que sale
  del clima (`eda_panel.md`, apartado 5). Esto es una **limitación del simulador**, no un hallazgo del mercado.
- **Sentido contrario.** El VAN simulado y el número real de CPD van en sentido contrario (Spearman −0,31): el
  simulador premia el clima frío, mientras que el mercado se ha instalado donde están la conectividad y los
  clientes.
- **Multicolinealidad.** Varias variables tienen |Spearman| ≥ 0,8 (temperatura, free cooling, VAN y score). Se
  conserva el free cooling con cuidado y se usa regularización L2 en los modelos lineales (`eda_panel.md`, apartado 5).
- **Tamaño de la muestra.** Con n = 52, una correlación de 0,3 no es significativa (`eda_panel.md`, apartado 8).

Figuras existentes: `docs/figuras/eda/01_histogramas.png`, `02_boxplots.png`, `03_serie_demanda.png`,
`04_series_precio_agua.png`, `05_barras_cpd.png`, `06_dispersion.png`, `07_correlacion_pearson.png`,
`08_correlacion_spearman.png`, `09_pair_plot.png`.

## 3. Modelos y control de acierto

Hay **8 modelos**: demanda eléctrica, generación renovable, temperatura y reservas de agua a 1 año, la operación del
CPD (PUE según el clima), los CPD nuevos por municipio, el precio de la luz de los próximos 7 días y las zonas con
terremotos. Hay uno más, el precio a 1 año, que se enseña solo para comparar. Un modelo se queda si acierta más que su
referencia sin modelo (p < 0,05) y, además, cambia la clase de alguna provincia o responde a una pregunta que nada más
responde. La excepción es la operación, que es un cálculo y no un modelo que aprenda: se queda porque decide clases.
El 12/12/2026 se quitaron los que no lo cumplían: los de 10 años, el precio de la luz con sus entradas (gas, eólica,
solar e hidráulica), el % renovable, la probabilidad de CPD por provincia, las sociedades creadas, el riesgo sísmico y
el impacto local. El análisis completo está en `docs/analisis/seleccion_modelos.md`.

El 13/12/2026 volvieron dos, rehechos con datos más finos: el **precio de la luz de mañana** (diario, con gas y tiempo) y
las **zonas con terremotos** (967 zonas de 25 km). Un tercero, el **precio a 1 año**, se enseña solo para comparar (apartado 4).
Ninguno de los tres cambia la clase de ninguna provincia.

Fuente: `data/curated/modelos/control_acierto.csv`. Acierto = 100 × (1 − WAPE); un acierto ≥ 99,9 % se marcaría como
sospechoso de fuga.

| Evaluación | Validación (%) | Test (%) | Estado |
|---|---|---|---|
| Demanda por comunidad a 1 año | 96,5 | 94,8 | cumple (objetivo 90 %) |
| Reservas de agua a 1 año | 86,4 | 83,7 | no cumple (< 85 %) |
| Temperatura por provincia a 1 año | 93,3 | 92,8 | diagnóstico en °C: usar MAE, sesgo y cobertura |
| Generación renovable por comunidad a 1 año (mes a mes) | 84,6 | 88,2 | no cumple (< 85 %) |
| Generación renovable por comunidad: total de 12 meses | 90,7 | 93,5 | cumple (objetivo 90 %) |
| Operación del CPD a 1 año: consumo | 99,6 | — | cumple (objetivo 90 %) |
| Precio de la luz de mañana | 86,6 | 88,4 | cumple el 85 %, no el objetivo del 90 % |
| Precio de la luz a 1 año (solo para comparar) | 30,4 | 45,0 | no cumple (< 85 %): no se usa |

**Frente a la referencia «el mismo mes del año pasado»** (Diebold-Mariano, 48 orígenes de validación;
`significancia_modelos.json`): la demanda tiene un 21,4 % menos de error (p = 0,001), la generación renovable un
23,8 % menos de error (p < 0,001), la temperatura un 22,0 % menos de error (p < 0,001) y las reservas un
27,4 % menos de error (p < 0,001). En la operación del CPD, prever la temperatura no mejora usar la del último año
(p = 0,614), así que se usa la del último año.

**Transparencia sobre la selección de modelos.** La primera versión eligió el gradient boosting con 12 orígenes;
en test fue el peor. Se amplió la validación a 24 orígenes, y después a 48, y la regla de la combinación se fijó después de ver el
test, así que los resultados de test son orientativos (`previsiones_1_anio.md`, «Transparencia»).

## 4. Previsiones a 1 año y escenarios a 10 años

Fuentes: `docs/analisis/previsiones_1_anio.md`, `data/curated/modelos/previsiones_1_anio.json`,
`data/curated/modelos/escenarios_demanda.json`.

**Demanda por comunidad (1 año).** Modelo elegido: ETS. Acierto de 96,5 % en validación y 94,8 % en test
(`control_acierto.csv`).

**Generación renovable por comunidad (1 año).** Combinación de tres candidatos. El total de 12 meses, que es lo que usa el
mapa, acierta un 90,7 % en validación y 93,5 % en test. Mes a mes se queda en
84,6 %, por debajo del 85 %.

**Temperatura por provincia y reservas de agua por ámbito (1 año).** La temperatura acierta un
93,3 % en validación y 92,8 % en test (en °C). Las reservas, un 86,4 % en validación y 83,7 % en test: en test no llegan
al 85 %, así que se enseñan como contexto y no cambian el color del mapa.

**Precio de la luz: un modelo que acierta y otro que no.** Con los mismos datos (precio, gas, viento, sol, temperatura,
calendario) y el mismo método, el precio de mañana se acierta un 86,6 % en validación y un 88,4 % en test, y el de
dentro de un año, un 30,4 % y un 45,0 % (`docs/modelos/precio_luz.md`). La diferencia es el tiempo que hará, que se conoce
para mañana y no para dentro de un año. Gana a la mejor regla sencilla hasta 7 días vista (p < 0,001) y a un año no
(p = 0,416). Sirve para mover trabajo a los días baratos: 35,4 € por MWh movido en la prueba, el 82 % de lo posible. Se
examina con el tiempo que hizo de verdad; con el tiempo mal previsto a propósito baja a 85,5 % y 86,5 %.

**El VAN no usa ninguna previsión del precio.** Usa la media real de 12 meses y se enseña con precios que ya han ocurrido
(`frontend/public/data/previsiones.json`, campo `precio`):

| Precio de la luz en España | €/MWh | Periodo |
|---|---|---|
| Media de los últimos 12 meses (la que usa el mapa) | 80,46 | hasta 10/2026 |
| Los 12 meses seguidos más baratos | 33,28 | 12/2019 a 11/2020 |
| Los 12 meses seguidos más caros | 193,32 | 09/2021 a 08/2022 |
| El último mes | 166,66 | 10/2026 |

**Zonas con terremotos en los próximos 12 meses (P8).** Aprende con la posición de 46.039 terremotos (EMSC, 2015-2026) y da
a cada zona de 25 km la probabilidad de alguno de magnitud 3 o más. Se equivoca un 8,0 % menos que la mejor regla
sencilla (p = 0,001; un 11,4 % menos en la prueba), con una ROC-AUC de 0,84 y 0,83. De las 38 zonas que temblaron en la
prueba, 19 estaban entre sus 100 primeras; la regla «igual que el último año» acierta las mismas, así que la ventaja está en
la probabilidad. No predice terremotos grandes y no sustituye a la norma NCSE-02, que es la que cuenta en el mapa
(`docs/modelos/sismico.md`).

**Demanda a 10 años (P5): escenarios, no previsión.** El modelo a 10 años se quitó porque no superaba a «la demanda no
cambia» (p = 0,159 con 14 orígenes). La pregunta se responde con un cálculo: la demanda del último año completo
(256,3 TWh en 2025) más la red que Red Eléctrica ya ha otorgado a grandes
consumos (18.535 MW; hay otros 23.500 MW en trámite). Con un factor de
utilización de 0,8, la demanda en 2035 sería:

- sin nuevos consumos: 256,3 TWh (0,0 %);
- con el 25 % de lo otorgado: 288,8 TWh (+12,7 %);
- con el 50 %: 321,3 TWh (+25,4 %);
- con el 100 %: 386,2 TWh (+50,7 %);
- techo (otorgada y en trámite enteras): 550,9 TWh (+115,0 %).

Aragón tiene otorgado el 242,7 % de su demanda actual (`escenarios_demanda.json`, campo
`ccaa.02`). Estos escenarios **no tienen acierto medido**: el supuesto de realización es una recomendación (no viene de
clase).

## 5. Resultados del mapa por tipo de CPD

Fuente: `frontend/public/data/provincias_simuladas.json`. Cuatro tipos configurados: Edge (5 MW), Colocation (50 MW),
Hiperescala (150 MW) y Campus de IA (300 MW). El tipo por defecto es Colocation.

**Clases (Colocation, tipo por defecto).** Campo `rentabilidad_clase` de cada provincia: alta 17, media 15, baja 17 y
no rentable 3. Las tres no rentables son técnicas, no financieras: Las Palmas y Santa Cruz de Tenerife (latencia
RTT > 10 ms) y Ceuta (capacidad de acceso 0 MW frente a 74,3 MW). Ver el campo `motivos`. En el mapa, «no rentable»
se etiqueta «descartada».

**Mejores provincias (Colocation, por idoneidad).**

| Puesto | Provincia | Idoneidad (0-100) | Viabilidad técnica (0-100) | Clase | VAN (M€) |
|---|---|---|---|---|---|
| 1 | Madrid | 86,9 | 56,3 | alta | 6,08 |
| 2 | Barcelona | 85,1 | 59,6 | alta | 4,89 |
| 3 | Valencia/València | 72,3 | 57,5 | alta | 4,57 |
| 4 | Sevilla | 66,7 | 56,4 | alta | 3,77 |
| 5 | Alicante/Alacant | 66,1 | 53,1 | alta | 4,39 |

Campos de `perfiles.colocation`: `score_idoneidad` (70 % demanda de clientes + 30 % viabilidad técnica, el orden del
mapa), `score_viabilidad` y `van_eur`. La viabilidad técnica sola premia el frío y el suelo barato: Soria tiene la más
alta (83,3) y el mayor VAN (8,41 M€), pero queda la 50.ª en idoneidad (26,2, clase baja) porque apenas tiene clientes
cerca y le faltan trabajadores para la obra. Por eso la idoneidad mezcla la demanda: el orden se parece así al de los
CPD que existen hoy (correlación 0,56 en colocation).

**VAN con el precio real de 12 meses.** Entre 2,78 y 8,41 M€ por provincia, mediana 5,29 M€ (campo `van_eur`). Sin
embargo, la viabilidad técnica de las provincias viables cae entre 36,4 y 83,3 puntos y la clase sale de los tercios de
la idoneidad, no del VAN por sí solo (el VAN solo descarta si es negativo).

**Hallazgo clave: sensibilidad al precio de la luz.** El precio de equilibrio está entre 82,95 y
88,48 €/MWh (campo `precio_equilibrio_electricidad_eur_mwh`), solo unos euros por encima del que usa el mapa
(80,46 €/MWh). Con precios que ya han ocurrido (campos `van_eur_precio_*`):

| Precio de la luz | €/MWh | VAN por provincia (M€) | Provincias con VAN negativo |
|---|---|---|---|
| Los 12 meses más baratos | 33,28 | 55,6 a 57,9 | 0 de 52 |
| Los 12 meses más caros | 193,32 | −123,5 a −110,0 | 52 de 52 |
| El último mes, mantenido 20 años | 166,66 | −93,7 a −82,0 | 52 de 52 |

Un CPD de alquiler sin contrato de precio fijo solo es rentable con la luz barata. El mapa usa la **media real de 12
meses** como supuesto. Esta decisión es de diseño, no un dato del mercado.

**Contraste con los CPD existentes.** Campo `tipos_cpd[].validacion`, Spearman entre la idoneidad sin el indicador
de CPD existentes y el número de CPD actual:

| Tipo | Idoneidad (con demanda o red) | Solo técnica |
|---|---|---|
| Edge | 0,574 | −0,173 |
| Colocation | 0,558 | −0,479 |
| Hiperescala | −0,469 | −0,535 |
| Campus de IA | −0,481 | −0,530 |

Los dos primeros tipos se alinean con los CPD existentes. Los dos grandes tienen correlación **negativa**: el mapa
de hiperescala y de IA no reproduce dónde están hoy los CPD. Es un resultado a explicar, no un fallo oculto.

### 5.1 Examen con CPD nuevos: el modelo municipal (recomendación, no viene de clase)

`cpd_municipal` aprende dónde se registran los centros de datos en los municipios de Europa **sin España**, con datos
hasta 2019, y se examina con los 33 que se registraron en España de 2020 a 2026 (`data/curated/modelos/cpd_municipal.json`;
ficha completa en `docs/modelos/cpd_municipal.md`).

| Orden de los municipios | España: CPD nuevos en los 50 primeros (de 8.131) | Resto de Europa (444 CPD, 54.128 municipios) |
|---|---|---|
| Random forest (elegido en validación) | 57,6 % (19 de 33) | 30,9 % |
| Solo población | 42,4 % | 31,3 % |
| Regla «donde ya hay CPD», sin entrenar | 57,6 % | 30,9 % |
| Al azar | 0,6 % | 0,1 % |

- **Qué demuestra.** El orden es muy superior al azar y, en España, gana 15,2 puntos a la población. Con solo 33 CPD la
  diferencia no es concluyente (intervalo al 95 %: de 0,0 a 34,5).
- **Qué no demuestra.** Empata con la regla sencilla «donde ya hay CPD». El aprendizaje no aporta un orden mejor; aporta
  una cifra de altas esperadas por municipio, con un 8,6 % menos de error que la población en validación (p < 0,001).
- **Por qué acierta.** 16 de los 19 aciertos son municipios que ya tenían CPD (Madrid, Alcobendas, Barcelona).
- **Por qué falla.** 11 de los 14 fallos son el primer CPD del municipio, sin señal previa (Cerdanyola, San Sebastián
  de los Reyes), y los otros 3 son municipios pequeños.
- **Hiperescala.** Los campus anunciados no están en PeeringDB y el modelo los deja muy atrás (El Burgo de Ebro, puesto
  3.026). Se eligen por la red y el suelo, y eso lo recogen los perfiles de hiperescala e IA del mapa, no este modelo.

### 5.2 PUE del simulador frente al publicado

El simulador usaba el PUE de un CPD refrigerado por aire (1,45 a 15 °C) en los cuatro tipos. Comparado con 32 centros de
Google (`config/pue_publicado.csv`), se pasaba 0,35 de media. Hiperescala e IA usan ahora 1,11, la media que AWS publica para Europa en
2025, y suben 0,003 por °C, la pendiente de los centros de Google; el error medio baja a 0,02. Como la pendiente sale de
esos mismos centros, no es un examen a ciegas. Ningún operador publica un PUE de España. Edge y colocation no cambian.

Con menos gasto de luz, el alquiler calibrado (el mínimo múltiplo de 5 € con el que Madrid es rentable) baja de 125 a
120 €/kW·mes en hiperescala y de 135 a 130 en IA. Solo cambian de clase dos provincias, las dos de baja a media:
Albacete en hiperescala y Cádiz en IA.

## 6. Importancia de cada modelo (ablación)

Campo `tipos_cpd[].importancia` de `provincias_simuladas.json`: cuántas de las 52 provincias cambian de clase si se quita o
se cambia una sola entrada.

| Variante | Qué es | Edge | Colocation | Hiperescala | Campus de IA |
|---|---|---|---|---|---|
| Sin la cobertura renovable prevista | modelo de decisión | 0 | 6 | 4 | 2 |
| Cobertura renovable real en vez de prevista | modelo de decisión | 0 | 0 | 2 | 1 |
| Sin el PUE según el clima (modelo de operación) | modelo de decisión | 4 | 6 | 5 | 2 |
| Precio de la luz: los 12 meses más baratos | escenario | 0 | 0 | 0 | 0 |
| Precio de la luz: los 12 meses más caros | escenario | 16 | 49 | 50 | 50 |
| Precio de la luz: el último mes | escenario | 0 | 49 | 50 | 50 |
| Sin la demanda de clientes (población, INE) | dato de decisión | 28 | 34 | — | — |
| Sin la red ya otorgada a grandes consumos (REE) | dato de decisión | — | — | 2 | 3 |

«—»: ese tipo de CPD no usa ese dato.

- **Lo que más mueve el mapa es un dato, no un modelo:** la demanda de clientes en edge y colocation. El precio de la luz
  decide si hay negocio, pero no cambia el orden de las provincias.
- **Los modelos mueven pocas provincias**, y lo hacen por dos vías: la cobertura renovable prevista (demanda y generación)
  y el PUE según el clima.
- **En la cobertura renovable pesa el indicador, más que preverlo.** Con la cobertura real de los últimos 12 meses en lugar
  de la prevista solo cambian 3 casos: Cádiz (Hiperescala), La Rioja (Hiperescala) y Badajoz (Campus de IA).
- **Lo que se quitó el 12/12/2026 no movía ninguna:** el mapa de antes y el de después coinciden en clase, idoneidad,
  viabilidad técnica y VAN en las 52 provincias y los 4 tipos (`docs/analisis/seleccion_modelos.md`).

## 7. Impacto socioeconómico

Fuente: `data/curated/modelos/impacto_socioeconomico.json`. Modelo de Leontief de tipo I con las Tablas
Input-Output 2022 del INE (`docs/analisis/previsiones_1_anio.md`, «Impacto socioeconómico»). Referencia: un CPD de
50 MW de TI y 435 M€ de inversión (`impacto.cpd`).

- **Construcción (una vez).** 435 M€ de inversión, 320,6 M€ que se quedan en España, 611,3 M€ de producción inducida
  y **3.700 empleos-año** (`impacto.construccion`).
- **Operación (cada año).** 60 empleos directos y 225 indirectos, **285 en total** (multiplicador ×4,75). VAB total
  de **80,6 M€ al año** (47,0 directo y 33,6 indirecto) (`impacto.operacion`).
- **PIB provincial (2024).** El VAB directo pesa más en provincias pequeñas: Melilla 2,55 %, Ceuta 2,41 %, Soria 1,60 %,
  Ávila 1,20 % (`docs/analisis/previsiones_1_anio.md`). Madrid 0,01 % (`impacto.provincias`).

**Límite.** Son coeficientes nacionales medios de 2022, no una previsión: no tienen acierto medido. Los empleos
indirectos y de obra se reparten por toda España, así que no se comparan con el paro de una provincia.
Los 60 empleos directos, en Soria, equivalen al 2,2 % de su paro registrado (2026-10).

Figura: `docs/figuras/previsiones/18_impacto_socioeconomico.png`. Impacto local (P2):
`docs/figuras/previsiones/17_impacto_local.png`.

## 8. Respuestas a las preguntas P1-P8 (checklist, sección C)

Estado según `docs/metodologia/06_Checklist_entrega.md`, sección C. Este informe no edita la checklist.

- **P1. ¿Qué municipios son los más adecuados?** 🟡. El ranking de viabilidad es provincial. Por municipio hay un
  modelo que ordena los 8.132 municipios según los CPD que se esperan (sección 5.1): dice dónde es probable que se
  registren, no dónde es más viable. Pendiente: llevar la viabilidad (red, suelo, agua) al municipio.
- **P2. ¿Qué impacto tendrá el CPD sobre los recursos locales?** ✅. Consumo del CPD frente a la demanda de su comunidad
  en los últimos 12 meses (dato real, no previsión; `src/cpd/impacto_local.py`). Potencia máxima frente a la capacidad de acceso
  libre (0 MW en Madrid, Navarra y Ceuta: no cabe). Agua frente a la red pública (INE tabla 53447, 2024). Escala de
  comunidad, no municipal.
- **P3. ¿Existe suficiente disponibilidad energética?** 🟡. Nudos de la red por provincia (`red_provincia.py`, 88 %
  de los nudos peninsulares) y cobertura renovable prevista en el bloque de energía del score. Pendiente: enlace a
  parcelas.
- **P4. ¿Existe riesgo hídrico?** ✅. Estrés hídrico WRI, reserva hídrica y previsión de reservas a 1 año por ámbito
  (86,4 % en validación y 83,7 % en test: en test no llega al 85 %).
- **P5. ¿Cómo evolucionará la demanda eléctrica en los próximos 10 años?** ✅ con escenarios. De 256 TWh sin nuevos
  consumos a 386 TWh si se usa toda la red ya otorgada, en 2035 (sección 4). No es una previsión y no tiene
  acierto: ningún modelo a 10 años superó a «la demanda no cambia».
- **P6. ¿Cuál será el coste operativo esperado?** ✅. Simulador de OPEX (`simulator.opex_eur`) con la temperatura media
  de la provincia y el precio real de la luz de 12 meses. Calibración de precios pendiente en
  `config/settings.yaml`.
- **P7. ¿Cuál será el retorno de inversión estimado?** ✅. VAN, ROI y recuperación por provincia. Con el precio real
  de 12 meses, la recuperación de la provincia con mejor viabilidad técnica, Soria, es de 10,4 años con un ROI de 92 % (campos
  `payback_anos` y `roi`; no se ha calculado la mediana de todas las provincias). Con la luz tan cara como en los 12
  meses peores (2021-2022), el VAN es negativo en todas las provincias (sección 5).
- **P8. ¿Qué zonas presentan menor riesgo regulatorio o ambiental?** 🟡. Filtros de Natura 2000, inundación y
  sísmico, pero la zona inundable y la Red Natura no tienen dato provincial completo: las fichas muestran
  «pendiente de verificar» en 49 provincias. El riesgo sísmico sale de la norma oficial
  (NCSE-02).

## 9. Limitaciones

1. **El precio de la luz es el dato más frágil.** No se puede prever a 1 año con un acierto útil (50,4 % en
   validación), así que el mapa usa la media real de 12 meses y enseña el VAN con precios que ya han ocurrido (sección 5).
2. **El simulador solo distingue provincias por el clima.** El VAN varía poco entre provincias (2,8-8,4 M€) y
   depende sobre todo de la temperatura. Esto es una limitación del modelo económico, no una conclusión de mercado.
3. **Contraste negativo para los tipos grandes.** Hiperescala y Campus de IA no reproducen los CPD existentes.
4. **Supuestos a calibrar (R-16).** Precio del alquiler, PUE, realizaciones de la red otorgada y factor de utilización están en
   `config/settings.yaml`. Los valores de realización son recomendación (no viene de clase).
5. **Cobertura de filtros del 33-50 %.** Faltan datos provinciales de zona inundable, Red Natura 2000 y distancia a
   subestación. Las provincias quedan como «pendiente de verificar».
6. **Muestra pequeña.** n = 52 provincias; las correlaciones tienen mucha incertidumbre.
7. **Examen municipal corto.** Con 33 CPD nuevos en España, uno más o menos mueve el resultado 3 puntos. PeeringDB recoge
   sobre todo interconexión y colocation, y su fecha es la del registro, no la de apertura.
8. **Test de 1 año.** Un solo año de test por serie; el error de test es orientativo.
9. **Datos de la fuente.** REData no ha publicado bien julio y agosto de 2026 (demanda peninsular termina en junio de
   2026; `previsiones_1_anio.md`, «Limitaciones»). Las celdas atípicas se registran en
   `data/curated/calidad_demanda_ccaa.csv`.
10. **Sin previsiones a más de 1 año.** Ningún modelo a 10 años superó a «sin cambio». La demanda a 10 años se responde con
   escenarios, y la sostenibilidad a medio plazo (A3) queda sin modelo propio.

## 10. Reproducción

- Análisis y modelos: `python -m cpd.modelos` (escribe `data/curated/modelos/` y `docs/analisis/`).
- Simulador y mapa: `frontend/scripts/simular_provincias.py`, después `npm --prefix frontend run build`.
- Tests: `.\.venv\Scripts\python.exe -m pytest -q`; frontend `npm --prefix frontend test`.

## 11. Figuras

- Control de acierto: ![Control de acierto](../figuras/previsiones/08_control_acierto.png)
- Demanda por comunidad a 1 año: ![Demanda por comunidad](../figuras/previsiones/02_demanda_ccaa_1_anio.png)
- Escenarios de demanda (P5): ![Escenarios](../figuras/previsiones/19_escenarios_demanda.png)
- Impacto socioeconómico: ![Impacto socioeconómico](../figuras/previsiones/18_impacto_socioeconomico.png)
- Examen del modelo municipal: ![Examen](../figuras/modelos/cpd_municipal_examen.png)
- Curva ROC del modelo municipal: ![ROC](../figuras/modelos/cpd_municipal_roc.png)
- Precio de la luz, de mañana a un año: ![Precio de la luz](../figuras/modelos/precio_luz_plazos.png)
- Examen de las zonas con terremotos: ![Terremotos](../figuras/modelos/sismico_examen.png)
- Correlaciones de Spearman: ![Spearman](../figuras/eda/08_correlacion_spearman.png)
- Mapa web y capturas: ver `informe_visualizacion.md` (`../figuras/mapa/`).
