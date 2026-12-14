"""Tests de las fichas técnicas de los modelos (cpd.modelos.fichas)."""

from __future__ import annotations

import pandas as pd
import pytest

from cpd.modelos import fichas


def test_periodo_se_mide_en_la_tabla_y_no_cuenta_repetidos_del_panel(tmp_path):
    """En el panel, el dato de la comunidad se repite en cada provincia: se cuenta una vez por mes y comunidad."""
    panel = pd.DataFrame({
        "mes": pd.to_datetime(["2020-01-01", "2020-01-01", "2020-02-01", "2020-02-01", "2020-03-01"]),
        "codigo_provincia": ["08", "17", "08", "17", "08"],
        "codigo_ccaa": ["09", "09", "09", "09", "09"],
        "demanda_ccaa_mwh": [10.0, 10.0, 12.0, 12.0, None],
    })
    panel.to_csv(tmp_path / "panel_provincia_mes.csv", index=False)
    dato = {"tabla": "panel", "columna": "demanda_ccaa_mwh", "fecha": "mes", "serie": "codigo_ccaa"}
    p = fichas.periodo(dato, tmp_path)
    assert p == {"observaciones": 2, "series": 1, "desde": "2020-01", "hasta": "2020-02"}


def test_periodo_anual_y_tabla_que_falta(tmp_path):
    (tmp_path / "tablas").mkdir()
    pd.DataFrame({"codigo_provincia": ["01", "02", "01"], "anio": [2015, 2016, 2024], "n": [1, 0, 2]}).to_csv(
        tmp_path / "tablas" / "sismos.csv", index=False)
    p = fichas.periodo({"tabla": "sismos", "columna": "n", "fecha": "anio", "serie": "codigo_provincia"}, tmp_path)
    assert p == {"observaciones": 3, "series": 2, "desde": "2015", "hasta": "2024"}
    assert fichas.periodo({"tabla": "no_existe", "columna": "x", "fecha": None, "serie": None}, tmp_path) == {}


def test_sin_la_tabla_se_usa_el_periodo_medido_al_entrenar(tmp_path):
    """La copia pública de los datos no lleva `terremotos`: su ficha conserva el periodo con el que se entrenó."""
    def datos_sismico():
        return next(f for f in fichas.construir(tmp_path)["fichas"] if f["id"] == "sismico")["datos"][0]

    (tmp_path / "tablas").mkdir()
    tabla = tmp_path / "tablas" / "terremotos.csv"
    pd.DataFrame({"fecha": ["2015-01-03", "2026-11-13"], "magnitud": [2.0, 3.1]}).to_csv(tabla, index=False)
    fichas.escribir(tmp_path, tmp_path / "modelos" / "fichas_modelos.json")
    con_tabla = datos_sismico()
    assert (con_tabla["observaciones"], con_tabla["desde"], con_tabla["hasta"]) == (2, "2015-01", "2026-11")
    tabla.unlink()
    assert datos_sismico() == con_tabla


def test_candidatos_marcan_el_elegido_y_ordenan_por_validacion(tmp_path):
    pd.DataFrame({
        "modelo": ["a", "a", "b", "b", "combinacion", "combinacion"],
        "particion": ["validacion", "test"] * 3,
        "acierto_pct": [80.0, 70.0, 90.0, 85.0, 88.0, 86.0],
    }).to_csv(tmp_path / "anual_metricas_x.csv", index=False)
    c = fichas.candidatos(("anual", "x"), "combinacion", ["b", "a"], tmp_path)
    assert [f["modelo"] for f in c] == ["combinacion", "b", "a"]  # el elegido primero; luego por validación
    assert c[0]["elegido"] and not c[1]["elegido"] and c[1]["en_combinacion"]
    assert c[1] == {"modelo": "b", "validacion": 90.0, "prueba": 85.0, "elegido": False, "en_combinacion": True}
    assert fichas.candidatos(("anual", "no_existe"), None, [], tmp_path) == []


def test_texto_prevision_sigue_al_modelo_que_se_usa():
    """El «Cálculo» de la ficha dice el modelo publicado: la combinación, el elegido solo o la referencia."""
    assert fichas.texto_prevision("combinacion", None) == "Previsión = media de las previsiones de los modelos combinados"
    assert fichas.texto_prevision("ets", {"usa_referencia": False, "referencia": "estacional"}) == (
        "Previsión = la del modelo elegido, sin combinar: ETS (Holt-Winters amortiguado)")
    # Si no supera a la referencia con significación, se publica la referencia.
    assert fichas.texto_prevision("ets", {"usa_referencia": True, "referencia": "estacional"}).endswith(
        "Mismo mes del año anterior (estacional)")
    assert fichas.texto_prevision(None, None) == "Previsión = la del modelo elegido con la validación"


def test_ninguna_ficha_publica_la_marca_de_prevision():
    for ficha in fichas.construir()["fichas"]:
        assert fichas.PREVISION_ELEGIDO not in ficha["calculo"], ficha["id"]


def test_catalogo_cubre_todas_las_filas_de_la_tabla_de_acierto():
    """Cada fila del control de acierto tiene su ficha (y solo una), para que el panel explique todos los modelos."""
    ruta = fichas.CURADO / "modelos" / "control_acierto.csv"
    if not ruta.exists():
        pytest.skip("falta data/curated/modelos/control_acierto.csv (ejecuta python -m cpd.modelos)")
    filas = [f for ficha in fichas.CATALOGO for f in ficha["filas"]]
    assert len(filas) == len(set(filas))
    assert set(pd.read_csv(ruta)["modelo"]) <= set(filas)


def test_catalogo_usos_validos_y_ids_unicos():
    ids = [f["id"] for f in fichas.CATALOGO]
    assert len(ids) == len(set(ids))
    for f in fichas.CATALOGO:
        assert f["uso"] in fichas.USOS
        assert f["datos"], f["id"]
        assert f["pregunta"].startswith("¿") and f["pregunta"].endswith("?")
