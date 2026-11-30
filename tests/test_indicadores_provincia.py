"""Tests de los indicadores territoriales por provincia (cpd.fuentes.indicadores_provincia). Datos de PRUEBA."""

from __future__ import annotations

import json

import pandas as pd
import pytest

from cpd.fuentes import indicadores_provincia as ip


def test_evolucion_poblacion_ignora_los_anios_sin_dato():
    """Un 0 es un año sin padrón (1997), no una población nula."""
    poblacion = pd.DataFrame({
        "codigo_provincia": ["01"] * 4,
        "anio": [2014, 2015, 2024, 2025],
        "poblacion": [0.0, 100.0, 120.0, 132.0],
    })
    r = ip.evolucion_poblacion(poblacion).loc["01"]
    assert r["poblacion"] == 132.0 and r["anio_poblacion"] == 2025
    assert r["variacion_poblacion_1_anio_pct"] == pytest.approx(10.0)
    assert r["variacion_poblacion_10_anios_pct"] == pytest.approx(32.0)


def test_envejecimiento_ponderado_por_la_poblacion_municipal(tmp_path):
    filas = []
    for municipio, poblacion, pct in (("01001 A", "100", 10.0), ("01002 B", "300", 30.0)):
        for anio, extra in (("2024", 0.0), ("2015", -5.0)):
            filas += [
                f"{municipio};;;Población;{anio};{poblacion}",
                f"{municipio};;;Porcentaje de población de 65 y más años;{anio};{str(pct + extra).replace('.', ',')}",
                f"{municipio};;;Edad media de la población;{anio};40",
            ]
    ruta = tmp_path / "adrh.csv"
    ruta.write_text("Municipios;Distritos;Secciones;Indicadores demográficos;Periodo;Total\n" + "\n".join(filas), encoding="utf-8")
    r = ip.envejecimiento(ruta).loc["01"]
    assert r["pct_65_mas"] == pytest.approx(25.0)  # (100 × 10 + 300 × 30) ÷ 400
    assert r["cambio_pct_65_mas_pp"] == pytest.approx(5.0)
    assert r["anio_demografia"] == 2024 and r["anio_demografia_base"] == 2015


def test_subestaciones_solo_en_espania_y_las_islas_con_las_suyas(tmp_path):
    def cuadrado(x0: float, y0: float) -> dict:
        return {"type": "Polygon", "coordinates": [[[x0, y0], [x0 + 1, y0], [x0 + 1, y0 + 1], [x0, y0 + 1], [x0, y0]]]}

    poligonos = tmp_path / "poligonos.geojson"
    poligonos.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"codigo_provincia": "28"}, "geometry": cuadrado(-4, 40)},
        {"type": "Feature", "properties": {"codigo_provincia": "07"}, "geometry": cuadrado(2, 39)},
    ]}), encoding="utf-8")
    overpass = tmp_path / "overpass.json"
    overpass.write_text(json.dumps({"elements": [
        {"type": "node", "lat": 40.5, "lon": -3.5, "tags": {"voltage": "400000;220000"}},  # Madrid, 400 kV
        {"type": "way", "center": {"lat": 39.5, "lon": 2.5}, "tags": {"voltage": "220000"}},  # Baleares, 220 kV
        {"type": "node", "lat": 35.0, "lon": -5.0, "tags": {"voltage": "400000"}},  # fuera de España: se descarta
    ]}), encoding="utf-8")
    assert len(ip._subestaciones((overpass,), poligonos)) == 2
    provincias = pd.DataFrame({"codigo_provincia": ["28", "07"], "lat_punto": [40.5, 39.5], "lon_punto": [-3.5, 2.6]})
    r = ip.distancia_subestaciones(provincias, (overpass,), poligonos)
    assert r.loc["28", "dist_subestacion_220_400_km"] == 0.0 and r.loc["28", "dist_subestacion_400_km"] == 0.0
    # Baleares solo cuenta las suyas: hay una de 220 kV cerca y ninguna de 400 kV (aunque Madrid tenga una).
    assert 0 < r.loc["07", "dist_subestacion_220_400_km"] < 10
    assert pd.isna(r.loc["07", "dist_subestacion_400_km"])


def test_temperatura_maxima_con_su_fecha_y_periodo():
    clima = pd.DataFrame({
        "fecha": ["2015-01-01", "2020-07-10", "2026-11-10"],
        "codigo_provincia": ["41"] * 3,
        "tmax_c": [15.0, 45.6, 20.0],
    })
    r = ip.temperatura_maxima(clima).loc["41"]
    assert r["tmax_diaria_max_c"] == 45.6 and r["fecha_tmax_max"] == "2020-07-10"
    assert r["tmax_desde"] == "2015-01-01" and r["tmax_hasta"] == "2026-11-10"

def test_catastro_suelo_suma_por_provincia_y_media_solo_con_valor(tmp_path, monkeypatch):
    """Suma por provincia; el valor medio solo usa los municipios que publican el valor (≥ 3 inmuebles)."""
    (tmp_path / "URBANA2026.xls").write_bytes(b"")
    (tmp_path / "PARCELAS2026.xls").write_bytes(b"")
    urbana = pd.DataFrame({"AREF": [2026, 2026, 2026], "COD_INE_PROV": ["2", "02", "28"],
                           "UU_INDUSTRIAL": [10, 2, 5], "V_CAT_INDUSTRIAL": [1_000_000.0, None, 500_000.0]})
    parcelas = pd.DataFrame({"COD_INE_PROV": ["02", "02", "28"], "SOLAR_URB": [100, 50, 7], "SOLARREST": [3, 1, 0],
                             "SOLAR10000": [10, 5, 1], "SUP_SOLAR": [200_000.0, 100_000.0, 5_000.0]})
    monkeypatch.setattr(pd, "read_excel", lambda ruta, **_: (urbana if "URBANA" in str(ruta) else parcelas).copy())
    r = ip.catastro_suelo(tmp_path)
    assert r.loc["02", "inmuebles_industriales"] == 12
    assert r.loc["02", "valor_catastral_medio_industrial_eur"] == pytest.approx(100_000.0)  # 1.000.000 ÷ 10
    assert r.loc["02", "solares_1_ha_o_mas"] == 4 and r.loc["02", "superficie_solares_ha"] == pytest.approx(30.0)
    assert r.loc["28", "solares_urbanos"] == 7 and r.loc["02", "anio_catastro"] == 2026
