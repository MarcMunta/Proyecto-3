"""Vida del CPD por fases (obra, arranque y operación) y qué separa a las provincias en cada año.

Pregunta: ¿qué importa en cada momento de la vida del CPD? La mano de obra pesa en la obra y casi nada después; la
temperatura (PUE → factura de la luz) pesa desde que el CPD funciona. Este módulo lo mide con el propio modelo:

Calendario (config/settings.yaml → `fases_cpd`; supuestos a calibrar salvo la dieta, que viene de un convenio):
- **Obra** (`obra_anios`): se paga la inversión según `reparto_inversion` y, el primer año, el suelo (precio medio del
  suelo urbano de la provincia × superficie; cota alta, porque el industrial suele ser más barato). Los obreros de cada
  año (pico × `obreros_por_anio`) que no cubren los parados de construcción e industria de la provincia vienen de fuera
  y cobran la dieta completa (`dieta_desplazado_eur_dia` × 365 días).
- **Arranque**: los primeros años de operación la ocupación sube según `arranque_ocupacion`; el alquiler, la energía
  y el agua escalan con ella, y el personal, el mantenimiento y los impuestos se pagan enteros.
- **Operación**: el flujo de caja anual del simulador (`cpd.scoring`).

Significancia en el tiempo: para cada año, regresión lineal múltiple entre provincias del flujo de caja de ese año
sobre todos los factores a la vez, y para cada uno su aporte único (R² que se pierde al quitarlo) con su contraste F.
Así no se cuela como «significativo» un factor que solo va junto a otro. Si el flujo de un año no cambia entre
provincias, ese año no separa a nadie. Es el modelo hablando de sí mismo, no una medida de la realidad:
sirve para ver cuándo pesa cada cosa.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

from cpd.modelos import significancia

DIAS_ANIO = 365


@dataclass(frozen=True)
class Fases:
    """Calendario de la vida del CPD (ver el docstring del módulo)."""

    obra_anios: int
    reparto_inversion: tuple[float, ...]
    obreros_por_anio: tuple[float, ...]
    dieta_desplazado_eur_dia: float
    arranque_ocupacion: tuple[float, ...]


def leer_fases(settings: dict[str, Any]) -> Fases | None:
    """Lee `fases_cpd` de la configuración y comprueba que el reparto de la inversión suma 1. None si no está."""
    bloque = settings.get("fases_cpd")
    if not bloque:
        return None
    fases = Fases(
        obra_anios=int(bloque["obra_anios"]),
        reparto_inversion=tuple(float(x) for x in bloque["reparto_inversion"]),
        obreros_por_anio=tuple(float(x) for x in bloque["obreros_por_anio"]),
        dieta_desplazado_eur_dia=float(bloque["dieta_desplazado_eur_dia"]),
        arranque_ocupacion=tuple(float(x) for x in bloque.get("arranque_ocupacion", ())),
    )
    if len(fases.reparto_inversion) != fases.obra_anios or len(fases.obreros_por_anio) != fases.obra_anios:
        raise ValueError("fases_cpd: reparto_inversion y obreros_por_anio deben tener un valor por año de obra")
    if not np.isclose(sum(fases.reparto_inversion), 1.0):
        raise ValueError("fases_cpd: reparto_inversion debe sumar 1")
    return fases


def calendario(fases: Fases, vida_util_anos: int) -> list[dict[str, Any]]:
    """Años de la vida del CPD: obra, arranque y operación, con su etiqueta («Obra 1», «Año 3»…) y su año t (0 = inicio)."""
    anios = [{"t": k, "fase": "obra", "etiqueta": f"Obra {k + 1}"} for k in range(fases.obra_anios)]
    for j in range(vida_util_anos):
        fase = "arranque" if j < len(fases.arranque_ocupacion) else "operacion"
        anios.append({"t": fases.obra_anios + j, "fase": fase, "etiqueta": f"Año {j + 1}"})
    return anios


def obreros_desplazados(obreros_pico: float, disponibles: float | None, fases: Fases) -> list[float]:
    """Obreros de cada año de obra que la provincia no cubre con sus parados de construcción e industria."""
    if disponibles is None or not np.isfinite(disponibles):
        return [0.0] * fases.obra_anios
    return [max(0.0, obreros_pico * f - disponibles) for f in fases.obreros_por_anio]


def flujos_provincia(
    finanzas: dict[str, float],
    fases: Fases,
    inversion_eur: float,
    coste_suelo_eur: float,
    obreros_pico: float,
    disponibles: float | None,
    ocupacion_final: float,
    vida_util_anos: int,
    escala_energia: list[float] | None = None,
) -> list[float]:
    """Flujo de caja (€) de cada año de la vida del CPD en una provincia, en el orden de `calendario`.

    Args:
        finanzas: del simulador, en régimen (€/año): `ingresos_alquiler_eur`, `ingresos_energia_eur`,
            `opex_energia_eur`, `opex_agua_eur`, `opex_personal_eur`, `opex_mantenimiento_eur`, `opex_impuestos_eur`.
        fases: calendario (`leer_fases`).
        inversion_eur: CAPEX del CPD (€), sin el suelo.
        coste_suelo_eur: compra del suelo (€), el primer año de obra.
        obreros_pico: obreros en el pico de la obra (personas).
        disponibles: parados de construcción e industria de la provincia (personas); None = sin dato.
        ocupacion_final: ocupación en régimen (fracción); la del arranque se escala sobre ella.
        vida_util_anos: años de operación.
        escala_energia: por año de operación, PUE previsto ÷ PUE del simulador (el clima cambia la factura de la luz y
            la parte que se repercute al cliente); None = el PUE del simulador todos los años.

    Returns:
        Una cifra por año: negativa en la obra, creciente en el arranque y, en la operación, la del simulador corregida
        por el PUE previsto de cada año.
    """
    desplazados = obreros_desplazados(obreros_pico, disponibles, fases)
    flujos = [
        -inversion_eur * reparto - (coste_suelo_eur if k == 0 else 0.0) - desplazados[k] * fases.dieta_desplazado_eur_dia * DIAS_ANIO
        for k, reparto in enumerate(fases.reparto_inversion)
    ]
    energia_neta = finanzas["ingresos_energia_eur"] - finanzas["opex_energia_eur"]  # lo que no se repercute (negativo)
    fijo = finanzas["opex_personal_eur"] + finanzas["opex_mantenimiento_eur"] + finanzas["opex_impuestos_eur"]
    for j in range(vida_util_anos):
        escala = fases.arranque_ocupacion[j] / ocupacion_final if j < len(fases.arranque_ocupacion) else 1.0
        pue = escala_energia[j] if escala_energia and j < len(escala_energia) else 1.0
        variable = finanzas["ingresos_alquiler_eur"] + energia_neta * pue - finanzas["opex_agua_eur"]
        flujos.append(escala * variable - fijo)
    return flujos


def van_fases(flujos: list[float], tasa: float) -> float:
    """VAN (€) del calendario por fases: Σ flujo_t / (1 + tasa)^t, con t = 0 el primer año de obra."""
    return float(sum(f / (1 + tasa) ** t for t, f in enumerate(flujos)))


def payback_fases(flujos: list[float]) -> float | None:
    """Años desde el inicio de la obra hasta que el flujo acumulado (sin descontar) vuelve a 0, con interpolación."""
    acumulado = 0.0
    for t, f in enumerate(flujos):
        anterior = acumulado
        acumulado += f
        if t > 0 and anterior < 0 <= acumulado and f > 0:
            return float(t - 1 + (-anterior) / f)  # t − 1 años enteros y la parte del año t que falta
    return None


def _rss(x: np.ndarray, y: np.ndarray) -> float:
    """Suma de cuadrados de los residuos del ajuste por mínimos cuadrados de `y` sobre las columnas de `x`."""
    coef, *_ = np.linalg.lstsq(x, y, rcond=None)
    residuo = y - x @ coef
    return float(residuo @ residuo)


def aporte_unico(x: pd.DataFrame, y: pd.Series) -> dict[str, Any] | None:
    """Regresión lineal múltiple de `y` sobre todas las columnas de `x` y aporte único de cada una.

    Los factores van juntos entre provincias (las grandes tienen más parados, suelo más caro…): una regresión de uno en
    uno daría por «significativo» un factor que solo se parece a otro. El aporte único de un factor es el R² que se
    pierde al quitarlo del modelo; su p-valor, el del contraste F de los dos modelos anidados (1 y n − k − 1 grados de
    libertad). Con ajuste exacto (el flujo es una función lineal de los factores) el aporte cuenta si es mayor que 0.

    Un factor que ese año vale lo mismo en todas las provincias (p. ej., los obreros que faltan cuando ya no hay obra)
    no puede separarlas: sale como None.

    Returns:
        `n`, `r2` (de todos juntos) y `factores` → {`r2_unico`, `r2_simple` (R² del factor solo), `p_valor`,
        `significativo`} o None; None entero con menos filas completas que factores + 2 o si `y` no varía.
    """
    datos = pd.concat([x, y.rename("_y")], axis=1).dropna()
    columnas = [c for c in x.columns if np.ptp(datos[c].to_numpy(dtype=float)) > 0] if len(datos) else []
    n, k = len(datos), len(columnas)
    if n < k + 2 or not columnas:
        return None
    yv = datos["_y"].to_numpy(dtype=float)
    tss = float(((yv - yv.mean()) ** 2).sum())
    if tss <= 0:
        return None
    diseno = np.column_stack([np.ones(n), datos[columnas].to_numpy(dtype=float)])
    rss = _rss(diseno, yv)
    exacto = rss <= 1e-10 * tss
    salida: dict[str, Any] = {c: None for c in x.columns}
    for j, factor in enumerate(columnas):
        rss_sin = _rss(np.delete(diseno, j + 1, axis=1), yv)
        unico = max(0.0, (rss_sin - rss) / tss)
        if exacto:
            p = 0.0 if unico > 1e-9 else 1.0
        else:
            f = (rss_sin - rss) / (rss / (n - k - 1))
            p = float(stats.f.sf(f, 1, n - k - 1))
        simple = float(np.corrcoef(datos[factor].to_numpy(dtype=float), yv)[0, 1] ** 2)
        salida[factor] = {"r2_unico": round(unico, 4), "r2_simple": round(simple, 4), "p_valor": round(p, 4),
                          "significativo": bool(p < significancia.ALFA)}
    return {"n": n, "r2": round(1 - rss / tss, 4), "factores": salida}


def importancia_por_anio(flujos: pd.DataFrame, factores: pd.DataFrame, por_anio: dict[str, pd.DataFrame] | None = None) -> dict[str, Any]:
    """Para cada año, qué factores separan a las provincias en el flujo de caja de ese año (`aporte_unico`).

    Args:
        flujos: provincias × años (columnas en el orden de `calendario`), en €.
        factores: provincias × factores fijos (dato de cada provincia).
        por_anio: factores que cambian cada año (provincias × años, mismas columnas que `flujos`), p. ej. los obreros
            que faltan: en la obra varían entre provincias; en la operación valen 0 en todas.

    Returns:
        `r2` (lista por año: lo que explican los factores juntos, o None) y `factores` → lista por año con
        `r2_unico`, `p_valor` y `significativo`, o None si ese año el flujo no cambia entre provincias (menos de 1 €).
    """
    por_anio = por_anio or {}
    nombres = [*por_anio, *factores.columns]
    r2: list[float | None] = []
    por_factor: dict[str, list[dict[str, Any] | None]] = {f: [] for f in nombres}
    for anio in flujos.columns:
        y = flujos[anio]
        x = factores.reindex(flujos.index).copy()
        for nombre, tabla in por_anio.items():
            x[nombre] = tabla[anio].reindex(flujos.index)
        res = None if np.ptp(y.dropna().to_numpy()) < 1.0 else aporte_unico(x[nombres], y)
        r2.append(None if res is None else res["r2"])
        for f in nombres:
            por_factor[f].append(None if res is None else res["factores"][f])
    return {"r2": r2, "factores": por_factor}
