"""Estado de las masas de agua por provincia (planes hidrológicos 2022-2027, MITECO). Requisito E18.

Fuente: servicio WFS de la IDE del MITECO (``https://gis.miteco.gob.es/geoserver/agua/wfs``), capas de «estado
global» del tercer ciclo de planificación (PHC 2022-2027). Licencia CC BY 4.0, según la ficha del catálogo de
datos abiertos del MITECO. Es el mismo dato que los shapefiles de la página de descargas, pero el servicio no pide
el CAPTCHA de la descarga directa.

Capas (una fila por masa de agua, con su geometría en CRS84, lon/lat):
- ``agua:estado_masas_aguaspf_2027_l_global``: masas superficiales en línea (ríos), unas 4.100.
- ``agua:estado_masas_aguaspf_2027_a_global``: masas superficiales en polígono (lagos, transición, costeras), unas 1.300.
- ``agua:estado_masas_aguasub_2027_global``: masas subterráneas, unas 800.

Campo ``est_global``: «Bueno o mejor» / «Peor que bueno» / «Sin datos…» en las superficiales, y «Bueno» / «Malo»
en las subterráneas. Una masa está en buen estado si el campo empieza por «Bueno»; las «Sin datos» no se cuentan en
el porcentaje.

Asignación a provincias: una masa cuenta en **cada** provincia con la que se cruza su geometría (un río que pasa por
tres provincias cuenta en las tres). Así el porcentaje describe el estado del agua que hay en la provincia, sin
inventar un reparto. Las masas costeras que no tocan tierra no se asignan a ninguna provincia.

Las respuestas del servicio se guardan tal cual, comprimidas, en ``data/raw/api/miteco/masas_agua``.
"""

from __future__ import annotations

import gzip
import json
from pathlib import Path
from typing import Any

import pandas as pd

from cpd.fuentes.http import RUTA_API, ErrorFuente, pedir, registrar

FUENTE: str = "MITECO estado de las masas de agua (PHC 2022-2027)"
URL_WFS: str = "https://gis.miteco.gob.es/geoserver/agua/wfs"
CARPETA: Path = RUTA_API / "miteco" / "masas_agua"
RUTA_POLIGONOS: Path = RUTA_API / "provincias" / "poligonos_provincias.geojson"
TIMEOUT_SEGUNDOS: float = 600.0  # la capa de ríos pesa unos 200 MB sin comprimir

# Capa → (nombre WFS, campo con el nombre de la masa, tipo de masa).
CAPAS: dict[str, tuple[str, str, str]] = {
    "superficial_lineas": ("agua:estado_masas_aguaspf_2027_l_global", "nombre_masa", "superficial"),
    "superficial_poligonos": ("agua:estado_masas_aguaspf_2027_a_global", "nombre_masa", "superficial"),
    "subterranea": ("agua:estado_masas_aguasub_2027_global", "nom_masa", "subterranea"),
}

COLUMNAS: tuple[str, ...] = (
    "masas_superficiales", "masas_superficiales_buen_estado", "pct_masas_superficiales_buen_estado",
    "masas_subterraneas", "masas_subterraneas_buen_estado", "pct_masas_subterraneas_buen_estado",
    "masas_sin_datos_estado",
)


def ruta_capa(capa: str, carpeta: Path = CARPETA) -> Path:
    """Fichero local (GeoJSON comprimido con gzip) de una capa."""
    return carpeta / f"{capa}.geojson.gz"


def descargar(capa: str, carpeta: Path = CARPETA, forzar: bool = False) -> Path:
    """Descarga una capa del WFS del MITECO (si no está ya) y la guarda comprimida.

    Pide solo los campos que se usan (código, nombre, estado ecológico, químico y global) y la geometría en CRS84.

    Args:
        capa: clave de ``CAPAS``.
        carpeta: carpeta de destino.
        forzar: descargar aunque el fichero ya exista.

    Returns:
        La ruta del fichero ``.geojson.gz``.
    """
    nombre_wfs, campo_nombre, tipo = CAPAS[capa]
    destino = ruta_capa(capa, carpeta)
    if destino.exists() and not forzar:
        return destino
    campos = ["cod_masa", campo_nombre, "est_global", "shape"]
    if tipo == "superficial":
        campos[2:2] = ["categoria", "est_eco_desc", "est_qu_desc"]
    params = {
        "service": "WFS", "version": "2.0.0", "request": "GetFeature", "typeNames": nombre_wfs,
        "outputFormat": "application/json", "srsName": "urn:ogc:def:crs:OGC:1.3:CRS84",
        "propertyName": ",".join(campos),
    }
    respuesta = pedir(URL_WFS, params=params, timeout=TIMEOUT_SEGUNDOS, etiqueta=f"{FUENTE} ({capa})")
    try:
        datos = respuesta.json()
    except ValueError as error:
        raise ErrorFuente(f"{FUENTE} ({capa}): la respuesta no es JSON") from error
    if not datos.get("features"):
        raise ErrorFuente(f"{FUENTE} ({capa}): la capa llegó vacía")
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_name(destino.name + ".part")
    with gzip.open(temporal, "wb") as fichero:
        fichero.write(respuesta.content)
    temporal.replace(destino)
    registrar(FUENTE, f"Estado global de las masas de agua: {capa} ({len(datos['features'])} masas)",
              respuesta.url, destino, destino.stat().st_size / 1024)
    return destino


def descargar_todo(carpeta: Path = CARPETA, forzar: bool = False) -> dict[str, Path]:
    """Descarga las tres capas (ríos, lagos y costeras, y subterráneas)."""
    return {capa: descargar(capa, carpeta, forzar) for capa in CAPAS}


def clasificar_estado(estado: Any) -> str:
    """«bueno», «peor» o «sin_datos» a partir del campo ``est_global`` del MITECO."""
    texto = str(estado or "").strip().lower()
    if not texto or texto.startswith("sin datos"):
        return "sin_datos"
    return "bueno" if texto.startswith("bueno") else "peor"


def _leer_capa(ruta: Path) -> list[dict[str, Any]]:
    with gzip.open(ruta, "rb") as fichero:
        return json.loads(fichero.read().decode("utf-8"))["features"]


def estado_por_provincia(carpeta: Path = CARPETA, poligonos: Path | None = None) -> pd.DataFrame:
    """Recuento y porcentaje de masas de agua en buen estado por provincia (índice: código INE).

    Columnas: ``masas_superficiales`` y ``masas_subterraneas`` (masas que se cruzan con la provincia, con dato de
    estado), las que están en buen estado, su porcentaje (0-100) y ``masas_sin_datos_estado`` (masas de la provincia
    sin evaluar, que no entran en el porcentaje). Si faltan las capas o los polígonos, la tabla sale vacía.
    """
    from shapely import STRtree
    from shapely.geometry import shape
    from shapely.prepared import prep

    poligonos = poligonos or RUTA_POLIGONOS
    rutas = {capa: ruta_capa(capa, carpeta) for capa in CAPAS}
    if not poligonos.exists() or not all(r.exists() for r in rutas.values()):
        return pd.DataFrame(columns=list(COLUMNAS)).rename_axis("codigo_provincia")

    tipos, estados, geometrias, vistas = [], [], [], set()
    for capa, ruta in rutas.items():
        tipo = CAPAS[capa][2]
        for f in _leer_capa(ruta):
            codigo = f["properties"].get("cod_masa")
            if not f.get("geometry") or (tipo, codigo) in vistas:
                continue
            vistas.add((tipo, codigo))
            tipos.append(tipo)
            estados.append(clasificar_estado(f["properties"].get("est_global")))
            geometrias.append(shape(f["geometry"]))
    arbol = STRtree(geometrias)

    filas = {}
    for f in json.loads(poligonos.read_text(encoding="utf-8"))["features"]:
        provincia = shape(f["geometry"])
        preparada = prep(provincia)
        cuenta = {(t, e): 0 for t in ("superficial", "subterranea") for e in ("bueno", "peor", "sin_datos")}
        for i in arbol.query(provincia):
            if preparada.intersects(geometrias[i]):
                cuenta[(tipos[i], estados[i])] += 1
        fila: dict[str, Any] = {}
        for tipo, plural in (("superficial", "superficiales"), ("subterranea", "subterraneas")):
            evaluadas = cuenta[(tipo, "bueno")] + cuenta[(tipo, "peor")]
            fila[f"masas_{plural}"] = evaluadas
            fila[f"masas_{plural}_buen_estado"] = cuenta[(tipo, "bueno")]
            fila[f"pct_masas_{plural}_buen_estado"] = 100 * cuenta[(tipo, "bueno")] / evaluadas if evaluadas else None
        fila["masas_sin_datos_estado"] = cuenta[("superficial", "sin_datos")] + cuenta[("subterranea", "sin_datos")]
        filas[str(f["properties"]["codigo_provincia"])] = fila
    return pd.DataFrame.from_dict(filas, orient="index")[list(COLUMNAS)].rename_axis("codigo_provincia")


if __name__ == "__main__":
    for capa, ruta in descargar_todo().items():
        print(f"OK: {capa} -> {ruta}")
    print(estado_por_provincia().head())
