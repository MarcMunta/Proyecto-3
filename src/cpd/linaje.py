"""
Capas Bronze, Silver y Gold dentro del almacén DuckDB, con su catálogo de columnas y el linaje de cada modelo.

Añade al almacén (cpd.almacen) tres esquemas que se recorren capa a capa, con TODOS los datos del proyecto:

  bronze  una vista por grupo de ficheros de data/raw, tal cual llegaron (R-2, sin tocar):
            - JSON / GeoJSON (también .gz): una fila por documento, columnas `filename` y `documento` (tipo JSON).
              No se deduce su estructura al cargar (con cientos de respuestas anidadas DuckDB agota la memoria);
              los campos de cada documento se listan en meta.columnas (p. ej. `included[].attributes.values[].value`).
            - CSV: todas las columnas como texto (sin perder ceros a la izquierda) y `filename`.
            - XLSX, XLS, ZIP y PDF: DuckDB no los lee sin extensiones que se descargan; quedan en el catálogo con
              su ruta para abrirlos a mano.
          Las vistas leen los ficheros al consultarlas: no copian los ~900 MB de data/raw en cada publicación.
  silver  una vista por tabla limpia (esquema fuentes, data/curated/tablas), más data/clean y el registro de calidad.
  gold    además de las tablas del panel de datos (cpd.capas) y la demanda por provincia, las salidas de todos los
          modelos (data/curated/modelos) y vistas al panel provincia-mes y a provincias actual. El modelo en estrella
          (esquema dw) también es Gold.

Y tres tablas de metadatos:

  meta.catalogo  un registro por tabla o vista de las tres capas: capa, esquema, tabla, origen, ficheros, MB, filas,
                 número de columnas y modelos que la usan.
  meta.columnas  todas las columnas de todas las tablas, con su tipo y, si la hay, su descripción.
  meta.linaje    por modelo: qué tablas Bronze, Silver y Gold usa (entrada) o produce (salida).
"""
from __future__ import annotations

import csv
import gzip
import json
import io
import re
import struct
import zipfile
from dataclasses import dataclass
from pathlib import Path

import duckdb
import pandas as pd

FORMATOS_JSON = (".json", ".geojson")
FORMATOS_CSV = (".csv",)
# Ficheros que no se leen en SQL sin extensiones de DuckDB (se descargarían): solo se catalogan.
FORMATOS_SOLO_FICHERO = (".xlsx", ".xls", ".zip", ".pdf")
# A partir de este número de ficheros con el mismo patrón de nombre se agrupan en una sola vista.
MIN_FICHEROS_GRUPO = 5
# Documentos más grandes que esto no se recorren para listar sus campos (solo las claves de primer nivel).
MAX_MB_RECORRER = 25
MAX_CAMPOS_JSON = 400
NO_SON_BRONZE = (".gitkeep",)

# Linaje de cada modelo, sacado del código que lo entrena (src/cpd/modelos/__main__.py, src/cpd/features y
# src/cpd/fuentes; revisado el 11/12/2026):
#   silver           tablas Silver que lee directamente (data/curated/tablas, data/clean y el registro de calidad)
#   panel            tablas Silver de las que salen las columnas del panel provincia-mes que usa
#   gold_entrada     tablas Gold que lee (el panel provincia-mes)
#   modelos_entrada  modelos cuyas previsiones usa en memoria (no pasan por un fichero)
#   gold             ficheros que escribe en data/curated/modelos
MODELOS: dict[str, dict[str, tuple[str, ...]]] = {
    "demanda": {
        "silver": ("provincias", "calidad_demanda_ccaa"),
        "panel": ("ccaa_demanda",),
        "gold_entrada": ("panel_provincia_mes",),
        "gold": ("metricas_demanda.csv", "seleccion_demanda.csv", "predicciones_demanda.csv", "backtesting_demanda.csv",
                 "prevision_demanda_ccaa.csv", "resumen_demanda_ccaa.csv", "serie_demanda_preparada.csv",
                 "anual_metricas_demanda.csv", "anual_por_horizonte_demanda.csv", "anual_prevision_demanda.csv",
                 "estacionariedad_demanda.csv", "atipicos_demanda.csv"),
    },
    "generacion_renovable": {
        "silver": ("ccaa_generacion", "ccaa_generacion_tecnologia", "reservas_ambito_mensual"),
        "modelos_entrada": ("demanda", "renovables_pct"),
        "gold": ("anual_metricas_generacion_renovable.csv", "anual_por_horizonte_generacion_renovable.csv",
                 "anual_prevision_generacion_renovable.csv", "cobertura_renovable_ccaa.csv"),
    },
    "renovables_pct": {
        "silver": ("ccaa_generacion", "reservas_ambito_mensual", "provincias"),
        "gold": ("anual_metricas_renovables.csv", "anual_por_horizonte_renovables.csv", "anual_prevision_renovables.csv"),
    },
    "temperatura": {
        "silver": ("clima_diario", "provincias"),
        "gold": ("anual_metricas_temperatura.csv", "anual_por_horizonte_temperatura.csv",
                 "anual_prevision_temperatura.csv"),
    },
    "reservas": {
        "silver": ("reservas_ambito_mensual",),
        "gold": ("anual_metricas_reservas.csv", "anual_por_horizonte_reservas.csv", "anual_prevision_reservas.csv"),
    },
    "operacion": {
        "silver": ("provincias",),
        "modelos_entrada": ("temperatura", "renovables_pct", "reservas"),
        "gold": ("operacion_backtesting.csv", "operacion_cpd_provincia.csv"),
    },
    "impacto_local": {
        "silver": ("poblacion", "capacidad_ccaa", "agua_ccaa", "provincias"),
        "modelos_entrada": ("temperatura", "demanda", "operacion"),
        "gold": ("impacto_local_provincia.csv",),
    },
    "empresas": {
        "silver": ("sociedades_provincia", "poblacion"),
        "gold": ("anual_metricas_empresas.csv", "anual_prevision_empresas.csv", "atraccion_empresarial_provincia.csv"),
    },
    "precio": {
        "silver": ("precios_diarios", "reservas_ambito_mensual", "co2", "gas_diario", "gas_futuros",
                   "generacion_nacional_detalle", "ccaa_generacion", "ree_demanda_mensual"),
        "gold": ("metricas_precio.csv", "seleccion_precio.csv", "predicciones_precio.csv", "media_anual_precio.csv",
                 "prevision_precio_luz.csv", "resumen_precio_luz.json", "anual_metricas_precio.csv",
                 "anual_por_horizonte_precio.csv", "anual_prevision_precio.csv"),
    },
    "entradas_precio": {
        "silver": ("gas_diario", "gas_futuros", "generacion_nacional_detalle", "ccaa_generacion",
                   "reservas_ambito_mensual"),
        "gold": ("anual_metricas_gas.csv", "anual_prevision_gas.csv", "anual_metricas_eolica.csv",
                 "anual_prevision_eolica.csv", "anual_metricas_solar.csv", "anual_prevision_solar.csv",
                 "anual_metricas_hidraulica.csv", "anual_prevision_hidraulica.csv"),
    },
    "demanda_10": {
        "silver": ("ree_demanda_mensual", "capacidad_ccaa"),
        "modelos_entrada": ("demanda",),
        "gold": ("backtesting_10_anios.csv", "prevision_10_anios.csv", "prevision_10_anios.json",
                 "escenarios_demanda.json", "escenarios_demanda_10_anios.csv", "escenarios_demanda_ccaa.csv"),
    },
    "medio_plazo": {
        "silver": ("provincias", "clima_mensual_largo", "reservas_ambito_mensual"),
        "gold": ("medio_plazo_metricas_temperatura.csv", "medio_plazo_metricas_reservas.csv",
                 "medio_plazo_diagnosticos_temperatura.csv", "medio_plazo_diagnosticos_reservas.csv",
                 "medio_plazo_prevision_temperatura.csv", "medio_plazo_prevision_reservas.csv",
                 "medio_plazo_operacion_cpd.csv", "prevision_medio_plazo.json"),
    },
    "prob_cpd": {
        "panel": ("provincias", "conectividad", "poblacion", "renta", "paro", "clima_diario", "free_cooling", "sismos",
                  "estres_hidrico_wri", "subestaciones", "natura", "capacidad_ccaa"),
        "gold_entrada": ("panel_provincia_mes",),
        "gold": ("prob_cpd_provincia.csv", "metricas_prob_cpd.csv", "sesgos_prob_cpd.csv"),
    },
    "sismico": {
        "silver": ("sismos", "peligrosidad_sismica"),
        "gold": ("metricas_sismico.csv", "prevision_sismico.csv"),
    },
    "socioeconomico": {
        "silver": ("tio_ramas", "tio_leontief_interior", "paro", "pib_provincia"),
        "modelos_entrada": ("operacion", "temperatura"),
        "gold": ("socioeconomico_construccion_por_producto.csv", "socioeconomico_operacion_por_producto.csv",
                 "socioeconomico_provincia.csv", "impacto_socioeconomico.json"),
    },
    # Salidas que reúnen a todos los modelos (fichas, acierto, contrastes, previsiones a 1 año de la web).
    "comun": {
        "gold": ("previsiones_1_anio.json", "significancia_modelos.json", "control_acierto.csv",
                 "fichas_modelos.json", "diccionario_features.csv"),
    },
}
NOMBRES_EXTRA = {"socioeconomico": "Impacto socioeconómico (tablas input-output)",
                 "comun": "Salidas comunes a todos los modelos"}

# Tabla Silver → carpetas o ficheros de data/raw de los que sale (sacado de src/cpd/fuentes). Sin entrada: tablas
# que no pasan por data/raw (provincias son constantes del código; clima_actual, tiempo_real_provincia y
# energia_tiempo_real se piden en tiempo real sin caché).
BRONZE_DE_SILVER: dict[str, tuple[str, ...]] = {
    "agua_ccaa": ("data/raw/api/ine/tabla_53447.json",),
    "capacidad_ccaa": ("data/raw/api/ree_capacidad",),
    "ccaa_demanda": ("data/raw/api/ree/demanda_ccaa",),
    "ccaa_generacion": ("data/raw/api/ree/generacion_ccaa",),
    "ccaa_generacion_tecnologia": ("data/raw/api/ree/generacion_ccaa",),
    "generacion_nacional_detalle": ("data/raw/api/ree/generacion_ccaa",),
    "clima_diario": ("data/raw/api/nasa_power/diario",),
    "clima_mensual_largo": ("data/raw/api/nasa_power/mensual",),
    "free_cooling": ("data/raw/api/nasa_power/horario",),
    "co2": ("data/raw/api/ree/co2",),
    "precios_diarios": ("data/raw/api/ree/precios",),
    "conectividad": ("data/raw/api/peeringdb", "data/raw/api/provincias"),
    "estres_hidrico_wri": ("data/raw/agua/wri_aqueduct40_rankings_pais_provincia.zip",),
    "gas_diario": ("data/raw/api/mibgas",),
    "gas_futuros": ("data/raw/api/mibgas",),
    "indicadores_provincia": ("data/raw/municipios/gisco_lau_2024_atributos.csv",
                              "data/raw/demografia/ine_adrh_demograficos_30832.csv", "data/raw/api/overpass",
                              "data/raw/api/provincias", "data/raw/catastro", "data/raw/api/miteco/masas_agua"),
    "mano_obra": ("data/raw/api/sepe", "data/raw/demografia/ine_censo2021_estudios_mun500mas_66620.csv",
                  "data/raw/demografia/ine_censo2021_estudios_mun50a500_66623.csv"),
    "natura": ("data/raw/api/natura", "data/raw/api/provincias"),
    "paro": ("data/raw/api/sepe",),
    "peligrosidad_sismica": ("data/raw/api/boe",),
    "pib_provincia": ("data/raw/api/ine/tabla_82284.json",),
    "poblacion": ("data/raw/api/ine/tabla_2852.json", "data/raw/api/ine/padron_municipios_29005.csv"),
    "renta": ("data/raw/api/ine/tabla_53689.json",),
    "reservas_ambito_mensual": ("data/raw/api/miteco/BD-Embalses.zip", "data/raw/agua/miteco_bd_embalses_1988_hoy.zip",
                                "data/raw/api/miteco/embalses_ambito_semanal.csv",
                                "data/raw/api/miteco/embalses_ambito_mensual.csv"),
    "sismos": ("data/raw/api/emsc_v2", "data/raw/api/provincias"),
    "sociedades_provincia": ("data/raw/api/ine/tabla_6295.json",),
    "subestaciones": ("data/raw/api/overpass", "data/raw/api/provincias"),
    "suelo_provincia": ("data/raw/api/suelo",),
    "tio_ramas": ("data/raw/api/ine/cne_tio_22.xlsx",),
    "tio_leontief_interior": ("data/raw/api/ine/cne_tio_22.xlsx",),
    "ree_demanda_mensual": ("data/raw/ree",),
}


@dataclass(frozen=True)
class GrupoBronze:
    """Ficheros de data/raw que se leen juntos en una vista del esquema bronze."""

    nombre: str
    carpeta: str  # relativa a data/raw, con barras normales ("" = la raíz)
    formato: str  # json | csv | fichero
    ficheros: tuple[Path, ...]

    @property
    def megabytes(self) -> float:
        return round(sum(f.stat().st_size for f in self.ficheros) / 1_048_576, 2)


def _ident(texto: str) -> str:
    limpio = re.sub(r"[^0-9a-zA-Z_]+", "_", texto).strip("_").lower()
    limpio = re.sub(r"_+", "_", limpio)
    return limpio if limpio and not limpio[0].isdigit() else f"t_{limpio}"


def _literal(ruta: Path) -> str:
    return "'" + ruta.as_posix().replace("'", "''") + "'"


def _formato(ruta: Path) -> str | None:
    sufijos = [s.lower() for s in ruta.suffixes]
    if sufijos and sufijos[-1] == ".gz":
        sufijos = sufijos[:-1]
    if not sufijos:
        return None
    if sufijos[-1] in FORMATOS_JSON:
        return "json"
    if sufijos[-1] in FORMATOS_CSV:
        return "csv"
    if sufijos[-1] in FORMATOS_SOLO_FICHERO:
        return "fichero"
    return None


def _raiz_nombre(ruta: Path) -> str:
    """Nombre sin extensiones (incluida .gz): "superficial_lineas.geojson.gz" → "superficial_lineas"."""
    nombre = ruta.name
    for sufijo in reversed(ruta.suffixes):
        if re.fullmatch(r"\.[A-Za-z]{2,8}", sufijo):
            nombre = nombre[: -len(sufijo)]
        else:
            break
    return nombre


def grupos_bronze(carpeta_raw: Path) -> list[GrupoBronze]:
    """Agrupa los ficheros de data/raw en vistas.

    Ficheros de una misma carpeta y formato cuyo nombre solo cambia en los números (2015.json, 2016.json…;
    13_2025.json…) forman una vista si son al menos MIN_FICHEROS_GRUPO; el resto va en una vista por fichero.
    """
    por_patron: dict[tuple[str, str, str], list[Path]] = {}
    for ruta in sorted(p for p in carpeta_raw.rglob("*") if p.is_file() and p.name not in NO_SON_BRONZE):
        formato = _formato(ruta)
        if formato is None:
            continue
        carpeta = ruta.parent.relative_to(carpeta_raw).as_posix()
        carpeta = "" if carpeta == "." else carpeta
        patron = re.sub(r"\d+", "#", _raiz_nombre(ruta))
        por_patron.setdefault((carpeta, formato, patron), []).append(ruta)

    grupos: list[GrupoBronze] = []
    for (carpeta, formato, patron), rutas in por_patron.items():
        if len(rutas) >= MIN_FICHEROS_GRUPO:
            grupos.append(GrupoBronze(_ident(f"{carpeta} {patron.replace('#', ' ')}"), carpeta, formato, tuple(rutas)))
        else:
            grupos.extend(GrupoBronze(_ident(f"{carpeta} {_raiz_nombre(r)}"), carpeta, formato, (r,)) for r in rutas)

    # Nombres repetidos (mismo nombre con formatos distintos): se añade el formato.
    cuenta: dict[str, int] = {}
    for g in grupos:
        cuenta[g.nombre] = cuenta.get(g.nombre, 0) + 1
    return [GrupoBronze(f"{g.nombre}_{g.formato}" if cuenta[g.nombre] > 1 else g.nombre, g.carpeta, g.formato,
                        g.ficheros) for g in grupos]


# Formas de leer un CSV crudo, por orden: comillas estándar y modo tolerante (filas irregulares tal cual) o el
# dialecto que detecte DuckDB; primero en UTF-8 y luego en Latin-1. Se usa la primera que lee el fichero entero.
_LECTURAS_CSV = tuple((codificacion, opciones) for codificacion in ("utf-8", "latin-1") for opciones in (
    ", quote = '\"', escape = '\"', strict_mode = false, null_padding = true", ""))


def _sql_vista_bronze(grupo: GrupoBronze, codificacion: str = "utf-8", opciones: str = "") -> str:
    lista = "[" + ", ".join(_literal(r) for r in grupo.ficheros) + "]"
    if grupo.formato == "json":
        return (f"CREATE OR REPLACE VIEW bronze.{grupo.nombre} AS SELECT filename, json AS documento "
                f"FROM read_json_objects({lista}, filename = true, format = 'auto', maximum_object_size = 536870912)")
    return (f"CREATE OR REPLACE VIEW bronze.{grupo.nombre} AS SELECT * FROM read_csv({lista}, filename = true, "
            f"union_by_name = true, all_varchar = true, encoding = '{codificacion}'{opciones})")


def _crear_vista_bronze(con: duckdb.DuckDBPyConnection, grupo: GrupoBronze) -> tuple[str | None, int | None]:
    """Crea la vista del grupo y la lee entera una vez (comprueba que todos sus ficheros se pueden consultar).

    Devuelve (None, filas) si va bien, o (motivo, None) si no se puede leer en SQL (y la vista no se crea).
    """
    if grupo.formato == "fichero":
        return "DuckDB no lee este formato sin extensiones: ábrelo a mano", None
    lecturas = _LECTURAS_CSV if grupo.formato == "csv" else (("utf-8", ""),)
    error = ""
    for codificacion, opciones in lecturas:
        try:
            con.execute(_sql_vista_bronze(grupo, codificacion, opciones))
            return None, con.execute(f"SELECT count(*) FROM bronze.{grupo.nombre}").fetchall()[0][0]
        except duckdb.Error as exc:
            error = str(exc).splitlines()[0][:200]
            con.execute(f"DROP VIEW IF EXISTS bronze.{grupo.nombre}")
    return f"No se pudo leer en SQL: {error}", None


def _abrir_json(ruta: Path):
    abrir = gzip.open if ruta.suffix.lower() == ".gz" else open
    with abrir(ruta, "rt", encoding="utf-8") as f:
        return json.load(f)


def _tipo_json(valor) -> str:
    if isinstance(valor, bool):
        return "booleano"
    if isinstance(valor, (int, float)):
        return "número"
    if isinstance(valor, str):
        return "texto"
    if valor is None:
        return "nulo"
    return "objeto" if isinstance(valor, dict) else "lista"


def campos_json(documento, prefijo: str = "", campos: dict[str, str] | None = None) -> dict[str, str]:
    """Rutas de los campos de un documento JSON con su tipo: {"included[].attributes.values[].value": "número"}.

    En las listas se recorren todos los elementos que son objetos (sus claves pueden variar) y el primero de los
    demás. Las claves numéricas (fechas u horas como "2015010100" o "2025-01-01") se agrupan en "<fecha o número>". Se para en
    MAX_CAMPOS_JSON campos.
    """
    campos = {} if campos is None else campos
    if len(campos) >= MAX_CAMPOS_JSON:
        return campos
    if isinstance(documento, dict):
        for clave, valor in documento.items():
            if len(campos) >= MAX_CAMPOS_JSON:
                break
            # Claves que son números o fechas (una por hora o por día: "2015010100") se cuentan como una sola.
            clave = "<fecha o número>" if re.fullmatch(r"-?\d+(?:[-/T:.]\d+)*", str(clave)) else clave
            ruta = f"{prefijo}.{clave}" if prefijo else str(clave)
            if ruta in campos and not isinstance(valor, (dict, list)):
                continue
            campos.setdefault(ruta, _tipo_json(valor))
            if isinstance(valor, (dict, list)):
                campos_json(valor, ruta, campos)
    elif isinstance(documento, list):
        ruta = f"{prefijo}[]"
        objetos = [v for v in documento if isinstance(v, dict)]
        for elemento in (objetos or documento[:1]):
            if isinstance(elemento, (dict, list)):
                campos_json(elemento, ruta, campos)
            else:
                campos.setdefault(ruta, _tipo_json(elemento))
    return campos


# ----------------------------------------------------------------------------------------------------------------
# Cabeceras de los ficheros que DuckDB no lee sin extensiones (Excel, ZIP, PDF): se leen con Python
# ----------------------------------------------------------------------------------------------------------------
FILAS_BUSCAR_CABECERA = 25
MAX_COLUMNAS_HOJA = 80
MAX_CARACTERES_CABECERA = 80  # un texto más largo es una frase (aviso legal, nota), no el nombre de una columna


def _tipo_celda(valor) -> str:
    if valor is None or valor == "":
        return "vacío"
    if isinstance(valor, bool):
        return "booleano"
    if isinstance(valor, (int, float)):
        return "número"
    if hasattr(valor, "year"):
        return "fecha"
    return "texto"


def _cabecera_de_filas(filas: list[list]) -> tuple[int, list[tuple[str, str]]] | None:
    """Fila de cabecera de una hoja: entre las primeras, la que tiene más celdas de texto (los títulos van antes).

    Devuelve (número de fila desde 1, [(columna, tipo de la celda de debajo)]) o None si la hoja está vacía.
    """
    mejor, indice = 0, -1
    for i, fila in enumerate(filas):
        textos = sum(1 for v in fila if isinstance(v, str) and 0 < len(v.strip()) <= MAX_CARACTERES_CABECERA)
        if textos > mejor:
            mejor, indice = textos, i
    if indice < 0:
        return None
    cabecera = filas[indice]
    debajo = filas[indice + 1] if indice + 1 < len(filas) else []
    columnas = []
    for j, nombre in enumerate(cabecera[:MAX_COLUMNAS_HOJA]):
        if nombre is None or not 0 < len(str(nombre).strip()) <= MAX_CARACTERES_CABECERA:
            continue
        columnas.append((" ".join(str(nombre).split()), _tipo_celda(debajo[j] if j < len(debajo) else None)))
    return indice + 1, columnas


def _hojas_excel(contenido: bytes, extension: str) -> list[tuple[str, list[list]]]:
    """Primeras filas de cada hoja de un Excel (.xlsx con openpyxl, .xls con xlrd)."""
    hojas = []
    if extension == ".xlsx":
        import openpyxl
        libro = openpyxl.load_workbook(io.BytesIO(contenido), read_only=True, data_only=True)
        try:
            for hoja in libro.worksheets:
                filas = [list(f) for f in hoja.iter_rows(max_row=FILAS_BUSCAR_CABECERA, values_only=True)]
                hojas.append((hoja.title, filas))
        finally:
            libro.close()
    else:
        import xlrd
        libro = xlrd.open_workbook(file_contents=contenido, on_demand=True, logfile=io.StringIO())
        for nombre in libro.sheet_names():
            hoja = libro.sheet_by_name(nombre)
            filas = [hoja.row_values(i) for i in range(min(hoja.nrows, FILAS_BUSCAR_CABECERA))]
            hojas.append((nombre, filas))
    return hojas


def _campos_dbf(contenido: bytes) -> list[tuple[str, str]]:
    """Campos de un .dbf (tabla de atributos de un shapefile) leyendo solo su cabecera."""
    tipos = {"C": "texto", "N": "número", "F": "número", "D": "fecha", "L": "booleano"}
    largo_cabecera = struct.unpack("<H", contenido[8:10])[0]
    campos = []
    for inicio in range(32, largo_cabecera - 1, 32):
        bloque = contenido[inicio:inicio + 32]
        if not bloque or bloque[0] == 0x0D:
            break
        nombre = bloque[:11].split(b"\x00", 1)[0].decode("latin-1")
        campos.append((nombre, tipos.get(chr(bloque[11]), chr(bloque[11]))))
    return campos


def _columnas_excel(contenido: bytes, extension: str, prefijo: str) -> list[tuple[str, str, str]]:
    columnas = []
    for hoja, filas in _hojas_excel(contenido, extension):
        hallada = _cabecera_de_filas(filas)
        if hallada:
            fila, cols = hallada
            columnas += [(f"{prefijo}{hoja} → {c}", t, f"Cabecera en la fila {fila} de la hoja «{hoja}»")
                         for c, t in cols]
    return columnas


def _mb(bytes_: int) -> str:
    """Tamaño en MB con coma decimal: «37,6 MB»."""
    return f"{bytes_ / 1e6:.1f} MB".replace(".", ",")


def columnas_fichero(grupo: GrupoBronze) -> tuple[list[tuple[str, str, str]], str | None]:
    """Columnas de un grupo Bronze que DuckDB no lee: [(columna, tipo, descripción)] y una nota con el contenido.

    Excel: cada hoja con su fila de cabecera (si el grupo tiene varios ficheros, la unión de columnas). ZIP: lista
    de ficheros y las columnas de los Excel y .dbf que lleva dentro. PDF y Access (.mdb): sin columnas, con nota.
    """
    columnas: dict[str, tuple[str, str]] = {}
    notas: list[str] = []
    for ruta in grupo.ficheros:
        extension = ruta.suffix.lower()
        try:
            if extension in (".xlsx", ".xls"):
                for c, t, d in _columnas_excel(ruta.read_bytes(), extension, ""):
                    columnas.setdefault(c, (t, d))
            elif extension == ".zip":
                with zipfile.ZipFile(ruta) as zf:
                    miembros = [i for i in zf.infolist() if not i.is_dir()]
                    notas.append("Contiene: " + ", ".join(f"{Path(i.filename).name} ({_mb(i.file_size)})"
                                                           for i in miembros[:12]))
                    for i in miembros:
                        sufijo = Path(i.filename).suffix.lower()
                        if sufijo in (".xlsx", ".xls"):
                            for c, t, d in _columnas_excel(zf.read(i), sufijo, f"{Path(i.filename).name} → "):
                                columnas.setdefault(c, (t, d))
                        elif sufijo == ".dbf":
                            with zf.open(i) as fh:
                                cabecera = fh.read(32)
                                largo = struct.unpack("<H", cabecera[8:10])[0]
                                cabecera += fh.read(largo - 32)
                            for c, t in _campos_dbf(cabecera):
                                columnas.setdefault(f"{Path(i.filename).name} → {c}",
                                                    (t, "Campo de la tabla de atributos del shapefile"))
                        elif sufijo == ".mdb":
                            notas.append(f"{Path(i.filename).name} es una base de datos Access: se abre con Access "
                                         "o mdbtools (sus tablas no se leen sin ese controlador)")
            elif extension == ".pdf":
                notas.append("Documento PDF: no tiene tabla de columnas; ábrelo con un lector de PDF")
        except Exception as exc:  # un fichero ilegible no debe parar el catálogo: se anota el motivo
            notas.append(f"{ruta.name}: no se pudo leer la cabecera ({type(exc).__name__}: {str(exc)[:120]})")
    return [(c, t, d) for c, (t, d) in columnas.items()], ("; ".join(dict.fromkeys(notas)) or None)


def _campos_grupo_json(grupo: GrupoBronze) -> dict[str, str]:
    """Campos de los documentos del grupo: todos mientras no pasen de MAX_MB_RECORRER en total, y siempre el
    primero y el último (de los muy grandes, solo el primer nivel)."""
    campos: dict[str, str] = {}
    elegidos, acumulado = [], 0
    for ruta in grupo.ficheros:
        acumulado += ruta.stat().st_size
        if acumulado > MAX_MB_RECORRER * 1_048_576:
            break
        elegidos.append(ruta)
    for ruta in dict.fromkeys([grupo.ficheros[0], *elegidos, grupo.ficheros[-1]]):
        try:
            documento = _abrir_json(ruta)
        except (OSError, ValueError, UnicodeDecodeError):
            continue
        if ruta.stat().st_size > MAX_MB_RECORRER * 1_048_576:
            for clave, valor in (documento.items() if isinstance(documento, dict) else ()):
                campos.setdefault(str(clave), _tipo_json(valor))
        else:
            campos_json(documento, campos=campos)
    return campos


def _origen_curado(ruta: Path, carpeta_curado: Path) -> str:
    """Ruta de un fichero de la carpeta curada tal como está en el repositorio ("data/curated/…").

    La publicación trabaja sobre una copia temporal de data/curated: se guarda la ruta del original.
    """
    return "data/curated/" + ruta.relative_to(carpeta_curado).as_posix()


def _columnas_bd(con: duckdb.DuckDBPyConnection, esquema: str, tabla: str) -> list[tuple[str, str]]:
    return con.execute(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = ? AND table_name = ? ORDER BY ordinal_position", [esquema, tabla]).fetchall()


def _tablas(con: duckdb.DuckDBPyConnection, esquema: str) -> list[str]:
    return [t for (t,) in con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = ? ORDER BY 1", [esquema]).fetchall()]


# Columnas que son códigos con ceros a la izquierda ("01", "08019"): se leen siempre como texto.
_ES_CODIGO = re.compile(r"^(codigo|cod_|cpro|cmun)|(_ine|_codigo)$", re.IGNORECASE)


def _cargar_fichero(con: duckdb.DuckDBPyConnection, esquema: str, tabla: str, ruta: Path) -> None:
    """Carga un CSV, Parquet o JSON como tabla (los JSON, un documento por fila en la columna `documento`)."""
    if ruta.suffix == ".json":
        sql = (f"SELECT json AS documento FROM read_json_objects({_literal(ruta)}, format = 'auto', "
               f"maximum_object_size = 268435456)")
    elif ruta.suffix == ".parquet":
        sql = f"SELECT * FROM read_parquet({_literal(ruta)})"
    else:
        with ruta.open(encoding="utf-8-sig", newline="") as f:
            cabecera = next(csv.reader(f), [])
        codigos = [c for c in cabecera if _ES_CODIGO.search(c)]
        tipos = (", types = {" + ", ".join(f"'{c}': 'VARCHAR'" for c in codigos) + "}") if codigos else ""
        sql = f"SELECT * FROM read_csv({_literal(ruta)}, auto_detect = true, header = true{tipos})"
    con.execute(f"CREATE OR REPLACE TABLE {esquema}.{tabla} AS {sql}")


def _descripciones(carpeta_curado: Path) -> dict[tuple[str, str], str]:
    """Descripciones de columnas de los diccionarios de datos del panel: {(tabla, columna): texto}."""
    salida: dict[tuple[str, str], str] = {}
    for tabla in ("panel_provincia_mes", "provincias_actual"):
        ruta = carpeta_curado / f"diccionario_{tabla}.csv"
        if not ruta.exists():
            continue
        for _, fila in pd.read_csv(ruta, dtype=str, keep_default_na=False).iterrows():
            partes = [fila.get("descripcion", "")]
            if fila.get("unidad"):
                partes.append(f"[{fila['unidad']}]")
            if fila.get("fuente"):
                partes.append(f"Fuente: {fila['fuente']}.")
            salida[(tabla, fila["columna"])] = " ".join(p for p in partes if p)
    return salida


def _nombres_modelos(carpeta_curado: Path) -> dict[str, str]:
    ruta = carpeta_curado / "modelos" / "fichas_modelos.json"
    try:
        fichas = json.loads(ruta.read_text(encoding="utf-8")).get("fichas", {})
    except (OSError, ValueError):
        return {}
    elementos = fichas.items() if isinstance(fichas, dict) else ((f.get("id"), f) for f in fichas)
    return {clave: ficha.get("nombre") or ficha.get("titulo") or clave for clave, ficha in elementos if clave}


def cargar_capas(con: duckdb.DuckDBPyConnection, carpeta_raw: Path | None, carpeta_curado: Path,
                 raiz: Path) -> dict[str, int]:
    """Crea los esquemas bronze, silver y gold (salidas de modelos) y las tablas meta.catalogo, meta.columnas y
    meta.linaje. Necesita los esquemas fuentes, modelo, gold y dw ya cargados (cpd.almacen).

    carpeta_raw es data/raw (None: sin capa Bronze). Devuelve {objeto: filas}.
    """
    for esquema in ("bronze", "silver", "gold", "meta"):
        con.execute(f"CREATE SCHEMA IF NOT EXISTS {esquema}")
    catalogo: list[dict] = []
    columnas: list[dict] = []

    # Bronze: data/raw tal cual
    grupos = grupos_bronze(carpeta_raw) if carpeta_raw and carpeta_raw.is_dir() else []
    for grupo in grupos:
        nota, filas_bronze = _crear_vista_bronze(con, grupo)
        origen = f"data/raw/{grupo.carpeta}".rstrip("/")
        if len(grupo.ficheros) == 1:
            origen = f"{origen}/{grupo.ficheros[0].name}"
        cols = [] if nota else _columnas_bd(con, "bronze", grupo.nombre)
        catalogo.append({"capa": "bronze", "esquema": "bronze", "tabla": grupo.nombre,
                         "tipo": "fichero" if nota else "vista", "origen": origen, "formato": grupo.formato,
                         "ficheros": len(grupo.ficheros), "megabytes": grupo.megabytes, "filas": filas_bronze,
                         "columnas": len(cols), "nota": nota,
                         "_ficheros": [f"data/raw/{f.relative_to(carpeta_raw).as_posix()}" for f in grupo.ficheros]})
        columnas += [{"capa": "bronze", "esquema": "bronze", "tabla": grupo.nombre, "posicion": i, "columna": c,
                      "tipo": t, "descripcion": None} for i, (c, t) in enumerate(cols, 1)]
        if grupo.formato == "json":
            campos = _campos_grupo_json(grupo)
            columnas += [{"capa": "bronze", "esquema": "bronze", "tabla": grupo.nombre, "posicion": len(cols) + i,
                          "columna": f"documento → {ruta}", "tipo": tipo,
                          "descripcion": "Campo dentro del documento JSON (consúltalo con json_extract)"}
                         for i, (ruta, tipo) in enumerate(campos.items(), 1)]
            catalogo[-1]["columnas"] = len(cols) + len(campos)
        elif nota:
            cols_fichero, detalle = columnas_fichero(grupo)
            columnas += [{"capa": "bronze", "esquema": "bronze", "tabla": grupo.nombre, "posicion": i, "columna": c,
                          "tipo": t, "descripcion": d} for i, (c, t, d) in enumerate(cols_fichero, 1)]
            catalogo[-1]["columnas"] = len(cols_fichero) or None
            if detalle:
                catalogo[-1]["nota"] = f"{nota}. {detalle}"

    # Silver: tablas limpias (esquema fuentes) y las de data/clean y del control de calidad
    for tabla in _tablas(con, "fuentes"):
        con.execute(f"CREATE OR REPLACE VIEW silver.{tabla} AS SELECT * FROM fuentes.{tabla}")
        ficheros = [f"data/curated/tablas/{tabla}{ext}" for ext in (".csv", ".parquet")
                    if (carpeta_curado / "tablas" / f"{tabla}{ext}").exists()]
        catalogo.append({"capa": "silver", "esquema": "silver", "tabla": tabla, "tipo": "vista",
                         "origen": ficheros[0] if ficheros else f"data/curated/tablas/{tabla}",
                         "formato": " + ".join(Path(f).suffix.lstrip(".") for f in ficheros) or None})
    # (la publicación trabaja sobre una copia de data/curated sin data/clean: entonces se usa la del repositorio)
    carpeta_clean = next((c for c in (carpeta_curado.parent / "clean", raiz / "data" / "clean") if c.is_dir()), None)
    extras = [(r, f"data/clean/{r.name}") for r in sorted(carpeta_clean.glob("*.csv"))] if carpeta_clean else []
    extras += [(r, _origen_curado(r, carpeta_curado)) for r in (carpeta_curado / "calidad_demanda_ccaa.csv",)
               if r.exists()]
    for ruta, origen in extras:
        tabla = _ident(ruta.stem)
        try:
            _cargar_fichero(con, "silver", tabla, ruta)
            nota = None
        except duckdb.Error as exc:
            nota = f"No se pudo cargar: {str(exc).splitlines()[0][:200]}"
        catalogo.append({"capa": "silver", "esquema": "silver", "tabla": tabla, "tipo": "fichero" if nota else "tabla",
                         "origen": origen, "formato": "csv", "nota": nota})

    # Gold: panel, provincias actual, salidas de los modelos, tablas del panel de datos y modelo en estrella
    tablas_modelo = set(_tablas(con, "modelo"))
    for tabla in ("panel_provincia_mes", "provincias_actual"):
        if tabla in tablas_modelo:
            con.execute(f"CREATE OR REPLACE VIEW gold.{tabla} AS SELECT * FROM modelo.{tabla}")
            catalogo.append({"capa": "gold", "esquema": "gold", "tabla": tabla, "tipo": "vista",
                             "origen": f"data/curated/{tabla}.parquet", "formato": "parquet + csv"})
    previas = set(_tablas(con, "gold")) - {"panel_provincia_mes", "provincias_actual"}
    carpeta_modelos = carpeta_curado / "modelos"
    salidas = sorted(p for p in carpeta_modelos.glob("*") if p.suffix in (".csv", ".json")) \
        if carpeta_modelos.is_dir() else []
    con_csv = {p.stem for p in salidas if p.suffix == ".csv"}
    for ruta in salidas:
        tabla = _ident(f"{ruta.stem}_json" if ruta.suffix == ".json" and ruta.stem in con_csv else ruta.stem)
        tabla = f"modelo_{tabla}" if tabla in previas else tabla
        try:
            _cargar_fichero(con, "gold", tabla, ruta)
            nota = None
        except duckdb.Error as exc:
            nota = f"No se pudo cargar: {str(exc).splitlines()[0][:200]}"
        catalogo.append({"capa": "gold", "esquema": "gold", "tabla": tabla, "tipo": "fichero" if nota else "tabla",
                         "origen": _origen_curado(ruta, carpeta_curado), "formato": ruta.suffix.lstrip("."),
                         "nota": nota})
    for tabla in sorted(previas):
        catalogo.append({"capa": "gold", "esquema": "gold", "tabla": tabla, "tipo": "tabla",
                         "origen": "data/almacen (calculada en DuckDB)", "formato": "duckdb"})
    for tabla in _tablas(con, "dw"):
        catalogo.append({"capa": "gold", "esquema": "dw", "tabla": tabla, "tipo": "tabla",
                         "origen": "data/almacen (modelo en estrella)", "formato": "duckdb"})

    # Filas y columnas de Silver y Gold, con las descripciones de los diccionarios del panel
    descripciones = _descripciones(carpeta_curado)
    for fila in catalogo:
        if fila["capa"] == "bronze" or fila["tipo"] == "fichero":
            continue
        cols = _columnas_bd(con, fila["esquema"], fila["tabla"])
        fila["filas"] = con.execute(f"SELECT count(*) FROM {fila['esquema']}.{fila['tabla']}").fetchall()[0][0]
        fila["columnas"] = len(cols)
        columnas += [{"capa": fila["capa"], "esquema": fila["esquema"], "tabla": fila["tabla"], "posicion": i,
                      "columna": c, "tipo": t, "descripcion": descripciones.get((fila["tabla"], c))}
                     for i, (c, t) in enumerate(cols, 1)]

    linaje = construir_linaje(catalogo, _nombres_modelos(carpeta_curado))
    usos: dict[tuple[str, str], set[str]] = {}
    for fila in linaje:
        usos.setdefault((fila["esquema"], fila["tabla"]), set()).add(fila["modelo"])
    for fila in catalogo:
        fila["modelos"] = ", ".join(sorted(usos.get((fila["esquema"], fila["tabla"]), ()))) or None
    # Relación Bronze ↔ Silver para todas las tablas (también las que solo usa el mapa, no un modelo)
    bronze = [c for c in catalogo if c["capa"] == "bronze"]
    for fila in catalogo:
        if fila["capa"] == "silver":
            vistas = [c["tabla"] for c in bronze
                      if any(f == r or f.startswith(r.rstrip("/") + "/")
                             for r in BRONZE_DE_SILVER.get(fila["tabla"], ()) for f in c.get("_ficheros", ()))]
            fila["relacion"] = ("Sale de bronze: " + ", ".join(vistas)) if vistas else None
    for fila in bronze:
        tablas = sorted(t for t, rutas in BRONZE_DE_SILVER.items()
                        if any(f == r or f.startswith(r.rstrip("/") + "/") for r in rutas for f in fila["_ficheros"]))
        fila["relacion"] = ("Alimenta silver: " + ", ".join(tablas)) if tablas else None

    resumen: dict[str, int] = {}
    for nombre, filas, orden in (
            ("catalogo", catalogo, ["capa", "esquema", "tabla", "tipo", "origen", "formato", "ficheros", "megabytes",
                                    "filas", "columnas", "modelos", "relacion", "nota"]),
            ("columnas", columnas, ["capa", "esquema", "tabla", "posicion", "columna", "tipo", "descripcion"]),
            ("linaje", linaje, ["modelo", "nombre_modelo", "capa", "esquema", "tabla", "papel"])):
        df = pd.DataFrame(filas).reindex(columns=orden)
        for c in ("ficheros", "filas", "columnas", "posicion"):
            if c in df:
                df[c] = pd.to_numeric(df[c]).astype("Int64")
        for c in df.columns:
            if c not in ("ficheros", "filas", "columnas", "posicion", "megabytes"):
                df[c] = df[c].astype(object).where(df[c].notna(), None)
        con.register("_meta_df", df)
        con.execute(f"CREATE OR REPLACE TABLE meta.{nombre} AS SELECT * FROM _meta_df")
        con.unregister("_meta_df")
        resumen[f"meta.{nombre}"] = len(df)
    for capa in ("bronze", "silver", "gold"):
        resumen[f"capa {capa}"] = sum(1 for c in catalogo if c["capa"] == capa)
    return resumen


def construir_linaje(catalogo: list[dict], nombres: dict[str, str] | None = None) -> list[dict]:
    """Une el mapa MODELOS con lo que hay en el catálogo: por modelo, sus tablas de cada capa.

    Bronze sale de las tablas Silver que usa el modelo, directamente o a través del panel (BRONZE_DE_SILVER:
    carpetas o ficheros de data/raw). Papeles: entrada, entrada (vía panel), entrada (otro modelo) y salida.
    """
    nombres = {**NOMBRES_EXTRA, **(nombres or {})}
    hay = {(c["esquema"], c["tabla"]) for c in catalogo}
    bronze = [c for c in catalogo if c["capa"] == "bronze"]
    gold_por_fichero = {Path(c["origen"]).name: (c["esquema"], c["tabla"]) for c in catalogo
                        if c["capa"] == "gold" and str(c["origen"]).startswith("data/curated/modelos/")}

    def contiene(entrada: dict, ruta: str) -> bool:
        return any(f == ruta or f.startswith(ruta + "/") for f in entrada.get("_ficheros", (entrada["origen"],)))

    filas: list[dict] = []
    for modelo, mapa in MODELOS.items():
        base = {"modelo": modelo, "nombre_modelo": nombres.get(modelo, modelo)}
        directas = list(dict.fromkeys(mapa.get("silver", ())))
        via_panel = [t for t in dict.fromkeys(mapa.get("panel", ())) if t not in directas]
        vistos: set[str] = set()
        for tabla in directas + via_panel:
            for ruta in BRONZE_DE_SILVER.get(tabla, ()):
                for c in bronze:
                    if c["tabla"] not in vistos and contiene(c, ruta.rstrip("/")):
                        vistos.add(c["tabla"])
                        filas.append({**base, "capa": "bronze", "esquema": "bronze", "tabla": c["tabla"],
                                      "papel": "entrada" if tabla in directas else "entrada (vía panel)"})
        filas += [{**base, "capa": "silver", "esquema": "silver", "tabla": t, "papel": "entrada"}
                  for t in directas if ("silver", t) in hay]
        filas += [{**base, "capa": "silver", "esquema": "silver", "tabla": t, "papel": "entrada (vía panel)"}
                  for t in via_panel if ("silver", t) in hay]
        filas += [{**base, "capa": "gold", "esquema": "gold", "tabla": t, "papel": "entrada"}
                  for t in dict.fromkeys(mapa.get("gold_entrada", ())) if ("gold", t) in hay]
        filas += [{**base, "capa": "modelo", "esquema": None, "tabla": m, "papel": "entrada (otro modelo)"}
                  for m in mapa.get("modelos_entrada", ())]
        for fichero in dict.fromkeys(mapa.get("gold", ())):
            if fichero in gold_por_fichero:
                esquema, tabla = gold_por_fichero[fichero]
                filas.append({**base, "capa": "gold", "esquema": esquema, "tabla": tabla, "papel": "salida"})
    return filas
