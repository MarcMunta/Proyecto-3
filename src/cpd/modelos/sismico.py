"""Zonas con terremotos: probabilidad de al menos uno de magnitud ≥ 3 en los 12 meses siguientes, en celdas de unos 25 km.

Pregunta: dentro de cada provincia, ¿qué zonas tiemblan más y cuáles menos? Con 52 provincias al año no hay ejemplos para
que una máquina aprenda; con una rejilla de 0,25° (unos 25 km) hay miles. El modelo aprende de toda la península ibérica,
el norte de África y Canarias, y **solo se examina en las celdas con suelo español**.

Datos: tabla `terremotos` (EMSC, desde 2015: día, posición y magnitud de cada uno). El tiempo se corta en ventanas de 12
meses que acaban el último día con datos, así que no hay ningún año a medias. Para cada ventana las variables solo miran
las anteriores:
- en la celda: terremotos al año, parte de los años con alguno y los del último año;
- alrededor: terremotos pasados suavizados a 15, 30, 60 y 120 km (y los del último año a 30 y 60 km), distancia media a
  los cinco más cercanos, distancia al más cercano de magnitud ≥ 4 y la mayor magnitud a menos de 60 km;
- posición: latitud y longitud.

Candidatos: regresión logística, random forest, gradient boosting y su media. Referencias: la frecuencia histórica de la
celda, «igual que el último año» y los terremotos pasados a 30 km. Se elige con la log-loss de las ventanas de validación;
la última ventana es la de prueba.

**No sustituye a la norma.** La NCSE-02 mide con qué fuerza puede temblar el suelo; esto mide dónde son más frecuentes los
terremotos pequeños. El mapa de viabilidad usa la norma.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from shapely.geometry import box
from shapely.geometry.base import BaseGeometry
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from cpd.features.demanda import DefinicionFeature

SEMILLA: int = 42
LADO: float = 0.25  # grados (unos 28 km de norte a sur y 21 de este a oeste)
MAGNITUD: float = 3.0
DIAS_VENTANA: int = 365
VENTANAS_HISTORIA: int = 2  # ventanas de historia antes del primer objetivo
VENTANAS_ENTRENAMIENTO: int = 2  # objetivos con los que se entrena antes de examinar por primera vez
TOPE: int = 100  # celdas que se miran en la medida de captura
FRACCION_MINIMA: float = 0.05  # parte de la celda que debe ser suelo español para contarla
PROB_TRANQUILA: float = 0.05  # por debajo de esta probabilidad la zona se llama «tranquila» (supuesto)
CAJAS: tuple[tuple[float, float, float, float], ...] = ((35.0, 44.25, -10.0, 4.75), (27.25, 29.75, -18.5, -13.0))  # lat, lat, lon, lon

CANDIDATOS: tuple[str, ...] = ("logistica", "random_forest", "gradient_boosting")
REFERENCIAS: tuple[str, ...] = ("frecuencia_historica", "como_ultimo_anio", "densidad_30km")
GRUPOS: dict[str, tuple[str, ...]] = {
    "Historia de la propia zona": ("n_celda", "frecuencia", "ultimo_anio"),
    "Terremotos alrededor": ("densidad_15", "densidad_30", "densidad_60", "densidad_120", "reciente_30", "reciente_60", "distancia_5"),
    "Terremotos fuertes cercanos": ("distancia_m4", "magnitud_max_60"),
    "Posición en el mapa": ("lat", "lon"),
}
VARIABLES: tuple[str, ...] = tuple(v for grupo in GRUPOS.values() for v in grupo)


@dataclass(frozen=True)
class Rejilla:
    """Celdas de `LADO` grados y la parte de cada provincia que cae en cada una."""

    celdas: pd.DataFrame  # celda (clave), lat, lon (centro) y suelo_espanol (0-1)
    reparto: pd.DataFrame  # celda, codigo_provincia y fraccion (parte de la superficie de la celda)

    @property
    def espanolas(self) -> np.ndarray:
        """Celdas que se examinan: con bastante suelo español, o la mayor de cada provincia (Ceuta y Melilla son pequeñas)."""
        mayores = self.reparto.loc[self.reparto.groupby("codigo_provincia")["fraccion"].idxmax(), "celda"]
        return ((self.celdas["suelo_espanol"] >= FRACCION_MINIMA) | self.celdas["celda"].isin(mayores)).to_numpy()


def _clave(lat: Any, lon: Any) -> np.ndarray:
    """Identificador entero de la celda que contiene cada punto."""
    return (np.floor(np.asarray(lat, dtype=float) / LADO) * 10_000 + np.floor(np.asarray(lon, dtype=float) / LADO)).astype(int)


def construir_rejilla(poligonos: dict[str, BaseGeometry], cajas: tuple[tuple[float, float, float, float], ...] = CAJAS) -> Rejilla:
    """Rejilla de las cajas, con la parte de suelo de cada provincia (`poligonos`: código → geometría en lon/lat)."""
    centros = [(a + LADO / 2, b + LADO / 2) for s, n, o, e in cajas for a in np.arange(s, n, LADO) for b in np.arange(o, e, LADO)]
    celdas = pd.DataFrame(centros, columns=["lat", "lon"])
    celdas.insert(0, "celda", _clave(celdas["lat"], celdas["lon"]))
    filas = []
    for c in celdas.itertuples():
        cuadro = box(c.lon - LADO / 2, c.lat - LADO / 2, c.lon + LADO / 2, c.lat + LADO / 2)
        filas += [(c.celda, codigo, cuadro.intersection(forma).area / LADO**2) for codigo, forma in poligonos.items() if forma.intersects(cuadro)]
    reparto = pd.DataFrame(filas, columns=["celda", "codigo_provincia", "fraccion"])
    celdas["suelo_espanol"] = celdas["celda"].map(reparto.groupby("celda")["fraccion"].sum()).fillna(0.0)
    return Rejilla(celdas, reparto)


def ventanas(terremotos: pd.DataFrame) -> tuple[pd.DataFrame, pd.Timestamp]:
    """Terremotos de magnitud ≥ `MAGNITUD` con su ventana de 12 meses: 0 es la última, −1 la anterior… Quita la primera, incompleta.

    Returns:
        Los terremotos con `ventana` y el día siguiente al último con datos (de cualquier magnitud).
    """
    fechas = pd.to_datetime(terremotos["fecha"])
    fin = fechas.max() + pd.Timedelta(days=1)
    completas = (fin - fechas.min()).days // DIAS_VENTANA
    grandes = terremotos.assign(fecha=fechas)[terremotos["magnitud"] >= MAGNITUD]
    grandes = grandes.assign(ventana=-(((fin - grandes["fecha"]).dt.days - 1) // DIAS_VENTANA))
    return grandes[grandes["ventana"] > -completas].reset_index(drop=True), fin


def _distancias(celdas: pd.DataFrame, eventos: pd.DataFrame) -> np.ndarray:
    """Distancia (km) del centro de cada celda a cada terremoto (plano local: basta a estas distancias)."""
    la, lo = np.radians(celdas["lat"].to_numpy())[:, None], np.radians(celdas["lon"].to_numpy())[:, None]
    ea, eo = np.radians(eventos["lat"].to_numpy())[None], np.radians(eventos["lon"].to_numpy())[None]
    return 6371 * np.hypot(ea - la, (eo - lo) * np.cos((la + ea) / 2))


def panel(rejilla: Rejilla, eventos: pd.DataFrame) -> pd.DataFrame:
    """Una fila por celda y ventana objetivo, con las variables (solo pasado) y `objetivo` (1 si hubo alguno).

    La ventana 1 es la previsión: los 12 meses siguientes al último día con datos, sin objetivo.
    """
    d = _distancias(rejilla.celdas, eventos)
    v, m, celda = eventos["ventana"].to_numpy(), eventos["magnitud"].to_numpy(), _clave(eventos["lat"], eventos["lon"])
    claves = rejilla.celdas["celda"].to_numpy()
    primera = int(v.min())
    por_celda = lambda s: s.reindex(claves).fillna(0).to_numpy(dtype=float)  # noqa: E731
    trozos = []
    for objetivo in range(primera + VENTANAS_HISTORIA, 2):
        pasado, ultima = v < objetivo, v == objetivo - 1
        anios = objetivo - primera
        x = pd.DataFrame({"celda": claves, "ventana": objetivo})
        x["n_celda"] = np.log1p(por_celda(pd.Series(celda[pasado]).value_counts()) / anios)
        x["frecuencia"] = por_celda(pd.DataFrame({"c": celda[pasado], "v": v[pasado]}).drop_duplicates()["c"].value_counts()) / anios
        x["ultimo_anio"] = np.log1p(por_celda(pd.Series(celda[ultima]).value_counts()))
        for radio in (15, 30, 60, 120):
            x[f"densidad_{radio}"] = np.log1p(1000 * np.exp(-0.5 * (d[:, pasado] / radio) ** 2).sum(axis=1) / anios / radio**2)
        for radio in (30, 60):
            x[f"reciente_{radio}"] = np.log1p(1000 * np.exp(-0.5 * (d[:, ultima] / radio) ** 2).sum(axis=1) / radio**2)
        x["distancia_5"] = np.log(np.sort(d[:, pasado], axis=1)[:, :5].mean(axis=1) + 3)
        fuertes = pasado & (m >= 4)
        x["distancia_m4"] = np.log((d[:, fuertes].min(axis=1) if fuertes.any() else np.full(len(x), 1000.0)) + 5)
        x["magnitud_max_60"] = np.where(d[:, pasado] < 60, m[pasado], 0).max(axis=1)
        x["lat"], x["lon"] = rejilla.celdas["lat"].to_numpy(), rejilla.celdas["lon"].to_numpy()
        x["objetivo"] = np.isin(claves, celda[v == objetivo]).astype(float) if objetivo <= 0 else np.nan
        trozos.append(x)
    return pd.concat(trozos, ignore_index=True).assign(espanola=lambda t: t["celda"].isin(set(claves[rejilla.espanolas])))


def diccionario_variables() -> list[DefinicionFeature]:
    """Definición de las variables por grupos (R-3): `*` agrupa las que se calculan igual."""
    emsc, nulo = "EMSC (terremotos de magnitud ≥ 3)", "Ninguno: solo cuentan las ventanas anteriores a la que se prevé"
    return [
        DefinicionFeature("n_celda, frecuencia, ultimo_anio", "terremotos al año en la celda, parte de los años con alguno y los del último año (ln(1 + n))", "ventanas anteriores", emsc, nulo),
        DefinicionFeature("densidad_*, reciente_*, distancia_5", "terremotos suavizados con un núcleo gaussiano de 15, 30, 60 y 120 km, los del último año, y distancia media a los 5 más cercanos", "ventanas anteriores", emsc, nulo),
        DefinicionFeature("distancia_m4, magnitud_max_60", "ln(km al terremoto de magnitud ≥ 4 más cercano) y mayor magnitud a menos de 60 km", "ventanas anteriores", emsc, nulo),
        DefinicionFeature("lat, lon", "centro de la celda (grados)", "—", "Rejilla de 0,25°", "Ninguno"),
    ]


# ---------------------------------------------------------------- modelos


def _modelo(nombre: str) -> Any:
    """Clasificador sin entrenar (probabilidad de algún terremoto)."""
    if nombre == "logistica":
        return make_pipeline(StandardScaler(), LogisticRegression(C=0.3, max_iter=3000))
    if nombre == "random_forest":
        return RandomForestClassifier(500, min_samples_leaf=10, max_features=0.4, n_jobs=-1, random_state=SEMILLA)
    if nombre == "gradient_boosting":
        return HistGradientBoostingClassifier(max_iter=150, learning_rate=0.04, max_leaf_nodes=8, min_samples_leaf=40, l2_regularization=5.0,
                                              random_state=SEMILLA)
    raise ValueError(f"candidato desconocido: {nombre}")


def _probabilidades(entrenamiento: pd.DataFrame, filas: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Probabilidad de cada candidato y de cada referencia en `filas`, entrenados con `entrenamiento`."""
    x, y = entrenamiento[list(VARIABLES)], entrenamiento["objetivo"].astype(int)
    ajustes = {m: _modelo(m).fit(x, y) for m in CANDIDATOS}
    p = pd.DataFrame({m: a.predict_proba(filas[list(VARIABLES)])[:, 1] for m, a in ajustes.items()}, index=filas.index)
    p["combinacion"] = p[list(CANDIDATOS)].mean(axis=1)
    for nombre, columna in (("frecuencia_historica", "frecuencia"), ("densidad_30km", "densidad_30")):
        p[nombre] = LogisticRegression(C=10).fit(entrenamiento[[columna]], y).predict_proba(filas[[columna]])[:, 1]
    hubo = entrenamiento["ultimo_anio"] > 0
    p["como_ultimo_anio"] = np.where(filas["ultimo_anio"] > 0, y[hubo].mean(), y[~hubo].mean())
    return p, ajustes


def _prob_elegido(ajustes: dict[str, Any], elegido: str, x: pd.DataFrame) -> np.ndarray:
    usados = CANDIDATOS if elegido == "combinacion" else (elegido,)
    return np.mean([ajustes[m].predict_proba(x[list(VARIABLES)])[:, 1] for m in usados], axis=0)


def _metricas(filas: pd.DataFrame, modelos: list[str]) -> pd.DataFrame:
    """AUC (media de las ventanas), log-loss × 1000, Brier y captura en las `TOPE` primeras celdas (%), por modelo."""
    salida = []
    for m in modelos:
        por_ventana = [(roc_auc_score(g["objetivo"], g[m]), 100 * g.nlargest(TOPE, m)["objetivo"].sum() / g["objetivo"].sum()) for _, g in filas.groupby("ventana")]
        salida.append({"modelo": m, "roc_auc": float(np.mean([a for a, _ in por_ventana])), "log_loss_x1000": 1000 * log_loss(filas["objetivo"], filas[m]),
                       "brier": brier_score_loss(filas["objetivo"], filas[m]), "captura_top_pct": float(np.mean([c for _, c in por_ventana]))})
    return pd.DataFrame(salida)


def _perdida(filas: pd.DataFrame, modelo: str) -> pd.Series:
    p = filas[modelo].clip(1e-6, 1 - 1e-6)
    return -(filas["objetivo"] * np.log(p) + (1 - filas["objetivo"]) * np.log(1 - p))


def contraste(validacion: pd.DataFrame, elegido: str, referencia: str) -> dict[str, Any]:
    """t pareada por ventana: ¿la log-loss del modelo es menor que la de la referencia?

    Cada ventana de 12 meses cuenta como un solo caso. Contar cada celda daría un p-valor mucho menor, pero las celdas
    vecinas se parecen y no son casos independientes.
    """
    mejora = (_perdida(validacion, referencia) - _perdida(validacion, elegido)).groupby(validacion["ventana"]).mean()
    prueba = stats.ttest_1samp(mejora, 0, alternative="greater")
    return {
        "prueba": "t pareada por ventana de 12 meses (log-loss)", "referencia": referencia, "particion": "validacion", "n": int(len(mejora)), "horizonte": 12,
        "estadistico": round(float(prueba.statistic), 3), "p_valor": round(float(prueba.pvalue), 4),
        "mejora_pct": round(100 * float(1 - _perdida(validacion, elegido).sum() / _perdida(validacion, referencia).sum()), 1),
        "significativo": bool(prueba.pvalue < 0.05), "candidato": elegido, "usa_referencia": not bool(prueba.pvalue < 0.05),
    }


def calibracion(filas: pd.DataFrame, modelo: str) -> list[dict[str, Any]]:
    """Celdas agrupadas por la probabilidad que les dio el modelo, con la parte que tuvo algún terremoto."""
    tramos = pd.cut(filas[modelo], [0, 0.02, 0.05, 0.1, 0.2, 0.4, 1.0], include_lowest=True)
    return [{"desde_pct": round(100 * max(float(t.left), 0)), "hasta_pct": round(100 * float(t.right)), "celdas": int(len(g)),
             "prevista_pct": 100 * float(g[modelo].mean()), "observada_pct": 100 * float(g["objetivo"].mean())}
            for t, g in filas.groupby(tramos, observed=True)]


def por_provincia(rejilla: Rejilla, prevision: pd.DataFrame, modelo: str) -> pd.DataFrame:
    """Probabilidad de algún terremoto en cada provincia y parte de su superficie en zona tranquila.

    La probabilidad de una celda compartida se reparte según la superficie; las celdas se tratan como independientes.
    """
    t = rejilla.reparto.merge(prevision[["celda", modelo]], on="celda").rename(columns={modelo: "p"})
    t["log_no"] = np.log1p(-(t["p"] * t["fraccion"].clip(upper=1)).clip(upper=0.999))
    t["tranquila"] = t["fraccion"] * (t["p"] < PROB_TRANQUILA)
    g = t.groupby("codigo_provincia")
    return pd.DataFrame({"prob": 1 - np.exp(g["log_no"].sum()), "pct_tranquila": 100 * g["tranquila"].sum() / g["fraccion"].sum()}).reset_index()


def importancia(validacion: pd.DataFrame, ajustes: dict[int, dict[str, Any]], elegido: str) -> list[dict[str, Any]]:
    """Cuánto empeora la log-loss (%) al barajar cada grupo de variables en las ventanas de validación."""
    rng = np.random.default_rng(SEMILLA)
    base = float(_perdida(validacion, elegido).sum())
    salida = []
    for grupo, columnas in GRUPOS.items():
        total = 0.0
        for ventana, g in validacion.groupby("ventana"):
            barajada = g.copy()
            barajada[list(columnas)] = g[list(columnas)].to_numpy()[rng.permutation(len(g))]
            total += float(_perdida(barajada.assign(**{elegido: _prob_elegido(ajustes[int(ventana)], elegido, barajada)}), elegido).sum())
        salida.append({"grupo": grupo, "empeora_pct": 100 * (total / base - 1)})
    return sorted(salida, key=lambda f: -f["empeora_pct"])


def ejecutar(terremotos: pd.DataFrame, poligonos: dict[str, BaseGeometry], peligrosidad: pd.DataFrame, provincias: pd.DataFrame,
             cajas: tuple[tuple[float, float, float, float], ...] = CAJAS) -> dict[str, Any]:
    """Entrena, examina en España y calcula el mapa de los 12 meses siguientes.

    Args:
        terremotos: tabla `terremotos` (fecha, lat, lon, magnitud).
        poligonos: geometría de cada provincia por código.
        peligrosidad: tabla `peligrosidad_sismica` (NCSE-02, aceleración en g).
        provincias: tabla `provincias` (código y nombre).
        cajas: zonas que cubre la rejilla.

    Returns:
        `resumen` (lo que se publica en `sismico.json`), `metricas`, `contraste`, `celdas` (España, con la probabilidad de la
        prueba y la prevista) y `provincias`.
    """
    rejilla = construir_rejilla(poligonos, cajas)
    eventos, fin = ventanas(terremotos)
    tabla = panel(rejilla, eventos)
    objetivos = sorted(tabla["ventana"].unique())
    trozos, ajustes = [], {}
    for v in objetivos[VENTANAS_ENTRENAMIENTO:]:
        filas = tabla[(tabla["ventana"] == v) & tabla["espanola"]]
        p, ajustes[int(v)] = _probabilidades(tabla[tabla["ventana"] < min(v, 1)], filas)
        trozos.append(filas.join(p))
    todo = pd.concat(trozos)
    modelos = [*CANDIDATOS, "combinacion", *REFERENCIAS]
    validacion, prueba, prevision = todo[todo["ventana"] < 0], todo[todo["ventana"] == 0], todo[todo["ventana"] == 1]
    metricas = pd.concat([_metricas(d, modelos).assign(particion=n) for n, d in (("validacion", validacion), ("test", prueba))], ignore_index=True)
    v = metricas[metricas["particion"] == "validacion"].set_index("modelo")["log_loss_x1000"]
    elegido, referencia = str(v[[*CANDIDATOS, "combinacion"]].idxmin()), str(v[list(REFERENCIAS)].idxmin())
    prueba_estadistica = contraste(validacion, elegido, referencia)

    dia = lambda t: pd.Timestamp(t).strftime("%Y-%m-%d")  # noqa: E731
    limites = lambda w: [dia(fin + pd.Timedelta(days=DIAS_VENTANA * (w - 1))), dia(fin + pd.Timedelta(days=DIAS_VENTANA * w - 1))]  # noqa: E731
    celdas = prueba[["celda", "lat", "lon", "objetivo"]].assign(prob_prueba=prueba[elegido].to_numpy()).merge(
        prevision[["celda"]].assign(prob=prevision[elegido].to_numpy()), on="celda")
    norma = peligrosidad.assign(codigo_provincia=lambda d: d["codigo_provincia"].astype(str).str.zfill(2)).set_index("codigo_provincia")["aceleracion_sismica_max_g"]
    nombres = provincias.assign(codigo_provincia=lambda d: d["codigo_provincia"].astype(str).str.zfill(2)).set_index("codigo_provincia")["provincia"]
    prov = por_provincia(rejilla, prevision, elegido)
    prov["provincia"], prov["aceleracion_g"] = prov["codigo_provincia"].map(nombres), prov["codigo_provincia"].map(norma)
    la_palma = eventos["fecha"].between("2021-09-01", "2021-12-31") & eventos["lat"].between(28.3, 28.9) & eventos["lon"].between(-18.2, -17.6)
    dentro = eventos[(eventos["ventana"] == 0) & np.isin(_clave(eventos["lat"], eventos["lon"]), celdas["celda"])]
    por_ventana = []
    for w, g in pd.concat([validacion, prueba]).groupby("ventana"):
        por_ventana.append({"desde": limites(w)[0], "hasta": limites(w)[1], "particion": "test" if w == 0 else "validacion",
                            "celdas_con_terremoto": int(g["objetivo"].sum()), "auc_modelo": float(roc_auc_score(g["objetivo"], g[elegido])),
                            "auc_referencia": float(roc_auc_score(g["objetivo"], g[referencia])),
                            "mejora_pct": 100 * float(1 - _perdida(g, elegido).sum() / _perdida(g, referencia).sum())})
    validas = prov.dropna(subset=["aceleracion_g"])
    resumen = {
        "magnitud": MAGNITUD, "lado_grados": LADO, "tope": TOPE, "prob_tranquila": PROB_TRANQUILA, "modelo": elegido, "referencia": referencia,
        "datos": {"desde": dia(pd.to_datetime(terremotos["fecha"]).min()), "hasta": dia(fin - pd.Timedelta(days=1)), "terremotos": int(len(terremotos)),
                  "terremotos_m3": int((terremotos["magnitud"] >= MAGNITUD).sum()), "terremotos_m5": int((terremotos["magnitud"] >= 5).sum()),
                  "terremotos_la_palma": int(la_palma.sum()), "celdas": int(len(rejilla.celdas)), "celdas_espana": int(rejilla.espanolas.sum()),
                  "filas": int((tabla["ventana"] <= 0).sum())},
        "periodos": {"validacion": [por_ventana[0]["desde"], limites(-1)[1]], "test": limites(0), "prevision": limites(1)},
        "metricas": metricas.to_dict("records"), "ventanas": por_ventana, "calibracion": calibracion(pd.concat([validacion, prueba]), elegido),
        "importancia": importancia(validacion, ajustes, elegido),
        "spearman_norma": float(stats.spearmanr(validas["prob"], validas["aceleracion_g"]).statistic) if len(validas) > 2 else None,
        "celdas": [[round(c.lat, 3), round(c.lon, 3), round(100 * c.prob_prueba, 1), int(c.objetivo), round(100 * c.prob, 1)] for c in celdas.itertuples()],
        "terremotos_prueba": [[round(e.lat, 2), round(e.lon, 2), round(e.magnitud, 1)] for e in dentro.itertuples()],
        "provincias": [{"codigo": f.codigo_provincia, "nombre": f.provincia, "prob_pct": round(100 * f.prob, 1), "pct_tranquila": round(f.pct_tranquila, 1),
                        "aceleracion_g": None if pd.isna(f.aceleracion_g) else round(float(f.aceleracion_g), 2)} for f in prov.sort_values("prob", ascending=False).itertuples()],
    }
    return {"resumen": resumen, "metricas": metricas, "contraste": prueba_estadistica, "celdas": celdas, "provincias": prov}
