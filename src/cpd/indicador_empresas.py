"""Atracción empresarial por provincia (variable E42), con datos reales.

Indicador: **sociedades mercantiles constituidas** en los últimos 12 meses (INE, Estadística de Sociedades Mercantiles,
tabla 6295) **por cada 10.000 habitantes**, y su cambio frente a los 12 meses anteriores. Es un indicador de dinamismo
empresarial (recomendación, no viene de clase): no mide qué empresas se instalan por el CPD.

Hasta el 12/12/2026 había además un modelo que preveía el año siguiente. Se quitó porque ninguna decisión lo usaba: el
dato observado responde a la misma pregunta sin error de previsión (docs/analisis/seleccion_modelos.md).
"""

from __future__ import annotations

import pandas as pd

MESES: int = 12


def indicador(sociedades: pd.DataFrame, poblacion: pd.Series) -> pd.DataFrame:
    """Sociedades creadas en los últimos 12 meses por provincia.

    Args:
        sociedades: tabla `sociedades_provincia` (`codigo_provincia`, `mes`, `sociedades_creadas`, nº al mes).
        poblacion: habitantes del último año por código de provincia.

    Returns:
        codigo_provincia, hasta (AAAA-MM), ultimos_12m (nº), por_10000_hab (nº por cada 10.000 habitantes) y cambio_pct
        (% frente a los 12 meses anteriores; vacío si no hay 24 meses). Sin las provincias con menos de 12 meses.
    """
    datos = pd.DataFrame({
        "provincia": sociedades["codigo_provincia"].astype(str).str.zfill(2),
        "mes": pd.to_datetime(sociedades["mes"]),
        "valor": sociedades["sociedades_creadas"].astype(float),
    }).dropna(subset=["valor"]).sort_values("mes")
    filas = []
    for provincia, grupo in datos.groupby("provincia"):
        valores = grupo["valor"].to_numpy()
        if len(valores) < MESES:
            continue
        ultimos = float(valores[-MESES:].sum())
        anteriores = float(valores[-2 * MESES:-MESES].sum()) if len(valores) >= 2 * MESES else None
        habitantes = poblacion.get(provincia)
        filas.append({
            "codigo_provincia": provincia,
            "hasta": grupo["mes"].iloc[-1].strftime("%Y-%m"),
            "ultimos_12m": ultimos,
            "por_10000_hab": 1e4 * ultimos / habitantes if habitantes else None,
            "cambio_pct": 100 * (ultimos / anteriores - 1) if anteriores else None,
        })
    return pd.DataFrame(filas, columns=["codigo_provincia", "hasta", "ultimos_12m", "por_10000_hab", "cambio_pct"])
