"""
Almacén de datos del proyecto en DuckDB (Data Warehouse local).

Centraliza en un único fichero, data/almacen/p3_cpd.duckdb, todas las tablas que genera la capa de
datos por API (src/cpd/fuentes) para poder consultarlas con SQL, ordenarlas, cruzarlas y verlas en la
interfaz web de DuckDB. El fichero se reconstruye entero cada vez (es reproducible a partir de las
tablas curadas), así que no hay que mantenerlo a mano.

Esquemas:
  fuentes  una tabla por cada fichero de data/curated/tablas/ (clima, energía, paro, sismicidad...)
  modelo   tablas listas para entrenar y predecir: panel_provincia_mes, provincias_actual y sus diccionarios
  dw       modelo en estrella: dim_provincia, dim_tiempo, dim_fuente y fact_provincia_mes
  gold     tablas ya agregadas para el dashboard de datos y APIs (ver cpd.capas): capas, APIs, watermarks…,
           y la demanda eléctrica por provincia (demanda_provincia_mes, estimada por población)
  meta     registro de la carga (qué fichero, cuántas filas, cuándo)

Antes de cargar, cada tabla de data/curated/tablas/ se guarda también en Parquet si su CSV ha cambiado
(cpd.capas.tablas_a_parquet), y se cargan los Parquet (columnar y con tipos).

Uso:
  python -m cpd.almacen          reconstruye el almacén
  python -m cpd.almacen --ui     lo reconstruye y abre la interfaz web de DuckDB en el navegador
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from cpd import capas, linaje
from cpd.config import RUTA_RAIZ

CARPETA_CURADO = RUTA_RAIZ / "data" / "curated"
REGISTRO_DESCARGAS = RUTA_RAIZ / "data" / "raw" / "_registro_descargas.csv"
RUTA_DATOS_WEB = RUTA_RAIZ / "frontend" / "public" / "data" / "datos.json"
RUTA_ALMACEN = RUTA_RAIZ / "data" / "almacen" / "p3_cpd.duckdb"

# Columnas que son códigos con ceros a la izquierda ("01", "08019"): se leen siempre como texto.
_ES_CODIGO = re.compile(r"^(codigo|cod_|cpro|cmun)|(_ine|_codigo)$", re.IGNORECASE)
# Nombres posibles de la columna temporal del panel (mes).
_COLUMNAS_MES = ("mes", "fecha", "periodo", "fecha_mes")


def _ident(nombre: str) -> str:
    """Convierte un nombre de fichero en un identificador SQL seguro (minúsculas, guiones bajos)."""
    limpio = re.sub(r"[^0-9a-zA-Z_]", "_", nombre).strip("_").lower()
    return limpio if limpio and not limpio[0].isdigit() else f"t_{limpio}"


def _literal(ruta: Path) -> str:
    """Ruta como literal SQL (barras normales y comillas escapadas)."""
    return "'" + ruta.as_posix().replace("'", "''") + "'"


def _lector_csv(ruta: Path) -> str:
    """Expresión read_csv que fuerza a texto las columnas de código para no perder los ceros."""
    with ruta.open(encoding="utf-8-sig", newline="") as f:
        cabecera = next(csv.reader(f), [])
    tipos = {c: "VARCHAR" for c in cabecera if _ES_CODIGO.search(c)}
    if not tipos:
        return f"read_csv({_literal(ruta)}, auto_detect = true, header = true)"
    tipos_sql = ", ".join(f"'{c}': 'VARCHAR'" for c in tipos)
    return f"read_csv({_literal(ruta)}, auto_detect = true, header = true, types = {{{tipos_sql}}})"


def _lector(ruta: Path) -> str:
    return f"read_parquet({_literal(ruta)})" if ruta.suffix == ".parquet" else _lector_csv(ruta)


def _cargar(con: duckdb.DuckDBPyConnection, esquema: str, tabla: str, ruta: Path, carpeta: Path) -> int:
    con.execute(f"CREATE OR REPLACE TABLE {esquema}.{tabla} AS SELECT * FROM {_lector(ruta)}")
    filas = con.execute(f"SELECT count(*) FROM {esquema}.{tabla}").fetchone()[0]
    con.execute("INSERT INTO meta.carga VALUES (?, ?, ?, ?, ?)",
                [esquema, tabla, ruta.relative_to(carpeta).as_posix(), filas, dt.datetime.now()])
    return filas


def _preferir_parquet(carpeta: Path, nombre: str) -> Path | None:
    """Devuelve <nombre>.parquet si existe (conserva los tipos), si no <nombre>.csv, si no None."""
    for ext in (".parquet", ".csv"):
        ruta = carpeta / f"{nombre}{ext}"
        if ruta.exists():
            return ruta
    return None


def _columnas(con: duckdb.DuckDBPyConnection, esquema: str, tabla: str) -> list[str]:
    filas = con.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = ? AND table_name = ?",
        [esquema, tabla]).fetchall()
    return [f[0] for f in filas]


def _existe(con: duckdb.DuckDBPyConnection, esquema: str, tabla: str) -> bool:
    return bool(_columnas(con, esquema, tabla))


# Vistas agregables sin multiplicar valores nacionales, autonómicos o por cuenca por provincia.
_HECHOS = (
    ("fact_energia_ccaa_mes", ("codigo_ccaa", "mes"),
     ("demanda_ccaa_mwh", "generacion_total_ccaa_mwh", "generacion_renovable_ccaa_mwh", "pct_renovable_ccaa")),
    ("fact_reservas_ambito_mes", ("ambito_hidrografico", "mes"),
     ("reserva_hidrica_pct", "reserva_hidrica_hm3", "capacidad_embalses_ambito_hm3")),
    ("fact_energia_nacional_mes", ("mes",),
     ("precio_spot_medio_mes_eur_mwh", "precio_pvpc_medio_mes_eur_mwh", "emisiones_co2_nacional_tco2eq")),
)


def _vistas_hechos(con: duckdb.DuckDBPyConnection) -> None:
    columnas = set(_columnas(con, "dw", "fact_provincia_mes"))
    for vista, claves, indicadores in _HECHOS:
        disponibles = [campo for campo in indicadores if campo in columnas]
        if not set(claves).issubset(columnas) or not disponibles:
            continue
        grupo = ", ".join(claves)
        filtro = " AND ".join(f"{clave} IS NOT NULL" for clave in claves)
        conflicto = " OR ".join(f"count(DISTINCT {campo}) > 1" for campo in disponibles)
        seleccion = ", ".join(f"max({campo}) AS {campo}" for campo in disponibles)
        base = f"FROM dw.fact_provincia_mes WHERE {filtro} GROUP BY {grupo}"
        if con.execute(f"SELECT 1 {base} HAVING {conflicto} LIMIT 1").fetchone():
            raise ValueError(f"Valores incompatibles para la granularidad de {vista}")
        con.execute(f"CREATE VIEW dw.{vista} AS SELECT {grupo}, {seleccion} {base}")


def construir(ruta_almacen: Path = RUTA_ALMACEN, carpeta_curado: Path = CARPETA_CURADO,
              registro: Path = REGISTRO_DESCARGAS, ruta_historial: Path | None = None,
              capas_bd: bool = True) -> dict[str, int]:
    """Reconstruye el almacén DuckDB y devuelve {esquema.tabla: filas}.

    Con capas_bd añade al final los esquemas bronze, silver y gold con todas las tablas y el catálogo meta
    (cpd.linaje). La capa Bronze se lee de la carpeta del registro de descargas si es data/raw.
    """
    ruta_almacen.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".duckdb-", dir=ruta_almacen.parent) as temporal:
        tmp = Path(temporal) / "almacen.duckdb"
        resumen = _construir(tmp, carpeta_curado, registro,
                             ruta_historial or ruta_almacen.parent / capas.NOMBRE_HISTORIAL)
        if capas_bd:
            with duckdb.connect(str(tmp)) as con:
                carpeta_raw = registro.parent if registro.parent.name == "raw" else None
                resumen.update(linaje.cargar_capas(con, carpeta_raw, carpeta_curado, RUTA_RAIZ))
        tmp.replace(ruta_almacen)
    return resumen


def _construir(tmp: Path, carpeta_curado: Path, registro: Path, ruta_historial: Path) -> dict[str, int]:
    resumen: dict[str, int] = {}
    with duckdb.connect(str(tmp)) as con:
        for esquema in ("fuentes", "modelo", "dw", "meta"):
            con.execute(f"CREATE SCHEMA IF NOT EXISTS {esquema}")
        con.execute("CREATE TABLE meta.carga (esquema VARCHAR, tabla VARCHAR, origen VARCHAR, "
                    "filas BIGINT, cargado_en TIMESTAMP)")

        # 1) Tablas fuente: cada fichero de data/curated/tablas/ (Parquet si lo hay, si no CSV)
        carpeta_tablas = carpeta_curado / "tablas"
        capas.tablas_a_parquet(carpeta_tablas, _lector_csv)
        nombres = sorted({p.stem for p in carpeta_tablas.glob("*") if p.suffix in (".csv", ".parquet")})
        for nombre in nombres:
            ruta = _preferir_parquet(carpeta_tablas, nombre)
            resumen[f"fuentes.{_ident(nombre)}"] = _cargar(con, "fuentes", _ident(nombre), ruta, carpeta_curado)

        # 2) Tablas del modelo (entrenamiento y predicción) y sus diccionarios de datos
        for nombre in ("panel_provincia_mes", "provincias_actual",
                       "diccionario_panel_provincia_mes", "diccionario_provincias_actual"):
            ruta = _preferir_parquet(carpeta_curado, nombre)
            if ruta:
                resumen[f"modelo.{nombre}"] = _cargar(con, "modelo", nombre, ruta, carpeta_curado)

        # 3) Modelo en estrella
        if _existe(con, "fuentes", "provincias"):
            con.execute("CREATE OR REPLACE TABLE dw.dim_provincia AS SELECT * FROM fuentes.provincias")
            resumen["dw.dim_provincia"] = con.execute("SELECT count(*) FROM dw.dim_provincia").fetchone()[0]

        col_mes = None
        if _existe(con, "modelo", "panel_provincia_mes"):
            cols = _columnas(con, "modelo", "panel_provincia_mes")
            col_mes = next((c for c in _COLUMNAS_MES if c in cols), None)
        if col_mes:
            rango = (f"SELECT date_trunc('month', min(CAST({col_mes} AS DATE))) AS ini, "
                     f"date_trunc('month', max(CAST({col_mes} AS DATE))) AS fin FROM modelo.panel_provincia_mes")
        else:
            rango = "SELECT DATE '2015-01-01' AS ini, date_trunc('month', current_date) AS fin"
        con.execute(f"""
            CREATE OR REPLACE TABLE dw.dim_tiempo AS
            WITH r AS ({rango})
            SELECT CAST(mes AS DATE)                    AS mes,
                   year(mes)                            AS anio,
                   quarter(mes)                         AS trimestre,
                   month(mes)                           AS mes_num,
                   strftime(mes, '%Y-%m')               AS etiqueta
            FROM r, generate_series(r.ini, r.fin, INTERVAL 1 MONTH) AS g(mes)
            ORDER BY mes
        """)
        resumen["dw.dim_tiempo"] = con.execute("SELECT count(*) FROM dw.dim_tiempo").fetchone()[0]

        if registro.exists():
            con.execute(f"""
                CREATE OR REPLACE TABLE dw.dim_fuente AS
                SELECT row_number() OVER (ORDER BY fuente, descripcion) AS id_fuente,
                       fuente, descripcion, url,
                       max(CAST(fecha_descarga AS TIMESTAMP)) AS ultima_descarga,
                       count(*) AS descargas
                FROM {_lector_csv(registro)}
                GROUP BY fuente, descripcion, url
            """)
            resumen["dw.dim_fuente"] = con.execute("SELECT count(*) FROM dw.dim_fuente").fetchone()[0]

        if col_mes and _existe(con, "modelo", "panel_provincia_mes"):
            con.execute(f"""
                CREATE OR REPLACE VIEW dw.fact_provincia_mes AS
                SELECT CAST(p.{col_mes} AS DATE) AS mes, p.* EXCLUDE ({col_mes})
                FROM modelo.panel_provincia_mes AS p
            """)
            _vistas_hechos(con)

        # 4) Capa Gold del dashboard (capas, APIs, watermarks, formatos) y su historial de watermarks
        resumen.update(capas.construir_gold(
            con, raiz=registro.parent.parent.parent, registro=registro, carpeta_curado=carpeta_curado,
            ruta_historial=ruta_historial, lector_csv=_lector_csv))

        # 5) Demanda eléctrica por provincia (estimada donde la comunidad tiene varias provincias)
        filas = _demanda_provincia_estimada(con)
        if filas is not None:
            resumen[f"gold.{TABLA_DEMANDA_PROVINCIA}"] = filas

    return resumen


TABLA_DEMANDA_PROVINCIA = "demanda_provincia_mes"
_COLUMNAS_DEMANDA_PROVINCIA = ("codigo_provincia", "mes", "provincia", "codigo_ccaa", "ccaa", "demanda_ccaa_mwh",
                               "poblacion")


def _demanda_provincia_estimada(con: duckdb.DuckDBPyConnection) -> int | None:
    """Crea `gold.demanda_provincia_mes`: demanda eléctrica mensual por provincia (MWh), real o estimada.

    REData solo publica la demanda por comunidad autónoma. Recomendación (no viene de clase): repartirla entre las
    provincias de la comunidad según su población, sin inventar datos nuevos.

    - Comunidad de una sola provincia (Madrid, Asturias, Cantabria, La Rioja, Murcia, Navarra, Illes Balears, Ceuta y
      Melilla): la demanda de la provincia es la de la comunidad (`es_estimacion` = False).
    - Comunidad de varias provincias: demanda de la comunidad × población de la provincia ÷ población de la comunidad
      en ese mes (`es_estimacion` = True). Subestima las provincias muy industriales y sobrestima las residenciales.
    - Población del INE del año del mes; en los meses de un año aún sin publicar se usa el último año con dato
      (`anio_poblacion` lo dice).
    - Un mes sin demanda válida de la comunidad (control de calidad) queda sin demanda en sus provincias.

    La suma de las provincias de una comunidad devuelve la demanda de la comunidad. Devuelve el número de filas, o
    None si el panel no tiene las columnas necesarias.
    """
    if not _existe(con, "dw", "fact_provincia_mes"):
        return None
    if not set(_COLUMNAS_DEMANDA_PROVINCIA).issubset(_columnas(con, "dw", "fact_provincia_mes")):
        return None
    con.execute("CREATE SCHEMA IF NOT EXISTS gold")
    con.execute(f"""
        CREATE OR REPLACE TABLE gold.{TABLA_DEMANDA_PROVINCIA} AS
        WITH base AS (
            SELECT CAST(mes AS DATE) AS mes, codigo_provincia, provincia, codigo_ccaa, ccaa,
                   CAST(demanda_ccaa_mwh AS DOUBLE) AS demanda_ccaa_mwh,
                   CAST(poblacion AS DOUBLE) AS poblacion_mes,
                   CASE WHEN poblacion IS NOT NULL THEN year(CAST(mes AS DATE)) END AS anio_dato
            FROM dw.fact_provincia_mes
            WHERE codigo_provincia IS NOT NULL AND codigo_ccaa IS NOT NULL
        ),
        con_poblacion AS (
            SELECT *,
                   last_value(poblacion_mes IGNORE NULLS) OVER anterior AS poblacion,
                   last_value(anio_dato IGNORE NULLS) OVER anterior AS anio_poblacion
            FROM base
            WINDOW anterior AS (PARTITION BY codigo_provincia ORDER BY mes
                                ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        ),
        con_cuota AS (
            SELECT *,
                   poblacion / sum(poblacion) OVER (PARTITION BY codigo_ccaa, mes) AS cuota_poblacion,
                   count(*) OVER (PARTITION BY codigo_ccaa, mes) AS provincias_ccaa
            FROM con_poblacion
        )
        SELECT mes, codigo_provincia, provincia, codigo_ccaa, ccaa,
               demanda_ccaa_mwh,
               CASE WHEN provincias_ccaa = 1 THEN demanda_ccaa_mwh
                    ELSE demanda_ccaa_mwh * cuota_poblacion END AS demanda_provincia_mwh,
               provincias_ccaa > 1 AS es_estimacion,
               CASE WHEN provincias_ccaa = 1 THEN 1.0 ELSE cuota_poblacion END AS cuota_poblacion,
               CAST(poblacion AS BIGINT) AS poblacion,
               anio_poblacion,
               CASE WHEN provincias_ccaa = 1 THEN 'REData: la comunidad tiene una sola provincia'
                    ELSE 'Estimación: demanda de la comunidad × cuota de población de la provincia' END AS metodo
        FROM con_cuota
        ORDER BY codigo_provincia, mes
    """)
    return con.execute(f"SELECT count(*) FROM gold.{TABLA_DEMANDA_PROVINCIA}").fetchone()[0]


def abrir_ui(ruta_almacen: Path = RUTA_ALMACEN) -> None:
    """Abre la interfaz web de DuckDB (http://localhost:4213) sobre el almacén, de solo lectura."""
    con = duckdb.connect(str(ruta_almacen), read_only=True)
    print(con.execute("CALL start_ui()").fetchall()[0][0])
    print("Interfaz abierta en el navegador. Pulsa Enter para cerrarla.")
    try:
        input()
    finally:
        con.execute("CALL stop_ui_server()")
        con.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Construye el almacén DuckDB del proyecto.")
    parser.add_argument("--ui", action="store_true", help="abrir la interfaz web de DuckDB al terminar")
    parser.add_argument("--publicado", action="store_true",
                        help="no reconstruir: usar el almacén de la publicación activa (lo usa scripts/abrir_datos.ps1)")
    args = parser.parse_args()

    if args.publicado:
        from cpd.publicar import ruta_almacen_publicado  # import local: publicar importa este módulo
        ruta = ruta_almacen_publicado()
        print(f"Almacén publicado: {ruta.relative_to(RUTA_RAIZ) if ruta.is_relative_to(RUTA_RAIZ) else ruta}")
        if args.ui:
            abrir_ui(ruta)
        return

    resumen = construir()
    ancho = max(len(k) for k in resumen) if resumen else 10
    for tabla, filas in resumen.items():
        print(f"  {tabla:<{ancho}}  {filas:>10,} filas")
    print(f"Almacén: {RUTA_ALMACEN.relative_to(RUTA_RAIZ)}")
    # Copia de respaldo del dashboard de datos de la web (la versión publicada lleva la suya).
    capas.escribir_json_web(capas.exportar_web(RUTA_ALMACEN), RUTA_DATOS_WEB)
    print(f"Dashboard de datos: {RUTA_DATOS_WEB.relative_to(RUTA_RAIZ)}")
    if args.ui:
        abrir_ui()


if __name__ == "__main__":
    main()
