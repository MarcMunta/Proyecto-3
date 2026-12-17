"""
Resumen de cada capa para su página: qué se ha hecho, unas cifras y dos gráficos de barras.

Las cifras y las barras salen de los metadatos del almacén (meta.catalogo, meta.linaje y meta.columnas) y de las filas
contadas al escribir las páginas. Lo único escrito a mano son las frases que explican el proceso, con las reglas de
docs/metodologia/04_Reglas_de_datos.md. En las frases, `así` se pinta como código.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field

MAX_BARRAS = 10
FORMATOS = {"csv": "CSV", "json": "JSON", "fichero": "Excel, ZIP y PDF"}
TIPOS = (  # tipo de DuckDB (por cómo empieza) → nombre corto en español
    ("TIMESTAMP", "fecha y hora"), ("DATE", "fecha"), ("DOUBLE", "decimal"), ("FLOAT", "decimal"),
    ("DECIMAL", "decimal"), ("BIGINT", "entero"), ("INTEGER", "entero"), ("BOOLEAN", "sí / no"),
    ("VARCHAR", "texto"), ("JSON", "JSON"),
)
TIPOS_VISOR = {"num": "número", "bool": "sí / no", "txt": "texto", "crudo": "número, tal cual llegó"}


@dataclass
class Barra:
    etiqueta: str
    valor: float
    texto: str  # el valor ya escrito, p. ej. «541 MB · 28 ficheros»


@dataclass
class Grafico:
    titulo: str
    nota: str
    barras: list[Barra]


@dataclass
class Resumen:
    puntos: list[str] = field(default_factory=list)
    cifras: list[tuple[str, str]] = field(default_factory=list)  # (valor, qué es)
    graficos: list[Grafico] = field(default_factory=list)


def miles(n: float) -> str:
    """Entero con punto de miles: 15667615 → «15.667.615»."""
    return f"{round(n):,}".replace(",", ".")


def cantidad(n: float) -> str:
    """Cifra corta para las tarjetas: 15667615 → «15,7 millones»; por debajo del millón, con punto de miles."""
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}".replace(".", ",") + " millones"
    return miles(n)


def tipo_columna(tipo_duckdb: str | None, tipo_visor: str | None = None) -> str:
    """Nombre corto del tipo de una columna: el de DuckDB si se sabe; si no, el que dedujo el visor."""
    if tipo_duckdb:
        for prefijo, nombre in TIPOS:
            if tipo_duckdb.upper().startswith(prefijo):
                return nombre
        return tipo_duckdb.lower()
    return TIPOS_VISOR.get(tipo_visor or "", "texto")


def fuente(titulo: str) -> str:
    """Quién da los datos, según el título de la tabla: «INE: padrón…» → «INE»."""
    return titulo.split(":", 1)[0].strip()


def _barras(valores: dict[str, float], textos: dict[str, str], resto: str) -> list[Barra]:
    """Barras de mayor a menor; a partir de MAX_BARRAS, las demás se suman en una barra «resto»."""
    orden = sorted(valores, key=lambda k: (-valores[k], k))
    barras = [Barra(k, valores[k], textos[k]) for k in orden[:MAX_BARRAS]]
    sobran = orden[MAX_BARRAS:]
    if sobran:
        total = sum(valores[k] for k in sobran)
        barras.append(Barra(resto.format(n=len(sobran)), total, miles(total)))
    return barras


def _filas_por_tabla(tablas: list[dict]) -> Grafico:
    valores = {t["nombre"]: t["filas"] for t in tablas}
    orden = sorted(valores, key=lambda k: (-valores[k], k))[:MAX_BARRAS]
    return Grafico("Filas de las tablas más grandes", f"Las {len(orden)} con más filas de las {len(tablas)}.",
                   [Barra(k, valores[k], miles(valores[k])) for k in orden])


def _bronze(tablas: list[dict], catalogo: list[dict]) -> Resumen:
    ficheros = sum(int(f.get("ficheros") or 0) for f in catalogo)
    megas = sum(float(f.get("megabytes") or 0) for f in catalogo)
    nombres = {t["nombre"] for t in tablas}
    guardado = f": {miles(ficheros)} ficheros y {miles(megas)} MB" if ficheros else ""
    registro = " y deja una línea en `registro_descargas` (qué, de dónde, cuándo y cuánto)" \
        if "registro_descargas" in nombres else " y deja una línea en el registro de descargas"
    puntos = [
        f"Se descargó cada fuente de su API o de su web y se guardó tal cual en `data/raw`{guardado}.",
        f"Nada se edita ni se sobrescribe: cada descarga lleva su fecha{registro}. Reglas R-2 y R-17.",
        "La base de datos no copia los ficheros: cada grupo de CSV o JSON es una vista que los lee al consultarla. "
        "Los Excel, ZIP y PDF se abren aquí hoja a hoja.",
        "Los valores salen como llegaron, sin limpiar ni corregir: eso se hace en Silver.",
    ]
    filas = sum(t["filas"] for t in tablas)
    cifras = [(miles(len(tablas)), "tablas"), (cantidad(filas), "filas")]
    if ficheros:
        cifras += [(miles(ficheros), "ficheros"), (f"{miles(megas)} MB", "en disco")]

    por_fuente: dict[str, float] = defaultdict(float)
    for t in tablas:
        por_fuente[fuente(t["titulo"] or t["nombre"])] += t["filas"]
    graficos = [Grafico("Filas que llegaron, por fuente", "Suma de las filas de sus tablas, tal cual se descargaron.",
                        _barras(por_fuente, {k: miles(v) for k, v in por_fuente.items()}, "Otras {n} fuentes"))]
    megas_formato: dict[str, float] = defaultdict(float)
    ficheros_formato: Counter = Counter()
    for f in catalogo:
        clave = FORMATOS.get(f.get("formato") or "", f.get("formato") or "otro")
        megas_formato[clave] += float(f.get("megabytes") or 0)
        ficheros_formato[clave] += int(f.get("ficheros") or 0)
    if megas:
        textos = {k: f"{miles(v)} MB · {miles(ficheros_formato[k])} fichero{'' if ficheros_formato[k] == 1 else 's'}"
                  for k, v in megas_formato.items()}
        graficos.append(Grafico("Tamaño en disco, por formato", "Megabytes en data/raw y número de ficheros.",
                                _barras(megas_formato, textos, "Otros {n}")))
    return Resumen(puntos, cifras, graficos)


def _silver(tablas: list[dict], catalogo: list[dict], columnas: list[dict]) -> Resumen:
    total = len(tablas)
    filas = {t["nombre"]: t["filas"] for t in tablas}
    origenes = {f["nombre"]: (f.get("relacion") or "").split("bronze:", 1)[1].split(";")[0].split(",")
                for f in catalogo if "Sale de bronze:" in (f.get("relacion") or "")}
    puntos = []
    if origenes:
        mayor = max(sorted(origenes), key=lambda k: len(origenes[k]))
        puntos.append(f"Cada tabla sale de una o varias vistas de Bronze: {len(origenes)} de {total} tienen su origen "
                      f"anotado, y `{mayor}` junta {len(origenes[mayor])}.")
    n_columnas = len(columnas) or sum(t["columnas"] for t in tablas)
    puntos.append(f"Columnas con su unidad en el nombre (`demanda_mwh`), códigos INE como texto con sus ceros "
                  f"(«08») y fechas como fechas: las {miles(n_columnas)} columnas tienen tipo. Reglas R-4 y R-5.")
    apartados = filas.get("calidad_demanda_ccaa")
    atipicos = (f"; los atípicos se apartan con su motivo, como los {miles(apartados)} meses de "
                f"`calidad_demanda_ccaa` (R-10)" if apartados else "")
    puntos.append(f"Los huecos se quedan vacíos, no se inventan (R-1){atipicos}.")
    dobles = sum(1 for f in catalogo if "parquet" in (f.get("formato") or ""))
    if dobles:
        puntos.append(f"Se guarda en CSV y en Parquet ({dobles} de {total} tablas; el resto, en CSV) y se carga en "
                      "DuckDB, donde los modelos la leen con SQL.")
    cifras = [(miles(total), "tablas"), (cantidad(sum(filas.values())), "filas"), (miles(n_columnas), "columnas")]
    graficos = []
    if columnas:
        tipos = Counter(tipo_columna(c.get("tipo")) for c in columnas)
        graficos.append(Grafico("Tipo de cada columna", f"Las {miles(len(columnas))} columnas, según su tipo en DuckDB.",
                                _barras(dict(tipos), {k: miles(v) for k, v in tipos.items()}, "Otros {n}")))
    graficos.append(_filas_por_tabla(tablas))
    return Resumen(puntos, cifras, graficos)


def _gold(tablas: list[dict], linaje: list[dict]) -> Resumen:
    por_nombre = {t["nombre"]: t for t in tablas}
    salidas: dict[str, set[str]] = defaultdict(set)
    for fila in linaje:
        if fila.get("capa") == "gold" and fila.get("papel") == "salida":
            nombre = fila["tabla"] if fila.get("esquema") == "gold" else f"{fila['esquema']}_{fila['tabla']}"
            if nombre in por_nombre:
                salidas[fila.get("nombre_modelo") or fila["modelo"]].add(nombre)
    modelos = {f.get("nombre_modelo") or f["modelo"] for f in linaje
               if f.get("papel") == "salida" and f.get("modelo") != "comun"}
    de_modelos = set().union(*salidas.values()) if salidas else set()
    estrella = sorted(n for n in por_nombre if n.startswith("dw_"))
    dimensiones = [n.removeprefix("dw_dim_") for n in estrella if n.startswith("dw_dim_")]
    hechos = [n for n in estrella if n.startswith("dw_fact_")]

    puntos = []
    panel = por_nombre.get("panel_provincia_mes")
    if panel:
        puntos.append(f"Las tablas de Silver se cruzan en `panel_provincia_mes`: {miles(panel['filas'])} filas, una "
                      f"por provincia y mes, con {panel['columnas']} columnas.")
    if de_modelos:
        puntos.append(f"Los {len(modelos)} modelos guardan aquí lo que calculan ({len(de_modelos)} tablas): "
                      "previsiones, el error de cada candidato y la ficha de cada modelo.")
    if estrella:
        puntos.append(f"El modelo en estrella (`dw`) tiene {len(dimensiones)} dimensiones ({', '.join(dimensiones)}) "
                      f"y {len(hechos)} tablas de hechos: cada dato en su nivel, para consultarlo con SQL.")
    puntos.append("La web y el mapa solo leen de aquí (R-21)"
                  + (": `provincias_actual` es la foto de cada provincia que pinta el mapa." if "provincias_actual"
                     in por_nombre else "."))
    cifras = [(miles(len(tablas)), "tablas"), (cantidad(sum(t["filas"] for t in tablas)), "filas")]
    if modelos:
        cifras.append((miles(len(modelos)), "modelos"))
    if estrella:
        cifras.append((miles(len(estrella)), "tablas en estrella"))

    graficos = []
    if salidas or estrella:
        usos = {k: float(len(v)) for k, v in salidas.items()}
        if estrella:
            usos["Modelo en estrella (dw)"] = len(estrella)
        resto = len(tablas) - len(de_modelos) - len(estrella)
        if resto > 0:
            usos["Panel, mapa y control del almacén"] = resto
        textos = {k: f"{miles(v)} tabla{'' if v == 1 else 's'}" for k, v in usos.items()}
        orden = sorted(usos, key=lambda k: (-usos[k], k))
        graficos.append(Grafico("Quién escribe cada tabla", "Tablas de Gold según el modelo que las produce "
                                "(meta.linaje).", [Barra(k, usos[k], textos[k]) for k in orden]))
    graficos.append(_filas_por_tabla(tablas))
    return Resumen(puntos, cifras, graficos)


def resumir(capa: str, tablas: list[dict], catalogo: list[dict], linaje: list[dict] | None = None,
            columnas: list[dict] | None = None) -> Resumen:
    """Resumen de una capa.

    Args:
        capa: "bronze", "silver" o "gold".
        tablas: las tablas de la capa con nombre, titulo, filas y columnas (las de datos/tablas.json).
        catalogo: sus filas de meta.catalogo, con la clave «nombre» añadida (ficheros, megabytes, formato, relacion).
        linaje: filas de meta.linaje (solo Gold las usa).
        columnas: filas de meta.columnas de la capa (solo Silver las usa).
    """
    if capa == "bronze":
        return _bronze(tablas, catalogo)
    if capa == "silver":
        return _silver(tablas, catalogo, columnas or [])
    return _gold(tablas, linaje or [])
