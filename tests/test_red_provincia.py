"""Tests de la asignación de nudos de REE a provincia (cpd.fuentes.red_provincia), con datos sintéticos."""

import pandas as pd

from cpd.fuentes import red_provincia as rp


def _municipios() -> pd.DataFrame:
    return pd.DataFrame({
        "codigo_ccaa": ["08", "08", "08", "13"],
        "codigo_provincia": ["45", "19", "13", "28"],
        "codigo_municipio": ["45165", "19130", "13071", "28079"],
        "nombre_municipio": ["Talavera de la Reina", "Guadalajara", "Puertollano", "Madrid"],
    })


def _osm() -> pd.DataFrame:
    return pd.DataFrame({
        "clave": ["calera y chozas", "ruisenor norte", "ruisenor sur"],
        "codigo_provincia": ["45", "19", "13"],
        "codigo_ccaa": ["08", "08", "08"],
    })


def _nudos(nombres: list[str], ccaa: list[str], codigos: list[str]) -> pd.DataFrame:
    return pd.DataFrame({"nudo_ree": nombres, "codigo_ccaa": ccaa, "codigo_subestacion_ree": codigos,
                         "capacidad_demanda_rdt_disponible_mw": [100.0] * len(nombres),
                         "capacidad_demanda_rdt_otorgada_mw": [50.0] * len(nombres),
                         "capacidad_demanda_rdt_pendiente_mw": [0.0] * len(nombres)})


def test_clave_nombre_quita_tension_parentesis_y_palabras_vacias():
    assert rp.clave_nombre("GUILLENA (GUILLENA B) 220") == "guillena"
    assert rp.clave_nombre("Subestación de Calera y Chozas 400 kV") == "calera y chozas"
    assert rp.clave_nombre(None) == ""


def test_asigna_por_osm_municipio_y_comunidad_uniprovincial():
    nudos = _nudos(["CALERA Y CHOZAS 400", "PUERTOLLANO 220", "MORATA 400"], ["08", "08", "13"], ["1", "2", "3"])
    salida = rp.asignar_provincia(nudos, _osm(), _municipios()).set_index("nudo_ree")
    assert salida.loc["CALERA Y CHOZAS 400", "codigo_provincia"] == "45"
    assert salida.loc["CALERA Y CHOZAS 400", "metodo_provincia"] == "osm_exacto"
    assert salida.loc["PUERTOLLANO 220", "codigo_provincia"] == "13"
    assert salida.loc["PUERTOLLANO 220", "metodo_provincia"] == "municipio_exacto"
    assert salida.loc["MORATA 400", "codigo_provincia"] == "28"
    assert salida.loc["MORATA 400", "metodo_provincia"] == "comunidad_uniprovincial"


def test_no_adivina_si_es_ambiguo_o_no_aparece():
    # «Ruiseñor» está en dos provincias de OSM: ambiguo, sin provincia. «Desconocido» no aparece en ninguna fuente.
    nudos = _nudos(["RUISENOR 220", "DESCONOCIDO 220"], ["08", "08"], ["4", "5"])
    salida = rp.asignar_provincia(nudos, _osm(), _municipios())
    assert salida["codigo_provincia"].isna().all()


def test_misma_subestacion_hereda_la_provincia():
    nudos = _nudos(["CALERA Y CHOZAS 400", "CALERA 220"], ["08", "08"], ["9", "9"])
    salida = rp.asignar_provincia(nudos, _osm(), _municipios()).set_index("nudo_ree")
    assert salida.loc["CALERA 220", "codigo_provincia"] == "45"
    assert salida.loc["CALERA 220", "metodo_provincia"] in {"misma_subestacion", "osm_contiene"}


def test_capacidad_por_provincia_solo_con_asignados():
    nudos = _nudos(["CALERA Y CHOZAS 400", "DESCONOCIDO 220"], ["08", "08"], ["1", "2"])
    tabla = rp.capacidad_por_provincia(rp.asignar_provincia(nudos, _osm(), _municipios()))
    assert list(tabla["codigo_provincia"]) == ["45"]
    assert tabla.iloc[0]["otorgada_mw"] == 50.0 and tabla.iloc[0]["max_libre_mw"] == 100.0
