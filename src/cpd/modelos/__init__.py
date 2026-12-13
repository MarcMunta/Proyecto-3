"""Modelos de predicción del proyecto (fases 7 y 8 de la metodología).

Modelos (por qué estos y no otros: docs/analisis/seleccion_modelos.md):

- `anual`: series a 1 año (demanda y generación renovable por comunidad, temperatura por provincia, reservas de agua).
- `operacion`: consumo, emisiones y agua del CPD a partir de la temperatura.
- `cpd_municipal`: CPD nuevos por municipio, aprendidos en Europa y examinados con los CPD reales de España.
- `precio_luz`: precio diario de la luz con el gas, el tiempo y el calendario, de mañana (acierta) a 1 año (no sirve).
- `sismico`: zonas de 25 km con algún terremoto de magnitud ≥ 3 en los 12 meses siguientes.

Comprobaciones y cálculos: `metricas`, `significancia`, `estacionariedad`, `pue_real`, `escenarios` (P5),
`socioeconomico` (E39-E41), `eda`, `fichas` e `informe`.

Se ejecuta todo con `python -m cpd.modelos` (ver `cpd/modelos/__main__.py`).
"""
