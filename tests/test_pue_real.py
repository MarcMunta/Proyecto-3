"""Tests de la comparación del PUE del simulador con el que publican los operadores (cpd.modelos.pue_real)."""

from __future__ import annotations

import pandas as pd
import pytest

from cpd.config import cargar_settings
from cpd.modelos import pue_real


def test_tabla_publicada_completa_y_con_fuente():
    t = pue_real.leer_publicado()
    assert t["pue"].between(1.0, 2.0).all()
    assert t["fuente"].str.startswith("https://").all()  # ningún dato sin fuente (R-2)
    centros = t[t["ambito"] == "centro"]
    assert len(centros) == 32 and centros["temp_media_c"].notna().all()


def test_ajustar_clima_recupera_una_recta_conocida():
    t = pd.DataFrame({"temp_media_c": [5.0, 10.0, 15.0, 20.0, 25.0], "pue": [1.06, 1.081, 1.099, 1.12, 1.14]})
    a = pue_real.ajustar_clima(t)
    assert a["pendiente"] == pytest.approx(0.004, abs=1e-4) and a["pue_15"] == pytest.approx(1.10, abs=1e-3)
    assert a["inferior"] < a["pendiente"] < a["superior"] and a["n"] == 5


def test_el_pue_de_hiperescala_e_ia_sale_de_los_datos_publicados():
    """La configuración usa la media de AWS en Europa y la pendiente de la regresión con los centros de Google."""
    publicado = pue_real.leer_publicado()
    tipos = cargar_settings()["tipos_cpd"]["tipos"]
    aws = publicado[(publicado["operador"] == "AWS") & (publicado["ambito"] == "media")]["pue"].iloc[0]
    ajuste = pue_real.ajustar_clima(publicado[publicado["ambito"] == "centro"])
    for clave in ("hiperescala", "ia"):
        assert tipos[clave]["pue_base"] == aws
        assert tipos[clave]["pue_por_grado"] == round(ajuste["pendiente"], 3)
    assert "pue_base" not in tipos["colocation"] and "pue_base" not in tipos["edge"]


def test_resumen_el_pue_corregido_yerra_mucho_menos():
    r = pue_real.resumen()
    assert abs(r["error_medio"]["ahora"]) < 0.03 < 0.3 < r["error_medio"]["antes"]
    assert [p["pue"] for p in r["modelo"]["ahora"]] == [1.08, 1.11, 1.149]
    assert all(m["fuente"] for m in r["medias"])
