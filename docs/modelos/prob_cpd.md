# Model card · Probabilidad de que una provincia tenga un CPD (`prob_cpd`)

> Generado por `python -m cpd.modelos` el 01/12/2026. No editar a mano: se sobrescribe al volver a ejecutar.

## Datos

- Fuente y tabla: `data/curated/panel_provincia_mes` resumido a una fila por provincia
  (`cpd.features.provincia.features_estaticas_provincia`).
- Etiqueta: `tiene_cpd` = 1 si hay al menos un centro de datos en PeeringDB (14 de 52 provincias).
- Granularidad: provincia (transversal, sin tiempo).
- Validación: no hay fechas de apertura de los CPD, así que **no se puede hacer una partición temporal** (R-6 no
  aplica). Se deja fuera una CCAA completa en cada pliegue: cada provincia se evalúa con un modelo que no ha visto
  ninguna provincia de su comunidad. El hiperparámetro `C` de la logística se elige dentro de cada entrenamiento.
- Features: log de población, renta por persona, paro, temperatura media, % de free cooling, estrés hídrico,
  subestaciones de 220-400 kV, % de Red Natura 2000, capacidad de acceso de la comunidad, terremotos y si es
  extrapeninsular. **Excluidas por fuga:** `n_ixp` y `distancia_ixp_km` (los IXP están dentro de centros de datos).
- Nulos e imputación: mediana, ajustada dentro de cada pliegue (solo falta la capacidad de acceso de Melilla).
  Escalado: `StandardScaler` dentro del pipeline (R-7).

## Objetivo

Probabilidad (0-1) de que una provincia con esas características tenga un centro de datos. Es una **propensión**:
dice a qué se parece una provincia, no si se va a construir un CPD nuevo.

## Baselines

- Clase mayoritaria: log-loss 0,618; accuracy 73,1 %.
- Logística solo con población: log-loss 0,405; ROC-AUC 0,844.

## Métrica principal

**Log-loss** (pérdida logarítmica) [C3 p.14]: −media(y·log p + (1−y)·log(1−p)). Se elige porque el mapa muestra la
probabilidad y esta métrica castiga las probabilidades seguras y equivocadas. Se mira también ROC-AUC [C3 p.19].
Coste de los errores: un falso positivo (provincia "parecida a las que tienen CPD" que no lo es) solo lleva a estudiarla
más; un falso negativo esconde una buena candidata. El corte de cada CCAA en la matriz se calcula con las demás CCAA
(índice de Youden), sin usar las etiquetas de la comunidad evaluada; el corte único que se guarda para el mapa es solo
un valor de despliegue.

## Resultados

| Modelo | Log-loss | ROC-AUC | Brier | Accuracy (0,5) |
|---|---|---|---|---|
| Clase mayoritaria (baseline) | 0,618 | 0,500 (constante) | 0,210 | 73,1 % |
| Logística con winsorizing (percentiles 1-99, ML) | 0,496 | 0,739 | 0,155 | 80,8 % |
| Logística con población y población² (polinómica) | 0,404 | 0,842 | 0,121 | 84,6 % |
| Logística con población y frequency encoding de la comunidad | 0,415 | 0,850 | 0,124 | 86,5 % |
| Logística con población y target encoding de la comunidad | 0,408 | 0,844 | 0,125 | 86,5 % |
| Logística solo con población (baseline) | 0,405 | 0,844 | 0,124 | 84,6 % |
| Logística con todas las features (ML) | 0,462 | 0,769 | 0,142 | 80,8 % |
| Random forest (ML) | 0,496 | 0,739 | 0,154 | 80,8 % |

**Modelo elegido: Logística con población y población² (polinómica).** La selección usa la log-loss de las predicciones fuera de CCAA. Un
target encoding de CCAA no puede demostrar generalización geográfica: una CCAA no vista recibe la media del
entrenamiento. Las métricas son evidencia exploratoria con alta incertidumbre, no una tasa de éxito de nuevas
instalaciones.

![Curva ROC](../../docs/figuras/modelos/roc_prob_cpd.png)

**Figura 1.** Curvas ROC fuera de pliegue de los modelos candidatos.


![prob_cpd por provincia](../../docs/figuras/modelos/prob_cpd_provincias.png)

**Figura 2.** Matriz de confusión con cortes externos por CCAA y probabilidad fuera de pliegue de cada provincia (azul: tiene CPD; gris: no tiene). La línea discontinua es el corte único guardado para despliegue, no el que calcula la matriz.

**Corte de despliegue** (Youden sobre todas las probabilidades fuera de pliegue): 0,39. Matriz de confusión con cortes externos por CCAA:

| | Predice "con CPD" | Predice "sin CPD" |
|---|---|---|
| Tiene CPD | 10 (verdaderos positivos) | 4 (falsos negativos) |
| No tiene CPD | 4 (falsos positivos) | 34 (verdaderos negativos) |

Accuracy 84,6 %, precision 0,71, recall (TPR) 0,71, FPR 0,11, F1 0,71.

**Coeficientes de la logística con todas las features** (ajustada con las 52 provincias, `C` = 0,10;
solo para interpretar):

| Feature | Coeficiente (estandarizado) |
|---|---|
| log_poblacion | 0,57 |
| renta_persona_eur | 0,42 |
| pct_horas_free_cooling | -0,24 |
| extrapeninsular | 0,17 |
| tmedia_anual_c | 0,17 |
| terremotos_m3_por_anio | 0,16 |
| subestaciones_220_400kv | 0,15 |
| estres_hidrico_wri_0_1 | 0,13 |
| pct_superficie_natura2000 | -0,09 |
| capacidad_acceso_ccaa_mw | -0,05 |
| paro_por_1000_hab | 0,00 |

## Sesgos y comprobaciones

- **Paradoja de la exactitud:** comprobada. Predecir siempre "sin CPD" acierta el 73,1 %
  y no detecta ninguna provincia con CPD; el modelo elegido se compara con ese mínimo en log-loss y ROC-AUC.
- **Por subgrupo** (con el umbral elegido):

| Subgrupo | Provincias | Con CPD (real) | Probabilidad media | Falsos positivos | Falsos negativos |
|---|---|---|---|---|---|
| Islas, Ceuta y Melilla | 5 | 60 % | 26 % | 0 | 1 |
| Península | 47 | 23 % | 27 % | 4 | 3 |
| población baja | 18 | 6 % | 3 % | 0 | 1 |
| población media | 17 | 12 % | 21 % | 0 | 2 |
| población alta | 17 | 65 % | 59 % | 4 | 1 |

- Provincias sin CPD con más probabilidad (candidatas): Cádiz (55 %), Coruña, A (50 %), Asturias (42 %), Granada (41 %), Zaragoza (41 %).
- Provincias con CPD y poca probabilidad (el modelo no las explica): Araba/Álava (3 %), León (8 %), Gipuzkoa (16 %).

## Limitaciones

- 52 filas y 14 positivos: las métricas tienen mucha incertidumbre (una provincia más o menos cambia el ROC-AUC
  unas centésimas).
- PeeringDB no recoge todos los CPD (solo los registrados para interconexión).
- Elegir entre los cuatro modelos con las mismas predicciones fuera de pliegue con que se informa es algo optimista;
  con tan pocos datos no hay un test aparte.
- No dice por qué una provincia tiene CPD (correlación, no causalidad).

## Uso previsto y uso no previsto

- Previsto: dato de contexto en la ficha del mapa ("probabilidad de que se instale un CPD") y lista de provincias
  parecidas a las que ya tienen CPD.
- No previsto: decidir una inversión, ni comparar provincias como si fuera una probabilidad de éxito.

## Reproducción

`.\.venv\Scripts\python.exe -m cpd.modelos` (semilla 42; versiones en `requirements.txt`). Salida en
`data/curated/modelos/prob_cpd_provincia.csv`; modelo final en `models/prob_cpd.joblib` (fuera de git).
Entrenado el 01/12/2026.
