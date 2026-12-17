"""Reglas sin datos del documento «Por qué A Coruña» (docs/presentacion/a-coruna/datos.py).

Son las mismas reglas que usan la web y ``frontend/scripts/simular_provincias.py``: orden de la lista, idoneidad,
clases por tercios, factor de anualidad del VAN y nota min-max. Se prueban con datos inventados para el test.
"""
import importlib.util
from pathlib import Path

import pytest

RUTA = Path(__file__).resolve().parents[1] / "docs" / "presentacion" / "a-coruna" / "datos.py"
_spec = importlib.util.spec_from_file_location("datos_por_que_a_coruna", RUTA)
datos = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(datos)


def test_orden_web_clase_primero_y_despues_van():
    filas = [
        {"nombre": "B", "clase": "media", "van": 9e6, "idoneidad": 90},
        {"nombre": "A", "clase": "alta", "van": 5e6, "idoneidad": 60},
        {"nombre": "C", "clase": "alta", "van": 6e6, "idoneidad": 50},
        {"nombre": "D", "clase": "no_rentable", "van": None, "idoneidad": 95},
    ]
    assert [f["nombre"] for f in datos.orden_web(filas)] == ["C", "A", "B", "D"]


def test_orden_web_desempata_por_idoneidad_y_nombre():
    filas = [
        {"nombre": "Z", "clase": "alta", "van": 1.0, "idoneidad": 70},
        {"nombre": "Y", "clase": "alta", "van": 1.0, "idoneidad": 80},
        {"nombre": "X", "clase": "alta", "van": 1.0, "idoneidad": 80},
    ]
    assert [f["nombre"] for f in datos.orden_web(filas)] == ["X", "Y", "Z"]


def test_idoneidad_colocation_e_ia():
    assert datos.idoneidad(58.7, 72.9, 76.6, 0.7, 0.0) == pytest.approx(0.7 * 58.7 + 0.3 * 72.9)
    assert datos.idoneidad(58.7, 71.9, 76.6, 0.0, 0.1) == pytest.approx(0.1 * 76.6 + 0.9 * 71.9)


@pytest.mark.parametrize("puesto, esperada", [(1, "alta"), (17, "alta"), (18, "media"), (33, "media"), (34, "baja"), (49, "baja")])
def test_clase_por_tercio_con_49_provincias(puesto, esperada):
    assert datos.clase_por_tercio(puesto, 49) == esperada


def test_clase_por_tercio_topes_de_red_y_obra():
    assert datos.clase_por_tercio(1, 50, red_ok=False) == "baja"
    assert datos.clase_por_tercio(1, 50, obra_ok=False) == "baja"
    assert datos.clase_por_tercio(25, 50) == "media"


def test_factor_anualidad_coincide_con_la_formula_cerrada():
    tasa, anos = 0.07, 20
    assert datos.factor_anualidad(tasa, anos) == pytest.approx((1 - (1 + tasa) ** -anos) / tasa)
    assert datos.factor_anualidad(tasa, anos) == pytest.approx(10.594, abs=1e-3)


def test_normalizar_min_max_y_sentido():
    assert datos.normalizar(5, 0, 10, 1) == pytest.approx(50)
    assert datos.normalizar(2, 0, 10, -1) == pytest.approx(80)
    assert datos.normalizar(7, 7, 7, -1) == 100.0


# --- Diapositiva Full HD (docs/presentacion/a-coruna/resumen.py) ---------------------------------------------------

RUTA_RESUMEN = RUTA.with_name("resumen.py")
_spec_r = importlib.util.spec_from_file_location("resumen_por_que_a_coruna", RUTA_RESUMEN)
resumen = importlib.util.module_from_spec(_spec_r)
_spec_r.loader.exec_module(resumen)


def test_formato_espanol_de_la_diapositiva():
    assert resumen.es(6326057.4) == "6.326.057"
    assert resumen.es(-1.0792, 2) == "−1,08"
    assert resumen.es(-0.001, 2) == "0,00"
    assert resumen.meur(6326057) == "6,33 M€"


def test_grafico_luz_devuelve_la_pendiente_de_la_recta():
    # VAN = 100 − 1,08 × precio (M€): la pendiente sale exacta y el SVG marca el precio usado
    puntos = [("usado", 80.0, (100 - 1.08 * 80) * 1e6), ("mínimo", 30.0, (100 - 1.08 * 30) * 1e6),
              ("máximo", 190.0, (100 - 1.08 * 190) * 1e6)]
    dibujo, pendiente = resumen.grafico_luz(puntos, 80.0, 100 / 1.08)
    assert pendiente == pytest.approx(-1.08)
    assert dibujo.startswith("<svg") and "usado" in dibujo


def test_grafico_luz_se_para_si_el_van_no_es_lineal():
    puntos = [("usado", 80.0, 10e6), ("mínimo", 30.0, 60e6), ("máximo", 190.0, 50e6)]
    with pytest.raises(ValueError):
        resumen.grafico_luz(puntos, 80.0, 90.0)
