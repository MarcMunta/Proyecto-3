"""Features por municipio europeo para aprender en qué municipios aparecen los centros de datos.

Granularidad: una fila por municipio (LAU 2024 de Eurostat GISCO) y año de corte. La etiqueta es el número de centros de
datos que se dan de alta en PeeringDB en el municipio el año siguiente. Es el paso de 52 provincias
(`cpd.features.provincia`) a decenas de miles de municipios.

Solo se usan variables que existen igual en todos los países, para poder entrenar con Europa y examinar en España:
población, superficie, densidad, población alrededor, distancia a las grandes ciudades y los CPD que ya había.

Limitaciones (se dicen también en la ficha del modelo):
- La población de fuera de España es la de 2024: no hay una serie municipal europea abierta en el proyecto.
- GISCO no trae la población de Francia, Islandia, Albania ni Serbia, y no incluye Reino Unido: quedan fuera (R-1, no se
  estima). En los municipios de la frontera francesa, la población alrededor sale por debajo de la real.
- La fecha de PeeringDB es la de alta en el registro, no la de apertura.

Fuga (R-8): las variables de CPD se calculan en cada año de corte solo con los que ya estaban dados de alta ese año
(`Historia.estado`), y la etiqueta es siempre posterior. No se usan los IXP: PeeringDB no da su fecha de apertura.
"""

from __future__ import annotations

import io
import zipfile
from dataclasses import dataclass
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd
import shapefile
from shapely import STRtree, points
from shapely.geometry import shape
from shapely.geometry.base import BaseGeometry
from sklearn.neighbors import BallTree

from cpd.features.demanda import DefinicionFeature
from cpd.fuentes.provincias import RUTA_ZIP_GISCO

RADIO_TIERRA_KM: float = 6371.0
RADIOS_KM: tuple[int, ...] = (10, 25, 50)
GRAN_CIUDAD_HABITANTES: int = 500_000
DISTANCIA_MAXIMA_COSTA_GRADOS: float = 0.05  # ~5 km: CPD del puerto que cae fuera del polígono simplificado
LOTE: int = 4000

FEATURES_MUNICIPIO: tuple[str, ...] = (
    "log_poblacion",
    "log_superficie",
    "log_densidad",
    "log_poblacion_10km",
    "log_poblacion_25km",
    "log_poblacion_50km",
    "log_dist_gran_ciudad_km",
    "log_dist_mayor_municipio_km",
    "log_poblacion_relativa_pais",
)

# Lo que ya había al final del año de corte. Es el «estado» del mercado que ve el modelo, sin nada posterior.
FEATURES_CPD: tuple[str, ...] = (
    "log_dist_cpd_km",
    "log_n_cpd_25km",
    "log_n_cpd_50km",
    "log_cpd_pais_por_millon",
    "log_n_propio",
    "log_n_recientes",
)
FEATURES_MODELO: tuple[str, ...] = FEATURES_MUNICIPIO + FEATURES_CPD
RADIOS_CPD_KM: tuple[int, ...] = (25, 50)
ANIOS_RECIENTES: int = 3
CORTES_PADRON: tuple[int, ...] = (2019, 2025)  # examen (2020-2026) y clasificación de hoy

# CPD españoles de PeeringDB sin coordenadas: se asignan por la localidad que declara el propio registro.
MUNICIPIO_POR_CIUDAD: dict[tuple[str, str], str] = {
    ("ES", "Barcelona"): "ES_08019",
    ("ES", "Hereña"): "ES_01046",  # concejo de Ribera Alta (Álava)
    ("ES", "Arganda del Rey"): "ES_28014",
}


def diccionario_features_municipio() -> list[DefinicionFeature]:
    """Definición de cada feature (R-3)."""
    fuente = "Eurostat GISCO LAU 2024; en España, padrón del INE (29005)"
    bajo = "Bajo: en España es el dato del año del corte; en el resto de Europa, el de 2024"
    nulo = "Ninguno: la superficie no depende de los CPD"
    return [
        DefinicionFeature("log_poblacion", "ln(1 + habitantes del municipio)", "año del corte", fuente, bajo),
        DefinicionFeature("log_superficie", "ln(superficie en km²)", "—", "Eurostat GISCO LAU 2024", nulo),
        DefinicionFeature("log_densidad", "ln(1 + habitantes / km²)", "año del corte", fuente, bajo),
        *(
            DefinicionFeature(f"log_poblacion_{r}km", f"ln(1 + habitantes de los municipios con su punto interior a menos de {r} km)", "año del corte", fuente, bajo)
            for r in RADIOS_KM
        ),
        DefinicionFeature("log_dist_gran_ciudad_km", "ln(1 + km al municipio de más de 500.000 habitantes más cercano)", "año del corte", fuente, bajo),
        DefinicionFeature("log_dist_mayor_municipio_km", "ln(1 + km al municipio más poblado de su país)", "año del corte", fuente, bajo),
        DefinicionFeature("log_poblacion_relativa_pais", "ln(1 + habitantes) − ln(1 + mediana de los municipios de su país)", "año del corte", fuente, bajo),
        *_definiciones_cpd(),
        DefinicionFeature("frecuencia_pais", "municipios del país / municipios de Europa (frequency encoding del país)", "—", "Eurostat GISCO LAU 2024",
                          "Ninguno: no usa la etiqueta. Solo la usa el candidato `poisson_frecuencia_pais`"),
    ]


def _definiciones_cpd() -> list[DefinicionFeature]:
    """Definición de `FEATURES_CPD`: se calculan con los CPD dados de alta hasta el año de corte."""
    fuente, ventana = "PeeringDB (instalaciones de Europa, año de alta)", "hasta el año del corte"
    sin_fuga = "Controlado: solo cuentan los CPD dados de alta hasta el corte; la etiqueta es del año siguiente"
    return [
        DefinicionFeature("log_dist_cpd_km", "ln(1 + km al CPD más cercano)", ventana, fuente, sin_fuga),
        *(
            DefinicionFeature(f"log_n_cpd_{r}km", f"ln(1 + nº de CPD a menos de {r} km)", ventana, fuente, sin_fuga)
            for r in RADIOS_CPD_KM
        ),
        DefinicionFeature("log_cpd_pais_por_millon", "ln(1 + CPD del país por millón de habitantes): target encoding del país, solo con el pasado", ventana, fuente, sin_fuga),
        DefinicionFeature("log_n_propio", "ln(1 + nº de CPD del propio municipio)", ventana, fuente, sin_fuga),
        DefinicionFeature("log_n_recientes", f"ln(1 + nº de CPD del municipio dados de alta en los últimos {ANIOS_RECIENTES} años)", ventana, fuente, sin_fuga),
    ]


def leer_municipios_gisco(ruta_zip: Path = RUTA_ZIP_GISCO) -> tuple[pd.DataFrame, list[BaseGeometry]]:
    """Municipios de Europa con su punto interior y su geometría.

    Returns:
        Tabla (`codigo` GISCO_ID, `pais` ISO-2, `nombre`, `poblacion` en habitantes o NaN, `superficie_km2`, `lat`, `lon`)
        y la lista de polígonos WGS84 en el mismo orden.
    """
    filas, geometrias = [], []
    with zipfile.ZipFile(ruta_zip) as zf:
        base = next(n[:-4] for n in zf.namelist() if n.endswith(".shp"))
        lector = shapefile.Reader(shp=io.BytesIO(zf.read(base + ".shp")), dbf=io.BytesIO(zf.read(base + ".dbf")), encoding="utf-8")
        for registro, forma in zip(lector.iterRecords(), lector.iterShapes()):
            geometria = shape(forma.__geo_interface__)
            punto = geometria.representative_point()
            filas.append((registro["GISCO_ID"], registro["CNTR_CODE"], registro["LAU_NAME"], registro["POP_2024"], registro["AREA_KM2"], punto.y, punto.x))
            geometrias.append(geometria)
    tabla = pd.DataFrame(filas, columns=["codigo", "pais", "nombre", "poblacion", "superficie_km2", "lat", "lon"])
    tabla["pais"] = tabla["pais"].replace({"EL": "GR"})  # Eurostat usa EL para Grecia; PeeringDB, el ISO GR
    # GISCO escribe 0 (o −9999) donde no tiene población: es un dato ausente, no un municipio vacío (R-1).
    tabla["poblacion"] = pd.to_numeric(tabla["poblacion"], errors="coerce").where(lambda p: p > 0)
    tabla["superficie_km2"] = pd.to_numeric(tabla["superficie_km2"], errors="coerce").where(lambda s: s > 0)
    return tabla, geometrias


def asignar_cpd(municipios: pd.DataFrame, geometrias: list[BaseGeometry], cpd: pd.DataFrame) -> pd.DataFrame:
    """Añade a cada centro de datos el `codigo` de su municipio.

    Por coordenadas dentro del polígono; si cae en el mar, el municipio más cercano a menos de ~5 km; sin coordenadas,
    `MUNICIPIO_POR_CIUDAD`. Lo que no se puede asignar queda vacío (no se adivina, R-1).
    """
    salida = cpd.reset_index(drop=True).copy()
    codigos = municipios["codigo"].to_numpy()
    asignado = np.full(len(salida), None, dtype=object)
    con_punto = np.flatnonzero(salida["lat"].notna() & salida["lon"].notna())
    if len(con_punto):
        arbol = STRtree(geometrias)
        puntos = points(salida.loc[con_punto, "lon"].to_numpy(dtype=float), salida.loc[con_punto, "lat"].to_numpy(dtype=float))
        dentro = {int(i): int(j) for i, j in zip(*arbol.query(puntos, predicate="within"))}
        fuera = [i for i in range(len(puntos)) if i not in dentro]
        if fuera:
            cerca = arbol.query_nearest(puntos[fuera], max_distance=DISTANCIA_MAXIMA_COSTA_GRADOS, all_matches=False)
            dentro.update({fuera[int(i)]: int(j) for i, j in zip(*cerca)})
        for i, j in dentro.items():
            asignado[con_punto[i]] = codigos[j]
    conocidos = set(codigos)
    for i in np.flatnonzero(salida["lat"].isna() | salida["lon"].isna()):
        codigo = MUNICIPIO_POR_CIUDAD.get((salida.at[i, "pais"], salida.at[i, "ciudad"]))
        asignado[i] = codigo if codigo in conocidos else None
    salida["codigo"] = asignado
    return salida


def _radianes(tabla: pd.DataFrame) -> np.ndarray:
    return np.radians(tabla[["lat", "lon"]].to_numpy(dtype=float))


def _distancia_km(origen: np.ndarray, destino: np.ndarray) -> np.ndarray:
    """Distancia (km) de cada origen al destino más cercano (coordenadas en radianes)."""
    return BallTree(destino, metric="haversine").query(origen, k=1)[0][:, 0] * RADIO_TIERRA_KM


def construir_features(municipios: pd.DataFrame) -> pd.DataFrame:
    """Calcula `FEATURES_MUNICIPIO` para los municipios con población y superficie.

    Args:
        municipios: salida de `leer_municipios_gisco`, con la población de España ya completada.

    Returns:
        Una fila por municipio con dato, en el mismo orden, con las columnas de entrada y las features.
    """
    t = municipios.dropna(subset=["poblacion", "superficie_km2"]).reset_index(drop=True).copy()
    poblacion = t["poblacion"].to_numpy(dtype=float)
    coordenadas = _radianes(t)
    t["log_poblacion"] = np.log1p(poblacion)
    t["log_superficie"] = np.log(t["superficie_km2"].astype(float))
    t["log_densidad"] = np.log1p(poblacion / t["superficie_km2"].astype(float))
    arbol = BallTree(coordenadas, metric="haversine")
    for radio in RADIOS_KM:
        suma = np.empty(len(t))
        for inicio in range(0, len(t), LOTE):  # por lotes: los vecinos de toda Europa no caben a la vez en memoria
            vecinos = arbol.query_radius(coordenadas[inicio:inicio + LOTE], radio / RADIO_TIERRA_KM)
            suma[inicio:inicio + LOTE] = [poblacion[v].sum() for v in vecinos]
        t[f"log_poblacion_{radio}km"] = np.log1p(suma)
    grandes = coordenadas[poblacion > GRAN_CIUDAD_HABITANTES]
    if not len(grandes):
        grandes = coordenadas[[int(poblacion.argmax())]]
    t["log_dist_gran_ciudad_km"] = np.log1p(_distancia_km(coordenadas, grandes))
    t["log_dist_mayor_municipio_km"] = 0.0
    for filas in t.groupby("pais").indices.values():
        mayor = filas[poblacion[filas].argmax()]
        t.loc[filas, "log_dist_mayor_municipio_km"] = np.log1p(_distancia_km(coordenadas[filas], coordenadas[[mayor]]))
    t["log_poblacion_relativa_pais"] = t["log_poblacion"] - np.log1p(t.groupby("pais")["poblacion"].transform("median"))
    return t


def poblacion_espana(ruta_padron: Path, anio: int) -> pd.Series:
    """Habitantes por municipio español (índice `ES_` + código INE) en el año del padrón."""
    from cpd.fuentes.territorio import leer_padron_municipal

    padron = leer_padron_municipal(ruta_padron, anio=anio).dropna(subset=["poblacion_habitantes"])
    return pd.Series(padron["poblacion_habitantes"].to_numpy(dtype=float), index="ES_" + padron["codigo_municipio"].astype(str))


def poblacion_del_corte(municipios: pd.DataFrame, anio: int) -> pd.Series:
    """Habitantes de cada municipio en un corte: en España, los del padrón de ese año; en el resto, los de GISCO 2024."""
    return municipios[f"poblacion_padron_{anio}"].where(municipios["pais"].eq("ES"), municipios["poblacion_gisco_2024"])


def tabla_municipios_europa(ruta_zip: Path = RUTA_ZIP_GISCO, ruta_padron: Path | None = None) -> tuple[pd.DataFrame, list[BaseGeometry]]:
    """Tabla Silver `municipios_europa` (y sus geometrías): un municipio por fila con su población y su punto interior.

    La población de GISCO (2024) y la del padrón (solo España, un año por columna) van separadas para que se vea de
    dónde sale cada una.
    """
    municipios, geometrias = leer_municipios_gisco(ruta_zip)
    municipios = municipios.rename(columns={"poblacion": "poblacion_gisco_2024"})
    for anio in CORTES_PADRON:
        serie = poblacion_espana(ruta_padron, anio) if ruta_padron else pd.Series(dtype=float)
        municipios[f"poblacion_padron_{anio}"] = municipios["codigo"].map(serie).astype(float)
    return municipios, geometrias


@dataclass(frozen=True)
class Historia:
    """Municipios de un corte de población con la historia de sus altas de CPD, para rehacer lo que se sabía cada año.

    Attributes:
        tabla: salida de `construir_features` (una fila por municipio con dato).
        cpd: instalaciones de PeeringDB con `pais`, `lat`, `lon`, `anio_alta` y el `codigo` de su municipio (o None).
    """

    tabla: pd.DataFrame
    cpd: pd.DataFrame

    @cached_property
    def _altas(self) -> pd.DataFrame:
        """Nº de altas por municipio (filas, en el orden de `tabla`) y año (columnas)."""
        conteo = self.cpd.dropna(subset=["codigo"]).groupby(["codigo", "anio_alta"]).size().unstack(fill_value=0)
        return conteo.reindex(self.tabla["codigo"]).fillna(0)

    @cached_property
    def _coordenadas(self) -> np.ndarray:
        return _radianes(self.tabla)

    def altas(self, desde: int | None, hasta: int) -> np.ndarray:
        """Nº de CPD dados de alta en cada municipio entre dos años, los dos incluidos (`desde` None = desde siempre)."""
        anios = [a for a in self._altas.columns if (desde is None or a >= desde) and a <= hasta]
        return self._altas[anios].sum(axis=1).to_numpy(dtype=float)

    def estado(self, anio: int) -> pd.DataFrame:
        """`FEATURES_MODELO` de cada municipio al final de `anio`, solo con los CPD dados de alta hasta ese año."""
        t = self.tabla[["codigo", "pais", "nombre", "poblacion", *FEATURES_MUNICIPIO]].copy()
        existentes = self.cpd[self.cpd["anio_alta"] <= anio]
        con_punto = existentes.dropna(subset=["lat", "lon"])
        if con_punto.empty:
            raise ValueError(f"No hay ningún CPD con coordenadas dado de alta hasta {anio}")
        arbol = BallTree(_radianes(con_punto), metric="haversine")
        t["log_dist_cpd_km"] = np.log1p(arbol.query(self._coordenadas, k=1)[0][:, 0] * RADIO_TIERRA_KM)
        for radio in RADIOS_CPD_KM:
            t[f"log_n_cpd_{radio}km"] = np.log1p(arbol.query_radius(self._coordenadas, radio / RADIO_TIERRA_KM, count_only=True))
        habitantes = self.tabla.groupby("pais")["poblacion"].sum()
        por_pais = t["pais"].map(existentes.groupby("pais").size()).fillna(0)
        t["log_cpd_pais_por_millon"] = np.log1p(por_pais / t["pais"].map(habitantes) * 1e6)
        t["frecuencia_pais"] = t["pais"].map(t["pais"].value_counts(normalize=True))
        t["n_propio"] = self.altas(None, anio)
        t["log_n_propio"] = np.log1p(t["n_propio"])
        t["log_n_recientes"] = np.log1p(self.altas(anio - ANIOS_RECIENTES + 1, anio))
        t["origen"] = anio
        return t

    def panel(self, primero: int, ultimo: int) -> pd.DataFrame:
        """Estados de los años `primero`…`ultimo` con la etiqueta `y` = nº de CPD dados de alta el año siguiente."""
        return pd.concat([self.estado(a).assign(y=self.altas(a + 1, a + 1)) for a in range(primero, ultimo + 1)], ignore_index=True)


def historia(municipios: pd.DataFrame, cpd: pd.DataFrame, corte: int) -> Historia:
    """`Historia` con la población del corte (año del padrón en España), a partir de las dos tablas Silver."""
    tabla = construir_features(municipios.assign(poblacion=poblacion_del_corte(municipios, corte)))
    return Historia(tabla, cpd)
