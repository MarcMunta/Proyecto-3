"""Cifras de «Arquitectura del scoring»: la diapositiva y el PDF leen todo de aquí.

Nada se escribe a mano. Las cifras salen de:
- ``config/settings.yaml`` (pesos de cada tipo de CPD, peso de la demanda y de la red otorgada, umbrales de los filtros),
  leído con ``cpd.config.cargar_settings``;
- ``cpd.scoring.INDICADORES_POR_BLOQUE`` (qué indicadores forman cada bloque y en qué sentido cuentan);
- la versión activa del mapa (``frontend/public/data/publicacion.json`` → ``versiones/<versión>/``), la misma que ve la web;
- el almacén publicado, en solo lectura (población de cada provincia, para el ejemplo de la demanda).

``reunir()`` comprueba con ``assert`` que las cuentas cuadran: los pesos suman 1, la viabilidad técnica y la idoneidad
recalculadas coinciden con las publicadas, y la nota de demanda sale de la población. Si un dato cambia y deja de
cuadrar, el generador se para en lugar de publicar una cifra falsa.
"""
from __future__ import annotations

import html
import json
import math
import sys
from collections import Counter
from pathlib import Path
from typing import Any

import duckdb

CARPETA = Path(__file__).resolve().parent
RAIZ = CARPETA.parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from cpd.config import cargar_settings  # noqa: E402
from cpd.publicar import ruta_almacen_publicado  # noqa: E402
from cpd.scoring import INDICADORES_POR_BLOQUE  # noqa: E402

WEB = RAIZ / "frontend" / "public" / "data"
TIPOS = ("edge", "colocation", "hiperescala", "ia")
EJEMPLO = "15"           # A Coruña: la provincia de la presentación
COMPARADA = "24"         # León: la mejor idoneidad del campus de IA, pero en «baja»
TIPO_EJEMPLO = "ia"

# Nombres cortos de los bloques, en el orden de settings.yaml.
BLOQUES: dict[str, str] = {
    "energia": "Energía", "agua_refrigeracion": "Agua y refrigeración", "conectividad": "Conectividad",
    "riesgos_naturales": "Riesgos naturales", "suelo_regulatorio": "Suelo", "costes": "Costes",
    "mercado_talento": "Mercado y talento", "impacto": "Impacto",
}
NOMBRE_TIPO: dict[str, str] = {"edge": "Edge", "colocation": "Colocation", "hiperescala": "Hiperescala", "ia": "Campus IA"}

# Indicadores que salen de un modelo o de las fórmulas de operación (lo demás son datos medidos):
# - la cobertura renovable es la previsión de dos modelos (generación renovable ÷ demanda de la comunidad);
# - el PUE, el OPEX, las emisiones y el peso en el consumo local salen del consumo del CPD, que depende del PUE según
#   el clima (cpd.scoring.simular_municipio → cpd.simulator), con la temperatura real de los últimos 12 meses.
DE_MODELO: dict[str, str] = {
    "cobertura_renovable_pct": "renovable",
    "pue_aplicado": "operacion",
    "opex_eur": "operacion",
    "co2_t": "operacion",
    "impacto_local_pct": "operacion",
}
ETIQUETA_MODELO: dict[str, str] = {
    "renovable": "Renovable ÷ demanda (2 modelos)",
    "operacion": "Operación: clima → PUE → consumo",
    "datos": "Datos medidos",
}


def num(x: float, d: int = 0) -> str:
    """Número con formato español: 1.234,5."""
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x: float, d: int = 0) -> str:
    """Porcentaje con formato español (x ya en %): «12,5 %»."""
    return f"{num(x, d)} %"


def e(texto: Any) -> str:
    """Texto escapado para HTML."""
    return html.escape(str(texto))


def _json(ruta: Path) -> Any:
    return json.loads(ruta.read_text(encoding="utf-8"))


def _poblaciones() -> dict[str, tuple[str, float]]:
    """Código de provincia → (nombre, población) de ``gold.provincias_actual`` (la que usa el mapa)."""
    con = duckdb.connect(str(ruta_almacen_publicado()), read_only=True)
    try:
        filas = con.execute("SELECT codigo_provincia, provincia, poblacion FROM gold.provincias_actual").fetchall()
    finally:
        con.close()
    return {str(c).zfill(2): (n, float(p)) for c, n, p in filas if p is not None}


def _bloque_de_modelo(indicadores: list[dict[str, Any]]) -> list[str]:
    """Modelos que alimentan un bloque, sin repetir y en orden de aparición."""
    vistos: list[str] = []
    for i in indicadores:
        m = DE_MODELO.get(i["columna"])
        if m and m not in vistos:
            vistos.append(m)
    return vistos


def reunir() -> dict[str, Any]:
    """Todas las cifras de la diapositiva y del PDF, comprobadas."""
    settings = cargar_settings()
    puntero = _json(WEB / "publicacion.json")
    version = puntero["version"]
    carpeta = WEB / "versiones" / version
    mapa = _json(carpeta / "provincias_simuladas.json")
    assert mapa.get("version") == version, "El mapa no es de la versión activa"
    provincias = {p["codigo_provincia"]: p for p in mapa["provincias"]}
    assert len(provincias) == 52

    # ---- Bloques e indicadores: lo publicado tiene que ser lo mismo que cpd.scoring
    bloques = []
    publicados = {b["id"]: b["indicadores"] for b in mapa["bloques"]}
    for bid, nombre in BLOQUES.items():
        codigo = [(c, "mayor" if s > 0 else "menor") for c, s in INDICADORES_POR_BLOQUE[bid]]
        assert codigo == [(i["columna"], i["mejor"]) for i in publicados[bid]], f"El bloque {bid} no cuadra con el código"
        ind = [{**i, "modelo": DE_MODELO.get(i["columna"], "datos")} for i in publicados[bid]]
        bloques.append({"id": bid, "nombre": nombre, "indicadores": ind, "modelos": _bloque_de_modelo(ind)})
    assert all(c in {i["columna"] for b in bloques for i in b["indicadores"]} for c in DE_MODELO)

    # ---- Tipos de CPD: pesos de settings.yaml, iguales a los publicados
    conf = settings["tipos_cpd"]["tipos"]
    tipos = []
    for tid in TIPOS:
        publicado = next(t for t in mapa["tipos_cpd"] if t["id"] == tid)
        pesos = {b: float(conf[tid]["pesos"][b]) for b in BLOQUES}
        assert abs(sum(pesos.values()) - 1) < 1e-9, f"Los pesos de {tid} no suman 1"
        assert all(abs(pesos[b] - publicado["pesos"][b]) < 1e-9 for b in BLOQUES)
        pd_, po = float(conf[tid].get("peso_demanda") or 0), float(conf[tid].get("peso_red_otorgada") or 0)
        assert abs(pd_ - (publicado.get("peso_demanda") or 0)) < 1e-9 and abs(po - (publicado.get("peso_red_otorgada") or 0)) < 1e-9
        perfiles = {c: p["perfiles"][tid] for c, p in provincias.items()}
        estados = Counter(v["estado"] for v in perfiles.values())
        clases = Counter(v["rentabilidad_clase"] for v in perfiles.values())
        validas = [c for c, v in perfiles.items() if v["rentabilidad_clase"] != "no_rentable"]
        validas.sort(key=lambda c: -perfiles[c]["score_idoneidad"])
        n = len(validas)
        # Puestos por idoneidad que pedirían «alta» o «media» pero quedan en «baja» por la red o por la mano de obra.
        topados = [c for k, c in enumerate(validas) if k < 2 * n / 3 and perfiles[c]["rentabilidad_clase"] == "baja"]
        sin_red = [c for c in topados if perfiles[c].get("red_suficiente") is False]
        sin_obra = [c for c in topados if c not in sin_red and (perfiles[c].get("cobertura_mano_obra_obra") or 9) < 1]
        assert len(sin_red) + len(sin_obra) == len(topados), f"{tid}: hay provincias en «baja» sin motivo conocido"
        descartadas = [{"provincia": provincias[c]["provincia"],
                        "motivo": next((m for m in v["motivos"] if "Pendiente" not in m), "")}
                       for c, v in perfiles.items() if v["estado"] == "No viable"]
        orden_web = sorted(perfiles, key=lambda c: ({"alta": 0, "media": 1, "baja": 2}.get(perfiles[c]["rentabilidad_clase"], 3),
                                                    -(perfiles[c]["van_eur"] or -1e18)))
        van_validas = [perfiles[c]["van_eur"] for c in validas]
        tipos.append({
            "id": tid, "nombre": NOMBRE_TIPO[tid], "nombre_largo": conf[tid]["nombre"],
            "potencia_mw": float(conf[tid]["potencia_ti_mw"]), "latencia_ms": float(conf[tid]["latencia_max_ms"]),
            "pesos": pesos, "peso_demanda": pd_, "peso_red": po, "peso_tecnica": 1 - pd_ - po,
            "validacion": publicado.get("validacion") or {}, "proyectos": publicado.get("proyectos_anunciados") or [],
            "importancia": {f["id"]: f for f in publicado.get("importancia") or []},
            "estados": dict(estados), "clases": dict(clases), "n_validas": n,
            "topados_red": len(sin_red), "topados_obra": len(sin_obra), "descartadas": descartadas,
            "van_min": min(van_validas), "van_max": max(van_validas),
            "top": [{"provincia": provincias[c]["provincia"], "idoneidad": perfiles[c]["score_idoneidad"],
                     "clase": perfiles[c]["rentabilidad_clase"]} for c in validas[:5]],
            "puesto_idoneidad_ejemplo": validas.index(EJEMPLO) + 1 if EJEMPLO in validas else None,
            "puesto_web_ejemplo": orden_web.index(EJEMPLO) + 1,
            "primera_web": provincias[orden_web[0]]["provincia"],
            "altas": [{"provincia": provincias[c]["provincia"], "van": perfiles[c]["van_eur"]}
                      for c in orden_web if perfiles[c]["rentabilidad_clase"] == "alta"],
        })

    # ---- Ejemplo: A Coruña. La viabilidad técnica y la idoneidad se recalculan y tienen que dar lo publicado
    # (tolerancia 0,1: las piezas publicadas van redondeadas a un decimal).
    ejemplos = {}
    for tid in TIPOS:
        t = next(x for x in tipos if x["id"] == tid)
        v = provincias[EJEMPLO]["perfiles"][tid]
        sub = {b: float(v["sub_scores"][b]) for b in BLOQUES}
        aportes = {b: t["pesos"][b] * sub[b] for b in BLOQUES}
        tecnica = sum(aportes.values())
        assert abs(tecnica - v["score_viabilidad"]) <= 0.1, f"Viabilidad técnica de A Coruña ({tid}) no cuadra"
        idoneidad = t["peso_demanda"] * v["score_demanda"] + t["peso_red"] * v["score_red_otorgada"] + t["peso_tecnica"] * v["score_viabilidad"]
        assert abs(idoneidad - v["score_idoneidad"]) <= 0.1, f"Idoneidad de A Coruña ({tid}) no cuadra"
        ejemplos[tid] = {"sub": sub, "aportes": aportes, "tecnica": v["score_viabilidad"], "idoneidad": v["score_idoneidad"],
                         "demanda": v["score_demanda"], "red": v["score_red_otorgada"], "clase": v["rentabilidad_clase"],
                         "van": v["van_eur"], "pue": v["pue"], "estado": v["estado"],
                         "equilibrio": v.get("precio_equilibrio_electricidad_eur_mwh")}

    # ---- Demanda = población en escala logarítmica, de 0 (la menor) a 100 (la mayor)
    pob = _poblaciones()
    logs = {c: math.log(p) for c, (_, p) in pob.items()}
    lmin, lmax = min(logs.values()), max(logs.values())
    nota = {c: (x - lmin) / (lmax - lmin) * 100 for c, x in logs.items()}
    for c in (EJEMPLO, COMPARADA):
        assert abs(nota[c] - provincias[c]["perfiles"][TIPO_EJEMPLO]["score_demanda"]) < 0.06, "La nota de demanda no cuadra"
    menor, mayor = min(pob, key=lambda c: pob[c][1]), max(pob, key=lambda c: pob[c][1])
    demanda = {
        "menor": (pob[menor][0], pob[menor][1]), "mayor": (pob[mayor][0], pob[mayor][1]),
        "ejemplo": (provincias[EJEMPLO]["provincia"], pob[EJEMPLO][1], nota[EJEMPLO]),
        "comparada": (provincias[COMPARADA]["provincia"], pob[COMPARADA][1], nota[COMPARADA]),
    }
    # Campus de IA: las provincias con más idoneidad que A Coruña y por qué no quedan por delante en la web.
    ref = provincias[EJEMPLO]["perfiles"][TIPO_EJEMPLO]["score_idoneidad"]
    por_delante = []
    for c, p in provincias.items():
        v = p["perfiles"][TIPO_EJEMPLO]
        if v["rentabilidad_clase"] == "no_rentable" or v["score_idoneidad"] <= ref:
            continue
        motivo = ("red" if v.get("red_suficiente") is False
                  else "obra" if (v.get("cobertura_mano_obra_obra") or 9) < 1 else "tercio")
        por_delante.append({"provincia": p["provincia"], "idoneidad": v["score_idoneidad"], "clase": v["rentabilidad_clase"],
                            "motivo": motivo})
    por_delante.sort(key=lambda x: -x["idoneidad"])
    assert all(x["clase"] != "alta" for x in por_delante), "Hay una «alta» con más idoneidad que A Coruña"

    leon = provincias[COMPARADA]["perfiles"][TIPO_EJEMPLO]
    comparada = {"idoneidad": leon["score_idoneidad"], "clase": leon["rentabilidad_clase"],
                 "tecnica": leon["score_viabilidad"], "red": leon["score_red_otorgada"],
                 "obra": leon.get("parados_construccion_industria"), "obra_pide": leon.get("trabajadores_obra_pico"),
                 "motivos": [m for m in leon["motivos"] if "Pendiente" not in m]}

    # Paso 2, ejemplo: conectividad de A Coruña = media de sus dos indicadores con dato, cada uno de 0 a 100 (menos es mejor).
    conectividad = []
    for col in ("latencia_rtt_ms", "latencia_hubs_rtt_ms"):
        vals = {c: p[col] for c, p in provincias.items() if p.get(col) is not None}
        cmin, cmax = min(vals, key=vals.get), max(vals, key=vals.get)
        x = vals[EJEMPLO]
        conectividad.append({"columna": col, "valor": x, "min": vals[cmin], "min_de": provincias[cmin]["provincia"],
                             "max": vals[cmax], "max_de": provincias[cmax]["provincia"],
                             "nota": 100 - (x - vals[cmin]) / (vals[cmax] - vals[cmin]) * 100})
    nota_con = sum(i["nota"] for i in conectividad) / len(conectividad)
    assert abs(nota_con - ejemplos[TIPO_EJEMPLO]["sub"]["conectividad"]) < 0.06, "El ejemplo de conectividad no cuadra"
    # La mejor provincia de cada bloque (colocation) no siempre saca 100: el 0-100 es por indicador.
    mejor_bloque = {}
    for b in BLOQUES:
        notas = {c: p["perfiles"]["colocation"]["sub_scores"][b] for c, p in provincias.items()
                 if p["perfiles"]["colocation"]["sub_scores"][b] is not None}
        c = max(notas, key=notas.get)
        mejor_bloque[b] = (provincias[c]["provincia"], notas[c])
    assert any(v < 99.5 for _, v in mejor_bloque.values())

    # PUE según el clima (cpd.simulator.pue_estimado) para A Coruña: base + subida por grado × (T − 15 °C), acotado.
    temp = float(provincias[EJEMPLO]["temp_media_anual_c"])
    pue = {}
    for tid, base_def in (("colocation", 1.45), ("ia", None)):
        base = float(conf[tid].get("pue_base") or base_def)
        grado = float(conf[tid].get("pue_por_grado") or 0.01)
        valor = max(1.02, base + min(max(grado * (temp - 15), -0.10), 0.15))
        assert abs(valor - provincias[EJEMPLO]["perfiles"][tid]["pue"]) < 0.002, f"PUE de A Coruña ({tid}) no cuadra"
        pue[tid] = {"base": base, "grado": grado, "valor": valor}
    pue["temp"] = temp

    # Los 9 modelos: para qué sirven (fichas) y si ganan a su referencia sin entrenar (Diebold-Mariano u otra prueba).
    fichas = _json(RAIZ / "data" / "curated" / "modelos" / "fichas_modelos.json")
    signif = _json(RAIZ / "data" / "curated" / "modelos" / "significancia_modelos.json")
    clave_signif = {"demanda": "anual/demanda", "generacion_renovable": "anual/generacion_renovable",
                    "temperatura": "anual/temperatura", "reservas": "anual/reservas", "operacion": "operacion",
                    "precio_luz_dia": "precio_luz/1", "precio_luz_anio": "precio_luz/365", "sismico": "sismico",
                    "cpd_municipal": "cpd_municipal"}
    modelos = []
    for f in fichas["fichas"]:
        s = signif[clave_signif[f["id"]]]
        modelos.append({"id": f["id"], "nombre": f["nombre"], "uso": f["uso"], "uso_texto": fichas["usos"][f["uso"]],
                        "prueba": s["prueba"], "referencia": s["referencia"], "p": s["p_valor"], "mejora": s["mejora_pct"],
                        "significativo": s["significativo"], "usa_referencia": s["usa_referencia"]})
    assert len(modelos) == 9 and sum(m["uso"] == "decision" for m in modelos) == 3

    um = settings["umbrales"]
    return {
        "conectividad": conectividad, "mejor_bloque": mejor_bloque, "pue": pue, "modelos": modelos,
        "escenarios_precio": mapa["escenarios_precio"],
        "latencias": {tid: float(conf[tid]["latencia_max_ms"]) for tid in TIPOS},
        "version": version, "mes": mapa["mes_referencia"], "precio_luz": mapa["precio_luz_usado_eur_mwh"],
        "metodo": mapa["metodo"], "sin_dato_provincial": mapa["no_evaluado_a_escala_provincial"],
        "bloques": bloques, "tipos": tipos, "ejemplos": ejemplos, "demanda": demanda, "comparada": comparada,
        "por_delante": por_delante,
        "umbrales": um, "n_indicadores": sum(len(b["indicadores"]) for b in bloques),
        "n_con_dato": sum(i["con_datos"] for b in bloques for i in b["indicadores"]),
        "por_defecto": settings["tipos_cpd"]["por_defecto"],
    }


if __name__ == "__main__":
    d = reunir()
    print(d["version"], d["mes"], d["precio_luz"], f"{d['n_con_dato']}/{d['n_indicadores']} indicadores con dato")
    for t in d["tipos"]:
        print(t["id"], t["clases"], "topados red/obra", t["topados_red"], t["topados_obra"], "A Coruña web", t["puesto_web_ejemplo"],
              "1.ª", t["primera_web"], [a["provincia"] for a in t["altas"]][:3])
    print({k: (round(v["tecnica"], 1), round(v["idoneidad"], 1), v["clase"]) for k, v in d["ejemplos"].items()})
    print(d["demanda"], d["comparada"])
