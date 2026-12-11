"""Significancia estadística de cada modelo y regresión lineal de la rentabilidad.

Responde a dos preguntas por modelo:

1. **¿Acierta más que una referencia ingenua por algo más que azar?**
   - Series temporales: contraste de Diebold-Mariano con la corrección de Harvey, Leybourne y Newbold (HLN, 1997) sobre
     el error absoluto de cada origen del backtesting de validación. Las previsiones de orígenes seguidos se solapan
     (12 meses desde cada mes), así que la varianza es HAC (Newey-West, núcleo de Bartlett, h − 1 rezagos).
     H0: el modelo y la referencia aciertan igual; H1 (unilateral): el modelo yerra menos.
   - Clasificadores: contraste de Mann-Whitney sobre las probabilidades fuera de muestra, que equivale a contrastar
     ROC-AUC = 0,5 (el azar). H1 (unilateral): AUC > 0,5.
2. **¿Cuánto mueve la rentabilidad?** Regresión lineal por mínimos cuadrados del VAN de las provincias (€) sobre la
   salida del modelo en cada provincia: pendiente, R², p-valor de la pendiente (t de Student, n − 2 grados de libertad)
   e intervalo de confianza al 95 %. Es una asociación entre provincias, no un efecto causal.

Nivel de significación: 5 %. Petición del equipo; los contrastes concretos (Diebold-Mariano, HAC, Mann-Whitney) son
recomendación (no viene de clase).

Salida: `data/curated/modelos/significancia_modelos.json`, una entrada por modelo («familia/serie»), que cada etapa de
`python -m cpd.modelos` actualiza y que `cpd.modelos.fichas` pega a la ficha de cada modelo.
"""

from __future__ import annotations

import json
import math
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats

ALFA = 0.05
NOMBRE_FICHERO = "significancia_modelos.json"
# Referencia ingenua de cada familia, por orden de preferencia: la primera que esté entre los candidatos.
REFERENCIAS: tuple[str, ...] = ("estacional", "naive", "sin_cambio", "climatologia", "mayoritaria")


def referencia_de(modelos: Iterable[str], elegido: str | None) -> str | None:
    """Primera referencia ingenua de `REFERENCIAS` que esté entre los candidatos y no sea el elegido."""
    disponibles = set(modelos)
    return next((r for r in REFERENCIAS if r in disponibles and r != elegido), None)


def _varianza_hac(d: np.ndarray, rezagos: int) -> float:
    """Varianza de largo plazo de `d` (Newey-West con núcleo de Bartlett): γ0 + 2 Σ (1 − k/(L+1)) γk."""
    d = d - d.mean()
    n = len(d)
    varianza = float(d @ d) / n
    for k in range(1, min(rezagos, n - 1) + 1):
        varianza += 2 * (1 - k / (rezagos + 1)) * float(d[k:] @ d[:-k]) / n
    return varianza


def diebold_mariano(perdida_modelo: Iterable[float], perdida_referencia: Iterable[float], horizonte: int) -> dict[str, Any] | None:
    """Contraste de Diebold-Mariano (con corrección HLN) de que el modelo yerra menos que la referencia.

    Args:
        perdida_modelo: pérdida del modelo en cada origen (p. ej., error absoluto de sus previsiones).
        perdida_referencia: pérdida de la referencia en los mismos orígenes.
        horizonte: horizonte máximo de previsión, en pasos de origen (12 meses, 10 años…); fija los rezagos HAC.

    Returns:
        `estadistico` (DM corregido), `p_valor` (unilateral, t de Student con n − 1 grados de libertad), `n` (orígenes)
        y `diferencia_media` (referencia − modelo; positiva = el modelo yerra menos). None si hay menos de 3 orígenes,
        si las pérdidas son idénticas o si no hay más orígenes que pasos de horizonte (la corrección HLN no existe).
    """
    m = np.asarray(list(perdida_modelo), dtype=float)
    r = np.asarray(list(perdida_referencia), dtype=float)
    validos = np.isfinite(m) & np.isfinite(r)
    d = (r - m)[validos]
    n = len(d)
    if n < 3 or n <= horizonte:  # con menos orígenes que pasos de horizonte, ni la HAC ni la corrección HLN valen
        return None
    varianza = _varianza_hac(d, horizonte - 1)
    if not varianza > 0:
        return None
    correccion = (n + 1 - 2 * horizonte + horizonte * (horizonte - 1) / n) / n
    if correccion <= 0:
        return None
    estadistico = float(d.mean() / math.sqrt(varianza / n) * math.sqrt(correccion))
    return {
        "estadistico": estadistico,
        "p_valor": float(stats.t.sf(estadistico, df=n - 1)),
        "n": n,
        "diferencia_media": float(d.mean()),
    }


def contraste_backtesting(
    predicciones: pd.DataFrame,
    elegido: str,
    horizonte: int = 12,
    referencia: str | None = None,
    particion: str = "validacion",
    columna_origen: str = "origen",
) -> dict[str, Any] | None:
    """Diebold-Mariano del modelo elegido frente a la referencia ingenua, con el backtesting de validación.

    La pérdida de cada origen es la suma del error absoluto de todas sus previsiones (todas las series y horizontes),
    la misma base que el acierto 100 − WAPE. Solo cuentan las filas (serie, fecha, origen) que tienen los dos modelos.

    Args:
        predicciones: filas con `modelo`, `particion` (opcional), el origen, `prevision` y `real`.
        elegido: modelo publicado.
        horizonte: horizonte máximo, en pasos de origen.
        referencia: modelo de referencia; por defecto, el primero de `REFERENCIAS` que haya.
        particion: partición que se contrasta (la de validación tiene muchos orígenes; la de prueba, uno).
        columna_origen: columna con el origen de cada previsión.

    Returns:
        Diccionario para la ficha (prueba, referencia, n, estadístico, p-valor, mejora del error en %, significativo) o
        None si no se puede contrastar.
    """
    pred = predicciones
    if "particion" in pred.columns:
        pred = pred[pred["particion"] == particion]
    referencia = referencia or referencia_de(pred["modelo"].unique(), elegido)
    if referencia is None or elegido not in set(pred["modelo"]):
        return None
    claves = [c for c in ("serie", "provincia", "mes", "anio", columna_origen, "horizonte_meses", "horizonte_anios") if c in pred.columns]
    pares = (
        pred[pred["modelo"].isin([elegido, referencia])]
        .assign(error=lambda t: (t["real"] - t["prevision"]).abs())
        .pivot_table(index=claves, columns="modelo", values="error", aggfunc="first")
        .dropna(subset=[elegido, referencia])
    )
    if pares.empty:
        return None
    por_origen = pares.groupby(level=columna_origen)[[elegido, referencia]].sum()
    dm = diebold_mariano(por_origen[elegido], por_origen[referencia], horizonte)
    if dm is None:
        return None
    error_modelo, error_referencia = float(pares[elegido].sum()), float(pares[referencia].sum())
    return {
        "prueba": "Diebold-Mariano (HLN)",
        "referencia": referencia,
        "particion": particion,
        "n": dm["n"],
        "horizonte": horizonte,
        "estadistico": round(dm["estadistico"], 3),
        "p_valor": round(dm["p_valor"], 4),
        "mejora_pct": round(100 * (1 - error_modelo / error_referencia), 1) if error_referencia else None,
        "significativo": bool(dm["p_valor"] < ALFA),
    }


def contraste_clasificador(real: Iterable[int], probabilidad: Iterable[float], referencia: str = "azar (AUC 0,5)") -> dict[str, Any] | None:
    """Mann-Whitney de que las probabilidades de los positivos son mayores que las de los negativos (AUC > 0,5).

    Returns:
        Diccionario para la ficha con el AUC como estadístico, o None si falta alguna de las dos clases.
    """
    y = np.asarray(list(real), dtype=int)
    p = np.asarray(list(probabilidad), dtype=float)
    validos = np.isfinite(p)
    y, p = y[validos], p[validos]
    positivos, negativos = p[y == 1], p[y == 0]
    if not len(positivos) or not len(negativos):
        return None
    resultado = stats.mannwhitneyu(positivos, negativos, alternative="greater")
    auc = float(resultado.statistic) / (len(positivos) * len(negativos))
    return {
        "prueba": "Mann-Whitney (AUC > 0,5)",
        "referencia": referencia,
        "particion": "fuera de muestra",
        "n": int(len(y)),
        "positivos": int(len(positivos)),
        "estadistico": round(auc, 3),
        "p_valor": round(float(resultado.pvalue), 4),
        "mejora_pct": None,
        "significativo": bool(resultado.pvalue < ALFA),
    }


def regresion_lineal(x: Iterable[float], y: Iterable[float]) -> dict[str, Any] | None:
    """Regresión lineal por MCO de `y` sobre `x`: y = ordenada + pendiente × x.

    Returns:
        `n`, `pendiente`, `ordenada`, `r2`, `p_valor` (pendiente ≠ 0, bilateral, t con n − 2 gl), `ic95` de la pendiente
        y `significativo`. None con menos de 3 puntos o si `x` no varía (por ejemplo, un dato nacional igual en todas).
    """
    xs = np.asarray(list(x), dtype=float)
    ys = np.asarray(list(y), dtype=float)
    validos = np.isfinite(xs) & np.isfinite(ys)
    xs, ys = xs[validos], ys[validos]
    n = len(xs)
    if n < 3 or np.ptp(xs) == 0:
        return None
    ajuste = stats.linregress(xs, ys)
    margen = float(stats.t.ppf(1 - ALFA / 2, n - 2) * ajuste.stderr)
    return {
        "n": n,
        "pendiente": float(ajuste.slope),
        "ordenada": float(ajuste.intercept),
        "r2": round(float(ajuste.rvalue**2), 4),
        "p_valor": round(float(ajuste.pvalue), 4),
        "ic95": [float(ajuste.slope - margen), float(ajuste.slope + margen)],
        "significativo": bool(ajuste.pvalue < ALFA),
    }


def regresion_controlada(x: Iterable[float], y: Iterable[float], control: Iterable[float]) -> dict[str, Any] | None:
    """Regresión lineal por MCO de `y` sobre `x` **con la misma `control`**: y = b0 + pendiente × x + b2 × control.

    Sirve para separar una asociación de su causa común: entre provincias, el VAN depende de la temperatura (fija el
    PUE y la factura de la luz); si `x` también se mueve con la temperatura, la regresión simple puede salir
    significativa sin que `x` intervenga en el VAN. La pendiente de `x` aquí es la que queda con la temperatura fija.

    Returns:
        `n`, `pendiente` (de `x`), `p_valor` (pendiente ≠ 0, bilateral, t con n − 3 gl), `ic95` de la pendiente,
        `significativo` y `exacta`. Si `control` explica `y` entera (el VAN es una función de la temperatura), la
        pendiente es 0 sin error y `exacta` es True: el p-valor de ese ajuste sería solo ruido numérico.
        None con menos de 4 puntos o si `x` y `control` son colineales (no se pueden separar).
    """
    xs = np.asarray(list(x), dtype=float)
    ys = np.asarray(list(y), dtype=float)
    zs = np.asarray(list(control), dtype=float)
    validos = np.isfinite(xs) & np.isfinite(ys) & np.isfinite(zs)
    xs, ys, zs = xs[validos], ys[validos], zs[validos]
    n = len(xs)
    if n < 4 or np.ptp(xs) == 0 or np.ptp(zs) == 0:
        return None
    diseno = np.column_stack([np.ones(n), xs, zs])
    if np.linalg.matrix_rank(diseno) < 3 or abs(np.corrcoef(xs, zs)[0, 1]) > 0.999:
        return None
    solo_control = np.column_stack([np.ones(n), zs])
    resto = ys - solo_control @ np.linalg.lstsq(solo_control, ys, rcond=None)[0]
    if float(resto @ resto) <= 1e-12 * float(((ys - ys.mean()) @ (ys - ys.mean())) or 1.0):
        return {"n": n, "pendiente": 0.0, "p_valor": 1.0, "ic95": [0.0, 0.0], "significativo": False, "exacta": True}
    coef, *_ = np.linalg.lstsq(diseno, ys, rcond=None)
    residuos = ys - diseno @ coef
    gl = n - 3
    varianza = float(residuos @ residuos) / gl
    error = math.sqrt(varianza * float(np.linalg.inv(diseno.T @ diseno)[1, 1]))
    pendiente = float(coef[1])
    if error == 0:  # ajuste exacto: la pendiente se conoce sin error
        p = 0.0 if pendiente != 0 else 1.0
        return {"n": n, "pendiente": pendiente, "p_valor": p, "ic95": [pendiente, pendiente], "significativo": p < ALFA,
                "exacta": False}
    p = float(2 * stats.t.sf(abs(pendiente / error), gl))
    margen = float(stats.t.ppf(1 - ALFA / 2, gl) * error)
    return {
        "n": n,
        "pendiente": pendiente,
        "p_valor": round(p, 4),
        "ic95": [pendiente - margen, pendiente + margen],
        "significativo": bool(p < ALFA),
        "exacta": False,
    }


def guardar(clave: str, resultado: dict[str, Any] | None, carpeta: Path) -> None:
    """Añade o sustituye el contraste del modelo `clave` en `significancia_modelos.json` (las demás entradas quedan)."""
    ruta = carpeta / NOMBRE_FICHERO
    datos = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}
    if resultado is None:
        datos.pop(clave, None)
    else:
        datos[clave] = resultado
    carpeta.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(dict(sorted(datos.items())), ensure_ascii=False, indent=1), encoding="utf-8")


def leer(carpeta: Path) -> dict[str, Any]:
    """Contrastes guardados, por clave «familia/serie»; vacío si aún no se han calculado."""
    ruta = carpeta / NOMBRE_FICHERO
    return json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}


def elegir_con_significancia(
    predicciones: pd.DataFrame, candidato: str, horizonte: int, exigir: bool = True, columna_horizonte: str | None = None,
) -> tuple[str, dict[str, Any] | None]:
    """Regla del proyecto (01/12/2026): o significativo, o la referencia.

    El mejor candidato de la validación solo se usa si acierta más que la referencia ingenua con significación al 5 %
    (`contraste_backtesting`). Si no lo consigue, o si no hay orígenes suficientes para contrastarlo, se usa la
    referencia, que no tiene que demostrar nada. Si el mejor candidato ya es una referencia ingenua, se queda.

    Args:
        predicciones: backtesting con todos los candidatos (`modelo`, `particion`, origen, `prevision`, `real`).
        candidato: mejor modelo de la validación (o la combinación).
        horizonte: horizonte máximo en pasos de origen (12 meses, 10 años).
        exigir: False para elegir solo por el error (lo usan los tests del criterio de elección).
        columna_horizonte: columna del horizonte de cada previsión; si se da, añade el contraste a un paso vista
            (sin solapes entre orígenes), que es informativo y no decide.

    Returns:
        (modelo que se usa, contraste para la ficha con `candidato` y `usa_referencia`; None si el candidato ya es
        una referencia o no hay ninguna entre los candidatos).
    """
    if candidato in REFERENCIAS:
        return candidato, None
    referencia = referencia_de(predicciones["modelo"].unique(), candidato)
    if referencia is None:
        return candidato, None
    contraste = contraste_backtesting(predicciones, candidato, horizonte=horizonte, referencia=referencia)
    usa_referencia = exigir and not (contraste and contraste["significativo"])
    base = contraste or {
        "prueba": "Diebold-Mariano (HLN)", "referencia": referencia, "particion": "validacion", "n": None,
        "horizonte": horizonte, "estadistico": None, "p_valor": None, "mejora_pct": None, "significativo": False,
        "motivo": "No hay más orígenes de validación que pasos de horizonte: no se puede demostrar que mejore.",
    }
    salida = {**base, "candidato": candidato, "usa_referencia": usa_referencia}
    if columna_horizonte and columna_horizonte in predicciones.columns:
        corto = contraste_backtesting(predicciones[predicciones[columna_horizonte] == 1], candidato, horizonte=1, referencia=referencia)
        if corto:
            salida["a_un_paso"] = {k: corto[k] for k in ("n", "p_valor", "mejora_pct", "significativo")}
    return (referencia if usa_referencia else candidato), salida
