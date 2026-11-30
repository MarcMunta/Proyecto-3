"""Tests de cpd.fuentes.masas_agua: clasificación del estado y recuento por provincia (sin red)."""

from __future__ import annotations

import gzip
import json
from pathlib import Path

import pytest

from cpd.fuentes import masas_agua


def _cuadrado(x0: float, y0: float, lado: float = 1.0) -> dict:
    return {"type": "Polygon", "coordinates": [[[x0, y0], [x0 + lado, y0], [x0 + lado, y0 + lado],
                                                [x0, y0 + lado], [x0, y0]]]}


def _capa(carpeta: Path, capa: str, masas: list[tuple[str, str, dict]]) -> None:
    features = [{"type": "Feature", "geometry": geometria, "properties": {"cod_masa": codigo, "est_global": estado}}
                for codigo, estado, geometria in masas]
    carpeta.mkdir(parents=True, exist_ok=True)
    with gzip.open(masas_agua.ruta_capa(capa, carpeta), "wb") as fichero:
        fichero.write(json.dumps({"type": "FeatureCollection", "features": features}).encode("utf-8"))


@pytest.mark.parametrize("estado, esperado", [
    ("Bueno o mejor", "bueno"), ("Bueno", "bueno"), ("Peor que bueno", "peor"), ("Malo", "peor"),
    ("Sin datos (Q)", "sin_datos"), ("Sin datos", "sin_datos"), (None, "sin_datos"), ("", "sin_datos"),
])
def test_clasificar_estado(estado, esperado):
    assert masas_agua.clasificar_estado(estado) == esperado


def test_estado_por_provincia_cuenta_cada_masa_en_todas_las_provincias_que_toca(tmp_path):
    poligonos = tmp_path / "provincias.geojson"
    poligonos.write_text(json.dumps({"type": "FeatureCollection", "features": [
        {"type": "Feature", "properties": {"codigo_provincia": "01"}, "geometry": _cuadrado(0, 0)},
        {"type": "Feature", "properties": {"codigo_provincia": "02"}, "geometry": _cuadrado(1, 0)},
    ]}), encoding="utf-8")
    rio_compartido = {"type": "LineString", "coordinates": [[0.2, 0.5], [1.8, 0.5]]}  # cruza las dos provincias
    rio_01 = {"type": "LineString", "coordinates": [[0.1, 0.1], [0.3, 0.3]]}
    lejos = {"type": "LineString", "coordinates": [[5, 5], [6, 6]]}  # no toca ninguna provincia
    _capa(tmp_path, "superficial_lineas", [
        ("R1", "Bueno o mejor", rio_compartido), ("R2", "Peor que bueno", rio_01), ("R3", "Bueno o mejor", lejos),
        ("R1", "Bueno o mejor", rio_compartido),  # repetida: cuenta una vez
    ])
    _capa(tmp_path, "superficial_poligonos", [("L1", "Sin datos (Q)", _cuadrado(1.2, 0.2, 0.2))])
    _capa(tmp_path, "subterranea", [("S1", "Malo", _cuadrado(0.5, 0.2, 1.0))])

    tabla = masas_agua.estado_por_provincia(tmp_path, poligonos)

    p01, p02 = tabla.loc["01"], tabla.loc["02"]
    assert (p01["masas_superficiales"], p01["masas_superficiales_buen_estado"]) == (2, 1)
    assert p01["pct_masas_superficiales_buen_estado"] == pytest.approx(50.0)
    assert (p02["masas_superficiales"], p02["masas_superficiales_buen_estado"]) == (1, 1)
    assert p02["masas_sin_datos_estado"] == 1  # el lago sin evaluar no entra en el porcentaje
    assert p01["masas_subterraneas"] == p02["masas_subterraneas"] == 1
    assert p01["pct_masas_subterraneas_buen_estado"] == pytest.approx(0.0)


def test_estado_por_provincia_vacio_sin_capas(tmp_path):
    tabla = masas_agua.estado_por_provincia(tmp_path, tmp_path / "no_existe.geojson")
    assert tabla.empty
    assert list(tabla.columns) == list(masas_agua.COLUMNAS)
