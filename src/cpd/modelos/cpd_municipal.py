"""Modelo `cpd_municipal`: en qué municipios aparecerán los próximos centros de datos, y examen con los CPD reales.

Aprende de toda Europa y se examina en España con centros de datos que nunca ha visto:

- **Pregunta:** ¿cuántos CPD nuevos se darán de alta en PeeringDB el año que viene en cada municipio?
- **Datos:** una fila por municipio europeo y año (`cpd.features.municipal.Historia`), solo con lo que ya se sabía ese año.
- **Elección (R-6):** validación año a año, 2015-2019, en Europa **sin España**. En cada año se entrena con los anteriores
  y se elige el candidato con menos devianza de Poisson (el error propio de un conteo). España no se mira para elegir.
- **Examen:** el elegido se entrena hasta 2019, otra vez sin España, y ordena los municipios. Se compara con los CPD
  dados de alta en 2020-2026. El examen se publica sea cual sea el resultado.
- **Como clasificador:** «marcar los 50 primeros» es un clasificador; se publica su matriz de confusión, su precision y
  recall, y la exactitud frente a responder siempre «no», que es altísima y no sirve de nada (paradoja de la exactitud).
- **Referencias:** ordenar por población y la regla «donde ya hay CPD». Si el modelo no las mejora, se dice.

Limitaciones: PeeringDB recoge sobre todo CPD de colocation e interconexión; los campus de hiperescala casi nunca se dan
de alta, así que el modelo no los puede aprender. La fecha es la del alta en el registro, no la de apertura.

Los métodos concretos (devianza de Poisson, importancia por permutación, bootstrap por municipios) son recomendación (no
viene de clase); la separación temporal, la validación y la comparación con una referencia sí siguen la metodología.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.ensemble import ExtraTreesRegressor, HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import PoissonRegressor
from sklearn.metrics import average_precision_score, mean_poisson_deviance, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler

from cpd.features.municipal import FEATURES_MODELO, Historia
from cpd.modelos.metricas import matriz_confusion
from cpd.modelos.significancia import ALFA

SEMILLA: int = 42
PAIS_EXAMEN: str = "ES"
PRIMER_ORIGEN: int = 2011  # PeeringDB empieza en 2010: el primer año con un «antes» conocido es 2011
ORIGENES_VALIDACION: tuple[int, ...] = (2014, 2015, 2016, 2017, 2018)  # se valida con las altas del año siguiente
ORIGEN_EXAMEN: int = 2019
FIN_EXAMEN: int = 2026
REFERENCIA: str = "poisson_poblacion"
REGLA: str = "donde_ya_hay"
TOPES: tuple[int, ...] = (10, 25, 50, 100, 200)
TOPE_PUBLICADO: int = 50
REPETICIONES_BOOTSTRAP: int = 2000
REPETICIONES_PERMUTACION: int = 5
MINIMO_PREVISTO: float = 1e-9  # la devianza de Poisson no admite previsiones de 0

# Variables que cuentan lo mismo, para medir su importancia juntas (por separado se tapan unas a otras).
GRUPOS_IMPORTANCIA: dict[str, tuple[str, ...]] = {
    "CPD que ya hay en el municipio": ("log_n_propio", "log_n_recientes"),
    "CPD que ya hay cerca": ("log_dist_cpd_km", "log_n_cpd_25km", "log_n_cpd_50km"),
    "Población del municipio": ("log_poblacion", "log_poblacion_relativa_pais"),
    "Población alrededor": ("log_poblacion_10km", "log_poblacion_25km", "log_poblacion_50km"),
    "Densidad y superficie": ("log_densidad", "log_superficie"),
    "Distancia a grandes ciudades": ("log_dist_gran_ciudad_km", "log_dist_mayor_municipio_km"),
    "CPD por habitante del país": ("log_cpd_pais_por_millon",),
}

# Municipios con un campus de hiperescala anunciado y fuente pública (la misma lista de provincias que usa el mapa,
# PROYECTOS_ANUNCIADOS de frontend/scripts/simular_provincias.py). No están en PeeringDB: son un examen aparte.
CAMPUS_HIPERESCALA: dict[str, str] = {
    "ES_50288": "AWS",
    "ES_50062": "AWS",
    "ES_22125": "AWS",
    "ES_45165": "Meta",
    "ES_45106": "EdgeMode y Bloom",
    "ES_13071": "Solaria",
    "ES_50068": "Blackstone/QTS",
}

Fabrica = Callable[[], BaseEstimator]


class Winsorizador(BaseEstimator, TransformerMixin):
    """**Winsorizing** (técnica de clase I58, C4 p.8): recorta cada columna a sus percentiles `inferior` y `superior`,
    calculados **solo con los datos de entrenamiento** (sin fuga, R-7). Alternativa a borrar atípicos: el valor extremo se
    queda, pero no arrastra el ajuste (Madrid o Berlín tienen cientos de veces la población mediana)."""

    def __init__(self, inferior: float = 0.01, superior: float = 0.99) -> None:
        self.inferior = inferior
        self.superior = superior

    def fit(self, X: Any, y: Any = None) -> Winsorizador:
        datos = np.asarray(X, dtype=float)
        self.limite_inferior_ = np.nanquantile(datos, self.inferior, axis=0)
        self.limite_superior_ = np.nanquantile(datos, self.superior, axis=0)
        return self

    def transform(self, X: Any) -> np.ndarray:
        return np.clip(np.asarray(X, dtype=float), self.limite_inferior_, self.limite_superior_)


def _poisson(alpha: float) -> PoissonRegressor:
    return PoissonRegressor(alpha=alpha, max_iter=3000)


def candidatos() -> dict[str, tuple[Fabrica | None, tuple[str, ...]]]:
    """Modelos que se comparan: {nombre: (constructor, columnas)}. El constructor None es la regla sin entrenamiento.

    Los escaladores van dentro del pipeline: se ajustan solo con el entrenamiento de cada año (R-7). Hay un candidato por
    técnica de clase: atípicos con winsorizing (I58), polinómica (I59) y frequency encoding del país (I61). El target
    encoding del país (I62) es la variable `log_cpd_pais_por_millon`, que llevan todos menos los dos de población.
    """
    todo = FEATURES_MODELO
    return {
        REFERENCIA: (lambda: make_pipeline(StandardScaler(), _poisson(1e-6)), ("log_poblacion",)),
        REGLA: (None, ("n_propio", "log_poblacion")),
        "poisson_poblacion_propios": (lambda: make_pipeline(StandardScaler(), _poisson(1e-6)), ("log_poblacion", "log_n_propio")),
        "poisson": (lambda: make_pipeline(StandardScaler(), _poisson(1e-5)), todo),
        "poisson_winsor": (lambda: make_pipeline(Winsorizador(), StandardScaler(), _poisson(1e-5)), todo),
        "poisson_frecuencia_pais": (lambda: make_pipeline(StandardScaler(), _poisson(1e-5)), (*todo, "frecuencia_pais")),
        "poisson_polinomica": (
            lambda: make_pipeline(StandardScaler(), PolynomialFeatures(2, include_bias=False), StandardScaler(), _poisson(1e-3)), todo),
        "random_forest": (
            lambda: RandomForestRegressor(400, criterion="poisson", min_samples_leaf=30, max_features=0.5, max_samples=0.5, n_jobs=-1, random_state=SEMILLA), todo),
        "extra_trees": (
            lambda: ExtraTreesRegressor(400, min_samples_leaf=15, max_features=0.6, n_jobs=-1, random_state=SEMILLA), todo),
        "gradient_boosting": (
            lambda: HistGradientBoostingRegressor(
                loss="poisson", max_iter=200, learning_rate=0.04, max_leaf_nodes=6, min_samples_leaf=200, l2_regularization=20, random_state=SEMILLA), todo),
    }


def _ajustar(nombre: str, entrenamiento: pd.DataFrame) -> BaseEstimator | None:
    fabrica, columnas = candidatos()[nombre]
    return None if fabrica is None else fabrica().fit(entrenamiento[list(columnas)], entrenamiento["y"])


def _prever(nombre: str, modelo: BaseEstimator | None, tabla: pd.DataFrame) -> np.ndarray:
    """Altas previstas por año (nº de CPD). La regla devuelve un orden, no una previsión: CPD propios y, al empatar, población."""
    if modelo is None:
        return (tabla["n_propio"] + tabla["log_poblacion"] / 1000).to_numpy(dtype=float)
    return np.maximum(modelo.predict(tabla[list(candidatos()[nombre][1])]), MINIMO_PREVISTO)


def _puestos(prevision: np.ndarray) -> np.ndarray:
    """Puesto de cada municipio (1 = el primero). Los empates se resuelven por el orden de la tabla."""
    puestos = np.empty(len(prevision), dtype=int)
    puestos[np.argsort(-prevision, kind="stable")] = np.arange(1, len(prevision) + 1)
    return puestos


def metricas_orden(reales: np.ndarray, prevision: np.ndarray) -> dict[str, float]:
    """Calidad del orden: % de los CPD nuevos que cayó en los primeros municipios, precisión media y ROC-AUC.

    Args:
        reales: nº de CPD dados de alta en cada municipio en el periodo.
        prevision: altas previstas (o cualquier puntuación: solo cuenta el orden).
    """
    en_orden = reales[np.argsort(-prevision, kind="stable")]
    total = reales.sum()
    con_alta = reales > 0
    return {
        **{f"captura_top{k}_pct": float(100 * en_orden[:k].sum() / total) for k in TOPES},
        "captura_top1pct_pct": float(100 * en_orden[: max(1, round(len(en_orden) * 0.01))].sum() / total),
        "precision_media": float(average_precision_score(con_alta, prevision)),
        "roc_auc": float(roc_auc_score(con_alta, prevision)),
    }


def metricas_como_clasificador(altas: np.ndarray, puestos: np.ndarray | None, tope: int = TOPE_PUBLICADO) -> dict[str, float]:
    """Matriz de confusión de «marcar los `tope` primeros municipios» frente a los que tuvieron algún CPD nuevo (C3 p.15-19).

    Cuenta **municipios**, no CPD: una ciudad con 12 CPD nuevos es un solo acierto.

    Args:
        altas: nº de CPD dados de alta en cada municipio en el periodo del examen.
        puestos: puesto de cada municipio (1 = el primero); None para el clasificador que responde siempre «no».

    Returns:
        `vp`, `fp` (error de tipo I), `fn` (error de tipo II), `vn` y, en tanto por uno, `precision`, `recall` (TPR),
        `fpr`, `f1` y `exactitud`.
    """
    real = altas > 0
    marcado = np.zeros(len(altas), dtype=bool) if puestos is None else puestos <= tope
    m = matriz_confusion(real, marcado)
    precision = m["vp"] / (m["vp"] + m["fp"]) if m["vp"] + m["fp"] else 0.0
    recall = m["vp"] / (m["vp"] + m["fn"]) if m["vp"] + m["fn"] else 0.0
    return {
        **m, "precision": precision, "recall": recall, "fpr": m["fp"] / (m["fp"] + m["vn"]) if m["fp"] + m["vn"] else 0.0,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0, "exactitud": (m["vp"] + m["vn"]) / len(altas),
    }


def validar(historia: Historia) -> dict[str, Any]:
    """Validación año a año en Europa sin España: elige el candidato con menos devianza de Poisson.

    Returns:
        `metricas` (una fila por candidato), `elegido`, `predicciones` (municipio × año) y `contraste` con la referencia.
    """
    estados = {a: historia.estado(a).assign(y=historia.altas(a + 1, a + 1)) for a in range(PRIMER_ORIGEN, max(ORIGENES_VALIDACION) + 1)}
    estados = {a: t[t["pais"] != PAIS_EXAMEN].reset_index(drop=True) for a, t in estados.items()}
    trozos = []
    for origen in ORIGENES_VALIDACION:
        entrenamiento = pd.concat([estados[a] for a in range(PRIMER_ORIGEN, origen)], ignore_index=True)
        evaluacion = estados[origen]
        trozo = evaluacion[["codigo", "pais", "origen", "y"]].copy()
        for nombre in candidatos():
            trozo[nombre] = _prever(nombre, _ajustar(nombre, entrenamiento), evaluacion)
        trozos.append(trozo)
    predicciones = pd.concat(trozos, ignore_index=True)

    reales = predicciones["y"].to_numpy(dtype=float)
    filas = []
    for nombre in candidatos():
        prevision = predicciones[nombre].to_numpy(dtype=float)
        filas.append({
            "modelo": nombre,
            # La regla solo ordena: no prevé un número, así que su devianza no tiene sentido.
            "devianza_x1000": np.nan if nombre == REGLA else 1000 * mean_poisson_deviance(reales, prevision),
            **metricas_orden(reales, prevision),
            "altas_previstas_por_real": np.nan if nombre == REGLA else prevision.sum() / reales.sum(),
        })
    metricas = pd.DataFrame(filas).sort_values("devianza_x1000", na_position="last").reset_index(drop=True)
    elegido = str(metricas.loc[metricas["devianza_x1000"].idxmin(), "modelo"])
    return {"metricas": metricas, "elegido": elegido, "predicciones": predicciones, "contraste": contraste_devianza(predicciones, elegido)}


def _devianza_fila(reales: np.ndarray, prevision: np.ndarray) -> np.ndarray:
    """Devianza de Poisson de cada fila: 2·(y·ln(y/p) − y + p)."""
    with np.errstate(divide="ignore", invalid="ignore"):
        termino = np.where(reales > 0, reales * np.log(reales / prevision), 0.0)
    return 2 * (termino - reales + prevision)


def contraste_devianza(predicciones: pd.DataFrame, elegido: str, referencia: str = REFERENCIA) -> dict[str, Any] | None:
    """Contraste de que el modelo yerra menos que la referencia, con el municipio como unidad.

    Suma la devianza de cada municipio en todos los años de validación (los años de un mismo municipio no son
    independientes) y hace una t pareada unilateral sobre la diferencia.
    """
    if elegido == referencia:
        return None
    reales = predicciones["y"].to_numpy(dtype=float)
    perdidas = pd.DataFrame({
        "codigo": predicciones["codigo"],
        "modelo": _devianza_fila(reales, predicciones[elegido].to_numpy(dtype=float)),
        "referencia": _devianza_fila(reales, predicciones[referencia].to_numpy(dtype=float)),
    }).groupby("codigo")[["modelo", "referencia"]].sum()
    prueba = stats.ttest_rel(perdidas["referencia"], perdidas["modelo"], alternative="greater")
    significativo = bool(prueba.pvalue < ALFA)
    return {
        "prueba": "t pareada por municipio (devianza de Poisson)",
        "referencia": referencia,
        "candidato": elegido,
        "particion": "validacion",
        "n": int(len(perdidas)),
        "estadistico": round(float(prueba.statistic), 3),
        "p_valor": round(float(prueba.pvalue), 4),
        "mejora_pct": round(float(100 * (1 - perdidas["modelo"].sum() / perdidas["referencia"].sum())), 1),
        "significativo": significativo,
        "usa_referencia": not significativo,
    }


def diferencia_captura(reales: np.ndarray, modelo: np.ndarray, referencia: np.ndarray, tope: int = TOPE_PUBLICADO) -> dict[str, float]:
    """Puntos de captura que gana el modelo a la referencia en los `tope` primeros, con su intervalo al 95 %.

    Bootstrap: se remuestrean los municipios con altas (varios CPD de una misma ciudad cuentan juntos). El intervalo
    dice cuánto podría cambiar la diferencia por la suerte de qué municipios tuvieron altas.
    """
    con_alta = np.flatnonzero(reales > 0)
    pesos = reales[con_alta]
    dentro_modelo = _puestos(modelo)[con_alta] <= tope
    dentro_referencia = _puestos(referencia)[con_alta] <= tope
    rng = np.random.default_rng(SEMILLA)
    veces = rng.multinomial(len(con_alta), np.full(len(con_alta), 1 / len(con_alta)), size=REPETICIONES_BOOTSTRAP)
    diferencias = 100 * (veces @ (pesos * (dentro_modelo.astype(float) - dentro_referencia))) / (veces @ pesos)
    inferior, superior = np.percentile(diferencias, [2.5, 97.5])
    return {
        "diferencia_pp": float(100 * (pesos * (dentro_modelo.astype(float) - dentro_referencia)).sum() / pesos.sum()),
        "inferior_pp": float(inferior),
        "superior_pp": float(superior),
        "concluyente": bool(inferior > 0 or superior < 0),
    }


def importancia(nombre: str, modelo: BaseEstimator, tabla: pd.DataFrame, reales: np.ndarray, anios: int) -> pd.DataFrame:
    """Cuánto empeora la previsión (% de devianza) al desordenar cada grupo de variables en los datos del examen."""
    rng = np.random.default_rng(SEMILLA)
    base = mean_poisson_deviance(reales, anios * _prever(nombre, modelo, tabla))
    filas = []
    for grupo, columnas in GRUPOS_IMPORTANCIA.items():
        subidas = []
        for _ in range(REPETICIONES_PERMUTACION):
            alterada = tabla.copy()
            alterada[list(columnas)] = tabla[list(columnas)].to_numpy()[rng.permutation(len(tabla))]
            subidas.append(100 * (mean_poisson_deviance(reales, anios * _prever(nombre, modelo, alterada)) / base - 1))
        filas.append({"grupo": grupo, "empeora_pct": float(np.mean(subidas)), "desviacion_pct": float(np.std(subidas))})
    return pd.DataFrame(filas).sort_values("empeora_pct", ascending=False).reset_index(drop=True)


def explicar(puesto: int, cpd_antes: float, poblacion: float, tope: int = TOPE_PUBLICADO) -> str:
    """Por qué el modelo acierta o falla en un municipio donde sí apareció un CPD (reglas sobre sus propios datos)."""
    if puesto <= tope:
        return "acierto: ya había CPD y siguieron llegando" if cpd_antes else "acierto: sin CPD, pero candidato por su tamaño y su entorno"
    if cpd_antes:
        return "fallo: ya había CPD, pero el entorno pesa poco"
    if poblacion < 20_000:
        return "fallo: municipio pequeño sin ningún CPD antes"
    return "fallo: primer CPD del municipio, sin señal previa"


def examinar(historia: Historia, elegido: str) -> dict[str, Any]:
    """Examen 2020-2026 del modelo entrenado con Europa sin España, con los CPD que aparecieron de verdad.

    Returns:
        `metricas` (zona × modelo), `intervalos` (modelo frente a cada referencia), `espana` (todos los municipios con su
        puesto), `clasificacion` (matriz de confusión con los 50 primeros en España), `aciertos` (los que tuvieron CPD
        nuevos), `campus` (hiperescala anunciada) e `importancia`.
    """
    entrenamiento = historia.panel(PRIMER_ORIGEN, ORIGEN_EXAMEN - 1)
    entrenamiento = entrenamiento[entrenamiento["pais"] != PAIS_EXAMEN]
    tabla = historia.estado(ORIGEN_EXAMEN)
    tabla["altas"] = historia.altas(ORIGEN_EXAMEN + 1, FIN_EXAMEN)
    anios = FIN_EXAMEN - ORIGEN_EXAMEN
    nombres = list(dict.fromkeys((elegido, REFERENCIA, REGLA)))
    modelos = {n: _ajustar(n, entrenamiento) for n in nombres}
    for n in nombres:
        tabla[n] = _prever(n, modelos[n], tabla)

    en_espana = tabla["pais"] == PAIS_EXAMEN
    zonas = {
        "España": tabla[en_espana],
        "Europa sin España": tabla[~en_espana],
        # El examen más difícil: solo municipios que en 2019 no tenían ningún CPD.
        "España, municipios sin CPD en 2019": tabla[en_espana & (tabla["n_propio"] == 0)],
        "Europa sin España, municipios sin CPD en 2019": tabla[~en_espana & (tabla["n_propio"] == 0)],
    }
    filas, intervalos = [], []
    for zona, t in zonas.items():
        reales = t["altas"].to_numpy(dtype=float)
        if not reales.any():
            continue
        for n in nombres:
            prevision = t[n].to_numpy(dtype=float)
            filas.append({
                "zona": zona, "modelo": n, "municipios": len(t), "cpd_nuevos": int(reales.sum()), "municipios_con_altas": int((reales > 0).sum()),
                **metricas_orden(reales, prevision),
                "azar_top50_pct": min(100.0, 100 * TOPE_PUBLICADO / len(t)),
                "devianza_x1000": np.nan if n == REGLA else 1000 * mean_poisson_deviance(reales, anios * prevision),
            })
        for referencia in nombres[1:]:
            intervalos.append({"zona": zona, "modelo": elegido, "referencia": referencia, "tope": TOPE_PUBLICADO,
                               **diferencia_captura(reales, t[elegido].to_numpy(dtype=float), t[referencia].to_numpy(dtype=float))})

    espana = tabla.loc[en_espana, ["codigo", "nombre", "poblacion", "n_propio", "altas", *nombres]].reset_index(drop=True)
    for columna, n in (("puesto_modelo", elegido), ("puesto_poblacion", REFERENCIA), ("puesto_regla", REGLA)):
        espana[columna] = _puestos(espana[n].to_numpy(dtype=float))
    espana = espana.rename(columns={"n_propio": "cpd_2019"})
    reales = espana["altas"].to_numpy(dtype=float)
    marcas = {elegido: "puesto_modelo", REFERENCIA: "puesto_poblacion", REGLA: "puesto_regla", "siempre_no": None}
    confusion = pd.DataFrame([
        {"modelo": n, **metricas_como_clasificador(reales, None if columna is None else espana[columna].to_numpy())} for n, columna in marcas.items()
    ])
    aciertos = espana[espana["altas"] > 0].sort_values(["altas", "puesto_modelo"], ascending=[False, True]).reset_index(drop=True)
    aciertos["motivo"] = [explicar(p, c, h) for p, c, h in zip(aciertos["puesto_modelo"], aciertos["cpd_2019"], aciertos["poblacion"])]
    campus = espana[espana["codigo"].isin(CAMPUS_HIPERESCALA)].sort_values("puesto_modelo").reset_index(drop=True)
    campus["operador"] = campus["codigo"].map(CAMPUS_HIPERESCALA)
    return {
        "elegido": elegido,
        "metricas": pd.DataFrame(filas),
        "intervalos": pd.DataFrame(intervalos),
        "espana": espana,
        "clasificacion": confusion,
        "aciertos": aciertos,
        "campus": campus,
        "importancia": None if modelos[elegido] is None else importancia(elegido, modelos[elegido], tabla, tabla["altas"].to_numpy(dtype=float), anios),
    }


def clasificacion_actual(historia: Historia, elegido: str, anio: int = FIN_EXAMEN) -> tuple[pd.DataFrame, BaseEstimator | None]:
    """Municipios de España ordenados por los CPD que el modelo espera desde hoy, entrenado con toda Europa.

    Se entrena con las altas hasta el último año completo (`anio` − 1) y se aplica al estado de hoy.

    Returns:
        Tabla (`puesto`, `codigo`, `codigo_provincia`, `municipio`, `poblacion`, `cpd_actuales`, `altas_previstas_anio`)
        y el modelo entrenado.
    """
    modelo = _ajustar(elegido, historia.panel(PRIMER_ORIGEN, anio - 2))
    hoy = historia.estado(anio)
    hoy["altas_previstas_anio"] = _prever(elegido, modelo, hoy)
    t = hoy[hoy["pais"] == PAIS_EXAMEN].reset_index(drop=True)
    t["puesto"] = _puestos(t["altas_previstas_anio"].to_numpy())
    t["codigo_provincia"] = t["codigo"].str[3:5]
    t = t.rename(columns={"nombre": "municipio", "n_propio": "cpd_actuales"}).sort_values("puesto").reset_index(drop=True)
    return t[["puesto", "codigo", "codigo_provincia", "municipio", "poblacion", "cpd_actuales", "altas_previstas_anio"]], modelo
