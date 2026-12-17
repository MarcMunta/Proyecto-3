"""Páginas .html de las tablas: no pierden filas ni valores, no tocan los originales y no enseñan contactos."""
import hashlib
import json
import re

import duckdb
import pandas as pd
import pytest

from cpd.tablas_html import generar, lectores, resumen
from cpd.tablas_html.escritor import codificar, escribir_hoja
from cpd.tablas_html.lectores import OCULTO, Hoja


def _abrir(texto: str, filas: int) -> list[list]:
    """Lo mismo que hace el visor: deshace la lista de valores distintos y posiciones."""
    return [c if isinstance(c, list) else [c["v"][i] for i in c["i"]] if "i" in c else c["v"] * filas
            for c in json.loads(texto)]


def _leer_pagina(salida, capa, nombre) -> list[tuple[dict, list[list]]]:
    """Todas las hojas de una página con sus filas, juntando el trozo incrustado y los ficheros .js."""
    pagina = (salida / capa / f"{nombre}.html").read_text(encoding="utf-8")
    meta = json.loads(re.search(r'id="meta">(.*?)</script>', pagina, re.S)[1])
    dentro = {int(k): t for k, t in re.findall(r'data-trozo="(\d+)">(.*?)</script>', pagina, re.S)}
    hojas = []
    for k, hoja in enumerate(meta["hojas"]):
        columnas = [[] for _ in hoja["columnas"]]
        for n in range(hoja["trozos"]):
            if n == 0 and k in dentro:
                texto = dentro[k]
            else:
                guion = (salida / "datos" / capa / nombre / f"h{k}_{n:05d}.js").read_text(encoding="utf-8")
                assert guion.startswith(f"P3({k},{n},") and guion.endswith(");")
                texto = guion.split(",", 2)[2][:-2]
            for destino, valores in zip(columnas, _abrir(texto, min(hoja["tam"], hoja["filas"] - n * hoja["tam"])),
                                        strict=True):
                destino.extend(valores)
        hojas.append((hoja, columnas))
    return hojas


@pytest.fixture
def proyecto(tmp_path):
    """Un proyecto en pequeño: un CSV, un JSON de PeeringDB y un Excel en Bronze, una tabla Silver y una Gold."""
    crudo = tmp_path / "data" / "raw"
    crudo.mkdir(parents=True)
    (crudo / "paro.csv").write_text("municipio,total\n" + "".join(f"M{i},{i}\n" for i in range(5000)), encoding="utf-8")
    (crudo / "fac.json").write_text(json.dumps([
        {"id": 1, "name": "CPD </script> uno", "tech_email": "persona@ejemplo.es", "sales_phone": "+34 600 000 000",
         "notes": "Escribe a otra@ejemplo.es"},
        {"id": 2, "name": "CPD dos", "tech_email": "", "sales_phone": "", "notes": ""}]), encoding="utf-8")
    with pd.ExcelWriter(crudo / "libro.xlsx") as libro:
        pd.DataFrame([["Aviso legal"]]).to_excel(libro, sheet_name="Disclaimer", header=False, index=False)
        pd.DataFrame({"día": ["2026-01-01", "2026-01-02"], "precio": [10.5, None]}).to_excel(libro, sheet_name="Datos",
                                                                                           index=False)
    ruta = tmp_path / "almacen.duckdb"
    with duckdb.connect(str(ruta)) as con:
        for esquema in ("bronze", "silver", "gold", "dw", "meta"):
            con.execute(f"CREATE SCHEMA {esquema}")
        con.execute(f"CREATE VIEW bronze.paro AS SELECT * FROM read_csv('{(crudo / 'paro.csv').as_posix()}', "
                    "all_varchar=true, filename=true)")
        con.execute(f"CREATE VIEW bronze.api_peeringdb_fac AS SELECT '{(crudo / 'fac.json').as_posix()}' AS filename, "
                    "NULL AS documento")
        con.execute("CREATE TABLE silver.paro AS SELECT i AS id, i / 3.0::DOUBLE AS tasa, DATE '2026-01-01' + i::INT AS "
                    "dia, i % 2 = 0 AS par, CASE WHEN i = 7 THEN NULL ELSE 'x' END AS texto FROM range(3000) t(i)")
        con.execute("""CREATE TABLE gold.ficha AS SELECT '{"magnitud": 3, "candidatos":
            [{"modelo": "a", "error": 1.5}, {"modelo": "b", "error": 2.0}]}'::JSON AS documento""")
        con.execute("CREATE TABLE dw.dim AS SELECT 1 AS id")
        con.execute("CREATE TABLE meta.catalogo (capa VARCHAR, esquema VARCHAR, tabla VARCHAR, tipo VARCHAR, "
                    "formato VARCHAR, origen VARCHAR, relacion VARCHAR)")
        con.executemany("INSERT INTO meta.catalogo VALUES (?, ?, ?, ?, ?, ?, ?)", [
            ("bronze", "bronze", "paro", "vista", "csv", "data/raw/paro.csv", "Alimenta silver: paro"),
            ("bronze", "bronze", "api_peeringdb_fac", "vista", "json", "data/raw/fac.json", None),
            ("bronze", "bronze", "libro", "fichero", "fichero", "data/raw/libro.xlsx", None),
            ("silver", "silver", "paro", "tabla", "duckdb", "data/clean/paro.parquet", "Sale de bronze: paro"),
            ("gold", "gold", "ficha", "tabla", "json", "data/curated/ficha.json", None),
            ("gold", "dw", "dim", "vista", "duckdb", "", None)])
    return tmp_path, ruta


def _huellas(raiz) -> dict:
    return {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in raiz.rglob("*") if p.is_file()}


def test_paginas_con_todas_las_filas_y_originales_intactos(proyecto):
    raiz, almacen = proyecto
    antes = _huellas(raiz)
    salida = raiz / "paginas"
    indice = generar(almacen, salida, raiz)
    assert {p: h for p, h in _huellas(raiz).items() if salida not in p.parents} == antes

    (hoja, columnas), = _leer_pagina(salida, "bronze", "paro")
    assert hoja["filas"] == 5000 and hoja["trozos"] > 1
    assert columnas == [[f"M{i}" for i in range(5000)], [str(i) for i in range(5000)]]

    (hoja, columnas), = _leer_pagina(salida, "silver", "paro")
    with duckdb.connect(str(almacen), read_only=True) as con:
        filas = con.execute("SELECT id, tasa, strftime(dia, '%Y-%m-%d'), par, texto FROM silver.paro").fetchall()
    assert list(zip(*columnas)) == filas
    assert [c["t"] for c in hoja["columnas"]] == ["num", "num", "txt", "bool", "txt"]

    portada = indice.read_text(encoding="utf-8")
    enlaces = re.findall(r'<li><a href="([^"]+)"', portada)
    assert sorted(enlaces) == ["bronze/api_peeringdb_fac.html", "bronze/libro.html", "bronze/paro.html",
                               "gold/dw_dim.html", "gold/ficha.html", "silver/paro.html"]
    assert all((salida / e).is_file() for e in enlaces)
    assert 'href="../silver/paro.html"' in (salida / "bronze" / "paro.html").read_text(encoding="utf-8")


def test_contactos_de_peeringdb_ocultos(proyecto):
    raiz, almacen = proyecto
    salida = raiz / "paginas"
    generar(almacen, salida, raiz)
    (hoja, columnas), = _leer_pagina(salida, "bronze", "api_peeringdb_fac")
    datos = dict(zip([c["n"] for c in hoja["columnas"]], columnas))
    assert datos["tech_email"] == [OCULTO, ""] and datos["sales_phone"] == [OCULTO, ""]
    assert datos["notes"][0] == f"Escribe a {OCULTO}"
    assert datos["name"][0] == "CPD </script> uno"          # un texto con etiquetas no rompe la página
    for fichero in salida.rglob("*"):
        if fichero.is_file():
            texto = fichero.read_text(encoding="utf-8")
            assert "@ejemplo.es" not in texto and "600 000" not in texto and raiz.as_posix() not in texto


def test_excel_y_documento_json_en_hojas(proyecto):
    raiz, almacen = proyecto
    salida = raiz / "paginas"
    generar(almacen, salida, raiz)
    avisos, datos = _leer_pagina(salida, "bronze", "libro")
    assert avisos[0]["nombre"] == "Disclaimer" and avisos[1] == [["Aviso legal"]]
    assert [c["n"] for c in datos[0]["columnas"]] == ["día", "precio"]
    assert datos[1] == [["2026-01-01", "2026-01-02"], [10.5, None]]
    pagina = (salida / "bronze" / "libro.html").read_text(encoding="utf-8")
    assert '"inicial":1' in pagina                          # se abre por la hoja con datos, no por el aviso legal
    generales, candidatos = _leer_pagina(salida, "gold", "ficha")
    assert generales[1] == [["magnitud"], [3]]
    assert candidatos[1] == [["a", "b"], [1.5, 2.0]]


def test_solo_rehace_las_pedidas_y_no_borra_carpetas_ajenas(proyecto):
    raiz, almacen = proyecto
    salida = raiz / "paginas"
    generar(almacen, salida, raiz)
    hechas = []
    indice = generar(almacen, salida, raiz, solo=["libro"], avisar=hechas.append)
    assert len(hechas) == 1 and hechas[0].startswith("bronze/libro")
    assert len(re.findall(r'<li><a href=', indice.read_text(encoding="utf-8"))) == 6
    ajena = raiz / "ajena"
    ajena.mkdir()
    (ajena / "mio.txt").write_text("no borrar", encoding="utf-8")
    with pytest.raises(ValueError, match="otros ficheros"):
        generar(almacen, ajena, raiz)
    assert (ajena / "mio.txt").read_text(encoding="utf-8") == "no borrar"


def test_codificar_distingue_tipos_y_huecos():
    valores = [1, 1.0, True, "1", None, float("nan"), 1, 1]
    abierto, = _abrir(codificar([valores]), len(valores))
    assert [repr(v) for v in abierto] == ["1", "1.0", "True", "'1'", "None", "None", "1", "1"]


def test_tabla_pequena_entera_en_la_pagina_y_sin_filas(tmp_path):
    datos, trozo = escribir_hoja(Hoja("", ["a"], [[[1, 2]]], ["num"]), tmp_path / "x", 0, 1000)
    assert (datos["filas"], datos["trozos"], json.loads(trozo)) == (2, 1, [[1, 2]])
    vacia, trozo = escribir_hoja(Hoja("", ["a"], [], ["num"]), tmp_path / "x", 0, 1000)
    assert (vacia["filas"], vacia["trozos"], trozo) == (0, 0, None)
    assert not (tmp_path / "x").exists()


def test_cabecera_repetida_y_de_varias_filas(tmp_path):
    """SEPE: un título encima y la cabecera en cada fichero. REE: la cabecera ocupa varias filas."""
    for anio in (2023, 2024):
        (tmp_path / f"p{anio}.csv").write_text(f"TÍTULO,,\nmes,lugar,total\n{anio}01,A,5\n", encoding="utf-8")
    (tmp_path / "ree.csv").write_text("Nudo,POSICIONES,,\n,Gen,,Con\n,E,P,E\nN1,1,2,3\n", encoding="utf-8")
    with duckdb.connect() as con:
        opciones = "header=true, all_varchar=true, filename=true, null_padding=true"
        con.execute(f"CREATE VIEW sepe AS SELECT * FROM read_csv('{tmp_path.as_posix()}/p*.csv', {opciones})")
        con.execute(f"CREATE VIEW ree AS SELECT * FROM read_csv('{tmp_path.as_posix()}/ree.csv', {opciones})")
        sepe, = lectores.hojas_csv(con, "sepe")
        assert sepe.columnas == ["mes", "lugar", "total", "fichero"]
        lote, = list(sepe.lotes)
        assert sorted(zip(*lote)) == [("202301", "A", "5", "p2023.csv"), ("202401", "A", "5", "p2024.csv")]
        ree, = lectores.hojas_csv(con, "ree")
        assert ree.columnas == ["Nudo", "POSICIONES / Gen / E", "POSICIONES / Gen / P", "POSICIONES / Con / E"]
        assert list(ree.lotes) == [[["N1"], ["1"], ["2"], ["3"]]]


def test_cada_capa_abre_su_pagina_con_resumen_tablas_y_columnas(proyecto):
    raiz, almacen = proyecto
    with duckdb.connect(str(almacen)) as con:
        con.execute("CREATE TABLE meta.columnas (capa VARCHAR, esquema VARCHAR, tabla VARCHAR, columna VARCHAR, "
                    "tipo VARCHAR, descripcion VARCHAR)")
        con.execute("INSERT INTO meta.columnas VALUES ('silver', 'silver', 'paro', 'tasa', 'DOUBLE', "
                    "'Paro entre población activa [%]')")
    salida = raiz / "paginas"
    portada = generar(almacen, salida, raiz).read_text(encoding="utf-8")
    assert all(f'<a class="ir-capa" href="{capa}.html">' in portada for capa in ("bronze", "silver", "gold"))

    silver = (salida / "silver.html").read_text(encoding="utf-8")
    assert re.findall(r'<a class="que" href="([^"]+)"', silver) == ["silver/paro.html"]  # la tabla abre sus filas
    assert "3.000 filas" in silver and "Qué se ha hecho" in silver and 'class="barras"' in silver
    assert "<td><code>tasa</code></td><td>decimal</td><td>Paro entre población activa [%]</td>" in silver
    assert "<td><code>dia</code></td><td>texto</td>" in silver  # sin meta.columnas, el tipo del visor

    bronze = (salida / "bronze.html").read_text(encoding="utf-8")
    assert "Esta fuente trae 2 hojas; aquí, las columnas de «Datos»" in bronze
    assert 'href="silver/paro.html"' in bronze  # la relación «Alimenta silver: paro», enlazada
    assert 'aria-current="page"' in bronze and 'href="gold.html"' in bronze
    assert re.findall(r'<a class="que" href="([^"]+)"', (salida / "gold.html").read_text(encoding="utf-8")) == [
        "gold/dw_dim.html", "gold/ficha.html"]
    assert 'href="../bronze.html"' in (salida / "bronze" / "paro.html").read_text(encoding="utf-8")


def test_resumen_de_bronze_sale_del_catalogo():
    tablas = [{"nombre": "a", "titulo": "INE: padrón", "filas": 30, "columnas": 2},
              {"nombre": "b", "titulo": "INE: paro", "filas": 10, "columnas": 3},
              {"nombre": "c", "titulo": "NASA POWER: clima", "filas": 5, "columnas": 1}]
    catalogo = [{"nombre": "a", "formato": "csv", "ficheros": 2, "megabytes": 1.5},
                {"nombre": "b", "formato": "json", "ficheros": 10, "megabytes": 0.5},
                {"nombre": "c", "formato": "fichero", "ficheros": 1, "megabytes": 3.0}]
    hecho = resumen.resumir("bronze", tablas, catalogo)
    assert hecho.cifras == [("3", "tablas"), ("45", "filas"), ("13", "ficheros"), ("5 MB", "en disco")]
    assert [(b.etiqueta, b.valor) for b in hecho.graficos[0].barras] == [("INE", 40), ("NASA POWER", 5)]
    formatos = hecho.graficos[1].barras
    assert [b.etiqueta for b in formatos] == ["Excel, ZIP y PDF", "CSV", "JSON"]
    assert formatos[0].texto == "3 MB · 1 fichero"


def test_resumen_de_silver_y_gold():
    plata = [{"nombre": "s1", "titulo": "", "filas": 7, "columnas": 2}, {"nombre": "s2", "titulo": "", "filas": 3,
                                                                          "columnas": 1}]
    catalogo = [{"nombre": "s1", "formato": "csv + parquet", "relacion": "Sale de bronze: a, b; alimenta gold: g"},
                {"nombre": "s2", "formato": "csv", "relacion": None}]
    columnas = [{"tipo": "DOUBLE"}, {"tipo": "TIMESTAMP WITH TIME ZONE"}, {"tipo": "DOUBLE"}]
    hecho = resumen.resumir("silver", plata, catalogo, columnas=columnas)
    assert "1 de 2 tienen su origen anotado, y `s1` junta 2" in hecho.puntos[0]
    assert {b.etiqueta: b.valor for b in hecho.graficos[0].barras} == {"decimal": 2, "fecha y hora": 1}

    linaje = [{"modelo": "demanda", "nombre_modelo": "Demanda", "capa": "gold", "esquema": "gold", "tabla": "prev",
               "papel": "salida"},
              {"modelo": "demanda", "nombre_modelo": "Demanda", "capa": "silver", "esquema": "silver", "tabla": "x",
               "papel": "entrada"},
              {"modelo": "comun", "nombre_modelo": "Comunes", "capa": "gold", "esquema": "gold", "tabla": "fichas",
               "papel": "salida"}]
    oro = [{"nombre": n, "titulo": "", "filas": 1, "columnas": 1}
           for n in ("prev", "fichas", "dw_dim_tiempo", "dw_fact_x", "kpis")]
    hecho = resumen.resumir("gold", oro, [], linaje)
    assert {b.etiqueta: b.valor for b in hecho.graficos[0].barras} == {
        "Demanda": 1, "Comunes": 1, "Modelo en estrella (dw)": 2, "Panel, mapa y control del almacén": 1}
    assert ("1", "modelos") in hecho.cifras  # «comun» son salidas compartidas, no un modelo


def test_cifras_y_tipos_en_espanol():
    assert resumen.cantidad(15_667_615) == "15,7 millones" and resumen.cantidad(467_057) == "467.057"
    assert resumen.tipo_columna("TIMESTAMP WITH TIME ZONE") == "fecha y hora"
    assert resumen.tipo_columna(None, "crudo") == "número, tal cual llegó"


def test_portada_por_modelo_enlaza_cada_tabla_a_sus_filas(proyecto):
    raiz, almacen = proyecto
    with duckdb.connect(str(almacen)) as con:
        con.execute("CREATE TABLE meta.linaje (modelo VARCHAR, nombre_modelo VARCHAR, capa VARCHAR, esquema VARCHAR, "
                    "tabla VARCHAR, papel VARCHAR)")
        con.executemany("INSERT INTO meta.linaje VALUES (?, ?, ?, ?, ?, ?)", [
            ("paro", "Paro por provincia", "bronze", "bronze", "paro", "entrada (vía panel)"),
            ("paro", "Paro por provincia", "silver", "silver", "paro", "entrada"),
            ("paro", "Paro por provincia", "gold", "gold", "ficha", "salida"),
            ("otro", "Otro modelo", "modelo", None, "paro", "entrada (otro modelo)"),
            ("otro", "Otro modelo", "gold", "dw", "dim", "entrada")])
    portada = generar(almacen, raiz / "paginas", raiz).read_text(encoding="utf-8")

    paro = re.search(r'<article class="modelo" id="m-paro".*?</article>', portada).group(0)
    assert re.findall(r'<li class="m"><a href="([^"]+)"', paro) == [
        "bronze/paro.html", "silver/paro.html", "gold/ficha.html"]
    assert '<span class="papel">vía panel</span>' in paro and "usa 2 · escribe 1" in paro
    otro = re.search(r'<article class="modelo" id="m-otro".*?</article>', portada).group(0)
    assert '<a href="#m-paro">Paro por provincia</a>' in otro  # usa lo que calcula otro modelo
    assert 'href="gold/dw_dim.html"' in otro and '<span class="papel">entrada</span>' in otro
    assert 'data-vista="capa"' in portada and len(re.findall(r'<li><a href=', portada)) == 6  # la vista por capa sigue
