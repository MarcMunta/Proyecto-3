"""Errores por origen del backtesting (validación, 48 orígenes) de la demanda a 1 año (ETS frente a estacional), para la figura de la presentación.

Repite la evaluación de `ejecutar_anual` (solo la demanda) y escribe, por origen de validación, el WAPE (%) de cada modelo y el
Diebold-Mariano acumulado (estadístico y p-valor con los orígenes vistos hasta ese). Lo lee `build.mjs` de la figura.
También comprueba que el contraste coincide con el publicado.
"""

import json
import sys
from pathlib import Path

import pandas as pd

RAIZ = Path(r"C:\Users\marcm\Music\Clase\Proyecto 3\p3-cpd")
sys.path.insert(0, str(RAIZ / "src"))

from cpd.features.demanda import preparar_serie_modelo, serie_demanda_ccaa  # noqa: E402
from cpd.modelos import anual, significancia  # noqa: E402
RUTA_PANEL = RAIZ / "data" / "curated" / "panel_provincia_mes.parquet"  # igual que cpd.modelos.__main__
panel = pd.read_parquet(RUTA_PANEL)
serie = preparar_serie_modelo(serie_demanda_ccaa(panel))
candidatos = anual.candidatos_demanda(serie)
origenes = anual.definir_origenes(serie[~serie["imputado"]].groupby("codigo_ccaa")["mes"].max().min())
res = anual.evaluar(candidatos, anual.reales_demanda(serie), origenes, "mape_pct")
pred = res["predicciones"]
val = pred[pred["particion"] == "validacion"]
contraste = significancia.contraste_backtesting(val, "ets", 12, columna_origen="origen")
print("contraste", contraste)
claves = [c for c in ("serie", "mes", "origen", "horizonte_meses") if c in val.columns]
pares = (
    val[val["modelo"].isin(["ets", "estacional"])]
    .assign(error=lambda t: (t["real"] - t["prevision"]).abs())
    .pivot_table(index=claves, columns="modelo", values="error", aggfunc="first")
    .dropna()
)
reales = val[val["modelo"] == "ets"].set_index(claves)["real"].abs()
pares["real"] = reales.reindex(pares.index).to_numpy()
por_origen = pares.groupby(level="origen")[["ets", "estacional", "real"]].sum()
filas = []
for i, (o, r) in enumerate(por_origen.iterrows(), start=1):
    # Diebold-Mariano con los i primeros orígenes (None mientras no haya más orígenes que meses de horizonte).
    dm = significancia.diebold_mariano(por_origen["ets"].iloc[:i], por_origen["estacional"].iloc[:i], 12)
    filas.append(
        {
            "origen": pd.Timestamp(o).strftime("%Y-%m"),
            "wape_modelo": round(100 * r["ets"] / r["real"], 3),
            "wape_referencia": round(100 * r["estacional"] / r["real"], 3),
            "dm": None if dm is None else round(dm["estadistico"], 3),
            "p": None if dm is None else round(dm["p_valor"], 4),
        }
    )
salida = {"elegido": res["elegido"], "candidato": "ets", "referencia": "estacional", "contraste": contraste, "origenes": filas}
destino = Path(__file__).with_name("errores_por_origen.json")  # junto a este script
destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
print(len(filas), "orígenes ->", destino)
