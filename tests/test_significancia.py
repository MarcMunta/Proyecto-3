"""Tests de cpd.modelos.significancia: Diebold-Mariano, Mann-Whitney, regresión lineal y el fichero de contrastes."""

import math

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from cpd.modelos import significancia as sig


def test_referencia_por_orden_de_preferencia():
    assert sig.referencia_de(["ets", "naive", "estacional"], "ets") == "estacional"
    assert sig.referencia_de(["combinacion", "sin_cambio"], "combinacion") == "sin_cambio"
    assert sig.referencia_de(["logistica", "mayoritaria"], "logistica") == "mayoritaria"
    assert sig.referencia_de(["ets", "ridge"], "ets") is None
    assert sig.referencia_de(["estacional", "naive"], "estacional") == "naive"  # nunca contra sí mismo


def test_diebold_mariano_coincide_con_el_calculo_a_mano():
    # d = referencia − modelo = 1..5; h = 1 → varianza sin rezagos = 2; DM = 3 / √(2/5); HLN = √((5+1−2)/5).
    res = sig.diebold_mariano([0, 0, 0, 0, 0], [1, 2, 3, 4, 5], horizonte=1)
    esperado = 3 / math.sqrt(2 / 5) * math.sqrt(0.8)
    assert res["estadistico"] == pytest.approx(esperado)
    assert res["p_valor"] == pytest.approx(stats.t.sf(esperado, df=4))
    assert res["n"] == 5 and res["diferencia_media"] == pytest.approx(3)


def test_diebold_mariano_casos_sin_contraste():
    assert sig.diebold_mariano([1, 2], [2, 3], 1) is None  # menos de 3 orígenes
    assert sig.diebold_mariano([1, 1, 1, 1], [2, 2, 2, 2], 1) is None  # diferencia constante: varianza 0
    assert sig.diebold_mariano(range(5), np.arange(5) + np.array([1, 3, 0, 2, 5]), 12) is None  # pocos orígenes para h


def test_diebold_mariano_distingue_mejora_real_de_ruido():
    rng = np.random.default_rng(0)
    referencia = rng.uniform(5, 10, 40)
    mejor = sig.diebold_mariano(referencia * 0.6 + rng.normal(0, 0.3, 40), referencia, horizonte=3)
    igual = sig.diebold_mariano(referencia + rng.normal(0, 1, 40), referencia, horizonte=3)
    assert mejor["p_valor"] < 0.01
    assert igual["p_valor"] > 0.05


def _backtesting(factor_error_modelo: float, semilla: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(semilla)
    filas = []
    for origen in pd.date_range("2022-01-01", periods=24, freq="MS"):
        for h in range(1, 13):
            real = 100 + rng.normal(0, 5)
            error = rng.normal(0, 10)
            comun = {"serie": "01", "origen": origen, "horizonte_meses": h, "mes": origen + pd.DateOffset(months=h),
                     "particion": "validacion", "real": real}
            filas.append({**comun, "modelo": "estacional", "prevision": real + error})
            filas.append({**comun, "modelo": "ets", "prevision": real + factor_error_modelo * error})
    return pd.DataFrame(filas)


def test_contraste_backtesting_modelo_claramente_mejor():
    res = sig.contraste_backtesting(_backtesting(0.4), "ets")
    assert res["referencia"] == "estacional"
    assert res["n"] == 24 and res["horizonte"] == 12
    assert res["significativo"] is True and res["p_valor"] < 0.05
    assert res["mejora_pct"] == pytest.approx(60, abs=0.5)  # el error es el 40 % del de la referencia


def test_contraste_backtesting_sin_referencia_o_sin_elegido():
    datos = _backtesting(0.4)
    assert sig.contraste_backtesting(datos[datos["modelo"] == "ets"], "ets") is None
    assert sig.contraste_backtesting(datos, "ridge") is None


def test_contraste_clasificador():
    perfecto = sig.contraste_clasificador([0] * 10 + [1] * 10, list(np.linspace(0, 0.4, 10)) + list(np.linspace(0.6, 1, 10)))
    assert perfecto["estadistico"] == pytest.approx(1.0)
    assert perfecto["significativo"] is True and perfecto["positivos"] == 10
    azar = sig.contraste_clasificador([0, 1] * 10, [0.5] * 20)
    assert azar["estadistico"] == pytest.approx(0.5) and azar["significativo"] is False
    assert sig.contraste_clasificador([1, 1, 1], [0.2, 0.5, 0.9]) is None  # falta una clase


def test_regresion_lineal():
    x = np.arange(10.0)
    exacta = sig.regresion_lineal(x, 2 * x + 1)
    assert exacta["pendiente"] == pytest.approx(2) and exacta["ordenada"] == pytest.approx(1)
    assert exacta["r2"] == pytest.approx(1) and exacta["significativo"] is True
    rng = np.random.default_rng(3)
    ruido = sig.regresion_lineal(rng.normal(size=52), rng.normal(size=52))
    assert ruido["ic95"][0] < ruido["pendiente"] < ruido["ic95"][1]
    assert sig.regresion_lineal([5, 5, 5, 5], [1, 2, 3, 4]) is None  # x constante (dato nacional)
    assert sig.regresion_lineal([1, np.nan, 3, 4, 5], [2, 4, np.nan, 8, 10])["n"] == 3  # solo pares completos


def test_regresion_controlada_separa_la_causa_comun():
    """Si el VAN solo depende de la temperatura y `x` se mueve con ella, la regresión simple sale significativa,
    pero con la misma temperatura la pendiente de `x` deja de serlo."""
    rng = np.random.default_rng(7)
    temp = rng.normal(15, 2, size=52)
    x = 0.5 * temp + rng.normal(0, 0.5, size=52)  # asociada a la temperatura, sin efecto propio
    van = 100 - 4 * temp + rng.normal(0, 0.3, size=52)
    assert sig.regresion_lineal(x, van)["significativo"] is True
    controlada = sig.regresion_controlada(x, van, temp)
    assert controlada["n"] == 52 and controlada["significativo"] is False
    assert controlada["ic95"][0] < 0 < controlada["ic95"][1]
    # Con efecto propio de x, sigue siendo significativa y recupera la pendiente.
    con_efecto = sig.regresion_controlada(x, van + 3 * x, temp)
    assert con_efecto["significativo"] is True and con_efecto["pendiente"] == pytest.approx(3, abs=0.3)
    assert sig.regresion_controlada(temp, van, temp) is None  # x es el propio control: no se puede separar
    # El VAN es una función exacta de la temperatura: con ella fija no cambia, sin p-valor de ruido numérico.
    exacta = sig.regresion_controlada(x, 100 - 4 * temp, temp)
    assert exacta == {"n": 52, "pendiente": 0.0, "p_valor": 1.0, "ic95": [0.0, 0.0], "significativo": False, "exacta": True}
    assert controlada["exacta"] is False
    assert sig.regresion_controlada([1, 2, 3], [1, 2, 3], [3, 1, 2]) is None  # menos de 4 puntos


def test_guardar_y_leer(tmp_path):
    sig.guardar("anual/precio", {"p_valor": 0.01}, tmp_path)
    sig.guardar("prob_cpd", {"p_valor": 0.2}, tmp_path)
    sig.guardar("anual/precio", {"p_valor": 0.03}, tmp_path)
    assert sig.leer(tmp_path) == {"anual/precio": {"p_valor": 0.03}, "prob_cpd": {"p_valor": 0.2}}
    sig.guardar("prob_cpd", None, tmp_path)
    assert list(sig.leer(tmp_path)) == ["anual/precio"]
    assert sig.leer(tmp_path / "no_existe") == {}


def test_regla_o_significativo_o_la_referencia():
    claro = _backtesting(0.4)
    usado, contraste = sig.elegir_con_significancia(claro, "ets", 12, columna_horizonte="horizonte_meses")
    assert usado == "ets" and contraste["usa_referencia"] is False and contraste["candidato"] == "ets"
    assert contraste["a_un_paso"]["n"] == 24  # contraste a 1 mes: un punto por origen, sin solapes

    # Error independiente y de la misma escala que la referencia: no se puede demostrar que mejore.
    dudoso = _backtesting(1.0, semilla=4)
    es_ets = dudoso["modelo"] == "ets"
    dudoso.loc[es_ets, "prevision"] = dudoso.loc[es_ets, "real"] + np.random.default_rng(9).normal(0, 10, es_ets.sum())
    usado, contraste = sig.elegir_con_significancia(dudoso, "ets", 12)
    assert usado == "estacional" and contraste["usa_referencia"] is True and not contraste["significativo"]

    usado, contraste = sig.elegir_con_significancia(dudoso, "ets", 12, exigir=False)
    assert usado == "ets" and contraste["usa_referencia"] is False

    assert sig.elegir_con_significancia(claro, "estacional", 12) == ("estacional", None)  # ya es la referencia

    pocos = claro[claro["origen"] <= claro["origen"].min() + pd.DateOffset(months=5)]  # 6 orígenes < 12 de horizonte
    usado, contraste = sig.elegir_con_significancia(pocos, "ets", 12)
    assert usado == "estacional" and contraste["p_valor"] is None and "motivo" in contraste


def test_tabla_de_significancia_del_informe():
    from cpd.modelos import informe

    contrastes = {
        "anual/hidraulica": {"prueba": "Diebold-Mariano (HLN)", "referencia": "estacional", "n": 48, "p_valor": 0.109,
                             "mejora_pct": 15.7, "significativo": False, "candidato": "combinacion", "usa_referencia": True},
        "anual/demanda": {"prueba": "Diebold-Mariano (HLN)", "referencia": "estacional", "n": 48, "p_valor": 0.0004,
                          "mejora_pct": 21.4, "significativo": True, "candidato": "ets", "usa_referencia": False},
        "medio/reservas": {"prueba": "Diebold-Mariano (HLN)", "referencia": "sin_cambio", "n": None, "p_valor": None,
                           "mejora_pct": None, "significativo": False, "candidato": "combinacion", "usa_referencia": True,
                           "motivo": "pocos orígenes"},
        "prob_cpd": {"prueba": "Mann-Whitney (AUC > 0,5)", "referencia": "azar (AUC 0,5)", "n": 52, "p_valor": 0.0001,
                     "mejora_pct": None, "significativo": True},
    }
    texto = informe._seccion_significancia(contrastes)
    filas = [linea for linea in texto.splitlines() if linea.startswith("| ") and "---" not in linea][1:]
    assert [f.split(" | ")[0] for f in filas] == [
        "| Demanda por comunidad a 1 año", "| Hidráulica a 1 año", "| Reservas de agua a 10 años", "| Probabilidad de CPD"]
    assert "< 0,001" in filas[0] and "significativo: se usa el modelo" in filas[0]
    assert "0,109" in filas[1] and "no lo supera: se usa la referencia" in filas[1]
    assert "pocos orígenes" in filas[2]
    assert informe._seccion_significancia({}) == ""
