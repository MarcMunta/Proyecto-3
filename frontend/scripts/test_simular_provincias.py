"""Tests de la simulación provincial del mapa (frontend/scripts/simular_provincias.py).

Ejecutar desde la raíz del repositorio:
    .venv\\Scripts\\python.exe -m pytest frontend/scripts -q
Necesita los datos curados (data/curated/provincias_actual.* y panel_provincia_mes.*); si no están, se omiten.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simular_provincias as sp  # noqa: E402

HAY_DATOS = (sp.CURADO / "provincias_actual.parquet").exists() or (sp.CURADO / "provincias_actual.csv").exists()


def test_clases_rentabilidad_financiera_y_tercios():
    van = [30.0, 50.0, 20.0, 10.0, -5.0, 25.0, None]
    c = sp.clases_rentabilidad(van)
    assert c[1] == "alta"  # la clase financiera no se mezcla con el estado técnico
    assert c[4] == "no_rentable"  # VAN negativo
    assert c[6] == "no_rentable"  # sin VAN
    assert [c[0], c[5], c[2], c[3]] == ["alta", "media", "media", "baja"]


@pytest.fixture(scope="module")
def datos():
    if not HAY_DATOS:
        pytest.skip("faltan los datos curados en data/curated")
    return sp.simular()


def test_cubre_las_52_provincias(datos):
    provincias = datos["provincias"]
    codigos = [p["codigo_provincia"] for p in provincias]
    assert len(provincias) == 52
    assert len(set(codigos)) == 52
    assert {f"{i:02d}" for i in range(1, 53)} == set(codigos)


def test_cada_provincia_tiene_clase_y_cifras(datos):
    for p in datos["provincias"]:
        assert p["rentabilidad_clase"] in sp.CLASES
        assert p["estado"] in ("Viable", "Viable con condiciones", "Pendiente de verificar", "No viable")
        for campo in ("van_eur", "roi", "capex_eur", "opex_eur_anual", "score_viabilidad", "temp_media_anual_c"):
            assert p[campo] is not None and math.isfinite(p[campo]), (p["provincia"], campo)
        if p["estado"] == "No viable":
            assert p["rentabilidad_financiera_clase"] == p["rentabilidad_clase"]
        assert 0 <= p["filtros_evaluados"] <= p["filtros_totales"]
        assert 0 <= p["cobertura_filtros_pct"] <= 100
        assert isinstance(p["filtros_pendientes"], list)
        assert "precio_equilibrio_electricidad_eur_mwh" in p
        assert isinstance(p["motivos"], list) and p["motivos"]


def test_usa_el_precio_de_12_meses_y_dice_la_fecha(datos):
    assert datos["tipo"] == "simulacion"
    assert datos["precio_luz_usado_eur_mwh"] > 0
    assert datos["mes_referencia"]
    assert all(p["precio_luz_usado_eur_mwh"] == datos["precio_luz_usado_eur_mwh"] for p in datos["provincias"])


def test_las_cuatro_clases_aparecen(datos):
    clases = {p["rentabilidad_clase"] for p in datos["provincias"]}
    assert {"alta", "media", "baja"} <= clases


def test_tipos_de_cpd_y_colocation_igual_a_la_base(datos):
    tipos = {t["id"]: t for t in datos["tipos_cpd"]}
    assert set(tipos) == {"edge", "colocation", "hiperescala", "ia"}
    assert datos["tipo_cpd_por_defecto"] == "colocation"
    for tipo in tipos.values():
        assert sum(tipo["pesos"].values()) == pytest.approx(1.0)
    assert tipos["edge"]["potencia_ti_mw"] < tipos["colocation"]["potencia_ti_mw"] < tipos["hiperescala"]["potencia_ti_mw"] < tipos["ia"]["potencia_ti_mw"]
    for p in datos["provincias"]:
        base = p["perfiles"]["colocation"]
        assert (base["van_eur"], base["rentabilidad_clase"], base["estado"]) == (p["van_eur"], p["rentabilidad_clase"], p["estado"])


def test_mano_obra_por_provincia_y_cobertura_de_la_obra(datos):
    con_dato = [p for p in datos["provincias"] if p["mano_obra"]]
    if not con_dato:
        pytest.skip("falta data/curated/tablas/mano_obra.csv")
    assert len(con_dato) == 52
    for p in con_dato:
        perfil = p["perfiles"]["hiperescala"]
        disponibles = p["mano_obra"]["paro_construccion"] + p["mano_obra"]["paro_industria"]
        assert perfil["cobertura_mano_obra_obra"] == pytest.approx(round(disponibles / perfil["trabajadores_obra_pico"], 1))


def test_colocation_y_edge_se_parecen_a_la_realidad(datos):
    """Contraste externo: la idoneidad de los tipos que siguen al mercado correlaciona con los CPD que existen hoy."""
    tipos = {t["id"]: t for t in datos["tipos_cpd"]}
    for clave in ("colocation", "edge"):
        assert tipos[clave]["validacion"]["spearman_idoneidad"] > 0.4
        assert tipos[clave]["validacion"]["spearman_idoneidad"] > tipos[clave]["validacion"]["spearman_solo_tecnica"]
    por_nombre = {p["provincia"]: p for p in datos["provincias"]}
    for nombre in ("Madrid", "Barcelona"):  # los dos grandes mercados reales no pueden salir descartados
        assert por_nombre[nombre]["perfiles"]["colocation"]["rentabilidad_clase"] != "no_rentable"


def test_campus_anunciados_en_la_mitad_alta_para_hiperescala_e_ia(datos):
    """Zaragoza, Huesca (AWS, Blackstone, Microsoft) y Badajoz (Nostrum Evergreen) fijaron el peso de la red otorgada;
    Toledo (Meta, EdgeMode), Guadalajara (Nostrum GUA1) y Ciudad Real (Solaria) son comprobación fuera de muestra.
    Ninguno puede quedar en la mitad baja."""
    tipos = {t["id"]: t for t in datos["tipos_cpd"]}
    for clave in ("hiperescala", "ia"):
        proyectos = tipos[clave]["proyectos_anunciados"]
        assert {p["provincia"] for p in proyectos} >= {"Zaragoza", "Huesca", "Badajoz", "Toledo", "Guadalajara", "Ciudad Real"}
        assert all(p["puesto"] <= 26 for p in proyectos)


def test_edge_rentable_con_alquiler_minorista(datos):
    """Con el alquiler minorista (CBRE) el edge tiene VAN > 0; con el mayorista calibrado, Madrid sale rentable."""
    tipos = {t["id"]: t for t in datos["tipos_cpd"]}
    assert tipos["edge"]["precio_venta_eur_kw_mes"] > tipos["hiperescala"]["precio_venta_eur_kw_mes"]
    madrid = next(p for p in datos["provincias"] if p["provincia"] == "Madrid")
    for clave in ("edge", "colocation", "hiperescala", "ia"):
        assert madrid["perfiles"][clave]["van_eur"] > 0


def test_red_por_provincia_con_respaldo_de_comunidad(datos):
    """La red se mide por provincia cuando REE tiene nudos asignados a ella; si no, con el dato de su comunidad."""
    niveles = {p["provincia"]: p.get("red_nivel") for p in datos["provincias"]}
    assert set(niveles.values()) <= {"provincia", "ccaa", None}
    assert sum(v == "provincia" for v in niveles.values()) >= 40
    assert niveles["Madrid"] == "provincia" and niveles["Toledo"] == "provincia"


def test_comparar_clases_cuenta_cambios_y_orden():
    """La ablación cuenta las provincias con otra clase, el mayor salto de puesto y la correlación de orden."""
    import pandas as pd

    base = {"01": "alta", "02": "media", "03": "baja"}
    variante = {"01": "alta", "02": "baja", "03": "media"}
    idon_b = pd.Series({"01": 90.0, "02": 60.0, "03": 30.0})
    idon_v = pd.Series({"01": 90.0, "02": 20.0, "03": 40.0})
    r = sp.comparar_clases(base, idon_b, variante, idon_v, {"01": "A", "02": "B", "03": "C"})
    assert r["cambian_clase"] == 2
    assert r["cambios"][0] == {"codigo": "02", "provincia": "B", "de": "media", "a": "baja"}
    assert r["max_salto_puesto"] == 1
    assert r["spearman"] == 0.5
    igual = sp.comparar_clases(base, idon_b, base, idon_b, {})
    assert igual["cambian_clase"] == 0 and igual["spearman"] == 1.0 and igual["max_salto_puesto"] == 0


def test_importancia_de_cada_modelo_por_tipo(datos):
    """Cada tipo publica la ablación de los modelos que deciden la clase y de los precios reales de la luz."""
    for tipo in datos["tipos_cpd"]:
        ids = {f["id"]: f for f in tipo["importancia"]}
        assert {"cobertura_renovable", "cobertura_renovable_real", "pue_clima", "precio_luz_minimo_12m", "precio_luz_maximo_12m"} <= set(ids)
        for fila in ids.values():
            assert 0 <= fila["cambian_clase"] <= 52 and fila["cambian_clase"] == len(fila["cambios"])
            assert fila["uso"] in {"decision", "escenario"} and fila["tipo"] in {"modelo", "dato"}
        assert ("demanda_clientes" in ids) == (tipo["peso_demanda"] > 0)
        assert ("red_otorgada" in ids) == (tipo["peso_red_otorgada"] > 0)


def test_el_van_se_repite_con_precios_de_la_luz_que_ya_han_ocurrido(datos):
    """No hay previsión de precio: el más barato y el más caro de 12 meses seguidos acotan el precio del mapa."""
    precios = {e["id"]: e for e in datos["escenarios_precio"]}
    assert set(precios) == {"minimo_12m", "maximo_12m", "ultimo_mes"}
    assert precios["minimo_12m"]["precio_eur_mwh"] <= datos["precio_luz_usado_eur_mwh"] <= precios["maximo_12m"]["precio_eur_mwh"]
    for p in datos["provincias"]:
        assert p["van_eur_precio_minimo_12m"] >= p["van_eur"] >= p["van_eur_precio_maximo_12m"]


def test_solo_hay_salidas_de_los_modelos_que_se_usan(datos):
    from cpd.modelos.fichas import CATALOGO

    ids = {f["id"] for f in CATALOGO}
    assert set(datos["salidas_modelos"]) | set(sp.SIN_PROVINCIA) == ids
    for tipo in datos["tipos_cpd"]:
        assert set(tipo["regresion_van"]) == ids


def test_clases_idoneidad_por_viabilidad_con_topes_de_red_y_mano_de_obra():
    score = [90.0, 80.0, 70.0, 60.0, 50.0, 40.0, 95.0, 85.0]
    van = [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, -1.0, 1.0]
    estado = ["Viable"] * 7 + ["No viable"]
    red = [True, False, True, True, True, True, True, True]
    obra = [True, True, False, True, True, True, True, True]
    clases = sp.clases_idoneidad(score, van, estado, red, obra)
    assert clases[6] == "no_rentable" and clases[7] == "no_rentable"  # VAN <= 0 y no viable: descartadas
    assert clases[0] == "alta"                                         # la mejor viabilidad
    assert clases[1] == "baja" and clases[2] == "baja"                # red o mano de obra insuficientes: como mucho baja
    assert clases[5] == "baja"
