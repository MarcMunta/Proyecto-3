"""
Todas las tablas del proyecto (Bronze, Silver y Gold) en páginas .html que se abren con doble clic.

Escribe en data/almacen/tablas_html/:

  index.html                       portada: tablas por modelo (qué usa y escribe cada uno) y por capa
  bronze.html, silver.html, gold.html  una por capa: qué se hizo (cifras, pasos y gráficos) y sus tablas con columnas
  bronze|silver|gold/<tabla>.html  una página por tabla, con todas sus filas y columnas
  datos/<capa>/<tabla>/*.js        las filas en trozos: el navegador carga cada uno al bajar hasta él

Solo lee: los originales de data/raw, data/clean y data/curated no se tocan. La carpeta no se sube a git ni se publica.

Uso:
  python -m cpd.tablas_html                  genera las páginas del almacén publicado (unos minutos)
  python -m cpd.tablas_html --abrir          y abre la portada
  python -m cpd.tablas_html --solo paro,co2  solo las tablas cuyo nombre contenga «paro» o «co2» (sin tocar las demás)
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
import time
from collections.abc import Callable
from pathlib import Path

import duckdb

from cpd.config import RUTA_RAIZ
from cpd.tablas_html import lectores, paginas, resumen
from cpd.tablas_html.escritor import escribir_hoja
from cpd.tablas_html.titulos import titulo

SALIDA = RUTA_RAIZ / "data" / "almacen" / "tablas_html"
MARCA = "tablas.json"  # dentro de datos/: lista de tablas generadas; también prueba que la carpeta es nuestra
BYTES_INCRUSTADOS = 1_500_000


def _preparar(salida: Path, desde_cero: bool) -> dict[str, dict]:
    """Vacía la carpeta si es nuestra y devuelve las tablas que ya había (al regenerar solo algunas)."""
    marca = salida / "datos" / MARCA
    if salida.exists() and any(salida.iterdir()) and not marca.is_file():
        raise ValueError(f"{salida} tiene otros ficheros: elige una carpeta vacía para no borrarlos")
    if marca.is_file() and not desde_cero:
        return {f"{t['capa']}/{t['nombre']}": t for t in json.loads(marca.read_text(encoding="utf-8"))}
    if salida.exists():
        shutil.rmtree(salida)
    (salida / "datos").mkdir(parents=True)
    marca.write_text("[]", encoding="utf-8")
    return {}


def _hojas(con: duckdb.DuckDBPyConnection, fila: dict, raiz: Path) -> list[lectores.Hoja]:
    if fila["capa"] != "bronze":
        return lectores.hojas_tabla(con, fila["esquema"], fila["tabla"])
    if fila["tipo"] == "fichero":
        return lectores.hojas_fichero(raiz / fila["origen"])
    if fila["formato"] == "csv":
        return lectores.hojas_csv(con, f"bronze.{fila['tabla']}")
    return lectores.hojas_json(con, fila["tabla"])


def _meta(con: duckdb.DuckDBPyConnection, tabla: str) -> list[dict]:
    """Filas de una tabla de meta como diccionarios; lista vacía si el almacén no la tiene."""
    if not con.execute("SELECT 1 FROM information_schema.tables WHERE table_schema = 'meta' AND table_name = ?",
                       [tabla]).fetchone():
        return []
    cursor = con.execute(f"SELECT * FROM meta.{tabla}")
    return [dict(zip([d[0] for d in cursor.description], f)) for f in cursor.fetchall()]


def _nombre(fila: dict) -> str:
    """Nombre de la página: la tabla, o esquema_tabla si el esquema no es el de la capa (dw en Gold)."""
    return fila["tabla"] if fila["esquema"] == fila["capa"] else f"{fila['esquema']}_{fila['tabla']}"


def _paginas_de_capa(salida: Path, orden: list[dict], catalogo: list[dict], linaje: list[dict],
                     columnas: list[dict], existentes: dict[str, set[str]], fecha: str) -> None:
    """Escribe bronze.html, silver.html y gold.html con el resumen de la capa y la ficha de cada tabla."""
    por_nombre = {(f["capa"], f["nombre"]): f for f in catalogo}
    descripciones: dict[tuple[str, str], dict] = {}
    for c in columnas:
        # En Bronze el tipo de meta.columnas es el del texto crudo: se deja el que dedujo el visor.
        tipo = None if c["capa"] == "bronze" else c.get("tipo")
        descripciones.setdefault((c["capa"], _nombre(c)), {})[c["columna"]] = (tipo, c.get("descripcion"))
    totales = {capa: (sum(1 for t in orden if t["capa"] == capa), sum(t["filas"] for t in orden if t["capa"] == capa))
               for capa in paginas.CAPAS}
    for capa in paginas.CAPAS:
        propias = []
        for t in (t for t in orden if t["capa"] == capa):
            fila = por_nombre.get((capa, t["nombre"]), {})
            propias.append({**t, "origen": fila.get("origen"), "relacion": fila.get("relacion"),
                            "descripciones": descripciones.get((capa, t["nombre"]), {})})
        texto = resumen.resumir(capa, propias, [f for f in catalogo if f["capa"] == capa], linaje,
                                [c for c in columnas if c["capa"] == capa])
        (salida / f"{capa}.html").write_text(paginas.pagina_capa(capa, propias, texto, totales, existentes, fecha),
                                            encoding="utf-8")


def generar(ruta_almacen: Path, salida: Path = SALIDA, raiz: Path = RUTA_RAIZ, solo: list[str] | None = None,
            avisar: Callable[[str], None] = lambda texto: None) -> Path:
    """Genera las páginas de todas las tablas de meta.catalogo y devuelve la ruta de la portada.

    Args:
        ruta_almacen: base de datos DuckDB; se abre en solo lectura.
        salida: carpeta de las páginas. Se vacía antes, salvo con `solo`.
        solo: trozos de nombre; si se da, solo se rehacen las tablas que contengan alguno.
        avisar: función que recibe una línea de progreso por tabla.
    """
    hechas = _preparar(salida, desde_cero=not solo)
    with duckdb.connect(str(ruta_almacen), read_only=True) as con:
        cursor = con.execute("SELECT * FROM meta.catalogo ORDER BY capa, esquema <> capa, tabla")
        catalogo = [dict(zip([d[0] for d in cursor.description], f)) for f in cursor.fetchall()]
        for fila in catalogo:
            fila["nombre"] = _nombre(fila)
        linaje, columnas = _meta(con, "linaje"), _meta(con, "columnas")
        existentes = {c: {f["nombre"] for f in catalogo if f["capa"] == c} for c in paginas.CAPAS}
        for fila in catalogo:
            capa, nombre = fila["capa"], fila["nombre"]
            if solo and not any(s in nombre for s in solo):
                continue
            inicio = time.perf_counter()
            carpeta = salida / "datos" / capa / nombre
            shutil.rmtree(carpeta, ignore_errors=True)
            metas, incrustados, espacio = [], {}, BYTES_INCRUSTADOS
            for k, hoja in enumerate(_hojas(con, fila, raiz)):
                meta, primero = escribir_hoja(hoja, carpeta, k, espacio)
                metas.append(meta)
                if primero is not None and meta["filas"]:
                    incrustados[k] = primero
                    espacio -= len(primero)
            pagina = salida / capa / f"{nombre}.html"
            pagina.parent.mkdir(exist_ok=True)
            pagina.write_text(paginas.pagina_tabla(capa, nombre, titulo(capa, nombre), fila["origen"], fila["relacion"],
                                                   metas, incrustados, existentes), encoding="utf-8")
            filas = sum(m["filas"] for m in metas)
            inicial = metas[paginas.hoja_inicial(capa, metas)]
            hechas[f"{capa}/{nombre}"] = {"capa": capa, "nombre": nombre, "titulo": titulo(capa, nombre), "filas": filas,
                                          "columnas": len(inicial["columnas"]), "hojas": len(metas),
                                          "hoja": inicial["nombre"],
                                          "campos": [[c["n"], c["t"]] for c in inicial["columnas"]]}
            avisar(f"{capa}/{nombre}: {filas:,} filas, {time.perf_counter() - inicio:.1f} s".replace(",", "."))
    orden = [hechas[c] for f in catalogo if (c := f"{f['capa']}/{f['nombre']}") in hechas]
    (salida / "datos" / MARCA).write_text(json.dumps(orden, ensure_ascii=False, indent=1), encoding="utf-8")
    (salida / "datos" / "letras.css").write_text(paginas.hoja_de_fuentes(raiz / "frontend" / "node_modules"),
                                                 encoding="utf-8")
    fecha = dt.datetime.now().strftime("%d/%m/%Y a las %H:%M")
    _paginas_de_capa(salida, orden, catalogo, linaje, columnas, existentes, fecha)
    indice = salida / "index.html"
    indice.write_text(paginas.portada(orden, fecha, linaje), encoding="utf-8")
    return indice
