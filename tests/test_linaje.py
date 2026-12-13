"""Tests de las capas Bronze, Silver y Gold en DuckDB (cpd.linaje) y del catálogo HTML (cpd.catalogo), sin red."""

import csv
import json
import struct
import zipfile

import duckdb
import openpyxl
import pandas as pd
import pytest

from cpd import catalogo, linaje
from cpd.almacen import construir


def _escribir_json(ruta, valores):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps({"included": [{"attributes": {"values": [
        {"value": v, "datetime": f"2025-0{i + 1}-01T00:00:00"} for i, v in enumerate(valores)]}}]}), encoding="utf-8")


@pytest.fixture
def proyecto(tmp_path):
    """Raíz con data/raw (Bronze), data/curated (Silver y Gold) y un modelo con salidas."""
    raw = tmp_path / "data" / "raw"
    for i, anio in enumerate(range(2015, 2021)):  # 6 ficheros numerados: una sola vista
        _escribir_json(raw / "api" / "ree" / "demanda_ccaa" / f"13_{anio}.json", [100 + i, 200 + i])
    (raw / "api" / "miteco").mkdir(parents=True)
    # CSV con comillas y una fila con una columna de más (así llegan algunos ficheros crudos)
    (raw / "api" / "miteco" / "embalses.csv").write_text(
        'fecha,ambito,agua_hm3\n2025-01-05,"Tinto, Odiel y Piedras",97.4\n2025-01-12,Ebro,10,extra\n',
        encoding="utf-8")
    libro = openpyxl.Workbook()
    hoja = libro.active
    hoja.title = "Datos"
    hoja.append(["Título del informe"])
    hoja.append([])
    hoja.append(["provincia", "valor", "fecha"])
    hoja.append(["Madrid", 3.5, None])
    libro.save(raw / "api" / "miteco" / "informe.xlsx")
    (raw / "api" / "boe").mkdir(parents=True)
    (raw / "api" / "boe" / "norma.pdf").write_bytes(b"%PDF-1.4 prueba")
    registro = raw / "_registro_descargas.csv"
    with registro.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["fecha_descarga", "fuente", "descripcion", "url", "archivo", "tam_kb"])
        w.writerow(["2026-11-13T19:00:00", "REE", "Demanda", "https://apidatos.ree.es", "data/raw/api/ree", 1])

    curado = tmp_path / "data" / "curated"
    (curado / "tablas").mkdir(parents=True)
    (curado / "modelos").mkdir()
    pd.DataFrame({"codigo_provincia": ["08", "28"], "provincia": ["Barcelona", "Madrid"],
                  "codigo_ccaa": ["09", "13"]}).to_csv(curado / "tablas" / "provincias.csv", index=False)
    pd.DataFrame({"codigo_ccaa": ["13", "13"], "fecha": ["2025-01-01", "2025-02-01"],
                  "demanda_mwh": [100.0, 200.0]}).to_csv(curado / "tablas" / "ccaa_demanda.csv", index=False)
    pd.DataFrame({"codigo_provincia": ["08", "28"], "mes": pd.to_datetime(["2025-01-01", "2025-01-01"]),
                  "codigo_ccaa": ["09", "13"], "demanda_ccaa_mwh": [None, 100.0], "poblacion": [5e6, 7e6]}
                 ).to_parquet(curado / "panel_provincia_mes.parquet", index=False)
    pd.DataFrame({"columna": ["demanda_ccaa_mwh"], "descripcion": ["Demanda eléctrica de la CCAA (MWh)"]}).to_csv(
        curado / "diccionario_panel_provincia_mes.csv", index=False)
    pd.DataFrame({"codigo_provincia": ["08", "28"], "cpd_existentes": [12, 30]}).to_csv(
        curado / "provincias_actual.csv", index=False)
    pd.DataFrame({"modelo": ["ets", "naive"], "mape_pct": [4.0, 6.2]}).to_csv(
        curado / "modelos" / "anual_metricas_demanda.csv", index=False)
    (curado / "modelos" / "previsiones_1_anio.json").write_text(json.dumps({"demanda": [1, 2, 3]}), encoding="utf-8")
    return tmp_path, raw, curado, registro


def _construir(proyecto):
    raiz, raw, curado, registro = proyecto
    ruta = raiz / "almacen.duckdb"
    construir(ruta, curado, registro, ruta_historial=raiz / "historial.csv")
    return ruta


def test_grupos_bronze_agrupa_ficheros_numerados_y_separa_el_resto(proyecto):
    _, raw, _, _ = proyecto
    grupos = {g.nombre: g for g in linaje.grupos_bronze(raw)}
    demanda = grupos["api_ree_demanda_ccaa"]
    assert (demanda.formato, len(demanda.ficheros)) == ("json", 6)
    assert grupos["api_miteco_embalses"].formato == "csv"
    assert grupos["api_miteco_informe"].formato == "fichero"
    assert "_registro_descargas" not in " ".join(grupos)


def test_campos_json_recorre_rutas_y_agrupa_claves_numericas():
    campos = linaje.campos_json({"datos": {"2025-01-01": 1, "2025-02-01": 2},
                                 "included": [{"attributes": {"values": [{"value": 1.5}]}}]})
    assert campos["included[].attributes.values[].value"] == "número"
    assert any("<fecha o número>" in ruta for ruta in campos)
    assert not any("2025-02-01" in ruta for ruta in campos)


def test_cabecera_excel_salta_titulos_y_frases():
    filas = [["Título del informe"], [], ["provincia", "valor", "x" * 200], ["Madrid", 3.5, None]]
    fila, columnas = linaje._cabecera_de_filas(filas)
    assert fila == 3
    assert columnas == [("provincia", "texto"), ("valor", "número")]


def test_campos_dbf_lee_la_cabecera_del_shapefile(tmp_path):
    campos = [(b"GISCO_ID", b"C"), (b"POP_2024", b"N")]
    largo = 32 + 32 * len(campos) + 1
    cabecera = bytearray(32)
    cabecera[8:10] = struct.pack("<H", largo)
    for nombre, tipo in campos:
        bloque = bytearray(32)
        bloque[:len(nombre)] = nombre
        bloque[11:12] = tipo
        cabecera += bloque
    cabecera += b"\x0D"
    zip_ruta = tmp_path / "municipios.shp.zip"
    with zipfile.ZipFile(zip_ruta, "w") as zf:
        zf.writestr("LAU.dbf", bytes(cabecera))
        zf.writestr("LAU.shp", b"")
    grupo = linaje.GrupoBronze("municipios", "", "fichero", (zip_ruta,))
    columnas, nota = linaje.columnas_fichero(grupo)
    assert [(c, t) for c, t, _ in columnas] == [("LAU.dbf → GISCO_ID", "texto"), ("LAU.dbf → POP_2024", "número")]
    assert "LAU.shp" in nota


def test_cargar_capas_crea_bronze_silver_gold_y_meta(proyecto):
    ruta = _construir(proyecto)
    with duckdb.connect(str(ruta), read_only=True) as con:
        cat = con.execute("SELECT * FROM meta.catalogo").df().set_index(["esquema", "tabla"])
        cols = con.execute("SELECT * FROM meta.columnas").df()
        lin = con.execute("SELECT * FROM meta.linaje").df()
        # Bronze: los 6 JSON en una vista (un documento por fichero) y el CSV irregular se lee entero
        assert con.execute("SELECT count(*) FROM bronze.api_ree_demanda_ccaa").fetchall()[0][0] == 6
        assert con.execute("SELECT count(*) FROM bronze.api_miteco_embalses").fetchall()[0][0] == 2
        assert con.execute("SELECT ambito FROM bronze.api_miteco_embalses ORDER BY fecha").fetchall()[0][0] == \
            "Tinto, Odiel y Piedras"
        assert con.execute("SELECT count(*) FROM silver.ccaa_demanda").fetchall()[0][0] == 2
        assert con.execute("SELECT count(*) FROM gold.anual_metricas_demanda").fetchall()[0][0] == 2
        assert con.execute("SELECT count(*) FROM gold.panel_provincia_mes").fetchall()[0][0] == 2
    assert cat.loc[("bronze", "api_miteco_informe"), "tipo"] == "fichero"
    assert cat.loc[("bronze", "api_boe_norma"), "nota"].startswith("DuckDB no lee")
    assert "PDF" in cat.loc[("bronze", "api_boe_norma"), "nota"]
    excel = cols[cols.tabla == "api_miteco_informe"].columna.tolist()
    assert excel == ["Datos → provincia", "Datos → valor", "Datos → fecha"]
    campos = cols[cols.tabla == "api_ree_demanda_ccaa"].columna.tolist()
    assert "documento → included[].attributes.values[].value" in campos
    desc = cols[(cols.tabla == "panel_provincia_mes") & (cols.columna == "demanda_ccaa_mwh")].descripcion.iloc[0]
    assert desc == "Demanda eléctrica de la CCAA (MWh)"
    assert cat.loc[("silver", "ccaa_demanda"), "relacion"] == "Sale de bronze: api_ree_demanda_ccaa"
    demanda = lin[lin.modelo == "demanda"]
    assert {"bronze", "silver", "gold"} <= set(demanda.capa)
    assert ("gold", "anual_metricas_demanda", "salida") in set(zip(demanda.capa, demanda.tabla, demanda.papel))


def test_catalogo_escribe_indice_filas_y_csv(proyecto, tmp_path):
    raiz, _, _, _ = proyecto
    ruta = _construir(proyecto)
    salida = tmp_path / "catalogo"
    indice = catalogo.generar(ruta, salida, raiz)
    html = indice.read_text(encoding="utf-8")
    assert "bronze.api_ree_demanda_ccaa" in html and "gold.anual_metricas_demanda" in html
    assert "Datos → provincia" in html  # columnas del Excel que DuckDB no lee
    assert (salida / "filas" / "silver" / "ccaa_demanda.html").exists()
    assert (salida / "filas" / "bronze" / "api_miteco_embalses.html").exists()
    assert (salida / "filas" / "gold" / "dw_dim_provincia.html").exists()
    csv_demanda = (salida / "datos" / "silver" / "ccaa_demanda.csv").read_text(encoding="utf-8-sig")
    assert csv_demanda.splitlines()[0] == "codigo_ccaa;fecha;demanda_mwh"
    assert "13;2025-01-01;100,0" in csv_demanda
    assert (salida / "datos" / "gold" / "previsiones_1_anio.json").exists()  # documento JSON copiado tal cual


def test_visor_de_filas_formatea_fechas_y_vacios():
    df = pd.DataFrame({"mes": pd.to_datetime(["2025-01-01", None]), "codigo": ["08", "28"],
                       "valor": [1.5, float("nan")], "es_estimacion": [True, False]})
    columnas, filas = catalogo._columnas_visor(df)
    assert [c["tipo"] for c in columnas] == ["txt", "txt", "num", "bool"]  # «08» no es un número
    assert filas[0] == ["2025-01-01", "08", 1.5, True]
    assert filas[1] == [None, "28", None, False]
    html = catalogo.pagina_filas(df, "gold.prueba", "Prueba")
    assert "</script><script" not in html.split('id="datos"')[1].split("</script>")[0]


def test_generar_rechaza_un_almacen_sin_catalogo(tmp_path):
    ruta = tmp_path / "vacio.duckdb"
    duckdb.connect(str(ruta)).close()
    with pytest.raises(ValueError, match="meta.catalogo"):
        catalogo.generar(ruta, tmp_path / "salida", tmp_path)
