# Métricas de los modelos

> Generado por `python -m cpd.modelos` el 13/12/2026. No editar a mano: se sobrescribe al volver a ejecutar.

Fase 8 de [la metodología](../metodologia/03_Flujo_de_trabajo.md). Por qué se quedan estos modelos y no otros:
[selección de modelos](seleccion_modelos.md). Gráficos: [previsiones a 1 año](previsiones_1_anio.md). Fichas:
[demanda por comunidad](../modelos/demanda_ccaa.md), [CPD nuevos por municipio](../modelos/cpd_municipal.md),
[precio de la luz](../modelos/precio_luz.md) y [zonas con terremotos](../modelos/sismico.md).

## Series a 1 año

Métricas (recomendación, no vienen de clase: la clase pide medir la distancia al valor real [C3 p.10-11]):

- **Acierto** = 100 × (1 − WAPE): es el requisito del proyecto (85 % ≤ acierto < 99,9 %).
- **MAPE**: error medio en % del valor real. No existe si algún mes vale 0.
- **MAE** y **RMSE**: error medio en la unidad de la serie; el RMSE castiga más los errores grandes.

### Demanda eléctrica por comunidad (MWh)

| Modelo | Acierto validación | Acierto test | MAPE test | MAE test (GWh) | RMSE test (GWh) |
|---|---|---|---|---|---|
| ETS (Holt-Winters amortiguado) **(elegido)** | 96,5 % | 94,8 % | 5,28 % | 59,50 | 121,61 |
| Combinación de los 3 mejores | 96,1 % | 95,6 % | 4,39 % | 50,13 | 106,42 |
| Ridge (ML) | 95,3 % | 95,4 % | 4,70 % | 52,51 | 102,11 |
| Mismo mes del año anterior (estacional) | 95,5 % | 95,1 % | 4,88 % | 55,61 | 111,51 |
| Mismo mes del año anterior × tendencia | 94,4 % | 95,3 % | 4,98 % | 53,17 | 103,67 |

Validación: orígenes 2020-07 a 2024-06 (48 orígenes). Test: meses 2025-07 a 2026-06.

### Generación renovable por comunidad (MWh)

| Modelo | Acierto validación | Acierto test | MAPE test | MAE test (GWh) | RMSE test (GWh) |
|---|---|---|---|---|---|
| Combinación de los 3 mejores **(elegido)** | 84,6 % | 88,2 % | — | 81,67 | 151,27 |
| Suma de tecnologías con la hidráulica desde los embalses | 83,8 % | 87,3 % | — | 87,72 | 161,77 |
| Suma de tecnologías (ETS de solar, eólica, hidráulica y resto) | 83,4 % | 87,7 % | — | 84,87 | 153,95 |
| ETS de 5 años con tendencia amortiguada | 82,8 % | 86,6 % | — | 92,70 | 173,83 |
| ETS de 5 años sobre el logaritmo | 82,8 % | 87,5 % | — | 86,71 | 159,14 |
| ETS de 5 años sin tendencia | 82,5 % | 87,3 % | — | 87,97 | 161,77 |
| ETS (Holt-Winters amortiguado) | 81,0 % | 86,4 % | — | 94,16 | 180,03 |
| Mismo mes del año anterior (estacional) | 79,8 % | 84,4 % | — | 108,05 | 199,98 |
| Anomalía persistente (φ común) | 79,6 % | 86,6 % | — | 92,75 | 173,53 |
| Anomalía persistente (φ de cada comunidad) | 79,0 % | 84,2 % | — | 109,17 | 208,83 |
| Último valor (naive) | 72,3 % | 75,5 % | — | 169,42 | 323,80 |
| Climatología (media del mes en los años anteriores) | 71,8 % | 69,4 % | — | 211,47 | 370,18 |

Validación: orígenes 2020-09 a 2024-08 (48 orígenes). Test: meses 2025-09 a 2026-08.

### Temperatura media por provincia (°C)

| Modelo | Acierto validación | Acierto test | MAPE test | MAE test (°C) | RMSE test (°C) |
|---|---|---|---|---|---|
| ETS (Holt-Winters amortiguado) | 93,4 % | 93,1 % | 9,60 % | 1,12 | 1,39 |
| Combinación de los 3 mejores **(elegido)** | 93,3 % | 92,8 % | 9,18 % | 1,17 | 1,48 |
| Anomalía persistente (φ común) | 93,1 % | 92,5 % | 9,40 % | 1,21 | 1,53 |
| Climatología (media del mes en los años anteriores) | 93,0 % | 92,4 % | 8,95 % | 1,23 | 1,57 |
| Anomalía persistente (φ de cada provincia) | 93,0 % | 92,5 % | 9,29 % | 1,22 | 1,55 |
| Mismo mes del año anterior (estacional) | 91,5 % | 92,9 % | 10,23 % | 1,16 | 1,47 |
| Último valor (naive) | 57,0 % | 63,0 % | 63,10 % | 6,03 | 6,99 |

Validación: orígenes 2020-11 a 2024-10 (48 orígenes). Test: meses 2025-11 a 2026-10.

### Reserva de los embalses por ámbito (%)

| Modelo | Acierto validación | Acierto test | MAPE test | MAE test (puntos) | RMSE test (puntos) |
|---|---|---|---|---|---|
| Combinación de los 3 mejores **(elegido)** | 86,4 % | 83,7 % | 16,21 % | 11,62 | 15,95 |
| Anomalía persistente (φ de cada cuenca) | 86,0 % | 83,5 % | 16,66 % | 11,79 | 16,00 |
| ETS (Holt-Winters amortiguado) | 85,4 % | 83,9 % | 15,84 % | 11,51 | 15,76 |
| Anomalía persistente (φ común) | 85,3 % | 83,3 % | 16,72 % | 11,95 | 16,35 |
| Último valor (naive) | 81,5 % | 73,5 % | 25,44 % | 18,91 | 22,81 |
| Mismo mes del año anterior (estacional) | 81,3 % | 81,9 % | 18,69 % | 12,91 | 17,74 |
| Climatología (media del mes en los años anteriores) | 74,3 % | 79,3 % | 20,82 % | 14,78 | 19,09 |

Validación: orígenes 2020-12 a 2024-11 (48 orígenes). Test: meses 2025-12 a 2026-11.

## CPD nuevos por municipio

Validación año a año en Europa sin España. El examen con los CPD reales de España y su matriz de confusión están en la
[ficha del modelo](../modelos/cpd_municipal.md).

| Modelo | Devianza de Poisson (×1000) | ROC-AUC | Precisión media |
|---|---|---|---|
| Random forest (ML) **(elegido)** | 8,79 | 0,974 | 0,218 |
| Poisson con winsorizing (percentiles 1-99, ML) | 9,00 | 0,971 | 0,202 |
| Gradient boosting (ML) | 9,10 | 0,974 | 0,220 |
| Poisson con todas las variables (ML) | 9,11 | 0,975 | 0,200 |
| Poisson con frequency encoding del país (ML) | 9,12 | 0,975 | 0,198 |
| Poisson polinómica (ML) | 9,24 | 0,965 | 0,201 |
| Poisson con población y CPD del municipio (ML) | 9,57 | 0,966 | 0,217 |
| Extra trees (ML) | 9,58 | 0,965 | 0,220 |
| Solo población (Poisson, referencia) | 9,61 | 0,965 | 0,200 |
| Regla «donde ya hay CPD» (sin entrenar) | — | 0,965 | 0,243 |

## Precio de la luz, de mañana a 1 año

El mismo método a distintos plazos: acierto en validación / prueba. Detalle en la [ficha del modelo](../modelos/precio_luz.md).

| Días vista | Modelo | Acierto | Mejor regla sin entrenar | Sin el tiempo de ese día | Con el tiempo mal previsto | p-valor | ¿Gana a la regla? |
|---|---|---|---|---|---|---|---|
| 1 | Ridge (ML) | 86,6 / 88,4 % | Repetir el precio de hoy: 82,2 / 81,1 % | 82,3 / 82,4 % | 85,5 / 86,5 % | < 0,001 | sí |
| 2 | Combinación de los 3 mejores | 84,1 / 85,4 % | Media de los últimos 7 días: 75,7 / 73,5 % | 77,9 / 75,4 % | 82,6 / 82,5 % | < 0,001 | sí |
| 3 | Combinación de los 3 mejores | 82,4 / 84,3 % | Media de los últimos 7 días: 74,4 / 72,2 % | 75,8 / 72,9 % | 80,7 / 81,3 % | < 0,001 | sí |
| 4 | Combinación de los 3 mejores | 81,0 / 83,6 % | Media de los últimos 7 días: 73,5 / 71,2 % | 74,1 / 71,7 % | 79,1 / 80,9 % | < 0,001 | sí |
| 5 | Gradient boosting (ML) | 79,8 / 81,2 % | Media de los últimos 7 días: 72,7 / 70,4 % | 72,2 / 71,6 % | 78,3 / 78,3 % | < 0,001 | sí |
| 6 | Gradient boosting (ML) | 79,2 / 80,2 % | Media de los últimos 7 días: 72,1 / 69,9 % | 71,9 / 68,8 % | 77,7 / 77,1 % | < 0,001 | sí |
| 7 | Gradient boosting (ML) | 78,1 / 79,8 % | Media de los últimos 7 días: 71,6 / 69,6 % | 71,7 / 70,0 % | 76,7 / 78,0 % | < 0,001 | sí |
| 14 | Combinación de los 3 mejores | 67,2 / 68,4 % | Media de los últimos 28 días: 69,4 / 66,2 % | — | — | 0,873 | no |
| 30 | Ridge (ML) | 66,2 / 61,4 % | Media de los últimos 28 días: 64,9 / 62,8 % | — | — | 0,230 | no |
| 90 | Extra trees (ML) | 53,4 / 59,9 % | Media de los últimos 28 días: 57,6 / 43,8 % | — | — | 0,853 | no |
| 180 | Combinación de los 3 mejores | 23,9 / 44,0 % | Media de los últimos 28 días: 45,3 / 37,6 % | — | — | 0,975 | no |
| 365 | Gradient boosting (ML) | 30,4 / 45,0 % | Media de los últimos 28 días: 29,3 / 39,9 % | — | — | 0,416 | no |

## Zonas con terremotos en 12 meses

Zonas de 25 km de España. Detalle en la [ficha del modelo](../modelos/sismico.md).

| Partición | Modelo | Log-loss (×1000) | ROC-AUC | Brier |
|---|---|---|---|---|
| validación | Regresión logística (ML) | 127,2 | 0,846 | 0,0315 |
| validación | Random forest (ML) | 127,3 | 0,828 | 0,0316 |
| validación | Gradient boosting (ML) | 126,9 | 0,835 | 0,0316 |
| validación | Combinación de los 3 mejores **(elegido)** | 125,7 | 0,840 | 0,0313 |
| validación | Frecuencia histórica de la zona | 137,7 | 0,747 | 0,0322 |
| validación | Igual que el último año | 150,7 | 0,572 | 0,0341 |
| validación | Terremotos pasados a 30 km | 136,7 | 0,830 | 0,0333 |
| prueba | Regresión logística (ML) | 137,2 | 0,819 | 0,0342 |
| prueba | Random forest (ML) | 136,8 | 0,818 | 0,0343 |
| prueba | Gradient boosting (ML) | 135,0 | 0,824 | 0,0338 |
| prueba | Combinación de los 3 mejores **(elegido)** | 135,0 | 0,830 | 0,0339 |
| prueba | Frecuencia histórica de la zona | 148,0 | 0,721 | 0,0348 |
| prueba | Igual que el último año | 163,5 | 0,532 | 0,0375 |
| prueba | Terremotos pasados a 30 km | 152,4 | 0,809 | 0,0376 |

## Significancia estadística: o significativo, o la referencia

Cada candidato elegido por la validación se contrasta con su referencia ingenua (Diebold-Mariano con corrección HLN y
varianza HAC sobre el error de cada origen; t pareada por municipio en el modelo municipal y por ventana de 12 meses en el sísmico).
Nivel: 5 %. El precio de la luz a 1 año está a propósito: es el mismo método que el de mañana y no supera a la regla.
**Si no es significativo, el mapa usa la referencia**: un modelo que no demuestra mejorar a la regla simple no se pone.
Los modelos que no la superaban y no respondían a nada más se quitaron: [selección de modelos](seleccion_modelos.md).
Validación a 1 año: 48 orígenes. Detalle en [la metodología](../metodologia/03_Flujo_de_trabajo.md) (fase 8, paso 10).

| Modelo | Candidato | Prueba | Referencia | Orígenes / casos | Menos error | p-valor | Decisión |
|---|---|---|---|---|---|---|---|
| Demanda por comunidad a 1 año | ETS (Holt-Winters amortiguado) | Diebold-Mariano (HLN) | Mismo mes del año anterior (estacional) | 48 | 21,4 % | 0,001 | significativo: se usa el modelo |
| Generación renovable a 1 año | Combinación de los 3 mejores | Diebold-Mariano (HLN) | Mismo mes del año anterior (estacional) | 48 | 23,8 % | < 0,001 | significativo: se usa el modelo |
| Temperatura a 1 año | Combinación de los 3 mejores | Diebold-Mariano (HLN) | Mismo mes del año anterior (estacional) | 48 | 22,0 % | < 0,001 | significativo: se usa el modelo |
| Reservas de agua a 1 año | Combinación de los 3 mejores | Diebold-Mariano (HLN) | Mismo mes del año anterior (estacional) | 48 | 27,4 % | < 0,001 | significativo: se usa el modelo |
| Operación del CPD (PUE y consumo) | cadena de modelos elegidos | Diebold-Mariano (HLN) | estacional (temperatura) | 48 | -7,1 % | 0,614 | no lo supera: se usa la referencia |
| CPD nuevos por municipio | Random forest (ML) | t pareada por municipio (devianza de Poisson) | Solo población (Poisson, referencia) | 54128 | 8,6 % | < 0,001 | significativo: se usa el modelo |
| Precio de la luz de mañana | Ridge (ML) | Diebold-Mariano (HLN) | Repetir el precio de hoy | 1414 | 24,8 % | < 0,001 | significativo: se usa el modelo |
| Precio de la luz a 1 año (solo para comparar) | Gradient boosting (ML) | Diebold-Mariano (HLN) | Media de los últimos 28 días | 1414 | 1,7 % | 0,416 | no lo supera: se usa la referencia |
| Zonas con terremotos en 12 meses | Combinación de los 3 mejores | t pareada por ventana de 12 meses (log-loss) | Terremotos pasados a 30 km | 6 | 8,0 % | 0,001 | significativo: se usa el modelo |
