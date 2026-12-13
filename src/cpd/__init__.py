"""Paquete principal del sistema de viabilidad de CPD (data center).

Módulos:
- config: carga de config/settings.yaml y rutas del proyecto.
- simulator: fórmulas de energía, agua, costes, CO2, latencia y finanzas.
- scoring: filtros eliminatorios, sub-scores, score global y ranking.
- modelos: previsiones a 1 año, operación del CPD y CPD nuevos por municipio (`python -m cpd.modelos`).
- fuentes: descarga de datos reales (REData / Red Eléctrica, INE, MITECO, NASA POWER…).
"""

__version__ = "0.1.0"
