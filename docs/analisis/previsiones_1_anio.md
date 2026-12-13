# Previsiones a 1 año: demanda, reservas de agua, temperatura y generación renovable

> Generado por `python -m cpd.modelos` el 13/12/2026. No editar a mano: se sobrescribe al volver a ejecutar.

Previsión mes a mes de los **12 meses siguientes** al último dato con el modelo que menos se equivoca a 1 año. Código:
`src/cpd/modelos/anual.py`. Este informe es el que alimenta el mapa. Qué modelos hubo, cuáles se quitaron y por qué:
[selección de modelos](seleccion_modelos.md).

## Control de acierto (requisito: 85 % ≤ acierto < 99,9 %)

**Acierto** = 100 × (1 − WAPE), con WAPE = Σ|real − previsto| / Σ|real|. Se usa el WAPE y no
100 − MAPE porque el MAPE se dispara en los meses con valores muy bajos: prever 30 GWh renovables en un mes que tuvo 10
cuenta como un 200 % de error. Un acierto de 99,9 % o más se marca como **sospechoso**: casi seguro
indica una fuga de información. `cpd_municipal` no está en la tabla: cuenta CPD en municipios donde casi siempre hay 0, y
responder «ninguno» acertaría más del 99 % sin servir de nada; se juzga con su [examen](../modelos/cpd_municipal.md). Lo mismo
pasa con las [zonas con terremotos](../modelos/sismico.md). El control se ejecuta en cada `python -m cpd.modelos` y avisa en la consola.

![Control de acierto](../figuras/previsiones/08_control_acierto.png)

| Modelo | Acierto validación / backtesting | Acierto test | Cómo se mide | Estado |
|---|---|---|---|---|
| Demanda por comunidad a 1 año | 96,5 % | 94,8 % | 100 − WAPE | cumple (objetivo 90 %) |
| Reservas de agua a 1 año | 86,4 % | 83,7 % | 100 − WAPE | no cumple (< 85 %) |
| Temperatura por provincia a 1 año | 93,3 % | 92,8 % | 100 − WAPE (en °C) | diagnóstico en °C: usar MAE, sesgo y cobertura |
| Generación renovable por comunidad a 1 año (mes a mes) | 84,6 % | 88,2 % | 100 − WAPE (MWh) | no cumple (< 85 %) |
| Generación renovable por comunidad: total de 12 meses | 90,7 % | 93,5 % | 100 − WAPE del total anual | cumple (objetivo 90 %) |
| Operación del CPD a 1 año: consumo | 99,6 % | — | 100 − WAPE del total anual (48 orígenes) | cumple (objetivo 90 %) |
| Precio de la luz de mañana | 86,6 % | 88,4 % | 100 − WAPE del precio de cada día, 1 día antes | cumple |
| Precio de la luz a 1 año (solo para comparar) | 30,4 % | 45,0 % | 100 − WAPE del precio de cada día, 365 días antes | no cumple (< 85 %) |

**No cumplen:** Reservas de agua a 1 año (no cumple (< 85 %)); Temperatura por provincia a 1 año (diagnóstico en °C: usar MAE, sesgo y cobertura); Generación renovable por comunidad a 1 año (mes a mes) (no cumple (< 85 %)); Precio de la luz a 1 año (solo para comparar) (no cumple (< 85 %)). El precio de la luz a 1 año no se usa: está para comparar con el de mañana. Lo demás se enseña como orientativo, con el aviso, y no cambia el color del mapa; de la generación renovable se usa el total de 12 meses.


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
5. **Test:** un año entero que ningún modelo ha visto (origen 2025-06 en la demanda).

**Transparencia.** La regla de la combinación y el paso de 12 a 24 orígenes se fijaron después de ver un primer test, así
que los resultados de test son orientativos y no una prueba totalmente independiente.

## Precio de la luz del VAN: datos reales, sin previsión

El VAN **no usa un precio previsto**: a un año ningún modelo gana a una media reciente ([ficha](../modelos/precio_luz.md)), aunque el
mismo método sí acierta de 1 a 7 días vista. El mapa usa la media real de los últimos 12 meses (**80,5 €/MWh**, hasta 2026-10) y prueba el VAN
con precios que sí han ocurrido desde 2015-01: los 12 meses más baratos, 33 €/MWh (2019-12 a 2020-11); los más caros,
193 €/MWh (2021-09 a 2022-08); y el último mes, 167 €/MWh (2026-10).

## Demanda eléctrica por comunidad autónoma

![Demanda por comunidad](../../docs/figuras/previsiones/02_demanda_ccaa_1_anio.png)

**Figura 3.** Últimos 3 años y previsión a 1 año de cada comunidad, con su intervalo (10-90 %).

| Modelo | Validación (% MAPE) | Test (% MAPE) |
|---|---|---|
| ETS (Holt-Winters amortiguado) **(elegido)** | 4,00 | 5,28 |
| Combinación de los 3 mejores | 4,31 | 4,39 |
| Ridge (ML) (en la combinación) | 5,03 | 4,70 |
| Mismo mes del año anterior (estacional) (en la combinación) | 5,07 | 4,88 |
| Mismo mes del año anterior × tendencia | 6,49 | 4,98 |

Validación: orígenes 2020-07 a 2024-06 (48 orígenes), meses 2020-08 a 2025-06. Test: meses 2025-07 a 2026-06.

**Resultado.** Modelo elegido: **ETS (Holt-Winters amortiguado)**. Error medio a 1 año: 4,00 % en validación y
5,28 % en test, frente a 4,88 % de «mismo mes del año anterior» en test.

| Comunidad | Último año (GWh) | Previsión 1 año (GWh) | Variación | Rango (GWh) | Datos hasta |
|---|---|---|---|---|---|
| Cataluña | 45.353 | 46.049 | 1,5 % | 44.578-47.635 | 2026-06 |
| Andalucía | 41.573 | 41.186 | -0,9 % | 39.999-41.873 | 2026-06 |
| Madrid | 28.956 | 29.502 | 1,9 % | 28.597-30.882 | 2026-06 |
| Comunitat Valenciana | 27.718 | 27.746 | 0,1 % | 26.855-28.686 | 2026-06 |
| Galicia | 15.599 | 17.021 | 9,1 % | 15.215-18.186 | 2026-06 |
| País Vasco | 14.876 | 15.125 | 1,7 % | 14.457-15.619 | 2026-06 |
| Castilla y León | 13.336 | 13.553 | 1,6 % | 13.055-13.862 | 2026-06 |
| Castilla-La Mancha | 12.243 | 12.330 | 0,7 % | 11.986-12.701 | 2026-06 |
| Aragón | 11.369 | 12.139 | 6,8 % | 11.674-12.688 | 2026-06 |
| Región de Murcia | 9.359 | 9.335 | -0,3 % | 9.011-9.632 | 2026-06 |
| Canarias | 9.137 | 9.261 | 1,4 % | 9.113-9.787 | 2026-10 |
| Asturias | 8.259 | 8.368 | 1,3 % | 7.960-8.753 | 2026-06 |
| Illes Balears | 6.659 | 6.616 | -0,7 % | 6.252-7.479 | 2026-10 |
| Extremadura | 5.081 | 5.031 | -1,0 % | 4.766-5.086 | 2026-06 |
| Comunidad Foral de Navarra | 4.838 | 4.948 | 2,3 % | 4.666-5.083 | 2026-06 |
| Cantabria | 3.741 | 3.861 | 3,2 % | 3.559-4.155 | 2026-06 |
| La Rioja | 1.539 | 1.569 | 1,9 % | 1.507-1.614 | 2026-06 |
| Melilla | 238 | 248 | 4,0 % | 238-266 | 2026-10 |
| Ceuta | 209 | 218 | 4,6 % | 205-232 | 2026-10 |

Rango: cuantiles 10-90 % del error de la suma anual de cada comunidad en validación.

## Reservas de agua por ámbito hidrográfico (riesgo hídrico, P4)

Reserva de los embalses (% de la capacidad) de los 16 ámbitos del Boletín Hidrológico (MITECO, desde 1987), mes a
mes, 1 año vista. Candidatos: se mantiene el último mes, mismo mes del año anterior, **climatología** (media del mes en
los 10 años anteriores), **anomalía persistente** (climatología + la anomalía actual, que se va diluyendo con un factor
φ por horizonte ajustado con los años anteriores), la misma con un **φ propio de cada cuenca**, y ETS. Se probó también
la lluvia reciente de la cuenca (NASA POWER): no mejoraba y se descartó.

**Transparencia.** El candidato con φ por cuenca se añadió después de una primera ejecución en la que la combinación
elegida (con «último mes») no llegaba al 85 % en test. La elección sigue siendo con la validación, pero el test de las
reservas ya no es del todo independiente. Su acierto, 83,7 %, no llega al 85 %.

![Reservas por ámbito](../../docs/figuras/previsiones/06_reservas_ambitos_1_anio.png)

**Figura 4.** Últimos 3 años y previsión a 1 año de cada ámbito.

| Modelo | Acierto validación | Acierto test | MAE test (puntos) |
|---|---|---|---|
| Combinación de los 3 mejores **(elegido)** | 86,4 % | 83,7 % | 11,6 |
| Anomalía persistente (φ de cada cuenca) (en la combinación) | 86,0 % | 83,5 % | 11,8 |
| ETS (Holt-Winters amortiguado) (en la combinación) | 85,4 % | 83,9 % | 11,5 |
| Anomalía persistente (φ común) (en la combinación) | 85,3 % | 83,3 % | 12,0 |
| Último valor (naive) | 81,5 % | 73,5 % | 18,9 |
| Mismo mes del año anterior (estacional) | 81,3 % | 81,9 % | 12,9 |
| Climatología (media del mes en los años anteriores) | 74,3 % | 79,3 % | 14,8 |

Validación: orígenes 2020-12 a 2024-11 (48 orígenes). Test: meses 2025-12 a 2026-11. Error en puntos porcentuales de reserva.


## Temperatura media por provincia (PUE)

Temperatura media mensual (°C) de las 52 provincias (NASA POWER, desde 2015), 1 año vista. Es la variable con la que
el simulador estima el PUE (`simulator.pue_estimado`) y, con él, el consumo, el OPEX y el VAN: según el EDA, el VAN
simulado depende casi solo de ella. Candidatos: los mismos que las reservas (último mes, mismo mes del año anterior,
climatología, anomalía persistente con un φ común y con un φ propio de cada provincia, y ETS) y la combinación de los 3
mejores. Como los datos empiezan en 2015, la climatología usa todos los años anteriores al origen (hasta 10) y se exige
un mínimo de 5 años de historia.

**Cómo leer el acierto.** Es 100 − WAPE con la temperatura en °C. El °C no tiene un cero natural, así que ese porcentaje
depende de la escala: con el mismo error, en kelvin saldría un 99,6 %, que parece casi perfecto sin decir nada
nuevo. Por eso la cifra que manda es el **error en °C** (MAE). El intervalo de la previsión también va en °C (aditivo),
no en porcentaje.

![Temperatura por provincia](../../docs/figuras/previsiones/09_temperatura_provincias_1_anio.png)

**Figura 5.** Temperatura media de las 52 provincias: el último año real (azul) y la previsión de los próximos 12 meses
(naranja) con su intervalo 10-90 % (barra).

| Modelo | Acierto validación | Acierto test | MAE validación (°C) | MAE test (°C) |
|---|---|---|---|---|
| ETS (Holt-Winters amortiguado) (en la combinación) | 93,4 % | 93,1 % | 1,05 | 1,12 |
| Combinación de los 3 mejores **(elegido)** | 93,3 % | 92,8 % | 1,05 | 1,17 |
| Anomalía persistente (φ común) (en la combinación) | 93,1 % | 92,5 % | 1,10 | 1,21 |
| Climatología (media del mes en los años anteriores) (en la combinación) | 93,0 % | 92,4 % | 1,10 | 1,23 |
| Anomalía persistente (φ de cada provincia) | 93,0 % | 92,5 % | 1,11 | 1,22 |
| Mismo mes del año anterior (estacional) | 91,5 % | 92,9 % | 1,35 | 1,16 |
| Último valor (naive) | 57,0 % | 63,0 % | 6,79 | 6,03 |

Validación: orígenes 2020-11 a 2024-10 (48 orígenes). Test: meses 2025-11 a 2026-10.

**Resultado.** Modelo elegido: **Combinación de los 3 mejores** (ETS (Holt-Winters amortiguado), Anomalía persistente (φ común), Climatología (media del mes en los años anteriores)).
Error de un mes: 1,05 °C en validación y 1,17 °C en test. Error de la media de 12 meses, que es
la que usa el PUE: **0,60 °C** en validación y 0,66 °C en test. Con la fórmula del simulador,
0,60 °C mueven el PUE 0,006 (un PUE de aire es 1,45), poco frente a los 0,101 que separan la
provincia más fría de la más cálida. Previsión: de 10,8 °C en Soria a 20,9 °C en
Palmas, Las; de media, 0,4 °C menos que el último año.

![Temperatura mensual](../../docs/figuras/previsiones/10_temperatura_mensual.png)

**Figura 6.** Serie mensual de las 4 provincias más frías y las 4 más cálidas según la previsión: últimos 3 años y
previsión a 1 año con su intervalo.


## Cobertura renovable por comunidad autónoma

Cuánta energía renovable genera cada comunidad frente a la que consume: **cobertura = generación renovable / demanda**.
Por encima del 100 %, la comunidad genera en renovables más de lo que consume: hay energía verde de sobra para un CPD
nuevo. La generación renovable (MWh, REData) se prevé con estacionales, anomalía persistente, ETS (también sobre el
logaritmo) y, desde el 18/11/2026, la **suma de tecnologías**: solar, eólica, hidráulica y resto se prevén por separado
(cada una con su estacionalidad y su tendencia) y se suman. La demanda, con su propio modelo (arriba). Comunidades por encima del 100 %: Extremadura, Castilla y León, Castilla-La Mancha, Aragón, La Rioja.

| Modelo | Acierto validación (mes a mes) | Acierto test (mes a mes) |
|---|---|---|
| Combinación de los 3 mejores **(elegido)** | 84,6 % | 88,2 % |
| Suma de tecnologías con la hidráulica desde los embalses (en la combinación) | 83,8 % | 87,3 % |
| Suma de tecnologías (ETS de solar, eólica, hidráulica y resto) (en la combinación) | 83,4 % | 87,7 % |
| ETS de 5 años con tendencia amortiguada (en la combinación) | 82,8 % | 86,6 % |
| ETS de 5 años sobre el logaritmo | 82,8 % | 87,5 % |
| ETS de 5 años sin tendencia | 82,5 % | 87,3 % |
| ETS (Holt-Winters amortiguado) | 81,0 % | 86,4 % |
| Mismo mes del año anterior (estacional) | 79,8 % | 84,4 % |
| Anomalía persistente (φ común) | 79,6 % | 86,6 % |
| Anomalía persistente (φ de cada comunidad) | 79,0 % | 84,2 % |
| Último valor (naive) | 72,3 % | 75,5 % |
| Climatología (media del mes en los años anteriores) | 71,8 % | 69,4 % |

Validación: orígenes 2020-09 a 2024-08 (48 orígenes). Test: meses 2025-09 a 2026-08. **Total de 12 meses** (la cifra que entra en
la cobertura): **90,7 %** en validación y **93,5 %** en test. El mes a mes depende del viento, la
lluvia y el sol de cada mes y se enseña solo como orientativo.

![Cobertura renovable](../../docs/figuras/previsiones/13_cobertura_renovable_ccaa.png)

**Figura 9.** Cobertura renovable de cada comunidad: último año real (azul) y previsión de los próximos 12 meses
(naranja). La línea discontinua marca el 100 %. La demanda de la península termina en junio de 2026 (ver limitaciones),
así que los dos periodos de 12 meses no coinciden del todo.

| Comunidad | Renovable último año (GWh) | Demanda último año (GWh) | Cobertura último año | Cobertura prevista |
|---|---|---|---|---|
| Extremadura | 15.615 | 5.081 | 307 % | 303 % |
| Castilla y León | 30.956 | 13.336 | 232 % | 225 % |
| Castilla-La Mancha | 23.002 | 12.243 | 188 % | 195 % |
| Aragón | 19.320 | 11.369 | 170 % | 153 % |
| La Rioja | 1.084 | 1.539 | 70 % | 141 % |
| Comunidad Foral de Navarra | 4.249 | 4.838 | 88 % | 85 % |
| Galicia | 16.562 | 15.599 | 106 % | 81 % |
| Andalucía | 24.116 | 41.573 | 58 % | 62 % |
| Región de Murcia | 3.689 | 9.359 | 39 % | 44 % |
| Asturias | 3.118 | 8.259 | 38 % | 31 % |
| Canarias | 1.827 | 9.137 | 20 % | 18 % |
| Cataluña | 7.808 | 45.353 | 17 % | 14 % |
| Comunitat Valenciana | 3.270 | 27.718 | 12 % | 11 % |
| Illes Balears | 720 | 6.659 | 11 % | 10 % |
| Cantabria | 403 | 3.741 | 11 % | 9 % |
| País Vasco | 1.105 | 14.876 | 7 % | 5 % |
| Madrid | 763 | 28.956 | 3 % | 3 % |
| Melilla | 3 | 238 | 1 % | 0 % |
| Ceuta | 0 | 209 | 0 % | 0 % |


## Operación del CPD a 1 año (sostenibilidad operativa, objetivo A3)

Encadena los modelos anteriores con las fórmulas del simulador para un CPD de referencia (50 MW de TI,
carga 80 %, refrigeración por aire): la **temperatura media prevista** de la provincia da el
PUE y el consumo, y el **% renovable real** de su comunidad en los últimos 12 meses da las emisiones si el CPD se abastece
con el mix de generación de esa comunidad (0,10 t CO2 por MWh no renovable). El mercado eléctrico es único, así que
usar el mix de la comunidad es una aproximación (recomendación, no viene de clase). También se da la reserva mínima
prevista de los embalses del ámbito en los próximos 12 meses.

**Validación de punta a punta** (48 orígenes de validación, 52 provincias): el consumo del año siguiente
acierta un **99,6 %**. Con la temperatura prevista no mejora de forma significativa a repetir el clima del último año, así que **se publica la
operación con el clima real de los últimos 12 meses** (regla «o significativo, o la referencia»). El consumo acierta tanto porque el PUE apenas cambia con la temperatura en la fórmula del simulador (de 1,408 a 1,509
entre provincias); no hay fuga de información: el dato real de cada año no se usa para prever ese año.

![Emisiones del CPD](../../docs/figuras/previsiones/14_operacion_cpd_emisiones.png)

**Figura 10.** Emisiones anuales del CPD de referencia en cada provincia: con la temperatura del último año (azul) y con la
prevista (naranja).

Menos emisiones previstas: Cantabria (1,6 mil t), Soria (2,5 mil t), Burgos (2,5 mil t), León (2,6 mil t), Ávila (2,6 mil t). Más: Ceuta (52,1 mil t), Melilla (51,6 mil t), Balears, Illes (44,8 mil t), Palmas, Las (42,1 mil t), Santa Cruz de Tenerife (42,0 mil t).


## Impacto del CPD sobre los recursos locales (pregunta P2)

No hay consumo eléctrico ni de agua abierto por municipio o provincia, así que el impacto del CPD de referencia se mide
frente a lo que sí se publica por **comunidad**. Código: `src/cpd/impacto_local.py`. Es un
cálculo con **datos reales** de los últimos 12 meses, no un modelo.

- **Electricidad:** consumo anual del CPD (temperatura de los últimos 12 meses → PUE) frente a la demanda de su comunidad
  en los últimos 12 meses.
- **Red:** potencia máxima del CPD (potencia TI × PUE) frente a la capacidad de acceso **libre** para nueva demanda en su
  comunidad (Red Eléctrica).
- **Agua:** agua anual del CPD frente al agua registrada y distribuida por la red pública de su comunidad (INE,
  «Estadística sobre el suministro y saneamiento del agua», 2024; dato nuevo, tabla 53447). Ceuta y Melilla se
  publican juntas.
- **Habitantes equivalentes:** consumo del CPD entre el consumo por habitante de su comunidad (todos los usos: hogares,
  industria y servicios). Es una comparación de escala, no un número de hogares.

![Impacto local](../../docs/figuras/previsiones/17_impacto_local.png)

**Figura 17.** Impacto del CPD de referencia por comunidad (media de sus provincias). Las barras que se salen
de la escala llevan «▸».

En la provincia mediana el CPD supondría el **3,7 %** de la electricidad de su comunidad (como
90.802 habitantes) y el **0,10 %** de su agua (como 2.563 habitantes): el recurso que más
pesa es la electricidad, no el agua. Mayor peso eléctrico: Ceuta (249,7 %), Melilla (220,3 %), Rioja, La (32,8 %), Cantabria (13,7 %) (sistemas pequeños o aislados).
Red casi llena (≥ 50 % de la capacidad libre): Zaragoza (83 %), Huesca (82 %), Teruel (80 %). Sin capacidad libre (0 MW):
Madrid, Navarra, Ceuta; ahí el CPD no cabe hoy en la red de acceso de su comunidad.


## Demanda de España a 10 años: escenarios, no previsión (P5)

**No hay modelo a 10 años.** Hubo uno hasta el 12/12/2026: en el backtesting histórico no superó a «la demanda no
cambia» (p = 0,159) y publicaba esa misma línea plana, así que se quitó ([por qué](seleccion_modelos.md)). España consumió
278 TWh en 2007 y 256 TWh en 2025. Lo que puede cambiarla no está en el pasado: son los nuevos grandes consumos
(centros de datos, hidrógeno, industria electrificada).

De esos consumos sí hay un dato. Red Eléctrica publica la capacidad de acceso a la red de transporte ya **otorgada**
(**18.535 MW** en España) y la que está **en trámite** (**23.500 MW**). Usada al 80 % (factor de carga del CPD
de referencia), la otorgada serían **130 TWh al año**: la mitad de la demanda actual.
Código: `src/cpd/modelos/escenarios.py`.

No hay dato abierto de cuánto de lo otorgado llega a consumir (Red Eléctrica solo publica el último mes), así que se
dan **escenarios** con supuestos a la vista (`config/settings.yaml → escenarios_demanda`, a calibrar; recomendación, no
viene de clase), con la capacidad entrando de forma lineal en 10 años. **No es una previsión**: no tiene acierto que medir.

![Escenarios de demanda](../../docs/figuras/previsiones/19_escenarios_demanda.png)

**Figura 19.** (a) Demanda de España: real y escenarios. (b) Energía de la red
otorgada y en trámite de cada comunidad frente a su demanda actual.

En 2035: sin nuevos consumos 256 TWh (+0 %); con el 25 % de lo otorgado 289 TWh (+13 %); con el 50 % de lo otorgado 321 TWh (+25 %); con el 100 % de lo otorgado 386 TWh (+51 %); techo (otorgada y en trámite enteras)
551 TWh (+115 %). Por comunidad, lo otorgado pesa más en Aragón (243 %), Extremadura (131 %), Castilla-La Mancha (128 %), Castilla y León (66 %): en **Aragón** la red concedida equivale a más de dos veces su
demanda actual, la huella de los centros de datos anunciados allí. La capacidad incluye todos los grandes consumos,
no solo CPD.


## Técnicas de clase: estacionariedad, diferencias y winsorizing (I51, I52, I58)

**Estacionariedad (I51, C4 p.16).** Una serie es estacionaria si su media y su varianza no cambian con el tiempo. Se
comprueba con el criterio de la clase (media y desviación de cada año) y con el test **ADF** (Dickey-Fuller aumentado;
recomendación, no viene de clase) en la demanda mensual de las comunidades, 2015-2025, sin meses imputados. Código:
`src/cpd/modelos/estacionariedad.py`.

| Forma | Estacionarias (ADF, p < 0,05) | p mediano | Deriva de la media anual | Varianza máx./mín. por año |
|---|---|---|---|---|
| Nivel (MWh) | 0 de 19 | 0,610 | 1,33 | 1,95 |
| Logaritmo | 0 de 19 | 0,546 | 1,32 | 1,99 |
| Diferencia estacional Δ₁₂ log | 3 de 19 | 0,189 | 1,90 | 3,02 |
| Doble diferencia Δ₁ Δ₁₂ log | 19 de 19 | < 0,001 | 0,38 | 2,11 |

«Deriva de la media anual»: rango de las medias de cada año dividido por la desviación de toda la serie (cerca de 0 =
media estable). En nivel y en logaritmo **ninguna** comunidad es estacionaria (tendencia y estacionalidad); la diferencia
estacional quita la estacionalidad pero no del todo la tendencia (choques de 2020 y 2022); la **doble diferencia** es
estacionaria en **todas**. Por eso los modelos trabajan con el crecimiento frente al mismo mes del año anterior
(`f_desv_12m` del Ridge, `estacional_tendencia`) y se evalúan con backtesting.

![Estacionariedad](../../docs/figuras/previsiones/21_estacionariedad_demanda.png)

**Figura 21.** Demanda de Madrid en sus cuatro formas, con la media de cada año (naranja) ± una desviación.

**Modelo sobre diferencias (I52, C4 p.7 y 17).** Se probó un AR(1) sobre la diferencia estacional del logaritmo
(`anual._ar_diferencias`, SARIMA(1,0,0)(0,1,0)₁₂ con constante) como candidato más de la demanda: por sí solo acierta
96,1 % en validación y 95,0 % en test, como el estacional y el Ridge, pero entra en los 3 mejores por 0,003 puntos de
MAPE, desplaza al Ridge y la combinación empeora un poco (MAPE de validación 3,93 % frente a 3,90 %). No se usa
(prueba del 18/11/2026; se repite con `candidatos_demanda(serie, con_diferencias=True)`).

**Winsorizing (I58, C4 p.8).** El modelo municipal tiene un candidato con winsorizing (`poisson_winsor`): recorta cada
variable a sus percentiles 1 y 99, calculados **solo con el entrenamiento** de cada año. El resultado está en la
[ficha del modelo](../modelos/cpd_municipal.md).


## Impacto socioeconómico: empleo, inversión inducida y PIB (E39-E41)

Modelo **input-output de Leontief (tipo I)** con las **Tablas Input-Output 2022 del INE** (Revisión Estadística 2024;
dato nuevo): la matriz inversa **interior** de Leontief da la producción española que genera cada euro de demanda, y el
empleo (puestos equivalentes a tiempo completo) y el VAB por euro producido de cada rama la pasan a empleos y VAB.
Es el método estándar de la contabilidad nacional para efectos indirectos (recomendación, no viene de clase). Código:
`src/cpd/modelos/socioeconomico.py`.

- **Construcción (una vez):** el CAPEX del CPD de referencia (435 M€) repartido por productos
  (construcciones y trabajos de construcción 35 %, equipo eléctrico 30 %, maquinaria y equipo n.c.o.p. 20 %, servicios técnicos de arquitectura e ingeniería 8 %, servicios de reparación e instalación de maquinaria y equipos 7 %; **supuesto a calibrar** en `config/settings.yaml`). A cada producto se le quita su cuota de importación
  real: de los 435 M€ se quedan en España **321 M€** (la mitad del equipo eléctrico y de la maquinaria se importa).
  Genera **3.700 empleos-año**, 611 M€ de producción (**inversión inducida**, E40) y 236 M€ de VAB.
- **Operación (cada año):** **60 empleos directos** (plantilla del simulador) y **225 indirectos** en los
  proveedores de electricidad, agua y mantenimiento: **285 empleos** (multiplicador ×4,8). VAB directo
  47,0 M€ (ingresos 94,6 M€ − compras 47,6 M€, con las fórmulas del VAN) e indirecto 33,6 M€: **80,6 M€ al año**.
- **PIB (E41):** no hay PIB municipal; el VAB directo se compara con el PIB de cada provincia (INE, Contabilidad
  Regional, 2024). Pesa más en las provincias pequeñas: Melilla (2,55 %), Ceuta (2,41 %), Soria (1,60 %), Ávila (1,20 %); menos en Madrid (0,01 %), Barcelona (0,02 %), Valencia/València (0,06 %).

![Impacto socioeconómico](../../docs/figuras/previsiones/18_impacto_socioeconomico.png)

**Figura 18.** (a) Empleo de la construcción por producto (empleos-año). (b) Empleo de un año de operación: plantilla
del CPD (azul) y proveedores (naranja). (c) VAB directo del CPD sobre el PIB de las 15 provincias donde más pesa.

**Límites.** Es un cálculo con coeficientes medios nacionales de 2022, no una previsión: no tiene acierto que medir
con backtesting. Tipo I (no incluye el gasto de los salarios, tipo II). El empleo indirecto y el de la obra se reparten
por toda España (proveedores), así que no se comparan con el paro de la provincia; solo los 60 empleos directos
(en Soria serían el 2,2 % de su paro registrado, 2026-10).


## Errores por horizonte y comparación de modelos

![Error por horizonte](../../docs/figuras/previsiones/03_error_por_horizonte.png)

**Figura 12.** Error medio de cada modelo según los meses de antelación (validación), un gráfico por serie. El elegido
va en naranja y el resto en gris.

![Comparación](../../docs/figuras/previsiones/04_comparacion_modelos.png)

**Figura 13.** Error a 1 año de cada modelo en validación y en test, un gráfico por serie (el elegido, en negrita).

## Limitaciones

- Un solo año de test por serie: el error de test tiene mucha incertidumbre.
- A más de 1 año no hay previsiones: ningún modelo a 10 años superó a «sin cambio» y se quitaron.
- La demanda peninsular termina en junio de 2026 porque REData aún no ha publicado bien julio y agosto
  (ver [tablas_api.md](../datos/tablas_api.md)): su «año siguiente» empieza en julio de 2026.

## Reproducción

`.\.venv\Scripts\python.exe -m cpd.modelos`. Salidas en `data/curated/modelos/previsiones_1_anio.json` y `anual_*.csv`.
