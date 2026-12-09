"""Tests de cpd.fases: calendario de la vida del CPD, flujos por fase y significancia de cada factor en el tiempo."""

import numpy as np
import pandas as pd
import pytest

from cpd import fases as mf
from cpd.config import cargar_settings

FASES = mf.Fases(obra_anios=2, reparto_inversion=(0.4, 0.6), obreros_por_anio=(0.6, 1.0),
                 dieta_desplazado_eur_dia=50.0, arranque_ocupacion=(0.5, 0.75))
FINANZAS = {"ingresos_alquiler_eur": 60e6, "ingresos_energia_eur": 30e6, "opex_energia_eur": 40e6, "opex_agua_eur": 0.4e6,
            "opex_personal_eur": 2.7e6, "opex_mantenimiento_eur": 8.7e6, "opex_impuestos_eur": 2.2e6}
FLUJO_REGIMEN = 60e6 + 30e6 - 40e6 - 0.4e6 - 2.7e6 - 8.7e6 - 2.2e6


def test_la_configuracion_del_proyecto_es_valida():
    fases = mf.leer_fases(cargar_settings())
    assert fases is not None and fases.obra_anios == len(fases.reparto_inversion) == len(fases.obreros_por_anio)
    assert sum(fases.reparto_inversion) == pytest.approx(1)
    assert mf.leer_fases({}) is None
    with pytest.raises(ValueError):
        mf.leer_fases({"fases_cpd": {"obra_anios": 2, "reparto_inversion": [0.5, 0.4], "obreros_por_anio": [1, 1],
                                     "dieta_desplazado_eur_dia": 50}})


def test_calendario():
    anios = mf.calendario(FASES, 20)
    assert len(anios) == 22
    assert [a["fase"] for a in anios[:5]] == ["obra", "obra", "arranque", "arranque", "operacion"]
    assert anios[0]["etiqueta"] == "Obra 1" and anios[2]["etiqueta"] == "Año 1" and anios[-1]["t"] == 21


def test_obreros_desplazados():
    assert mf.obreros_desplazados(600, 5000, FASES) == [0.0, 0.0]
    assert mf.obreros_desplazados(600, 400, FASES) == [0.0, 200.0]  # 360 obreros el primer año caben; en el pico faltan 200
    assert mf.obreros_desplazados(600, None, FASES) == [0.0, 0.0]


def test_flujos_por_fase():
    f = mf.flujos_provincia(FINANZAS, FASES, inversion_eur=435e6, coste_suelo_eur=10e6, obreros_pico=600, disponibles=400,
                            ocupacion_final=0.85, vida_util_anos=20)
    assert len(f) == 22
    assert f[0] == pytest.approx(-0.4 * 435e6 - 10e6)                   # año 1 de obra: inversión y suelo
    assert f[1] == pytest.approx(-0.6 * 435e6 - 200 * 50 * 365)         # año 2: inversión y 200 obreros desplazados
    variable = 60e6 + 30e6 - 40e6 - 0.4e6
    assert f[2] == pytest.approx(0.5 / 0.85 * variable - (2.7e6 + 8.7e6 + 2.2e6))  # arranque al 50 %
    assert f[2] < f[3] < f[4]
    assert f[4:] == pytest.approx([FLUJO_REGIMEN] * 18)                 # operación: el flujo del simulador


def test_van_y_recuperacion():
    flujos = [-100.0, 30.0, 40.0, 50.0]
    assert mf.van_fases(flujos, 0.1) == pytest.approx(-100 + 30 / 1.1 + 40 / 1.21 + 50 / 1.331)
    assert mf.payback_fases(flujos) == pytest.approx(2 + 30 / 50)
    assert mf.payback_fases([-100.0, 10.0, 10.0]) is None


def test_la_mano_de_obra_pesa_en_la_obra_y_la_temperatura_en_la_operacion():
    rng = np.random.default_rng(0)
    codigos = [f"{i:02d}" for i in range(1, 41)]
    parados = pd.Series(rng.uniform(100, 3000, 40), index=codigos)
    temperatura = pd.Series(rng.uniform(8, 20, 40), index=codigos)
    filas = {}
    for c in codigos:
        fin = dict(FINANZAS, opex_energia_eur=30e6 + 1e6 * temperatura[c])  # más calor, más PUE, más factura
        filas[c] = mf.flujos_provincia(fin, FASES, 435e6, 0.0, 1500, parados[c], 0.85, 20)
    flujos = pd.DataFrame.from_dict(filas, orient="index")
    res = mf.importancia_por_anio(flujos, pd.DataFrame({"mano_obra": parados, "temperatura": temperatura}))
    obra, operacion = 1, 10
    assert res["factores"]["mano_obra"][obra]["significativo"] and res["factores"]["mano_obra"][obra]["r2_unico"] > 0.3
    assert not res["factores"]["temperatura"][obra]["significativo"]                 # en la obra el calor no cuenta
    assert res["factores"]["temperatura"][operacion]["significativo"]                # en la operación manda el calor
    assert not res["factores"]["mano_obra"][operacion]["significativo"]              # aunque vaya junto al calor
    assert res["r2"][operacion] == pytest.approx(1)
    constantes = pd.DataFrame({"a": [1.0] * 5, "b": [2.0] * 5}, index=list("abcde"))
    vacio = mf.importancia_por_anio(constantes, pd.DataFrame({"x": range(5)}, index=list("abcde")))
    assert vacio == {"r2": [None, None], "factores": {"x": [None, None]}}


def test_aporte_unico_no_premia_a_un_factor_que_solo_va_junto_a_otro():
    rng = np.random.default_rng(1)
    calor = pd.Series(rng.uniform(8, 20, 52))
    parecido = calor * 100 + pd.Series(rng.normal(0, 150, 52))   # muy correlacionado con el calor, pero no actúa
    y = 2e6 * calor + pd.Series(rng.normal(0, 1e6, 52))
    res = mf.aporte_unico(pd.DataFrame({"calor": calor, "parecido": parecido}), y)
    assert res["factores"]["calor"]["significativo"]
    assert not res["factores"]["parecido"]["significativo"]
    assert mf.aporte_unico(pd.DataFrame({"a": [1.0, 2.0]}), pd.Series([1.0, 2.0])) is None  # pocas filas


def test_los_obreros_que_faltan_solo_separan_provincias_en_la_obra():
    rng = np.random.default_rng(2)
    codigos = [f"{i:02d}" for i in range(1, 53)]
    parados = pd.Series(rng.uniform(100, 4000, 52), index=codigos)
    calor = pd.Series(rng.uniform(8, 20, 52), index=codigos)
    filas, faltan = {}, {}
    for c in codigos:
        fin = dict(FINANZAS, opex_energia_eur=30e6 + 1e6 * calor[c])
        filas[c] = mf.flujos_provincia(fin, FASES, 1305e6, 0.0, 3000, parados[c], 0.85, 20)
        faltan[c] = mf.obreros_desplazados(3000, parados[c], FASES) + [0.0] * 20
    flujos = pd.DataFrame.from_dict(filas, orient="index")
    res = mf.importancia_por_anio(flujos, pd.DataFrame({"temperatura": calor}),
                                  {"mano_obra": pd.DataFrame.from_dict(faltan, orient="index")})
    pico, operacion = res["factores"]["mano_obra"][1], res["factores"]["mano_obra"][10]
    assert pico["significativo"] and pico["r2_simple"] == pytest.approx(1)   # en el pico de obra, todo es mano de obra
    assert operacion is None                                                 # después vale 0 en todas: no separa
    assert not res["factores"]["temperatura"][1]["significativo"]
    assert res["factores"]["temperatura"][10]["r2_simple"] == pytest.approx(1)


def test_el_pue_previsto_cambia_la_factura_de_cada_anio_de_operacion():
    base = mf.flujos_provincia(FINANZAS, FASES, 435e6, 0.0, 600, 5000, 0.85, 20)
    calor = mf.flujos_provincia(FINANZAS, FASES, 435e6, 0.0, 600, 5000, 0.85, 20, escala_energia=[1.0] * 10 + [1.1] * 10)
    assert calor[:12] == pytest.approx(base[:12])                            # obra y diez primeros años iguales
    energia_neta = FINANZAS["ingresos_energia_eur"] - FINANZAS["opex_energia_eur"]
    assert calor[12] - base[12] == pytest.approx(0.1 * energia_neta)        # PUE un 10 % mayor: pierde un 10 % más
    assert calor[12] < base[12]
