"""Nudos de la red de transporte de REE asignados a su provincia.

El CSV de capacidad de acceso de REE solo trae el nombre del nudo, el código de subestación y la comunidad
autónoma. Para pasar de comunidad a provincia se cruza con dos fuentes abiertas, siempre dentro de la misma
comunidad (no se cruza nunca con otra):

1. **Comunidad uniprovincial** (Madrid, Murcia, Navarra, La Rioja, Asturias, Cantabria, Baleares, Ceuta, Melilla):
   la provincia es la de la comunidad.
2. **OpenStreetMap**: subestaciones de 220/400 kV con coordenadas (ya en la capa Bronze, ``api/overpass``). Nombre
   del nudo = nombre de la subestación (exacto, contenido como palabra o muy parecido, ``difflib`` ≥ 0,85) → provincia
   del punto.
3. **INE**: nombre del nudo = nombre de un municipio de la comunidad (o el municipio aparece como palabra en el
   nombre del nudo y es único) → provincia del municipio.
4. **Código de subestación**: los nudos con el mismo código (p. ej. ``GUADAME 220`` y ``GUADAME 400``) van a la
   provincia que ya tenga asignada alguno de ellos.

Lo que no se puede asignar queda **sin provincia** (no se adivina): en el mapa esas provincias usan el valor de su
comunidad. Cada nudo guarda el método con que se asignó, para poder auditarlo.
"""

from __future__ import annotations

import difflib
import json
import re
import unicodedata
from pathlib import Path

import pandas as pd

from cpd.fuentes import provincias, territorio

PALABRAS_VACIAS: frozenset[str] = frozenset({
    "subestacion", "subestacin", "subestaco", "subestacao", "subestacio", "set", "se", "st", "str", "de", "del", "la",
    "el", "los", "las", "electrica", "elctrica", "eltrica", "kv", "poste", "lectrique", "sub", "estacion",
    "transformadora", "central", "b", "gc", "i", "ii", "iii", "iv",
})
UMBRAL_PARECIDO: float = 0.85
LONGITUD_MIN_MUNICIPIO: int = 5   # nombres de municipio más cortos dan coincidencias falsas al buscarlos como palabra


def clave_nombre(texto: object) -> str:
    """Nombre normalizado para comparar: sin tildes, en minúsculas, sin paréntesis, números ni palabras vacías."""
    if not isinstance(texto, str):
        return ""
    sin_parentesis = re.sub(r"\([^)]*\)", " ", texto)
    ascii_ = unicodedata.normalize("NFKD", sin_parentesis).encode("ascii", "ignore").decode("ascii").lower()
    palabras = [p for p in re.split(r"[^a-z0-9]+", ascii_)
                if p and not any(c.isdigit() for c in p) and p not in PALABRAS_VACIAS]
    return " ".join(palabras)


def subestaciones_osm(carpeta_overpass: Path, poligonos: dict) -> pd.DataFrame:
    """Subestaciones de OSM con nombre: clave del nombre, provincia y comunidad (según su punto)."""
    filas = []
    for ruta in sorted(carpeta_overpass.glob("*.json")):
        for elemento in json.loads(ruta.read_text(encoding="utf-8")).get("elements", []):
            nombre = (elemento.get("tags") or {}).get("name")
            lat = elemento.get("lat", (elemento.get("center") or {}).get("lat"))
            lon = elemento.get("lon", (elemento.get("center") or {}).get("lon"))
            if not nombre or lat is None or lon is None:
                continue
            codigo = provincias.provincia_de_punto(lat, lon, poligonos)
            if codigo:
                filas.append((clave_nombre(nombre), codigo, provincias.codigo_ccaa_de_provincia(codigo)))
    return pd.DataFrame(filas, columns=["clave", "codigo_provincia", "codigo_ccaa"])


def _unica(serie: pd.Series) -> str | None:
    """El único valor de la serie, o None si está vacía o hay más de uno (ambigua)."""
    valores = serie.dropna().unique()
    return str(valores[0]) if len(valores) == 1 else None


def _buscar(clave: str, osm_ccaa: pd.DataFrame, mun_ccaa: pd.DataFrame) -> tuple[str | None, str | None]:
    """Provincia y método del primer criterio que da una provincia única (orden de más a menos fiable)."""
    if not clave:
        return None, None
    palabra = rf"\b{re.escape(clave)}\b"
    criterios = (
        ("osm_exacto", lambda: _unica(osm_ccaa.loc[osm_ccaa["clave"] == clave, "codigo_provincia"])),
        ("municipio_exacto", lambda: _unica(mun_ccaa.loc[mun_ccaa["clave"] == clave, "codigo_provincia"])),
        ("osm_contiene", lambda: _unica(osm_ccaa.loc[osm_ccaa["clave"].str.contains(palabra, regex=True),
                                                     "codigo_provincia"])),
        ("osm_parecido", lambda: _parecido(clave, osm_ccaa)),
        ("municipio_en_nombre", lambda: _unica(mun_ccaa.loc[
            mun_ccaa["clave"].str.len().ge(LONGITUD_MIN_MUNICIPIO)
            & mun_ccaa["clave"].map(lambda k: bool(k) and re.search(rf"\b{re.escape(k)}\b", clave) is not None),
            "codigo_provincia"])),
    )
    for metodo, criterio in criterios:
        codigo = criterio()
        if codigo:
            return codigo, metodo
    return None, None


def _parecido(clave: str, osm_ccaa: pd.DataFrame) -> str | None:
    """Provincia de la subestación de OSM con el nombre más parecido (≥ UMBRAL_PARECIDO), si es única."""
    parecidos = difflib.get_close_matches(clave, list(osm_ccaa["clave"].unique()), n=1, cutoff=UMBRAL_PARECIDO)
    return _unica(osm_ccaa.loc[osm_ccaa["clave"] == parecidos[0], "codigo_provincia"]) if parecidos else None


def asignar_provincia(nudos: pd.DataFrame, osm: pd.DataFrame, municipios: pd.DataFrame) -> pd.DataFrame:
    """Añade ``codigo_provincia`` y ``metodo_provincia`` a cada nudo de REE (``nudo_ree``, ``codigo_ccaa``,
    ``codigo_subestacion_ree``). Sin coincidencia única dentro de la comunidad, la provincia queda vacía.

    Args:
        nudos: nudos de REE (``territorio.leer_nudos_ree_por_ccaa``).
        osm: subestaciones de OSM (``subestaciones_osm``).
        municipios: diccionario del INE (``territorio.leer_diccionario_municipios``).
    """
    municipios = municipios.assign(clave=municipios["nombre_municipio"].map(clave_nombre))
    provincias_ccaa = municipios.groupby("codigo_ccaa")["codigo_provincia"].unique()
    codigos, metodos = [], []
    for nudo, ccaa in zip(nudos["nudo_ree"], nudos["codigo_ccaa"].astype(str).str.zfill(2)):
        propias = provincias_ccaa.get(ccaa, [])
        if len(propias) == 1:
            codigo, metodo = str(propias[0]), "comunidad_uniprovincial"
        else:
            codigo, metodo = _buscar(clave_nombre(nudo), osm[osm["codigo_ccaa"] == ccaa],
                                     municipios[municipios["codigo_ccaa"] == ccaa])
        codigos.append(codigo)
        metodos.append(metodo)
    salida = nudos.assign(codigo_provincia=codigos, metodo_provincia=metodos)
    # Mismo código de subestación → misma provincia (solo si los ya asignados no se contradicen).
    por_codigo = (salida.dropna(subset=["codigo_provincia"])
                  .groupby("codigo_subestacion_ree")["codigo_provincia"].agg(_unica).dropna())
    faltan = salida["codigo_provincia"].isna() & salida["codigo_subestacion_ree"].isin(por_codigo.index)
    salida.loc[faltan, "codigo_provincia"] = salida.loc[faltan, "codigo_subestacion_ree"].map(por_codigo)
    salida.loc[faltan, "metodo_provincia"] = "misma_subestacion"
    return salida


def nudos_con_provincia(ruta_csv_ree: Path, raw: Path) -> pd.DataFrame:
    """Lee el CSV de REE y asigna provincia a cada nudo con OSM y el diccionario del INE de la capa Bronze."""
    nudos = territorio.leer_nudos_ree_por_ccaa(ruta_csv_ree)
    osm = subestaciones_osm(raw / "api" / "overpass", provincias.cargar_poligonos())
    municipios = territorio.leer_diccionario_municipios(raw / "municipios" / "ine_diccionario_municipios_2026.xlsx")
    return asignar_provincia(nudos, osm, municipios)


def capacidad_por_provincia(nudos: pd.DataFrame) -> pd.DataFrame:
    """Por provincia: nº de nudos, nudo con más capacidad libre para demanda y capacidad otorgada y pendiente (MW).

    Solo con los nudos asignados a la provincia; los no asignados no se reparten.
    """
    asignados = nudos.dropna(subset=["codigo_provincia"])
    return (asignados.groupby("codigo_provincia")
            .agg(nudos=("nudo_ree", "size"),
                 max_libre_mw=("capacidad_demanda_rdt_disponible_mw", lambda s: float(s.max(skipna=True) or 0)),
                 otorgada_mw=("capacidad_demanda_rdt_otorgada_mw", lambda s: float(s.sum(skipna=True))),
                 pendiente_mw=("capacidad_demanda_rdt_pendiente_mw", lambda s: float(s.sum(skipna=True))))
            .reset_index())
