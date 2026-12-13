"""Series reales del precio de la luz (mercado spot, €/MWh) y de la reserva nacional de los embalses (%).

El precio que entra en el VAN **no se prevé**: a un año ningún modelo supera a una media reciente
(docs/modelos/precio_luz.md). `cpd.modelos.precio_luz` lo prevé de 1 a 7 días, para operar el CPD. La incertidumbre del
VAN se enseña con **precios que sí han ocurrido**: la media de 12 meses más barata y la más cara del histórico.

Fuentes (tablas de `data/curated/tablas/`):
- `precios_diarios`: precio spot diario (REData/OMIE, €/MWh) → media mensual.
- `reservas_ambito_mensual`: agua embalsada de los 16 ámbitos (MITECO) → reserva nacional (%), entrada de la previsión
  de la generación hidráulica.
"""

from __future__ import annotations

import datetime as dt
from typing import Any

import pandas as pd

MESES_HISTORIA: int = 36


def _mes(serie: pd.Series) -> pd.Series:
    return pd.to_datetime(serie).dt.to_period("M").dt.to_timestamp()


def serie_precio_mensual(precios_diarios: pd.DataFrame, hoy: dt.date | None = None) -> pd.Series:
    """Precio spot medio de cada mes completo (€/MWh). Quita el mes en curso y los meses con días sin dato.

    Args:
        precios_diarios: tabla con `fecha` y `precio_spot_eur_mwh` (€/MWh).
        hoy: fecha de referencia para el mes en curso (por defecto, hoy).
    """
    datos = precios_diarios.dropna(subset=["precio_spot_eur_mwh"]).assign(mes=lambda d: _mes(d["fecha"]))
    resumen = datos.groupby("mes")["precio_spot_eur_mwh"].agg(["mean", "count"])
    dias_mes = resumen.index.days_in_month
    en_curso = pd.Timestamp(hoy or dt.date.today()).to_period("M").to_timestamp()
    completos = (resumen["count"] >= dias_mes) & (resumen.index < en_curso)
    return resumen.loc[completos, "mean"].rename("precio_eur_mwh")


def resumen_precio_real(mensual: pd.Series) -> dict[str, Any]:
    """Precio de la luz observado: último mes, media de 12 meses y sus extremos históricos (€/MWh).

    Args:
        mensual: salida de `serie_precio_mensual`.

    Returns:
        `historia` (últimos 36 meses), `desde` y `ultimo_mes` (AAAA-MM), `ultimo_mes_valor`, `media_12m` y `minimo_12m` /
        `maximo_12m`: la media de 12 meses seguidos más barata y más cara, con su periodo. Las medias solo usan ventanas
        con los 12 meses completos.

    Raises:
        ValueError: si no hay 12 meses seguidos con dato.
    """
    serie = mensual.sort_index()
    continua = serie.reindex(pd.date_range(serie.index.min(), serie.index.max(), freq="MS"))
    medias = continua.rolling(12, min_periods=12).mean().dropna()
    if medias.empty:
        raise ValueError("No hay 12 meses seguidos con precio de la luz")

    def mes(momento: pd.Timestamp) -> str:
        return momento.strftime("%Y-%m")

    def extremo(fin: pd.Timestamp) -> dict[str, Any]:
        return {"valor": round(float(medias[fin]), 2), "desde": mes(fin - pd.DateOffset(months=11)), "hasta": mes(fin)}

    return {
        "unidad": "€/MWh",
        "desde": mes(serie.index[0]),
        "historia": [{"mes": mes(i), "valor": round(float(v), 2)} for i, v in serie.iloc[-MESES_HISTORIA:].items()],
        "ultimo_mes": mes(serie.index[-1]),
        "ultimo_mes_valor": round(float(serie.iloc[-1]), 2),
        "media_12m": round(float(medias.iloc[-1]), 2),
        "media_12m_hasta": mes(medias.index[-1]),
        "minimo_12m": extremo(medias.idxmin()),
        "maximo_12m": extremo(medias.idxmax()),
    }


def serie_reserva_nacional(reservas: pd.DataFrame) -> pd.Series:
    """Reserva hídrica nacional (% de la capacidad) por mes: suma de volúmenes / suma de capacidades de los ámbitos.

    Solo cuenta los meses con todos los ámbitos (si falta alguno, el total no es comparable).
    """
    datos = reservas.assign(mes=_mes(reservas["mes"]))
    total = datos.groupby("mes").agg(
        ambitos=("ambito", "nunique"),
        volumen=("volumen_hm3_media_mes", "sum"),
        capacidad=("capacidad_hm3_media_mes", "sum"),
    )
    completos = total["ambitos"] == total["ambitos"].max()
    return (total.loc[completos, "volumen"] / total.loc[completos, "capacidad"] * 100).rename("reserva_nacional_pct")
