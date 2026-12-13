"""Datos estáticos por provincia para el análisis exploratorio (`cpd.modelos.eda`): una fila por provincia.

Es una foto **transversal**: si la provincia tiene hoy algún centro de datos registrado en PeeringDB (`n_centros_datos`)
y cómo es, con el último año completo de cada fuente. Hasta el 12/12/2026 también alimentaba el modelo `prob_cpd`, que se
quitó (docs/analisis/seleccion_modelos.md): con 52 filas solo aprendía la población.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Provincias insulares o fuera de la península (sistemas eléctricos aislados): Baleares, Las Palmas, Santa Cruz de
# Tenerife, Ceuta y Melilla.
CODIGOS_EXTRAPENINSULARES: frozenset[str] = frozenset({"07", "35", "38", "51", "52"})

FEATURES_PROVINCIA: tuple[str, ...] = (
    "log_poblacion",
    "renta_persona_eur",
    "paro_por_1000_hab",
    "tmedia_anual_c",
    "pct_horas_free_cooling",
    "estres_hidrico_wri_0_1",
    "subestaciones_220_400kv",
    "pct_superficie_natura2000",
    "capacidad_acceso_ccaa_mw",
    "terremotos_m3_por_anio",
    "extrapeninsular",
)


def _ultimo_anio_completo(panel: pd.DataFrame, columna: str) -> int:
    """Último año en el que todas las provincias con la columna tienen dato en algún mes."""
    con_dato = panel.dropna(subset=[columna])
    cobertura = con_dato.groupby(con_dato["mes"].dt.year)["codigo_provincia"].nunique()
    maximo = cobertura.max()
    return int(cobertura[cobertura >= maximo * 0.95].index.max())


def features_estaticas_provincia(panel: pd.DataFrame) -> pd.DataFrame:
    """Una fila por provincia con su descripción y si tiene algún CPD.

    Args:
        panel: panel provincia × mes (`data/curated/panel_provincia_mes`).

    Returns:
        DataFrame indexado por `codigo_provincia` con `provincia`, `ccaa`, las columnas de `FEATURES_PROVINCIA`,
        `n_centros_datos` (nº) y `tiene_cpd` (0/1). Los valores ausentes quedan en NaN (R-9).
    """
    datos = panel.copy()
    datos["mes"] = pd.to_datetime(datos["mes"])
    datos["codigo_provincia"] = datos["codigo_provincia"].astype(str).str.zfill(2)
    anio = datos["mes"].dt.year
    clave = "codigo_provincia"

    base = datos.sort_values("mes").groupby(clave).last()[["provincia", "ccaa", "n_centros_datos"]]

    # Población (habitantes) del último año con dato → log, muy asimétrica (C4 p.25).
    anio_pob = _ultimo_anio_completo(datos, "poblacion")
    poblacion = datos[anio == anio_pob].groupby(clave)["poblacion"].mean()
    # Renta neta media por persona (€/año) del último año publicado por el INE.
    anio_renta = _ultimo_anio_completo(datos, "renta_neta_media_persona_eur")
    renta = datos[anio == anio_renta].groupby(clave)["renta_neta_media_persona_eur"].mean()
    # Paro por 1.000 habitantes: media de los 12 últimos meses con dato.
    paro = datos.dropna(subset=["paro_por_1000_hab"]).groupby(clave).apply(
        lambda g: g.sort_values("mes")["paro_por_1000_hab"].tail(12).mean(), include_groups=False
    )
    # Clima: medias de los años completos 2016-2025 (10 años).
    clima = datos[(anio >= 2016) & (anio <= 2025)].groupby(clave)[["tmedia_mes_c", "pct_horas_free_cooling"]].mean()
    # Sismicidad: terremotos de magnitud ≥ 3 al año (el dato del panel es anual y se repite cada mes).
    por_anio = datos.assign(anio=anio).drop_duplicates([clave, "anio"])
    terremotos = por_anio[por_anio["anio"] <= 2025].groupby(clave)["n_terremotos_m3_plus"].mean()
    estatico = datos.sort_values("mes").groupby(clave).last()[
        ["estres_hidrico_wri_0_1", "subestaciones_220_400kv", "pct_superficie_natura2000", "capacidad_demanda_rdt_disponible_mw"]
    ]

    tabla = base.join(
        pd.DataFrame(
            {
                "log_poblacion": np.log(poblacion),
                "renta_persona_eur": renta,
                "paro_por_1000_hab": paro,
                "tmedia_anual_c": clima["tmedia_mes_c"],
                "pct_horas_free_cooling": clima["pct_horas_free_cooling"],
                "terremotos_m3_por_anio": terremotos,
            }
        )
    ).join(estatico)
    tabla = tabla.rename(columns={"capacidad_demanda_rdt_disponible_mw": "capacidad_acceso_ccaa_mw"})
    tabla["extrapeninsular"] = tabla.index.isin(CODIGOS_EXTRAPENINSULARES).astype(float)
    tabla["tiene_cpd"] = (tabla["n_centros_datos"] > 0).astype(int)
    tabla.attrs["anios_referencia"] = {"poblacion": anio_pob, "renta": anio_renta, "clima": "2016-2025"}
    return tabla[["provincia", "ccaa", *FEATURES_PROVINCIA, "n_centros_datos", "tiene_cpd"]].sort_index()
