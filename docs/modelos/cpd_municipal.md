# Model card · CPD nuevos por municipio (`cpd_municipal`)

> Generado por `python -m cpd.modelos` el 13/12/2026. No editar a mano: se sobrescribe al volver a ejecutar.

## En una frase

Aprende con los centros de datos de 29 países de Europa dónde aparecen los siguientes y se examina en España con 33 CPD
que no había visto: el 57,6 % cayó en los 50 municipios que ponía primero (de 8.132), frente al
42,4 % de ordenar por población y al 57,6 % de la regla «donde ya hay CPD».

## Datos

- Una fila por municipio (LAU 2024 de Eurostat GISCO) y año: 62.260 municipios de 30 países.
- Etiqueta: nº de CPD que se dan de alta en PeeringDB en el municipio **el año siguiente**. De 2.031 CPD de Europa se
  usan 1.283: los demás están en países sin población municipal en GISCO (Reino Unido, Francia, Rusia o Ucrania) o no
  traen coordenadas.
- Clases muy desbalanceadas: solo 553 de 62.260 municipios tienen algún CPD.
- Features: 9 del territorio (población, superficie, densidad, población alrededor y distancia a grandes ciudades) y 6
  del estado del mercado (CPD propios, recientes, cercanos y por habitante del país). Escalado dentro del pipeline (R-7).
- **Sin fuga (R-8):** las variables de CPD solo cuentan los ya registrados en el año de corte; la etiqueta es posterior.

## Cómo se elige y cómo se examina (R-6)

1. **Validación 2015-2019, en Europa sin España.** Cada año se entrena con los anteriores y se prevé el siguiente. Gana
   el que tiene menos devianza de Poisson (el error propio de un conteo).
2. **Examen 2020-2026.** El elegido se entrena hasta 2019, sin España, y ordena los municipios. Se publica sea cual sea el
   resultado.

Durante el diseño se probaron otras dos formas de plantear el problema (etiqueta fija «tiene CPD» y riesgo anual) y un
prototipo entrenado solo con España, cuyo resultado se vio antes que este examen. El modelo final se eligió solo con la
validación europea, pero el examen español no es del todo ciego para quien lo diseñó.

## Validación

| Modelo | Devianza de Poisson (×1000) | ROC-AUC | Precisión media | CPD nuevos en el 1 % de municipios más altos |
|---|---|---|---|---|
| Random forest (ML) | 8,79 | 0,974 | 0,218 | 70,4 % |
| Poisson con winsorizing (percentiles 1-99, ML) | 9,00 | 0,971 | 0,202 | 70,1 % |
| Gradient boosting (ML) | 9,10 | 0,974 | 0,220 | 67,7 % |
| Poisson con todas las variables (ML) | 9,11 | 0,975 | 0,200 | 68,7 % |
| Poisson con frequency encoding del país (ML) | 9,12 | 0,975 | 0,198 | 67,9 % |
| Poisson polinómica (ML) | 9,24 | 0,965 | 0,201 | 69,8 % |
| Poisson con población y CPD del municipio (ML) | 9,57 | 0,966 | 0,217 | 68,5 % |
| Extra trees (ML) | 9,58 | 0,965 | 0,220 | 70,4 % |
| Solo población (Poisson, referencia) | 9,61 | 0,965 | 0,200 | 67,7 % |
| Regla «donde ya hay CPD» (sin entrenar) | — | 0,965 | 0,243 | 70,4 % |

**Elegido: Random forest (ML).** Frente a «Solo población (Poisson, referencia)», yerra un 8,6 % menos (t pareada con 54.128 municipios, p < 0,001). La regla solo ordena, no prevé un número: no tiene devianza.

Técnicas de clase probadas sobre la Poisson con todas las variables (devianza 9,11; menos es mejor): **winsorizing**
(I58) 9,00, **polinómica** (I59) 9,24 y **frequency encoding** del país (I61) 9,12. El **target
encoding** del país (I62) es la variable «CPD por habitante del país», que solo cuenta el pasado.

## Examen con CPD reales

![Examen en España](../../docs/figuras/modelos/cpd_municipal_examen.png)

**Figura 1.** Parte de los CPD nuevos de España que cae en los primeros municipios de cada orden.

| Zona | Orden | CPD nuevos | Municipios | En los 50 primeros | Al azar (50) | En los 200 primeros | Precisión media | ROC-AUC |
|---|---|---|---|---|---|---|---|---|
| España | Random forest (ML) | 33 | 8.131 | 57,6 % | 0,6 % | 84,8 % | 0,338 | 0,929 |
| España | Solo población (Poisson, referencia) | 33 | 8.131 | 42,4 % | 0,6 % | 87,9 % | 0,254 | 0,957 |
| España | Regla «donde ya hay CPD» (sin entrenar) | 33 | 8.131 | 57,6 % | 0,6 % | 87,9 % | 0,391 | 0,957 |
| Europa sin España | Random forest (ML) | 444 | 54.128 | 30,9 % | 0,1 % | 49,5 % | 0,346 | 0,954 |
| Europa sin España | Solo población (Poisson, referencia) | 444 | 54.128 | 31,3 % | 0,1 % | 48,0 % | 0,340 | 0,952 |
| Europa sin España | Regla «donde ya hay CPD» (sin entrenar) | 444 | 54.128 | 30,9 % | 0,1 % | 46,6 % | 0,352 | 0,956 |
| España, municipios sin CPD en 2019 | Random forest (ML) | 17 | 8.111 | 23,5 % | 0,6 % | 76,5 % | 0,070 | 0,890 |
| España, municipios sin CPD en 2019 | Solo población (Poisson, referencia) | 17 | 8.111 | 17,6 % | 0,6 % | 76,5 % | 0,067 | 0,935 |
| España, municipios sin CPD en 2019 | Regla «donde ya hay CPD» (sin entrenar) | 17 | 8.111 | 17,6 % | 0,6 % | 76,5 % | 0,067 | 0,935 |
| Europa sin España, municipios sin CPD en 2019 | Random forest (ML) | 216 | 53.795 | 13,0 % | 0,1 % | 20,8 % | 0,104 | 0,931 |
| Europa sin España, municipios sin CPD en 2019 | Solo población (Poisson, referencia) | 216 | 53.795 | 12,0 % | 0,1 % | 23,1 % | 0,130 | 0,935 |
| Europa sin España, municipios sin CPD en 2019 | Regla «donde ya hay CPD» (sin entrenar) | 216 | 53.795 | 12,0 % | 0,1 % | 23,1 % | 0,130 | 0,935 |

Diferencia del modelo con cada referencia en los 50 primeros (bootstrap por municipios, 2.000 repeticiones):

| Zona | Frente a | Diferencia (puntos) | Intervalo 95 % | ¿Concluyente? |
|---|---|---|---|---|
| España | Solo población (Poisson, referencia) | 15,2 | 0,0 a 34,5 | no |
| España | Regla «donde ya hay CPD» (sin entrenar) | 0,0 | 0,0 a 0,0 | no |
| Europa sin España | Solo población (Poisson, referencia) | -0,5 | -4,5 a 3,7 | no |
| Europa sin España | Regla «donde ya hay CPD» (sin entrenar) | 0,0 | -3,4 a 3,7 | no |
| España, municipios sin CPD en 2019 | Solo población (Poisson, referencia) | 5,9 | 0,0 a 18,8 | no |
| España, municipios sin CPD en 2019 | Regla «donde ya hay CPD» (sin entrenar) | 5,9 | 0,0 a 18,8 | no |
| Europa sin España, municipios sin CPD en 2019 | Solo población (Poisson, referencia) | 0,9 | -2,4 a 4,5 | no |
| Europa sin España, municipios sin CPD en 2019 | Regla «donde ya hay CPD» (sin entrenar) | 0,9 | -2,4 a 4,5 | no |

**Lectura honesta.** En España el modelo adelanta a la población, pero con 33 CPD nuevos el intervalo toca el cero. Con
la regla «donde ya hay CPD» **empata**, y en el resto de Europa empata con las dos; la regla tiene incluso mejor
precisión media, también en la validación. Lo que ha aprendido es real, pero sencillo: los CPD nuevos van a municipios
grandes donde ya hay otros. Donde no había ninguno acierta poco. Lo que aporta frente a la regla es un número: cuántas
altas se esperan al año en cada municipio.

## El examen como clasificador: matriz de confusión

«Marcar los 50 primeros municipios» es un clasificador: positivo = tuvo algún CPD nuevo en 2020-2026. Aquí se
cuentan **municipios**, no CPD (una ciudad con varios CPD nuevos es un solo acierto).

![Matriz de confusión y curva ROC](../../docs/figuras/modelos/cpd_municipal_roc.png)

**Figura 2.** Matriz de confusión del modelo y curva ROC de cada orden.

| Clasificador | Aciertos (VP) | Falsas alarmas (FP) | No vistos (FN) | Bien descartados (VN) | Precision | Recall (TPR) | FPR | F1 | Exactitud |
|---|---|---|---|---|---|---|---|---|---|
| Random forest (ML) | 12 | 38 | 13 | 8.068 | 24,0 % | 48,0 % | 0,47 % | 0,32 | 99,37 % |
| Solo población (Poisson, referencia) | 9 | 41 | 16 | 8.065 | 18,0 % | 36,0 % | 0,51 % | 0,24 | 99,30 % |
| Regla «donde ya hay CPD» (sin entrenar) | 12 | 38 | 13 | 8.068 | 24,0 % | 48,0 % | 0,47 % | 0,32 | 99,37 % |
| Responder siempre «no» | 0 | 0 | 25 | 8.106 | 0,0 % | 0,0 % | 0,00 % | 0,00 | 99,69 % |

- **Error de tipo I** (falsa alarma): 38 de los 50 marcados no han tenido CPD nuevos (todavía). Cuesta poco: estudiar un
  municipio de más.
- **Error de tipo II** (no visto): 13 municipios con CPD nuevos quedaron fuera. Es el caro: se pierde un sitio bueno.
- **Paradoja de la exactitud** [C3 p.23]: responder siempre «no» tiene un 99,69 % de exactitud y no encuentra ni un CPD; el
  modelo tiene un 99,37 %, menos, y encuentra 12. Por eso aquí no se mira la exactitud.
- **Curva ROC** [C3 p.19]: el AUC es la probabilidad de que un municipio con CPD nuevos quede por delante de uno sin ellos.

## Dónde acierta y dónde falla en España

| Municipio | CPD en 2019 | CPD nuevos | Puesto del modelo | Puesto por población | Por qué |
|---|---|---|---|---|---|
| Madrid | 12 | 6 | 1 | 1 | acierto: ya había CPD y siguieron llegando |
| Alcobendas | 2 | 3 | 10 | 56 | acierto: ya había CPD y siguieron llegando |
| Cerdanyola del Vallès | 0 | 2 | 130 | 132 | fallo: primer CPD del municipio, sin señal previa |
| Barcelona | 4 | 1 | 2 | 2 | acierto: ya había CPD y siguieron llegando |
| Murcia | 2 | 1 | 4 | 7 | acierto: ya había CPD y siguieron llegando |
| Málaga | 1 | 1 | 8 | 6 | acierto: ya había CPD y siguieron llegando |
| Alcalá de Henares | 1 | 1 | 9 | 31 | acierto: ya había CPD y siguieron llegando |
| Hospitalet de Llobregat, L' | 1 | 1 | 11 | 16 | acierto: ya había CPD y siguieron llegando |
| Pozuelo de Alarcón | 1 | 1 | 16 | 77 | acierto: ya había CPD y siguieron llegando |
| Paterna | 2 | 1 | 22 | 106 | acierto: ya había CPD y siguieron llegando |
| Elche / Elx | 0 | 1 | 26 | 19 | acierto: sin CPD, pero candidato por su tamaño y su entorno |
| Getafe | 0 | 1 | 31 | 35 | acierto: sin CPD, pero candidato por su tamaño y su entorno |
| Badalona | 0 | 1 | 32 | 22 | acierto: sin CPD, pero candidato por su tamaño y su entorno |
| San Sebastián de los Reyes | 0 | 1 | 69 | 72 | fallo: primer CPD del municipio, sin señal previa |
| Rozas de Madrid, Las | 0 | 1 | 74 | 68 | fallo: primer CPD del municipio, sin señal previa |
| Sant Boi de Llobregat | 0 | 1 | 95 | 82 | fallo: primer CPD del municipio, sin señal previa |
| Arganda del Rey | 0 | 1 | 136 | 133 | fallo: primer CPD del municipio, sin señal previa |
| San Fernando de Henares | 0 | 1 | 141 | 179 | fallo: primer CPD del municipio, sin señal previa |
| Arrecife | 0 | 1 | 144 | 121 | fallo: primer CPD del municipio, sin señal previa |
| Sant Adrià de Besòs | 0 | 1 | 153 | 196 | fallo: primer CPD del municipio, sin señal previa |
| Basauri | 0 | 1 | 213 | 172 | fallo: primer CPD del municipio, sin señal previa |
| Riba-roja de Túria | 0 | 1 | 274 | 358 | fallo: primer CPD del municipio, sin señal previa |
| Derio | 0 | 1 | 731 | 1.050 | fallo: municipio pequeño sin ningún CPD antes |
| Erriberagoitia / Ribera Alta | 0 | 1 | 5.878 | 3.463 | fallo: municipio pequeño sin ningún CPD antes |
| Ribera Baja | 0 | 1 | 6.598 | 2.717 | fallo: municipio pequeño sin ningún CPD antes |

### Campus de hiperescala anunciados: el modelo no los ve

| Municipio | Operador | Habitantes | Puesto del modelo |
|---|---|---|---|
| Talavera de la Reina | Meta | 83.417 | 133 |
| Puertollano | Solaria | 47.035 | 278 |
| Huesca | AWS | 53.132 | 384 |
| Villanueva de Gállego | AWS | 4.720 | 822 |
| Mora | EdgeMode y Bloom | 9.718 | 1.391 |
| Calatorao | Blackstone/QTS | 2.881 | 2.567 |
| Burgo de Ebro, El | AWS | 2.436 | 3.026 |

PeeringDB registra centros de interconexión y colocation, que buscan ciudades y redes. Los campus de hiperescala buscan
suelo, potencia y agua en municipios pequeños y casi nunca se registran: el modelo no ha visto ejemplos y no los puede
aprender. Para esos campus manda el score del mapa (red, energía, agua y suelo), no este modelo.

## Qué variables usa

| Variables | Empeora la previsión al desordenarlas |
|---|---|
| Población del municipio | 33,8 % |
| CPD por habitante del país | 4,4 % |
| CPD que ya hay en el municipio | 4,1 % |
| CPD que ya hay cerca | 1,3 % |
| Distancia a grandes ciudades | 0,7 % |
| Población alrededor | 0,7 % |
| Densidad y superficie | -0,7 % |

Cuánto sube la devianza del examen al desordenar cada grupo de variables (5 repeticiones). Cerca de 0: no aporta.

## Clasificación de hoy (los 15 primeros)

| Puesto | Municipio | CPD hoy | Altas previstas al año |
|---|---|---|---|
| 1 | Madrid | 18 | 0,97 |
| 2 | Barcelona | 5 | 0,50 |
| 3 | Alcobendas | 5 | 0,28 |
| 4 | Málaga | 2 | 0,24 |
| 5 | Murcia | 3 | 0,22 |
| 6 | València | 1 | 0,18 |
| 7 | Sevilla | 1 | 0,17 |
| 8 | Pozuelo de Alarcón | 2 | 0,14 |
| 9 | Getafe | 1 | 0,13 |
| 10 | Zaragoza | 0 | 0,13 |
| 11 | Alcalá de Henares | 2 | 0,13 |
| 12 | Palma | 1 | 0,12 |
| 13 | Cerdanyola del Vallès | 2 | 0,11 |
| 14 | Hospitalet de Llobregat, L' | 2 | 0,11 |
| 15 | Elche / Elx | 1 | 0,10 |

Entrenado con toda Europa, España incluida, hasta 2025. Es una ordenación, no una probabilidad de éxito.

## Limitaciones

- La fecha es la del alta en PeeringDB, no la de apertura.
- Solo hay 33 CPD nuevos en el examen español: uno más o menos mueve el resultado 3 puntos.
- La población de fuera de España es la de 2024 en todos los años.
- Los métodos concretos (devianza de Poisson, importancia por permutación, bootstrap) son recomendación (no viene de clase).

## Uso previsto y uso no previsto

- Previsto: contexto en el panel «Modelos» y lista de municipios con más probabilidad de recibir CPD de interconexión.
- No previsto: cambiar la clase de una provincia ni decidir dónde poner un campus de hiperescala.

## Reproducción

`.\.venv\Scripts\python.exe -m cpd.modelos --solo cpd_municipal` (semilla 42; unos 5 minutos). Las tablas `municipios_europa` y
`cpd_europa` salen de `python -m cpd.fuentes.actualizar --historia`. Salidas en `data/curated/modelos/*cpd_municipal*`; modelo en
`models/cpd_municipal.joblib` (fuera de git).
