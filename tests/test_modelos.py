"""Tests de features, particiones, métricas y modelos (fases 6 a 8).

Usan series y tablas SINTÉTICAS generadas aquí (solo para el test): no dependen de `data/curated/`.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from cpd.features.demanda import (
    columnas_features,
    construir_features_demanda,
    marcar_atipicos_demanda,
    preparar_serie_modelo,
)
from cpd.modelos.metricas import mae, mape, matriz_confusion, rmse


def serie_sintetica(meses: int = 72, comunidades: tuple[str, ...] = ("01", "13"), semilla: int = 0) -> pd.DataFrame:
    """Demanda SINTÉTICA con nivel, estacionalidad y ruido (MWh). Solo para tests."""
    rng = np.random.default_rng(semilla)
    fechas = pd.date_range("2018-01-01", periods=meses, freq="MS")
    filas = []
    for i, codigo in enumerate(comunidades):
        nivel = 1e6 * (i + 1)
        estacional = 1 + 0.1 * np.sin(2 * np.pi * fechas.month / 12)
        valores = nivel * estacional * (1 + 0.02 * rng.standard_normal(meses))
        filas.append(pd.DataFrame({"codigo_ccaa": codigo, "ccaa": f"Comunidad {codigo}", "mes": fechas, "demanda_mwh": valores}))
    return pd.concat(filas, ignore_index=True)


# ---------- Features sin fuga (R-8) ----------


@pytest.mark.parametrize("horizonte", [1, 12])
def test_features_no_usan_datos_posteriores_a_t_menos_h(horizonte):
    serie = serie_sintetica()
    corte = pd.Timestamp("2021-06-01")
    original = construir_features_demanda(serie, horizonte)
    alterada = serie.copy()
    alterada.loc[alterada["mes"] > corte, "demanda_mwh"] *= 3.0  # cambio enorme en el "futuro"
    cambiada = construir_features_demanda(alterada, horizonte)
    columnas = [*columnas_features(original), "nivel_mwh"]
    # Las filas cuyo mes de referencia (t − h) es anterior o igual al corte no pueden cambiar.
    claves = ["codigo_ccaa", "mes"]
    a = original[original["mes_referencia"] <= corte].set_index(claves)[columnas]
    b = cambiada.set_index(claves).loc[a.index, columnas]
    pd.testing.assert_frame_equal(a, b)


def test_features_solo_usan_lags_iguales_o_mayores_que_el_horizonte():
    tabla = construir_features_demanda(serie_sintetica(), 12)
    lags = [int(c.split("_")[-1]) for c in columnas_features(tabla) if c.startswith("f_lag_")]
    assert lags and min(lags) >= 12
    assert "objetivo_log_ratio" not in columnas_features(tabla)


def test_objetivo_reconstruye_la_demanda():
    tabla = construir_features_demanda(serie_sintetica(), 1)
    reconstruida = np.exp(tabla["objetivo_log_ratio"]) * tabla["nivel_mwh"]
    np.testing.assert_allclose(reconstruida, tabla["demanda_mwh"], rtol=1e-9)


# ---------- Atípicos (R-10) ----------


def test_marca_negativos_y_saltos_pero_no_la_estacionalidad():
    serie = serie_sintetica(meses=48)
    i_negativo = serie.index[(serie["codigo_ccaa"] == "01") & (serie["mes"] == "2020-03-01")][0]
    i_salto = serie.index[(serie["codigo_ccaa"] == "13") & (serie["mes"] == "2021-02-01")][0]
    serie.loc[i_negativo, "demanda_mwh"] = -5.0
    serie.loc[i_salto, "demanda_mwh"] *= 5
    marcada = marcar_atipicos_demanda(serie)
    assert set(marcada.index[marcada["atipico"]]) == {i_negativo, i_salto}


def test_preparar_serie_recorta_el_final_e_imputa_solo_huecos_intermedios():
    serie = serie_sintetica(meses=48)
    ultimo = serie["mes"].max()
    serie.loc[(serie["codigo_ccaa"] == "01") & (serie["mes"] == ultimo), "demanda_mwh"] = -1.0
    serie.loc[(serie["codigo_ccaa"] == "01") & (serie["mes"] == "2020-06-01"), "demanda_mwh"] = -1.0
    preparada = preparar_serie_modelo(serie)
    c01 = preparada[preparada["codigo_ccaa"] == "01"]
    assert c01["mes"].max() == ultimo - pd.DateOffset(months=1)
    imputada = c01[c01["mes"] == "2020-06-01"].iloc[0]
    assert imputada["imputado"]
    anterior = serie[(serie["codigo_ccaa"] == "01") & (serie["mes"] == "2019-06-01")]["demanda_mwh"].iloc[0]
    assert imputada["demanda_mwh"] == pytest.approx(anterior)
    # Un mes imputado nunca es objetivo.
    tabla = construir_features_demanda(preparada, 1)
    fila = tabla[(tabla["codigo_ccaa"] == "01") & (tabla["mes"] == "2020-06-01")]
    assert fila.empty or fila["objetivo_log_ratio"].isna().all()


# ---------- Métricas (fase 8) ----------


def test_metricas_de_regresion():
    real, prevision = [100.0, 200.0, 300.0], [110.0, 190.0, 330.0]
    assert mae(real, prevision) == pytest.approx(50 / 3)
    assert rmse(real, prevision) == pytest.approx(np.sqrt((100 + 100 + 900) / 3))
    assert mape(real, prevision) == pytest.approx((10 + 5 + 10) / 3)
    with pytest.raises(ValueError):
        mape([0.0, 1.0], [1.0, 1.0])


def test_matriz_de_confusion():
    real = np.array([0] * 8 + [1] * 2)
    assert matriz_confusion(real, np.zeros(10)) == {"vp": 0, "fp": 0, "fn": 2, "vn": 8}
    assert matriz_confusion(real, np.ones(10)) == {"vp": 2, "fp": 8, "fn": 0, "vn": 0}


def test_preparar_serie_rellena_meses_sin_fila():
    serie = serie_sintetica(meses=48)
    hueco = (serie["codigo_ccaa"] == "13") & (serie["mes"] == "2020-10-01")
    preparada = preparar_serie_modelo(serie[~hueco])  # el curado ya dejó ese mes sin dato
    fila = preparada[(preparada["codigo_ccaa"] == "13") & (preparada["mes"] == "2020-10-01")].iloc[0]
    assert fila["imputado"] and fila["sin_dato_valido"]
    anterior = serie[(serie["codigo_ccaa"] == "13") & (serie["mes"] == "2019-10-01")]["demanda_mwh"].iloc[0]
    assert fila["demanda_mwh"] == pytest.approx(anterior)
    assert preparada.groupby("codigo_ccaa")["mes"].apply(lambda m: m.diff().dropna().dt.days.max() <= 31).all()


# ---------- Precio real de la luz (cpd.features.precio) ----------


def test_precio_mensual_quita_el_mes_en_curso_y_los_incompletos():
    import datetime as dt

    from cpd.features import precio as fp

    dias = pd.date_range("2026-08-01", "2026-11-14", freq="D").delete(5)  # falta el 6 de agosto
    diarios = pd.DataFrame({"fecha": dias.strftime("%Y-%m-%d"), "precio_spot_eur_mwh": 100.0})
    serie = fp.serie_precio_mensual(diarios, hoy=dt.date(2026, 11, 17))
    assert list(serie.index.strftime("%Y-%m")) == ["2026-09", "2026-10"]


def test_resumen_del_precio_real_da_la_media_y_los_12_meses_mas_barato_y_mas_caro():
    from cpd.features import precio as fp

    # Precio SINTÉTICO (solo para el test): un año a 40, otro a 100 y otro a 70 €/MWh.
    meses = pd.date_range("2022-01-01", periods=36, freq="MS")
    r = fp.resumen_precio_real(pd.Series([40.0] * 12 + [100.0] * 12 + [70.0] * 12, index=meses))
    assert r["minimo_12m"] == {"valor": 40.0, "desde": "2022-01", "hasta": "2022-12"}
    assert r["maximo_12m"] == {"valor": 100.0, "desde": "2023-01", "hasta": "2023-12"}
    assert r["media_12m"] == 70.0 and r["media_12m_hasta"] == "2024-12" and r["ultimo_mes"] == "2024-12"
    assert len(r["historia"]) == 36


def test_resumen_del_precio_real_no_cuenta_ventanas_con_meses_que_faltan():
    from cpd.features import precio as fp

    meses = pd.date_range("2022-01-01", periods=20, freq="MS")
    serie = pd.Series(50.0, index=meses)
    r = fp.resumen_precio_real(serie.drop(meses[3]))  # falta abril de 2022: las ventanas completas empiezan en mayo
    assert r["minimo_12m"]["desde"] >= "2022-05"
    with pytest.raises(ValueError):
        fp.resumen_precio_real(serie.drop(meses[10]))  # no quedan 12 meses seguidos


# ---------- Previsión a 1 año (cpd.modelos.anual) ----------


def test_origenes_de_1_anio_no_se_solapan_con_el_test():
    from cpd.modelos import anual

    o = anual.definir_origenes(pd.Timestamp("2026-06-01"))
    assert len(o.validacion) == anual.ORIGENES_VALIDACION
    ultimo_mes_validacion = o.validacion[-1] + pd.DateOffset(months=anual.HORIZONTE)
    assert ultimo_mes_validacion <= o.test  # ningún mes objetivo de validación cae en el test
    assert o.test == pd.Timestamp("2025-06-01")


def test_candidatos_de_demanda_solo_usan_datos_hasta_el_origen():
    from cpd.modelos import anual

    serie = serie_sintetica(meses=96).assign(imputado=False)
    origen = pd.Timestamp("2022-06-01")
    alterada = serie.copy()
    alterada.loc[alterada["mes"] > origen, "demanda_mwh"] *= 4  # el futuro cambia mucho
    a = {n: f(origen) for n, f in anual.candidatos_demanda(serie).items()}
    b = {n: f(origen) for n, f in anual.candidatos_demanda(alterada).items()}
    for nombre in a:
        np.testing.assert_allclose(a[nombre]["prevision"].to_numpy(), b[nombre]["prevision"].to_numpy(), rtol=1e-6, err_msg=nombre)
        assert a[nombre]["mes"].min() == origen + pd.DateOffset(months=1)
        assert a[nombre]["horizonte_meses"].between(1, 12).all()


def test_evaluar_1_anio_elige_con_validacion_y_combina():
    from cpd.modelos import anual

    serie = serie_sintetica(meses=120).assign(imputado=False)
    candidatos = anual.candidatos_demanda(serie)
    origenes = anual.definir_origenes(serie["mes"].max(), n_validacion=6)
    resultado = anual.evaluar(candidatos, anual.reales_demanda(serie), origenes, "mape_pct")
    assert "combinacion" in set(resultado["metricas"]["modelo"])
    assert len(resultado["miembros"]) == anual.MIEMBROS_COMBINACION
    n = resultado["metricas"].query("particion == 'validacion'").set_index("modelo")["n"]
    assert n.nunique() == 1  # mismas filas para todos los modelos
    prevision = anual.prevision_final(candidatos, resultado, {"01": serie["mes"].max(), "13": serie["mes"].max()})
    assert len(prevision) == 24 and (prevision["inferior"] <= prevision["superior"]).all()
    intervalos = anual.intervalo_media_anual(resultado)
    assert (intervalos["factor_inferior"] <= intervalos["factor_superior"]).all()


# ---------- Requisito de acierto y reservas ----------


def test_acierto_y_control_del_requisito():
    from cpd.modelos.metricas import acierto_pct, control_acierto

    assert acierto_pct([100.0, 100.0], [90.0, 110.0]) == pytest.approx(90.0)
    # Un mes con valor muy bajo no dispara el acierto como haría el MAPE.
    assert acierto_pct([100.0, 1.0], [100.0, 11.0]) == pytest.approx(100 * (1 - 10 / 101))
    assert control_acierto(84.9) == "no cumple (< 85 %)"
    assert control_acierto(85.0) == "cumple"
    assert control_acierto(92.0) == "cumple (objetivo 90 %)"
    assert control_acierto(99.9) == "sospechoso (≥ 99,9 %)"


def test_candidatos_de_reservas_solo_usan_datos_hasta_el_origen():
    from cpd.modelos import anual

    # Reservas SINTÉTICAS de dos cuencas (solo para el test).
    meses = pd.date_range("2005-01-01", "2024-12-01", freq="MS")
    filas = []
    for i, cuenca in enumerate(("A", "B")):
        valor = 50 + 20 * np.sin(2 * np.pi * meses.month / 12 + i) + np.random.default_rng(i).normal(0, 3, len(meses))
        filas.append(pd.DataFrame({"serie": cuenca, "mes": meses, "real": valor}))
    reales = pd.concat(filas, ignore_index=True)
    origen = pd.Timestamp("2020-06-01")
    alterada = reales.copy()
    alterada.loc[alterada["mes"] > origen, "real"] = 99.0
    a = {n: f(origen) for n, f in anual.candidatos_reservas(reales).items()}
    b = {n: f(origen) for n, f in anual.candidatos_reservas(alterada).items()}
    for nombre in a:
        np.testing.assert_allclose(a[nombre]["prevision"].to_numpy(), b[nombre]["prevision"].to_numpy(), rtol=1e-6, err_msg=nombre)
        assert a[nombre]["prevision"].between(0, 100).all()


def test_serie_de_temperatura_solo_con_meses_completos():
    from cpd.modelos import anual

    # Clima diario SINTÉTICO de una provincia (solo para el test): enero completo y febrero a medias.
    dias = pd.date_range("2024-01-01", "2024-02-10", freq="D")
    clima = pd.DataFrame({"fecha": dias.strftime("%Y-%m-%d"), "codigo_provincia": 5, "tmedia_c": np.where(dias.month == 1, 2.0, 6.0)})
    serie = anual.series_temperatura(clima, hoy=pd.Timestamp("2024-06-01").date())
    assert serie["serie"].tolist() == ["05"]
    assert serie["mes"].tolist() == [pd.Timestamp("2024-01-01")]
    assert serie["real"].iloc[0] == pytest.approx(2.0)


def test_candidatos_de_temperatura_sin_fuga_y_sin_recortar_bajo_cero():
    from cpd.modelos import anual

    # Temperaturas mensuales SINTÉTICAS (solo para el test) con inviernos bajo cero.
    meses = pd.date_range("2015-01-01", "2024-12-01", freq="MS")
    rng = np.random.default_rng(7)
    reales = pd.DataFrame({"serie": "42", "mes": meses, "real": 10 - 12 * np.cos(2 * np.pi * (meses.month - 1) / 12) + rng.normal(0, 1, len(meses))})
    origen = pd.Timestamp("2021-06-01")
    alterada = reales.copy()
    alterada.loc[alterada["mes"] > origen, "real"] = 40.0
    a = {n: f(origen) for n, f in anual.candidatos_temperatura(reales).items()}
    b = {n: f(origen) for n, f in anual.candidatos_temperatura(alterada).items()}
    for nombre in a:
        np.testing.assert_allclose(a[nombre]["prevision"].to_numpy(), b[nombre]["prevision"].to_numpy(), rtol=1e-6, err_msg=nombre)
    assert (a["climatologia"]["prevision"] < 0).any()  # enero bajo cero: no se recorta a 0
    assert "anomalia_por_provincia" in a and "anomalia_por_cuenca" not in a


def test_serie_de_renovables_sin_mes_en_curso_ni_series_siempre_a_cero():
    from cpd.modelos import anual

    # Generación SINTÉTICA (solo para el test): una comunidad con renovables y otra siempre a 0 (como Ceuta).
    meses = pd.date_range("2024-01-01", "2024-04-01", freq="MS")
    gen = pd.concat(
        [
            pd.DataFrame({"codigo_ccaa": 7, "fecha": meses.strftime("%Y-%m-%d"), "pct_renovable": [60.0, 70.0, 80.0, 50.0]}),
            pd.DataFrame({"codigo_ccaa": 18, "fecha": meses.strftime("%Y-%m-%d"), "pct_renovable": 0.0}),
        ]
    )
    serie = anual.series_renovables(gen, hoy=pd.Timestamp("2024-04-15").date())
    assert serie["serie"].unique().tolist() == ["07"]
    assert serie["mes"].max() == pd.Timestamp("2024-03-01")  # abril está en curso


def test_candidatos_de_renovables_sin_fuga_y_entre_0_y_100():
    from cpd.modelos import anual

    # % renovable SINTÉTICO (solo para el test): estacional y creciente.
    meses = pd.date_range("2015-01-01", "2024-12-01", freq="MS")
    rng = np.random.default_rng(3)
    valor = np.clip(40 + 0.25 * np.arange(len(meses)) + 15 * np.sin(2 * np.pi * meses.month / 12) + rng.normal(0, 4, len(meses)), 0, 100)
    reales = pd.DataFrame({"serie": "07", "mes": meses, "real": valor})
    origen = pd.Timestamp("2021-06-01")
    alterada = reales.copy()
    alterada.loc[alterada["mes"] > origen, "real"] = 5.0
    a = {n: f(origen) for n, f in anual.candidatos_renovables(reales).items()}
    b = {n: f(origen) for n, f in anual.candidatos_renovables(alterada).items()}
    for nombre in a:
        np.testing.assert_allclose(a[nombre]["prevision"].to_numpy(), b[nombre]["prevision"].to_numpy(), rtol=1e-6, err_msg=nombre)
        assert a[nombre]["prevision"].between(0, 100).all(), nombre
    assert {"ets_5_anios", "ets_5_anios_sin_tendencia", "anomalia_por_comunidad"} <= set(a)


def test_acierto_de_la_media_anual():
    from cpd.modelos import anual

    # Predicciones SINTÉTICAS (solo para el test): el error de cada mes se compensa en la media de 12 meses.
    meses = pd.date_range("2023-01-01", periods=12, freq="MS")
    pred = pd.DataFrame(
        {"modelo": "ets", "particion": "validacion", "serie": "07", "origen": pd.Timestamp("2022-12-01"), "mes": meses,
         "real": 50.0, "prevision": np.where(np.arange(12) % 2 == 0, 40.0, 60.0)}
    )
    acierto = anual.acierto_media_anual({"elegido": "ets", "predicciones": pred})
    assert acierto == {"validacion": pytest.approx(100.0)}


def test_metricas_con_un_real_igual_a_cero_dejan_el_mape_vacio():
    from cpd.modelos.metricas import metricas_regresion

    m = metricas_regresion([0.0, 10.0], [1.0, 9.0])
    assert np.isnan(m["mape_pct"])
    assert m["mae"] == pytest.approx(1.0)
    assert m["acierto_pct"] == pytest.approx(100 * (1 - 2 / 10))


def test_operacion_del_cpd_sube_con_el_calor_y_no_emite_con_mix_100_renovable():
    from cpd import simulator as sim
    from cpd.modelos.operacion import operacion_anual

    params = sim.CPDParams()
    frio, calor = operacion_anual(10.0, 50.0, params, 0.1), operacion_anual(20.0, 50.0, params, 0.1)
    assert calor["pue"] > frio["pue"] and calor["consumo_mwh"] > frio["consumo_mwh"]
    assert operacion_anual(15.0, 100.0, params, 0.1)["emisiones_t"] == pytest.approx(0.0)
    assert frio["emisiones_t"] == pytest.approx(frio["consumo_mwh"] * 0.5 * 0.1)


def test_suma_de_tecnologias_sin_fuga_y_coherente():
    from cpd.modelos import anual

    # Generación por tecnología SINTÉTICA (solo para el test): solar creciente de verano, eólica de invierno, gas.
    meses = pd.date_range("2016-01-01", "2024-12-01", freq="MS")
    n = np.arange(len(meses))
    filas = []
    for grupo, valores in (
        ("solar", (100 + 2 * n) * (1.3 + np.sin(2 * np.pi * (meses.month - 3) / 12))),
        ("eolica", 300 * (1.2 + 0.3 * np.cos(2 * np.pi * (meses.month - 1) / 12))),
        ("no_renovable", np.full(len(meses), 400.0)),
    ):
        filas.append(pd.DataFrame({"codigo_ccaa": "07", "fecha": meses, "grupo": grupo, "generacion_mwh": valores}))
    tecnologias = pd.concat(filas, ignore_index=True)
    origen = pd.Timestamp("2022-06-01")
    alterada = tecnologias.copy()
    alterada.loc[alterada["fecha"] > origen, "generacion_mwh"] = 1.0
    hoy = pd.Timestamp("2025-06-01").date()
    a = anual.candidato_suma_tecnologias(tecnologias, hoy=hoy)(origen)
    b = anual.candidato_suma_tecnologias(alterada, hoy=hoy)(origen)
    np.testing.assert_allclose(a["prevision"].to_numpy(), b["prevision"].to_numpy(), rtol=1e-6)
    assert (a["prevision"] > 0).all() and len(a) == 12
    # Solo suma renovables: quitar el gas no cambia nada.
    sin_gas = anual.candidato_suma_tecnologias(tecnologias[tecnologias["grupo"] != "no_renovable"], hoy=hoy)(origen)
    np.testing.assert_allclose(a["prevision"].to_numpy(), sin_gas["prevision"].to_numpy())


def test_ridge_de_anomalias_sin_fuga():
    from cpd.modelos import anual

    # % renovable y reserva de embalses SINTÉTICOS (solo para el test).
    meses = pd.date_range("2015-01-01", "2024-12-01", freq="MS")
    rng = np.random.default_rng(11)
    reales = pd.concat(
        [pd.DataFrame({"serie": s, "mes": meses, "real": 50 + 15 * np.sin(2 * np.pi * meses.month / 12 + k) + rng.normal(0, 3, len(meses))}) for k, s in enumerate(("02", "07"))]
    )
    reserva = pd.Series(50 + 20 * np.sin(2 * np.pi * meses.month / 12) + rng.normal(0, 5, len(meses)), index=meses)
    origen = pd.Timestamp("2021-06-01")
    alterada = reales.copy()
    alterada.loc[alterada["mes"] > origen, "real"] = 0.0
    reserva_alterada = reserva.copy()
    reserva_alterada[reserva_alterada.index > origen] = 0.0
    a = anual.candidato_ridge_anomalias(reales, reserva)(origen)
    b = anual.candidato_ridge_anomalias(alterada, reserva_alterada)(origen)
    np.testing.assert_allclose(a["prevision"].to_numpy(), b["prevision"].to_numpy(), rtol=1e-6)
    assert a["prevision"].between(0, 100).all() and set(a["serie"]) == {"02", "07"}


def test_tecnologias_con_hidraulica_desde_embalses_sin_fuga():
    from cpd.modelos import anual

    # Generación por tecnología y reserva SINTÉTICAS (solo para el test): la hidráulica sigue a la reserva.
    meses = pd.date_range("2015-01-01", "2024-12-01", freq="MS")
    rng = np.random.default_rng(5)
    reserva = pd.Series(55 + 15 * np.sin(2 * np.pi * meses.month / 12) + rng.normal(0, 4, len(meses)), index=meses)
    filas = []
    for codigo in ("07", "12"):
        for grupo, valores in (
            ("hidraulica", 10 * reserva.to_numpy() + rng.normal(0, 20, len(meses))),
            ("solar", 200 + 100 * np.sin(2 * np.pi * (meses.month - 3) / 12) + np.arange(len(meses))),
            ("no_renovable", np.full(len(meses), 300.0)),
        ):
            filas.append(pd.DataFrame({"codigo_ccaa": codigo, "fecha": meses, "grupo": grupo, "generacion_mwh": np.maximum(valores, 1.0)}))
    tecnologias = pd.concat(filas, ignore_index=True)
    origen, hoy = pd.Timestamp("2021-06-01"), pd.Timestamp("2025-06-01").date()
    alterada = tecnologias.copy()
    alterada.loc[alterada["fecha"] > origen, "generacion_mwh"] = 1.0
    reserva_alterada = reserva.where(reserva.index <= origen, 0.0)
    a = anual.candidato_tecnologias_hidro_embalses(tecnologias, reserva, hoy=hoy)(origen)
    b = anual.candidato_tecnologias_hidro_embalses(alterada, reserva_alterada, hoy=hoy)(origen)
    np.testing.assert_allclose(a.sort_values(["serie", "mes"])["prevision"].to_numpy(), b.sort_values(["serie", "mes"])["prevision"].to_numpy(), rtol=1e-6)
    assert (a["prevision"] > 0).all() and set(a["serie"]) == {"07", "12"}


# --- Impacto local (P2) ----------------------------------------------------------------------------------------------


def test_impacto_local_calcula_porcentajes_y_marca_red_sin_capacidad():
    from cpd import impacto_local
    from cpd import simulator as sim

    # Datos SINTÉTICOS (solo para el test).
    params = sim.CPDParams()
    operacion = {"50": {"consumo_actual_mwh": 500_000.0, "pue_actual": 1.4, "agua_m3": 175_000.0}, "28": {"consumo_actual_mwh": 510_000.0, "pue_actual": 1.45, "agua_m3": 175_000.0}}
    demanda = {"02": {"ultimos_12m": 10_000_000.0}, "13": {"ultimos_12m": 30_000_000.0}}
    capacidad = pd.DataFrame({"codigo_ccaa": ["02", "13"], "capacidad_demanda_rdt_disponible_mw": [140.0, 0.0]})
    agua = pd.DataFrame({"codigo_ccaa": ["02", "02", "13"], "anio": [2022, 2024, 2024], "agua_registrada_miles_m3": [1.0, 100_000.0, 400_000.0]})
    poblacion = pd.Series({"02": 1_000_000.0, "13": 7_000_000.0})
    t = impacto_local.impacto_provincias(operacion, demanda, capacidad, agua, poblacion, {"50": "02", "28": "13"}, params).set_index("codigo_provincia")
    assert t.loc["50", "pct_demanda_ccaa"] == pytest.approx(5.0)
    assert t.loc["50", "pct_capacidad_disponible"] == pytest.approx(100 * params.potencia_ti_mw * 1.4 / 140.0)
    assert t.loc["50", "pct_agua_ccaa"] == pytest.approx(100 * 175_000 / 100_000_000)  # usa el último año (2024)
    assert t.loc["50", "habitantes_eq_electricidad"] == pytest.approx(50_000.0)
    assert bool(t.loc["28", "sin_capacidad_libre"]) and pd.isna(t.loc["28", "pct_capacidad_disponible"])


def test_agua_del_ine_lee_comunidades_con_coma_en_el_nombre():
    from cpd.fuentes import ine

    series = [
        {"Nombre": "Asturias, Principado de, 1. Volumen total de agua registrada y distribuida por tipo de usuario", "Data": [{"NombrePeriodo": "2024", "Valor": 82738.0}]},
        {"Nombre": "España, 1. Volumen total de agua registrada y distribuida por tipo de usuario", "Data": [{"NombrePeriodo": "2024", "Valor": 3283072.0}]},
        {"Nombre": "Ceuta y Melilla, Volumen de agua suministrada a la red de abastecimiento público", "Data": [{"NombrePeriodo": "2024", "Valor": 18057.0}]},
    ]
    t = ine.agua_desde_series(series).set_index("codigo_ccaa")
    assert list(t.index) == ["03", "18-19"]
    assert t.loc["03", "agua_registrada_miles_m3"] == 82738.0 and t.loc["03", "anio"] == 2024


# --- Impacto socioeconómico (E39-E41) --------------------------------------------------------------------------------


def _economia_sintetica() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Economía SINTÉTICA de 4 productos (solo para el test)."""
    ramas = pd.DataFrame(
        {
            "codigo": ["23", "24", "25", "27"], "nombre": ["mantenimiento", "electricidad", "agua", "construcción"],
            "produccion_meur": [100.0, 200.0, 50.0, 400.0], "vab_meur": [40.0, 90.0, 20.0, 160.0], "importaciones_meur": [0.0, 20.0, 0.0, 100.0],
            "oferta_meur": [100.0, 220.0, 50.0, 500.0], "empleo_etc_miles": [0.5, 0.2, 0.1, 2.0],
        }
    )
    codigos = ["23", "24", "25", "27"]
    leontief = pd.DataFrame(np.eye(4), index=codigos, columns=codigos)
    leontief.loc["24", "27"] = 0.1  # cada € de construcción pide 0,1 € de electricidad
    return ramas, leontief


def test_socioeconomico_efecto_con_leontief_y_cuota_interior():
    from cpd.modelos import socioeconomico

    ramas, leontief = _economia_sintetica()
    c = socioeconomico.coeficientes(ramas)
    assert c.loc["27", "empleo_por_meur"] == pytest.approx(5.0)  # 2.000 ETC / 400 M€
    assert c.loc["27", "cuota_interior"] == pytest.approx(0.8)  # 1 − 100 / 500
    e = socioeconomico.efecto({"27": 10.0}, ramas, leontief)
    assert e["demanda_interior_meur"] == pytest.approx(8.0)
    assert e["produccion_meur"] == pytest.approx(8.0 + 0.8)  # 8 de construcción + 0,8 de electricidad
    assert e["empleo_etc"] == pytest.approx(8.0 * 5.0 + 0.8 * 1.0)


def test_socioeconomico_reparto_del_capex_debe_sumar_uno():
    from cpd import simulator as sim
    from cpd.modelos import socioeconomico

    ramas, leontief = _economia_sintetica()
    precios = {"precio_electricidad_eur_mwh": 75, "precio_agua_eur_m3": 2, "mantenimiento_pct_inversion": 0.02, "precio_venta_eur_kw_mes": 120, "ocupacion": 0.85}
    with pytest.raises(ValueError):
        socioeconomico.impacto(sim.CPDParams(), precios, {"27": 0.5}, 500_000, ramas, leontief)
    r = socioeconomico.impacto(sim.CPDParams(), precios, {"27": 1.0}, 500_000, ramas, leontief)
    assert r["operacion"]["directo"]["empleo_etc"] == sim.CPDParams().personal
    assert r["operacion"]["empleo_total"] > r["operacion"]["directo"]["empleo_etc"]


def test_pib_del_ine_descarta_comunidades_y_lee_uniprovinciales():
    from cpd.fuentes import ine

    series = [
        {"Nombre": "Aragón. Dato base. Producto interior bruto a precios de mercado. Precios corrientes. ", "Data": [{"Anyo": 2024, "Valor": 50.0}]},
        {"Nombre": "Zaragoza. Dato base. Producto interior bruto a precios de mercado. Precios corrientes. ", "Data": [{"Anyo": 2024, "Valor": 36.0}]},
        {"Nombre": "Madrid, Comunidad de. Dato base. Producto interior bruto a precios de mercado. Precios corrientes. ", "Data": [{"Anyo": 2024, "Valor": 318.0}]},
        {"Nombre": "Zaragoza. Estructura Porcentual. Producto interior bruto a precios de mercado. Precios corrientes. ", "Data": [{"Anyo": 2024, "Valor": 2.3}]},
    ]
    t = ine.pib_desde_series(series).set_index("codigo_provincia")
    assert sorted(t.index) == ["28", "50"] and t.loc["50", "pib_miles_eur"] == 36.0


def test_tio_codigo_de_producto_incluye_bis():
    from cpd.fuentes import ine_tio

    assert ine_tio._codigo("40. Servicios de programación") == "40"
    assert ine_tio._codigo("44 bis. Alquileres imputados") == "44bis"
    assert ine_tio._codigo("Total de empleos a precios básicos") is None


# --- Escenarios de demanda a 10 años (P5) ----------------------------------------------------------------------------


def test_demanda_anual_solo_cuenta_los_anios_completos():
    from cpd.modelos import escenarios

    # Demanda SINTÉTICA (solo para el test): 2024 completo y 2025 sin diciembre.
    mensual = pd.DataFrame({"fecha": pd.date_range("2024-01-01", periods=23, freq="MS"), "demanda_mwh": 20e6})
    anual = escenarios.demanda_anual_twh(mensual)
    assert anual.index.tolist() == [2024] and anual.loc[2024] == pytest.approx(240.0)


def test_escenarios_suman_la_red_otorgada_con_rampa_lineal():
    from cpd.modelos import escenarios

    # Datos SINTÉTICOS (solo para el test).
    t = escenarios.escenarios_nacionales(250.0, 2025, otorgada_mw=1000.0, pendiente_mw=500.0, factor_utilizacion=0.5, realizaciones=[0.5, 1.0])
    assert t["anio"].min() == 2026 and t["anio"].max() == 2035
    final = t[t["anio"] == 2035].set_index("escenario")["demanda_twh"]
    assert final["sin_nuevos"] == pytest.approx(250.0)  # sin nuevos consumos, la demanda de hoy
    assert final["otorgada_100"] == pytest.approx(250.0 + 1000 * 8760 * 0.5 / 1e6)  # año 10: rampa completa
    assert final["otorgada_50"] == pytest.approx(250.0 + 500 * 8760 * 0.5 / 1e6)
    assert final["techo"] == pytest.approx(250.0 + 1500 * 8760 * 0.5 / 1e6)
    primero = t[(t["anio"] == 2026) & (t["escenario"] == "otorgada_100")]["extra_twh"].iloc[0]
    assert primero == pytest.approx(1000 * 8760 * 0.5 / 1e6 / 10)  # año 1: una décima parte


def test_escenarios_por_comunidad_peso_sobre_su_demanda():
    from cpd.modelos import escenarios

    capacidad = pd.DataFrame({"codigo_ccaa": ["02"], "ccaa": ["Aragón"], "capacidad_demanda_rdt_otorgada_mw": [1000.0], "capacidad_demanda_rdt_pendiente_mw": [0.0]})
    t = escenarios.por_ccaa(capacidad, pd.Series({"02": 8_760_000.0}), 1.0).iloc[0]
    assert t["otorgada_twh"] == pytest.approx(8.76) and t["pct_otorgada"] == pytest.approx(100.0)


# --- Atracción empresarial (E42) -------------------------------------------------------------------------------------


def test_sociedades_del_ine_lee_mercantiles_por_provincia_y_mes():
    from cpd.fuentes import ine

    series = [
        {"Nombre": "Zaragoza. Sociedades Constituídas. Mercantiles. Número de Sociedades. ", "Data": [{"Anyo": 2025, "FK_Periodo": 12, "Valor": 171.0}, {"Anyo": 2025, "FK_Periodo": 11, "Valor": 170.0}]},
        {"Nombre": "Zaragoza. Sociedades Constituídas. Mercantiles. Capital. ", "Data": [{"Anyo": 2025, "FK_Periodo": 12, "Valor": 9.0}]},
        {"Nombre": "Aragón. Sociedades Constituídas. Mercantiles. Número de Sociedades. ", "Data": [{"Anyo": 2025, "FK_Periodo": 12, "Valor": 300.0}]},
    ]
    t = ine.sociedades_desde_series(series)
    assert t["codigo_provincia"].unique().tolist() == ["50"]
    assert t["mes"].tolist() == [pd.Timestamp(2025, 11, 1), pd.Timestamp(2025, 12, 1)]


def test_indicador_de_empresas_por_10000_habitantes_y_cambio():
    from cpd import indicador_empresas

    # Datos SINTÉTICOS (solo para el test): 8 sociedades al mes un año y 10 el siguiente; la otra provincia no llega a un año.
    meses = pd.date_range("2024-01-01", periods=24, freq="MS")
    tabla = pd.concat([
        pd.DataFrame({"codigo_provincia": "50", "mes": meses, "sociedades_creadas": [8.0] * 12 + [10.0] * 12}),
        pd.DataFrame({"codigo_provincia": "42", "mes": meses[:6], "sociedades_creadas": 1.0}),
    ])
    t = indicador_empresas.indicador(tabla, pd.Series({"50": 20_000.0, "42": 10_000.0}))
    assert t["codigo_provincia"].tolist() == ["50"]
    fila = t.iloc[0]
    assert fila["ultimos_12m"] == 120 and fila["hasta"] == "2025-12"
    assert fila["por_10000_hab"] == pytest.approx(60.0) and fila["cambio_pct"] == pytest.approx(25.0)


# --- Técnicas de clase: estacionariedad (I51) y diferencias (I52) --------------------------------


def test_estacionariedad_distingue_paseo_aleatorio_de_ruido():
    from cpd.modelos import estacionariedad as est

    # Series SINTÉTICAS (solo para el test): un paseo aleatorio no es estacionario; su diferencia sí.
    rng = np.random.default_rng(1)
    paseo = pd.Series(np.cumsum(rng.normal(0, 1, 300)))
    assert est.adf_pvalor(paseo) > 0.05
    assert est.adf_pvalor(paseo.diff().dropna()) < 0.05
    meses = pd.date_range("2010-01-01", periods=144, freq="MS")
    serie = pd.Series(100 + 0.5 * np.arange(144) + 10 * np.sin(2 * np.pi * meses.month / 12), index=meses)
    formas = est.transformar(serie)
    assert list(formas) == ["nivel", "log", "dif_estacional_log", "dif_doble_log"]
    assert len(formas["dif_estacional_log"]) == 132 and len(formas["dif_doble_log"]) == 131


def test_modelo_sobre_diferencias_prevee_12_meses_positivos():
    from cpd.modelos.anual import _ar_diferencias

    meses = pd.date_range("2016-01-01", periods=96, freq="MS")
    serie = pd.Series(np.log(1000 * (1 + 0.1 * np.sin(2 * np.pi * meses.month / 12)) * 1.01 ** np.arange(96)), index=meses)
    prevision = _ar_diferencias(serie, 12)
    assert prevision.shape == (12,) and (prevision > 0).all()
    assert prevision[0] == pytest.approx(np.exp(serie.iloc[-12]) * 1.01 ** 12, rel=0.05)  # mismo mes del año anterior × crecimiento


