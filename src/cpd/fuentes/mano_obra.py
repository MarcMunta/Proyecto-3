"""Mano de obra por provincia: dónde hay trabajadores para construir y operar un CPD.

Fuentes (capa Bronze, sin red):
- SEPE · paro registrado por municipio y **sector** (`data/raw/api/sepe/Paro_por_municipios_<año>_csv.csv`):
  media de los últimos 12 meses publicados del paro en construcción, industria y servicios. Es la reserva de
  trabajadores disponibles para la obra (construcción, montaje eléctrico e industrial) y para la operación.
- INE · Censo 2021 y años siguientes, nivel de estudios por municipio (tablas 66620 y 66623): población de 15 años o
  más y, de ella, con **educación superior**, del último año. Es la reserva de perfiles técnicos para operar.

El SEPE publica «<5» cuando el dato es menor que 5 (secreto estadístico): se cuenta como 0, así que la cifra es una
cota inferior.

Uso:
    from cpd.fuentes import mano_obra
    tabla = mano_obra.tabla_mano_obra()
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd

from cpd.config import RUTA_RAW
from cpd.fuentes.http import RUTA_API
from cpd.fuentes.sepe import leer_csv_sepe

CARPETA_SEPE: Path = RUTA_API / "sepe"
RUTAS_CENSO: tuple[Path, ...] = (
    RUTA_RAW / "demografia" / "ine_censo2021_estudios_mun500mas_66620.csv",
    RUTA_RAW / "demografia" / "ine_censo2021_estudios_mun50a500_66623.csv",
)
SECTORES: dict[str, str] = {
    "Paro Construcción": "paro_construccion",
    "Paro Industria": "paro_industria",
    "Paro Servicios": "paro_servicios",
}
MESES: int = 12


def _entero(serie: pd.Series) -> pd.Series:
    """Texto del SEPE o del INE a número: «<5» → 0 (cota inferior), puntos de miles fuera."""
    limpio = serie.astype(str).str.strip().str.replace(".", "", regex=False).replace({"<5": "0", "": None, "..": None})
    return pd.to_numeric(limpio, errors="coerce")


def paro_por_sector(carpeta: Path = CARPETA_SEPE, meses: int = MESES) -> pd.DataFrame:
    """Paro registrado medio por provincia y sector en los últimos `meses` meses publicados.

    Returns:
        DataFrame: codigo_provincia, paro_construccion, paro_industria, paro_servicios (personas, media mensual),
        paro_desde, paro_hasta (AAAA-MM).
    """
    ficheros = sorted(carpeta.glob("Paro_por_municipios_*_csv.csv"),
                      key=lambda p: int(re.search(r"(\d{4})", p.name).group(1)))
    partes: list[pd.DataFrame] = []
    for ruta in reversed(ficheros):  # del año más reciente hacia atrás, hasta cubrir los meses pedidos
        tabla = leer_csv_sepe(ruta.read_bytes())
        if not set(SECTORES).issubset(tabla.columns):
            continue
        datos = pd.DataFrame({
            "codigo_provincia": tabla["Codigo Provincia"].str.strip().str.zfill(2),
            "mes": tabla["Código mes"].str.strip(),
            **{nuevo: _entero(tabla[viejo]) for viejo, nuevo in SECTORES.items()},
        })
        partes.append(datos)
        if pd.concat(partes)["mes"].nunique() >= meses:
            break
    if not partes:
        return pd.DataFrame(columns=["codigo_provincia", *SECTORES.values(), "paro_desde", "paro_hasta"])
    todo = pd.concat(partes, ignore_index=True)
    ultimos = sorted(todo["mes"].unique())[-meses:]
    todo = todo[todo["mes"].isin(ultimos)]
    mensual = todo.groupby(["codigo_provincia", "mes"])[list(SECTORES.values())].sum().reset_index()
    medio = mensual.groupby("codigo_provincia")[list(SECTORES.values())].mean().round(0).reset_index()
    medio["paro_desde"] = f"{ultimos[0][:4]}-{ultimos[0][4:]}"
    medio["paro_hasta"] = f"{ultimos[-1][:4]}-{ultimos[-1][4:]}"
    return medio


def estudios_superiores(rutas: tuple[Path, ...] = RUTAS_CENSO) -> pd.DataFrame:
    """Población de 15 años o más y, de ella, con educación superior, por provincia (último año del INE).

    Returns:
        DataFrame: codigo_provincia, poblacion_15_mas, estudios_superiores_15_mas (personas),
        pct_estudios_superiores_15_mas (%), anio_estudios.
    """
    partes: list[pd.DataFrame] = []
    for ruta in rutas:
        if not ruta.exists():
            continue
        tabla = pd.read_csv(ruta, sep=";", dtype=str, encoding="utf-8-sig", keep_default_na=False)
        municipio, sexo, nivel = tabla.columns[0], "Sexo", "Nivel de estudios"
        filtro = tabla[sexo].str.strip() == "Total"
        if "Edad" in tabla.columns:  # la tabla de municipios grandes trae tramos de edad: solo el total de 15+
            filtro &= tabla["Edad"].str.strip().str.startswith("15 y m")
        tabla = tabla[filtro]
        partes.append(pd.DataFrame({
            "codigo_provincia": tabla[municipio].str.strip().str[:2],
            "anio": pd.to_numeric(tabla["Periodo"], errors="coerce"),
            "nivel": tabla[nivel].str.strip(),
            "personas": _entero(tabla["Total"]),
        }))
    if not partes:
        return pd.DataFrame(columns=["codigo_provincia", "poblacion_15_mas", "estudios_superiores_15_mas",
                                     "pct_estudios_superiores_15_mas", "anio_estudios"])
    datos = pd.concat(partes, ignore_index=True)
    anio = int(datos["anio"].max())
    datos = datos[datos["anio"] == anio]
    total = datos[datos["nivel"] == "Total"].groupby("codigo_provincia")["personas"].sum()
    superior = datos[datos["nivel"].str.lower() == "educación superior"].groupby("codigo_provincia")["personas"].sum()
    salida = pd.DataFrame({"poblacion_15_mas": total, "estudios_superiores_15_mas": superior}).reset_index()
    salida["pct_estudios_superiores_15_mas"] = (100 * salida["estudios_superiores_15_mas"]
                                                / salida["poblacion_15_mas"]).round(1)
    salida["anio_estudios"] = anio
    return salida


def tabla_mano_obra(carpeta_sepe: Path = CARPETA_SEPE, rutas_censo: tuple[Path, ...] = RUTAS_CENSO) -> pd.DataFrame:
    """Tabla por provincia con el paro por sector y los estudios superiores (una fila por provincia)."""
    paro = paro_por_sector(carpeta_sepe)
    estudios = estudios_superiores(rutas_censo)
    tabla = paro.merge(estudios, on="codigo_provincia", how="outer")
    return tabla.sort_values("codigo_provincia", ignore_index=True)
