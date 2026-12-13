# Qué modelos se quedan, cuáles se quitan y por qué

Revisión del 12/12/2026, a petición del equipo. Había 15 modelos en el catálogo y quedaron **6**. El 13/12/2026
volvieron dos, rehechos desde cero, el **precio de la luz** y las **zonas con terremotos**, y un tercero se enseña solo
para comparar (ver «Los que han vuelto»). Las cifras de los modelos quitados son las de su último entrenamiento, justo
antes de borrarlos. Las de los que se quedan están al día en [previsiones a 1 año](previsiones_1_anio.md),
[métricas](metricas.md) y las fichas de [precio de la luz](../modelos/precio_luz.md) y [terremotos](../modelos/sismico.md).

## Criterio

Un modelo se queda si cumple las dos condiciones:

1. **Acierta más que su referencia ingenua, y no por azar** (p < 0,05). La referencia es lo que se diría sin modelo:
   «el mismo mes del año pasado», «no cambia» o «solo la población».
2. **Sirve para algo:** al quitarlo cambia la clase de alguna provincia, o responde a una pregunta del enunciado que
   ningún otro cálculo responde.

El contraste es Diebold-Mariano con la corrección de Harvey, Leybourne y Newbold para las series, y una t pareada por
municipio para el modelo municipal (recomendación, no viene de clase). «Sirve» se mide con la ablación del mapa
(`frontend/scripts/simular_provincias.py`, `importancia_tipo`): se repite el mapa sin el modelo y se cuentan las
provincias que cambian de clase.

## Los que se quedan

| Modelo | ¿Acierta más que su referencia? | ¿Para qué sirve? |
|---|---|---|
| Demanda eléctrica por comunidad a 1 año | Sí: un 21,4 % menos de error (p = 0,001). Acierto 96,5 % en validación y 94,8 % en test | Es el divisor de la cobertura renovable, que decide clases, y del impacto local (P2) |
| Generación renovable por comunidad a 1 año | Sí: un 23,8 % menos de error (p < 0,001). Total de 12 meses: 90,7 % y 93,5 % | **Decide.** Sin la cobertura renovable cambian de clase 6 provincias en alquiler de espacio, 4 en hiperescala y 2 en IA |
| Temperatura por provincia a 1 año | Sí: un 22,0 % menos de error (p < 0,001). Acierto 93,3 % y 92,8 % (en °C) | Previsión del clima que fija el PUE (A3) |
| Reservas de agua por cuenca a 1 año | Sí: un 27,4 % menos de error (p < 0,001). Acierto 86,4 % y 83,7 % | Única previsión del riesgo de falta de agua (P4) |
| Operación del CPD: PUE según el clima | No mejora usar la temperatura prevista en vez de la del último año (p = 0,614), así que **usa la del último año** | **Decide.** Sin el PUE por clima cambian de clase 4 provincias en edge, 6 en alquiler, 5 en hiperescala y 2 en IA |
| CPD nuevos por municipio | Sí: un 8,6 % menos de error que la población sola (p < 0,001, 54.128 municipios) | Ordena los municipios (P1) y es el único que se examina con CPD reales: 33 registrados en España en 2020-2026 |

Cuatro avisos:

- **Demanda y generación renovable** deciden a través de la cobertura renovable. Lo que pesa es el indicador, más que
  preverlo: con la cobertura real de los últimos 12 meses en vez de la prevista solo cambian de clase Cádiz y La Rioja
  en hiperescala y Badajoz en IA. Se usa la prevista porque acierta más que repetir el año pasado.
- **Demanda y temperatura no ganan en el año de prueba.** En ese año «el mismo mes del año pasado» acierta un 95,1 % en la
  demanda (el modelo, 94,8 %) y un 92,9 % en la temperatura (el modelo, 92,8 %). Es un solo año; el contraste se hace con
  los 48 orígenes de validación, donde sí ganan con claridad. El test no se usa para elegir.
- **Operación** es la excepción a la condición 1: es una cadena de cálculo (temperatura → PUE → consumo), no un modelo que
  aprenda. Se queda porque decide clases, no por su acierto.
- **Reservas** no llega al 85 % en test (83,7 %). Se queda como contexto y no cambia el color del mapa.

## Los que han vuelto (13/12/2026)

El equipo preguntó si los terremotos, la luz, el gas y el tiempo se podían usar con machine learning. Se podía, pero no
como estaban: los dos modelos antiguos sumaban los datos por año o por mes y perdían lo que explica el resultado.

| Modelo | Qué ha cambiado | ¿Acierta más que su referencia? | ¿Para qué sirve? |
|---|---|---|---|
| Precio de la luz de mañana (y hasta 7 días) | Antes, media mensual a un año. Ahora, **precio diario con el gas, el viento, el sol y la temperatura de cada día** (4.336 días, 83 variables) | Sí: un 24,8 % menos de error que repetir el precio de hoy (p < 0,001). Acierto 86,6 % y 88,4 % | Elegir los días baratos para el trabajo que puede esperar: 31,3 €/MWh movido en validación y 35,4 en la prueba, el 69 y el 82 % de lo posible |
| Zonas con terremotos en los próximos 12 meses | Antes, 52 provincias al año. Ahora, **967 zonas de 25 km y la posición de 46.039 terremotos** | Sí: un 8,0 % menos de error que la densidad de terremotos pasados (p = 0,001, 6 ventanas de 12 meses) | Elegir la zona dentro de la provincia (P8). La clase sigue con la norma NCSE-02 |
| Precio de la luz a 1 año | El mismo método y los mismos datos que el de mañana | **No** (p = 0,416). Acierto 30,4 % y 45,0 % | **Solo para comparar.** Enseña dónde está el límite: no entra en ningún cálculo |

**Un modelo bueno y otro flojo.** Los dos del precio comparten datos, método y examen; solo cambia con cuánta antelación
se pregunta. Mañana acierta porque se conoce el tiempo que hará: sin él, el acierto de la prueba baja de 88,4 a 82,4 %,
casi lo mismo que repetir el precio de hoy. A un año no se conoce ni el tiempo ni el gas, y el gas tampoco se deja
prever (56,0 % en la prueba, sin ganar a repetir el último precio). El modelo gana a la regla hasta 7 días vista y deja
de ganar a los 14: justo donde se acaba la previsión del tiempo.

**Un acierto alto no basta.** El modelo del gas acierta un 98,0 % para mañana, y repetir el precio de hoy, un 98,1 %. No
aporta nada y no se usa. Por eso cada modelo se mide contra una regla sencilla y no solo contra el 85 %.

Lo que hay que decir al enseñarlos:

- El precio se examina con el tiempo que **hizo de verdad**, porque no hay guardadas previsiones antiguas. Con el tiempo
  mal previsto a propósito, el acierto baja a 85,5 % y 86,5 %.
- El mercado publica el precio de mañana hoy sobre las 13 h. Lo que aporta el modelo son los días 2 a 7.
- El modelo sísmico acierta en la prueba 19 de las 38 zonas que temblaron entre sus 100 primeras, **lo mismo que la regla
  «igual que el último año»**. Su ventaja está en la probabilidad de cada zona, y esa probabilidad se pasa un poco.
- No predice terremotos ni sustituye a la norma ni a un estudio del terreno.

## Los que se han quitado

| Modelo | Por qué sobraba | Qué hay en su lugar |
|---|---|---|
| Demanda nacional a 10 años | No superaba a «la demanda no cambia» (p = 0,159, 14 orígenes). Por la regla del proyecto ya publicaba una línea plana de 256,3 TWh | Los escenarios con la red ya concedida (P5, abajo) |
| Temperatura a 10 años | No superaba a «no cambia» (p = 0,376, 11 orígenes) | La previsión a 1 año |
| Reservas de agua a 10 años | No hay años bastantes para comprobar si mejora; acierto año a año 80,9 % y 77,1 % | La previsión a 1 año |
| Precio mensual de la luz a 1 año, en el VAN | Acierto 50,4 % en validación y 57,8 % en test; publicaba la referencia «el último precio se repite» | El precio real de 12 meses, y el VAN con los 12 meses seguidos más baratos, los 12 más caros y el último mes. Desde el 13/12 hay un modelo diario que no entra en el VAN |
| Gas, eólica, solar e hidráulica de España | Solo alimentaban el modelo del precio. El gas acertaba un 52,2 % y la hidráulica no superaba a su referencia (p = 0,109) | El modelo diario usa el gas y el tiempo de cada día, no su previsión |
| % renovable por comunidad a 1 año | Superaba a su referencia (19,1 % menos de error, p < 0,001), pero repetía lo que ya da la generación renovable y no cambiaba ninguna clase | El % real de los últimos 12 meses |
| Probabilidad de que una provincia tenga CPD (`prob_cpd`) | Logística con 52 provincias y una sola variable, la población. ROC-AUC 0,842 y exactitud 84,6 %; no cambiaba ninguna clase | El modelo municipal, con 62.260 municipios de Europa y un examen con CPD reales |
| Sociedades creadas a 1 año | Superaba a su referencia (22,7 % menos de error, p = 0,027), pero no decidía nada | El dato real del INE de los últimos 12 meses (E42) |
| Riesgo sísmico del año siguiente, por provincia | No entraba en ningún cálculo. Exactitud 74,2 % y 73,1 % | La aceleración sísmica de la norma NCSE-02 en el mapa y, desde el 13/12, el modelo por zonas |
| Impacto local | Es una división, no un modelo: usar previsiones en vez de datos reales no la mejoraba (p = 0,487) | El mismo cálculo con datos reales (P2, E43, E44), en `cpd.impacto_local` |

También se han borrado tres módulos duplicados que la web no usaba: la primera versión de los modelos de demanda y de
precio (`modelos/demanda.py`, `modelos/precio.py`) y la tendencia con estacionalidad (`cpd/forecast.py`).

## Qué pasa con las preguntas del enunciado

- **P5, «¿Cómo evolucionará la demanda eléctrica en los próximos 10 años?»** No hay un modelo que la responda mejor que
  decir que no cambia, y con una serie anual tan corta no se puede demostrar lo contrario. La respuesta es un
  **cálculo de escenarios** (`src/cpd/modelos/escenarios.py`): se parte de la demanda del último año completo
  (256,3 TWh) y se suma la red que Red Eléctrica ya ha concedido a grandes consumos. No tiene acierto medido y así se
  dice en la web y en el informe.
- **A3, «previsiones a corto y medio plazo»** El corto plazo (1 año) está cubierto y comprobado. **El medio plazo ya no
  tiene una previsión con modelo**: solo los escenarios de demanda. Es una limitación reconocida.
- **P6, coste operativo.** Se calcula con el precio real de 12 meses. La web enseña además el VAN con años baratos y
  caros que han ocurrido de verdad, y cuánto se ahorraría moviendo trabajo a los días baratos.
- **P8, riesgo.** La norma sísmica dice con qué fuerza puede temblar cada provincia; el modelo, en qué zonas tiembla más a
  menudo.

## Efecto en el mapa

**Ninguno.** Se comparó el mapa de antes y el de después en las 52 provincias y los 4 tipos de CPD: no cambia ninguna
clase, ninguna idoneidad, ninguna viabilidad técnica ni ningún VAN. Lo quitado no decidía nada. Se repitió la comparación
el 13/12/2026 con los que han vuelto: tampoco cambia nada, porque no entran en el mapa.

## Cómo se puede recuperar un modelo

El código borrado está en el historial de git, en el commit `8a73531` de la rama `feature/gold-demanda-provincia`. Si
alguno vuelve, tiene que cumplir las dos condiciones de arriba.
