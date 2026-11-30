# Informe final de análisis · Proyecto 3: ¿dónde construir un CPD en España?

> Borrador de entrega (F3 · M4RA2). Cada cifra se lee de un fichero del repositorio; la ruta va entre paréntesis.
> Fuentes de verdad: `data/curated/modelos/`, `docs/analisis/`, `frontend/public/data/`.
> Las recomendaciones que no vienen de clase se marcan «recomendación (no viene de clase)».

## 1. Pregunta y método

**Pregunta.** ¿En qué provincias de España sería viable y rentable instalar un centro de datos (CPD), y qué
incertidumbre tiene esa respuesta cuando se mira a 1 y a 10 años?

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

**Qué no es.** El simulador usa supuestos comerciales y técnicos a calibrar (R-16: `config/settings.yaml`). Varios
modelos no llegan al 85 % y se muestran solo como escenario.

## 2. Análisis exploratorio (EDA)

Fuente principal: `docs/analisis/eda_panel.md`.

- **Estacionalidad y tendencia de precio.** El precio spot medio fue de 167,7 €/MWh en 2022 frente a 47,7 en 2019.
  El pico de 2022 es un atípico real (crisis del gas) y se conserva (R-10) (`eda_panel.md`, figura 2).
- **Demanda.** La suma de las 19 comunidades pasa de 256,5 TWh en 2021 a 246,7 TWh en 2023. Hay celdas
  comunidad-mes marcadas como atípicas por fallo de la fuente o cociente interanual fuera de [0,6; 1,6] (tabla del
  apartado 7 de `eda_panel.md`, sobre todo julio-agosto de 2026 y octubre de 2025). Quedan en NaN y se registran en
  `data/curated/calidad_demanda_ccaa.csv`.
- **Centros de datos.** 70 CPD en 14 provincias según PeeringDB. Madrid (31) y Barcelona (13) concentran el 63 %.
  La etiqueta de `prob_cpd` es «tiene al menos uno» (`frontend/public/data/provincias_simuladas.json`, campo
  `cpd_existentes`).
- **Correlación con el número de CPD.** La población (log) tiene Spearman 0,63; la temperatura media 0,30; el %
  de free cooling −0,31 (`eda_panel.md`, apartado 5).
- **Correlación con el VAN simulado.** El VAN depende casi solo de la temperatura: Spearman −0,99 con la temperatura
  y +0,96 con el % de free cooling. En el simulador, la diferencia económica entre provincias es el PUE, que sale
  del clima (`eda_panel.md`, apartado 5). Esto es una **limitación del simulador**, no un hallazgo del mercado.
- **Sentido contrario.** El VAN simulado y el número real de CPD van en sentido contrario (Spearman −0,31): el
  simulador premia el clima frío, mientras que el mercado se ha instalado donde están la conectividad y los
  clientes.
- **Multicolinealidad.** Varias variables tienen |Spearman| ≥ 0,8 (temperatura, free cooling, VAN y score). Se
  conserva el free cooling con cuidado y se usa regularización L2 en la logística (`eda_panel.md`, apartado 5).
- **Tamaño de la muestra.** Con n = 52, una correlación de 0,3 no es significativa (`eda_panel.md`, apartado 8).

Figuras existentes: `docs/figuras/eda/01_histogramas.png`, `02_boxplots.png`, `03_serie_demanda.png`,
`04_series_precio_agua.png`, `05_barras_cpd.png`, `06_dispersion.png`, `07_correlacion_pearson.png`,
`08_correlacion_spearman.png`, `09_pair_plot.png`.

## 3. Modelos y control de acierto

Fuente: `data/curated/modelos/control_acierto.csv` (25 evaluaciones). Acierto = 100 × (1 − WAPE); en clasificación,
la accuracy. Un acierto ≥ 99,9 % se marca como sospechoso de fuga.

**Resumen de las 25 evaluaciones.**

| Estado | Nº | Ejemplos (acierto test, %) |
|---|---|---|
| Cumple (≥ 85 %, o ≥ 90 % cuando hay objetivo) | 14 | Demanda por comunidad a 1 año (95,6); Generación renovable, total de 12 meses (93,5); Operación del CPD a 10 años, consumo (99,5) |
| Diagnóstico en °C (no se evalúa con el WAPE) | 2 | Temperatura por provincia a 1 y 10 años (92,8 y 94,8): se usan MAE, sesgo y cobertura |
| No cumple (< 85 %) | 9 | Precio de la luz a 1 año (57,1); Gas natural (52,3); Reservas a 10 años, año a año (81,9); Presencia actual de CPD (accuracy 84,6 en validación) |

Los 9 modelos que no cumplen se enseñan solo como **escenario orientativo**, con aviso. No alimentan el dato del
simulador, salvo lo que indica el propio informe (`docs/analisis/previsiones_1_anio.md`, «No cumplen»).

**Lectura honesta.** El acierto cae con la antelación. Para el precio, el acierto es 73 % a 1 mes y 52 % a 12 meses
(`docs/analisis/previsiones_1_anio.md`, «¿Por qué no llega al 85 %?»). Llegar al 85 % exigiría elegir un periodo de
evaluación tranquilo, algo que el requisito D8 quiere evitar.

**Transparencia sobre la selección de modelos.** La primera versión eligió el gradient boosting con 12 orígenes;
en test fue el peor. Se amplió la validación a 24 orígenes y la regla de la combinación se fijó después de ver el
test, así que los resultados de test son orientativos (`previsiones_1_anio.md`, «Transparencia»).

## 4. Previsiones a 1 año y a 10 años

Fuentes: `docs/analisis/previsiones_1_anio.md`, `data/curated/modelos/previsiones_1_anio.json`,
`data/curated/modelos/prevision_10_anios.json`.

**Demanda por comunidad (1 año).** Modelo elegido: combinación de los 3 mejores (ETS, mismo mes del año anterior y
Ridge). Error MAPE de 3,90 % en validación y 4,39 % en test, frente a 4,88 % del mejor baseline en test
(`previsiones_1_anio.md`, apartado de demanda; `frontend/public/data/previsiones.json`, `demanda.error_test`).

**Precio de la luz (1 año).** Esta es la cifra más sensible del proyecto.

| Dato | Valor | Fuente |
|---|---|---|
| Media prevista para los próximos 12 meses | 136,86 €/MWh (136,9) | `frontend/public/data/provincias_simuladas.json`, `modelos.precio_luz.media_prevista_eur_mwh` |
| Rango (cuantiles 10-90 %) | 90,72 – 213,73 €/MWh | mismo fichero, `inferior_eur_mwh` y `superior_eur_mwh` |
| Media real de los últimos 12 meses (la que usa el mapa) | 80,46 €/MWh | mismo fichero, `precio_luz_usado_eur_mwh` |
| Error medio (MAE) validación / test | 27,06 / 34,54 €/MWh | `modelos.precio_luz.mae_validacion_eur_mwh` y `mae_test_eur_mwh` |
| Acierto a 1 año, validación / test | 61,7 % / 57,1 % | `control_acierto.csv` |
| Futuro del gas MIBGAS a 1 año | 68,77 €/MWh | `modelos.precio_luz.futuro_gas_anio_eur_mwh` |

Modelo: combinación de los 3 mejores (precio estructural con gas, tiempo y demanda; precio estructural con gas y
tiempo; ETS). Es inestable porque el gas y el tiempo de dentro de un año no se pueden saber
(`previsiones_1_anio.md`, «Gas y tiempo»). El diagnóstico muestra que incluso con gas y generación reales el precio
solo se explica en un 78,9 %: faltan CO2, demanda horaria e interconexiones (`previsiones_1_anio.md`).

**Reservas de agua por ámbito, temperatura por provincia y renovables (1 año).** Acierto en test de 85,3 % (reservas),
92,8 % (temperatura, en °C) y 88,6 % (renovables mes a mes; no cumple en validación, 84,8 %). El total de 12 meses de
la generación renovable cumple (93,5 %). Ver `control_acierto.csv`.

**Demanda nacional a 10 años (P5).** Backtesting 2012-2025, acierto 97,3 %, previsión de 251 TWh en 2026 y 244 TWh en
2035 (intervalo 10-90 %: 221-269 TWh), frente a 256 TWh en 2025 (`previsiones_1_anio.md`, «Demanda eléctrica
nacional a 10 años»). Es **tendencial**: no incluye electrificación ni nuevos CPD.

**Escenarios con los grandes consumos (P5).** La capacidad de red otorgada es 18.535 MW y la pendiente 23.500 MW
(REE). Con los supuestos de `config/settings.yaml` (factor de utilización 0,8; realizaciones 25, 50 y 100 %), la
demanda en 2035 sería (`data/curated/modelos/escenarios_demanda.json`, campo `final`):

- tendencial: 244,0 TWh (−4,8 %);
- con el 25 % de lo otorgado: 276,5 TWh (+7,9 %);
- con el 50 %: 308,9 TWh (+20,5 %);
- con el 100 %: 373,9 TWh (+45,9 %);
- techo (otorgada y en trámite enteras): 538,6 TWh (+110,1 %).

Aragón tiene otorgado el 242,7 % de su demanda actual (`escenarios_demanda.json`, campo `ccaa.02`). Estos
escenarios **no tienen acierto medido**: el supuesto de realización es una recomendación (no viene de clase).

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
alta (83,4) y el mayor VAN (8,41 M€), pero queda la 50.ª en idoneidad (26,2, clase baja) porque apenas tiene clientes
cerca y le faltan trabajadores para la obra. Por eso la idoneidad mezcla la demanda: el orden se parece así al de los
CPD que existen hoy (correlación 0,56 en colocation).

**VAN con el precio real de 12 meses.** Entre 2,78 y 8,41 M€ por provincia, mediana 5,29 M€ (campo `van_eur`). Sin
embargo, la viabilidad técnica de las provincias viables cae entre 36,5 y 83,4 puntos y la clase sale de los tercios de
la idoneidad, no del VAN por sí solo (el VAN solo descarta si es negativo).

**Hallazgo clave: sensibilidad al precio de la luz.** Con la media prevista (136,9 €/MWh) o el límite bajo (90,7
€/MWh), **49 de 52 provincias pasan a descartada**. Los 3 restantes ya eran no rentables. Con la media prevista,
el VAN queda entre −60,3 y −50,8 M€ en todas las provincias (campos `van_eur_precio_previsto`,
`van_eur_precio_inferior`). El precio de equilibrio está entre 82,95 y 88,48 €/MWh (campo
`precio_equilibrio_electricidad_eur_mwh`): cualquier precio por encima de esa banda hace el CPD no rentable en todo
el mapa.

Por eso el mapa usa la **media real de 12 meses (80,46 €/MWh)** como supuesto, y la media prevista se muestra como
escenario. Esta decisión es de diseño, no un dato del mercado.

**Contraste con los CPD existentes.** Campo `tipos_cpd[].validacion`, Spearman entre la idoneidad sin el indicador
de CPD existentes y el número de CPD actual:

| Tipo | Idoneidad (con demanda o red) | Solo técnica |
|---|---|---|
| Edge | 0,574 | −0,177 |
| Colocation | 0,558 | −0,482 |
| Hiperescala | −0,469 | −0,533 |
| Campus de IA | −0,481 | −0,530 |

Los dos primeros tipos se alinean con los CPD existentes. Los dos grandes tienen correlación **negativa**: el mapa
de hiperescala y de IA no reproduce dónde están hoy los CPD. Es un resultado a explicar, no un fallo oculto.

## 6. Importancia de cada modelo (ablación)

Campo `tipos_cpd[].importancia`: cuántas provincias cambian de clase si se quita cada modelo o se cambia su entrada.
Colocation (`provincias_simuladas.json`):

| Variante | Provincias que cambian de clase | Tipo |
|---|---|---|
| Sin el precio de la luz previsto (media) | 49 | escenario |
| Sin el precio de la luz inferior | 49 | escenario |
| Sin el precio de la luz superior | 49 | escenario |
| Sin el PUE según clima | 6 | modelo de decisión |
| Sin la cobertura renovable prevista | 6 | modelo de decisión |
| Con la cobertura renovable real en vez de prevista | 0 | modelo de decisión |
| Sin la demanda de clientes (población) | 34 | dato de decisión |

Lectura. La demanda de clientes y el precio son los factores que más mueven el mapa. Los modelos de previsión
(cobertura renovable y PUE) cambian pocas provincias. Esta lectura se apoya en un solo tipo; para Edge, la
demanda cambia 28 provincias.

**Incoherencia detectada en la documentación.** La descripción de uso de `precio_luz_*` en
`frontend/public/data/previsiones.json` (`fichas_modelos.usos.escenario`) dice «no cambia la clase», pero el
campo `importancia` del tipo Colocation muestra 49 cambios. La causa es que la clase de rentabilidad se decide por el
signo del VAN (`frontend/scripts/simular_provincias.py`, función `clases_rentabilidad`: VAN ≤ 0 → no rentable). La texto de la ficha debe corregirse
antes de la entrega.

## 7. Impacto socioeconómico

Fuente: `data/curated/modelos/impacto_socioeconomico.json`. Modelo de Leontief de tipo I con las Tablas
Input-Output 2022 del INE (`docs/analisis/previsiones_1_anio.md`, «Impacto socioeconómico»). Referencia: un CPD de
50 MW de TI y 435 M€ de inversión (`impacto.cpd`).

- **Construcción (una vez).** 435 M€ de inversión, 320,6 M€ que se quedan en España, 611,3 M€ de producción inducida
  y **3.700 empleos-año** (`impacto.construccion`).
- **Operación (cada año).** 60 empleos directos y 224 indirectos, **284 en total** (multiplicador ×4,74). VAB total
  de **80,5 M€ al año** (47,0 directo y 33,5 indirecto) (`impacto.operacion`).
- **PIB provincial (2024).** El VAB directo pesa más en provincias pequeñas: Melilla 2,56 %, Ceuta 2,42 %, Soria 1,60 %,
  Ávila 1,20 % (`docs/analisis/previsiones_1_anio.md`). Madrid 0,01 % (`impacto.provincias`).

**Límite.** Son coeficientes nacionales medios de 2022, no una previsión: no tienen acierto medido. Los empleos
indirectos y de obra se reparten por toda España, así que no se comparan con el paro de una provincia.
Los 60 empleos directos, en Soria, equivalen al 2,2 % de su paro registrado (2026-10).

Figura: `docs/figuras/previsiones/18_impacto_socioeconomico.png`. Impacto local (P2):
`docs/figuras/previsiones/17_impacto_local.png`.

## 8. Respuestas a las preguntas P1-P8 (checklist, sección C)

Estado según `docs/metodologia/06_Checklist_entrega.md`, sección C. Este informe no edita la checklist.

- **P1. ¿Qué municipios son los más adecuados?** 🟡. El ranking es provincial. El análisis municipal existe solo como
  demo sintética (`data/demo/municipios_demo.csv`, marcado «DEMO sintético»). Pendiente: dimensión municipal con
  INE y GISCO.
- **P2. ¿Qué impacto tendrá el CPD sobre los recursos locales?** ✅. Consumo previsto del CPD frente a la demanda de
  su comunidad, con un acierto de 96,1 % (`control_acierto.csv`). Potencia máxima frente a la capacidad de acceso
  libre (0 MW en Madrid, Navarra y Ceuta: no cabe). Agua frente a la red pública (INE tabla 53447, 2024). Escala de
  comunidad, no municipal.
- **P3. ¿Existe suficiente disponibilidad energética?** 🟡. Nudos de la red por provincia (`red_provincia.py`, 88 %
  de los nudos peninsulares) y cobertura renovable prevista en el bloque de energía del score. Pendiente: enlace a
  parcelas.
- **P4. ¿Existe riesgo hídrico?** ✅. Estrés hídrico WRI, reserva hídrica y previsión de reservas a 1 año por ámbito
  (acierto 85,3 % en test) y a 10 años (media de la década: 86,6 %; año a año: 81,9 %, no cumple).
- **P5. ¿Cómo evolucionará la demanda eléctrica en los próximos 10 años?** ✅. Previsión tendencial 244 TWh en 2035,
  acierto 97,3 % en backtesting, y escenarios con la red otorgada y en trámite (sección 4). Los escenarios no tienen
  acierto.
- **P6. ¿Cuál será el coste operativo esperado?** ✅. Simulador de OPEX (`simulator.opex_eur`) y temperatura media
  por provincia a 1 año (acierto 92,8 %, error medio de 0,5 °C). Calibración de precios pendiente en
  `config/settings.yaml`.
- **P7. ¿Cuál será el retorno de inversión estimado?** ✅. VAN, ROI y recuperación por provincia. Con el precio real
  de 12 meses, la recuperación de la provincia con mejor viabilidad técnica, Soria, es de 10,4 años con un ROI de 92 % (campos
  `payback_anos` y `roi`; no se ha calculado la mediana de todas las provincias). Con la media prevista, el VAN es
  negativo en todas las provincias (sección 5).
- **P8. ¿Qué zonas presentan menor riesgo regulatorio o ambiental?** 🟡. Filtros de Natura 2000, inundación y
  sísmico, pero la zona inundable y la Red Natura no tienen dato provincial completo: las fichas muestran
  «pendiente de verificar» en 49 provincias. El modelo sísmico no cumple (acierto 73,1 % en test) y no se usa.

## 9. Limitaciones

1. **El precio de la luz es el dato más frágil.** Acierto de 57,1 % a 1 año. Por eso el mapa usa la media real de 12
   meses y no la previsión, y la sensibilidad se enseña explícitamente (sección 5).
2. **El simulador solo distingue provincias por el clima.** El VAN varía poco entre provincias (2,8-8,4 M€) y
   depende sobre todo de la temperatura. Esto es una limitación del modelo económico, no una conclusión de mercado.
3. **Contraste negativo para los tipos grandes.** Hiperescala y Campus de IA no reproducen los CPD existentes.
4. **Supuestos a calibrar (R-16).** Precios, PUE, realizaciones de la red otorgada y factor de utilización están en
   `config/settings.yaml`. Los valores de realización son recomendación (no viene de clase).
5. **Cobertura de filtros del 33-50 %.** Faltan datos provinciales de zona inundable, Red Natura 2000 y distancia a
   subestación. Las provincias quedan como «pendiente de verificar».
6. **Muestra pequeña.** n = 52 provincias; las correlaciones tienen mucha incertidumbre.
7. **Test de 1 año.** Un solo año de test por serie; el error de test es orientativo.
8. **Datos de la fuente.** REData no ha publicado bien julio y agosto de 2026 (demanda peninsular termina en junio de
   2026; `previsiones_1_anio.md`, «Limitaciones»). Las celdas atípicas se registran en
   `data/curated/calidad_demanda_ccaa.csv`.
9. **Documentación a corregir.** Incoherencia entre `fichas_modelos.usos.escenario` y el campo `importancia`
   (sección 6).

## 10. Reproducción

- Análisis y modelos: `python -m cpd.modelos` (escribe `data/curated/modelos/` y `docs/analisis/`).
- Simulador y mapa: `frontend/scripts/simular_provincias.py`, después `npm --prefix frontend run build`.
- Tests: `.\.venv\Scripts\python.exe -m pytest -q`; frontend `npm --prefix frontend test`.

## 11. Figuras

- Control de acierto: ![Control de acierto](../figuras/previsiones/08_control_acierto.png)
- Precio de la luz a 1 año: ![Precio de la luz](../figuras/previsiones/01_precio_luz_1_anio.png)
- Demanda por comunidad a 1 año: ![Demanda por comunidad](../figuras/previsiones/02_demanda_ccaa_1_anio.png)
- Demanda nacional a 10 años: ![Demanda a 10 años](../figuras/previsiones/07_demanda_nacional_10_anios.png)
- Escenarios de demanda (P5): ![Escenarios](../figuras/previsiones/19_escenarios_demanda.png)
- Impacto socioeconómico: ![Impacto socioeconómico](../figuras/previsiones/18_impacto_socioeconomico.png)
- Probabilidad de CPD por provincia: ![Prob CPD](../figuras/modelos/prob_cpd_provincias.png)
- Correlaciones de Spearman: ![Spearman](../figuras/eda/08_correlacion_spearman.png)
- Mapa web y capturas: ver `informe_visualizacion.md` (`../figuras/mapa/`).
