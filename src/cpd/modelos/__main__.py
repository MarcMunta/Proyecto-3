"""Ejecuta el EDA, entrena y evalúa los modelos y escribe salidas e informes.

Qué modelos quedan y por qué: docs/analisis/seleccion_modelos.md.

Uso (desde la raíz del repositorio):

    .\\.venv\\Scripts\\python.exe -m cpd.modelos            # todo
    .\\.venv\\Scripts\\python.exe -m cpd.modelos --sin-eda  # solo modelos

Salidas:
- `data/curated/modelos/`: previsiones, examen municipal, métricas, atípicos y diccionario de features (fuera de git).
- `models/`: modelos ajustados con joblib (fuera de git).
- `docs/analisis/` y `docs/modelos/`: informes y fichas de modelo; `docs/figuras/`: figuras (en git).
"""

from __future__ import annotations

import argparse
import dataclasses
import datetime as dt
import functools
import json
import sys
import textwrap
import time
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from matplotlib.ticker import MaxNLocator  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from sklearn.metrics import auc, roc_curve  # noqa: E402

from cpd.config import RUTA_RAIZ  # noqa: E402
from cpd.features.demanda import diccionario_features_demanda, preparar_serie_modelo, serie_demanda_ccaa  # noqa: E402
from cpd.features import municipal as fmun  # noqa: E402
from cpd.modelos import cpd_municipal as mmun  # noqa: E402
from cpd.modelos import eda as meda  # noqa: E402
from cpd.modelos import informe  # noqa: E402
from cpd.modelos import precio_luz as mluz  # noqa: E402
from cpd.modelos import significancia as sig  # noqa: E402
from cpd.modelos import sismico as msis  # noqa: E402
from cpd.features import precio as fprecio  # noqa: E402

RUTA_PANEL = RUTA_RAIZ / "data" / "curated" / "panel_provincia_mes.parquet"
RUTA_SALIDAS = RUTA_RAIZ / "data" / "curated" / "modelos"
RUTA_MODELOS = RUTA_RAIZ / "models"
RUTA_DOCS = RUTA_RAIZ / "docs"
RUTA_FIG_MODELOS = RUTA_DOCS / "figuras" / "modelos"


def _guardar_contraste(clave: str, resultado: dict | None) -> None:
    """Guarda la significancia del modelo `clave` (cpd.modelos.significancia) y la resume en la consola."""
    sig.guardar(clave, resultado, RUTA_SALIDAS)
    if resultado:
        p = resultado.get("p_valor")
        texto_p = "—" if p is None else f"{p:.4f}"
        decision = "se usa la referencia" if resultado.get("usa_referencia") else "se usa el modelo"
        print(f"  significancia {clave}: {resultado['prueba']} frente a {resultado['referencia']}, p = {texto_p} → {decision}")
    else:
        print(f"  significancia {clave}: el elegido ya es una referencia ingenua o no hay referencia")


def _decision_cadena(contraste: dict | None, referencia: str) -> dict:
    """Regla «o significativo, o la referencia» en una cadena de modelos: contraste con la decisión tomada."""
    base = contraste or {
        "prueba": "Diebold-Mariano (HLN)", "referencia": referencia, "particion": "validacion", "n": None, "horizonte": 12,
        "estadistico": None, "p_valor": None, "mejora_pct": None, "significativo": False,
        "motivo": "No se puede contrastar con estos orígenes.",
    }
    return {**base, "candidato": "cadena de modelos elegidos", "usa_referencia": not base["significativo"]}


def _serie_publicada(reales: pd.Series, prevision: pd.DataFrame, decimales: int, n: int = 36, anual: bool = False) -> dict:
    """Historia (últimos `n` puntos reales) y previsión con su banda, en el formato de los gráficos de la web."""
    clave = "anio" if anual else "mes"
    fecha = (lambda v: int(v)) if anual else (lambda v: pd.Timestamp(v).strftime("%Y-%m"))  # noqa: E731
    redondeo = lambda v: None if v is None or pd.isna(v) else round(float(v), decimales)  # noqa: E731
    historia = reales.dropna().sort_index().iloc[-n:]
    return {
        "historia": [{clave: fecha(i), "valor": redondeo(v)} for i, v in historia.items()],
        "prevision": [
            {clave: fecha(f[clave]), "valor": redondeo(f["prevision"]), "inferior": redondeo(f.get("inferior")), "superior": redondeo(f.get("superior"))}
            for f in prevision.sort_values(clave).to_dict("records")
        ],
    }


def _contraste_cadena(detalle: pd.DataFrame, detalle_ref: pd.DataFrame, prevision: str, real: str, referencia: str) -> dict | None:
    """Diebold-Mariano de una cadena de modelos (la operación del CPD) frente a la misma cadena con las referencias."""
    claves = ["provincia", "origen"]
    largo = pd.concat([
        detalle[[*claves, prevision, real]].assign(modelo="cadena"),
        detalle_ref[[*claves, prevision, real]].assign(modelo="referencia"),
    ]).rename(columns={prevision: "prevision", real: "real"})
    resultado = sig.contraste_backtesting(largo, "cadena", referencia="referencia")
    if resultado:
        resultado["referencia"] = referencia
    return resultado


def _escribir(texto: str, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(texto, encoding="utf-8")
    print(f"  · {ruta.relative_to(RUTA_RAIZ).as_posix()}")


def _tablas_europa() -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tablas Silver `municipios_europa` y `cpd_europa`; si faltan, las construye con GISCO, el padrón y PeeringDB."""
    carpeta = RUTA_RAIZ / "data" / "curated" / "tablas"
    rutas = carpeta / "municipios_europa.csv", carpeta / "cpd_europa.csv"
    if not all(r.exists() for r in rutas):
        from cpd.fuentes import padron, peeringdb

        municipios, formas = fmun.tabla_municipios_europa(ruta_padron=padron.asegurar_fichero())
        cpd = fmun.asignar_cpd(municipios, formas, peeringdb.centros_de_datos_europa())
        carpeta.mkdir(parents=True, exist_ok=True)
        municipios.to_csv(rutas[0], index=False, encoding="utf-8")
        cpd.to_csv(rutas[1], index=False, encoding="utf-8")
    return pd.read_csv(rutas[0], keep_default_na=False, na_values=[""]), pd.read_csv(rutas[1], keep_default_na=False, na_values=[""])


def ejecutar_cpd_municipal() -> dict:
    """Entrena `cpd_municipal` con Europa, lo examina en España con los CPD de 2020-2026 y guarda el resultado."""
    municipios, cpd = _tablas_europa()
    pasada = fmun.historia(municipios, cpd, mmun.ORIGEN_EXAMEN)
    validacion = mmun.validar(pasada)
    contraste = validacion["contraste"]
    publicado = mmun.REFERENCIA if contraste is None or contraste["usa_referencia"] else validacion["elegido"]
    print(f"  elegido {validacion['elegido']} · publicado {publicado}")
    examen = mmun.examinar(pasada, publicado)
    actual = fmun.historia(municipios, cpd, max(fmun.CORTES_PADRON))
    clasificacion, modelo = mmun.clasificacion_actual(actual, publicado)

    RUTA_SALIDAS.mkdir(parents=True, exist_ok=True)
    validacion["metricas"].to_csv(RUTA_SALIDAS / "metricas_cpd_municipal.csv", index=False)
    examen["metricas"].to_csv(RUTA_SALIDAS / "examen_cpd_municipal.csv", index=False)
    examen["espana"].to_csv(RUTA_SALIDAS / "examen_cpd_municipal_espana.csv", index=False)
    examen["clasificacion"].to_csv(RUTA_SALIDAS / "confusion_cpd_municipal.csv", index=False)
    clasificacion.to_csv(RUTA_SALIDAS / "cpd_municipal_espana.csv", index=False)
    con_poblacion = actual.tabla
    resumen = {
        "generado_en": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        "modelo": publicado,
        "datos": {
            "municipios": int(len(con_poblacion)), "paises": int(con_poblacion["pais"].nunique()),
            "municipios_espana": int((con_poblacion["pais"] == mmun.PAIS_EXAMEN).sum()),
            "cpd": int(len(cpd)), "cpd_en_modelo": int(actual.altas(None, mmun.FIN_EXAMEN).sum()),
            "cpd_espana": int((cpd["pais"] == mmun.PAIS_EXAMEN).sum()),
            "municipios_con_cpd": int((actual.altas(None, mmun.FIN_EXAMEN) > 0).sum()),
            "filas_entrenamiento": int(len(pasada.tabla[pasada.tabla["pais"] != mmun.PAIS_EXAMEN]) * (mmun.ORIGEN_EXAMEN - mmun.PRIMER_ORIGEN)),
        },
        "periodos": {"entrenamiento": f"{mmun.PRIMER_ORIGEN + 1}-{mmun.ORIGEN_EXAMEN}", "validacion": f"{min(mmun.ORIGENES_VALIDACION) + 1}-{max(mmun.ORIGENES_VALIDACION) + 1}",
                     "examen": f"{mmun.ORIGEN_EXAMEN + 1}-{mmun.FIN_EXAMEN}"},
        "tope": mmun.TOPE_PUBLICADO,
        "metricas": json.loads(examen["metricas"].to_json(orient="records", double_precision=4)),
        "clasificacion_examen": json.loads(examen["clasificacion"].to_json(orient="records", double_precision=4)),
        "intervalos": json.loads(examen["intervalos"].to_json(orient="records", double_precision=2)),
        "aciertos": json.loads(examen["aciertos"][["codigo", "nombre", "poblacion", "cpd_2019", "altas", "puesto_modelo", "puesto_poblacion", "puesto_regla", "motivo"]].to_json(orient="records", double_precision=0)),
        "campus": json.loads(examen["campus"][["codigo", "nombre", "operador", "poblacion", "puesto_modelo", "puesto_poblacion"]].to_json(orient="records", double_precision=0)),
        "importancia": [] if examen["importancia"] is None else json.loads(examen["importancia"].to_json(orient="records", double_precision=2)),
        "clasificacion": json.loads(clasificacion.head(mmun.TOPE_PUBLICADO).to_json(orient="records", double_precision=3)),
    }
    (RUTA_SALIDAS / "cpd_municipal.json").write_text(json.dumps(resumen, ensure_ascii=False, indent=1), encoding="utf-8")
    _guardar_contraste("cpd_municipal", contraste)
    if modelo is not None:
        RUTA_MODELOS.mkdir(exist_ok=True)
        joblib.dump({"modelo": modelo, "columnas": mmun.candidatos()[publicado][1], "entrenado": dt.date.today().isoformat()}, RUTA_MODELOS / "cpd_municipal.joblib", compress=3)
    resultado = {"validacion": validacion, "examen": examen, "clasificacion": clasificacion, "resumen": resumen}
    figuras = {"examen": _figura_cpd_municipal(examen), "roc": _figura_roc_municipal(examen)}
    _escribir(informe.ficha_cpd_municipal(resultado, figuras, dt.date.today().strftime("%d/%m/%Y")), RUTA_DOCS / "modelos" / "cpd_municipal.md")
    return resultado


def _figura_cpd_municipal(examen: dict) -> str:
    """Examen en España: % de los CPD nuevos (2020-2026) que cae en los primeros N municipios de cada orden."""
    with plt.rc_context(ESTILO_FIGURAS):
        espana = examen["espana"]
        total, limite = espana["altas"].sum(), 200
        figura, eje = plt.subplots(figsize=(8.6, 4.6))
        eje.plot([0, limite], [0, 100 * limite / len(espana)], color=COLOR_GRIS, lw=1.6, ls=(0, (4, 3)), label="al azar")
        series = (("puesto_poblacion", "por población", COLOR_GRIS, 2), ("puesto_regla", "regla «donde ya hay CPD»", TINTA_2, 2),
                  ("puesto_modelo", "modelo (entrenado sin España)", COLOR_PREVISTO, 2.6))
        for columna, nombre, color, grosor in series:
            captura = 100 * espana.sort_values(columna)["altas"].cumsum().to_numpy()[:limite] / total
            eje.step(np.arange(limite + 1), np.r_[0, captura], where="post", color=color, lw=grosor, label=nombre)
        eje.axvline(mmun.TOPE_PUBLICADO, color=TINTA_3, lw=0.8)
        eje.set(xlim=(0, limite), ylim=(0, 100), xlabel=f"Municipios que se miran, en el orden de cada método (de {len(espana):,})".replace(",", "."),
                ylabel="% de los CPD nuevos de 2020-2026")
        eje.set_title(f"Los {int(total)} CPD nuevos de España: ¿en qué puesto estaba su municipio en 2019?")
        eje.legend(loc="lower right")
        RUTA_FIG_MODELOS.mkdir(parents=True, exist_ok=True)
        ruta = RUTA_FIG_MODELOS / "cpd_municipal_examen.png"
        figura.savefig(ruta, dpi=110, bbox_inches="tight")
        plt.close(figura)
    return ruta.relative_to(RUTA_RAIZ).as_posix()


def _figura_roc_municipal(examen: dict) -> str:
    """Examen en España como clasificador: matriz de confusión con los 50 primeros (izquierda) y curva ROC (derecha)."""
    with plt.rc_context(ESTILO_FIGURAS):
        espana = examen["espana"]
        con_alta = espana["altas"] > 0
        elegido = examen["clasificacion"].iloc[0]
        figura, (eje_m, eje_r) = plt.subplots(1, 2, figsize=(12, 4.8), gridspec_kw={"width_ratios": [1, 1.25]})
        matriz = np.array([[elegido["vp"], elegido["fn"]], [elegido["fp"], elegido["vn"]]], dtype=float)
        eje_m.imshow(np.array([[1, 0], [0, 1]]), cmap=ListedColormap(["#f6e3d8", "#d6e5f7"]), aspect="auto")
        for (i, j), texto in zip(((0, 0), (0, 1), (1, 0), (1, 1)), ("aciertos (VP)", "no los vio (FN, error II)", "falsas alarmas (FP, error I)", "bien descartados (VN)")):
            eje_m.text(j, i, f"{matriz[i, j]:,.0f}".replace(",", "."), ha="center", va="bottom", fontsize=17, fontweight="bold", color=TINTA)
            eje_m.text(j, i + 0.08, texto, ha="center", va="top", fontsize=8.5, color=TINTA_2)
        eje_m.set_xticks([0, 1], [f"entre los {mmun.TOPE_PUBLICADO} primeros", "fuera"])
        eje_m.set_yticks([0, 1], ["tuvo CPD nuevos", "no tuvo"])
        eje_m.grid(False)
        eje_m.set_title("Matriz de confusión (municipios de España, 2020-2026)")
        series = (("puesto_poblacion", "por población", COLOR_GRIS, 2), ("puesto_regla", "regla «donde ya hay CPD»", TINTA_2, 1.6), ("puesto_modelo", "modelo", COLOR_PREVISTO, 2.6))
        for columna, nombre, color, grosor in series:
            fpr, tpr, _ = roc_curve(con_alta, -espana[columna])
            eje_r.plot(fpr, tpr, color=color, lw=grosor, label=f"{nombre} (AUC {auc(fpr, tpr):.3f})".replace(".", ","))
        eje_r.plot([0, 1], [0, 1], color=TINTA_3, lw=1, ls=(0, (4, 3)), label="al azar (AUC 0,5)")
        eje_r.set(xlim=(-0.005, 1), ylim=(0, 1.01), xlabel="FPR: municipios sin CPD nuevos marcados por error", ylabel="TPR: municipios con CPD nuevos encontrados")
        eje_r.set_title("Curva ROC del examen")
        eje_r.legend(loc="lower right")
        figura.tight_layout(w_pad=3)
        RUTA_FIG_MODELOS.mkdir(parents=True, exist_ok=True)
        ruta = RUTA_FIG_MODELOS / "cpd_municipal_roc.png"
        figura.savefig(ruta, dpi=110, bbox_inches="tight")
        plt.close(figura)
    return ruta.relative_to(RUTA_RAIZ).as_posix()


def _redondear(valor, decimales: int = 3):
    """Redondea todos los números con decimales de un resultado anidado (para publicarlo en JSON)."""
    if isinstance(valor, dict):
        return {str(k): _redondear(v, decimales) for k, v in valor.items()}
    if isinstance(valor, (list, tuple)):
        return [_redondear(v, decimales) for v in valor]
    if isinstance(valor, (float, np.floating)):
        return None if not np.isfinite(valor) else round(float(valor), decimales)
    return valor


def _leer_tablas(nombres: tuple[str, ...]) -> dict[str, pd.DataFrame]:
    """Tablas Silver por nombre (`data/curated/tablas`), con los códigos como texto."""
    carpeta = RUTA_RAIZ / "data" / "curated" / "tablas"
    return {n: pd.read_csv(carpeta / f"{n}.csv", dtype={"codigo_provincia": str, "codigo_ccaa": str}) for n in nombres}


def _guardar_resumen(nombre: str, resumen: dict, **extra) -> dict:
    """Escribe `data/curated/modelos/<nombre>.json` con la fecha de generación y devuelve lo escrito."""
    RUTA_SALIDAS.mkdir(parents=True, exist_ok=True)
    datos = _redondear({"generado_en": dt.datetime.now().astimezone().isoformat(timespec="seconds"), **extra, **resumen})
    (RUTA_SALIDAS / f"{nombre}.json").write_text(json.dumps(datos, ensure_ascii=False, indent=1), encoding="utf-8")
    return datos


def ejecutar_precio_luz() -> dict:
    """Precio diario de la luz de 1 a 365 días con el mismo método, y lo que ahorra mover carga con él."""
    from cpd import simulator as simulador

    tablas = _leer_tablas(("precios_diarios", "gas_diario", "clima_diario", "provincias", "poblacion", "ccaa_generacion_tecnologia",
                           "generacion_nacional_detalle"))
    cpd = simulador.CPDParams()  # el CPD de referencia del proyecto
    consumo_diario = simulador.consumo_anual_mwh(cpd.potencia_ti_mw, cpd.factor_carga, cpd.pue) / 365
    resultado = mluz.ejecutar(mluz.construir_datos(tablas), consumo_diario, lambda texto: print(f"  {texto}"))
    resumen = _guardar_resumen("precio_luz", resultado["resumen"])
    resultado["metricas"].to_csv(RUTA_SALIDAS / "metricas_precio_luz.csv", index=False)
    resultado["semanas"].to_csv(RUTA_SALIDAS / "ahorro_precio_luz.csv", index=False)
    pd.concat([d.rename_axis("origen").reset_index().assign(horizonte_dias=h) for h, d in resultado["previsiones"].items()]).to_csv(
        RUTA_SALIDAS / "previsiones_precio_luz.csv", index=False)
    for dias in (1, 365):
        _guardar_contraste(f"precio_luz/{dias}", resultado["contrastes"][dias])
    _escribir(informe.ficha_precio_luz(resumen, resultado["metricas"], _figura_precio_luz(resumen), dt.date.today().strftime("%d/%m/%Y")),
              RUTA_DOCS / "modelos" / "precio_luz.md")
    return {**resultado, "resumen": resumen}


def ejecutar_sismico() -> dict:
    """Zonas de 25 km con terremotos de magnitud ≥ 3 en los 12 meses siguientes, examinadas en España."""
    from cpd.fuentes import provincias as fprov
    from cpd.fuentes import sismicidad

    ruta = RUTA_RAIZ / "data" / "curated" / "tablas" / "terremotos.csv"
    if not ruta.exists():  # se arma con lo ya descargado, sin red
        sismicidad.tabla_terremotos(sismicidad.terremotos(descargar=False)).to_csv(ruta, index=False, encoding="utf-8")
    tablas = _leer_tablas(("terremotos", "peligrosidad_sismica", "provincias"))
    resultado = msis.ejecutar(tablas["terremotos"], fprov.cargar_poligonos(), tablas["peligrosidad_sismica"], tablas["provincias"])
    resumen = _guardar_resumen("sismico", resultado["resumen"])
    resultado["metricas"].to_csv(RUTA_SALIDAS / "metricas_sismico.csv", index=False)
    resultado["celdas"].to_csv(RUTA_SALIDAS / "sismico_celdas.csv", index=False)
    resultado["provincias"].to_csv(RUTA_SALIDAS / "sismico_provincia.csv", index=False)
    _guardar_contraste("sismico", resultado["contraste"])
    _escribir(informe.ficha_sismico(resumen, resultado["contraste"], _figura_sismico(resumen), dt.date.today().strftime("%d/%m/%Y")),
              RUTA_DOCS / "modelos" / "sismico.md")
    return {**resultado, "resumen": resumen}


def _figura_precio_luz(resumen: dict) -> str:
    """Izquierda: acierto por plazo del modelo y de la mejor regla. Derecha: precio real y previsto, un día y un año antes."""
    with plt.rc_context(ESTILO_FIGURAS):
        figura, (eje_a, eje_s) = plt.subplots(1, 2, figsize=(13.5, 4.8), gridspec_kw={"width_ratios": [1, 1.35]})
        h = resumen["horizontes"]
        x = np.arange(len(h))
        eje_a.plot(x, [f["acierto_test"] for f in h], "o-", color=COLOR_PREVISTO, lw=2.4, ms=5, label="modelo")
        eje_a.plot(x, [f["regla_test"] for f in h], "o-", color=COLOR_GRIS, lw=2, ms=4, label="mejor regla sin entrenar")
        eje_a.axhline(85, color=TINTA_2, lw=1)
        eje_a.annotate("mínimo del proyecto: 85 %", (len(h) - 1, 85), xytext=(0, 4), textcoords="offset points", ha="right", fontsize=8, color=TINTA_2)
        eje_a.set_xticks(x, [str(f["dias"]) for f in h])
        eje_a.set(ylim=(0, 100), xlabel="Días vista", ylabel="Acierto en el año de prueba (%)")
        eje_a.set_title("El mismo método, cada vez más lejos")
        eje_a.legend(loc="lower left")
        s = pd.DataFrame(resumen["serie"]).assign(fecha=lambda d: pd.to_datetime(d["fecha"]))
        eje_s.plot(s["fecha"], s["real"], color=COLOR_REAL, lw=2, label="precio real")
        eje_s.plot(s["fecha"], s["dia"], color=COLOR_PREVISTO, lw=1.8, label="previsto el día antes")
        eje_s.plot(s["fecha"], s["anio"], color=TINTA_3, lw=1.8, ls=(0, (4, 3)), label="previsto un año antes")
        eje_s.set_ylim(bottom=0)
        eje_s.set_ylabel("€/MWh")
        eje_s.xaxis.set_major_locator(mdates.MonthLocator())
        eje_s.xaxis.set_major_formatter(mdates.DateFormatter("%m/%Y"))
        eje_s.set_title("Últimos 90 días: un día antes y un año antes")
        eje_s.legend(loc="upper left", ncols=3)
        figura.tight_layout(w_pad=3)
        RUTA_FIG_MODELOS.mkdir(parents=True, exist_ok=True)
        ruta = RUTA_FIG_MODELOS / "precio_luz_plazos.png"
        figura.savefig(ruta, dpi=110, bbox_inches="tight")
        plt.close(figura)
    return ruta.relative_to(RUTA_RAIZ).as_posix()


def _figura_sismico(resumen: dict) -> str:
    """Examen: probabilidad que el modelo dio a cada zona y los terremotos que llegaron después. Derecha: calibración."""
    with plt.rc_context(ESTILO_FIGURAS):
        figura, (eje_m, eje_c) = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.7, 1]})
        c = pd.DataFrame(resumen["celdas"], columns=["lat", "lon", "prueba", "hubo", "prevista"])
        e = pd.DataFrame(resumen["terremotos_prueba"], columns=["lat", "lon", "magnitud"])
        tonos = ListedColormap(["#eef3f9", "#cfe0f4", "#9cc2ec", "#5f9be0", "#2a78d6", "#134a8e"])
        tramo = np.digitize(c["prueba"], [2, 5, 10, 20, 40])
        mancha = eje_m.scatter(c["lon"], c["lat"], c=tramo, cmap=tonos, vmin=-0.5, vmax=5.5, marker="s", s=24, lw=0)
        eje_m.scatter(e["lon"], e["lat"], s=12 * (e["magnitud"] - 2) ** 2, facecolor="none", edgecolor=COLOR_PREVISTO, lw=1.4, label="terremoto de magnitud ≥ 3")
        eje_m.set_aspect(1 / np.cos(np.radians(40)))
        eje_m.grid(False)
        eje_m.set(xlabel="Longitud", ylabel="Latitud")
        eje_m.set_title(f"Examen: lo previsto con datos hasta {resumen['periodos']['validacion'][1]} y lo que pasó después")
        eje_m.legend(loc="lower right")
        barra = figura.colorbar(mancha, ax=eje_m, ticks=range(6), shrink=0.7)
        barra.ax.set_yticklabels(["< 2 %", "2-5 %", "5-10 %", "10-20 %", "20-40 %", "> 40 %"])
        k = resumen["calibracion"]
        x = np.arange(len(k))
        eje_c.bar(x - 0.2, [g["prevista_pct"] for g in k], 0.4, color=COLOR_PREVISTO, edgecolor=FONDO, label="lo que dijo el modelo")
        eje_c.bar(x + 0.2, [g["observada_pct"] for g in k], 0.4, color=COLOR_REAL, edgecolor=FONDO, label="lo que pasó")
        eje_c.set_xticks(x, [f"{g['desde_pct']}-{g['hasta_pct']} %" for g in k], fontsize=8)
        eje_c.set(xlabel="Zonas según la probabilidad que les dio el modelo", ylabel="Zonas con algún terremoto (%)")
        eje_c.set_title("¿Se puede creer la probabilidad?")
        eje_c.legend(loc="upper left")
        figura.tight_layout(w_pad=2)
        RUTA_FIG_MODELOS.mkdir(parents=True, exist_ok=True)
        ruta = RUTA_FIG_MODELOS / "sismico_examen.png"
        figura.savefig(ruta, dpi=110, bbox_inches="tight")
        plt.close(figura)
    return ruta.relative_to(RUTA_RAIZ).as_posix()


RUTA_FIG_PREVISIONES = RUTA_DOCS / "figuras" / "previsiones"

# Estilo de las figuras de previsiones: un solo eje Y por gráfico (nunca doble eje), rejilla fina, rótulos directos del
# último valor y colores comprobados con un validador de paletas sobre fondo claro (también para daltonismo).
# Real = azul y previsión = naranja en todas las figuras; los modelos que no se eligen, en gris.
COLOR_REAL = "#2a78d6"
COLOR_PREVISTO = "#eb6834"
COLOR_GRIS = "#b9b7b0"
TINTA, TINTA_2, TINTA_3 = "#0b0b0b", "#52514e", "#898781"
FONDO = "#fcfcfb"
ESTILO_FIGURAS = {
    "figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO,
    "axes.edgecolor": "#c3c2b7", "axes.linewidth": 0.8, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e1e0d9", "grid.linewidth": 0.6, "grid.linestyle": "-", "axes.axisbelow": True,
    "axes.titlesize": 10.5, "axes.titleweight": "bold", "axes.titlelocation": "left", "axes.titlecolor": TINTA, "axes.titlepad": 8,
    "axes.labelcolor": TINTA_2, "axes.labelsize": 9, "xtick.color": "#c3c2b7", "ytick.color": "#c3c2b7",
    "xtick.labelcolor": TINTA_2, "ytick.labelcolor": TINTA_2, "xtick.labelsize": 8, "ytick.labelsize": 8,
    "legend.frameon": False, "legend.fontsize": 8, "legend.labelcolor": TINTA_2, "lines.linewidth": 2, "lines.solid_capstyle": "round",
    "font.size": 9, "text.color": TINTA, "figure.titlesize": 12, "figure.titleweight": "bold",
}


def _con_estilo(funcion):
    """Dibuja las figuras de `funcion` con `ESTILO_FIGURAS` sin tocar el estilo del resto de figuras del proyecto."""

    @functools.wraps(funcion)
    def envuelta(*args, **kwargs):
        with plt.rc_context(ESTILO_FIGURAS):
            return funcion(*args, **kwargs)

    return envuelta


def _punto_final(eje: plt.Axes, x, y: float, texto: str, color: str, arriba: bool = False) -> None:
    """Punto al final de una serie (con anillo del color del fondo) y su valor rotulado a la derecha o encima."""
    eje.plot([x], [y], "o", ms=6.5, color=color, mec=FONDO, mew=1.8, zorder=6)
    desplazamiento, alineacion = ((-4, 9), "right") if arriba else ((8, 0), "left")
    eje.annotate(texto, (x, y), xytext=desplazamiento, textcoords="offset points", ha=alineacion, va="center", fontsize=8.5, fontweight="bold", color=TINTA, zorder=6)


def _rotulos_sin_choque(valores: list[float], hueco: float) -> list[float]:
    """Alturas para rotular varias líneas a la derecha sin que los textos se pisen (separación mínima `hueco`, en unidades del eje)."""
    posiciones = np.asarray(valores, dtype=float).copy()
    anterior = -np.inf
    for k in np.argsort(valores):
        posiciones[k] = max(posiciones[k], anterior + hueco)
        anterior = posiciones[k]
    return posiciones.tolist()


def _leyenda_previsiones(etiqueta_prevision: str) -> list:
    """Leyenda común de los gráficos pequeños: real, previsión e intervalo."""
    return [
        Line2D([], [], color=COLOR_REAL, lw=2, label="real"),
        Line2D([], [], color=COLOR_PREVISTO, lw=2, label=etiqueta_prevision),
        Patch(color=COLOR_PREVISTO, alpha=0.16, lw=0, label="intervalo 10-90 %"),
    ]


def _eje_anios(eje: plt.Axes) -> None:
    eje.xaxis.set_major_locator(mdates.YearLocator())
    eje.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))


def _guardar_figura(figura: plt.Figure, nombre: str) -> str:
    RUTA_FIG_PREVISIONES.mkdir(parents=True, exist_ok=True)
    ruta = RUTA_FIG_PREVISIONES / nombre
    figura.savefig(ruta, dpi=110, bbox_inches="tight")
    plt.close(figura)
    return ruta.relative_to(RUTA_RAIZ).as_posix()


@_con_estilo
def _figura_demanda(demanda: dict, serie: pd.DataFrame) -> dict[str, str]:
    """Figura 2: demanda de cada comunidad, últimos 3 años y 12 meses previstos con su intervalo."""
    nombre = lambda m: informe.NOMBRES_MODELO.get(m, m)  # noqa: E731

    fd_ = demanda["prevision"]
    codigos = sorted(fd_["serie"].unique())
    nombres_ccaa = serie.drop_duplicates("codigo_ccaa").set_index("codigo_ccaa")["ccaa"]
    figura, ejes = plt.subplots(4, 5, figsize=(17, 12))
    for eje, codigo in zip(ejes.flat, codigos):
        s = serie[serie["codigo_ccaa"] == codigo].set_index("mes")["demanda_mwh"].iloc[-36:] / 1e3
        p = fd_[fd_["serie"] == codigo]
        eje.fill_between(p["mes"], p["inferior"] / 1e3, p["superior"] / 1e3, color=COLOR_PREVISTO, alpha=0.16, lw=0)
        eje.plot(s.index, s.values, color=COLOR_REAL, lw=1.4)
        eje.plot([s.index[-1], *p["mes"]], [s.iloc[-1], *(p["prevision"] / 1e3)], color=COLOR_PREVISTO, lw=1.6)
        eje.set_title(nombres_ccaa.get(codigo, codigo), fontsize=9)
        _eje_anios(eje)
        eje.tick_params(labelsize=7)
    for eje in list(ejes.flat)[len(codigos):]:
        eje.axis("off")
    figura.suptitle("Demanda eléctrica por comunidad (GWh al mes): últimos 3 años y previsión a 1 año", x=0.01, ha="left")
    figura.legend(handles=_leyenda_previsiones(f"previsión ({nombre(demanda['resultado']['elegido'])})"), loc="upper right", ncols=3)
    figura.tight_layout(rect=(0, 0, 1, 0.97))
    return {"demanda": _guardar_figura(figura, "02_demanda_ccaa_1_anio.png")}


@_con_estilo
def _figuras_errores(paneles: list[tuple[str, dict, str, str]]) -> dict[str, str]:
    """Errores a 1 año de todos los candidatos, un panel por serie: por horizonte (figura 3, validación) y validación
    frente a test (figura 4). El modelo elegido va en naranja (fig. 3) o en negrita (fig. 4); el resto, en gris.

    Args:
        paneles: (nombre de la serie, resultado de `anual.evaluar`, columna de la métrica, etiqueta del eje).
    """
    figuras: dict[str, str] = {}
    nombre = lambda m: informe.NOMBRES_MODELO.get(m, m)  # noqa: E731
    filas = (len(paneles) + 1) // 2

    # 3. Error por horizonte (validación): el modelo elegido en naranja, el resto en gris y rotulados a la derecha.
    figura, ejes = plt.subplots(filas, 2, figsize=(13.5, 4.6 * filas), squeeze=False)
    for eje, (titulo, res, col, etiqueta) in zip(ejes.flat, paneles):
        ph = res["por_horizonte"].query("particion == 'validacion'")
        finales: dict[str, float] = {}
        for modelo, d in ph.groupby("modelo"):
            d = d.sort_values("horizonte_meses")
            elegido = modelo == res["elegido"]
            eje.plot(d["horizonte_meses"], d[col], lw=2.4 if elegido else 1.1, color=COLOR_PREVISTO if elegido else COLOR_GRIS, zorder=4 if elegido else 2)
            finales[str(modelo)] = float(d[col].iloc[-1])
        eje.set_ylim(bottom=0)
        bajo, alto = eje.get_ylim()
        for (modelo, valor), altura in zip(finales.items(), _rotulos_sin_choque(list(finales.values()), (alto - bajo) * 0.05)):
            elegido = modelo == res["elegido"]
            eje.annotate(nombre(modelo) + (" (elegido)" if elegido else ""), (12, valor), xytext=(12.35, altura), textcoords="data", va="center", fontsize=7.5, color=TINTA if elegido else TINTA_2, fontweight="bold" if elegido else "normal", annotation_clip=False, arrowprops={"arrowstyle": "-", "color": COLOR_GRIS, "lw": 0.6, "shrinkA": 0, "shrinkB": 2})
        eje.set_xlim(0.8, 12.2)
        eje.set_xlabel("Meses vista")
        eje.set_ylabel(etiqueta)
        eje.set_xticks(range(1, 13))
        eje.set_title(f"{titulo}: error por horizonte (validación)")
    for eje in list(ejes.flat)[len(paneles):]:
        eje.axis("off")
    figura.tight_layout(w_pad=6, h_pad=2.5)
    figuras["horizonte"] = _guardar_figura(figura, "03_error_por_horizonte.png")

    # 4. Comparación de modelos: validación frente a test (el elegido, en negrita).
    figura, ejes = plt.subplots(filas, 2, figsize=(13, 4.8 * filas), squeeze=False)
    for eje, (titulo, res, col, etiqueta) in zip(ejes.flat, paneles):
        tabla = res["metricas"].pivot(index="modelo", columns="particion", values=col).sort_values("validacion")
        x = np.arange(len(tabla))
        eje.bar(x - 0.2, tabla["validacion"], 0.4, color=COLOR_REAL, edgecolor=FONDO, lw=1, label="validación (48 orígenes)")
        eje.bar(x + 0.2, tabla["test"], 0.4, color=COLOR_PREVISTO, edgecolor=FONDO, lw=1, label="test (1 origen)")
        eje.set_xticks(x, [nombre(m) + (" (elegido)" if m == res["elegido"] else "") for m in tabla.index], rotation=35, ha="right", fontsize=7.5)
        for texto, modelo in zip(eje.get_xticklabels(), tabla.index):
            if modelo == res["elegido"]:
                texto.set_fontweight("bold")
                texto.set_color(TINTA)
        eje.set_ylabel(etiqueta)
        eje.legend(loc="upper left")
        eje.set_title(f"{titulo}: error de cada modelo a 1 año")
    for eje in list(ejes.flat)[len(paneles):]:
        eje.axis("off")
    figura.tight_layout(h_pad=2.5)
    figuras["modelos"] = _guardar_figura(figura, "04_comparacion_modelos.png")
    return figuras


def ejecutar_anual(panel: pd.DataFrame) -> dict:
    """Previsión a 1 año de la demanda, las reservas de agua, la temperatura y la generación renovable (`cpd.modelos.anual`),
    y los cálculos que las usan: cobertura renovable, operación del CPD e impacto en los recursos locales."""
    from cpd.fuentes.curado import CARPETA_TABLAS
    from cpd.modelos import anual

    # Demanda por comunidad.
    serie = preparar_serie_modelo(serie_demanda_ccaa(panel))
    candidatos_d = anual.candidatos_demanda(serie)
    origenes_d = anual.definir_origenes(serie[~serie["imputado"]].groupby("codigo_ccaa")["mes"].max().min())
    res_d = anual.evaluar(candidatos_d, anual.reales_demanda(serie), origenes_d, "mape_pct")
    prev_d = anual.prevision_final(candidatos_d, res_d, serie.groupby("codigo_ccaa")["mes"].max().to_dict())
    factores_d = anual.intervalo_media_anual(res_d).set_index("serie")
    print(f"  demanda: {res_d['elegido']} ({', '.join(res_d['miembros'])})")

    def error(res: dict, particion: str) -> float:
        m = res["metricas"]
        return float(m[(m["modelo"] == res["elegido"]) & (m["particion"] == particion)][res["metrica"]].iloc[0])

    mes = lambda t: pd.Timestamp(t).strftime("%Y-%m")  # noqa: E731
    salida = {
        "generado": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
        # Precio de la luz que entra en el VAN: solo datos reales (cpd.features.precio). El modelo diario va aparte.
        "precio": fprecio.resumen_precio_real(fprecio.serie_precio_mensual(pd.read_csv(CARPETA_TABLAS / "precios_diarios.csv"))),
        "demanda": {
            "modelo": res_d["elegido"], "miembros": res_d["miembros"], "metrica": "mape_pct", "unidad": "MWh",
            "error_validacion": error(res_d, "validacion"), "error_test": error(res_d, "test"),
            "ccaa": {},
        },
    }
    for codigo, grupo in serie.groupby("codigo_ccaa"):
        s = grupo.set_index("mes")["demanda_mwh"].sort_index()
        p = prev_d[prev_d["serie"] == codigo].sort_values("mes")
        total = float(p["prevision"].sum())
        salida["demanda"]["ccaa"][codigo] = {
            "nombre": grupo["ccaa"].iloc[0],
            "historia": [{"mes": mes(i), "valor": round(float(v), 0)} for i, v in s.iloc[-36:].items()],
            "prevision": [{"mes": mes(f.mes), "valor": round(f.prevision, 0), "inferior": round(f.inferior, 0), "superior": round(f.superior, 0)} for f in p.itertuples()],
            "hasta": mes(s.index.max()),
            "ultimos_12m": round(float(s.iloc[-12:].sum()), 0),
            "prevision_12m": round(total, 0),
            "prevision_12m_inferior": round(total * factores_d.loc[codigo, "factor_inferior"], 0),
            "prevision_12m_superior": round(total * factores_d.loc[codigo, "factor_superior"], 0),
        }

    # Reservas de agua por ámbito hidrográfico (1 año).
    reales_r = anual.series_reservas(pd.read_csv(CARPETA_TABLAS / "reservas_ambito_mensual.csv"))
    candidatos_r = anual.candidatos_reservas(reales_r)
    origenes_r = anual.definir_origenes(reales_r.groupby("serie")["mes"].max().min())
    res_r = anual.evaluar(candidatos_r, reales_r, origenes_r, "mae")
    prev_r = anual.prevision_final(candidatos_r, res_r, reales_r.groupby("serie")["mes"].max().to_dict())
    print(f"  reservas: {res_r['elegido']} ({', '.join(res_r['miembros'])})")
    salida["reservas"] = {
        "modelo": res_r["elegido"], "miembros": res_r["miembros"], "metrica": "mae", "unidad": "%",
        "error_validacion": error(res_r, "validacion"), "error_test": error(res_r, "test"), "ambitos": {},
    }
    for ambito, grupo in reales_r.groupby("serie"):
        s = grupo.set_index("mes")["real"].sort_index()
        p = prev_r[prev_r["serie"] == ambito].sort_values("mes")
        salida["reservas"]["ambitos"][ambito] = {
            "historia": [{"mes": mes(i), "valor": round(float(v), 1)} for i, v in s.iloc[-36:].items()],
            "prevision": [{"mes": mes(f.mes), "valor": round(f.prevision, 1), "inferior": round(max(f.inferior, 0), 1), "superior": round(min(f.superior, 100), 1)} for f in p.itertuples()],
        }

    # Temperatura media por provincia (1 año): es la que usa el PUE estimado (simulator.pue_estimado).
    clima = pd.read_csv(CARPETA_TABLAS / "clima_diario.csv", dtype={"codigo_provincia": str})
    reales_t = anual.series_temperatura(clima)
    candidatos_t = anual.candidatos_temperatura(reales_t)
    origenes_t = anual.definir_origenes(reales_t.groupby("serie")["mes"].max().min())
    res_t = anual.evaluar(candidatos_t, reales_t, origenes_t, "mae")
    # Intervalo aditivo (°C): la temperatura no tiene un cero natural, así que un error «relativo» no tiene sentido.
    prev_t = anual.prevision_final(candidatos_t, res_t, reales_t.groupby("serie")["mes"].max().to_dict(), aditivo=True)
    deltas_t = anual.intervalo_media_anual(res_t, aditivo=True).set_index("serie")
    nombres_prov = pd.read_csv(CARPETA_TABLAS / "provincias.csv", dtype={"codigo_provincia": str}).set_index("codigo_provincia")["provincia"]
    print(f"  temperatura: {res_t['elegido']} ({', '.join(res_t['miembros'])})")
    salida["temperatura"] = {
        "modelo": res_t["elegido"], "miembros": res_t["miembros"], "metrica": "mae", "unidad": "°C",
        "error_validacion": error(res_t, "validacion"), "error_test": error(res_t, "test"), "provincias": {},
    }
    for codigo, grupo in reales_t.groupby("serie"):
        s = grupo.set_index("mes")["real"].sort_index()
        p = prev_t[prev_t["serie"] == codigo].sort_values("mes")
        media = float(p["prevision"].mean())
        salida["temperatura"]["provincias"][codigo] = {
            "nombre": str(nombres_prov.get(codigo, codigo)),
            "historia": [{"mes": mes(i), "valor": round(float(v), 1)} for i, v in s.iloc[-36:].items()],
            "prevision": [{"mes": mes(f.mes), "valor": round(f.prevision, 1), "inferior": round(f.inferior, 1), "superior": round(f.superior, 1)} for f in p.itertuples()],
            "hasta": mes(s.index.max()),
            "media_12m_actual": round(float(s.iloc[-12:].mean()), 2),
            "media_prevista": round(media, 2),
            "media_inferior": round(media + float(deltas_t.loc[codigo, "factor_inferior"]), 2),
            "media_superior": round(media + float(deltas_t.loc[codigo, "factor_superior"]), 2),
        }

    # % renovable de la generación de cada comunidad: dato real, sin previsión (la previsión es la generación en MWh).
    generacion = pd.read_csv(CARPETA_TABLAS / "ccaa_generacion.csv", dtype={"codigo_ccaa": str})
    reales_v = anual.series_renovables(generacion)
    nombres_ccaa = pd.read_csv(CARPETA_TABLAS / "provincias.csv", dtype={"codigo_ccaa": str}).drop_duplicates("codigo_ccaa").set_index("codigo_ccaa")["ccaa"].to_dict()
    salida["renovables"] = {"unidad": "%", "ccaa": {}}
    for codigo, grupo in reales_v.groupby("serie"):
        s = grupo.set_index("mes")["real"].sort_index()
        salida["renovables"]["ccaa"][codigo] = {
            "nombre": str(nombres_ccaa.get(codigo, codigo)), "hasta": mes(s.index.max()), "media_12m_actual": round(float(s.iloc[-12:].mean()), 2),
            "historia": [{"mes": mes(i), "valor": round(float(v), 1)} for i, v in s.iloc[-36:].items()],
        }

    # Generación renovable por comunidad (MWh, 1 año) y cobertura renovable = generación renovable / demanda (%).
    # Más del 100 %: la comunidad genera en renovables más de lo que consume (energía verde de sobra para un CPD).
    reales_g = anual.series_generacion_renovable(generacion)
    reserva_nacional = fprecio.serie_reserva_nacional(pd.read_csv(CARPETA_TABLAS / "reservas_ambito_mensual.csv"))
    candidatos_g = anual.candidatos_renovables(reales_g, maximo=np.inf, con_log=True)
    # Mejora (18/11/2026): cada tecnología por separado (solar, eólica, hidráulica…) y sumadas (85,6 % en validación).
    if (CARPETA_TABLAS / "ccaa_generacion_tecnologia.csv").exists():
        tecnologias = pd.read_csv(CARPETA_TABLAS / "ccaa_generacion_tecnologia.csv", dtype={"codigo_ccaa": str})
        candidatos_g["suma_tecnologias"] = anual.candidato_suma_tecnologias(tecnologias)
        # Hidráulica prevista desde los embalses (18/11/2026): 85,6 % → 86,2 % en validación.
        candidatos_g["tecnologias_hidro_embalses"] = anual.candidato_tecnologias_hidro_embalses(tecnologias, reserva_nacional)
    origenes_g = anual.definir_origenes(reales_g.groupby("serie")["mes"].max().min())
    res_g = anual.evaluar(candidatos_g, reales_g, origenes_g, "mae")
    prev_g = anual.prevision_final(candidatos_g, res_g, reales_g.groupby("serie")["mes"].max().to_dict())
    acierto_anual_g = anual.acierto_media_anual(res_g)
    print(f"  generación renovable: {res_g['elegido']} ({', '.join(res_g['miembros'])})")
    salida["cobertura_renovable"] = {
        "modelo": res_g["elegido"], "miembros": res_g["miembros"], "metrica": "mae", "unidad": "MWh",
        "error_validacion": error(res_g, "validacion"), "error_test": error(res_g, "test"),
        "acierto_anual_validacion": round(acierto_anual_g["validacion"], 1), "acierto_anual_test": round(acierto_anual_g["test"], 1),
        "ccaa": {},
    }
    renovable_real = generacion.assign(mes=pd.to_datetime(generacion["fecha"]).dt.to_period("M").dt.to_timestamp())
    for codigo, d in salida["demanda"]["ccaa"].items():
        historia = renovable_real[(renovable_real["codigo_ccaa"] == codigo) & (renovable_real["mes"] <= reales_v["mes"].max())]
        renovable_12m = float(historia.sort_values("mes")["generacion_renovable_mwh"].iloc[-12:].sum()) if len(historia) >= 12 else None
        prevista = prev_g.loc[prev_g["serie"] == codigo, "prevision"]
        # Sin serie (Ceuta, siempre 0 MWh renovables): la previsión es 0, no un dato ausente.
        renovable_prevista = float(prevista.sum()) if len(prevista) else (0.0 if renovable_12m == 0 else None)
        cobertura = lambda r, dem: round(100 * r / dem, 1) if r is not None and dem else None  # noqa: E731
        salida["cobertura_renovable"]["ccaa"][codigo] = {
            "nombre": d["nombre"],
            "renovable_12m_mwh": None if renovable_12m is None else round(renovable_12m, 0),
            "renovable_prevista_mwh": None if renovable_prevista is None else round(renovable_prevista, 0),
            "demanda_12m_mwh": d["ultimos_12m"], "demanda_prevista_mwh": d["prevision_12m"],
            "cobertura_actual_pct": cobertura(renovable_12m, d["ultimos_12m"]),
            "cobertura_prevista_pct": cobertura(renovable_prevista, d["prevision_12m"]),
        }
        serie_g = reales_g[reales_g["serie"] == codigo].set_index("mes")["real"]
        if len(serie_g):  # serie mensual de la generación renovable (MWh) para el gráfico de la ficha del modelo
            salida["cobertura_renovable"]["ccaa"][codigo].update(_serie_publicada(serie_g, prev_g[prev_g["serie"] == codigo], 0))

    # Operación del CPD de referencia a 1 año (objetivo A3): temperatura prevista → PUE → consumo. Las
    # emisiones usan el % renovable real de los últimos 12 meses.
    from cpd import simulator as simulador
    from cpd.config import cargar_settings
    from cpd.fuentes.embalses import AMBITO_POR_PROVINCIA
    from cpd.modelos import operacion

    ajustes = cargar_settings()
    validos = {f.name for f in dataclasses.fields(simulador.CPDParams)}
    params = simulador.CPDParams(**{k: v for k, v in ajustes.get("cpd_por_defecto", {}).items() if k in validos})
    factor_emision = float(ajustes["precios"]["factor_emision_t_mwh"])
    ccaa_de = pd.read_csv(CARPETA_TABLAS / "provincias.csv", dtype={"codigo_provincia": str, "codigo_ccaa": str}).set_index("codigo_provincia")["codigo_ccaa"].to_dict()
    bt_op = operacion.backtesting(res_t, params)
    pct_renovable = {c: v["media_12m_actual"] for c, v in salida["renovables"]["ccaa"].items()}
    tabla_op = operacion.prevision(salida["temperatura"]["provincias"], pct_renovable, ccaa_de, params, factor_emision)
    print(f"  operación del CPD: consumo {bt_op['acierto_consumo']:.1f} % ({bt_op['origenes']} orígenes)")
    salida["operacion"] = {
        "cpd": {"potencia_ti_mw": params.potencia_ti_mw, "factor_carga": params.factor_carga, "tipo_refrigeracion": params.tipo_refrigeracion},
        "factor_emision_t_mwh": factor_emision,
        "acierto_consumo": round(bt_op["acierto_consumo"], 1),
        "origenes": bt_op["origenes"], "provincias": {},
    }
    for f in tabla_op.itertuples():
        ambito = AMBITO_POR_PROVINCIA.get(f.codigo_provincia)
        p_res = prev_r[prev_r["serie"] == ambito].sort_values("prevision") if ambito else prev_r.iloc[0:0]
        salida["operacion"]["provincias"][f.codigo_provincia] = {
            "pue_actual": round(f.pue_actual, 3), "pue_previsto": round(f.pue_previsto, 3),
            "consumo_actual_mwh": round(f.consumo_mwh_actual, 0), "consumo_previsto_mwh": round(f.consumo_mwh_previsto, 0),
            "emisiones_actual_t": round(f.emisiones_t_actual, 0), "emisiones_previsto_t": round(f.emisiones_t_previsto, 0),
            "agua_m3": round(f.agua_m3_previsto, 0),
            "reserva_minima_prevista_pct": round(float(p_res["prevision"].iloc[0]), 1) if len(p_res) else None,
            "mes_reserva_minima": mes(p_res["mes"].iloc[0]) if len(p_res) else None,
        }
    bt_op["detalle"].to_csv(RUTA_SALIDAS / "operacion_backtesting.csv", index=False)
    # Regla «o significativo, o la referencia» sobre la cadena entera: la misma cadena con la referencia ingenua de la
    # temperatura. Si la cadena elegida no la supera, se publica la operación con el clima del último año (que es lo que da
    # esa referencia para la media de 12 meses).
    ref_t = sig.referencia_de(res_t["predicciones"]["modelo"].unique(), None)
    bt_ref = operacion.backtesting({**res_t, "elegido": ref_t}, params)
    nombre_ref_op = f"{ref_t} (temperatura)"
    decision_op = _decision_cadena(_contraste_cadena(
        bt_op["detalle"], bt_ref["detalle"], "consumo_prev_mwh", "consumo_real_mwh", nombre_ref_op), nombre_ref_op)
    if decision_op["usa_referencia"]:
        for v in salida["operacion"]["provincias"].values():
            v.update(pue_previsto=v["pue_actual"], consumo_previsto_mwh=v["consumo_actual_mwh"], emisiones_previsto_t=v["emisiones_actual_t"])
        salida["operacion"].update(acierto_consumo=round(bt_ref["acierto_consumo"], 1), usa_referencia=True)
    _guardar_contraste("operacion", decision_op)
    tabla_op.to_csv(RUTA_SALIDAS / "operacion_cpd_provincia.csv", index=False)

    # Impacto del CPD sobre los recursos locales (P2): electricidad, red y agua de su comunidad, con datos reales.
    from cpd import impacto_local

    pob = pd.read_csv(CARPETA_TABLAS / "poblacion.csv", dtype={"codigo_provincia": str})
    pob = pob[pob["anio"] == pob["anio"].max()].assign(ccaa=lambda d: d["codigo_provincia"].map(ccaa_de)).groupby("ccaa")["poblacion"].sum()
    pob.loc[impacto_local.CODIGO_CEUTA_MELILLA] = pob.get("18", 0.0) + pob.get("19", 0.0)
    tabla_imp = impacto_local.impacto_provincias(
        salida["operacion"]["provincias"], salida["demanda"]["ccaa"],
        pd.read_csv(CARPETA_TABLAS / "capacidad_ccaa.csv", dtype={"codigo_ccaa": str}),
        pd.read_csv(CARPETA_TABLAS / "agua_ccaa.csv", dtype={"codigo_ccaa": str}), pob, ccaa_de, params,
    )
    salida["impacto_local"] = {
        "anio_agua": int(tabla_imp["anio_agua"].max()),
        "provincias": {
            f.codigo_provincia: {
                "pct_demanda_ccaa": round(f.pct_demanda_ccaa, 2), "habitantes_eq_electricidad": round(f.habitantes_eq_electricidad, -2),
                "potencia_pico_mw": round(f.potencia_pico_mw, 1),
                "pct_capacidad_disponible": None if pd.isna(f.pct_capacidad_disponible) else round(f.pct_capacidad_disponible, 0),
                "sin_capacidad_libre": bool(f.sin_capacidad_libre),
                "capacidad_disponible_mw": None if pd.isna(f.capacidad_disponible_mw) else round(f.capacidad_disponible_mw, 0),
                "pct_agua_ccaa": round(f.pct_agua_ccaa, 3), "habitantes_eq_agua": round(f.habitantes_eq_agua, -1),
            }
            for f in tabla_imp.itertuples()
        },
    }
    tabla_imp.to_csv(RUTA_SALIDAS / "impacto_local_provincia.csv", index=False)

    # Atracción empresarial (E42): sociedades mercantiles creadas en los últimos 12 meses por provincia (INE), dato real.
    if (CARPETA_TABLAS / "sociedades_provincia.csv").exists():
        from cpd import indicador_empresas

        pob_prov = pd.read_csv(CARPETA_TABLAS / "poblacion.csv", dtype={"codigo_provincia": str})
        pob_prov = pob_prov[pob_prov["anio"] == pob_prov["anio"].max()].set_index("codigo_provincia")["poblacion"]
        tabla_e = indicador_empresas.indicador(pd.read_csv(CARPETA_TABLAS / "sociedades_provincia.csv", dtype={"codigo_provincia": str}), pob_prov)
        salida["empresas"] = {
            "hasta": str(tabla_e["hasta"].max()),
            "provincias": {
                f.codigo_provincia: {"ultimos_12m": round(f.ultimos_12m, 0), "por_10000_hab": round(f.por_10000_hab, 1), "cambio_pct": None if pd.isna(f.cambio_pct) else round(f.cambio_pct, 1)}
                for f in tabla_e.itertuples()
            },
        }
        tabla_e.to_csv(RUTA_SALIDAS / "atraccion_empresarial_provincia.csv", index=False)

    # Control de acierto de los modelos de la previsión a 1 año (100 − WAPE, ver cpd.modelos.metricas).
    for clave, res in (("demanda", res_d), ("reservas", res_r), ("temperatura", res_t), ("cobertura_renovable", res_g)):
        m = res["metricas"].query("modelo == @res['elegido']").set_index("particion")
        salida[clave]["acierto_validacion"] = round(float(m.loc["validacion", "acierto_pct"]), 1)
        salida[clave]["acierto_test"] = round(float(m.loc["test", "acierto_pct"]), 1)

    RUTA_SALIDAS.mkdir(parents=True, exist_ok=True)
    (RUTA_SALIDAS / "previsiones_1_anio.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    for nombre_res, res in (("demanda", res_d), ("reservas", res_r), ("temperatura", res_t), ("generacion_renovable", res_g)):
        res["metricas"].to_csv(RUTA_SALIDAS / f"anual_metricas_{nombre_res}.csv", index=False)
        res["por_horizonte"].to_csv(RUTA_SALIDAS / f"anual_por_horizonte_{nombre_res}.csv", index=False)
        _guardar_contraste(f"anual/{nombre_res}", res["contraste"])
    prev_g.to_csv(RUTA_SALIDAS / "anual_prevision_generacion_renovable.csv", index=False)
    pd.DataFrame.from_dict(salida["cobertura_renovable"]["ccaa"], orient="index").rename_axis("codigo_ccaa").to_csv(RUTA_SALIDAS / "cobertura_renovable_ccaa.csv")
    prev_d.to_csv(RUTA_SALIDAS / "anual_prevision_demanda.csv", index=False)
    prev_r.to_csv(RUTA_SALIDAS / "anual_prevision_reservas.csv", index=False)
    prev_t.to_csv(RUTA_SALIDAS / "anual_prevision_temperatura.csv", index=False)

    demanda = {"resultado": res_d, "prevision": prev_d, "resumen": salida["demanda"], "serie": serie}
    reservas = {"resultado": res_r, "prevision": prev_r, "reales": reales_r, "resumen": salida["reservas"]}
    temperatura = {"resultado": res_t, "prevision": prev_t, "reales": reales_t, "resumen": salida["temperatura"]}
    cobertura = {"resultado": res_g, "prevision": prev_g, "resumen": salida["cobertura_renovable"]}
    operacion_res = {"backtesting": bt_op, "tabla": tabla_op, "resumen": salida["operacion"], "nombres": salida["temperatura"]["provincias"]}
    impacto_res = {"tabla": tabla_imp, "resumen": salida["impacto_local"], "nombres_ccaa": nombres_ccaa, "nombres": salida["temperatura"]["provincias"]}
    figuras = _figura_demanda(demanda, serie)
    figuras.update(_figuras_reservas(reservas))
    figuras.update(_figuras_temperatura(temperatura))
    figuras.update(_figura_cobertura(cobertura))
    figuras.update(_figura_operacion(operacion_res))
    figuras["impacto"] = _figura_impacto(impacto_res)
    # MAE de la generación renovable en GWh para que el eje sea legible.
    en_gwh = {k: (v.assign(mae=v["mae"] / 1e3) if k in ("metricas", "por_horizonte") else v) for k, v in res_g.items()}
    figuras.update(
        _figuras_errores(
            [
                ("Demanda por comunidad", res_d, "mape_pct", "MAPE (%)"),
                ("Reservas de agua por ámbito", res_r, "mae", "MAE (puntos de reserva, %)"),
                ("Temperatura por provincia", res_t, "mae", "MAE (°C)"),
                ("Generación renovable por comunidad", en_gwh, "mae", "MAE (GWh al mes)"),
            ]
        )
    )
    return {
        "demanda": demanda, "reservas": reservas, "temperatura": temperatura, "cobertura": cobertura, "operacion": operacion_res, "impacto": impacto_res,
        "figuras": figuras, "json": salida,
    }


@_con_estilo
def _figura_impacto(impacto_res: dict) -> str:
    """Figura 17: impacto del CPD de referencia por comunidad (media de sus provincias): % de la demanda
    eléctrica, % de la capacidad de acceso libre de la red y % del agua distribuida."""
    tabla = impacto_res["tabla"].copy()
    por_ccaa = tabla.groupby("codigo_ccaa").agg(
        demanda=("pct_demanda_ccaa", "mean"), red=("pct_capacidad_disponible", "mean"), agua=("pct_agua_ccaa", "mean"),
        sin_red=("sin_capacidad_libre", "any"), disponible=("capacidad_disponible_mw", "first"),
    )
    por_ccaa["nombre"] = por_ccaa.index.map(lambda c: impacto_res["nombres_ccaa"].get(c, c))
    por_ccaa = por_ccaa.sort_values("demanda")
    y = np.arange(len(por_ccaa))
    coma = lambda v, d=1: f"{v:.{d}f}".replace(".", ",")  # noqa: E731
    figura, ejes = plt.subplots(1, 3, figsize=(16, 0.42 * len(por_ccaa) + 2.4), sharey=True)
    paneles = (
        ("demanda", "(a) % de la demanda eléctrica de su comunidad", 20, 1),
        ("red", "(b) % de la capacidad de acceso libre de la red (REE)", 100, 0),
        ("agua", "(c) % del agua distribuida en su comunidad (INE)", 2, 2),
    )
    for eje, (col, titulo, tope, dec) in zip(ejes, paneles):
        valores = por_ccaa[col]
        eje.barh(y, valores.clip(upper=tope).fillna(0), 0.62, color=COLOR_PREVISTO, edgecolor=FONDO, lw=1)
        for yi, (v, sin_red, disp) in enumerate(zip(valores, por_ccaa["sin_red"], por_ccaa["disponible"])):
            if col == "red" and sin_red:
                texto = "0 MW libres: no cabe"
            elif col == "red" and pd.isna(disp):
                texto = "sin dato"
            elif pd.isna(v):
                texto = "sin dato"
            else:
                texto = coma(v, dec) + " %" + (" ▸" if v > tope else "")
            eje.annotate(texto, (min(v, tope) if pd.notna(v) else 0, yi), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7.5, color=TINTA_2)
        eje.set_xlim(0, tope * 1.32)
        eje.xaxis.set_major_formatter(lambda x, _: f"{x:g}".replace(".", ","))
        eje.set_title(titulo, fontsize=9.5, loc="left")
        eje.grid(False)
        eje.grid(axis="x")
    ejes[0].set_yticks(y, por_ccaa["nombre"], fontsize=8.5)
    ejes[0].annotate("▸ se sale de la escala", (0, -0.06), xycoords="axes fraction", fontsize=7.5, color=TINTA_3)
    cpd = impacto_res["resumen"]
    figura.suptitle(
        f"Impacto del CPD de referencia sobre los recursos de su comunidad (datos reales de los últimos 12 meses; agua: INE {cpd['anio_agua']})",
        x=0.01, ha="left",
    )
    figura.tight_layout(rect=(0, 0, 1, 0.95))
    return _guardar_figura(figura, "17_impacto_local.png")


@_con_estilo
def _figuras_reservas(reservas: dict) -> dict[str, str]:
    """Reserva de cada ámbito: últimos 3 años y previsión a 1 año con su intervalo."""
    reales, prev = reservas["reales"], reservas["prevision"]
    ambitos = sorted(prev["serie"].unique())
    figura, ejes = plt.subplots(4, 4, figsize=(16, 12), sharey=True)
    for eje, ambito in zip(ejes.flat, ambitos):
        s = reales[reales["serie"] == ambito].set_index("mes")["real"].iloc[-36:]
        p = prev[prev["serie"] == ambito]
        eje.fill_between(p["mes"], p["inferior"].clip(0, 100), p["superior"].clip(0, 100), color=COLOR_PREVISTO, alpha=0.16, lw=0)
        eje.plot(s.index, s.values, color=COLOR_REAL, lw=1.4)
        eje.plot([s.index[-1], *p["mes"]], [s.iloc[-1], *p["prevision"]], color=COLOR_PREVISTO, lw=1.6)
        eje.set_title(ambito, fontsize=9)
        eje.set_ylim(0, 100)
        _eje_anios(eje)
        eje.tick_params(labelsize=7)
    for eje in list(ejes.flat)[len(ambitos):]:
        eje.axis("off")
    elegido = informe.NOMBRES_MODELO.get(reservas["resultado"]["elegido"], reservas["resultado"]["elegido"])
    figura.suptitle("Reserva de los embalses por ámbito (% de la capacidad): últimos 3 años y previsión a 1 año", x=0.01, ha="left")
    figura.legend(handles=_leyenda_previsiones(f"previsión ({elegido})"), loc="upper right", ncols=3)
    figura.tight_layout(rect=(0, 0, 1, 0.97))
    return {"reservas": _guardar_figura(figura, "06_reservas_ambitos_1_anio.png")}


@_con_estilo
def _figuras_temperatura(temperatura: dict) -> dict[str, str]:
    """Temperatura por provincia: media de los próximos 12 meses frente a la del último año (figura 9, las 52) y serie
    mensual de las 4 provincias más frías y las 4 más cálidas según la previsión (figura 10)."""
    resumen = temperatura["resumen"]
    provincias = pd.DataFrame.from_dict(resumen["provincias"], orient="index").sort_values("media_prevista")
    elegido = informe.NOMBRES_MODELO.get(resumen["modelo"], resumen["modelo"])
    figuras: dict[str, str] = {}

    # 9. Las 52 provincias: punto azul = último año real, punto naranja = previsión, línea = intervalo 10-90 %.
    figura, eje = plt.subplots(figsize=(8.5, 11.5))
    y = np.arange(len(provincias))
    eje.hlines(y, provincias["media_inferior"], provincias["media_superior"], color=COLOR_PREVISTO, alpha=0.35, lw=3.2, label="intervalo 10-90 % de la previsión")
    eje.plot(provincias["media_12m_actual"], y, "o", ms=5, color=COLOR_REAL, mec=FONDO, mew=1.2, label="últimos 12 meses (real)", zorder=4)
    eje.plot(provincias["media_prevista"], y, "o", ms=5.5, color=COLOR_PREVISTO, mec=FONDO, mew=1.2, label=f"próximos 12 meses ({elegido})", zorder=5)
    eje.set_yticks(y, provincias["nombre"], fontsize=7.2)
    eje.set_ylim(-0.8, len(provincias) - 0.2)
    eje.grid(False)
    eje.grid(axis="x")
    eje.set_xlabel("Temperatura media anual (°C)")
    eje.set_title("Temperatura media por provincia: último año y previsión de los próximos 12 meses", pad=28)
    eje.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=3, fontsize=7.5)
    figuras["temperatura"] = _guardar_figura(figura, "09_temperatura_provincias_1_anio.png")

    # 10. Serie mensual de las 4 más frías y las 4 más cálidas (criterio: media prevista).
    reales, prev = temperatura["reales"], temperatura["prevision"]
    elegidas = [*provincias.index[:4], *provincias.index[-4:]]
    figura, ejes = plt.subplots(2, 4, figsize=(16, 6.4), sharey=True)
    for eje, codigo in zip(ejes.flat, elegidas):
        s = reales[reales["serie"] == codigo].set_index("mes")["real"].iloc[-36:]
        p = prev[prev["serie"] == codigo]
        eje.fill_between(p["mes"], p["inferior"], p["superior"], color=COLOR_PREVISTO, alpha=0.16, lw=0)
        eje.plot(s.index, s.values, color=COLOR_REAL, lw=1.4)
        eje.plot([s.index[-1], *p["mes"]], [s.iloc[-1], *p["prevision"]], color=COLOR_PREVISTO, lw=1.6)
        eje.set_title(f"{provincias.loc[codigo, 'nombre']} · {provincias.loc[codigo, 'media_prevista']:.1f} °C".replace(".", ","), fontsize=9)
        _eje_anios(eje)
        eje.tick_params(labelsize=7)
    ejes[0, 0].set_ylabel("°C (media del mes)")
    ejes[1, 0].set_ylabel("°C (media del mes)")
    figura.suptitle("Temperatura media mensual: las 4 provincias más frías (arriba) y las 4 más cálidas (abajo) según la previsión", x=0.01, ha="left")
    figura.legend(handles=_leyenda_previsiones(f"previsión ({elegido})"), loc="upper right", ncols=3)
    figura.tight_layout(rect=(0, 0, 1, 0.95))
    figuras["temperatura_mensual"] = _guardar_figura(figura, "10_temperatura_mensual.png")
    return figuras


@_con_estilo
def _figura_operacion(operacion_res: dict) -> dict[str, str]:
    """Figura 14: emisiones del CPD de referencia por provincia, último año y próximos 12 meses (t CO2/año)."""
    tabla = operacion_res["tabla"].copy()
    tabla["nombre"] = tabla["codigo_provincia"].map(lambda c: operacion_res["nombres"].get(c, {}).get("nombre", c))
    tabla = tabla.sort_values("emisiones_t_previsto")
    figura, eje = plt.subplots(figsize=(9, 11.5))
    y = np.arange(len(tabla))
    eje.hlines(y, 0, tabla["emisiones_t_previsto"] / 1e3, color=COLOR_PREVISTO, alpha=0.35, lw=3)
    eje.plot(tabla["emisiones_t_actual"] / 1e3, y, "o", ms=5, color=COLOR_REAL, mec=FONDO, mew=1.2, label="último año (real)", zorder=4)
    eje.plot(tabla["emisiones_t_previsto"] / 1e3, y, "o", ms=5.5, color=COLOR_PREVISTO, mec=FONDO, mew=1.2, label="próximos 12 meses (previsto)", zorder=5)
    eje.set_yticks(y, tabla["nombre"], fontsize=7.2)
    eje.set_ylim(-0.8, len(tabla) - 0.2)
    eje.set_xlim(left=0)
    eje.grid(False)
    eje.grid(axis="x")
    cpd = operacion_res["resumen"]["cpd"]
    eje.set_xlabel(f"Miles de t CO2 al año (CPD de {cpd['potencia_ti_mw']:.0f} MW de TI con el mix de generación de su comunidad)")
    eje.set_title("Emisiones del CPD de referencia por provincia: último año y previsión", pad=28)
    eje.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=2, fontsize=7.5)
    return {"operacion": _guardar_figura(figura, "14_operacion_cpd_emisiones.png")}


@_con_estilo
def _figura_cobertura(cobertura: dict) -> dict[str, str]:
    """Figura 13: cobertura renovable de cada comunidad (generación renovable / demanda, %), último año y previsión."""
    ccaa = pd.DataFrame.from_dict(cobertura["resumen"]["ccaa"], orient="index").dropna(subset=["cobertura_prevista_pct"])
    ccaa = ccaa.sort_values("cobertura_prevista_pct")
    elegido = informe.NOMBRES_MODELO.get(cobertura["resumen"]["modelo"], cobertura["resumen"]["modelo"])
    figura, eje = plt.subplots(figsize=(9.5, 6.4))
    y = np.arange(len(ccaa))
    eje.barh(y - 0.19, ccaa["cobertura_actual_pct"], 0.38, color=COLOR_REAL, edgecolor=FONDO, lw=1, label="últimos 12 meses (real)")
    eje.barh(y + 0.19, ccaa["cobertura_prevista_pct"], 0.38, color=COLOR_PREVISTO, edgecolor=FONDO, lw=1, label=f"próximos 12 meses ({elegido})")
    for yi, valor in zip(y + 0.19, ccaa["cobertura_prevista_pct"]):
        eje.annotate(f"{valor:.0f} %", (valor, yi), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7, color=TINTA_2)
    eje.axvline(100, color=TINTA_2, lw=1, ls=(0, (4, 3)))
    eje.annotate("100 %: genera en renovables lo mismo que consume", (100, 1), xycoords=("data", "axes fraction"), xytext=(4, -10), textcoords="offset points", fontsize=7.5, color=TINTA_2)
    eje.set_yticks(y, ccaa["nombre"], fontsize=8)
    eje.grid(False)
    eje.grid(axis="x")
    eje.set_xlabel("Generación renovable / demanda de la comunidad (%)")
    eje.set_title("Cobertura renovable por comunidad: cuánta energía renovable genera frente a la que consume", pad=24)
    eje.legend(loc="lower left", bbox_to_anchor=(0, 1.0), ncols=2, fontsize=7.5)
    return {"cobertura": _guardar_figura(figura, "13_cobertura_renovable_ccaa.png")}


@_con_estilo
def ejecutar_estacionariedad(panel: pd.DataFrame) -> dict:
    """Estacionariedad de la demanda por comunidad en nivel, log y diferencias (técnicas de clase I51 e I52)."""
    from cpd.fuentes.curado import CARPETA_TABLAS
    from cpd.modelos import estacionariedad as est

    serie = preparar_serie_modelo(serie_demanda_ccaa(panel))
    series = est.series_demanda(serie)
    resumen = est.resumen_series(series)
    nombres = pd.read_csv(CARPETA_TABLAS / "provincias.csv", dtype={"codigo_ccaa": str}).drop_duplicates("codigo_ccaa").set_index("codigo_ccaa")["ccaa"].to_dict()
    resumen["comunidad"] = resumen["serie"].map(nombres)
    por_forma = resumen.groupby("forma", sort=False).agg(
        estacionarias=("estacionaria", "sum"), series=("estacionaria", "size"), p_mediana=("p_adf", "median"),
        deriva_mediana=("deriva_media", "median"), ratio_varianza_mediano=("ratio_varianza", "median"),
    ).reset_index()
    print("  " + "; ".join(f"{f.forma}: {f.estacionarias}/{f.series} estacionarias (p mediano {f.p_mediana:.2f})" for f in por_forma.itertuples()))
    resumen.to_csv(RUTA_SALIDAS / "estacionariedad_demanda.csv", index=False)
    ejemplo = "13"
    datos = {"resumen": resumen, "por_forma": por_forma, "ejemplo": ejemplo, "nombre_ejemplo": nombres.get(ejemplo, ejemplo), "serie_ejemplo": series[ejemplo]}
    return {**datos, "figura": _figura_estacionariedad(datos)}


@_con_estilo
def _figura_estacionariedad(datos: dict) -> str:
    """Figura 21: la demanda de una comunidad en sus cuatro formas, con la media anual (naranja) ± una desviación."""
    from cpd.modelos import estacionariedad as est

    formas = est.transformar(datos["serie_ejemplo"])
    mv = est.media_varianza_por_anio(datos["serie_ejemplo"])
    r = datos["resumen"].set_index(["serie", "forma"])
    titulos = {"nivel": "Nivel (GWh)", "log": "Logaritmo", "dif_estacional_log": "Diferencia estacional Δ₁₂ log", "dif_doble_log": "Doble diferencia Δ₁ Δ₁₂ log"}
    figura, ejes = plt.subplots(2, 2, figsize=(14, 7.2))
    for eje, (forma, s) in zip(ejes.flat, formas.items()):
        m = mv[mv["forma"] == forma].copy()
        if forma == "nivel":  # MWh → GWh para que el eje sea legible
            s = s / 1e3
            m[["media", "desviacion"]] = m[["media", "desviacion"]] / 1e3
        inicio = pd.to_datetime(m["anio"].astype(str) + "-01-01")
        fin = pd.to_datetime(m["anio"].astype(str) + "-12-31")
        for a, b, media, desv in zip(inicio, fin, m["media"], m["desviacion"]):
            eje.fill_between([a, b], media - desv, media + desv, color=COLOR_PREVISTO, alpha=0.12, lw=0)
            eje.plot([a, b], [media, media], color=COLOR_PREVISTO, lw=1.8)
        eje.plot(s.index, s.values, color=COLOR_REAL, lw=1.1)
        p = float(r.loc[(datos["ejemplo"], forma), "p_adf"])
        estado = "estacionaria" if p < 0.05 else "no estacionaria"
        eje.set_title(f"{titulos[forma]} · ADF p = {p:.3f} ({estado})".replace(".", ",", 1) if p >= 0.001 else f"{titulos[forma]} · ADF p < 0,001 ({estado})", fontsize=9.5, loc="left")
        _eje_anios(eje)
        eje.tick_params(labelsize=7.5)
    figura.legend(
        handles=[Line2D([], [], color=COLOR_REAL, label="serie mensual"), Line2D([], [], color=COLOR_PREVISTO, lw=1.8, label="media de cada año"), Patch(color=COLOR_PREVISTO, alpha=0.12, label="± una desviación del año")],
        loc="upper right", ncols=3, fontsize=8,
    )
    figura.suptitle(f"Estacionariedad (I51) y diferencias (I52): demanda eléctrica de {datos['nombre_ejemplo']}, 2015-2025", x=0.01, ha="left")
    figura.tight_layout(rect=(0, 0, 1, 0.94))
    return _guardar_figura(figura, "21_estacionariedad_demanda.png")


def ejecutar_escenarios(demanda_ccaa: dict) -> dict:
    """Escenarios de demanda a 10 años con la capacidad de red otorgada y en trámite (P5, `cpd.modelos.escenarios`).

    Args:
        demanda_ccaa: `previsiones_1_anio.json["demanda"]["ccaa"]` (ultimos_12m en MWh).
    """
    from cpd.config import RUTA_DEMANDA_LIMPIA, cargar_settings
    from cpd.fuentes.curado import CARPETA_TABLAS
    from cpd.modelos import escenarios as esc

    ajustes = cargar_settings()["escenarios_demanda"]
    factor, realizaciones = float(ajustes["factor_utilizacion"]), [float(r) for r in ajustes["realizaciones"]]
    capacidad = pd.read_csv(CARPETA_TABLAS / "capacidad_ccaa.csv", dtype={"codigo_ccaa": str})
    otorgada, pendiente = float(capacidad["capacidad_demanda_rdt_otorgada_mw"].sum()), float(capacidad["capacidad_demanda_rdt_pendiente_mw"].sum())
    anual_twh = esc.demanda_anual_twh(pd.read_csv(RUTA_DEMANDA_LIMPIA, parse_dates=["fecha"]))
    nacional = esc.escenarios_nacionales(float(anual_twh.iloc[-1]), int(anual_twh.index[-1]), otorgada, pendiente, factor, realizaciones)
    ccaa = esc.por_ccaa(capacidad, pd.Series({c: v["ultimos_12m"] for c, v in demanda_ccaa.items()}), factor)
    final = nacional[nacional["anio"] == nacional["anio"].max()].set_index("escenario")
    historia = [{"anio": int(a), "valor": round(float(v), 1)} for a, v in anual_twh.items()]
    ultimo = historia[-1]
    print(f"  escenarios {int(final['anio'].iloc[0])}: " + ", ".join(f"{k} {v:.0f} TWh" for k, v in final["demanda_twh"].items()))
    salida = {
        "factor_utilizacion": factor, "realizaciones": realizaciones, "otorgada_mw": otorgada, "pendiente_mw": pendiente,
        "otorgada_twh_anio": round(esc.energia_twh(otorgada, factor), 1), "pendiente_twh_anio": round(esc.energia_twh(pendiente, factor), 1),
        "historia": historia, "ultimo_real": ultimo, "anio_final": int(final["anio"].iloc[0]),
        "final": {k: {"demanda_twh": round(float(v.demanda_twh), 1), "cambio_pct": round(100 * (float(v.demanda_twh) / ultimo["valor"] - 1), 1)} for k, v in final.iterrows()},
        "ccaa": {
            f.codigo_ccaa: {"ccaa": f.ccaa, "otorgada_mw": f.otorgada_mw, "pendiente_mw": f.pendiente_mw, "demanda_twh": round(f.demanda_twh, 2), "pct_otorgada": round(f.pct_otorgada, 1), "pct_pendiente": round(f.pct_pendiente, 1)}
            for f in ccaa.itertuples() if pd.notna(f.demanda_twh)
        },
    }
    nacional.to_csv(RUTA_SALIDAS / "escenarios_demanda_10_anios.csv", index=False)
    ccaa.to_csv(RUTA_SALIDAS / "escenarios_demanda_ccaa.csv", index=False)
    (RUTA_SALIDAS / "escenarios_demanda.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    datos = {"nacional": nacional, "ccaa": ccaa, "json": salida}
    return {**datos, "figura": _figura_escenarios(datos)}


@_con_estilo
def _figura_escenarios(datos: dict) -> str:
    """Figura 19: (a) demanda nacional real y escenarios con la red otorgada y en trámite;
    (b) energía de la red otorgada y en trámite de cada comunidad frente a su demanda actual (%)."""
    j, nacional, ccaa = datos["json"], datos["nacional"], datos["ccaa"].dropna(subset=["demanda_twh"])
    coma = lambda v, d=0: f"{v:,.{d}f}".replace(",", " ").replace(".", ",").replace(" ", ".")  # noqa: E731
    figura, (eje_n, eje_c) = plt.subplots(1, 2, figsize=(16, 6.6), gridspec_kw={"width_ratios": [1.25, 1]})
    historia = pd.DataFrame(j["historia"])
    ultimo = historia.iloc[-1]
    eje_n.plot(historia["anio"], historia["valor"], color=COLOR_REAL, label="demanda real", zorder=4)
    estilos = {"sin_nuevos": ((0, ()), 2.0), "techo": ((0, (1, 2)), 1.4)}
    for nombre, d in nacional.groupby("escenario", sort=False):
        ls, lw = estilos.get(nombre, ((0, (5, 3)), 1.3))
        if nombre == "sin_nuevos":
            etiqueta = f"sin nuevos consumos: la demanda de {int(ultimo['anio'])}"
        elif nombre == "techo":
            etiqueta = "techo: otorgada + en trámite enteras"
        else:
            etiqueta = f"+ {nombre.removeprefix('otorgada_')} % de la red otorgada"
        eje_n.plot([ultimo["anio"], *d["anio"]], [ultimo["valor"], *d["demanda_twh"]], color=COLOR_PREVISTO, ls=ls, lw=lw, label=etiqueta, zorder=3)
        _punto_final(eje_n, int(d["anio"].iloc[-1]), float(d["demanda_twh"].iloc[-1]), f"{coma(d['demanda_twh'].iloc[-1])}", COLOR_PREVISTO)
    eje_n.set_title(f"(a) Demanda de España (TWh/año): escenarios con {coma(j['otorgada_mw'])} MW otorgados y {coma(j['pendiente_mw'])} MW en trámite", fontsize=10, loc="left")
    eje_n.set_ylabel("TWh al año")
    eje_n.xaxis.set_major_locator(MaxNLocator(integer=True))
    eje_n.legend(loc="upper left", fontsize=8)

    ccaa = ccaa.sort_values("pct_otorgada")
    y = np.arange(len(ccaa))
    eje_c.barh(y - 0.2, ccaa["pct_otorgada"], 0.38, color=COLOR_PREVISTO, edgecolor=FONDO, lw=1, label="otorgada")
    eje_c.barh(y + 0.2, ccaa["pct_pendiente"], 0.38, color=COLOR_REAL, edgecolor=FONDO, lw=1, label="en trámite")
    for yi, v in zip(y, ccaa["pct_otorgada"]):
        eje_c.annotate(f"{coma(v)} %", (v, yi - 0.2), xytext=(3, 0), textcoords="offset points", va="center", fontsize=7, color=TINTA_2)
    eje_c.set_yticks(y, ccaa["ccaa"], fontsize=8)
    eje_c.grid(False)
    eje_c.grid(axis="x")
    eje_c.xaxis.set_major_formatter(lambda x, _: f"{x:,.0f}".replace(",", "."))
    eje_c.set_xlabel(f"% de la demanda actual de la comunidad (energía = MW × 8.760 h × {coma(j['factor_utilizacion'], 1)})")
    eje_c.set_title("(b) Red otorgada y en trámite frente a la demanda de cada comunidad", fontsize=10, loc="left")
    eje_c.legend(loc="lower right", fontsize=8)
    figura.suptitle("Escenarios de demanda a 10 años con los nuevos grandes consumos (P5) · supuestos a calibrar, no es una previsión", x=0.01, ha="left")
    figura.tight_layout(rect=(0, 0, 1, 0.94))
    return _guardar_figura(figura, "19_escenarios_demanda.png")


def ejecutar_socioeconomico(anual_res: dict) -> dict:
    """Impacto socioeconómico del CPD de referencia (E39-E41) con las Tablas Input-Output del INE
    (`cpd.modelos.socioeconomico`). El consumo es la mediana del previsto en las provincias a 1 año."""
    from cpd import simulator as simulador
    from cpd.config import cargar_settings
    from cpd.fuentes.curado import CARPETA_TABLAS
    from cpd.modelos import socioeconomico as se

    ajustes = cargar_settings()
    validos = {f.name for f in dataclasses.fields(simulador.CPDParams)}
    params = simulador.CPDParams(**{k: v for k, v in ajustes.get("cpd_por_defecto", {}).items() if k in validos})
    reparto = {str(k): float(v) for k, v in ajustes["impacto_socioeconomico"]["reparto_capex"].items()}
    ramas = pd.read_csv(CARPETA_TABLAS / "tio_ramas.csv", dtype={"codigo": str})
    leontief = pd.read_csv(CARPETA_TABLAS / "tio_leontief_interior.csv", dtype={"codigo": str}).set_index("codigo")
    provincias_op = anual_res["json"]["operacion"]["provincias"]
    consumo = float(np.median([p["consumo_previsto_mwh"] for p in provincias_op.values()]))
    res = se.impacto(params, dict(ajustes["precios"]), reparto, consumo, ramas, leontief)
    c, o = res["construccion"], res["operacion"]
    paro = pd.read_csv(CARPETA_TABLAS / "paro.csv", dtype={"codigo_provincia": str})
    mes_paro = paro["mes"].max()
    paro_ult = paro[paro["mes"] == mes_paro].set_index("codigo_provincia")["paro_registrado"]
    tabla = se.por_provincia(o["directo"]["vab_meur"], o["directo"]["empleo_etc"], pd.read_csv(CARPETA_TABLAS / "pib_provincia.csv", dtype={"codigo_provincia": str}), paro_ult)
    print(
        f"  construcción: {c['empleo_etc']:.0f} empleos-año, VAB {c['vab_meur']:.0f} M€ (de {params.inversion_eur / 1e6:.0f} M€, {c['demanda_interior_meur']:.0f} M€ en España); "
        f"operación: {o['directo']['empleo_etc']:.0f} directos + {o['indirecto']['empleo_etc']:.0f} indirectos, VAB {o['vab_total_meur']:.0f} M€/año"
    )
    nombres = {k: v.get("nombre", k) for k, v in anual_res["json"]["temperatura"]["provincias"].items()}
    redondeo = lambda d: {k: round(float(v), 1) for k, v in d.items()}  # noqa: E731
    salida = {
        "fuente": "INE, Tablas Input-Output 2022 (inversa interior de Leontief) y Contabilidad Regional (PIB provincial)",
        "cpd": {"inversion_eur": params.inversion_eur, "personal": params.personal, "potencia_ti_mw": params.potencia_ti_mw},
        "reparto_capex": reparto, "consumo_mwh": round(consumo, 0),
        "construccion": {
            "inversion_meur": params.inversion_eur / 1e6, "en_espana_meur": round(c["demanda_interior_meur"], 1),
            "produccion_meur": round(c["produccion_meur"], 1), "vab_meur": round(c["vab_meur"], 1), "empleo_anio": round(c["empleo_etc"], 0),
        },
        "operacion": {
            "directo": redondeo(o["directo"]), "indirecto": {"empleo_etc": round(o["indirecto"]["empleo_etc"], 0), "vab_meur": round(o["indirecto"]["vab_meur"], 1)},
            "empleo_total": round(o["empleo_total"], 0), "vab_total_meur": round(o["vab_total_meur"], 1),
            "multiplicador_empleo": round(res["multiplicador_empleo_operacion"], 2), "cuentas_meur": {k: round(v / 1e6, 2) for k, v in res["operacion_eur"].items()},
        },
        "mes_paro": str(mes_paro)[:7], "anio_pib": int(tabla["anio_pib"].iloc[0]),
        "provincias": {
            f.codigo_provincia: {"nombre": nombres.get(f.codigo_provincia, f.codigo_provincia), "pct_pib": round(f.pct_pib, 3), "pct_paro_directo": round(f.pct_paro_directo, 2)}
            for f in tabla.itertuples()
        },
    }
    c["por_producto"].to_csv(RUTA_SALIDAS / "socioeconomico_construccion_por_producto.csv")
    o["indirecto"]["por_producto"].to_csv(RUTA_SALIDAS / "socioeconomico_operacion_por_producto.csv")
    tabla.to_csv(RUTA_SALIDAS / "socioeconomico_provincia.csv", index=False)
    (RUTA_SALIDAS / "impacto_socioeconomico.json").write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    datos = {"resultado": res, "tabla": tabla, "ramas": ramas, "json": salida}
    return {**datos, "figura": _figura_socioeconomico(datos)}


@_con_estilo
def _figura_socioeconomico(datos: dict) -> str:
    """Figura 18: (a) empleo de la construcción por producto (empleos-año), (b) empleo de un año de operación (directo e
    indirecto por producto) y (c) VAB directo del CPD sobre el PIB de las 15 provincias donde más pesa."""
    res, ramas, j = datos["resultado"], datos["ramas"].set_index("codigo"), datos["json"]
    corto = lambda codigo: textwrap.shorten(str(ramas.loc[codigo, "nombre"]), 42, placeholder="…")  # noqa: E731
    coma = lambda v, d=0: f"{v:,.{d}f}".replace(",", " ").replace(".", ",").replace(" ", ".")  # noqa: E731
    figura, ejes = plt.subplots(1, 3, figsize=(17, 6.6), gridspec_kw={"width_ratios": [1.15, 1.15, 1]})

    def barras(eje, serie: pd.Series, titulo: str, unidad: str, dec: int = 0, colores: list[str] | None = None) -> None:
        y = np.arange(len(serie))
        eje.barh(y, serie.to_numpy(), 0.62, color=colores or COLOR_PREVISTO, edgecolor=FONDO, lw=1)
        for yi, v in zip(y, serie.to_numpy()):
            eje.annotate(f"{coma(v, dec)}{unidad}", (v, yi), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7.5, color=TINTA_2)
        eje.set_yticks(y, serie.index, fontsize=8)
        eje.invert_yaxis()
        eje.set_xlim(0, serie.max() * 1.25)
        eje.xaxis.set_major_formatter(lambda x, _: f"{x:,.10g}".replace(",", " ").replace(".", ",").replace(" ", "."))
        eje.set_title(titulo, fontsize=9.5, loc="left")
        eje.grid(False)
        eje.grid(axis="x")

    c = res["construccion"]["por_producto"]["empleo_etc"].head(8)
    barras(ejes[0], c.rename(index=corto), f"(a) Construcción: {coma(j['construccion']['empleo_anio'])} empleos-año", "")
    ind = res["operacion"]["indirecto"]["por_producto"]["empleo_etc"].head(7)
    oper = pd.concat([pd.Series({"Plantilla del CPD (directo)": j["operacion"]["directo"]["empleo_etc"]}), ind.rename(index=corto)])
    barras(
        ejes[1], oper, f"(b) Operación: {coma(j['operacion']['empleo_total'])} empleos al año (×{coma(j['operacion']['multiplicador_empleo'], 1)})", "",
        colores=[COLOR_REAL] + [COLOR_PREVISTO] * len(ind),
    )
    ejes[1].annotate("azul: plantilla del CPD (directo) · naranja: proveedores (indirecto)", (0, -0.09), xycoords="axes fraction", fontsize=7.5, color=TINTA_3)
    prov = pd.DataFrame.from_dict(j["provincias"], orient="index").nlargest(15, "pct_pib")
    barras(ejes[2], prov.set_index("nombre")["pct_pib"], f"(c) VAB directo / PIB provincial ({j['anio_pib']})", " %", 2)
    figura.suptitle(
        f"Impacto socioeconómico del CPD de referencia ({coma(j['construccion']['inversion_meur'])} M€, {j['cpd']['personal']} empleados): INE, tablas input-output 2022",
        x=0.01, ha="left",
    )
    figura.tight_layout(rect=(0, 0, 1, 0.94))
    return _guardar_figura(figura, "18_impacto_socioeconomico.png")


def control_de_acierto(previsiones: dict) -> pd.DataFrame:
    """Tabla del requisito de acierto (≥ 85 %, < 99,9 %) de los modelos que dan una cifra, y su gráfico.

    `cpd_municipal` y `sismico` no están: lo que prevén casi nunca pasa y se juzgan con su examen, no con un % de acierto
    (responder siempre «no» acierta más del 95 %). El precio de la luz a 1 año **no se usa**: está para comparar.

    Args:
        previsiones: contenido de `previsiones_1_anio.json`.
    """
    from cpd.modelos.metricas import ACIERTO_SOSPECHOSO, control_acierto

    j = previsiones
    filas = [
        ("Demanda por comunidad a 1 año", j["demanda"]["acierto_validacion"], j["demanda"]["acierto_test"], "100 − WAPE"),
        ("Reservas de agua a 1 año", j["reservas"]["acierto_validacion"], j["reservas"]["acierto_test"], "100 − WAPE"),
        ("Temperatura por provincia a 1 año", j["temperatura"]["acierto_validacion"], j["temperatura"]["acierto_test"], "100 − WAPE (en °C)"),
        ("Generación renovable por comunidad a 1 año (mes a mes)", j["cobertura_renovable"]["acierto_validacion"], j["cobertura_renovable"]["acierto_test"], "100 − WAPE (MWh)"),
        ("Generación renovable por comunidad: total de 12 meses", j["cobertura_renovable"]["acierto_anual_validacion"], j["cobertura_renovable"]["acierto_anual_test"], "100 − WAPE del total anual"),
        ("Operación del CPD a 1 año: consumo", j["operacion"]["acierto_consumo"], None, f"100 − WAPE del total anual ({j['operacion']['origenes']} orígenes)"),
    ]
    ruta_luz = RUTA_SALIDAS / "precio_luz.json"
    if ruta_luz.exists():
        plazos = {h["dias"]: h for h in json.loads(ruta_luz.read_text(encoding="utf-8"))["horizontes"]}
        filas += [(nombre, plazos[d]["acierto_validacion"], plazos[d]["acierto_test"], f"100 − WAPE del precio de cada día, {d} día{'s' if d > 1 else ''} antes")
                  for nombre, d in (("Precio de la luz de mañana", 1), ("Precio de la luz a 1 año (solo para comparar)", 365))]
    tabla = pd.DataFrame(filas, columns=["modelo", "acierto_validacion", "acierto_test", "definicion"])
    peor = tabla[["acierto_validacion", "acierto_test"]].min(axis=1)
    mejor = tabla[["acierto_validacion", "acierto_test"]].max(axis=1)
    tabla["estado"] = [control_acierto(p) if m < ACIERTO_SOSPECHOSO else control_acierto(m) for p, m in zip(peor, mejor)]
    temperatura = tabla["modelo"].str.startswith("Temperatura por provincia")
    tabla.loc[temperatura, "estado"] = "diagnóstico en °C: usar MAE, sesgo y cobertura"
    tabla.to_csv(RUTA_SALIDAS / "control_acierto.csv", index=False)
    for fila in tabla.itertuples():
        if not fila.estado.startswith("cumple"):
            print(f"  AVISO control de acierto: {fila.modelo} → {fila.estado}")

    _figura_control(tabla)
    return tabla


@_con_estilo
def _figura_control(tabla: pd.DataFrame) -> str:
    """Barras de acierto (validación y test) de cada modelo frente al mínimo, el objetivo y el umbral de sospecha."""
    from cpd.modelos.metricas import ACIERTO_MINIMO, ACIERTO_OBJETIVO, ACIERTO_SOSPECHOSO

    coma = lambda v: f"{v:.1f}".replace(".", ",")  # noqa: E731
    figura, eje = plt.subplots(figsize=(11, 1.6 + 0.62 * len(tabla)))
    y = np.arange(len(tabla))
    con_test = tabla["acierto_test"].notna().to_numpy()
    y_val = y - 0.18 * con_test
    eje.barh(y_val, tabla["acierto_validacion"], 0.36, color=COLOR_REAL, edgecolor=FONDO, lw=1, label="validación / backtesting")
    eje.barh(y[con_test] + 0.18, tabla.loc[con_test, "acierto_test"], 0.36, color=COLOR_PREVISTO, edgecolor=FONDO, lw=1, label="test")
    for yi, valor in zip(y_val, tabla["acierto_validacion"]):
        eje.annotate(coma(valor), (valor, yi), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7.5, color=TINTA_2)
    for yi, valor in zip(y[con_test] + 0.18, tabla.loc[con_test, "acierto_test"]):
        eje.annotate(coma(valor), (valor, yi), xytext=(4, 0), textcoords="offset points", va="center", fontsize=7.5, color=TINTA_2)
    for x, texto, alineacion, altura in ((ACIERTO_MINIMO, "mínimo 85 % ", "right", 4), (ACIERTO_OBJETIVO, " objetivo 90 %", "left", 4), (ACIERTO_SOSPECHOSO, "99,9 %: sospecha de fuga de datos", "right", 16)):
        eje.axvline(x, color=TINTA_2 if x == ACIERTO_MINIMO else TINTA_3, lw=1, ls="-" if x == ACIERTO_MINIMO else (0, (4, 3)), zorder=1)
        eje.annotate(texto, (x, 1), xycoords=("data", "axes fraction"), xytext=(0, altura), textcoords="offset points", ha=alineacion, fontsize=7.5, color=TINTA_2)
    eje.set_yticks(y, [f"{m}\n{e}" for m, e in zip(tabla["modelo"], tabla["estado"])], fontsize=8.5)
    eje.grid(False)
    eje.grid(axis="x")
    eje.set_xlim(0, 104)
    eje.set_xlabel("Acierto (%)")
    eje.set_title("Control de acierto de los modelos (requisito: 85 % ≤ acierto < 99,9 %)", pad=30)
    eje.legend(loc="upper left", bbox_to_anchor=(0, -0.13), ncols=2)
    eje.invert_yaxis()
    return _guardar_figura(figura, "08_control_acierto.png")


def main() -> None:
    """Punto de entrada de `python -m cpd.modelos`."""
    parser = argparse.ArgumentParser(description="EDA, modelos e informes del Proyecto 3")
    parser.add_argument("--sin-eda", action="store_true", help="no regenera las figuras ni el informe EDA")
    parser.add_argument(
        "--solo",
        choices=("eda", "anual", "estacionariedad", "escenarios", "cpd_municipal", "precio_luz", "sismico", "control"),
        help="ejecuta una etapa independiente y escribe solo sus salidas; no regenera informes agregados",
    )
    args = parser.parse_args()
    if hasattr(sys.stdout, "reconfigure"):  # consola de Windows (cp1252): que «→» o «≥» no paren la ejecución
        sys.stdout.reconfigure(errors="replace")
    inicio = time.time()
    fecha = dt.date.today().strftime("%d/%m/%Y")
    panel = pd.read_parquet(RUTA_PANEL)

    # Etapas independientes para iterar sin repetir el entrenamiento completo. No se reutiliza una caché: cada etapa
    # lee sus entradas y recalcula sus salidas, por lo que el resultado es idéntico a la misma etapa de la ejecución completa.
    if args.solo:
        RUTA_SALIDAS.mkdir(parents=True, exist_ok=True)
        if args.solo == "eda":
            eda = meda.generar(panel)
            eda["atipicos_demanda"].to_csv(RUTA_SALIDAS / "atipicos_demanda.csv", index=False)
            _escribir(informe.informe_eda(eda, fecha), RUTA_DOCS / "analisis" / "eda_panel.md")
        elif args.solo == "cpd_municipal":
            ejecutar_cpd_municipal()
        elif args.solo == "precio_luz":
            ejecutar_precio_luz()
        elif args.solo == "sismico":
            ejecutar_sismico()
        elif args.solo == "anual":
            ejecutar_anual(panel)
        elif args.solo == "estacionariedad":
            ejecutar_estacionariedad(panel)
        else:  # escenarios y control leen las previsiones ya guardadas, sin reentrenar
            previsiones = json.loads((RUTA_SALIDAS / "previsiones_1_anio.json").read_text(encoding="utf-8"))
            if args.solo == "escenarios":
                ejecutar_escenarios(previsiones["demanda"]["ccaa"])
            else:
                print(control_de_acierto(previsiones).to_string(index=False))
        print(f"Etapa {args.solo} hecha en {time.time() - inicio:.0f} s")
        return

    print("Diccionario de features")
    filas = [{"modelo": "demanda_ccaa", "horizonte_meses": h, **dataclasses.asdict(f)} for h in (1, 3, 6, 12) for f in diccionario_features_demanda(h)]
    filas += [{"modelo": "cpd_municipal", "horizonte_meses": 12, **dataclasses.asdict(f)} for f in fmun.diccionario_features_municipio()]
    filas += [{"modelo": "precio_luz", "horizonte_meses": 0, **dataclasses.asdict(f)} for f in mluz.diccionario_variables()]
    filas += [{"modelo": "sismico", "horizonte_meses": 12, **dataclasses.asdict(f)} for f in msis.diccionario_variables()]
    RUTA_SALIDAS.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(filas).to_csv(RUTA_SALIDAS / "diccionario_features.csv", index=False)

    if not args.sin_eda:
        print("EDA")
        eda = meda.generar(panel)
        eda["atipicos_demanda"].to_csv(RUTA_SALIDAS / "atipicos_demanda.csv", index=False)
        _escribir(informe.informe_eda(eda, fecha), RUTA_DOCS / "analisis" / "eda_panel.md")

    print("Previsiones a 1 año: demanda, reservas, temperatura y generación renovable")
    anual_res = ejecutar_anual(panel)
    print("Estacionariedad y diferencias (I51, I52)")
    anual_res["estacionariedad"] = ejecutar_estacionariedad(panel)
    print("Escenarios de demanda con los nuevos grandes consumos (P5)")
    anual_res["escenarios"] = ejecutar_escenarios(anual_res["json"]["demanda"]["ccaa"])
    print("Impacto socioeconómico (E39-E41)")
    anual_res["socioeconomico"] = ejecutar_socioeconomico(anual_res)
    print("CPD por municipio: aprende de Europa y se examina en España")
    municipal = ejecutar_cpd_municipal()
    print("Precio de la luz: el mismo método de 1 a 365 días")
    luz = ejecutar_precio_luz()
    print("Zonas con terremotos en los próximos 12 meses")
    sismico = ejecutar_sismico()
    print("Control de acierto")
    control = control_de_acierto(anual_res["json"])
    from cpd.modelos import fichas

    print(f"Fichas de los modelos -> {fichas.escribir()}")

    print("Informes")
    _escribir(informe.informe_anual(anual_res, fecha, control), RUTA_DOCS / "analisis" / "previsiones_1_anio.md")
    _escribir(informe.informe_metricas(anual_res, municipal, luz, sismico, fecha, sig.leer(RUTA_SALIDAS)), RUTA_DOCS / "analisis" / "metricas.md")
    _escribir(informe.ficha_demanda(anual_res["demanda"], fecha), RUTA_DOCS / "modelos" / "demanda_ccaa.md")
    print(f"Hecho en {time.time() - inicio:.0f} s")


if __name__ == "__main__":
    main()
