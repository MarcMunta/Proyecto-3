"""PUE del simulador frente al PUE que publican los operadores (`config/pue_publicado.csv`).

El PUE (energía total ÷ energía de los equipos) decide la factura de la luz. El simulador usaba el mismo valor de partida
para todos los tipos de CPD (1,45 a 15 °C, refrigeración por aire). Los datos publicados dicen que la hiperescala gasta
bastante menos, así que `tipos_cpd` fija su PUE con ellos:

- `pue_base` = media de AWS en Europa en 2025 (1,11);
- `pue_por_grado` = pendiente de la regresión lineal del PUE de 32 centros de Google sobre la temperatura media de su
  ciudad (NASA POWER, climatología), redondeada a milésimas.

Límites: los operadores publican su propio dato, sin auditoría pública; ninguno da el de un campus en España. Para edge
no hay dato publicado y se mantiene la heurística.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from cpd.config import RUTA_RAIZ, cargar_settings
from cpd.simulator import pue_estimado

RUTA_PUBLICADO: Path = RUTA_RAIZ / "config" / "pue_publicado.csv"
TIPO_CORREGIDO: str = "hiperescala"


def leer_publicado(ruta: Path = RUTA_PUBLICADO) -> pd.DataFrame:
    """PUE publicados: operador, centro, pais (ISO-2), periodo, pue, temp_media_c (°C), ambito (centro, region o media) y fuente."""
    return pd.read_csv(ruta, keep_default_na=False, na_values={"temp_media_c": [""]})


def ajustar_clima(centros: pd.DataFrame) -> dict[str, float]:
    """Regresión lineal PUE ~ temperatura media (°C): pendiente con su intervalo al 95 %, R², p y PUE a 15 °C."""
    r = stats.linregress(centros["temp_media_c"], centros["pue"])
    margen = float(stats.t.ppf(0.975, len(centros) - 2) * r.stderr)
    return {"n": int(len(centros)), "pendiente": float(r.slope), "inferior": float(r.slope - margen), "superior": float(r.slope + margen),
            "r2": float(r.rvalue**2), "p_valor": float(r.pvalue), "pue_15": float(r.intercept + 15 * r.slope)}


def resumen(publicado: pd.DataFrame | None = None, settings: dict[str, Any] | None = None) -> dict[str, Any]:
    """Comparación para la web: centros reales, medias publicadas, regresión con el clima y error antes y después.

    Returns:
        `centros`, `medias` (listas de filas), `ajuste` (ver `ajustar_clima`), `modelo` (base y pendiente de antes y de
        ahora) y `error_medio` (PUE del simulador − PUE real en los mismos centros, con la temperatura de cada uno).
    """
    publicado = leer_publicado() if publicado is None else publicado
    settings = cargar_settings() if settings is None else settings
    refrigeracion = settings["cpd_por_defecto"]["tipo_refrigeracion"]
    tipo = settings["tipos_cpd"]["tipos"][TIPO_CORREGIDO]
    centros = publicado[publicado["ambito"] == "centro"]
    variantes = {"antes": (None, None), "ahora": (tipo.get("pue_base"), tipo.get("pue_por_grado"))}
    error = {clave: float(np.mean([pue_estimado(t, refrigeracion, *v) - p for t, p in zip(centros["temp_media_c"], centros["pue"])]))
             for clave, v in variantes.items()}
    return {
        "centros": centros[["operador", "centro", "pais", "periodo", "pue", "temp_media_c", "fuente"]].to_dict("records"),
        "medias": publicado.loc[publicado["ambito"] != "centro", ["operador", "centro", "periodo", "pue", "fuente"]].to_dict("records"),
        "ajuste": {k: round(v, 4) for k, v in ajustar_clima(centros).items()},
        # Recta de cada versión: PUE a 5 °C y a 28 °C, para dibujarla junto a los centros reales.
        "modelo": {clave: [{"temp_c": t, "pue": round(pue_estimado(t, refrigeracion, *v), 3)} for t in (5, 15, 28)] for clave, v in variantes.items()},
        "error_medio": {k: round(v, 3) for k, v in error.items()},
    }
