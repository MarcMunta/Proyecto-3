"""Tests del precio de la luz a distintos plazos (cpd.modelos.precio_luz). Datos sintéticos, sin red."""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import pytest

from cpd.modelos import precio_luz as pl
from cpd.modelos.__main__ import RUTA_SALIDAS

INICIO_PRUEBA = pd.Timestamp("2022-07-01")


@pytest.fixture(scope="module")
def datos() -> pl.Datos:
    """DEMO sintético: el precio baja con el viento del mismo día y sube con el gas; tres años y medio de días."""
    rng = np.random.default_rng(0)
    dias = pd.date_range("2019-06-01", "2022-12-31", freq="D")
    n = len(dias)
    viento = pd.Series(np.clip(20 + 8 * rng.standard_normal(n), 0, None), dias)
    gas = pd.Series(30 + np.cumsum(rng.normal(0, 0.2, n)), dias)
    precio = (100 - 2.5 * viento + 0.8 * gas - 8 * (dias.day_of_week >= 5) + rng.normal(0, 2, n)).clip(lower=0)
    tiempo = pd.DataFrame({"viento": viento, "sol": 4 + rng.random(n), "temp": 15 + 5 * rng.standard_normal(n), "lluvia": rng.random(n)}, dias)
    mezcla = pd.DataFrame({"solar": 0.2, "eolica": 0.3, "hidraulica": 0.1, "hidraulica_reciente": 0.1}, dias)
    return pl.Datos(precio, gas, tiempo, mezcla)


@pytest.mark.parametrize(("horizonte", "con_tiempo"), [(1, False), (7, False), (30, False), (1, True), (7, True)])
def test_las_variables_no_miran_el_futuro(datos, horizonte, con_tiempo):
    """Si cambia todo lo que pasa después del origen, las variables de ese origen siguen igual (salvo el tiempo previsto)."""
    origen = pd.Timestamp("2021-03-15")
    despues = datos.precio.index > origen
    tiempo = datos.tiempo.copy()
    tiempo.loc[despues] = 99.0
    otro = pl.Datos(datos.precio.where(~despues, 999.0), datos.gas.where(~despues, 999.0), tiempo, datos.mezcla)
    a = pl.variables(datos, horizonte, con_tiempo).loc[origen]
    b = pl.variables(otro, horizonte, con_tiempo).loc[origen]
    previstas = [c for c in a.index if (c.startswith(("dia_", "cambio_")) and c != "dia_de_la_semana") or c.endswith("_esperada")]
    assert bool(previstas) == con_tiempo  # las únicas que miran el día previsto son las del tiempo
    pd.testing.assert_series_equal(a.drop(previstas), b.drop(previstas))


def test_el_gas_solo_llega_hasta_ayer(datos):
    """El precio del gas de hoy no está cerrado cuando se hace la previsión."""
    x = pl.variables(datos, 1, con_tiempo=False)
    origen = pd.Timestamp("2021-03-15")
    assert x.at[origen, "gas"] == datos.gas[origen - pd.Timedelta(days=1)]
    assert not any(c.startswith("gas") for c in pl.variables(datos, 1, con_tiempo=False, con_gas=False))


def test_mismo_dia_de_la_semana_es_el_ultimo_conocido(datos):
    """La regla «mismo día de la semana pasada» nunca usa un precio posterior al origen."""
    origen = pd.Timestamp("2021-03-15")
    for horizonte in (1, 3, 7, 14, 30, 365):
        valor = pl.variables(datos, horizonte, con_tiempo=False).at[origen, "precio_mismo_dia"]
        fecha = next(d for d in pd.date_range(origen - pd.Timedelta(days=6), origen)[::-1] if d.day_of_week == (origen + pd.Timedelta(days=horizonte)).day_of_week)
        assert valor == datos.precio[fecha], horizonte


def test_cada_pliegue_entrena_solo_con_dias_ya_conocidos(datos, monkeypatch):
    """Ningún ejemplo de entrenamiento tiene como objetivo un día posterior al primer origen que se examina."""
    visto: list[tuple[pd.Timestamp, pd.Timestamp]] = []

    class Espia:
        def fit(self, x, y):
            self.ultimo = x.index.max()
            return self

        def predict(self, x):
            visto.append((self.ultimo, x.index.min()))
            return np.zeros(len(x))

    monkeypatch.setattr(pl, "_modelo", lambda nombre: Espia())
    horizonte = 30
    pl.prever_precio(datos, horizonte, con_tiempo=False, modelos=("ridge",))
    assert len(visto) == 4  # los cuatro trimestres de 2022
    for ultimo_entrenado, primer_origen in visto:
        assert ultimo_entrenado + pd.Timedelta(days=horizonte) < primer_origen


def test_con_el_tiempo_gana_a_la_regla_y_sin_el_no(datos):
    """El viento del día previsto manda en estos datos: con él acierta mucho más que sin él."""
    con = pl.prever_precio(datos, 1, con_tiempo=True, modelos=("ridge",))
    sin = pl.prever_precio(datos, 1, con_tiempo=False, modelos=("ridge",))
    r = pl.elegir(con, 1, INICIO_PRUEBA)
    assert r["modelo"] == "ridge" and r["contraste"]["significativo"] and not r["contraste"]["usa_referencia"]
    assert r["acierto_validacion"] > r["regla_validacion"] + 10
    ciego = pl._acierto(sin, "ridge", INICIO_PRUEBA)["validacion"]
    assert r["acierto_validacion"] > ciego + 10
    # Con el tiempo mal previsto a propósito acierta menos que con el real, pero más que sin saberlo.
    equivocado = pl._acierto(pl.prever_precio(datos, 1, True, ("ridge",), error_tiempo=0.5), "ridge", INICIO_PRUEBA)["validacion"]
    assert ciego < equivocado < r["acierto_validacion"]


def test_el_tiempo_con_error_cero_es_el_real(datos):
    igual = pl.tiempo_con_error(datos.tiempo, 1, 0.0)
    pd.testing.assert_frame_equal(igual, datos.tiempo.shift(-1))
    movido = pl.tiempo_con_error(datos.tiempo, 1, 1.0)
    assert (movido[["viento", "sol", "lluvia"]].dropna() >= 0).all().all()


def test_ahorro_de_mover_carga():
    """Una semana calculada a mano: lunes y martes caros, viernes y sábado baratos."""
    dias = pd.date_range("2022-01-02", "2022-01-16", freq="D")  # del domingo 2 al domingo 16
    semana = [100.0, 90.0, 50.0, 50.0, 20.0, 10.0, 40.0]
    precio = pd.Series([60.0, *semana, *semana], dias)
    domingo = dias[7]
    acierta = {h: pd.Series({dias[0]: precio[dias[0] + pd.Timedelta(days=h)], domingo: precio[domingo + pd.Timedelta(days=h)]}) for h in range(1, 8)}
    alreves = {h: -s for h, s in acierta.items()}
    t = pl.ahorro_mover_carga(precio, {"bueno": acierta, "malo": alreves}, pd.Timestamp("2022-06-01")).set_index("semana")
    fila = t.loc[pd.Timestamp("2022-01-10")]
    assert fila["perfecto"] == pytest.approx((100 + 90) / 2 - (20 + 10) / 2)
    assert fila["bueno"] == fila["perfecto"] and fila["malo"] == -fila["perfecto"]
    assert fila["semana_pasada"] == fila["perfecto"]  # la semana anterior fue igual
    assert fila["fin_de_semana"] == pytest.approx((50 + 50) / 2 - (10 + 40) / 2)  # de miércoles y jueves a sábado y domingo
    assert fila["particion"] == "validacion"


def test_lo_publicado_es_coherente():
    """El resumen real (si está generado): gana hasta 7 días vista, a un año no, y las cifras cuadran."""
    ruta = RUTA_SALIDAS / "precio_luz.json"
    if not ruta.exists():
        pytest.skip("falta data/curated/modelos/precio_luz.json (python -m cpd.modelos --solo precio_luz)")
    r = json.loads(ruta.read_text(encoding="utf-8"))
    plazos = {h["dias"]: h for h in r["horizontes"]}
    assert all(plazos[d]["contraste"]["significativo"] for d in pl.HORIZONTES_CON_TIEMPO)
    assert not plazos[365]["contraste"]["significativo"]
    assert plazos[1]["acierto_test"] > plazos[365]["acierto_test"] + 20
    ahorro = {f["id"]: f for f in r["ahorro"]["filas"]}
    for p in ("validacion", "test"):
        assert ahorro["perfecto"][p] >= ahorro["modelo"][p] > ahorro["fin_de_semana"][p]
