"""Datos y cálculos del documento «Por qué A Coruña» (presentación del Proyecto 3).

Todo sale de la publicación del mapa (``frontend/public/data/provincias_simuladas.json``) y del código del proyecto
(``cpd.scoring``, ``cpd.simulator`` y ``frontend/scripts/simular_provincias.py``). Nada se escribe a mano: cuando un
número se puede volver a calcular, se recalcula y se compara con el publicado; si no coincide, el script se para.

Las funciones puras de arriba (orden de la web, idoneidad, tercios, anualidad) no necesitan los datos y tienen test en
``tests/test_por_que_a_coruna.py``.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from dataclasses import fields, replace
from pathlib import Path
from typing import Any

RAIZ = Path(__file__).resolve().parents[3]
PUBLICADO = RAIZ / "frontend" / "public" / "data" / "provincias_simuladas.json"
CODIGO = "15"  # A Coruña (código INE de provincia)
ORDEN_CLASE = {"alta": 3, "media": 2, "baja": 1, "no_rentable": 0}


# ---------------------------------------------------------------------------------------------------------------------
# Reglas del proyecto, sin datos (mismas fórmulas que la web y que simular_provincias.py)
# ---------------------------------------------------------------------------------------------------------------------

def orden_web(filas: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Orden de la lista de provincias de la web (``frontend/src/components/Ranking.tsx``).

    Primero la clase (alta, media, baja, descartada) y, dentro de cada clase, el VAN de mayor a menor; a igual VAN,
    la idoneidad y después el nombre.

    Args:
        filas: diccionarios con ``clase``, ``van``, ``idoneidad`` y ``nombre``.

    Returns:
        Las mismas filas en el orden de la web.
    """
    def clave(f: dict[str, Any]) -> tuple:
        van = f.get("van")
        idon = f.get("idoneidad")
        return (-ORDEN_CLASE.get(f.get("clase") or "", -1), -(van if van is not None else -math.inf),
                -(idon if idon is not None else -1), f.get("nombre", ""))

    return sorted(filas, key=clave)


def idoneidad(demanda: float, tecnica: float, red_otorgada: float, peso_demanda: float, peso_red: float) -> float:
    """Idoneidad 0-100 de una provincia para un tipo de CPD.

    Fórmula: idoneidad = peso_demanda × demanda + peso_red × red_otorgada + (1 − peso_demanda − peso_red) × técnica.
    """
    return peso_demanda * demanda + peso_red * red_otorgada + (1 - peso_demanda - peso_red) * tecnica


def clase_por_tercio(puesto: int, n: int, red_ok: bool = True, obra_ok: bool = True) -> str:
    """Clase de idoneidad por tercios (``clases_idoneidad`` de simular_provincias.py).

    Args:
        puesto: puesto de la provincia (1 = la mejor) entre las ``n`` sin descarte y con VAN > 0.
        n: número de provincias que entran en el reparto.
        red_ok: hay en la provincia un nudo con capacidad para el CPD (o ya otorgada).
        obra_ok: hay parados de construcción e industria para el pico de la obra.

    Returns:
        ``alta`` si puesto − 1 < n/3, ``media`` si < 2n/3 y ``baja`` en otro caso; sin red o sin obra, como mucho baja.
    """
    pos = puesto - 1
    clase = "alta" if pos < n / 3 else "media" if pos < 2 * n / 3 else "baja"
    return clase if red_ok and obra_ok else "baja"


def factor_anualidad(tasa: float, anos: int) -> float:
    """Valor actual de 1 € al año durante ``anos`` años: Σ_{t=1..n} 1/(1+tasa)^t = (1 − (1+tasa)^−n) / tasa."""
    return sum(1 / (1 + tasa) ** t for t in range(1, anos + 1))


def normalizar(valor: float, minimo: float, maximo: float, sentido: int) -> float:
    """Nota 0-100 min-max de ``cpd.scoring.normalizar_min_max`` para un valor: 100 siempre es lo mejor."""
    if maximo == minimo:
        return 100.0
    nota = (valor - minimo) / (maximo - minimo) * 100
    return nota if sentido > 0 else 100 - nota


# ---------------------------------------------------------------------------------------------------------------------
# Datos publicados y recálculo con el código del proyecto
# ---------------------------------------------------------------------------------------------------------------------

def _cerca(a: float | None, b: float | None, tolerancia: float) -> bool:
    return a is not None and b is not None and abs(a - b) <= tolerancia


def _comprobar(condicion: bool, mensaje: str) -> None:
    if not condicion:
        sys.exit(f"No cuadra con la publicación: {mensaje}. Vuelve a publicar el mapa o revisa el cálculo.")


def leer_publicado() -> dict[str, Any]:
    """Publicación del mapa (la misma que ve la web)."""
    return json.loads(PUBLICADO.read_text(encoding="utf-8"))


def _filas(pub: dict[str, Any], tipo: str) -> list[dict[str, Any]]:
    filas = []
    for p in pub["provincias"]:
        perfil = p["perfiles"][tipo]
        filas.append({
            "codigo": p["codigo_provincia"], "nombre": p["provincia"], "clase": perfil["rentabilidad_clase"],
            "van": perfil["van_eur"], "idoneidad": perfil["score_idoneidad"], "tecnica": perfil["score_viabilidad"],
            "demanda": perfil["score_demanda"], "red_otorgada": perfil["score_red_otorgada"], "pue": perfil["pue"],
            "temp": p["temp_media_anual_c"], "free_cooling": p["horas_free_cooling_anual"],
            "estres": p["estres_hidrico"], "red_ok": perfil["red_suficiente"],
            "parados": perfil["parados_construccion_industria"], "obreros": perfil["trabajadores_obra_pico"],
            "red_libre": p["red_nudo_max_libre_mw"], "red_otorgada_mw": p["red_ccaa_otorgada_mw"],
            "estado": perfil["estado"], "payback": perfil["payback_anos"], "roi": perfil["roi"],
            "equilibrio": perfil["precio_equilibrio_electricidad_eur_mwh"], "perfil": perfil, "provincia": p,
        })
    return filas


def _resumen_tipo(pub: dict[str, Any], tipo: str) -> dict[str, Any]:
    """Lista de la web, puestos y tercios de un tipo de CPD, con las comprobaciones de las reglas."""
    ficha = next(t for t in pub["tipos_cpd"] if t["id"] == tipo)
    filas = _filas(pub, tipo)
    web = orden_web(filas)
    entran = sorted([f for f in filas if f["clase"] != "no_rentable"], key=lambda f: -f["idoneidad"])
    n = len(entran)
    por_idoneidad = sorted(filas, key=lambda f: -f["idoneidad"])
    ac = next(f for f in filas if f["codigo"] == CODIGO)
    # Las reglas de este script reproducen la clase publicada de cada provincia del reparto.
    for puesto, f in enumerate(entran, start=1):
        obra_ok = f["parados"] is None or f["obreros"] is None or f["parados"] >= f["obreros"]
        _comprobar(clase_por_tercio(puesto, n, f["red_ok"], obra_ok) == f["clase"], f"clase de {f['nombre']} en {tipo}")
    peso_d = float(ficha.get("peso_demanda") or 0)
    peso_r = float(ficha.get("peso_red_otorgada") or 0)
    for f in filas:
        if f["tecnica"] is not None:
            calc = idoneidad(f["demanda"], f["tecnica"], f["red_otorgada"] or 0, peso_d, peso_r)
            _comprobar(_cerca(calc, f["idoneidad"], 0.1), f"idoneidad de {f['nombre']} en {tipo}")
    alta = [f for f in web if f["clase"] == "alta"]
    return {
        "id": tipo, "ficha": ficha, "filas": filas, "web": web, "entran": entran, "n": n, "alta": alta,
        "puesto_web": web.index(ac) + 1, "puesto_idoneidad": por_idoneidad.index(ac) + 1,
        "puesto_en_reparto": entran.index(ac) + 1 if ac in entran else None,
        "corte_alta": math.floor((n - 1) / 3) + 1 if n else 0,  # último puesto que aún es «alta» (pos < n/3)
        "ac": ac, "peso_demanda": peso_d, "peso_red": peso_r,
        "puesto_tecnica": sorted(filas, key=lambda f: -(f["tecnica"] or -1)).index(ac) + 1,
        "puesto_van": sorted(filas, key=lambda f: -(f["van"] if f["van"] is not None else -math.inf)).index(ac) + 1,
    }


def _detalle_tecnico(tipo: str, pub: dict[str, Any]) -> dict[str, Any]:
    """Recalcula con ``cpd.scoring.evaluar`` la puntuación técnica de las 52 provincias para un tipo y devuelve el
    desglose de A Coruña por bloque e indicador (valor, mínimo y máximo de España, nota 0-100)."""
    sys.path.insert(0, str(RAIZ / "src"))
    sys.path.insert(0, str(RAIZ / "frontend" / "scripts"))
    import pandas as pd  # noqa: PLC0415
    import simular_provincias as sp  # noqa: PLC0415
    from cpd.config import cargar_settings  # noqa: PLC0415
    from cpd.scoring import INDICADORES_POR_BLOQUE, evaluar, pesos_normalizados  # noqa: PLC0415
    from cpd.simulator import CPDParams  # noqa: PLC0415

    actual = sp._leer("provincias_actual", sp.CURADO)
    panel = sp._leer("panel_provincia_mes", sp.CURADO)
    settings = cargar_settings()
    validos = {f.name for f in fields(CPDParams)}
    params = CPDParams(**{k: v for k, v in settings["cpd_por_defecto"].items() if k in validos})
    df, meta = sp.entradas(actual, panel, sp.CURADO)
    _comprobar(_cerca(meta["precio_12m"], pub["precio_luz_usado_eur_mwh"], 0.01), "precio medio de la luz")
    ajustes = copy.deepcopy(settings)
    ajustes["precios"]["precio_electricidad_eur_mwh"] = meta["precio_12m"]
    _, tipos = sp.tipos_cpd(settings)
    ficha = tipos[tipo]
    campos = {k: ficha[k] for k in ("potencia_ti_mw", "inversion_eur", "personal", "latencia_max_ms", "pue_base",
                                    "pue_por_grado") if k in ficha}
    params_t = replace(params, **campos)
    if ficha.get("precio_venta_eur_kw_mes") is not None:
        ajustes["precios"]["precio_venta_eur_kw_mes"] = ficha["precio_venta_eur_kw_mes"]
    r = evaluar(df, params_t, ajustes, ficha.get("pesos")).set_index("codigo_provincia", drop=False)
    publicado = next(p for p in pub["provincias"] if p["codigo_provincia"] == CODIGO)["perfiles"][tipo]
    fila = r.loc[CODIGO]
    pesos = pesos_normalizados(ficha.get("pesos"), settings)
    nombres = {i["columna"]: i["nombre"] for b in pub["bloques"] for i in b["indicadores"]}
    bloques = []
    for bloque, indicadores in INDICADORES_POR_BLOQUE.items():
        filas = []
        for columna, sentido in indicadores:
            if columna not in r.columns:
                continue
            serie = pd.to_numeric(r[columna], errors="coerce")
            if serie.notna().sum() == 0 or pd.isna(serie.loc[CODIGO]):
                continue
            minimo, maximo, valor = float(serie.min()), float(serie.max()), float(serie.loc[CODIGO])
            filas.append({"columna": columna, "nombre": nombres.get(columna, columna), "sentido": sentido,
                          "valor": valor, "min": minimo, "max": maximo,
                          "nota": normalizar(valor, minimo, maximo, sentido)})
        sub = sum(f["nota"] for f in filas) / len(filas)
        _comprobar(_cerca(sub, publicado["sub_scores"][bloque], 0.06), f"bloque {bloque} de A Coruña ({tipo})")
        bloques.append({"id": bloque, "peso": pesos[bloque], "sub": sub, "aporte": pesos[bloque] * sub,
                        "indicadores": filas})
    tecnica = sum(b["aporte"] for b in bloques)
    _comprobar(_cerca(tecnica, publicado["score_viabilidad"], 0.06), f"técnica de A Coruña ({tipo})")
    _comprobar(_cerca(float(fila["van_eur"]), publicado["van_eur"], 1.0), f"VAN de A Coruña ({tipo})")
    # Demanda: logaritmo de la población normalizado entre la provincia menos y la más poblada.
    poblacion = pd.to_numeric(df.set_index("codigo_provincia")["poblacion"], errors="coerce")
    ln = poblacion.map(math.log)
    demanda = (ln.loc[CODIGO] - ln.min()) / (ln.max() - ln.min()) * 100
    _comprobar(_cerca(demanda, publicado["score_demanda"], 0.06), "demanda de A Coruña")
    return {
        "bloques": bloques, "tecnica": tecnica,
        "poblacion": float(poblacion.loc[CODIGO]), "poblacion_min": float(poblacion.min()),
        "poblacion_max": float(poblacion.max()), "demanda": demanda,
        "pob_min_nombre": r.loc[poblacion.idxmin(), "provincia"], "pob_max_nombre": r.loc[poblacion.idxmax(), "provincia"],
        "params": params_t, "precios": ajustes["precios"], "latencia_max_ms": params_t.latencia_max_ms,
        "dist_ixp_km": float(fila["dist_ixp_km"]),
    }


def _red_otorgada(pub: dict[str, Any]) -> dict[str, float]:
    """Nota 0-100 de la red ya otorgada a grandes consumos: log(1 + MW), min-max entre las 52 provincias."""
    mw = {p["codigo_provincia"]: float(p.get("red_ccaa_otorgada_mw") or 0) for p in pub["provincias"]}
    ln = {c: math.log1p(v) for c, v in mw.items()}
    lo, hi = min(ln.values()), max(ln.values())
    nota = (ln[CODIGO] - lo) / (hi - lo) * 100
    publicado = next(p for p in pub["provincias"] if p["codigo_provincia"] == CODIGO)["perfiles"]["ia"]["score_red_otorgada"]
    _comprobar(_cerca(nota, publicado, 0.06), "nota de red otorgada de A Coruña")
    return {"mw": mw[CODIGO], "min_mw": min(mw.values()), "max_mw": max(mw.values()), "nota": nota,
            "max_nombre": next(p["provincia"] for p in pub["provincias"] if float(p.get("red_ccaa_otorgada_mw") or 0) == max(mw.values()))}


def reunir() -> dict[str, Any]:
    """Todos los datos del documento, comprobados contra la publicación."""
    pub = leer_publicado()
    tipos = {t: _resumen_tipo(pub, t) for t in ("colocation", "ia", "hiperescala", "edge")}
    detalle = {t: _detalle_tecnico(t, pub) for t in ("colocation", "ia")}
    prov = {p["codigo_provincia"]: p for p in pub["provincias"]}
    ac = prov[CODIGO]
    sup = pub["supuestos_financieros"]
    # El VAN del documento se rehace a mano con las fórmulas del simulador y debe dar el publicado.
    for tipo in ("colocation", "ia"):
        fin = ac["perfiles"][tipo]["finanzas"]
        ingresos = fin["ingresos_alquiler_eur"] + fin["ingresos_energia_eur"]
        gastos = sum(fin[k] for k in ("opex_energia_eur", "opex_agua_eur", "opex_personal_eur",
                                       "opex_mantenimiento_eur", "opex_impuestos_eur"))
        _comprobar(_cerca(ingresos - gastos, fin["flujo_caja_anual_eur"], 2.0), f"flujo anual ({tipo})")
        van = -ac["perfiles"][tipo]["capex_eur"] + fin["flujo_caja_anual_eur"] * factor_anualidad(
            sup["tasa_descuento"], int(sup["vida_util_anos"]))
        _comprobar(_cerca(van, ac["perfiles"][tipo]["van_eur"], 5.0), f"VAN rehecho ({tipo})")
    return {"pub": pub, "tipos": tipos, "detalle": detalle, "prov": prov, "ac": ac,
            "red_otorgada": _red_otorgada(pub), "supuestos": sup}
