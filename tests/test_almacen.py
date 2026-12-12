"""Tests del almacén DuckDB (sin red): se construye a partir de tablas de ejemplo en una carpeta temporal."""

import csv

import duckdb
import pandas as pd
import pytest

from cpd.almacen import construir


@pytest.fixture
def datos(tmp_path):
    curado = tmp_path / "curated"
    tablas = curado / "tablas"
    tablas.mkdir(parents=True)
    pd.DataFrame({"codigo_provincia": ["01", "08", "28"], "provincia": ["Araba/Álava", "Barcelona", "Madrid"],
                  "ccaa": ["País Vasco", "Cataluña", "Madrid"]}).to_csv(tablas / "provincias.csv", index=False)
    pd.DataFrame({"codigo_provincia": ["01", "28"], "temperatura_actual_c": [9.5, 13.5]}).to_csv(
        tablas / "clima_actual.csv", index=False)
    panel = pd.DataFrame({
        "codigo_provincia": ["08", "08", "28", "28"],
        "mes": pd.to_datetime(["2025-11-01", "2026-01-01", "2025-11-01", "2026-01-01"]),
        "temp_media_c": [14.0, 10.0, 11.0, 6.0],
    })
    panel.to_parquet(curado / "panel_provincia_mes.parquet", index=False)
    pd.DataFrame({"codigo_provincia": ["08", "28"], "cpd_existentes": [12, 30]}).to_csv(
        curado / "provincias_actual.csv", index=False)
    registro = tmp_path / "_registro_descargas.csv"
    with registro.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["fecha_descarga", "fuente", "descripcion", "url", "archivo", "tam_kb"])
        w.writerow(["2026-11-13T19:00:00", "Open-Meteo", "Clima", "https://api.open-meteo.com", "data/raw/api/meteo", 1])
        w.writerow(["2026-11-13T19:05:00", "Open-Meteo", "Clima", "https://api.open-meteo.com", "data/raw/api/meteo", 2])
    return tmp_path / "almacen.duckdb", curado, registro


def test_construye_esquemas_y_tablas(datos):
    ruta, curado, registro = datos
    resumen = construir(ruta, curado, registro)
    assert resumen["fuentes.provincias"] == 3
    assert resumen["fuentes.clima_actual"] == 2
    assert resumen["modelo.panel_provincia_mes"] == 4
    assert resumen["modelo.provincias_actual"] == 2
    assert resumen["dw.dim_provincia"] == 3
    assert resumen["dw.dim_fuente"] == 1  # dos descargas de la misma fuente se agrupan


def test_codigos_conservan_ceros_a_la_izquierda(datos):
    ruta, curado, registro = datos
    construir(ruta, curado, registro)
    with duckdb.connect(str(ruta), read_only=True) as con:
        codigos = [r[0] for r in con.execute(
            "SELECT codigo_provincia FROM dw.dim_provincia ORDER BY 1").fetchall()]
    assert codigos == ["01", "08", "28"]


def test_dim_tiempo_cubre_todos_los_meses_del_panel(datos):
    ruta, curado, registro = datos
    construir(ruta, curado, registro)
    with duckdb.connect(str(ruta), read_only=True) as con:
        meses = [r[0] for r in con.execute("SELECT etiqueta FROM dw.dim_tiempo ORDER BY mes").fetchall()]
        filas_hecho = con.execute("SELECT count(*) FROM dw.fact_provincia_mes").fetchall()[0][0]
    assert meses == ["2025-11", "2025-12", "2026-01"]  # incluye el mes sin datos (diciembre)
    assert filas_hecho == 4


def test_sin_poblacion_no_hay_demanda_por_provincia(datos):
    ruta, curado, registro = datos
    assert "gold.demanda_provincia_mes" not in construir(ruta, curado, registro)


def test_demanda_por_provincia_reparte_la_de_la_comunidad_por_poblacion(datos):
    ruta, curado, registro = datos
    meses = pd.to_datetime(["2025-11-01", "2025-12-01", "2026-01-01"])
    panel = pd.DataFrame({
        "codigo_provincia": ["08"] * 3 + ["17"] * 3 + ["28"] * 3,
        "provincia": ["Barcelona"] * 3 + ["Girona"] * 3 + ["Madrid"] * 3,
        "codigo_ccaa": ["09"] * 6 + ["13"] * 3,
        "ccaa": ["Cataluña"] * 6 + ["Madrid"] * 3,
        "mes": list(meses) * 3,
        # Diciembre de Cataluña no pasó el control de calidad; la población de 2026 aún no está publicada.
        "demanda_ccaa_mwh": [1000.0, None, 2000.0] * 2 + [800.0, 900.0, 700.0],
        "poblacion": [300.0, 300.0, None, 100.0, 100.0, None, 500.0, 500.0, None],
    })
    panel.to_parquet(curado / "panel_provincia_mes.parquet", index=False)
    resumen = construir(ruta, curado, registro)
    assert resumen["gold.demanda_provincia_mes"] == 9
    with duckdb.connect(str(ruta), read_only=True) as con:
        tabla = con.execute("SELECT * FROM gold.demanda_provincia_mes").df()
    tabla["mes"] = pd.to_datetime(tabla["mes"]).dt.strftime("%Y-%m")
    fila = tabla.set_index(["codigo_provincia", "mes"])
    assert fila.loc[("08", "2025-11"), "demanda_provincia_mwh"] == pytest.approx(750.0)
    assert fila.loc[("17", "2025-11"), "demanda_provincia_mwh"] == pytest.approx(250.0)
    assert bool(fila.loc[("08", "2025-11"), "es_estimacion"])
    # Comunidad de una sola provincia: el dato de REData, sin estimar.
    assert fila.loc[("28", "2025-12"), "demanda_provincia_mwh"] == pytest.approx(900.0)
    assert not bool(fila.loc[("28", "2025-12"), "es_estimacion"])
    assert fila.loc[("28", "2025-12"), "cuota_poblacion"] == pytest.approx(1.0)
    # 2026: se usa la última población publicada (2025).
    assert fila.loc[("08", "2026-01"), "anio_poblacion"] == 2025
    assert fila.loc[("08", "2026-01"), "demanda_provincia_mwh"] == pytest.approx(1500.0)
    # Sin demanda válida de la comunidad, tampoco hay demanda de sus provincias.
    assert pd.isna(fila.loc[("08", "2025-12"), "demanda_provincia_mwh"])
    # La suma de las provincias devuelve la demanda de la comunidad.
    suma = tabla.dropna(subset=["demanda_ccaa_mwh"]).groupby(["codigo_ccaa", "mes"]).agg(
        provincias=("demanda_provincia_mwh", "sum"), ccaa=("demanda_ccaa_mwh", "first"))
    assert suma["provincias"].to_numpy() == pytest.approx(suma["ccaa"].to_numpy())


def test_registro_de_carga_y_reconstruccion(datos):
    ruta, curado, registro = datos
    construir(ruta, curado, registro)
    construir(ruta, curado, registro)  # reconstruir no duplica nada
    with duckdb.connect(str(ruta), read_only=True) as con:
        cargas = con.execute("SELECT count(*) FROM meta.carga").fetchall()[0][0]
    assert cargas == 4  # provincias, clima_actual, panel, provincias_actual
    assert not ruta.with_suffix(".tmp.duckdb").exists()
