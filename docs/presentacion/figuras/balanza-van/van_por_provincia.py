"""VAN por provincia del CPD de colocation (50 MW) para la figura «balanza» de la presentación.

Lee la versión publicada del mapa (`provincias_simuladas.json`) y escribe, por provincia, la temperatura media (°C), el PUE,
el flujo de caja anual (€), el VAN guardado (€) y la clase de rentabilidad. También rehace el VAN con la fórmula
VAN = −inversión + Σ_{t=1..vida} flujo / (1 + tasa)^t y anota la diferencia con el guardado (€), para que la figura no
dependa de una cuenta que no se pueda comprobar. Lo lee `build.mjs` de la figura. Ningún valor se inventa.
"""

import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[4]  # docs/presentacion/figuras/balanza-van -> raíz del repo
VERSION = "20261201T213054Z-136c71b2193f"
ORIGEN = RAIZ / "frontend" / "public" / "data" / "versiones" / VERSION / "provincias_simuladas.json"
PERFIL = "colocation"
TOLERANCIA_EUR = 100.0  # por encima de esto se considera que el VAN guardado no cuadra con la fórmula

datos = json.loads(ORIGEN.read_text(encoding="utf-8"))
supuestos = datos["supuestos_financieros"]
tasa = float(supuestos["tasa_descuento"])  # 0,07 = 7 % anual
vida = int(supuestos["vida_util_anos"])  # años de flujo
factor_anualidad = sum(1 / (1 + tasa) ** t for t in range(1, vida + 1))  # Σ 1/(1+tasa)^t, adimensional
tipo = next(t for t in datos["tipos_cpd"] if t["id"] == PERFIL)

filas = []
for p in datos["provincias"]:
    perfil = p["perfiles"][PERFIL]
    flujo = float(perfil["finanzas"]["flujo_caja_anual_eur"])  # € al año
    inversion = float(perfil["capex_eur"])  # € en el año 0
    van = float(perfil["van_eur"])  # € (valor guardado, el que ordena el mapa)
    van_formula = -inversion + flujo * factor_anualidad
    filas.append(
        {
            "provincia": p["provincia"],
            "temp_c": p["temp_media_anual_c"],
            "pue": perfil.get("pue", p.get("pue")),
            "flujo_eur": flujo,
            "inversion_eur": inversion,
            "van_eur": van,
            "van_formula_eur": round(van_formula, 2),
            "diferencia_eur": round(van_formula - van, 2),
            "clase": perfil["rentabilidad_clase"],
        }
    )

filas.sort(key=lambda f: f["van_eur"], reverse=True)  # el orden de la lista del mapa: VAN de mayor a menor
for puesto, fila in enumerate(filas, start=1):
    fila["puesto"] = puesto
no_cuadran = [f["provincia"] for f in filas if abs(f["diferencia_eur"]) > TOLERANCIA_EUR]
inversiones = sorted({f["inversion_eur"] for f in filas})

salida = {
    "fuente": str(ORIGEN.relative_to(RAIZ)).replace("\\", "/"),
    "version": datos.get("version", VERSION),
    "perfil": PERFIL,
    "potencia_ti_mw": tipo["potencia_ti_mw"],
    "inversion_eur": inversiones[0] if len(inversiones) == 1 else None,
    "tasa_descuento": tasa,
    "vida_util_anos": vida,
    "factor_anualidad": round(factor_anualidad, 6),
    "comprobacion": {
        "tolerancia_eur": TOLERANCIA_EUR,
        "max_diferencia_abs_eur": max(abs(f["diferencia_eur"]) for f in filas),
        "no_cuadran": no_cuadran,
    },
    "provincias": filas,
}
destino = Path(__file__).with_name("van_por_provincia.json")  # junto a este script
destino.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"{len(filas)} provincias, factor {factor_anualidad:.4f}, VAN {filas[-1]['van_eur'] / 1e6:+.2f} a {filas[0]['van_eur'] / 1e6:+.2f} M€")
print(f"máx. |fórmula - guardado| = {salida['comprobacion']['max_diferencia_abs_eur']:.2f} €; no cuadran: {no_cuadran or 'ninguna'}")
print("->", destino)
