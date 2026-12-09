"""Datos de la figura «banco de entrenamiento» (Fig 3 de la presentación): cómo se entrenan y se eligen los modelos.

Toma la demanda eléctrica por comunidad a 1 año (la ficha publicada `fichas_modelos` con id «demanda") y escribe
`entrenamiento.json`, que lee `build.mjs`. Nada se inventa: todo sale de los ficheros del proyecto.

- Candidatos con su acierto (100 − WAPE, %) de validación y de prueba, el elegido y los miembros de la combinación:
  `frontend/public/data/previsiones.json` (lo mismo que enseña la web).
- La regla de elección con la métrica que la decide (MAPE de validación, %): `data/curated/modelos/anual_metricas_demanda.csv`
  y las constantes de `cpd.modelos.anual` (MIEMBROS_COMBINACION, MARGEN_COMBINACION). Se comprueba que la regla
  reproduce el elegido publicado.
- Los tramos del tiempo: `cpd.modelos.anual.definir_origenes` con el mismo `fin` que `cpd.modelos.__main__`
  (último mes real que tienen todas las comunidades).
- La línea impresa en la cinta: demanda total de las 19 comunidades por mes (MWh), solo en los meses con dato real de
  todas ellas (los demás quedan como hueco).

Uso: .venv\\Scripts\\python.exe -I entrenamiento.py
"""

import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(r"C:\Users\marcm\Music\Clase\Proyecto 3\p3-cpd")
sys.path.insert(0, str(RAIZ / "src"))

from cpd.features.demanda import preparar_serie_modelo, serie_demanda_ccaa  # noqa: E402
from cpd.modelos import anual  # noqa: E402

sys.stdout.reconfigure(encoding="utf-8")
mes = lambda t: pd.Timestamp(t).strftime("%Y-%m")  # noqa: E731


def meses_entre(a: pd.Timestamp, b: pd.Timestamp) -> int:
    """Número de meses de a a b, los dos incluidos."""
    return (b.year - a.year) * 12 + (b.month - a.month) + 1


# 1. Ficha publicada.
previsiones = json.loads((RAIZ / "frontend" / "public" / "data" / "previsiones.json").read_text(encoding="utf-8"))
ficha = next(f for f in previsiones["fichas_modelos"]["fichas"] if f["id"] == "demanda")
grupo = ficha["grupos"][0]
datos = ficha["datos"][0]

# 2. Regla de elección, con la métrica que decide (MAPE de validación).
metricas = pd.read_csv(RAIZ / "data" / "curated" / "modelos" / "anual_metricas_demanda.csv")
val = metricas[metricas["particion"] == "validacion"].set_index("modelo")
mape = val["mape_pct"].sort_values()
individual = mape.drop("combinacion")
mejor = str(individual.index[0])
umbral = float(mape["combinacion"] * (1 - anual.MARGEN_COMBINACION))
elegido_regla = mejor if individual.iloc[0] < umbral else "combinacion"
miembros_regla = list(individual.index[: anual.MIEMBROS_COMBINACION])
assert elegido_regla == grupo["elegido"], (elegido_regla, grupo["elegido"])
assert sorted(miembros_regla) == sorted(grupo["miembros"]), (miembros_regla, grupo["miembros"])
contraste = grupo["contraste"]
assert contraste["significativo"] and not contraste["usa_referencia"]

# 3. Tramos del tiempo, como en cpd.modelos.__main__.ejecutar_anual.
panel = pd.read_parquet(RAIZ / "data" / "curated" / "panel_provincia_mes.parquet")
bruta = serie_demanda_ccaa(panel)
serie = preparar_serie_modelo(bruta)
fin = serie[~serie["imputado"]].groupby("codigo_ccaa")["mes"].max().min()
origenes = anual.definir_origenes(fin)
inicio = pd.Timestamp(datos["desde"] + "-01")
primer_origen = origenes.validacion[0]
ultimo_origen = origenes.validacion[-1]
tramos = {
    # Lo que el primer modelo de la validación aprende: del primer mes al primer origen.
    "entrenamiento": {"desde": mes(inicio), "hasta": mes(primer_origen)},
    # Meses que se prevén y puntúan en la validación (12 tras cada uno de los 48 orígenes).
    "validacion": {"desde": mes(primer_origen + pd.DateOffset(months=1)), "hasta": mes(ultimo_origen + pd.DateOffset(months=anual.HORIZONTE))},
    # Los últimos 12 meses reales: se prevén una sola vez desde el origen de prueba.
    "prueba": {"desde": mes(origenes.test + pd.DateOffset(months=1)), "hasta": mes(fin)},
}
for t in tramos.values():
    t["meses"] = meses_entre(pd.Timestamp(t["desde"] + "-01"), pd.Timestamp(t["hasta"] + "-01"))
# Los tres tramos van seguidos y no se solapan.
assert pd.Timestamp(tramos["validacion"]["desde"] + "-01") == primer_origen + pd.DateOffset(months=1)
assert pd.Timestamp(tramos["prueba"]["desde"] + "-01") == pd.Timestamp(tramos["validacion"]["hasta"] + "-01") + pd.DateOffset(months=1)

# 4. Línea de la cinta: demanda total por mes solo con las 19 comunidades con dato real.
n_series = bruta["codigo_ccaa"].nunique()
reales = serie[~serie["imputado"]]
por_mes = reales.groupby("mes").agg(total=("demanda_mwh", "sum"), n=("codigo_ccaa", "nunique"))
cinta = []
for m in pd.date_range(inicio, fin, freq="MS"):
    fila = por_mes.loc[m] if m in por_mes.index else None
    completo = fila is not None and int(fila["n"]) == n_series
    cinta.append({"mes": mes(m), "twh": round(float(fila["total"]) / 1e6, 3) if completo else None})

NOMBRES_EN = {
    "ets": "ETS (exponential smoothing)",
    "estacional": "same month last year",
    "estacional_tendencia": "seasonal + trend",
    "ridge": "ridge regression",
    "combinacion": "blend of the top 3",
}
candidatos = [
    {
        "modelo": c["modelo"],
        "nombre_en": NOMBRES_EN[c["modelo"]],
        "validacion": c["validacion"],
        # La prueba solo cuenta para el elegido: la de los demás no se usa para elegir (y no se enseña).
        "prueba": c["prueba"] if c["elegido"] else None,
        "elegido": c["elegido"],
        "en_combinacion": c["en_combinacion"],
        "mape_validacion": round(float(mape[c["modelo"]]), 3),
    }
    for c in grupo["candidatos"]
]

salida = {
    "fuente": datos["fuente"],
    "series": datos["series"],
    "observaciones": datos["observaciones"],
    "datos_desde": datos["desde"],
    "datos_hasta": datos["hasta"],
    "evaluacion": ficha["evaluacion"],
    "origenes_validacion": len(origenes.validacion),
    "primer_origen": mes(primer_origen),
    "ultimo_origen": mes(ultimo_origen),
    "origen_prueba": mes(origenes.test),
    "horizonte_meses": anual.HORIZONTE,
    "tramos": tramos,
    "regla": {
        "metrica": "mape_pct",
        "miembros_combinacion": anual.MIEMBROS_COMBINACION,
        "margen": anual.MARGEN_COMBINACION,
        "mape_combinacion": round(float(mape["combinacion"]), 3),
        "mape_mejor_individual": round(float(individual.iloc[0]), 3),
        "umbral": round(umbral, 3),
        "mejora_frente_combinacion_pct": round(100 * (1 - float(individual.iloc[0]) / float(mape["combinacion"])), 1),
        "elegido": grupo["elegido"],
        "miembros": grupo["miembros"],
        "significancia": {k: contraste[k] for k in ("prueba", "referencia", "n", "p_valor", "mejora_pct", "significativo")},
    },
    "candidatos": candidatos,
    "cinta": cinta,
}
destino = Path(__file__).with_name("entrenamiento.json")
destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
print("fin", mes(fin), "| tramos", {k: (v["desde"], v["hasta"], v["meses"]) for k, v in tramos.items()})
print("regla", salida["regla"])
print("meses de cinta", len(cinta), "| huecos", sum(c["twh"] is None for c in cinta))
print("->", destino)
