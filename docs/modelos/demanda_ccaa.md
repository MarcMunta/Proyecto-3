# Model card · Demanda eléctrica mensual por comunidad autónoma (`demanda`)

> Generado por `python -m cpd.modelos` el 13/12/2026. No editar a mano: se sobrescribe al volver a ejecutar.

## Datos

- Fuente y tabla: `data/curated/panel_provincia_mes`, columna `demanda_ccaa_mwh` (Red Eléctrica REData).
- Granularidad: comunidad autónoma × mes (19 comunidades, incluidas Baleares, Canarias, Ceuta y Melilla), desde
  2015-01.
- Particiones por tiempo, nunca al azar (R-6): validación con orígenes 2020-07 a 2024-06 (48 orígenes) (meses 2020-08 a 2025-06) y
  test con los meses 2025-07 a 2026-06. En cada origen, el entrenamiento es todo lo anterior.
- Calidad: la demanda imposible de REData (jul-ago de 2026 sin saldo de intercambios; oct-2025 en tres comunidades del
  norte) llega en NaN desde el curado. Los huecos del final se recortan y 3 meses intermedios se sustituyen por
  el mismo mes del año anterior, solo como entrada y marcados (ver el
  [informe EDA](../analisis/eda_panel.md#7-datos-atípicos-de-la-demanda-r-10)).

## Objetivo

Demanda de cada comunidad en cada uno de los **12 meses siguientes** (MWh), con los datos conocidos hasta el origen. Es el
denominador de la cobertura renovable, que sí cambia la clase de algunas provincias en el mapa.

## Candidatos

- Baselines: «mismo mes del año anterior» (estacional) y el mismo mes corregido por la tendencia del último año.
- **ETS de Holt-Winters** (nivel, tendencia amortiguada y estacionalidad de 12 meses) por comunidad.
- **Ridge** (ML) con lags, medias y tendencia relativas al nivel de los 12 meses anteriores, mes del año (seno, coseno y
  variables binarias) y confinamiento de 2020. `StandardScaler` dentro del pipeline, ajustado solo con entrenamiento (R-7).
- Combinación (media) de los 3 mejores en validación.

## Resultados

| Modelo | MAPE validación | MAPE test | Acierto validación | Acierto test |
|---|---|---|---|---|
| ETS (Holt-Winters amortiguado) **(elegido)** | 4,00 % | 5,28 % | 96,5 % | 94,8 % |
| Combinación de los 3 mejores | 4,31 % | 4,39 % | 96,1 % | 95,6 % |
| Ridge (ML) | 5,03 % | 4,70 % | 95,3 % | 95,4 % |
| Mismo mes del año anterior (estacional) | 5,07 % | 4,88 % | 95,5 % | 95,1 % |
| Mismo mes del año anterior × tendencia | 6,49 % | 4,98 % | 94,4 % | 95,3 % |

**Elegido: ETS (Holt-Winters amortiguado).** Frente a «Mismo mes del año anterior (estacional)» yerra un 21,4 % menos en validación (Diebold-Mariano (HLN), p = 0,001).

**MAPE** = media de |real − previsión| / real × 100. Se elige porque las comunidades tienen escalas muy distintas.
Sobreestimar la demanda de la zona baja su cobertura renovable; infraestimarla la infla. El coste es simétrico.

## Sesgos por subgrupo (I47)

Error medio y sesgo de cada comunidad. Sesgo positivo: el modelo prevé de más. Más error en Illes Balears, Galicia, Cantabria; menos en Castilla y León, Andalucía, Cataluña.

| Comunidad | Error medio validación | Error medio test | Sesgo validación | Sesgo test |
|---|---|---|---|---|
| Illes Balears | 7,5 % | 10,5 % | -2,5 % | +10,5 % |
| Galicia | 7,0 % | 17,4 % | +2,5 % | -17,4 % |
| Cantabria | 6,1 % | 7,6 % | +0,0 % | +5,9 % |
| Melilla | 4,8 % | 4,3 % | -0,2 % | +3,8 % |
| Ceuta | 4,4 % | 4,7 % | -0,3 % | +1,8 % |
| Extremadura | 3,9 % | 6,6 % | +1,3 % | -5,0 % |
| Madrid | 3,7 % | 3,8 % | -0,8 % | +3,0 % |
| País Vasco | 3,7 % | 2,7 % | +0,1 % | +2,2 % |
| Asturias | 3,6 % | 8,3 % | -0,6 % | +8,3 % |
| Comunitat Valenciana | 3,5 % | 3,6 % | -0,3 % | +2,6 % |
| Aragón | 3,4 % | 3,7 % | +0,4 % | -1,2 % |
| Comunidad Foral de Navarra | 3,3 % | 1,3 % | +0,8 % | +0,5 % |
| Región de Murcia | 3,3 % | 4,9 % | +0,2 % | +1,3 % |
| Canarias | 3,3 % | 1,8 % | -1,8 % | -1,7 % |
| Castilla-La Mancha | 3,2 % | 3,9 % | +0,4 % | +0,3 % |
| La Rioja | 3,1 % | 2,2 % | +0,6 % | +0,8 % |
| Cataluña | 2,9 % | 3,2 % | -0,0 % | +1,2 % |
| Andalucía | 2,7 % | 6,3 % | +0,2 % | -5,9 % |
| Castilla y León | 2,6 % | 3,2 % | +0,5 % | +1,0 % |

## Comprobaciones

- Fuga: un test (`tests/test_modelos.py`) comprueba que cambiar la demanda posterior al origen no cambia las features.
- Particiones: un test comprueba que entrenamiento < validación < test (R-6).
- Ningún acierto llega al 99,9 %: el control de acierto lo marcaría como sospechoso.

## Limitaciones

- Solo 12 meses. No hay previsión a 10 años: ningún modelo superó a «sin cambio»
  ([selección de modelos](../analisis/seleccion_modelos.md)); la pregunta P5 se responde con escenarios.
- No incluye el efecto de un CPD nuevo sobre la demanda ni variables externas (PIB, precios, autoconsumo).
- La demanda es de comunidad: no distingue provincias.

## Uso previsto y uso no previsto

- Previsto: cobertura renovable del mapa y contexto de la ficha de provincia.
- No previsto: planificar la red eléctrica o tomar decisiones de inversión sin revisión humana.

## Reproducción

`.\.venv\Scripts\python.exe -m cpd.modelos --sin-eda`. Salidas en `data/curated/modelos/anual_*demanda.csv`.
