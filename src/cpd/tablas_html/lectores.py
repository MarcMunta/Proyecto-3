"""
Lectores: convierten cada tabla de Bronze, Silver y Gold en hojas de filas y columnas, sin tocar el original.

- CSV de Bronze y tablas de Silver, Gold y dw: se leen con DuckDB, por lotes.
- JSON de Bronze: cada documento se abre en filas (una por medida, terremoto, centro de datos…).
- Excel, Access, shapefile y PDF de Bronze: se leen del fichero original; los ZIP, sin descomprimirlos en data/raw.
- Documentos JSON de Gold: una hoja por cada lista que llevan dentro.

Los valores de Bronze se muestran tal como llegaron. Solo se ocultan los correos y teléfonos de PeeringDB (R-14: sus
condiciones de uso no permiten redistribuirlos).
"""
from __future__ import annotations

import gzip
import io
import json
import re
import shutil
import tempfile
import warnings
import zipfile
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

FILAS_LOTE = 20_000
OCULTO = "(contacto oculto)"
_CORREO = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_SIN_NOMBRE = re.compile(r"^column\d+$")


@dataclass
class Hoja:
    """Una tabla con sus columnas y sus filas.

    lotes: bloques de filas, cada uno como lista de columnas (una lista de valores por columna).
    tipos: "num", "bool" o "txt" por columna; None si hay que deducirlos del texto (Bronze, valores tal cual).
    """

    nombre: str
    columnas: list[str]
    lotes: Iterable[list[list]]
    tipos: list[str] | None = None
    grupo: str = ""
    nota: str = ""


# ----------------------------------------------------------------------------------------------------------------
# Utilidades
# ----------------------------------------------------------------------------------------------------------------
def _limpio(texto) -> str:
    return " ".join(str(texto).split())


def _valor(v):
    """Valor listo para JSON: listas y objetos, como texto JSON compacto."""
    if isinstance(v, (dict, list)):
        return json.dumps(v, ensure_ascii=False) if v else ""
    return v


def _columnas(filas: list[dict], primero: Iterable[str] = ()) -> list[str]:
    """Claves de todas las filas, en el orden en que aparecen."""
    return list(dict.fromkeys([*primero, *(k for fila in filas for k in fila)]))


def _lotes_de_filas(filas: list[dict], columnas: list[str]) -> Iterator[list[list]]:
    for i in range(0, len(filas), FILAS_LOTE):
        parte = filas[i:i + FILAS_LOTE]
        yield [[_valor(f.get(c)) for f in parte] for c in columnas]


def hoja_de_filas(nombre: str, filas: list[dict], **extra) -> Hoja:
    columnas = _columnas(filas)
    return Hoja(nombre, columnas, _lotes_de_filas(filas, columnas), **extra)


def _json(ruta: Path):
    abrir = gzip.open if ruta.suffix == ".gz" else open
    with abrir(ruta, "rt", encoding="utf-8") as fichero:
        return json.load(fichero)


def _nombres_combinados(niveles: list[list]) -> list[str]:
    """Une una cabecera de varias filas: un hueco repite el nombre de su izquierda mientras no cambie el nivel de arriba."""
    ancho = len(niveles[0])
    rellenos: list[list[str]] = []
    for nivel in niveles:
        fila, ultimo = [], ""
        for j in range(ancho):
            texto = _limpio(nivel[j]) if nivel[j] is not None and nivel[j] == nivel[j] else ""
            if j and rellenos and any(r[j] != r[j - 1] for r in rellenos):
                ultimo = ""
            ultimo = texto or ultimo
            fila.append(ultimo)
        rellenos.append(fila)
    return [" / ".join(dict.fromkeys(r[j] for r in rellenos if r[j])) for j in range(ancho)]


def _unicos(nombres: list[str]) -> list[str]:
    vistos: Counter = Counter()
    salida = []
    for nombre in nombres:
        nombre = nombre or "(sin nombre)"
        vistos[nombre] += 1
        salida.append(nombre if vistos[nombre] == 1 else f"{nombre} ({vistos[nombre]})")
    return salida


# ----------------------------------------------------------------------------------------------------------------
# DuckDB: CSV de Bronze y tablas de Silver y Gold
# ----------------------------------------------------------------------------------------------------------------
def _cita(nombre: str) -> str:
    return '"' + nombre.replace('"', '""') + '"'


def _lotes_sql(con: duckdb.DuckDBPyConnection, sql: str) -> Iterator[list[list]]:
    cursor = con.cursor()
    cursor.execute(sql)
    while filas := cursor.fetchmany(FILAS_LOTE):
        yield [list(columna) for columna in zip(*filas)]


def hojas_csv(con: duckdb.DuckDBPyConnection, objeto: str) -> list[Hoja]:
    """Vista Bronze de CSV. Si el original lleva un título encima, la cabecera de verdad da nombre a las columnas."""
    cols = [d[0] for d in con.execute(f"SELECT * FROM {objeto} LIMIT 0").description]
    datos = [c for c in cols if c != "filename"]
    varios = con.execute(f"SELECT count(DISTINCT filename) FROM {objeto}").fetchall()[0][0] > 1 \
        if "filename" in cols else False
    nombres, donde, salto, nota = datos, "", "", ""
    if sum(bool(_SIN_NOMBRE.match(c)) for c in datos) > len(datos) * 0.4:
        lista = ", ".join(map(_cita, datos))
        primeras = con.execute(f"SELECT {lista} FROM {objeto} LIMIT 10").fetchall()
        n = next((i for i, f in enumerate(primeras) if f[0] is not None), 0)
        titulos = [None if _SIN_NOMBRE.match(c) else c for c in datos]
        if n:  # cabecera de varias filas (REE): se unen los niveles
            nombres, salto = _nombres_combinados([titulos, *primeras[:n]]), f" OFFSET {n}"
        else:  # título suelto y la cabecera debajo, repetida en cada fichero (SEPE)
            nombres = [_limpio(x or "") for x in primeras[0]]
            donde = f" WHERE {_cita(datos[0])} IS DISTINCT FROM '{primeras[0][0]}'"
            nota = f"Título del original: {next(_limpio(t) for t in titulos if t)}."
    seleccion = [_cita(c) for c in datos]
    if varios:
        seleccion.append("parse_filename(filename)")
        nombres = [*nombres, "fichero"]
    sql = f"SELECT {', '.join(seleccion)} FROM {objeto}{donde}{salto}"
    return [Hoja("", _unicos(list(nombres)), _lotes_sql(con, sql), nota=nota)]


def hojas_tabla(con: duckdb.DuckDBPyConnection, esquema: str, tabla: str) -> list[Hoja]:
    """Tabla de Silver, Gold o dw con los tipos de DuckDB. Un documento JSON se abre en hojas."""
    objeto = f"{esquema}.{_cita(tabla)}"
    cols = con.execute("SELECT column_name, data_type FROM information_schema.columns WHERE table_schema = ? "
                       "AND table_name = ? ORDER BY ordinal_position", [esquema, tabla]).fetchall()
    if [c for c, _ in cols] == ["documento"]:
        return hojas_documento(json.loads(con.execute(f"SELECT documento::VARCHAR FROM {objeto}").fetchall()[0][0]))
    seleccion, tipos = [], []
    for nombre, tipo in cols:
        c = _cita(nombre)
        if tipo.startswith("TIMESTAMP"):
            con_hora = con.execute(f"SELECT count(*) FROM {objeto} WHERE {c} <> date_trunc('day', {c})").fetchall()
            c = f"strftime({c}, '{'%Y-%m-%d %H:%M:%S' if con_hora[0][0] else '%Y-%m-%d'}')"
        elif tipo not in ("BIGINT", "INTEGER", "DOUBLE", "FLOAT", "BOOLEAN") and not tipo.startswith("DECIMAL"):
            c = f"{c}::VARCHAR"
        elif tipo.startswith("DECIMAL"):
            c = f"{c}::DOUBLE"
        seleccion.append(c)
        tipos.append("bool" if tipo == "BOOLEAN" else
                     "num" if tipo.startswith(("BIGINT", "INTEGER", "DOUBLE", "FLOAT", "DECIMAL")) else "txt")
    return [Hoja("", [c for c, _ in cols], _lotes_sql(con, f"SELECT {', '.join(seleccion)} FROM {objeto}"), tipos)]


# ----------------------------------------------------------------------------------------------------------------
# Documentos JSON de Gold (salidas de los modelos)
# ----------------------------------------------------------------------------------------------------------------
def _es_indice(nodo) -> bool:
    """Diccionario que hace de tabla: {clave: {mismos campos}, …}."""
    if not isinstance(nodo, dict) or len(nodo) < 2 or not all(isinstance(v, dict) and v for v in nodo.values()):
        return False
    claves = [set(v) for v in nodo.values()]
    return len(set.intersection(*claves)) >= 0.5 * max(map(len, claves))


def hojas_documento(documento) -> list[Hoja]:
    """Abre un documento JSON en hojas: los datos sueltos en «Datos generales» y una hoja por cada lista de registros.

    Una lista dentro de un registro va en su propia hoja, con la clave del registro del que cuelga.
    """
    tablas: dict[str, list[dict]] = {}
    generales: list[dict] = []

    def registro(nodo: dict, ruta: str, contexto: dict) -> dict:
        fila, pendientes = dict(contexto), []

        def abrir(actual: dict, prefijo: str) -> None:
            for clave, valor in actual.items():
                nombre = f"{prefijo}{clave}"
                if _es_indice(valor) or (isinstance(valor, list) and valor and isinstance(valor[0], dict)):
                    pendientes.append((nombre, valor))
                elif isinstance(valor, dict):
                    abrir(valor, f"{nombre}.")
                elif isinstance(valor, list):
                    fila[nombre] = " · ".join(str(_valor(x)) for x in valor)
                else:
                    fila[nombre] = valor

        abrir(nodo, "")
        propios = {k: v for k, v in fila.items() if k not in contexto and isinstance(v, (str, int)) and v != ""}
        padre = contexto or ({k: propios[k] for k in list(propios)[:1]})
        for nombre, valor in pendientes:
            tabla(valor, f"{ruta} › {nombre}", {f"{ruta.split(' › ')[-1]}.{k}" if not contexto else k: v
                                                for k, v in padre.items()})
        return fila

    def tabla(nodo, ruta: str, contexto: dict) -> None:
        filas = tablas.setdefault(ruta, [])
        if isinstance(nodo, dict):
            for clave, valor in nodo.items():
                filas.append(registro(valor, ruta, {**contexto, ruta.split(" › ")[-1].split(".")[-1]: clave}))
        else:
            filas.extend(registro(valor, ruta, contexto) for valor in nodo if isinstance(valor, dict))

    def general(nodo: dict, ruta: str) -> None:
        for clave, valor in nodo.items():
            nombre = f"{ruta}{clave}"
            if _es_indice(valor) or (isinstance(valor, list) and valor and isinstance(valor[0], dict)):
                tabla(valor, nombre, {})
            elif isinstance(valor, dict):
                general(valor, f"{nombre}.")
            else:
                texto = " · ".join(str(_valor(x)) for x in valor) if isinstance(valor, list) else valor
                generales.append({"campo": nombre, "valor": texto})

    if _es_indice(documento) or isinstance(documento, list):
        tabla(documento, "registro", {})
    else:
        general(documento, "")
    hojas = [hoja_de_filas("Datos generales", generales, tipos=["txt", "txt"])] if generales else []
    return hojas + [hoja_de_filas(nombre, filas) for nombre, filas in tablas.items() if filas]


# ----------------------------------------------------------------------------------------------------------------
# JSON de Bronze
# ----------------------------------------------------------------------------------------------------------------
def _hojas_lista(rutas: list[Path]) -> list[Hoja]:
    """Ficheros con una lista de registros (EMSC) o con un registro cada uno (Natura 2000)."""
    filas = []
    for ruta in rutas:
        documento = _json(ruta)
        filas.extend(documento if isinstance(documento, list) else [documento])
    return [hoja_de_filas("", filas)]


def _hojas_peeringdb(rutas: list[Path]) -> list[Hoja]:
    """Centros de datos y puntos neutros de PeeringDB, con los correos y teléfonos de contacto ocultos."""
    filas = []
    for ruta in rutas:
        for registro in _json(ruta):
            fila = {}
            for clave, valor in registro.items():
                if clave.endswith(("_email", "_phone")):
                    valor = OCULTO if valor else valor
                else:
                    valor = _valor(valor)
                    if isinstance(valor, str):
                        valor = _CORREO.sub(OCULTO, valor)
                fila[clave] = valor
            filas.append(fila)
    con_contacto = any(c.endswith(("_email", "_phone")) for c in _columnas(filas))
    return [hoja_de_filas("", filas, nota="Los correos y teléfonos de contacto están ocultos: PeeringDB no permite "
                                          "redistribuirlos." if con_contacto else "")]


def _hojas_ree(rutas: list[Path]) -> list[Hoja]:
    """Respuestas de REData (Red Eléctrica): una fila por serie y fecha."""
    filas = []
    for ruta in rutas:
        for serie in _json(ruta).get("included", []):
            datos = serie["attributes"]
            for medida in datos.get("values", []):
                filas.append({"fichero": ruta.name, "id": serie.get("id"), "title": datos.get("title"),
                              "type": datos.get("type"), "magnitude": datos.get("magnitude"), **medida})
    return [hoja_de_filas("", filas, nota="Cada respuesta de la API, abierta en filas: una por serie y fecha.")]


def _hojas_nasa(rutas: list[Path]) -> list[Hoja]:
    """Respuestas de NASA POWER: una fila por punto y fecha, con una columna por variable."""
    variables: dict[str, str] = {}
    for ruta in (rutas[0], rutas[-1]):
        for clave, datos in _json(ruta).get("parameters", {}).items():
            variables[clave] = f"{clave} = {datos.get('longname')} ({datos.get('units')})"
    columnas = ["fichero", "longitude", "latitude", "elevation", "fecha", *variables]

    def lotes() -> Iterator[list[list]]:
        for ruta in rutas:
            documento = _json(ruta)
            parametros = documento["properties"]["parameter"]
            fechas = list(next(iter(parametros.values())))
            punto = documento["geometry"]["coordinates"]
            yield [[ruta.name] * len(fechas), *([x] * len(fechas) for x in punto), fechas,
                   *([parametros.get(v, {}).get(f) for f in fechas] for v in variables)]

    return [Hoja("", columnas, lotes(), nota="; ".join(variables.values()) + ". Una fila por punto y fecha.")]


def _hojas_meteo(rutas: list[Path]) -> list[Hoja]:
    """Archivo diario de Open-Meteo: una fila por capital y día."""
    muestra = _json(rutas[0])[0]
    variables = [v for v in muestra["daily"] if v != "time"]
    columnas = ["fichero", "latitude", "longitude", "elevation", "time", *variables]

    def lotes() -> Iterator[list[list]]:
        for ruta in rutas:
            for lugar in _json(ruta):
                dias = lugar["daily"]["time"]
                yield [[ruta.name] * len(dias), *([lugar[c]] * len(dias) for c in columnas[1:4]), dias,
                       *(lugar["daily"][v] for v in variables)]

    unidades = ", ".join(f"{v} en {u}" for v, u in muestra["daily_units"].items() if v != "time")
    return [Hoja("", columnas, lotes(), nota=f"Una fila por capital y día. Unidades: {unidades}.")]


def _hojas_ine(rutas: list[Path]) -> list[Hoja]:
    """Tablas de la API del INE: una hoja por tabla y una fila por serie y periodo."""
    hojas = []
    for ruta in rutas:
        filas = []
        for serie in _json(ruta):
            cabecera = {k: v for k, v in serie.items() if k != "Data"}
            filas.extend({**cabecera, **dato} for dato in serie.get("Data", []))
        hojas.append(hoja_de_filas(f"Tabla {ruta.stem.split('_')[-1]}", filas,
                                   nota="Una fila por serie y periodo."))
    return hojas


def _hojas_overpass(rutas: list[Path]) -> list[Hoja]:
    """Subestaciones de OpenStreetMap: las etiquetas más usadas, en columnas; el resto, juntas en la última."""
    elementos = [e for ruta in rutas for e in _json(ruta)["elements"]]
    usos = Counter(k for e in elementos for k in e.get("tags", {}))
    comunes = [k for k, n in usos.most_common() if n >= 0.05 * len(elementos)]
    filas = []
    for e in elementos:
        etiquetas, centro = e.get("tags", {}), e.get("center", e)
        filas.append({"id": e["id"], "type": e["type"], "lat": centro.get("lat"), "lon": centro.get("lon"),
                      **{k: etiquetas.get(k) for k in comunes},
                      "otras_etiquetas": {k: v for k, v in etiquetas.items() if k not in comunes}})
    return [hoja_de_filas("", filas, nota="Una fila por elemento. Las etiquetas con poco uso van juntas en "
                                          "«otras_etiquetas».")]


def _puntos(coordenadas) -> int:
    if not coordenadas:
        return 0
    return 1 if isinstance(coordenadas[0], (int, float)) else sum(map(_puntos, coordenadas))


def _hojas_geojson(rutas: list[Path]) -> list[Hoja]:
    """Capas GeoJSON: los atributos en columnas y, de la forma, su tipo y cuántos puntos tiene."""
    filas = []
    for ruta in rutas:
        for elemento in _json(ruta)["features"]:
            forma = elemento.get("geometry") or {}
            propio = {"id": elemento["id"]} if "id" in elemento else {}
            filas.append({**propio, **elemento["properties"], "geometry.type": forma.get("type"),
                          "geometry.puntos": _puntos(forma.get("coordinates"))})
    return [hoja_de_filas("", filas, nota="La forma (polígono o línea) se resume en su tipo y su número de puntos.")]


LECTORES_JSON: tuple[tuple[str, Callable[[list[Path]], list[Hoja]]], ...] = (
    ("api_peeringdb", _hojas_peeringdb),
    ("api_ree_", _hojas_ree), ("energia_ree_", _hojas_ree), ("ree_", _hojas_ree),
    ("api_nasa_power", _hojas_nasa),
    ("api_meteo", _hojas_meteo),
    ("api_ine_tabla", _hojas_ine),
    ("api_overpass", _hojas_overpass),
    ("api_provincias", _hojas_geojson), ("api_miteco_masas_agua", _hojas_geojson),
)


def hojas_json(con: duckdb.DuckDBPyConnection, tabla: str) -> list[Hoja]:
    rutas = [Path(r) for (r,) in con.execute(f"SELECT DISTINCT filename FROM bronze.{tabla} ORDER BY 1").fetchall()]
    lector = next((f for prefijo, f in LECTORES_JSON if tabla.startswith(prefijo)), _hojas_lista)
    return lector(rutas)


# ----------------------------------------------------------------------------------------------------------------
# Excel, Access, shapefile y PDF de Bronze
# ----------------------------------------------------------------------------------------------------------------
# Filas de la cabecera (desde 0) en los Excel que llevan títulos encima; en el resto es la primera fila.
CABECERAS_EXCEL: dict[tuple[str, str], tuple[int, ...]] = {
    ("cne_tio_22", "Tabla8"): (7,),
    ("cne_tio_22", "Tabla"): (7, 8),
    ("2026_11_36400500", ""): (10, 12),
    ("ine_diccionario_municipios", ""): (1,),
}
HOJAS_DE_TEXTO = ("Disclaimer", "Read Me", "Lista_Tablas")


def _celda(v):
    if v is None or (isinstance(v, float) and v != v) or v is pd.NaT:
        return None
    if hasattr(v, "strftime"):
        texto = str(v)
        return texto[:10] if texto.endswith("00:00:00") else texto
    if isinstance(v, str):
        return v.replace("\xa0", " ").strip()
    return v.item() if hasattr(v, "item") else v


def _hojas_excel(nombre: str, contenido: bytes, grupo: str = "") -> list[Hoja]:
    """Una hoja por cada hoja del libro, sin sus filas y columnas vacías."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        libro = pd.ExcelFile(io.BytesIO(contenido))
        crudas = {h: libro.parse(h, header=None, dtype=object) for h in libro.sheet_names}
    hojas = []
    for titulo, df in crudas.items():
        filas = [[_celda(v) for v in fila] for fila in df.itertuples(index=False)]
        ancho = df.shape[1]
        cabecera: tuple[int, ...] = ()
        if titulo not in HOJAS_DE_TEXTO:
            cabecera = next((c for (f, h), c in CABECERAS_EXCEL.items()
                             if nombre.startswith(f) and titulo.startswith(h)), (0,))
        cabecera = tuple(i for i in cabecera if i < len(filas))
        cuerpo = [f for f in (filas[cabecera[-1] + 1:] if cabecera else filas) if any(v not in (None, "") for v in f)]
        usadas = [j for j in range(ancho) if any(f[j] not in (None, "") for f in cuerpo)
                  or (cabecera and not cuerpo and filas[cabecera[0]][j])]
        if cabecera:
            nombres = _nombres_combinados([filas[i] for i in cabecera])
            encima = [str(v) for f in filas[:cabecera[0]] for v in f if v not in (None, "")]
            nota = "Encima de la tabla, en el original: " + " · ".join(encima) + "." if encima else ""
        else:
            nombres, nota = [f"Columna {chr(65 + j)}" for j in range(ancho)], ""
        columnas = _unicos([nombres[j] for j in usadas])
        lotes = [[[f[j] for f in cuerpo] for j in usadas]] if cuerpo else []
        hojas.append(Hoja(titulo, columnas, lotes, grupo=grupo, nota=nota))
    return hojas


def _hojas_access(contenedor: zipfile.ZipFile, miembro: str) -> list[Hoja]:
    """Tablas de usuario de una base de datos Access, extraída a una carpeta temporal."""
    from access_parser import AccessParser

    with tempfile.TemporaryDirectory() as temporal:
        destino = Path(temporal) / "base.mdb"
        with contenedor.open(miembro) as origen, destino.open("wb") as salida:
            shutil.copyfileobj(origen, salida)
        base = AccessParser(str(destino))
        hojas = []
        for nombre in base.catalog:
            if nombre.startswith(("MSys", "f_")):
                continue
            tabla = base.parse_table(nombre)
            valores = [[v.replace(" 00:00:00", "") if isinstance(v, str) else v for v in col] for col in tabla.values()]
            hojas.append(Hoja(nombre, list(tabla), _trocear(valores)))
    return hojas


def _trocear(columnas: list[list]) -> Iterator[list[list]]:
    for i in range(0, len(columnas[0]) if columnas else 0, FILAS_LOTE):
        yield [c[i:i + FILAS_LOTE] for c in columnas]


def _hojas_dbf(contenido: bytes) -> list[Hoja]:
    """Tabla de atributos de un shapefile."""
    import shapefile

    lector = shapefile.Reader(dbf=io.BytesIO(contenido), encoding="utf-8")
    columnas = [c[0] for c in lector.fields if c[0] != "DeletionFlag"]
    valores = [list(c) for c in zip(*(tuple(r) for r in lector.iterRecords()))]
    return [Hoja("", columnas, _trocear(valores),
                 nota="Atributos de cada municipio; los polígonos del shapefile no caben en columnas.")]


def _hojas_pdf(ruta: Path) -> list[Hoja]:
    """Norma sísmica NCSE-02: la tabla del anejo 1 por municipio y el texto completo, línea a línea."""
    from pypdf import PdfReader

    from cpd.fuentes.norma_sismica import municipios_desde_texto

    paginas = [p.extract_text() or "" for p in PdfReader(str(ruta)).pages]
    inicio = next((i for i, t in enumerate(paginas) if "ANEJO 1" in t.upper()), 0)
    municipios = municipios_desde_texto("\n".join(paginas[inicio:]))
    lineas = [{"página": i, "texto": linea.strip()} for i, t in enumerate(paginas, 1)
              for linea in t.splitlines() if linea.strip()]
    return [hoja_de_filas("Anejo 1: municipios", municipios.to_dict("records"),
                          nota="ab_g: aceleración sísmica básica (en g); k: coeficiente de contribución."),
            hoja_de_filas("Texto completo del PDF", lineas)]


def hojas_fichero(ruta: Path) -> list[Hoja]:
    """Ficheros que DuckDB no lee: Excel (también una carpeta de ellos), ZIP con Excel, Access o shapefile, y PDF."""
    if ruta.is_dir():
        hojas = []
        for fichero in sorted(p for p in ruta.iterdir() if p.suffix.lower() in (".xls", ".xlsx")):
            hojas.extend(_hojas_excel(fichero.stem, fichero.read_bytes(), grupo=fichero.stem))
        return hojas
    tipo = ruta.suffix.lower()
    if tipo in (".xls", ".xlsx"):
        return _hojas_excel(ruta.stem, ruta.read_bytes())
    if tipo == ".pdf":
        return _hojas_pdf(ruta)
    if tipo == ".zip":
        with zipfile.ZipFile(ruta) as contenedor:
            for miembro in contenedor.namelist():
                interior = Path(miembro)
                if interior.suffix.lower() == ".mdb":
                    return _hojas_access(contenedor, miembro)
                if interior.suffix.lower() == ".dbf":
                    return _hojas_dbf(contenedor.read(miembro))
                if interior.suffix.lower() in (".xls", ".xlsx"):
                    return _hojas_excel(interior.stem, contenedor.read(miembro))
    raise ValueError(f"Formato sin lector: {ruta}")
