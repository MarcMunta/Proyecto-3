"""Indicadores territoriales por provincia calculados con datos oficiales ya descargados (capa Bronze y Silver).

Cubre variables del enunciado que faltaban en el panel:

- E2 densidad de población (hab/km²): población del INE ÷ superficie (suma de los municipios de Eurostat GISCO LAU 2024).
- E3 evolución demográfica: variación de la población en 1 y en 10 años (INE).
- E4 envejecimiento: % de población de 65 años o más y edad media (INE, Atlas de Distribución de Renta de los Hogares,
  tabla 30832), media de los municipios ponderada por su población.
- E10 subestaciones cercanas: distancia desde la capital a la subestación de 220/400 kV y de 400 kV más cercanas
  (OpenStreetMap, misma consulta Overpass que `cpd.fuentes.subestaciones`).
- E20 temperatura máxima: la máxima diaria más alta de la serie diaria de NASA POWER (2015 en adelante). No es el récord
  histórico de una estación: es la de la celda de NASA POWER en la capital, que suaviza los extremos.

Nada se imputa: si falta un dato, la columna queda vacía. Uso: `python -m cpd.fuentes.indicadores_provincia`.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from cpd.config import RUTA_RAIZ, RUTA_RAW
from cpd.fuentes.masas_agua import estado_por_provincia
from cpd.fuentes.peeringdb import distancia_km
from cpd.fuentes.territorio import _numero_ine, leer_superficie_gisco

CARPETA_TABLAS: Path = RUTA_RAIZ / "data" / "curated" / "tablas"
RUTA_GISCO: Path = RUTA_RAW / "municipios" / "gisco_lau_2024_atributos.csv"
RUTA_ADRH: Path = RUTA_RAW / "demografia" / "ine_adrh_demograficos_30832.csv"
RUTAS_OVERPASS: tuple[Path, ...] = (
    RUTA_RAW / "api" / "overpass" / "peninsula_baleares.json",
    RUTA_RAW / "api" / "overpass" / "canarias.json",
)
RUTA_POLIGONOS: Path = RUTA_RAW / "api" / "provincias" / "poligonos_provincias.geojson"
# Provincias sin conexión terrestre con el resto: Illes Balears, Las Palmas, Santa Cruz de Tenerife, Ceuta y Melilla.
AISLADAS: frozenset[str] = frozenset({"07", "35", "38", "51", "52"})
INDICADOR_65 = "Porcentaje de población de 65 y más años"
INDICADOR_EDAD = "Edad media de la población"
INDICADOR_POBLACION = "Población"


def superficie_provincias(ruta_gisco: Path = RUTA_GISCO) -> pd.Series:
    """Superficie de cada provincia (km²): suma de sus municipios en GISCO LAU 2024 (código INE de 5 dígitos)."""
    municipios = leer_superficie_gisco(ruta_gisco)
    return municipios.groupby(municipios["codigo_municipio"].str[:2])["superficie_km2"].sum().rename("superficie_km2")


def evolucion_poblacion(poblacion: pd.DataFrame) -> pd.DataFrame:
    """Población del último año y su variación en 1 y en 10 años (%), por provincia.

    Args:
        poblacion: tabla `poblacion` (codigo_provincia, anio, poblacion). Un 0 es un año sin dato (el INE no publicó el
            padrón de 1997), no una población nula.

    Returns:
        poblacion, anio_poblacion, variacion_poblacion_1_anio_pct, variacion_poblacion_10_anios_pct.
    """
    serie = poblacion[poblacion["poblacion"] > 0].pivot_table(index="anio", columns="codigo_provincia", values="poblacion")
    ultimo = int(serie.index.max())
    filas = pd.DataFrame({"poblacion": serie.loc[ultimo], "anio_poblacion": ultimo})

    def variacion(anios: int) -> pd.Series | float:
        base = ultimo - anios
        return 100 * (serie.loc[ultimo] / serie.loc[base] - 1) if base in serie.index else float("nan")

    filas["variacion_poblacion_1_anio_pct"] = variacion(1)
    filas["variacion_poblacion_10_anios_pct"] = variacion(10)
    return filas


def envejecimiento(ruta_adrh: Path = RUTA_ADRH) -> pd.DataFrame:
    """% de población de 65 años o más y edad media por provincia (INE ADRH), ponderados por la población municipal.

    Returns:
        pct_65_mas, edad_media y anio_demografia (último año), y cambio_pct_65_mas_pp (puntos frente al primer año).
    """
    crudo = pd.read_csv(ruta_adrh, sep=";", dtype=str, encoding="utf-8", encoding_errors="replace")
    municipal = crudo[crudo["Distritos"].isna() & crudo["Secciones"].isna()].copy()
    municipal["codigo_municipio"] = municipal["Municipios"].str.extract(r"^(\d{5})\s", expand=False)
    municipal["valor"] = _numero_ine(municipal["Total"])
    municipal["anio"] = pd.to_numeric(municipal["Periodo"], errors="coerce")
    tabla = municipal.dropna(subset=["codigo_municipio", "anio"]).pivot_table(
        index=["codigo_municipio", "anio"], columns="Indicadores demográficos", values="valor", aggfunc="first")
    tabla = tabla.dropna(subset=[INDICADOR_POBLACION]).reset_index()
    tabla["codigo_provincia"] = tabla["codigo_municipio"].str[:2]

    def ponderada(columna: str, anio: int) -> pd.Series:
        t = tabla[(tabla["anio"] == anio)].dropna(subset=[columna])
        peso = t[INDICADOR_POBLACION]
        return (t[columna] * peso).groupby(t["codigo_provincia"]).sum() / peso.groupby(t["codigo_provincia"]).sum()

    ultimo, primero = int(tabla["anio"].max()), int(tabla["anio"].min())
    salida = pd.DataFrame({
        "pct_65_mas": ponderada(INDICADOR_65, ultimo),
        "edad_media": ponderada(INDICADOR_EDAD, ultimo),
    })
    salida["cambio_pct_65_mas_pp"] = salida["pct_65_mas"] - ponderada(INDICADOR_65, primero)
    salida["anio_demografia"] = ultimo
    salida["anio_demografia_base"] = primero
    return salida


def _subestaciones(rutas: tuple[Path, ...] = RUTAS_OVERPASS, poligonos: Path | None = None) -> pd.DataFrame:
    """Subestaciones de 220/400 kV de OpenStreetMap **en España**, con su provincia, su punto (nodo o centro de la vía)
    y si tienen 400 kV. La consulta Overpass usa una caja que también cubre Portugal, Francia y el norte de Marruecos:
    lo que cae fuera de los polígonos provinciales (GISCO) se descarta."""
    from shapely.geometry import Point, shape
    from shapely.prepared import prep

    poligonos = poligonos or RUTA_POLIGONOS
    formas = [(f["properties"]["codigo_provincia"], prep(shape(f["geometry"])))
              for f in json.loads(poligonos.read_text(encoding="utf-8"))["features"]] if poligonos.exists() else []
    filas = []
    for ruta in rutas:
        if not ruta.exists():
            continue
        for e in json.loads(ruta.read_text(encoding="utf-8")).get("elements", []):
            punto = e if "lat" in e else e.get("center")
            if not punto:
                continue
            lat, lon = float(punto["lat"]), float(punto["lon"])
            provincia = next((c for c, f in formas if f.contains(Point(lon, lat))), None)
            if provincia is None:
                continue
            voltajes = str(e.get("tags", {}).get("voltage", "")).split(";")
            filas.append({"provincia": provincia, "lat": lat, "lon": lon, "kv400": "400000" in voltajes})
    return pd.DataFrame(filas, columns=["provincia", "lat", "lon", "kv400"])


def distancia_subestaciones(provincias: pd.DataFrame, rutas: tuple[Path, ...] = RUTAS_OVERPASS,
                             poligonos: Path | None = None) -> pd.DataFrame:
    """Distancia en línea recta (km) desde la capital a la subestación de 220/400 kV y a la de 400 kV más cercanas.

    Solo subestaciones en España. Las provincias insulares, Ceuta y Melilla solo cuentan las suyas (no hay conexión
    terrestre); si no tienen ninguna, la distancia queda vacía.

    Args:
        provincias: tabla `provincias` (codigo_provincia, lat_punto, lon_punto: capital de provincia).
    """
    todas = _subestaciones(rutas, poligonos)
    filas = {}
    for p in provincias.itertuples():
        sub = todas[todas["provincia"] == p.codigo_provincia] if p.codigo_provincia in AISLADAS else todas
        d = [distancia_km(p.lat_punto, p.lon_punto, s.lat, s.lon) for s in sub.itertuples()]
        d400 = [x for x, s in zip(d, sub.itertuples()) if s.kv400]
        filas[p.codigo_provincia] = {
            "dist_subestacion_220_400_km": round(min(d), 1) if d else None,
            "dist_subestacion_400_km": round(min(d400), 1) if d400 else None,
        }
    return pd.DataFrame.from_dict(filas, orient="index")


def temperatura_maxima(clima_diario: pd.DataFrame) -> pd.DataFrame:
    """Máxima diaria más alta de la serie de NASA POWER por provincia, con su fecha y el periodo de la serie."""
    datos = clima_diario.dropna(subset=["tmax_c"]).assign(fecha=lambda d: pd.to_datetime(d["fecha"]))
    indice = datos.groupby("codigo_provincia")["tmax_c"].idxmax()
    maximos = datos.loc[indice].set_index("codigo_provincia")
    return pd.DataFrame({
        "tmax_diaria_max_c": maximos["tmax_c"].round(1),
        "fecha_tmax_max": maximos["fecha"].dt.strftime("%Y-%m-%d"),
        "tmax_desde": datos["fecha"].min().strftime("%Y-%m-%d"),
        "tmax_hasta": datos["fecha"].max().strftime("%Y-%m-%d"),
    })


RUTA_CATASTRO: Path = RUTA_RAW / "catastro"


def catastro_suelo(carpeta: Path = RUTA_CATASTRO, anio: int | None = None) -> pd.DataFrame:
    """Suelo e inmuebles industriales por provincia (E34, E35) con la estadística catastral por municipio.

    Fuente: Dirección General del Catastro, «Estadísticas catastrales · Datos municipios» (ficheros URBANAaaaa.xls y
    PARCELASaaaa.xls, datos a 31 de diciembre del año anterior). No incluye País Vasco ni Navarra (catastro foral): esas
    provincias quedan vacías. El valor catastral no se publica si hay menos de 3 inmuebles; la media se calcula solo con
    los municipios que lo publican.

    Returns:
        inmuebles_industriales (nº de bienes de uso industrial), valor_catastral_medio_industrial_eur (€ por inmueble),
        solares_urbanos (parcelas urbanas sin edificar), solares_1_ha_o_mas (de más de 1 ha), solares_01_a_1_ha
        (0,1-1 ha), superficie_solares_ha y anio_catastro. Vacío si no están los ficheros.
    """
    import warnings

    def leer(prefijo: str) -> pd.DataFrame | None:
        rutas = sorted(carpeta.glob(f"{prefijo}*.xls"))
        if anio is not None:
            rutas = [r for r in rutas if r.stem == f"{prefijo}{anio}"]
        if not rutas:
            return None
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            tabla = pd.read_excel(rutas[-1], dtype={"COD_INE_PROV": str})
        tabla["codigo_provincia"] = tabla["COD_INE_PROV"].astype(str).str.zfill(2)
        return tabla

    urbana, parcelas = leer("URBANA"), leer("PARCELAS")
    salida = pd.DataFrame()
    if urbana is not None:
        g = urbana.groupby("codigo_provincia")
        con_valor = urbana.dropna(subset=["V_CAT_INDUSTRIAL"]).groupby("codigo_provincia")
        salida["inmuebles_industriales"] = g["UU_INDUSTRIAL"].sum()
        salida["valor_catastral_medio_industrial_eur"] = con_valor["V_CAT_INDUSTRIAL"].sum() / con_valor["UU_INDUSTRIAL"].sum()
        salida["anio_catastro"] = int(urbana["AREF"].max())
    if parcelas is not None:
        g = parcelas.groupby("codigo_provincia")
        salida = salida.join(pd.DataFrame({
            "solares_urbanos": g["SOLAR_URB"].sum(),
            "solares_1_ha_o_mas": g["SOLARREST"].sum(),
            "solares_01_a_1_ha": g["SOLAR10000"].sum(),
            "superficie_solares_ha": g["SUP_SOLAR"].sum() / 10_000,
        }), how="outer")
    return salida


def tabla_indicadores(tablas: dict[str, pd.DataFrame] | None = None) -> pd.DataFrame:
    """Una fila por provincia con densidad, evolución demográfica, envejecimiento, subestación más cercana y máxima.

    Args:
        tablas: tablas curadas ya cargadas (`provincias`, `poblacion`, `clima_diario`); si faltan, se leen de
            `data/curated/tablas`.
    """
    tablas = dict(tablas or {})
    for nombre in ("provincias", "poblacion", "clima_diario"):
        if nombre not in tablas:
            tablas[nombre] = pd.read_parquet(CARPETA_TABLAS / f"{nombre}.parquet")
    provincias = tablas["provincias"].astype({"codigo_provincia": str})
    poblacion = tablas["poblacion"].astype({"codigo_provincia": str})
    clima = tablas["clima_diario"].astype({"codigo_provincia": str})
    base = provincias.set_index("codigo_provincia")[[]]
    base = base.join(superficie_provincias()).join(evolucion_poblacion(poblacion))
    base["densidad_hab_km2"] = base["poblacion"] / base["superficie_km2"]
    base = base.join(envejecimiento()).join(distancia_subestaciones(provincias)).join(temperatura_maxima(clima))
    base = base.join(catastro_suelo()).join(estado_por_provincia())
    return base.reset_index().rename(columns={"index": "codigo_provincia"})


def escribir(carpeta: Path = CARPETA_TABLAS) -> Path:
    """Escribe `indicadores_provincia.csv` y `.parquet` en la carpeta de tablas curadas."""
    tabla = tabla_indicadores()
    tabla.to_csv(carpeta / "indicadores_provincia.csv", index=False)
    tabla.to_parquet(carpeta / "indicadores_provincia.parquet", index=False)
    return carpeta / "indicadores_provincia.csv"


if __name__ == "__main__":
    print(f"OK: indicadores por provincia -> {escribir()}")
