"""Tests del modelo municipal `cpd_municipal` y de sus features (datos sintéticos pequeños, sin red)."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from shapely.geometry import box

from cpd.features import municipal as fmun
from cpd.fuentes import peeringdb
from cpd.modelos import cpd_municipal as mmun
from cpd.modelos import fichas


def _municipios(n: int = 120, semilla: int = 0) -> pd.DataFrame:
    """Municipios sintéticos en dos países (ES y PT), con una ciudad grande en cada uno."""
    rng = np.random.default_rng(semilla)
    pais = np.where(np.arange(n) % 2 == 0, "ES", "PT")
    habitantes = np.round(np.exp(rng.normal(8, 1.3, n))) + 100
    habitantes[:2] = 2_000_000
    return pd.DataFrame({
        "codigo": [f"{p}_{i:05d}" for i, p in enumerate(pais)], "pais": pais, "nombre": [f"M{i}" for i in range(n)],
        "poblacion_gisco_2024": habitantes, "superficie_km2": rng.uniform(5, 200, n),
        "lat": rng.uniform(37, 43, n), "lon": np.where(pais == "ES", rng.uniform(-6, 0, n), rng.uniform(-9, -7, n)),
        "poblacion_padron_2019": np.where(pais == "ES", habitantes * 0.9, np.nan), "poblacion_padron_2025": np.where(pais == "ES", habitantes, np.nan),
    })


def _cpd(municipios: pd.DataFrame, semilla: int = 1) -> pd.DataFrame:
    """CPD sintéticos 2010-2026: más probables cuanto más habitantes."""
    rng = np.random.default_rng(semilla)
    p = municipios["poblacion_gisco_2024"] / municipios["poblacion_gisco_2024"].sum()
    filas = municipios.iloc[rng.choice(len(municipios), 260, p=p)]
    return pd.DataFrame({"id": range(260), "pais": filas["pais"].to_numpy(), "lat": filas["lat"].to_numpy(), "lon": filas["lon"].to_numpy(),
                         "anio_alta": rng.integers(2010, 2027, 260), "codigo": filas["codigo"].to_numpy()})


@pytest.fixture(scope="module")
def historia() -> fmun.Historia:
    municipios = _municipios()
    return fmun.historia(municipios, _cpd(municipios), 2019)


# ---------------------------------------------------------------- datos

def test_leer_fac_europa_tipa_y_no_guarda_contactos():
    registros = [{"id": 1, "name": "A", "city": "Madrid", "country": "ES", "latitude": "40.4", "longitude": -3.7, "net_count": 3,
                  "created": "2015-03-02T00:00:00Z", "tech_email": "x@y.z"},
                 {"id": 2, "name": "B", "city": "Porto", "country": "PT", "latitude": None, "longitude": None, "net_count": 0, "created": None}]
    t = peeringdb.leer_fac_europa(registros)
    assert list(t.columns) == ["id", "nombre", "ciudad", "pais", "lat", "lon", "redes", "anio_alta"]  # sin correos (R-13)
    assert t.loc[0, "anio_alta"] == 2015 and t.loc[0, "lat"] == pytest.approx(40.4)
    assert pd.isna(t.loc[1, "lat"]) and pd.isna(t.loc[1, "anio_alta"])


def test_asignar_cpd_por_poligono_costa_localidad_y_sin_adivinar():
    municipios = pd.DataFrame({"codigo": ["ES_1", "ES_28014"], "pais": ["ES", "ES"]})
    formas = [box(0, 0, 1, 1), box(2, 0, 3, 1)]
    cpd = pd.DataFrame({"pais": ["ES"] * 5, "ciudad": ["x", "x", "x", "Arganda del Rey", "Nadie"],
                        "lon": [0.5, 1.03, 10.0, np.nan, np.nan], "lat": [0.5, 0.5, 10.0, np.nan, np.nan]})
    codigos = fmun.asignar_cpd(municipios, formas, cpd)["codigo"]
    assert codigos.dropna().to_dict() == {0: "ES_1", 1: "ES_1", 3: "ES_28014"}  # lo demás queda vacío, no se adivina


def test_poblacion_del_corte_usa_el_padron_solo_en_espana():
    municipios = _municipios(10)
    p = fmun.poblacion_del_corte(municipios, 2019)
    es = municipios["pais"].eq("ES")
    assert np.allclose(p[es], municipios.loc[es, "poblacion_padron_2019"])
    assert np.allclose(p[~es], municipios.loc[~es, "poblacion_gisco_2024"])


# ---------------------------------------------------------------- fuga temporal (R-8)

def test_el_estado_de_un_anio_no_cambia_con_cpd_posteriores(historia):
    """Quitar todos los CPD dados de alta después del corte no puede mover ninguna variable."""
    hasta_2016 = fmun.Historia(historia.tabla, historia.cpd[historia.cpd["anio_alta"] <= 2016])
    pd.testing.assert_frame_equal(historia.estado(2016), hasta_2016.estado(2016))


def test_el_panel_etiqueta_con_las_altas_del_anio_siguiente(historia):
    panel = historia.panel(2012, 2013)
    assert sorted(panel["origen"].unique()) == [2012, 2013]
    assert panel.loc[panel["origen"] == 2013, "y"].to_numpy() == pytest.approx(historia.altas(2014, 2014))
    assert historia.altas(None, 2026).sum() == len(historia.cpd)


# ---------------------------------------------------------------- métricas

def test_metricas_orden_perfecto_y_al_reves():
    reales = np.zeros(300)
    reales[:10] = 1
    perfecto = mmun.metricas_orden(reales, np.arange(300, 0, -1.0))
    assert perfecto["captura_top10_pct"] == 100 and perfecto["roc_auc"] == 1 and perfecto["precision_media"] == pytest.approx(1)
    assert mmun.metricas_orden(reales, np.arange(300.0))["captura_top200_pct"] == 0


def test_clasificador_cuenta_municipios_y_la_exactitud_engana():
    """Error de tipo I = falsas alarmas; de tipo II = municipios con CPD nuevos que no se marcaron (C3 p.15-23)."""
    altas = np.zeros(1000)
    altas[:4] = [12, 1, 1, 1]  # el primero tiene 12 CPD nuevos, pero es un solo municipio
    puestos = np.arange(1, 1001)
    puestos[[3, 900]] = puestos[[900, 3]]  # el cuarto municipio queda en el puesto 901
    m = mmun.metricas_como_clasificador(altas, puestos, tope=10)
    assert (m["vp"], m["fp"], m["fn"], m["vn"]) == (3, 7, 1, 989)
    assert m["precision"] == pytest.approx(0.3) and m["recall"] == pytest.approx(0.75) and m["fpr"] == pytest.approx(7 / 996)
    nunca = mmun.metricas_como_clasificador(altas, None)
    assert nunca["exactitud"] == pytest.approx(0.996)
    assert nunca["exactitud"] > m["exactitud"]  # más exactitud y no encuentra ninguno
    assert nunca["recall"] == nunca["precision"] == nunca["f1"] == 0


def test_winsorizador_usa_solo_los_percentiles_del_entrenamiento():
    w = mmun.Winsorizador(inferior=0.0, superior=0.75).fit(np.array([[1.0], [2.0], [3.0], [4.0], [100.0]]))
    assert w.limite_superior_[0] == pytest.approx(4.0)
    assert w.transform(np.array([[500.0], [2.5]])).ravel().tolist() == [4.0, 2.5]  # un valor nuevo no mueve los límites


def test_frecuencia_del_pais_no_mira_los_cpd(historia):
    estado = historia.estado(2016)
    assert estado["frecuencia_pais"].tolist() == pytest.approx([0.5] * len(estado))  # mitad ES, mitad PT
    solo_espana = fmun.Historia(historia.tabla, historia.cpd[historia.cpd["pais"] == "ES"])
    assert solo_espana.estado(2016)["frecuencia_pais"].tolist() == estado["frecuencia_pais"].tolist()
    assert "frecuencia_pais" not in fmun.FEATURES_MODELO
    assert "frecuencia_pais" in mmun.candidatos()["poisson_frecuencia_pais"][1]


def test_diferencia_captura_cero_si_ordenan_igual_y_positiva_si_gana():
    reales = np.zeros(200)
    reales[:40] = 1
    bueno, malo = np.arange(200, 0, -1.0), np.arange(200.0)
    igual = mmun.diferencia_captura(reales, bueno, bueno)
    assert (igual["diferencia_pp"], igual["inferior_pp"], igual["superior_pp"], igual["concluyente"]) == (0, 0, 0, False)
    gana = mmun.diferencia_captura(reales, bueno, malo)
    assert gana["diferencia_pp"] == 100 and gana["concluyente"]


def test_contraste_devianza_aplica_la_regla_o_significativo_o_la_referencia():
    rng = np.random.default_rng(0)
    tasa = rng.gamma(0.5, 1.0, 3000)
    p = pd.DataFrame({"codigo": np.arange(3000), "y": rng.poisson(tasa), "bueno": np.maximum(tasa, 1e-6), mmun.REFERENCIA: tasa.mean()})
    c = mmun.contraste_devianza(p, "bueno")
    assert c["significativo"] and not c["usa_referencia"] and c["mejora_pct"] > 0
    peor = mmun.contraste_devianza(p.rename(columns={"bueno": mmun.REFERENCIA, mmun.REFERENCIA: "malo"}), "malo")
    assert peor["usa_referencia"] and peor["mejora_pct"] < 0
    assert mmun.contraste_devianza(p, mmun.REFERENCIA) is None


@pytest.mark.parametrize(("puesto", "cpd", "habitantes", "esperado"), [
    (3, 2, 1e6, "acierto: ya había"), (40, 0, 2e5, "acierto: sin CPD"), (90, 1, 1e5, "fallo: ya había"),
    (900, 0, 3000, "fallo: municipio pequeño"), (90, 0, 1e5, "fallo: primer CPD")])
def test_explicar_acierto_y_fallo(puesto, cpd, habitantes, esperado):
    assert mmun.explicar(puesto, cpd, habitantes).startswith(esperado)


# ---------------------------------------------------------------- validación y examen

def test_validar_elige_sin_mirar_espana(historia, monkeypatch):
    rapidos = {k: v for k, v in mmun.candidatos().items() if k in (mmun.REFERENCIA, mmun.REGLA, "poisson_poblacion_propios")}
    monkeypatch.setattr(mmun, "candidatos", lambda: rapidos)
    r = mmun.validar(historia)
    assert set(r["predicciones"]["pais"]) == {"PT"}  # España no entra ni en el entrenamiento ni en la elección
    assert sorted(r["predicciones"]["origen"].unique()) == list(mmun.ORIGENES_VALIDACION)
    assert r["elegido"] != mmun.REGLA  # la regla ordena, pero no prevé un número
    assert r["metricas"].set_index("modelo")["devianza_x1000"].idxmin() == r["elegido"]


def test_examinar_entrena_sin_espana_y_ordena_todos_sus_municipios(historia, monkeypatch):
    vistos = []
    original = mmun._ajustar
    monkeypatch.setattr(mmun, "_ajustar", lambda nombre, t: (vistos.append((set(t["pais"]), t["origen"].max())), original(nombre, t))[1])
    monkeypatch.setattr(mmun, "CAMPUS_HIPERESCALA", {"ES_00004": "Prueba"})
    e = mmun.examinar(historia, "poisson_poblacion_propios")
    assert all(paises == {"PT"} and ultimo == mmun.ORIGEN_EXAMEN - 1 for paises, ultimo in vistos)  # nada posterior a 2019
    n = len(e["espana"])
    for columna in ("puesto_modelo", "puesto_poblacion", "puesto_regla"):
        assert sorted(e["espana"][columna]) == list(range(1, n + 1))
    assert e["aciertos"]["altas"].sum() == e["metricas"].loc[e["metricas"]["zona"] == "España", "cpd_nuevos"].iloc[0]
    assert e["campus"]["operador"].tolist() == ["Prueba"]
    assert set(e["importancia"]["grupo"]) == set(mmun.GRUPOS_IMPORTANCIA)
    q = e["clasificacion"].set_index("modelo")
    assert q.index[0] == "poisson_poblacion_propios" and "siempre_no" in q.index
    assert (q[["vp", "fp", "fn", "vn"]].sum(axis=1) == n).all()  # cada municipio cae en una sola casilla


def test_los_grupos_de_importancia_cubren_todas_las_variables():
    agrupadas = [c for grupo in mmun.GRUPOS_IMPORTANCIA.values() for c in grupo]
    assert sorted(agrupadas) == sorted(fmun.FEATURES_MODELO)
    # R-3: todas documentadas, también la frecuencia del país, que solo usa un candidato.
    assert {f.nombre for f in fmun.diccionario_features_municipio()} == {*fmun.FEATURES_MODELO, "frecuencia_pais"}


def test_ficha_del_modelo_ordena_por_devianza_y_no_inventa_un_acierto(tmp_path):
    pd.DataFrame({"modelo": ["a", "b", "regla"], "devianza_x1000": [9.0, 8.0, np.nan], "roc_auc": [0.9, 0.95, 0.96],
                  "captura_top1pct_pct": [60.0, 70.0, 71.0]}).to_csv(tmp_path / "metricas_cpd_municipal.csv", index=False)
    c = fichas.candidatos(("cpd_municipal", None), "b", [], tmp_path)
    assert [f["modelo"] for f in c] == ["b", "a", "regla"]
    assert c[0]["validacion"] is None and c[0]["devianza"] == 8.0 and c[2]["devianza"] is None
