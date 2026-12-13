"""Tests de las zonas con terremotos (cpd.modelos.sismico). Datos sintéticos, sin red."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from cpd.fuentes.sismicidad import tabla_terremotos
from cpd.modelos import sismico as ss
from cpd.modelos.__main__ import RUTA_SALIDAS

CAJAS = ((36.0, 39.0, -5.0, -2.0),)  # 12 × 12 celdas
PROVINCIAS = {"18": box(-5, 36, -3.5, 39), "29": box(-3.5, 36, -2, 39), "51": box(-3.51, 37.0, -3.49, 37.02)}


@pytest.fixture(scope="module")
def terremotos() -> pd.DataFrame:
    """DEMO sintético: nueve años con casi todos los terremotos alrededor de un punto y alguno suelto."""
    rng = np.random.default_rng(1)
    n = 700
    foco = rng.random(n) < 0.85
    lat = np.where(foco, rng.normal(36.8, 0.25, n), rng.uniform(36, 39, n))
    lon = np.where(foco, rng.normal(-4.2, 0.25, n), rng.uniform(-5, -2, n))
    dias = pd.Timestamp("2016-01-01") + pd.to_timedelta(rng.integers(0, 9 * 365, n), unit="D")
    return pd.DataFrame({"id": [f"e{i}" for i in range(n)], "fecha": dias.strftime("%Y-%m-%d"), "lat": lat.clip(36, 38.99), "lon": lon.clip(-5, -2.01),
                         "magnitud": rng.choice([2.4, 3.1, 3.5, 4.2], n, p=[0.3, 0.4, 0.2, 0.1])})


@pytest.fixture(scope="module")
def resultado(terremotos) -> dict:
    peligrosidad = pd.DataFrame({"codigo_provincia": ["18", "29", "51"], "aceleracion_sismica_max_g": [0.2, 0.1, 0.05]})
    nombres = pd.DataFrame({"codigo_provincia": ["18", "29", "51"], "provincia": ["Granada", "Málaga", "Ceuta"]})
    return ss.ejecutar(terremotos, PROVINCIAS, peligrosidad, nombres, CAJAS)


def test_tabla_de_terremotos_ordena_y_quita_los_incompletos():
    crudo = pd.DataFrame({"id": ["b", "a", "c"], "tiempo": ["2020-01-02T23:59:59.1Z", "2020-01-01T10:00:00Z", "2020-01-03T00:00:00Z"],
                          "lat": [37.0, 36.0, None], "lon": [-4.0, -3.0, -2.0], "magnitud": [3.0, 2.0, 4.0], "otra": 1})
    t = tabla_terremotos(crudo)
    assert list(t.columns) == ["id", "fecha", "lat", "lon", "magnitud"]
    assert t["id"].tolist() == ["a", "b"] and t["fecha"].tolist() == ["2020-01-01", "2020-01-02"]
    assert tabla_terremotos(pd.DataFrame()).empty


def test_la_rejilla_reparte_cada_celda_y_no_pierde_provincias_pequenas():
    r = ss.construir_rejilla(PROVINCIAS, CAJAS)
    assert len(r.celdas) == 12 * 12 and r.celdas["celda"].is_unique
    dos = r.reparto[r.reparto["codigo_provincia"] != "51"]
    assert dos["fraccion"].sum() == pytest.approx(144)  # las dos grandes cubren toda la caja
    pequena = r.reparto[r.reparto["codigo_provincia"] == "51"]
    assert (pequena["fraccion"] < ss.FRACCION_MINIMA).all()
    assert pequena.loc[pequena["fraccion"].idxmax(), "celda"] in set(r.celdas["celda"][r.espanolas])


def test_las_ventanas_son_de_doce_meses_y_se_quita_la_incompleta():
    dias = pd.date_range("2020-01-01", "2022-06-30", freq="D")
    t = pd.DataFrame({"fecha": dias, "lat": 37.0, "lon": -4.0, "magnitud": 3.0})
    v, fin = ss.ventanas(t)
    assert fin == pd.Timestamp("2022-07-01")
    assert v.groupby("ventana").size().to_dict() == {-1: 365, 0: 365}  # los 182 días primeros no hacen un año
    assert v.loc[v["ventana"] == 0, "fecha"].min() == fin - pd.Timedelta(days=365)
    assert ss.ventanas(t.assign(magnitud=2.9))[0].empty


def test_el_panel_solo_usa_terremotos_anteriores(terremotos):
    """Si se borran los terremotos de una ventana y de las siguientes, las variables de esa ventana no cambian."""
    r = ss.construir_rejilla(PROVINCIAS, CAJAS)
    eventos, _ = ss.ventanas(terremotos)
    objetivo = -2
    columnas = list(ss.VARIABLES)
    a = ss.panel(r, eventos)
    antes = a[a["ventana"] == objetivo].reset_index(drop=True)
    b = ss.panel(r, eventos[eventos["ventana"] < objetivo])
    despues = b[b["ventana"] == objetivo].reset_index(drop=True)
    pd.testing.assert_frame_equal(antes[columnas], despues[columnas])
    assert antes["objetivo"].sum() > 0 and despues["objetivo"].sum() == 0
    assert a.loc[a["ventana"] == 1, "objetivo"].isna().all()  # la previsión no tiene respuesta
    assert a[columnas].notna().all().all()


def test_aprende_donde_tiembla(resultado):
    r = resultado["resumen"]
    prueba = resultado["metricas"].query("particion == 'test'").set_index("modelo")
    assert prueba.at[r["modelo"], "roc_auc"] > 0.75
    celdas = resultado["celdas"]
    cerca = (celdas["lat"] - 36.8).abs().lt(0.3) & (celdas["lon"] + 4.2).abs().lt(0.3)
    assert celdas.loc[cerca, "prob"].mean() > 3 * celdas.loc[~cerca, "prob"].mean()
    assert celdas["prob"].between(0, 1).all() and celdas["prob_prueba"].between(0, 1).all()


def test_el_contraste_cuenta_ventanas_y_no_celdas(resultado):
    validacion = [v for v in resultado["resumen"]["ventanas"] if v["particion"] == "validacion"]
    assert resultado["contraste"]["n"] == len(validacion)
    assert resultado["contraste"]["referencia"] in ss.REFERENCIAS


def test_la_probabilidad_de_la_provincia_se_calcula_a_mano():
    """Dos celdas, una compartida a medias: 1 − (1 − 0,2)·(1 − 0,5·0,4)."""
    reparto = pd.DataFrame({"celda": [1, 2, 2], "codigo_provincia": ["01", "01", "02"], "fraccion": [1.0, 0.5, 0.5]})
    rejilla = ss.Rejilla(pd.DataFrame({"celda": [1, 2], "lat": 0.0, "lon": 0.0, "suelo_espanol": 1.0}), reparto)
    p = ss.por_provincia(rejilla, pd.DataFrame({"celda": [1, 2], "m": [0.2, 0.4]}), "m").set_index("codigo_provincia")
    assert p.at["01", "prob"] == pytest.approx(1 - 0.8 * 0.8)
    assert p.at["02", "prob"] == pytest.approx(0.2)
    assert (p["pct_tranquila"] == 0).all()


def test_lo_publicado_es_coherente():
    """El mapa real (si está generado): 52 provincias, cada probabilidad entre 0 y 100 y la captura cuadra con las celdas."""
    ruta = RUTA_SALIDAS / "sismico.json"
    if not ruta.exists():
        pytest.skip("falta data/curated/modelos/sismico.json (python -m cpd.modelos --solo sismico)")
    r = json.loads(ruta.read_text(encoding="utf-8"))
    assert len(r["provincias"]) == 52 and len(r["celdas"]) == r["datos"]["celdas_espana"]
    celdas = pd.DataFrame(r["celdas"], columns=["lat", "lon", "prueba", "hubo", "prob"])
    assert celdas[["prueba", "prob"]].stack().between(0, 100).all()
    captura = 100 * celdas.nlargest(r["tope"], "prueba")["hubo"].sum() / celdas["hubo"].sum()
    publicada = next(m for m in r["metricas"] if m["modelo"] == r["modelo"] and m["particion"] == "test")
    assert captura == pytest.approx(publicada["captura_top_pct"], abs=3)  # las celdas van redondeadas a 0,1 puntos
