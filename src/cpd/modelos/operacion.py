"""Operación del CPD de referencia a 1 año por provincia (objetivo A3: sostenibilidad operativa).

Encadena la temperatura prevista con las fórmulas del simulador (`cpd.simulator`):
- temperatura media de los 12 meses (provincia) → PUE (`pue_estimado`) → consumo anual (MWh);
- % renovable **real** de los últimos 12 meses (comunidad) → emisiones (t CO2) si el CPD se abastece con el mix de
  generación de su comunidad: consumo × (1 − % renovable) × factor de emisión del MWh no renovable.

Limitación: el mercado eléctrico es único y una comunidad que exporta no «vende» su propio mix; usar el mix de
generación de la comunidad es una aproximación (recomendación, no viene de clase).

Validación de punta a punta: en los orígenes de validación de la temperatura se calcula el consumo del año siguiente con
la temperatura prevista y con la real, y se mide el acierto (100 − WAPE) de ese total.
"""

from __future__ import annotations

from typing import Any

import pandas as pd

from cpd import simulator as sim
from cpd.modelos.anual import HORIZONTE
from cpd.modelos.metricas import acierto_pct


def operacion_anual(temp_media_c: float, pct_renovable: float, params: sim.CPDParams, factor_emision_t_mwh: float) -> dict[str, float]:
    """PUE, consumo (MWh/año), emisiones (t CO2/año) y agua (m³/año) del CPD con una temperatura media anual (°C) y un
    % renovable (0-100) del mix con el que se abastece."""
    pue = sim.pue_estimado(temp_media_c, params.tipo_refrigeracion)
    consumo = sim.consumo_anual_mwh(params.potencia_ti_mw, params.factor_carga, pue)
    return {
        "pue": pue,
        "consumo_mwh": consumo,
        "emisiones_t": sim.co2_t(consumo, pct_renovable / 100, factor_emision_t_mwh),
        "agua_m3": sim.agua_m3_anual(params.potencia_ti_mw, params.factor_carga, params.wue_l_kwh),
    }


def _medias_anuales(resultado: dict[str, Any], particion: str) -> pd.DataFrame:
    """Media de los 12 meses previstos y reales del modelo elegido, por (serie, origen)."""
    pred = resultado["predicciones"]
    pred = pred[(pred["modelo"] == resultado["elegido"]) & (pred["particion"] == particion)]
    medias = pred.groupby(["serie", "origen"]).agg(prevision=("prevision", "mean"), real=("real", "mean"), n=("real", "size"))
    return medias[medias["n"] == HORIZONTE].drop(columns="n").reset_index()


def backtesting(res_temperatura: dict[str, Any], params: sim.CPDParams) -> dict[str, Any]:
    """Consumo del año siguiente con la temperatura prevista y con la real, en los orígenes de validación.

    Returns:
        `detalle` (provincia × origen, MWh), `acierto_consumo` (100 − WAPE, %), `origenes` (nº) y `provincias` (nº).
    """
    temp = _medias_anuales(res_temperatura, "validacion")
    consumo = lambda t: operacion_anual(float(t), 0.0, params, 0.0)["consumo_mwh"]  # noqa: E731
    detalle = pd.DataFrame(
        {
            "provincia": temp["serie"], "origen": temp["origen"],
            "consumo_prev_mwh": [consumo(t) for t in temp["prevision"]],
            "consumo_real_mwh": [consumo(t) for t in temp["real"]],
        }
    )
    return {
        "detalle": detalle,
        "acierto_consumo": acierto_pct(detalle["consumo_real_mwh"], detalle["consumo_prev_mwh"]),
        "origenes": int(detalle["origen"].nunique()),
        "provincias": int(detalle["provincia"].nunique()),
    }


def prevision(
    temperatura: dict[str, dict[str, Any]],
    pct_renovable: dict[str, float],
    ccaa_de: dict[str, str],
    params: sim.CPDParams,
    factor_emision_t_mwh: float,
) -> pd.DataFrame:
    """Operación del CPD con el clima del último año (real) y con el de los 12 meses siguientes (previsto).

    Args:
        temperatura: `previsiones_1_anio.json["temperatura"]["provincias"]` (media_12m_actual, media_prevista en °C).
        pct_renovable: comunidad → % renovable real de su generación en los últimos 12 meses.
        ccaa_de: provincia → comunidad.

    Returns:
        Una fila por provincia con PUE, consumo, emisiones y agua del último año y previstos. Las comunidades sin
        serie de % renovable (Ceuta: siempre 0 %) se calculan con 0 % renovable, que es su dato real.
    """
    filas = []
    for provincia, t in temperatura.items():
        renovable = float(pct_renovable.get(ccaa_de.get(provincia, ""), 0.0))
        actual = operacion_anual(t["media_12m_actual"], renovable, params, factor_emision_t_mwh)
        prevista = operacion_anual(t["media_prevista"], renovable, params, factor_emision_t_mwh)
        filas.append(
            {
                "codigo_provincia": provincia,
                **{f"{k}_actual": v for k, v in actual.items()},
                **{f"{k}_previsto": v for k, v in prevista.items()},
            }
        )
    return pd.DataFrame(filas)
