"""Demanda, viabilidad técnica e idoneidad por provincia (CPD tipo colocation), para la Fig 2 de la presentación.

Lee la versión publicada del mapa (`provincias_simuladas.json`) y escribe, por provincia y ordenadas de mayor a menor
idoneidad: el score de demanda, el técnico y el de idoneidad (0-100), la clase del mapa y la idoneidad recalculada
como peso_demanda · demanda + (1 - peso_demanda - peso_red_otorgada) · técnica con los pesos del tipo de CPD.
Calcula los cortes de clase (tercios de la idoneidad entre las provincias no descartadas, la misma regla que
`clases_idoneidad` en frontend/scripts/simular_provincias.py) y comprueba que el recálculo coincide con el publicado
(tolerancia 0,1 puntos, por el redondeo a un decimal). Lo lee `build.mjs` de la figura. No modifica ningún dato.
"""

import json
import sys
from pathlib import Path

RAIZ = Path(r"C:\Users\marcm\Music\Clase\Proyecto 3\p3-cpd")
VERSION = "20261201T213054Z-136c71b2193f"
ORIGEN = RAIZ / "frontend" / "public" / "data" / "versiones" / VERSION / "provincias_simuladas.json"
TIPO = "colocation"
TOLERANCIA = 0.1  # puntos de idoneidad (0-100)
CLASE_EN = {"alta": "High", "media": "Medium", "baja": "Low", "no_rentable": "Discarded", "descartada": "Discarded"}

datos = json.loads(ORIGEN.read_text(encoding="utf-8"))
ficha = next(t for t in datos["tipos_cpd"] if t["id"] == TIPO)
peso_demanda = float(ficha["peso_demanda"])
peso_red = float(ficha.get("peso_red_otorgada") or 0.0)
peso_tecnica = round(1.0 - peso_demanda - peso_red, 6)
assert peso_red == 0.0, "con red otorgada en la idoneidad la viga no basta: haría falta un tercer poste"

filas = []
for p in datos["provincias"]:
    c = p["perfiles"][TIPO]
    calculada = peso_demanda * c["score_demanda"] + peso_tecnica * c["score_viabilidad"]
    descartada = c["rentabilidad_clase"] in ("no_rentable", "descartada")
    filas.append(
        {
            "provincia": p["provincia"],
            "demanda": c["score_demanda"],
            "tecnica": c["score_viabilidad"],
            "idoneidad": c["score_idoneidad"],
            "calculada": round(calculada, 3),
            "diferencia": round(calculada - c["score_idoneidad"], 3),
            "clase": c["rentabilidad_clase"],
            "clase_en": CLASE_EN[c["rentabilidad_clase"]],
            "estado": c.get("estado"),
            "van_eur": c.get("van_eur"),
            "red_suficiente": c.get("red_suficiente"),
            "descartada": descartada,
        }
    )
filas.sort(key=lambda f: (-f["idoneidad"], f["provincia"]))

# Tercios por posición entre las que no se descartan (pos < n/3 alta, pos < 2n/3 media, resto baja).
pasan = [f for f in filas if not f["descartada"]]
n = len(pasan)
for pos, f in enumerate(pasan):
    f["tercio"] = "alta" if pos < n / 3 else "media" if pos < 2 * n / 3 else "baja"
alta = [f for f in pasan if f["tercio"] == "alta"]
media = [f for f in pasan if f["tercio"] == "media"]
baja = [f for f in pasan if f["tercio"] == "baja"]
cortes = {
    "alta_media": round((alta[-1]["idoneidad"] + media[0]["idoneidad"]) / 2, 2),
    "media_baja": round((media[-1]["idoneidad"] + baja[0]["idoneidad"]) / 2, 2),
    "alta_min": alta[-1]["idoneidad"],
    "media_max": media[0]["idoneidad"],
    "media_min": media[-1]["idoneidad"],
    "baja_max": baja[0]["idoneidad"],
    "n_pasan": n,
    "n_alta": len(alta),
    "n_media": len(media),
    "n_baja": len(baja),
}
# Provincias cuya clase publicada no es su tercio: el mapa las deja «como mucho baja» (red o mano de obra insuficientes).
for f in pasan:
    f["limitada"] = f["clase"] != f["tercio"]
    if f["limitada"] and f["clase"] != "baja":
        sys.exit(f"clase inesperada en {f['provincia']}: {f['clase']} frente al tercio {f['tercio']}")

fuera = [f for f in filas if abs(f["diferencia"]) > TOLERANCIA]
salida = {
    "fuente": str(ORIGEN.relative_to(RAIZ)).replace("\\", "/"),
    "version": VERSION,
    "tipo": TIPO,
    "peso_demanda": peso_demanda,
    "peso_tecnica": peso_tecnica,
    "peso_red_otorgada": peso_red,
    "tolerancia": TOLERANCIA,
    "max_diferencia": max(abs(f["diferencia"]) for f in filas),
    "fuera_de_tolerancia": [f["provincia"] for f in fuera],
    "cortes": cortes,
    "limitadas": [f["provincia"] for f in pasan if f["limitada"]],
    "descartadas": [f["provincia"] for f in filas if f["descartada"]],
    "provincias": filas,
}
destino = Path(__file__).with_name("idoneidad_por_provincia.json")  # junto a este script
destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")

sys.stdout.reconfigure(encoding="utf-8")
print(len(filas), "provincias ->", destino.name)
print("pesos", peso_demanda, peso_tecnica, peso_red, "| máx. |0,7·d + 0,3·t − idoneidad| =", salida["max_diferencia"])
print("fuera de tolerancia:", salida["fuera_de_tolerancia"] or "ninguna")
print("cortes", cortes)
print("limitadas (tercio ≠ clase):", [(f["provincia"], f["tercio"], f["clase"], f["red_suficiente"]) for f in pasan if f["limitada"]])
print("descartadas:", [(f["provincia"], f["estado"], f["van_eur"]) for f in filas if f["descartada"]])
for nombre in ("Madrid", "Barcelona", "A Coruña", "Pontevedra"):
    f = next(x for x in filas if x["provincia"] == nombre)
    print(f"{nombre}: {f['demanda']} / {f['tecnica']} -> {f['idoneidad']} ({f['calculada']:.2f}) {f['clase']}")
