"""Crea el documento «Las fórmulas del mapa y de los modelos» (HTML y PDF A4).

Explica cada fórmula del mapa de provincias y de los modelos del Proyecto 3: qué pregunta responde, la fórmula con
sus símbolos y unidades, dónde está en el código (`fichero:función`) y un ejemplo resuelto con cifras reales, casi
siempre de A Coruña.

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe docs\\presentacion\\formulas\\generar.py

Cifras: la versión publicada del mapa (`frontend/public/data/publicacion.json` → `versiones/<versión>/`), el almacén
publicado (`cpd.publicar.ruta_almacen_publicado`, solo lectura) y los resultados de los modelos
(`data/curated/modelos/`). Cada ejemplo se recalcula aquí con las funciones del propio proyecto y se comprueba con
`assert` contra lo publicado: si una cifra no cuadra, el script se para y no crea el PDF.

Las fórmulas van en MathML (Chrome lo dibuja sin descargar nada) y los gráficos son SVG dibujados aquí, sin matplotlib.
El PDF se imprime con Chrome o Edge, igual que «Bronze, Silver y Gold» (`docs/presentacion/capas-y-limpieza`).
`presentacion.py`, en esta misma carpeta, reutiliza `reunir()` y `fichas()` para las diapositivas.
"""
from __future__ import annotations

import copy
import html
import json
import math
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import fields, replace
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd
from scipy import stats

CARPETA = Path(__file__).resolve().parent
RAIZ = CARPETA.parents[2]
for _ruta in (RAIZ / "src", RAIZ / "frontend" / "scripts"):
    if str(_ruta) not in sys.path:
        sys.path.insert(0, str(_ruta))

SALIDA_HTML = CARPETA / "formulas.html"
SALIDA_PDF = CARPETA / "Formulas_del_mapa_y_los_modelos.pdf"
DATOS = RAIZ / "frontend" / "public" / "data"
MODELOS = RAIZ / "data" / "curated" / "modelos"
NAVEGADORES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)
COR = "15"  # código INE de A Coruña, la provincia de los ejemplos
GALICIA = "12"  # código INE de su comunidad
TIPOS = ("edge", "colocation", "hiperescala", "ia")
NOMBRE_TIPO = {"edge": "Edge", "colocation": "Colocation", "hiperescala": "Hiperescala", "ia": "Campus de IA"}
NOMBRE_BLOQUE = {
    "energia": "Energía", "agua_refrigeracion": "Agua y refrigeración", "conectividad": "Conectividad",
    "riesgos_naturales": "Riesgos naturales", "suelo_regulatorio": "Suelo y regulación", "costes": "Costes",
    "mercado_talento": "Mercado y talento", "impacto": "Impacto",
}
REC = '<span class="rec">recomendación (no viene de clase)</span>'

ESTILO = """
@page { size: A4; margin: 15mm 16mm 16mm;
  @bottom-left { content: "Proyecto 3 · Las fórmulas del mapa y de los modelos"; font: 8pt "Segoe UI", Arial; color: #6b7078; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 8pt "Segoe UI", Arial; color: #6b7078; } }
* { box-sizing: border-box; }
body { margin: 0; font: 9.6pt/1.5 "Segoe UI", Arial, sans-serif; color: #191919; }
section { break-before: page; }
section.portada { break-before: auto; }
h1 { font-size: 36pt; line-height: 1.02; margin: 0 0 3mm; letter-spacing: -0.6pt; }
h2 { font-size: 17pt; line-height: 1.2; margin: 0 0 2.5mm; }
h2 .paso { color: #257de0; }
h3 { font-size: 11.5pt; margin: 0; break-after: avoid; }
p, ul, ol { margin: 0 0 2.4mm; orphans: 3; widows: 3; }
ul, ol { padding-left: 5mm; } li { margin-bottom: 1mm; }
strong, b { font-weight: 600; }
code { font: 8.4pt Consolas, "Cascadia Mono", monospace; background: #f1f3f6; border-radius: 3px; padding: 0 1mm; }
math { font-family: "Cambria Math", "STIX Two Math", math; }
.antetitulo { font-size: 9pt; letter-spacing: 0.4pt; text-transform: uppercase; color: #666; margin: 12mm 0 4mm; }
.sub { font-size: 13pt; line-height: 1.4; color: #3d4148; max-width: 165mm; margin-bottom: 6mm; }
.respuesta { border: 1.5px solid #257de0; background: #f2f7fd; border-radius: 8px; padding: 4mm 5mm; margin: 0 0 6mm; }
.respuesta .q { display: block; font-size: 12pt; color: #1d63b8; font-weight: 700; margin-bottom: 1.2mm; }
.respuesta math { font-size: 13pt; }
.fichas { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 0 0 6mm; }
.ficha-n { border: 1px solid #dde1e6; border-radius: 6px; padding: 3mm 3.5mm; break-inside: avoid; }
.ficha-n .grande { font-size: 21pt; font-weight: 700; line-height: 1.05; color: #1d63b8; }
.ficha-n .texto { font-size: 8.6pt; color: #3d4148; margin-top: 1mm; line-height: 1.35; }
.indice { display: grid; grid-template-columns: repeat(2, 1fr); gap: 3mm 6mm; margin-bottom: 5mm; }
.indice div { border-top: 2px solid #22262b; padding-top: 1.5mm; font-size: 9pt; }
.indice b { display: block; font-size: 10pt; }
.etiqueta { font-size: 8pt; letter-spacing: 0.4pt; text-transform: uppercase; color: #6b7078; margin: 3mm 0 1mm; }
.cadena { display: flex; align-items: stretch; gap: 1.5mm; margin: 1mm 0 5mm; }
.cadena div { flex: 1; border: 1px solid #dde1e6; border-top: 3px solid #257de0; border-radius: 5px; padding: 1.8mm 2mm;
  font-size: 8pt; line-height: 1.3; }
.cadena div b { display: block; font-size: 8.6pt; }
.cadena span.f { color: #1d63b8; font-weight: 700; }
.formula { border-top: 2px solid #22262b; padding-top: 2mm; margin: 0 0 6mm; break-inside: avoid; }
.formula .cab { display: flex; align-items: baseline; gap: 2.5mm; margin-bottom: 1mm; }
.formula .id { font-size: 8.6pt; font-weight: 700; color: #fff; background: #257de0; border-radius: 3px; padding: 0.2mm 1.6mm; }
.formula .pregunta { color: #1d63b8; font-weight: 600; margin-bottom: 1.5mm; }
.ecuacion { background: #f5f7fa; border-radius: 6px; padding: 2.4mm 4mm; margin: 0 0 2mm; font-size: 12.5pt; overflow: hidden; }
.ecuacion math { margin: 1.2mm 0; }
.dos { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }
dl.simbolos { display: grid; grid-template-columns: max-content 1fr; gap: 0.7mm 2.5mm; font-size: 8.6pt; margin: 0;
  line-height: 1.35; align-items: baseline; }
dl.simbolos dt { font-size: 10pt; } dl.simbolos dd { margin: 0; color: #2f3338; }
.donde { font-size: 8.2pt; color: #555b63; margin-top: 1.6mm; }
.donde code { font-size: 7.9pt; }
.ejemplo { border-left: 3px solid #0b7a1c; background: #f3faf4; border-radius: 0 5px 5px 0; padding: 2mm 3mm;
  font-size: 8.8pt; line-height: 1.45; min-width: 0; }
.ejemplo > b:first-child { display: block; color: #0b6618; margin-bottom: 0.6mm; }
.ejemplo math { font-size: 10.5pt; }
.ejemplo .cuenta { margin: 1mm 0 0; overflow: hidden; }
.ejemplo .cuenta math { margin: 1.4mm 0; }
.idea { font-size: 8.8pt; margin-top: 1.6mm; color: #2f3338; }
.idea::before { content: "En clase: "; font-weight: 700; color: #1d63b8; }
.rec { font-size: 7.6pt; color: #8a4f00; background: #fdf1df; border-radius: 3px; padding: 0 1.2mm; white-space: nowrap; }
.caja { border: 1px solid #dde1e6; background: #f7f8fa; border-radius: 6px; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.aviso { border: 1px solid #ebc79b; background: #fdf5ea; border-radius: 6px; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.caja > b:first-child, .aviso > b:first-child { display: block; margin-bottom: 1mm; }
table { border-collapse: collapse; width: 100%; margin: 1.5mm 0 3mm; font-size: 8.5pt; line-height: 1.35; }
th, td { text-align: left; vertical-align: top; padding: 1mm 1.8mm; border-bottom: 1px solid #e3e6ea; }
th { background: #f1f3f6; font-weight: 600; } tr { break-inside: avoid; } thead { display: table-header-group; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
tr.destacada td { background: #eef4fc; font-weight: 600; }
tr.total td { border-top: 1.5px solid #9aa1aa; font-weight: 700; }
.ejemplo table { margin: 1mm 0 1.5mm; font-size: 8.1pt; background: #fff; }
.ejemplo th, .ejemplo td { padding: 0.6mm 1.4mm; }
figure { margin: 2mm 0 3mm; break-inside: avoid; }
figure svg.grafico { width: 100%; height: auto; display: block; }
svg.grafico text { font-family: "Segoe UI", Arial, sans-serif; }
figcaption { font-size: 8.3pt; color: #555b63; margin-top: 1mm; line-height: 1.4; }
figcaption b { color: #22262b; }
.nota { font-size: 8.6pt; color: #555b63; }
.ok { color: #0b7a1c; font-weight: 700; } .ko { color: #c0392b; font-weight: 700; }
.ideas { counter-reset: idea; list-style: none; padding: 0; }
.ideas li { counter-increment: idea; border-left: 3px solid #257de0; background: #f5f8fc; padding: 2mm 3mm 2mm 10mm;
  border-radius: 0 5px 5px 0; margin-bottom: 2mm; position: relative; break-inside: avoid; }
.ideas li::before { content: counter(idea); position: absolute; left: 3mm; top: 2mm; font-weight: 700; color: #1d63b8; }
.difs li { margin-bottom: 2mm; break-inside: avoid; }
"""


# ---------------------------------------------------------------------------------------------------------------------
# Formato
# ---------------------------------------------------------------------------------------------------------------------

def num(x: float, d: int = 0) -> str:
    """Número con separadores de España (1.234.567,8) y signo menos tipográfico."""
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".").replace("-", "−")


def pct(x: float, d: int = 1) -> str:
    return f"{num(x, d)} %"


def eur(x: float, d: int = 0) -> str:
    return f"{num(x, d)} €"


def millones(x: float, d: int = 1) -> str:
    return f"{num(x / 1e6, d)} M€"


def e(texto: Any) -> str:
    return html.escape(str(texto))


# ---------------------------------------------------------------------------------------------------------------------
# MathML (Chrome lo dibuja sin descargar nada)
# ---------------------------------------------------------------------------------------------------------------------

def mi(x: str) -> str:
    """Variable (en redonda si tiene más de una letra)."""
    return f"<mi>{e(x)}</mi>"


def mn(x: str) -> str:
    return f"<mn>{x}</mn>"


def mo(x: str) -> str:
    return f"<mo>{x}</mo>"


def mt(x: str) -> str:
    """Texto dentro de una fórmula; los espacios de los extremos se conservan (Chrome los recorta en <mtext>)."""
    antes = '<mspace width="0.35em"/>' if x[:1] == " " else ""
    despues = '<mspace width="0.35em"/>' if x[-1:] == " " else ""
    return f"{antes}<mtext>{e(x.strip())}</mtext>{despues}"


def barra(x: str) -> str:
    """Media: letra con una raya encima (d̄, m̄, p̄)."""
    return f'<mover accent="true"><mi>{e(x)}</mi><mo>¯</mo></mover>'


def mr(*partes: str) -> str:
    return "<mrow>" + "".join(partes) + "</mrow>"


def cn(x: float, d: int = 1) -> str:
    """Número ya formateado a la española; el signo menos va como operador."""
    texto = num(x, d)
    if texto.startswith("−"):
        return mr(mo("−"), mn(texto[1:]))
    return mn(texto)


def fr(arriba: str, abajo: str) -> str:
    return f"<mfrac>{mr(arriba)}{mr(abajo)}</mfrac>"


def sb(base: str, indice: str) -> str:
    return f"<msub>{mr(base)}{mr(indice)}</msub>"


def sp(base: str, exponente: str) -> str:
    return f"<msup>{mr(base)}{mr(exponente)}</msup>"


def grande(op: str, abajo: str = "", arriba: str = "") -> str:
    if abajo and arriba:
        return f"<munderover><mo>{op}</mo>{mr(abajo)}{mr(arriba)}</munderover>"
    if abajo:
        return f"<munder><mo>{op}</mo>{mr(abajo)}</munder>"
    return f"<mo>{op}</mo>"


def suma(abajo: str = "", arriba: str = "") -> str:
    return grande("∑", abajo, arriba)


def par(*partes: str) -> str:
    return mr(mo("("), *partes, mo(")"))


def cor(*partes: str) -> str:
    return mr(mo("["), *partes, mo("]"))


def val(*partes: str) -> str:
    return mr(mo("|"), *partes, mo("|"))


def raiz(*partes: str) -> str:
    return f"<msqrt>{mr(*partes)}</msqrt>"


def ud(x: str) -> str:
    """Unidad tras una cifra, separada por un espacio fino (12,5 MWh)."""
    return f'<mspace width="0.2em"/><mi mathvariant="normal">{e(x)}</mi>'


def ecu(*partes: str, linea: bool = False) -> str:
    modo = "inline" if linea else "block"
    return f'<math display="{modo}">{mr(*partes)}</math>'


def ln(*partes: str) -> str:
    return mr(mi("ln"), mo("&#x2061;"), "<mspace width=\"0.17em\"/>", *partes)


X, IG, MAS, MENOS, APROX, PC = mo("×"), mo("="), mo("+"), mo("−"), mo("≈"), mo(";")


# ---------------------------------------------------------------------------------------------------------------------
# Datos y comprobaciones
# ---------------------------------------------------------------------------------------------------------------------

COMPROBADAS: list[str] = []


def comprobar(condicion: bool, que: str) -> None:
    """Para el script si una cifra recalculada no coincide con la publicada."""
    assert condicion, f"No cuadra: {que}"
    COMPROBADAS.append(que)


def cerca(a: float, b: float, tolerancia: float, que: str) -> None:
    comprobar(a is not None and b is not None and abs(float(a) - float(b)) <= tolerancia, f"{que}: {a} frente a {b}")


def _json(ruta: Path) -> Any:
    return json.loads(ruta.read_text(encoding="utf-8"))


def _anualidad(tasa: float, anios: int) -> float:
    """Valor hoy de 1 € al año durante `anios` años, descontado a `tasa` (adimensional)."""
    return sum(1 / (1 + tasa) ** t for t in range(1, anios + 1))


def reunir() -> dict[str, Any]:
    """Lee lo publicado, lo recalcula con el código del proyecto y comprueba que coincide (assert)."""
    from cpd import fases as cpd_fases
    from cpd import simulator as sim
    from cpd.config import cargar_settings
    from cpd.modelos import anual, escenarios, metricas, significancia
    from cpd.publicar import ruta_almacen_publicado
    from cpd.scoring import INDICADORES_POR_BLOQUE, evaluar, normalizar_min_max
    from cpd.simulator import CPDParams

    import simular_provincias as sp_

    COMPROBADAS.clear()
    pub = _json(DATOS / "publicacion.json")
    carpeta = DATOS / "versiones" / pub["version"]
    mapa = _json(carpeta / "provincias_simuladas.json")
    prev = _json(carpeta / "previsiones.json")
    sig = _json(MODELOS / "significancia_modelos.json")
    prov = {p["codigo_provincia"]: p for p in mapa["provincias"]}
    cor_ = prov[COR]
    comprobar(mapa["version"] == pub["version"], "versión del mapa = versión activa")

    # --- Entradas del mapa, desde el almacén publicado (solo lectura) ---------------------------------------------
    almacen = ruta_almacen_publicado()
    comprobar(pub["version"] in str(almacen), "el almacén es el de la versión activa")
    con = duckdb.connect(str(almacen), read_only=True)
    try:
        actual = con.execute("select * from gold.provincias_actual").df()
        panel = con.execute("select * from gold.panel_provincia_mes").df()
    finally:
        con.close()
    for tabla_ in (actual, panel):
        tabla_["codigo_provincia"] = tabla_["codigo_provincia"].astype(str).str.zfill(2)
    df, meta = sp_.entradas(actual, panel)
    cerca(meta["precio_12m"], mapa["precio_luz_usado_eur_mwh"], 0.005, "precio de la luz usado (media de 12 meses)")
    comprobar(meta["mes_referencia"] == mapa["mes_referencia"], "mes de referencia")
    entradas = df.set_index("codigo_provincia")

    # --- Simulación de los 4 tipos con el código del proyecto -------------------------------------------------------
    settings = cargar_settings()
    validos = {f.name for f in fields(CPDParams)}
    base = CPDParams(**{k: v for k, v in settings["cpd_por_defecto"].items() if k in validos})
    ajustes = copy.deepcopy(settings)
    ajustes["precios"]["precio_electricidad_eur_mwh"] = meta["precio_12m"]
    _, fichas_tipo = sp_.tipos_cpd(settings)
    res: dict[str, pd.DataFrame] = {}
    par_tipo: dict[str, tuple[Any, dict, dict]] = {}
    for tipo in TIPOS:
        ficha = fichas_tipo[tipo]
        campos = {k: ficha[k] for k in ("potencia_ti_mw", "inversion_eur", "personal", "latencia_max_ms", "pue_base",
                                        "pue_por_grado") if k in ficha}
        if "pue_base" in ficha:
            campos["pue"] = ficha["pue_base"]
        p_t = replace(base, **campos)
        a_t = copy.deepcopy(ajustes)
        if ficha.get("precio_venta_eur_kw_mes") is not None:
            a_t["precios"]["precio_venta_eur_kw_mes"] = ficha["precio_venta_eur_kw_mes"]
        r = evaluar(df, p_t, a_t, ficha.get("pesos")).set_index("codigo_provincia")
        res[tipo], par_tipo[tipo] = r, (p_t, a_t, ficha)
        for c, fila in prov.items():
            perfil = fila["perfiles"][tipo]
            for bloque, nota in perfil["sub_scores"].items():
                x = r.loc[c, f"sub_{bloque}"]
                if nota is None:
                    comprobar(pd.isna(x), f"{tipo} {c} sin nota de {bloque}")
                else:
                    cerca(round(float(x), 1), nota, 0.051, f"{tipo} {c} nota de {bloque}")
            cerca(r.loc[c, "score_global"], perfil["score_viabilidad"], 0.051, f"{tipo} {c} viabilidad técnica")
            cerca(r.loc[c, "van_eur"], perfil["van_eur"], 1.0, f"{tipo} {c} VAN")
            comprobar(r.loc[c, "estado"] == perfil["estado"], f"{tipo} {c} estado")

    # --- Demanda, red otorgada, idoneidad y clase ---------------------------------------------------------------------
    codigos = list(res["colocation"].index)
    poblacion = entradas["poblacion"].astype(float).reindex(codigos)
    demanda = pd.Series(np.asarray(normalizar_min_max(np.log(poblacion), 1), dtype=float), index=codigos)
    otorgada = pd.Series({c: prov[c]["red_ccaa_otorgada_mw"] for c in codigos}, dtype=float)
    red = pd.Series(np.asarray(normalizar_min_max(np.log1p(otorgada.fillna(0)), 1), dtype=float), index=codigos)
    idon: dict[str, pd.Series] = {}
    orden: dict[str, list[str]] = {}
    clases: dict[str, Counter] = {}
    for tipo in TIPOS:
        ficha = fichas_tipo[tipo]
        p_d, p_r = float(ficha.get("peso_demanda") or 0), float(ficha.get("peso_red_otorgada") or 0)
        r = res[tipo]
        tecnica = pd.to_numeric(r["score_global"], errors="coerce")
        idon[tipo] = p_d * demanda + p_r * red + (1 - p_d - p_r) * tecnica
        for c in codigos:
            perfil = prov[c]["perfiles"][tipo]
            cerca(round(float(demanda[c]), 1), perfil["score_demanda"], 0.051, f"{tipo} {c} demanda")
            cerca(round(float(red[c]), 1), perfil["score_red_otorgada"], 0.051, f"{tipo} {c} red otorgada")
            cerca(round(float(idon[tipo][c]), 1), perfil["score_idoneidad"], 0.051, f"{tipo} {c} idoneidad")
        resto = [c for c in codigos if r.loc[c, "estado"] != "No viable" and r.loc[c, "van_eur"] > 0]
        resto.sort(key=lambda c: idon[tipo][c], reverse=True)
        orden[tipo] = resto
        n = len(resto)
        for pos, c in enumerate(resto):
            perfil = prov[c]["perfiles"][tipo]
            tercio = "alta" if pos < n / 3 else "media" if pos < 2 * n / 3 else "baja"
            pico, parados = perfil.get("trabajadores_obra_pico"), perfil.get("parados_construccion_industria")
            obra_ok = pico is None or parados is None or parados >= pico
            esperado = tercio if perfil["red_suficiente"] and obra_ok else "baja"
            comprobar(perfil["rentabilidad_clase"] == esperado, f"{tipo} {c} clase")
        for c in set(codigos) - set(resto):
            comprobar(prov[c]["perfiles"][tipo]["rentabilidad_clase"] == "no_rentable", f"{tipo} {c} no rentable")
        clases[tipo] = Counter(prov[c]["perfiles"][tipo]["rentabilidad_clase"] for c in codigos)

    # --- Filtros y latencia (A Coruña) ----------------------------------------------------------------------------------
    co_pub, ia_pub, ed_pub = (cor_["perfiles"][t] for t in ("colocation", "ia", "edge"))
    dist_ixp = float(entradas.loc[COR, "dist_ixp_km"])
    lat = settings["latencia"]
    latencia = sim.latencia_rtt_ms(dist_ixp, lat["factor_ruta"], lat["ms_rtt_por_km"])
    cerca(round(latencia, 2), cor_["latencia_rtt_ms"], 0.001, "latencia RTT de A Coruña")
    comprobar(ed_pub["estado"] == "No viable" and latencia > fichas_tipo["edge"]["latencia_max_ms"], "edge No viable")
    cerca(100 * co_pub["filtros_evaluados"] / co_pub["filtros_totales"], co_pub["cobertura_filtros_pct"], 0.05,
          "cobertura de filtros")

    # --- Normalización y bloque de energía (A Coruña, campus de IA) -------------------------------------------------
    r_ia = res["ia"]
    filas_energia = []
    for col, sentido in INDICADORES_POR_BLOQUE["energia"]:
        serie = pd.to_numeric(r_ia[col] if col in r_ia else entradas[col].reindex(r_ia.index), errors="coerce")
        nota = pd.Series(np.asarray(normalizar_min_max(serie, sentido), dtype=float), index=serie.index)
        filas_energia.append({"col": col, "sentido": sentido, "valor": float(serie[COR]), "min": float(serie.min()),
                              "max": float(serie.max()), "nota": float(nota[COR]), "serie": serie,
                              "n": int(serie.notna().sum())})
    bloque_energia = float(np.nanmean([f["nota"] for f in filas_energia]))
    cerca(bloque_energia, r_ia.loc[COR, "sub_energia"], 1e-6, "energía = media de sus indicadores con dato")
    comprobar(all(p["perfiles"][t]["estado"] in ("Pendiente de verificar", "No viable") for p in prov.values() for t in TIPOS),
              "ninguna provincia sale «Viable» sin más")
    sin_dato = [f["col"] for f in filas_energia if f["n"] == 0]
    comprobar(sin_dato == ["dist_subestacion_km"], "la distancia a la subestación no tiene dato en ninguna provincia")
    # Ejemplo de «menos es mejor»: la latencia al punto neutro (bloque de conectividad)
    serie_lat = pd.to_numeric(r_ia["latencia_rtt_ms"], errors="coerce")
    nota_lat = pd.Series(np.asarray(normalizar_min_max(serie_lat, -1), dtype=float), index=serie_lat.index)
    fila_latencia = {"col": "latencia_rtt_ms", "sentido": -1, "valor": float(serie_lat[COR]), "min": float(serie_lat.min()),
                     "max": float(serie_lat.max()), "nota": float(nota_lat[COR]), "serie": serie_lat,
                     "n": int(serie_lat.notna().sum())}
    cerca(100 - 100 * (fila_latencia["valor"] - fila_latencia["min"]) / (fila_latencia["max"] - fila_latencia["min"]),
          fila_latencia["nota"], 1e-9, "mín-máx con sentido −1 de la latencia")
    fila_cob = next(f for f in filas_energia if f["col"] == "cobertura_renovable_pct")
    cerca(100 * (fila_cob["valor"] - fila_cob["min"]) / (fila_cob["max"] - fila_cob["min"]), fila_cob["nota"], 1e-9,
          "mín-máx con sentido +1 de la cobertura renovable")

    # --- Simulador: A Coruña, colocation y campus de IA -----------------------------------------------------------------
    pr = ajustes["precios"]
    precio = float(meta["precio_12m"])
    calc: dict[str, dict[str, Any]] = {}
    for tipo, pub_t in (("colocation", co_pub), ("ia", ia_pub)):
        p_t, a_t, ficha = par_tipo[tipo]
        r = res[tipo].loc[COR]
        temp = float(entradas.loc[COR, "temp_media_c"])
        pue = sim.pue_estimado(temp, p_t.tipo_refrigeracion, ficha.get("pue_base"), ficha.get("pue_por_grado"))
        cerca(pue, r["pue_aplicado"], 1e-9, f"{tipo} PUE")
        cerca(round(pue, 3), pub_t["pue"], 0.0005, f"{tipo} PUE publicado")
        ti, fc = p_t.potencia_ti_mw, p_t.factor_carga
        consumo = sim.consumo_anual_mwh(ti, fc, pue)
        fin = pub_t["finanzas"]
        cerca(consumo, fin["consumo_mwh"], 0.6, f"{tipo} consumo")
        agua_l = sim.agua_l_dia(ti, fc, p_t.wue_l_kwh)
        agua_m3 = sim.agua_m3_anual(ti, fc, p_t.wue_l_kwh)
        c_agua = sim.coste_agua_eur(agua_m3, pr["precio_agua_eur_m3"])
        cerca(c_agua, fin["opex_agua_eur"], 0.6, f"{tipo} agua")
        c_energia = sim.coste_energia_eur(consumo, p_t.autoproduccion_mwh, precio)
        cerca(c_energia, fin["opex_energia_eur"], 0.6, f"{tipo} energía")
        personal = p_t.personal * pr["salario_medio_eur"]
        mant = p_t.inversion_eur * pr["mantenimiento_pct_inversion"]
        imp = p_t.inversion_eur * pr["impuestos_locales_pct_inversion"]
        opex = c_energia + c_agua + personal + mant + imp
        for clave, valor in (("opex_personal_eur", personal), ("opex_mantenimiento_eur", mant), ("opex_impuestos_eur", imp)):
            cerca(valor, fin[clave], 0.6, f"{tipo} {clave}")
        cerca(opex, pub_t["opex_eur_anual"], 1.0, f"{tipo} OPEX")
        venta = a_t["precios"]["precio_venta_eur_kw_mes"]
        alquiler = sim.ingresos_anuales_eur(ti, venta, pr["ocupacion"])
        ing_energia = c_energia * pr["repercusion_energia_pct"]
        cerca(alquiler, fin["ingresos_alquiler_eur"], 0.6, f"{tipo} alquiler")
        cerca(ing_energia, fin["ingresos_energia_eur"], 0.6, f"{tipo} energía repercutida")
        flujo = alquiler + ing_energia - opex
        cerca(flujo, fin["flujo_caja_anual_eur"], 1.0, f"{tipo} flujo de caja")
        suelo = float(r["coste_suelo_eur"])
        capex = p_t.inversion_eur + suelo
        cerca(capex, pub_t["capex_eur"], 0.6, f"{tipo} CAPEX")
        vida, tasa = int(p_t.vida_util_anos), pr["tasa_descuento"]
        flujos = [flujo] * vida
        van = sim.van(flujos, tasa, capex)
        anualidad = _anualidad(tasa, vida)
        cerca(van, -capex + flujo * anualidad, 0.01, f"{tipo} VAN con la anualidad")
        cerca(van, pub_t["van_eur"], 1.0, f"{tipo} VAN publicado")
        roi = sim.roi(flujos, capex)
        cerca(round(roi, 4), pub_t["roi"], 0.00005, f"{tipo} ROI")
        payback = sim.payback_anos(flujos, capex)
        cerca(round(payback, 2), pub_t["payback_anos"], 0.005, f"{tipo} payback")
        cerca(capex / flujo, payback, 1e-9, f"{tipo} payback = CAPEX / flujo")
        pendiente = -consumo * (1 - pr["repercusion_energia_pct"]) * anualidad  # € de VAN por cada €/MWh
        equilibrio = precio - van / pendiente
        cerca(round(equilibrio, 2), pub_t["precio_equilibrio_electricidad_eur_mwh"], 0.005, f"{tipo} precio de equilibrio")
        escen = {}
        for esc in mapa["escenarios_precio"]:
            v_esc = van + (esc["precio_eur_mwh"] - precio) * pendiente
            clave = f"van_eur_precio_{esc['id']}"
            cerca(v_esc, pub_t[clave], 30.0, f"{tipo} VAN con {esc['id']}")
            escen[esc["id"]] = {"precio": esc["precio_eur_mwh"], "van": pub_t[clave], "desde": esc["desde"],
                                "hasta": esc["hasta"], "nombre": esc["nombre"]}
        co2 = sim.co2_t(consumo, p_t.pct_renovable, pr["factor_emision_t_mwh"])
        cerca(co2, r["co2_t"], 1e-6, f"{tipo} CO2")
        consumo_zona = float(entradas.loc[COR, "consumo_electrico_municipal_mwh"])
        impacto = sim.impacto_local_pct(consumo, consumo_zona)
        cerca(impacto, r["impacto_local_pct"], 1e-9, f"{tipo} impacto local")
        calc[tipo] = {
            "temp": temp, "pue": pue, "ti": ti, "fc": fc, "potencia_total": ti * pue, "consumo": consumo, "agua_l": agua_l,
            "agua_m3": agua_m3, "c_agua": c_agua, "c_energia": c_energia, "personal_n": p_t.personal, "personal": personal,
            "mant": mant, "imp": imp, "opex": opex, "venta": venta, "alquiler": alquiler, "ing_energia": ing_energia,
            "flujo": flujo, "suelo": suelo, "capex": capex, "vida": vida, "tasa": tasa, "anualidad": anualidad, "van": van,
            "roi": roi, "payback": payback, "pendiente": pendiente, "equilibrio": equilibrio, "co2": co2,
            "consumo_zona": consumo_zona, "impacto": impacto, "inversion": p_t.inversion_eur,
            "red_libre": cor_["red_nudo_max_libre_mw"], "red_ok": pub_t["red_suficiente"], "escenarios": escen,
            "idoneidad": float(idon[tipo][COR]), "tecnica": float(res[tipo].loc[COR, "score_global"]),
            "puesto": orden[tipo].index(COR) + 1 if COR in orden[tipo] else None, "n_rentables": len(orden[tipo]),
        }
    cerca(calc["colocation"]["consumo_zona"], cor_["demanda_ccaa_ultimos_12m_mwh"], 0.5,
          "consumo de la zona = demanda de Galicia en 12 meses")
    for tipo in ("colocation", "ia"):
        comprobar(calc[tipo]["red_libre"] >= calc[tipo]["potencia_total"] and calc[tipo]["red_ok"], f"red suficiente {tipo}")

    # Operación (modelo): misma fórmula del PUE con la temperatura redondeada y el mix real de la comunidad
    op = prev["operacion"]["provincias"][COR]
    pue_op = sim.pue_estimado(round(calc["colocation"]["temp"], 2), "aire")
    cerca(sim.consumo_anual_mwh(50, 0.8, pue_op), op["consumo_actual_mwh"], 0.6, "consumo del modelo de operación")
    ren_op = 1 - op["emisiones_actual_t"] / (op["consumo_actual_mwh"] * prev["operacion"]["factor_emision_t_mwh"])

    # --- Dimensionado por tipo ------------------------------------------------------------------------------------------
    for t_pub in mapa["tipos_cpd"]:
        dim = sim.dimensionado(t_pub["potencia_ti_mw"], t_pub["densidad_kw_rack"], t_pub["m2_sala_por_rack"])
        comprobar(int(dim["racks"]) == t_pub["racks"], f"racks {t_pub['id']}")
        cerca(dim["superficie_sala_m2"], t_pub["superficie_sala_m2"], 0.5, f"superficie {t_pub['id']}")

    # --- Cobertura renovable (Galicia) --------------------------------------------------------------------------------
    gal = prev["cobertura_renovable"]["ccaa"][GALICIA]
    cobertura = 100 * gal["renovable_prevista_mwh"] / gal["demanda_prevista_mwh"]
    cerca(round(cobertura, 1), gal["cobertura_prevista_pct"], 0.051, "cobertura renovable prevista de Galicia")
    cerca(round(cobertura, 1), cor_["cobertura_renovable_pct"], 0.051, "cobertura renovable de A Coruña en el mapa")
    cerca(round(100 * gal["renovable_12m_mwh"] / gal["demanda_12m_mwh"], 1), gal["cobertura_actual_pct"], 0.051,
          "cobertura renovable actual de Galicia")

    # --- Vida por fases (A Coruña, colocation) ------------------------------------------------------------------------
    t_co = next(t for t in mapa["tipos_cpd"] if t["id"] == "colocation")
    fases_cfg = cpd_fases.leer_fases(settings)
    fin_co = {k: float(res["colocation"].loc[COR, k]) for k in sp_.FINANZAS_FASES}
    sup_m2 = t_co["fases"]["supuestos"]["superficie_m2"]
    suelo_urb = float(entradas.loc[COR, "precio_suelo_urbano_eur_m2"])
    cerca(suelo_urb, cor_["precio_suelo_urbano_eur_m2"], 0.5, "precio del suelo urbano de A Coruña")
    parados = co_pub["parados_construccion_industria"]
    flujos_f = cpd_fases.flujos_provincia(fin_co, fases_cfg, t_co["inversion_eur"], suelo_urb * sup_m2,
                                         t_co["trabajadores_obra_pico"], parados, pr["ocupacion"], 20)
    van_f = cpd_fases.van_fases(flujos_f, pr["tasa_descuento"])
    pb_f = cpd_fases.payback_fases(flujos_f)
    for t, (f, rango) in enumerate(zip(flujos_f, t_co["fases"]["flujo"])):
        comprobar(rango["min"] - 1 <= f <= rango["max"] + 1, f"flujo por fases del año {t} dentro del rango publicado")
    comprobar(t_co["fases"]["van"]["min"] - 1 <= van_f <= t_co["fases"]["van"]["max"] + 1, "VAN por fases dentro del rango")
    fases = {"flujos": flujos_f, "van": van_f, "payback": pb_f, "supuestos": t_co["fases"]["supuestos"],
             "van_tipo": t_co["fases"]["van"], "suelo_urb": suelo_urb, "sup_m2": sup_m2, "parados": parados}

    # --- Precio de la luz (recalculado desde las previsiones guardadas) ----------------------------------------------
    pl = prev["precio_luz"]
    h1 = next(h for h in pl["horizontes"] if h["dias"] == 1)
    previs = pd.read_csv(MODELOS / "previsiones_precio_luz.csv", parse_dates=["origen", "fecha"])
    dia = previs[previs["horizonte_dias"] == 1]
    v0, v1 = (pd.Timestamp(x) for x in pl["periodos"]["validacion"])
    t0 = pd.Timestamp(pl["periodos"]["test"][0])
    val_ = dia[(dia["fecha"] >= v0) & (dia["fecha"] <= v1)]
    test_ = dia[dia["fecha"] >= t0]
    acierto_test = metricas.acierto_pct(test_["real"], test_[h1["modelo"]])
    acierto_regla = metricas.acierto_pct(test_["real"], test_[h1["regla"]])
    cerca(acierto_test, h1["acierto_test"], 0.0005, "acierto del precio de mañana en la prueba")
    cerca(acierto_regla, h1["regla_test"], 0.0005, "acierto de repetir el precio de hoy")
    cerca(metricas.acierto_pct(val_["real"], val_[h1["modelo"]]), h1["acierto_validacion"], 0.0005, "acierto en validación")
    perd_m = (val_["real"] - val_[h1["modelo"]]).abs()
    perd_r = (val_["real"] - val_[h1["regla"]]).abs()
    dm = significancia.diebold_mariano(perd_m, perd_r, 1)
    cerca(round(dm["estadistico"], 3), h1["contraste"]["estadistico"], 0.0005, "Diebold-Mariano del precio de mañana")
    comprobar(dm["n"] == h1["contraste"]["n"], "n del contraste")
    mejora_dm = 100 * (1 - perd_m.sum() / perd_r.sum())
    cerca(round(mejora_dm, 1), h1["contraste"]["mejora_pct"], 0.051, "mejora frente a la regla")
    ultima = test_.sort_values("fecha").iloc[-1]
    precio_luz = {"h1": h1, "acierto_test": acierto_test, "acierto_regla": acierto_regla, "dm": dm, "mejora": mejora_dm,
                  "ultima": ultima, "n_test": len(test_), "periodos": pl["periodos"], "datos": pl["datos"],
                  "mae_test": metricas.mae(test_["real"], test_[h1["modelo"]])}

    # Ahorro por mover carga
    ah = pl["ahorro"]
    ej = ah["ejemplo"]
    consumo_dia = 50 * 0.8 * 1.3 * 24
    cerca(consumo_dia, ej["consumo_diario_mwh"], 1e-9, "consumo diario del ejemplo de ahorro")
    mwh_anio = consumo_dia * ej["pct_movible"] / 100 * 2 * 52
    cerca(mwh_anio, ej["mwh_anio"], 1e-6, "MWh movidos al año")
    fila_modelo = next(f for f in ah["filas"] if f["id"] == "modelo")
    cerca(mwh_anio * fila_modelo["validacion"], ej["eur_anio"], 10.0, "€ ahorrados al año")

    # --- Modelos anuales: orígenes, combinación, intervalo ------------------------------------------------------------
    orig = anual.definir_origenes(pd.Timestamp("2026-06-01"))
    comprobar(len(orig.validacion) == 48, "48 orígenes de validación")
    comprobar(orig.validacion[0] == pd.Timestamp("2020-07-01") and orig.validacion[-1] == pd.Timestamp("2024-06-01"),
              "orígenes de validación 2020-07 a 2024-06 (model card de la demanda)")
    comprobar(orig.test == pd.Timestamp("2025-06-01"), "origen de test 2025-06")
    met_dem = pd.read_csv(MODELOS / "anual_metricas_demanda.csv")
    met_val = met_dem[met_dem["particion"] == "validacion"].set_index("modelo")
    met_test = met_dem[met_dem["particion"] == "test"].set_index("modelo")
    comb = float(met_val.loc["combinacion", "mape_pct"])
    mejor = met_val.drop(index="combinacion")["mape_pct"].idxmin()
    comprobar(mejor == prev["demanda"]["modelo"] == "ets", "el mejor individual es el ETS y es el publicado")
    comprobar(met_val.loc[mejor, "mape_pct"] < comb * (1 - anual.MARGEN_COMBINACION), "el ETS mejora la combinación en más de un 5 %")
    cerca(met_val.loc["ets", "acierto_pct"], prev["demanda"]["acierto_validacion"], 0.051, "acierto de la demanda (validación)")
    comprobar(abs(met_val.loc["ets", "acierto_pct"] - (100 - met_val.loc["ets", "mape_pct"])) > 0.3, "acierto ≠ 100 − MAPE")
    inferior = cor_["demanda_ccaa_prevision_inferior_mwh"] / cor_["demanda_ccaa_prevision_12m_mwh"]
    superior = cor_["demanda_ccaa_prevision_superior_mwh"] / cor_["demanda_ccaa_prevision_12m_mwh"]
    comprobar(inferior < 1 < superior, "intervalo alrededor de la previsión")

    # --- Sísmico: log-loss de la prueba, recalculada desde las celdas guardadas --------------------------------------
    # La t por ventanas usa la diferencia de log-loss de cada celda en cada ventana de validación, que no se guarda:
    # se cita la publicada (significancia_modelos.json) y no se recalcula.
    sis = prev["sismico"]
    metricas_sis = {(m["modelo"], m["particion"]): m for m in sis["metricas"]}
    celdas = pd.read_csv(MODELOS / "sismico_celdas.csv")
    p_c = celdas["prob_prueba"].clip(1e-6, 1 - 1e-6)
    perdida = -(celdas["objetivo"] * np.log(p_c) + (1 - celdas["objetivo"]) * np.log(1 - p_c))
    log_loss_x1000 = 1000 * float(perdida.mean())
    cerca(log_loss_x1000, metricas_sis[(sis["modelo"], "test")]["log_loss_x1000"], 0.0005,
          "log-loss ×1000 de la prueba del modelo sísmico")
    sismico = {"mejoras": [v["mejora_pct"] for v in sis["ventanas"] if v["particion"] == "validacion"],
               "sig": sig["sismico"], "log_loss": log_loss_x1000, "n_celdas": len(celdas),
               "con_terremoto": int(celdas["objetivo"].sum()), "modelo": sis["modelo"],
               "cor": next(p for p in sis["provincias"] if p["codigo"] == COR), "max": sis["provincias"][0],
               "metricas": metricas_sis, "referencia": sis["referencia"]}

    # --- CPD por municipio: matriz de confusión de los 50 primeros ------------------------------------------------------
    mun = prev["cpd_municipal"]
    mc = next(m for m in mun["clasificacion_examen"] if m["modelo"] == mun["modelo"])
    vp, fp, fn, vn = mc["vp"], mc["fp"], mc["fn"], mc["vn"]
    precision, recall = vp / (vp + fp), vp / (vp + fn)
    cerca(precision, mc["precision"], 0.005, "precisión")
    cerca(recall, mc["recall"], 0.005, "sensibilidad")
    cerca(fp / (fp + vn), mc["fpr"], 0.00005, "tasa de falsos positivos")
    cerca(2 * precision * recall / (precision + recall), mc["f1"], 0.005, "F1")
    cerca((vp + vn) / (vp + fp + fn + vn), mc["exactitud"], 0.00005, "exactitud")
    municipal = {"mc": mc, "ref_mc": next(m for m in mun["clasificacion_examen"] if m["modelo"] == "poisson_poblacion"),
                 "met": next(m for m in mun["metricas"] if m["zona"] == "España" and m["modelo"] == mun["modelo"]),
                 "ref": next(m for m in mun["metricas"] if m["zona"] == "España" and m["modelo"] == "poisson_poblacion"),
                 "tope": mun["tope"]}

    # --- Escenarios de demanda ------------------------------------------------------------------------------------------
    esc = prev["escenarios_demanda"]
    cerca(round(escenarios.energia_twh(esc["otorgada_mw"], esc["factor_utilizacion"]), 1), esc["otorgada_twh_anio"], 0.051,
          "TWh de la red otorgada")
    base_twh = esc["ultimo_real"]["valor"]
    for clave, k in (("otorgada_25", 0.25), ("otorgada_50", 0.5), ("otorgada_100", 1.0)):
        cerca(base_twh + k * esc["otorgada_twh_anio"], esc["final"][clave]["demanda_twh"], 0.11, f"escenario {clave}")
    cerca(base_twh + esc["otorgada_twh_anio"] + esc["pendiente_twh_anio"], esc["final"]["techo"]["demanda_twh"], 0.11,
          "escenario techo")

    # --- Regresión del VAN sobre la temperatura prevista (colocation) -------------------------------------------------
    temp_prev = pd.Series({c: (prev["temperatura"]["provincias"].get(c) or {}).get("media_prevista") for c in codigos},
                          dtype=float)
    van_co = pd.Series({c: prov[c]["perfiles"]["colocation"]["van_eur"] for c in codigos}, dtype=float)
    reg_pub = t_co["regresion_van"]["temperatura"]
    reg = significancia.regresion_lineal(temp_prev, van_co)
    cerca(reg["pendiente"], reg_pub["pendiente"], max(1.0, abs(reg_pub["pendiente"]) * 1e-4), "pendiente VAN ~ temperatura")

    # --- PUE real ---------------------------------------------------------------------------------------------------------
    pue_real = prev["pue_real"]
    centros = pd.DataFrame(pue_real["centros"])[["temp_media_c", "pue"]].apply(pd.to_numeric, errors="coerce").dropna()
    ajuste = stats.linregress(centros["temp_media_c"], centros["pue"])
    cerca(round(ajuste.slope, 4), pue_real["ajuste"]["pendiente"], 0.00005, "pendiente PUE ~ temperatura")
    cerca(round(ajuste.intercept + 15 * ajuste.slope, 4), pue_real["ajuste"]["pue_15"], 0.00005, "PUE a 15 °C")
    comprobar(len(centros) == pue_real["ajuste"]["n"], "número de centros del ajuste")

    return {
        "version": pub["version"], "mes_ref": mapa["mes_referencia"], "precio": precio, "mapa": mapa, "prev": prev,
        "sig": sig, "prov": prov, "cor": cor_, "res": res, "tipos": fichas_tipo, "settings": settings,
        "entradas": entradas, "demanda": demanda, "red": red, "otorgada": otorgada, "poblacion": poblacion, "idon": idon,
        "orden": orden, "clases": clases, "calc": calc, "latencia": latencia, "dist_ixp": dist_ixp,
        "energia": filas_energia, "bloque_energia": bloque_energia, "fila_latencia": fila_latencia, "fila_cob": fila_cob,
        "nombres_ind": dict(sp_.NOMBRE_INDICADOR), "gal": gal, "cobertura": cobertura, "fases": fases,
        "precio_luz": precio_luz, "ahorro": ah, "origenes": orig, "met_val": met_val, "met_test": met_test, "comb": comb,
        "intervalo": (inferior, superior), "sismico": sismico, "municipal": municipal, "escenarios": esc, "reg": reg,
        "reg_pub": reg_pub, "reg_dem": t_co["regresion_van"]["demanda"],
        "abl": {t["id"]: t["importancia"] for t in mapa["tipos_cpd"]},
        "validacion_tipos": {t["id"]: t["validacion"] for t in mapa["tipos_cpd"]}, "pue_real": pue_real, "ajuste_pue": ajuste,
        "op": op, "ren_op": ren_op, "pue_op": pue_op, "comprobadas": len(COMPROBADAS),
    }


# ---------------------------------------------------------------------------------------------------------------------
# Gráficos (SVG a mano)
# ---------------------------------------------------------------------------------------------------------------------

AZUL, AZUL_CLARO, GRIS, OSCURO, VERDE, ROJO, NARANJA = "#257de0", "#9cc3f0", "#bcc1c8", "#22262b", "#0b7a1c", "#c0392b", "#d9822b"


class Lienzo:
    """Escala lineal de los datos al recuadro de dibujo de un SVG."""

    def __init__(self, ancho: float, alto: float, margen: tuple[float, float, float, float],
                 xs: tuple[float, float], ys: tuple[float, float]) -> None:
        self.ancho, self.alto = ancho, alto
        self.izq, self.der, self.arr, self.aba = margen
        self.x0, self.x1 = xs
        self.y0, self.y1 = ys

    def x(self, v: float) -> float:
        return self.izq + (v - self.x0) / (self.x1 - self.x0) * (self.ancho - self.izq - self.der)

    def y(self, v: float) -> float:
        return self.alto - self.aba - (v - self.y0) / (self.y1 - self.y0) * (self.alto - self.arr - self.aba)

    def rejilla_y(self, marcas: list[float], formato) -> str:
        partes = []
        for v in marcas:
            y = self.y(v)
            partes.append(f'<line x1="{self.izq}" x2="{self.ancho - self.der}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e6e8eb"/>'
                          f'<text x="{self.izq - 5}" y="{y + 3.5:.1f}" font-size="10" fill="#6b7078" text-anchor="end">{formato(v)}</text>')
        return "".join(partes)

    def marcas_x(self, marcas: list[float], formato) -> str:
        return "".join(f'<text x="{self.x(v):.1f}" y="{self.alto - self.aba + 15:.1f}" font-size="10" fill="#6b7078" '
                       f'text-anchor="middle">{formato(v)}</text>' for v in marcas)


def svg(ancho: float, alto: float, cuerpo: str, titulo: str) -> str:
    return (f'<svg class="grafico" viewBox="0 0 {ancho:.0f} {alto:.0f}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="{e(titulo)}">{cuerpo}</svg>')


def figura(contenido: str, pie: str) -> str:
    return f"<figure>{contenido}<figcaption>{pie}</figcaption></figure>"


def fig_minmax(filas: list[tuple[dict, str, str, int]]) -> str:
    """Las provincias en la escala de cada indicador y la nota 0-100 que les da mín-máx (con el sentido).

    filas: (fila del indicador, nombre, unidad, decimales). Cada fila se dibuja en su propia escala (mín a máx).
    """
    alto_fila = 104
    alto = 16 + alto_fila * len(filas)
    partes = []
    for k, (fila, nombre, unidad, dec) in enumerate(filas):
        y0 = 16 + k * alto_fila
        serie = fila["serie"].dropna()
        lo, hi = fila["min"], fila["max"]
        lz = Lienzo(720, 10, (50, 50, 0, 0), (lo, hi), (0, 1))
        eje = y0 + 44
        sentido = "más es mejor" if fila["sentido"] > 0 else "menos es mejor"
        partes.append(f'<text x="8" y="{y0 + 6}" font-size="11.5" font-weight="700" fill="{OSCURO}">{e(nombre)} '
                      f'<tspan font-weight="400" fill="#6b7078">· {e(sentido)}</tspan></text>'
                      f'<line x1="{lz.x(lo):.1f}" x2="{lz.x(hi):.1f}" y1="{eje}" y2="{eje}" stroke="#9aa1aa"/>')
        for c, v in serie.items():
            if c != COR:
                partes.append(f'<circle cx="{lz.x(v):.1f}" cy="{eje}" r="4" fill="{GRIS}" fill-opacity="0.85"/>')
        v = fila["valor"]
        ancla = "start" if lz.x(v) < 500 else "end"
        partes.append(f'<circle cx="{lz.x(v):.1f}" cy="{eje}" r="6.5" fill="{AZUL}"/>'
                      f'<text x="{lz.x(v):.1f}" y="{eje - 13}" font-size="11" font-weight="700" fill="{AZUL}" '
                      f'text-anchor="{ancla}">A Coruña: {num(v, dec)} {unidad} → nota {num(fila["nota"], 1)}</text>')
        nota_lo, nota_hi = ("0", "100") if fila["sentido"] > 0 else ("100", "0")
        color_lo, color_hi = (ROJO, VERDE) if fila["sentido"] > 0 else (VERDE, ROJO)
        for x_v, extremo, nota, color in ((lo, "mín.", nota_lo, color_lo), (hi, "máx.", nota_hi, color_hi)):
            partes.append(f'<text x="{lz.x(x_v):.1f}" y="{eje + 20}" font-size="10" fill="#3d4148" text-anchor="middle">'
                          f'{extremo} {num(x_v, dec)} {unidad}</text>'
                          f'<text x="{lz.x(x_v):.1f}" y="{eje + 34}" font-size="10.5" font-weight="700" fill="{color}" '
                          f'text-anchor="middle">nota {nota}</text>')
    return svg(720, alto, "".join(partes), "Provincias en la escala de dos indicadores y su nota mín-máx")


def fig_idoneidad(d: dict) -> str:
    """Barras apiladas de la idoneidad de A Coruña: demanda, red otorgada y viabilidad técnica."""
    filas = []
    for tipo in ("colocation", "ia"):
        f = d["tipos"][tipo]
        p_d, p_r = float(f.get("peso_demanda") or 0), float(f.get("peso_red_otorgada") or 0)
        filas.append((NOMBRE_TIPO[tipo], [("Demanda", p_d * d["demanda"][COR], p_d, d["demanda"][COR], AZUL),
                                          ("Red", p_r * d["red"][COR], p_r, d["red"][COR], NARANJA),
                                          ("Técnica", (1 - p_d - p_r) * d["calc"][tipo]["tecnica"], 1 - p_d - p_r,
                                           d["calc"][tipo]["tecnica"], GRIS)],
                      d["calc"][tipo]["idoneidad"]))
    lz = Lienzo(720, 150, (110, 50, 14, 26), (0, 100), (0, 1))
    partes = []
    for k in range(0, 101, 20):
        x = lz.x(k)
        partes.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="10" y2="{150 - 26}" stroke="#eceef1"/>'
                      f'<text x="{x:.1f}" y="{150 - 10}" font-size="10" fill="#6b7078" text-anchor="middle">{k}</text>')
    for i, (nombre, trozos, total) in enumerate(filas):
        y = 20 + i * 50
        partes.append(f'<text x="{lz.izq - 8}" y="{y + 19}" font-size="11.5" font-weight="600" fill="{OSCURO}" '
                      f'text-anchor="end">{e(nombre)}</text>')
        x = lz.x(0)
        for etiqueta, valor, peso, nota, color in trozos:
            if valor <= 0:
                continue
            ancho = lz.x(valor) - lz.x(0)
            partes.append(f'<rect x="{x:.1f}" y="{y}" width="{ancho:.1f}" height="30" fill="{color}"/>')
            texto_color = "#fff" if color != GRIS else OSCURO
            texto = f"{etiqueta} {num(peso, 1)} × {num(nota, 1)} = {num(valor, 1)}"
            if ancho > 30:
                tam = 10.5 if ancho > 150 else 8.5
                partes.append(f'<text x="{x + ancho / 2:.1f}" y="{y + 19}" font-size="{tam}" fill="{texto_color}" '
                              f'text-anchor="middle">{e(texto if ancho > 150 else num(valor, 1))}</text>')
            x += ancho
        partes.append(f'<text x="{x + 6:.1f}" y="{y + 20}" font-size="13" font-weight="700" fill="{AZUL}">{num(total, 1)}</text>')
    return svg(720, 150, "".join(partes), "Idoneidad de A Coruña por partes")


def fig_tercios(d: dict, tipo: str) -> str:
    """Idoneidad de las 52 provincias ordenada, con el color de su clase publicada."""
    colores = {"alta": "#1d63b8", "media": "#6aa7f0", "baja": "#c9d3df", "no_rentable": "#e9b6b0"}
    clase = {c: d["prov"][c]["perfiles"][tipo]["rentabilidad_clase"] for c in d["idon"][tipo].index}
    serie = d["idon"][tipo].sort_values(ascending=False)
    lz = Lienzo(720, 190, (34, 10, 30, 12), (0, len(serie)), (0, 100))
    partes = [lz.rejilla_y([0, 25, 50, 75, 100], lambda v: num(v))]
    paso = lz.x(1) - lz.x(0)
    for i, (c, v) in enumerate(serie.items()):
        x = lz.x(i) + paso * 0.1
        partes.append(f'<rect x="{x:.1f}" y="{lz.y(v):.1f}" width="{paso * 0.8:.1f}" height="{lz.y(0) - lz.y(v):.1f}" '
                      f'fill="{colores[clase[c]]}"/>')
        if c == COR:
            partes.append(f'<text x="{x + paso * 0.4:.1f}" y="{lz.y(v) - 6:.1f}" font-size="10.5" font-weight="700" fill="{OSCURO}" '
                          f'text-anchor="middle" stroke="#fff" stroke-width="3" paint-order="stroke">A Coruña</text>')
    for i, (nombre, color) in enumerate((("alta", colores["alta"]), ("media", colores["media"]), ("baja", colores["baja"]),
                                         ("descartada", colores["no_rentable"]))):
        x = 420 + i * 72
        partes.append(f'<rect x="{x}" y="6" width="9" height="9" fill="{color}"/>'
                      f'<text x="{x + 13}" y="14" font-size="10" fill="#3d4148">{e(nombre)}</text>')
    return svg(720, 190, "".join(partes), "Idoneidad de las provincias ordenada y su clase")


def fig_pue(d: dict) -> str:
    """PUE según la temperatura media para aire (colocation, edge) y para hiperescala e IA."""
    lz = Lienzo(720, 210, (44, 160, 14, 28), (0, 32), (1.0, 1.65))
    partes = [lz.rejilla_y([1.0, 1.1, 1.2, 1.3, 1.4, 1.5, 1.6], lambda v: num(v, 1)),
              lz.marcas_x([0, 5, 10, 15, 20, 25, 30], lambda v: f"{num(v)} °C")]
    for base, grado, color, nombre in ((1.45, 0.01, AZUL, "Colocation y edge (aire)"), (1.11, 0.003, NARANJA, "Hiperescala e IA")):
        puntos = " ".join(f"{lz.x(t):.1f},{lz.y(max(base + min(max(grado * (t - 15), -0.10), 0.15), 1.02)):.1f}"
                          for t in np.linspace(0, 32, 129))
        partes.append(f'<polyline points="{puntos}" fill="none" stroke="{color}" stroke-width="2.4"/>')
        y_fin = lz.y(max(base + min(max(grado * 17, -0.10), 0.15), 1.02))
        partes.append(f'<text x="{lz.x(32) + 8:.1f}" y="{y_fin + 4:.1f}" font-size="10.5" fill="{color}" font-weight="600">'
                      f'{e(nombre)}</text>')
    t = d["calc"]["colocation"]["temp"]
    partes.append(f'<line x1="{lz.x(t):.1f}" x2="{lz.x(t):.1f}" y1="{lz.y(1.0):.1f}" y2="{lz.y(1.62):.1f}" stroke="#9aa1aa" '
                  f'stroke-dasharray="3 3"/><text x="{lz.x(t) + 4:.1f}" y="{lz.y(1.62):.1f}" font-size="10" fill="#555b63">'
                  f'A Coruña {num(t, 2)} °C</text>')
    for tipo, color in (("colocation", AZUL), ("ia", NARANJA)):
        pue = d["calc"][tipo]["pue"]
        partes.append(f'<circle cx="{lz.x(t):.1f}" cy="{lz.y(pue):.1f}" r="5" fill="#fff" stroke="{color}" stroke-width="2.4"/>'
                      f'<text x="{lz.x(t) + 9:.1f}" y="{lz.y(pue) - 7:.1f}" font-size="10.5" fill="{OSCURO}">{num(pue, 3)}</text>')
    return svg(720, 210, "".join(partes), "PUE según la temperatura media")


def fig_van(d: dict) -> str:
    """Caja acumulada del CPD de colocation en A Coruña: sin descontar y descontada al 7 %."""
    c = d["calc"]["colocation"]
    anios = list(range(0, c["vida"] + 1))
    sin = [-c["capex"] + c["flujo"] * t for t in anios]
    con = [-c["capex"] + c["flujo"] * sum(1 / (1 + c["tasa"]) ** k for k in range(1, t + 1)) for t in anios]
    lz = Lienzo(720, 220, (60, 190, 12, 28), (0, 20), (-450e6, 450e6))
    partes = [lz.rejilla_y([-400e6, -200e6, 0, 200e6, 400e6], lambda v: f"{num(v / 1e6)} M€"),
              lz.marcas_x([0, 5, 10, 15, 20], lambda v: f"año {num(v)}")]
    partes.append(f'<line x1="{lz.izq}" x2="{lz.ancho - lz.der}" y1="{lz.y(0):.1f}" y2="{lz.y(0):.1f}" stroke="#555b63"/>')
    for serie, color, nombre in ((sin, "#8a929c", "Sin descontar"), (con, AZUL, "Descontada al 7 % (VAN)")):
        puntos = " ".join(f"{lz.x(t):.1f},{lz.y(v):.1f}" for t, v in zip(anios, serie))
        partes.append(f'<polyline points="{puntos}" fill="none" stroke="{color}" stroke-width="2.6"/>')
        partes.append(f'<text x="{lz.x(20) + 8:.1f}" y="{lz.y(serie[-1]) + 4:.1f}" font-size="10.5" font-weight="600" '
                      f'fill="{color}">{e(nombre)}: {num(serie[-1] / 1e6, 1)} M€</text>')
    x_pb = lz.x(c["payback"])
    partes.append(f'<circle cx="{x_pb:.1f}" cy="{lz.y(0):.1f}" r="5" fill="#fff" stroke="#6b7078" stroke-width="2"/>'
                  f'<text x="{x_pb:.1f}" y="{lz.y(0) - 10:.1f}" font-size="10.5" fill="#3d4148" text-anchor="end">payback '
                  f'{num(c["payback"], 2)} años</text>')
    partes.append(f'<text x="{lz.x(5.5):.1f}" y="{lz.y(-385e6):.1f}" font-size="10.5" fill="#3d4148">← −{num(c["capex"] / 1e6)} '
                  f'M€ de inversión el año 0</text>')
    return svg(720, 220, "".join(partes), "Caja acumulada del CPD en A Coruña")


def fig_precio_van(d: dict) -> str:
    """VAN de A Coruña (colocation) según el precio de la luz: una recta."""
    c = d["calc"]["colocation"]
    lz = Lienzo(720, 220, (64, 20, 12, 28), (0, 210), (-160e6, 120e6))
    partes = [lz.rejilla_y([-150e6, -100e6, -50e6, 0, 50e6, 100e6], lambda v: f"{num(v / 1e6)} M€"),
              lz.marcas_x([0, 30, 60, 90, 120, 150, 180, 210], lambda v: f"{num(v)} €/MWh")]

    def van_de(p: float) -> float:
        return c["van"] + (p - d["precio"]) * c["pendiente"]

    partes.append(f'<line x1="{lz.izq}" x2="{lz.ancho - lz.der}" y1="{lz.y(0):.1f}" y2="{lz.y(0):.1f}" stroke="#555b63"/>'
                  f'<line x1="{lz.x(0):.1f}" y1="{lz.y(van_de(0)):.1f}" x2="{lz.x(210):.1f}" y2="{lz.y(van_de(210)):.1f}" '
                  f'stroke="{AZUL}" stroke-width="2.6"/>')
    puntos = [(d["precio"], c["van"], "media de 12 meses (mapa)", AZUL, -10, 18),
              (c["equilibrio"], 0.0, "equilibrio", VERDE, 10, -10)]
    for clave, color, dx, dy in (("minimo_12m", OSCURO, 10, -10), ("maximo_12m", ROJO, -10, 18), ("ultimo_mes", NARANJA, -10, 18)):
        esc = c["escenarios"][clave]
        puntos.append((esc["precio"], esc["van"], esc["nombre"].lower(), color, dx, dy))
    for p, v, nombre, color, dx, dy in puntos:
        ancla = "start" if dx > 0 else "end"
        partes.append(f'<circle cx="{lz.x(p):.1f}" cy="{lz.y(v):.1f}" r="5" fill="#fff" stroke="{color}" stroke-width="2.4"/>'
                      f'<text x="{lz.x(p) + dx:.1f}" y="{lz.y(v) + dy:.1f}" font-size="10" fill="{color}" text-anchor="{ancla}" '
                      f'stroke="#fff" stroke-width="3" paint-order="stroke">'
                      f'{e(nombre)}: {num(p, 2)} €/MWh → {num(v / 1e6, 1)} M€</text>')
    return svg(720, 220, "".join(partes), "VAN según el precio de la luz")


def fig_origenes(d: dict) -> str:
    """Orígenes del backtesting de la demanda: 48 de validación y 1 de test."""
    o = d["origenes"]
    ini = pd.Timestamp("2015-01-01")

    def meses(t: pd.Timestamp) -> int:
        return (t.year - ini.year) * 12 + t.month - ini.month

    lz = Lienzo(720, 140, (20, 20, 14, 26), (0, meses(pd.Timestamp("2027-01-01"))), (0, 1))
    partes = []
    for anio in range(2015, 2028):
        x = lz.x(meses(pd.Timestamp(f"{anio}-01-01")))
        partes.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="14" y2="112" stroke="#eceef1"/>'
                      f'<text x="{x:.1f}" y="128" font-size="10" fill="#6b7078" text-anchor="middle">{anio}</text>')
    v0, v1 = o.validacion[0], o.validacion[-1]
    partes.append(f'<rect x="{lz.x(0):.1f}" y="20" width="{lz.x(meses(v0)) - lz.x(0):.1f}" height="16" fill="#e3e6ea"/>'
                  f'<text x="{lz.x(0) + 6:.1f}" y="32" font-size="10" fill="#3d4148">entrenamiento del primer origen (todo lo anterior)</text>')
    for t in o.validacion:
        partes.append(f'<line x1="{lz.x(meses(t)):.1f}" x2="{lz.x(meses(t)):.1f}" y1="44" y2="58" stroke="{AZUL}" stroke-width="1.3"/>')
    partes.append(f'<text x="{lz.x(meses(v0)) - 4:.1f}" y="55" font-size="10" fill="{AZUL}" text-anchor="end">48 orígenes</text>'
                  f'<rect x="{lz.x(meses(v0) + 1):.1f}" y="64" width="{lz.x(meses(v1) + 12) - lz.x(meses(v0) + 1):.1f}" height="16" '
                  f'fill="{AZUL_CLARO}"/><text x="{lz.x(meses(v0) + 2):.1f}" y="76" font-size="9.5" fill="#1d4f8f">meses previstos en '
                  f'validación ({(v0 + pd.DateOffset(months=1)).strftime("%Y-%m")} a {(v1 + pd.DateOffset(months=12)).strftime("%Y-%m")})</text>')
    xt = lz.x(meses(o.test))
    partes.append(f'<line x1="{xt:.1f}" x2="{xt:.1f}" y1="44" y2="104" stroke="{NARANJA}" stroke-width="2"/>'
                  f'<rect x="{lz.x(meses(o.test) + 1):.1f}" y="88" width="{lz.x(meses(o.test) + 12) - lz.x(meses(o.test) + 1):.1f}" '
                  f'height="16" fill="{NARANJA}"/><text x="{xt - 6:.1f}" y="100" font-size="10" fill="{NARANJA}" text-anchor="end">'
                  f'test: origen {o.test.strftime("%Y-%m")} y sus 12 meses</text>')
    return svg(720, 140, "".join(partes), "Orígenes del backtesting de la demanda")


# ---------------------------------------------------------------------------------------------------------------------
# Fichas de fórmulas (las usa también presentacion.py)
# ---------------------------------------------------------------------------------------------------------------------

def tabla(cabecera: list[str], filas: list[list[str]], numericas: set[int] | None = None,
          destacada: int | None = None, total: bool = False) -> str:
    numericas = numericas or set()
    cab = "".join(f'<th class="n">{c}</th>' if i in numericas else f"<th>{c}</th>" for i, c in enumerate(cabecera))
    cuerpo = []
    for k, fila in enumerate(filas):
        clase = ' class="destacada"' if k == destacada else ' class="total"' if total and k == len(filas) - 1 else ""
        celdas = "".join(f'<td class="n">{c}</td>' if i in numericas else f"<td>{c}</td>" for i, c in enumerate(fila))
        cuerpo.append(f"<tr{clase}>{celdas}</tr>")
    return f"<table><thead><tr>{cab}</tr></thead><tbody>{''.join(cuerpo)}</tbody></table>"


def fichas(d: dict) -> list[dict[str, Any]]:
    """Todas las fórmulas, en orden. Cada una: id, parte, titulo, pregunta, ecuacion, simbolos, codigo, cuenta,
    ejemplo, idea y, si hace falta, extra (tabla o gráfico) y rec (recomendación que no viene de clase)."""
    s = d["settings"]
    co, ia = d["calc"]["colocation"], d["calc"]["ia"]
    cor_ = d["cor"]
    t = d["tipos"]
    um = s["umbrales"]
    salida: list[dict[str, Any]] = []

    def add(**f: Any) -> None:
        f["id"] = f"F{len(salida) + 1}"
        salida.append(f)

    # ===== Parte 1 · De los datos a la nota del mapa ================================================================
    co_pub, ed_pub = cor_["perfiles"]["colocation"], cor_["perfiles"]["edge"]
    add(parte=1, clave="filtros", titulo="Filtros eliminatorios y cobertura de filtros",
        pregunta="¿Se puede construir aquí o hay algo que lo impide?",
        ecuacion=ecu(mi("Cobertura de filtros"), IG, mn("100"), X, fr(mi("filtros evaluados"), mi("filtros críticos"))),
        simbolos=[(mi("filtros críticos"), "los que necesitan dato: zona inundable, Red Natura, distancia a subestación (si TI > 20 MW), "
                                            "capacidad de red, latencia y estrés hídrico"),
                  (mi("filtros evaluados"), "los que tienen dato y se han podido mirar"),
                  (mi("estado"), "No viable si salta un KO; Pendiente de verificar si falta un dato; si no, Viable (con condiciones)")],
        codigo=["src/cpd/scoring.py:aplicar_filtros_detallados"],
        cuenta=ecu(mn("100"), X, fr(mn(str(co_pub["filtros_evaluados"])), mn(str(co_pub["filtros_totales"]))), IG,
                   cn(co_pub["cobertura_filtros_pct"], 0), ud("%")),
        ejemplo=(f"<b>Ejemplo · A Coruña</b>En colocation se miran {co_pub['filtros_evaluados']} de {co_pub['filtros_totales']} "
                 f"filtros: faltan {', '.join(co_pub['filtros_pendientes'])}. Por eso queda «{e(co_pub['estado'])}». "
                 f"En edge la latencia es {num(d['latencia'], 2)} ms y el máximo de un edge es {num(t['edge']['latencia_max_ms'])} ms: "
                 f"<span class='ko'>{e(ed_pub['estado'])}</span> (un KO demostrado manda sobre lo pendiente)."),
        extra=tabla(["Regla", "Umbral (config/settings.yaml)", "Resultado"], [
            ["Zona inundable o Red Natura 2000", "= 1", "No viable"],
            [f"Distancia a la subestación (si TI &gt; {num(um['umbral_potencia_subestacion_mw'])} MW)",
             f"&gt; {num(um['dist_subestacion_max_km'])} km", "No viable"],
            ["Capacidad libre de red &lt; potencia total (TI × PUE)", "si la red otorgada ≥ potencia total, solo condición",
             "No viable"],
            ["Latencia RTT &gt; latencia máxima del tipo", "edge 5 · colocation 10 · hiperescala 30 · IA 50 ms", "No viable"],
            ["Estrés hídrico con refrigeración evaporativa o adiabática", f"≥ {num(um['estres_hidrico_alto'], 1)}", "No viable"],
            ["Estrés hídrico con aire o inmersión", f"≥ {num(um['estres_hidrico_alto'], 1)}", "Con condiciones"],
            ["Peligrosidad sísmica", f"≥ {num(um['peligrosidad_sismica_condicionado_g'], 2)} g", "Con condiciones"],
            ["Temperatura máxima histórica", f"≥ {num(um['temperatura_max_hist_condicionado_c'])} °C", "Con condiciones"],
            ["Suelo industrial disponible", f"&lt; {num(um['suelo_industrial_min_ha'])} ha", "Con condiciones"],
            ["Falta el dato de un filtro crítico", "—", "Pendiente de verificar"],
        ]),
        idea="los filtros no puntúan: deciden si una provincia entra o no. La nota viene después.")

    add(parte=1, clave="latencia", titulo="Latencia de ida y vuelta (RTT)",
        pregunta="¿Cuánto tarda un paquete en ir y volver al punto de intercambio de Internet más cercano?",
        ecuacion=ecu(mi("Latencia"), IG, mi("d"), X, mn("0,01"), X, mn("1,5")),
        simbolos=[(mi("d"), "distancia en línea recta al punto neutro (IXP) más cercano, en km"),
                  (mn("0,01"), "ms de ida y vuelta por km de fibra (≈ 5 µs/km en cada sentido)"),
                  (mn("1,5"), "factor de ruta: la fibra no va en línea recta"), (mi("Latencia"), "ms")],
        codigo=["src/cpd/simulator.py:latencia_rtt_ms", "config/settings.yaml → latencia"],
        cuenta=ecu(cn(d["dist_ixp"], 1), ud("km"), X, mn("0,01"), X, mn("1,5"), IG, cn(d["latencia"], 2), ud("ms")),
        ejemplo=(f"<b>Ejemplo · A Coruña</b>El IXP más cercano está a {num(d['dist_ixp'], 1)} km: {num(d['latencia'], 2)} ms. "
                 f"Pasa el límite de colocation (10 ms) pero no el de edge (5 ms). La misma fórmula con la distancia a los grandes "
                 f"nodos da la «latencia a hubs»: {num(cor_['latencia_hubs_rtt_ms'], 1)} ms."),
        idea="es una estimación por distancia, no una medida: sirve para comparar provincias.")

    cob, lat_ = d["fila_cob"], d["fila_latencia"]
    ni = d["nombres_ind"]
    add(parte=1, clave="minmax", titulo="Normalización mín-máx con sentido",
        pregunta="¿Cómo comparo kilómetros, euros y grados en una misma escala de 0 a 100?",
        ecuacion=ecu(sb(mi("nota"), mi("i")), IG, mn("100"), X, fr(mr(sb(mi("x"), mi("i")), MENOS, mi("mín")),
                                                                   mr(mi("máx"), MENOS, mi("mín")))) +
        ecu(mt("si «menos es mejor»: "), sb(mi("nota"), mi("i")), mo("←"), mn("100"), MENOS, sb(mi("nota"), mi("i"))),
        simbolos=[(sb(mi("x"), mi("i")), "valor del indicador en la provincia i, en su unidad"),
                  (mr(mi("mín"), mo(","), mi("máx")), "menor y mayor valor entre las provincias con dato"),
                  (sb(mi("nota"), mi("i")), "0 = la peor provincia, 100 = la mejor; sin dato, vacío"),
                  (mi("sentido"), "+1 si más es mejor (capacidad de red, renovables), −1 si menos es mejor (latencia, precio)")],
        codigo=["src/cpd/scoring.py:normalizar_min_max", "src/cpd/scoring.py:INDICADORES_POR_BLOQUE"],
        cuenta=ecu(mn("100"), X, fr(mr(cn(cob["valor"], 1), MENOS, cn(cob["min"], 1)), mr(cn(cob["max"], 1), MENOS, cn(cob["min"], 1))),
                   IG, cn(cob["nota"], 1)) +
        ecu(mn("100"), MENOS, mn("100"), X, fr(mr(cn(lat_["valor"], 2), MENOS, cn(lat_["min"], 2)),
                                              mr(cn(lat_["max"], 2), MENOS, cn(lat_["min"], 2))), IG, cn(lat_["nota"], 1)),
        ejemplo=(f"<b>Ejemplo · A Coruña</b>Renovables (más es mejor): Galicia cubre un {num(cob['valor'], 1)} %, entre "
                 f"{num(cob['min'], 1)} % y {num(cob['max'], 1)} %: nota {num(cob['nota'], 1)} (1.ª línea). Latencia (menos es "
                 f"mejor): {num(lat_['valor'], 2)} ms, entre {num(lat_['min'], 2)} y {num(lat_['max'], 2)} ms; se da la vuelta: nota "
                 f"{num(lat_['nota'], 1)} (2.ª línea)."),
        extra=figura(fig_minmax([(cob, ni.get(cob["col"], cob["col"]), "%", 1), (lat_, ni.get(lat_["col"], lat_["col"]), "ms", 2)]),
                     f"<b>Cada punto es una provincia</b> ({cob['n']} y {lat_['n']} con dato). Mín-máx solo mira el sitio de cada "
                     "una entre la peor y la mejor; si todas valen lo mismo, todas sacan 100."),
        idea="la nota es relativa: dice cómo está una provincia frente a las otras 51, no si el dato es bueno en absoluto.")

    con_dato = [f for f in d["energia"] if f["n"] > 0]
    filas_e = [[e(ni.get(f["col"], f["col"])), "más es mejor" if f["sentido"] > 0 else "menos es mejor",
                num(f["valor"], 1) if f["n"] else "sin dato", num(f["min"], 1) if f["n"] else "—",
                num(f["max"], 1) if f["n"] else "—", num(f["nota"], 1) if f["n"] else "no cuenta"] for f in d["energia"]]
    filas_e.append([f"<b>Bloque energía</b> (media de {len(con_dato)})", "", "", "", "", f"<b>{num(d['bloque_energia'], 1)}</b>"])
    terminos = [cn(f["nota"], 1) for f in con_dato]
    numerador = [terminos[0]] + [mr(MAS, x) for x in terminos[1:]]
    add(parte=1, clave="bloque", titulo="Nota de cada bloque",
        pregunta="¿Qué tal está la provincia en energía, agua, conectividad…?",
        ecuacion=ecu(sb(mi("Bloque"), mi("b")), IG, fr(mn("1"), sb(mi("n"), mi("b"))), suma(mr(mi("i"), mo("∈"), mi("b"))),
                     sb(mi("nota"), mi("i"))),
        simbolos=[(mi("b"), "uno de los 8 bloques: energía, agua y refrigeración, conectividad, riesgos naturales, suelo y "
                            "regulación, costes, mercado y talento, impacto"),
                  (sb(mi("n"), mi("b")), "indicadores del bloque con dato (los vacíos no cuentan)"),
                  (sb(mi("Bloque"), mi("b")), "nota 0-100 del bloque")],
        codigo=["src/cpd/scoring.py:calcular_sub_scores"],
        cuenta=ecu(fr(mr(*numerador), mn(str(len(terminos)))), IG, cn(d["bloque_energia"], 1)),
        ejemplo=("<b>Ejemplo · bloque de energía de A Coruña</b>La distancia a la subestación no tiene dato en ninguna provincia: "
                 f"el bloque se hace con {len(con_dato)} indicadores (tabla de abajo)."),
        extra=tabla(["Indicador", "Sentido", "A Coruña", "Mín.", "Máx.", "Nota"], filas_e, {2, 3, 4, 5}, total=True),
        idea="todas las notas de un bloque pesan lo mismo dentro de él; los pesos llegan en la fórmula siguiente.")

    pesos = {tipo: t[tipo]["pesos"] for tipo in TIPOS}
    sub = cor_["perfiles"]["ia"]["sub_scores"]
    filas_p = [[NOMBRE_BLOQUE[b], num(sub[b], 1)] + [num(pesos[tipo][b], 2) for tipo in TIPOS] for b in NOMBRE_BLOQUE]
    filas_p.append(["<b>Viabilidad técnica</b>", ""] + [f"<b>{num(cor_['perfiles'][tipo]['score_viabilidad'], 1)}</b>" for tipo in TIPOS])
    terminos_ia = [mr(cn(pesos["ia"][b], 2), X, cn(sub[b], 1)) for b in NOMBRE_BLOQUE]
    cuenta_ia = [terminos_ia[0]] + [mr(MAS, x) for x in terminos_ia[1:]]
    add(parte=1, clave="tecnica", titulo="Viabilidad técnica (score global)",
        pregunta="Juntando los 8 bloques, ¿qué nota técnica tiene la provincia para este tipo de CPD?",
        ecuacion=ecu(mi("Técnica"), IG, fr(mr(suma(mi("b")), sb(mi("w"), mi("b")), X, sb(mi("Bloque"), mi("b"))),
                                           mr(suma(mr(mi("b"), mt(" con dato"))), sb(mi("w"), mi("b"))))),
        simbolos=[(sb(mi("w"), mi("b")), "peso del bloque para el tipo de CPD (suman 1; config/settings.yaml → tipos_cpd)"),
                  (sb(mi("Bloque"), mi("b")), "nota 0-100 del bloque (F4)"),
                  (mi("Técnica"), "0-100, redondeada a 1 decimal; si falta un bloque, su peso se reparte entre los demás")],
        codigo=["src/cpd/scoring.py:calcular_score_global", "src/cpd/scoring.py:pesos_normalizados"],
        cuenta=ecu(*cuenta_ia[:3]) + ecu(*cuenta_ia[3:6]) + ecu(*cuenta_ia[6:], IG, cn(ia["tecnica"], 1)),
        ejemplo=("<b>Ejemplo · A Coruña</b>Las notas de los bloques son las mismas en los 4 tipos; cambian los pesos. Campus de IA "
                 f"(cuenta de abajo): {num(ia['tecnica'], 1)}. Pesos de los 4 tipos en la tabla."),
        extra=tabla(["Bloque", "Nota de A Coruña", "w edge", "w colocation", "w hiperescala", "w campus de IA"], filas_p,
                    {1, 2, 3, 4, 5}, total=True),
        idea="las notas de los bloques no cambian entre tipos porque mín-máx no ve la escala (el OPEX de 300 MW es el de 50 MW "
             "multiplicado): cambian los pesos.")

    pob = d["poblacion"]
    nombre_min, nombre_max = d["entradas"].loc[pob.idxmin(), "provincia"], d["entradas"].loc[pob.idxmax(), "provincia"]
    add(parte=1, clave="demanda", titulo="Demanda de clientes",
        pregunta="¿Hay cerca gente y empresas que compren el servicio? (pesa en edge y colocation)",
        ecuacion=ecu(sb(mi("Demanda"), mi("i")), IG, mn("100"), X, fr(mr(ln(sb(mi("P"), mi("i"))), MENOS, ln(sb(mi("P"), mi("mín")))),
                                                                     mr(ln(sb(mi("P"), mi("máx"))), MENOS, ln(sb(mi("P"), mi("mín")))))),
        simbolos=[(sb(mi("P"), mi("i")), "habitantes de la provincia (INE)"),
                  (mi("ln"), "logaritmo neperiano: 10 veces más gente no da 10 veces más nota"),
                  (sb(mi("Demanda"), mi("i")), "0-100 (mín-máx del logaritmo)")],
        codigo=["frontend/scripts/simular_provincias.py:simular (demanda_pob)"],
        cuenta=ecu(mn("100"), X, fr(mr(ln(cn(pob[COR], 0)), MENOS, ln(cn(pob.min(), 0))),
                                    mr(ln(cn(pob.max(), 0)), MENOS, ln(cn(pob.min(), 0)))), IG, cn(d["demanda"][COR], 1)),
        ejemplo=(f"<b>Ejemplo · A Coruña</b>{num(pob[COR])} habitantes, entre {e(nombre_min)} ({num(pob.min())}) y "
                 f"{e(nombre_max)} ({num(pob.max())}): nota {num(d['demanda'][COR], 1)}."),
        idea="es lo que mejor explica dónde hay CPD hoy; por eso pesa un 70 % en edge y colocation.")

    ot = d["otorgada"]
    add(parte=1, clave="red", titulo="Red ya otorgada a grandes consumos",
        pregunta="¿Dónde están reservando red los grandes proyectos? (pesa en hiperescala e IA)",
        ecuacion=ecu(sb(mi("Red"), mi("i")), IG, mn("100"), X, fr(mr(ln(par(mn("1"), MAS, sb(mi("MW"), mi("i")))), MENOS,
                                                                    ln(par(mn("1"), MAS, sb(mi("MW"), mi("mín"))))),
                                                                 mr(ln(par(mn("1"), MAS, sb(mi("MW"), mi("máx")))), MENOS,
                                                                    ln(par(mn("1"), MAS, sb(mi("MW"), mi("mín"))))))),
        simbolos=[(sb(mi("MW"), mi("i")), "capacidad de demanda ya otorgada por Red Eléctrica en los nudos de la provincia (MW); "
                                          "sin registro cuenta 0"),
                  (ln(par(mn("1"), MAS, mi("x"))), "logaritmo que admite el 0"), (sb(mi("Red"), mi("i")), "0-100")],
        codigo=["frontend/scripts/simular_provincias.py:simular (otorgada_pob)",
                "frontend/scripts/simular_provincias.py:capacidad_red_provincia"],
        cuenta=ecu(mn("100"), X, fr(ln(par(mn("1"), MAS, cn(ot[COR], 0))), ln(par(mn("1"), MAS, cn(ot.max(), 0)))), IG,
                   cn(d["red"][COR], 1)),
        ejemplo=(f"<b>Ejemplo · A Coruña</b>{num(ot[COR])} MW otorgados en {cor_['red_nudos']} nudos de la provincia. El mínimo es "
                 f"0 MW (ln 1 = 0, por eso no aparece) y el máximo, {e(d['entradas'].loc[ot.idxmax(), 'provincia'])}, con "
                 f"{num(ot.max())} MW: nota {num(d['red'][COR], 1)}."),
        idea="los campus grandes van donde ya hay red reservada; la población casi no les importa.")

    t_co, t_ia = t["colocation"], t["ia"]
    add(parte=1, clave="idoneidad", titulo="Idoneidad (la nota del mapa)",
        pregunta="¿Cómo de buen sitio es la provincia para este tipo de CPD?",
        ecuacion=ecu(mi("Idoneidad"), IG, sb(mi("p"), mi("d")), X, mi("Demanda"), MAS, sb(mi("p"), mi("r")), X, mi("Red"), MAS,
                     par(mn("1"), MENOS, sb(mi("p"), mi("d")), MENOS, sb(mi("p"), mi("r"))), X, mi("Técnica")),
        simbolos=[(sb(mi("p"), mi("d")), "peso de la demanda: edge y colocation 0,7; hiperescala e IA 0"),
                  (sb(mi("p"), mi("r")), "peso de la red otorgada: hiperescala e IA 0,1; edge y colocation 0"),
                  (mi("Técnica"), "viabilidad técnica redondeada (F5)"),
                  (mi("Idoneidad"), "0-100; es el número que colorea el mapa")],
        codigo=["frontend/scripts/simular_provincias.py:simular → idoneidad"],
        cuenta=ecu(cn(t_ia["peso_red_otorgada"], 1), X, cn(d["red"][COR], 1), MAS, cn(1 - t_ia["peso_red_otorgada"], 1), X,
                   cn(ia["tecnica"], 1), IG, cn(ia["idoneidad"], 1)) +
        ecu(cn(t_co["peso_demanda"], 1), X, cn(d["demanda"][COR], 2), MAS, cn(1 - t_co["peso_demanda"], 1), X,
            cn(co["tecnica"], 1), IG, cn(co["idoneidad"], 2)),
        ejemplo=(f"<b>Ejemplo · A Coruña</b>Campus de IA (1.ª línea): {num(ia['idoneidad'], 1)}. Colocation (2.ª línea): "
                 f"{num(co['idoneidad'], 1)}. Ojo: con la demanda ya redondeada (58,7) saldría 62,96 → 63,0; el mapa usa la "
                 f"demanda sin redondear ({num(d['demanda'][COR], 3)}) y da {num(co['idoneidad'], 1)}."),
        extra=figura(fig_idoneidad(d), "<b>De qué está hecha la idoneidad de A Coruña.</b> En colocation manda la demanda (70 %); en "
                                        "el campus de IA, la viabilidad técnica (90 %) y la red otorgada (10 %)."),
        idea="los pesos de demanda y red no salen de clase: se eligieron con la validación frente a los CPD que ya existen (F37).")

    n_co = co["n_rentables"]
    k = d["clases"]["colocation"]
    add(parte=1, clave="clase", titulo="Clase del mapa (tercios)",
        pregunta="¿Alta, media o baja? ¿Y cuándo se descarta?",
        ecuacion=ecu(mi("clase"), IG, mr(mo("{"), mt("alta si puesto ≤ n/3;  media si puesto ≤ 2n/3;  baja en el resto"))) +
        ecu(mt("descartada si «No viable» o "), mi("VAN"), mo("≤"), mn("0")) +
        ecu(mt("como mucho «baja» si falta red o mano de obra")),
        simbolos=[(mi("puesto"), "orden por idoneidad entre las provincias que no se descartan (1 = la mejor)"),
                  (mi("n"), "provincias que no se descartan"),
                  (mi("red"), "algún nudo con capacidad libre ≥ TI × PUE, o red otorgada ≥ TI × PUE"),
                  (mi("mano de obra"), "parados de construcción e industria ≥ obreros del pico de la obra")],
        codigo=["frontend/scripts/simular_provincias.py:clases_idoneidad", "…:red_suficiente", "…:obra_suficiente"],
        cuenta=ecu(mi("n"), IG, mn("52"), MENOS, mn(str(52 - n_co)), IG, mn(str(n_co))) +
        ecu(fr(mi("n"), mn("3")), IG, cn(n_co / 3, 2), mo("→"), mt(f"alta: puestos 1 a {math.ceil(n_co / 3)}")),
        ejemplo=(f"<b>Ejemplo · colocation</b>Quedan {n_co} provincias. A Coruña es la {co['puesto']}.ª → "
                 f"<span class='ok'>alta</span>. Resultado: {k['alta']} alta, {k['media']} media, {k['baja']} baja y "
                 f"{k['no_rentable']} descartadas (hay más bajas que medias porque la red o la obra bajan a algunas)."),
        extra=figura(fig_tercios(d, "colocation"), "<b>Colocation: las 52 provincias ordenadas por idoneidad.</b> El color es la clase "
                                                    "publicada; el script la recalcula y la comprueba provincia a provincia."),
        idea="la clase es relativa: «alta» quiere decir «del tercio de arriba», no «seguro que es rentable».")

    # ===== Parte 2 · Las cuentas del CPD =============================================================================
    add(parte=2, clave="pue", titulo="PUE según el clima",
        pregunta="¿Cuánta energía extra gasta el CPD en refrigeración según el calor que hace?",
        ecuacion=ecu(mi("PUE"), IG, mi("máx"), par(mn("1,02"), mo(","), sb(mi("PUE"), mi("base")), MAS,
                                                   mi("acotar"), par(mi("g"), X, par(mi("T"), MENOS, mn("15")), mo(","), MENOS,
                                                                    mn("0,10"), mo(","), MAS, mn("0,15")))),
        simbolos=[(mi("PUE"), "energía total ÷ energía de los servidores (1 = nada se pierde)"),
                  (sb(mi("PUE"), mi("base")), "PUE a 15 °C: aire 1,45; hiperescala e IA 1,11 (media de AWS en Europa)"),
                  (mi("g"), "subida por °C: 0,01 con aire; 0,003 en hiperescala e IA (ajuste a 32 CPD de Google, F38)"),
                  (mi("T"), "temperatura media de los últimos 12 meses (°C)")],
        codigo=["src/cpd/simulator.py:pue_estimado", "config/settings.yaml → tipos_cpd (pue_base, pue_por_grado)"],
        cuenta=ecu(mn("1,45"), MAS, mn("0,01"), X, par(cn(co["temp"], 2), MENOS, mn("15")), IG, cn(co["pue"], 4)) +
        ecu(mn("1,11"), MAS, mn("0,003"), X, par(cn(ia["temp"], 2), MENOS, mn("15")), IG, cn(ia["pue"], 4)),
        ejemplo=(f"<b>Ejemplo · A Coruña ({num(co['temp'], 2)} °C)</b>Colocation (aire): PUE {num(co['pue'], 3)}. Campus de IA: "
                 f"{num(ia['pue'], 3)}. Como A Coruña está casi a 15 °C, el clima apenas mueve el PUE."),
        extra=figura(fig_pue(d), "<b>Es una heurística, no un modelo físico.</b> El ajuste está acotado entre −0,10 y +0,15 sobre la "
                                  "base, y el PUE nunca baja de 1,02."),
        idea="el PUE es la vía por la que el clima entra en las cuentas: más calor → más PUE → más factura.")

    add(parte=2, clave="consumo", titulo="Potencia total y consumo anual",
        pregunta="¿Cuánta potencia pide a la red y cuánta electricidad gasta al año?",
        ecuacion=ecu(mi("Potencia total"), IG, mi("TI"), X, mi("PUE")) +
        ecu(mi("Consumo"), IG, mi("TI"), X, mi("fc"), X, mi("PUE"), X, mn("8.760")),
        simbolos=[(mi("TI"), "potencia de los servidores (MW): edge 5, colocation 50, hiperescala 150, IA 300"),
                  (mi("fc"), "factor de carga: fracción de la potencia que se usa de media (0,8)"),
                  (mn("8.760"), "horas de un año"), (mi("Consumo"), "MWh al año")],
        codigo=["src/cpd/simulator.py:potencia_total_mw", "src/cpd/simulator.py:consumo_anual_mwh"],
        cuenta=ecu(mn("50"), X, cn(co["pue"], 4), IG, cn(co["potencia_total"], 1), ud("MW")) +
        ecu(mn("50"), X, mn("0,8"), X, cn(co["pue"], 4), X, mn("8.760"), IG, cn(co["consumo"], 0), ud("MWh")),
        ejemplo=(f"<b>Ejemplo · A Coruña, colocation</b>Pide {num(co['potencia_total'], 1)} MW. El nudo con más capacidad libre de la "
                 f"provincia tiene {num(co['red_libre'])} MW: hay red. El campus de IA pide {num(ia['potencia_total'], 1)} MW y gasta "
                 f"{num(ia['consumo'])} MWh al año."),
        idea="el consumo es la base de casi todo lo demás: factura, CO₂, impacto local.")

    add(parte=2, clave="agua", titulo="Agua de refrigeración",
        pregunta="¿Cuánta agua gasta y cuánto cuesta?",
        ecuacion=ecu(mi("Agua"), IG, mi("TI"), X, mn("1.000"), X, mi("fc"), X, mn("24"), X, mi("WUE"), mt("  (l/día)")) +
        ecu(mi("Agua anual"), IG, fr(mr(mi("Agua"), X, mn("365")), mn("1.000")), mt("  (m³)"), PC, mi("Coste"), IG,
            mi("Agua anual"), X, sb(mi("precio"), mi("agua"))),
        simbolos=[(mi("WUE"), "litros de agua por kWh de los servidores (0,5)"),
                  (mr(mn("1.000"), mo("·"), mn("24")), "de MW a kW y horas del día"),
                  (sb(mi("precio"), mi("agua")), "2 €/m³ (supuesto de config/settings.yaml)")],
        codigo=["src/cpd/simulator.py:agua_l_dia", "src/cpd/simulator.py:agua_m3_anual", "src/cpd/simulator.py:coste_agua_eur"],
        cuenta=ecu(mn("50"), X, mn("1.000"), X, mn("0,8"), X, mn("24"), X, mn("0,5"), IG, cn(co["agua_l"], 0), ud("l/día")) +
        ecu(mo("→"), cn(co["agua_m3"], 0), ud("m³"), mo("→"), cn(co["c_agua"], 0), ud("€/año")),
        ejemplo=("<b>Ejemplo · colocation</b>Sale igual en las 52 provincias: en el simulador el agua no depende del clima (el PUE no "
                 f"entra). El modelo de operación publica la misma cifra para A Coruña: {num(d['op']['agua_m3'])} m³."),
        idea="el agua casi no pesa en el OPEX (0,35 de 54,8 M€); el estrés hídrico se mira en los filtros y en el bloque de agua.")

    add(parte=2, clave="factura", titulo="Factura de la luz",
        pregunta="¿Cuánto paga de electricidad al año?",
        ecuacion=ecu(sb(mi("Coste"), mi("energía")), IG, mi("máx"), par(mi("Consumo"), MENOS, mi("Autoproducción"), mo(","), mn("0")),
                     X, mi("p")),
        simbolos=[(mi("p"), "precio de la luz: media del precio mayorista de los últimos 12 meses (€/MWh)"),
                  (mi("Autoproducción"), "MWh que produce el propio CPD (0 en el supuesto por defecto)")],
        codigo=["src/cpd/simulator.py:coste_energia_eur", "src/cpd/features/precio.py:resumen_precio_real"],
        cuenta=ecu(cn(co["consumo"], 0), X, cn(d["precio"], 2), IG, cn(co["c_energia"], 0), ud("€")),
        ejemplo=(f"<b>Ejemplo · colocation</b>Precio medio de los 12 meses hasta {d['mes_ref']}: {num(d['precio'], 2)} €/MWh. "
                 f"Factura: {millones(co['c_energia'], 2)} al año, el {pct(100 * co['c_energia'] / co['opex'], 0)} del OPEX."),
        idea="es el gasto más grande; por eso el precio de la luz es lo que más mueve el VAN (F19 y F20).")

    filas_opex = [["Energía (F13)", eur(co["c_energia"])], ["Agua (F12)", eur(co["c_agua"])],
                  [f"Personal: {co['personal_n']} × {num(s['precios']['salario_medio_eur'])} €", eur(co["personal"])],
                  [f"Mantenimiento: 2 % de {millones(co['inversion'], 0)}", eur(co["mant"])],
                  [f"Impuestos locales: 0,5 % de {millones(co['inversion'], 0)}", eur(co["imp"])],
                  ["<b>OPEX</b>", f"<b>{eur(co['opex'])}</b>"]]
    add(parte=2, clave="opex", titulo="Gastos de operación (OPEX)",
        pregunta="¿Cuánto cuesta tener el CPD funcionando un año?",
        ecuacion=ecu(mi("OPEX"), IG, sb(mi("Coste"), mi("energía")), MAS, sb(mi("Coste"), mi("agua")), MAS, mi("plantilla"), X,
                     mi("salario"), MAS, mn("0,02"), mi("I"), MAS, mn("0,005"), mi("I")),
        simbolos=[(mi("plantilla"), "personas del tipo (colocation 60) × salario medio de 45.000 €/año"),
                  (mi("I"), "inversión del CPD sin el suelo (colocation 435 M€)"),
                  (mr(mn("0,02"), mo(","), mn("0,005")), "mantenimiento e impuestos locales, como fracción de la inversión")],
        codigo=["src/cpd/simulator.py:desglose_opex", "src/cpd/scoring.py:simular_municipio"],
        cuenta=ecu(cn(co["c_energia"] / 1e6, 2), MAS, cn(co["c_agua"] / 1e6, 2), MAS, cn(co["personal"] / 1e6, 2), MAS,
                   cn(co["mant"] / 1e6, 2), MAS, cn(co["imp"] / 1e6, 3), IG, cn(co["opex"] / 1e6, 2), ud("M€")),
        ejemplo="<b>Ejemplo · A Coruña, colocation</b>" + tabla(["Partida", "€/año"], filas_opex, {1}, total=True),
        idea="todo es igual en las 52 provincias salvo la energía, que cambia con el PUE (es decir, con el clima).")

    add(parte=2, clave="ingresos", titulo="Ingresos anuales",
        pregunta="¿Cuánto cobra el CPD al año?",
        ecuacion=ecu(mi("Ingresos"), IG, mi("TI"), X, mn("1.000"), X, mi("v"), X, mn("12"), X, mi("ocupación"), MAS, mi("r"), X,
                     sb(mi("Coste"), mi("energía"))),
        simbolos=[(mi("v"), "precio de venta en €/kW al mes (colocation 125; edge 155; hiperescala 120; IA 130)"),
                  (mi("ocupación"), "fracción de la sala alquilada (0,85)"),
                  (mi("r"), "parte de la factura de la luz que se cobra al cliente (0,8)")],
        codigo=["src/cpd/simulator.py:ingresos_anuales_eur", "src/cpd/scoring.py:simular_municipio"],
        cuenta=ecu(mn("50"), X, mn("1.000"), X, mn("125"), X, mn("12"), X, mn("0,85"), IG, cn(co["alquiler"], 0)) +
        ecu(MAS, mn("0,8"), X, cn(co["c_energia"], 0), IG, cn(co["alquiler"] + co["ing_energia"], 0), ud("€")),
        ejemplo=(f"<b>Ejemplo · colocation</b>Alquiler {eur(co['alquiler'])} + energía cobrada {eur(co['ing_energia'])}. "
                 "Sin cobrar parte de la luz al cliente, el VAN saldría negativo en todas las provincias (lo explica el propio código)."),
        idea="el alquiler es igual en todas las provincias: por eso el VAN casi no sirve para ordenarlas.")

    add(parte=2, clave="flujo", titulo="Flujo de caja anual",
        pregunta="¿Cuánto dinero le queda al CPD cada año?",
        ecuacion=ecu(mi("F"), IG, mi("Ingresos"), MENOS, mi("OPEX")),
        simbolos=[(mi("F"), "€ al año; se supone igual los 20 años de vida útil (sin obra ni arranque: ver F24)")],
        codigo=["src/cpd/scoring.py:simular_municipio (flujo_anual)"],
        cuenta=ecu(cn(co["alquiler"] + co["ing_energia"], 0), MENOS, cn(co["opex"], 0), IG, cn(co["flujo"], 0), ud("€")),
        ejemplo=f"<b>Ejemplo · A Coruña</b>Colocation: {millones(co['flujo'], 2)} al año. Campus de IA: {millones(ia['flujo'], 1)}.",
        idea="un flujo constante es una simplificación: la vida real tiene obra y arranque (F24).")

    add(parte=2, clave="van", titulo="VAN (valor actual neto)",
        pregunta="Sumando todo lo que entra y sale en 20 años, ¿se gana dinero, en euros de hoy?",
        ecuacion=ecu(mi("VAN"), IG, MENOS, mi("CAPEX"), MAS, suma(mr(mi("t"), IG, mn("1")), mi("n")),
                     fr(sb(mi("F"), mi("t")), sp(par(mn("1"), MAS, mi("r")), mi("t")))) +
        ecu(mi("CAPEX"), IG, mi("I"), MAS, mi("suelo"), PC, mt("  con F constante:  "), mi("VAN"), IG, MENOS, mi("CAPEX"), MAS,
            mi("F"), X, mi("A")),
        simbolos=[(mi("r"), "tasa de descuento: 7 % al año"), (mi("n"), "vida útil: 20 años"),
                  (mi("suelo"), "precio del suelo industrial × superficie (0,1 ha por MW); sin dato, 0 €"),
                  (mi("A"), f"factor de anualidad = Σ 1/1,07ᵗ (t = 1…20): 1 € al año durante 20 años vale hoy "
                            f"{num(co['anualidad'], 4)} €")],
        codigo=["src/cpd/simulator.py:van", "src/cpd/scoring.py:simular_municipio"],
        cuenta=ecu(MENOS, cn(co["capex"], 0), MAS, cn(co["flujo"], 0), X, cn(co["anualidad"], 4)) +
        ecu(IG, cn(co["van"], 0), ud("€")),
        ejemplo=(f"<b>Ejemplo · A Coruña, colocation</b>VAN {millones(co['van'], 2)}: positivo, pero solo un "
                 f"{pct(100 * co['van'] / co['capex'], 1)} de la inversión. El suelo cuenta 0 € porque la provincia no tiene precio de "
                 f"suelo industrial. Campus de IA: VAN {millones(ia['van'], 1)}."),
        extra=figura(fig_van(d), "<b>Por qué el VAN es pequeño:</b> sin descontar se recupera la inversión en "
                                  f"{num(co['payback'], 2)} años, pero un euro del año 20 vale hoy {num(1 / 1.07 ** 20, 2)} €."),
        idea="VAN > 0 quiere decir que rinde más que el 7 %; no es la ganancia total.")

    add(parte=2, clave="roi", titulo="ROI y plazo de recuperación (payback)",
        pregunta="¿Cuánto se gana por euro invertido y cuántos años tarda en volver?",
        ecuacion=ecu(mi("ROI"), IG, fr(mr(suma(mi("t")), sb(mi("F"), mi("t")), MENOS, mi("CAPEX")), mi("CAPEX"))) +
        ecu(mi("Payback"), IG, par(mi("t"), MENOS, mn("1")), MAS, fr(mt("lo que falta al empezar el año t"), sb(mi("F"), mi("t"))),
            mt("   (con F constante: CAPEX ÷ F)")),
        simbolos=[(mi("ROI"), "sin descontar: por cada euro invertido, cuánto vuelve de más en 20 años"),
                  (mi("t"), "primer año en que la caja acumulada (sin descontar) llega a 0")],
        codigo=["src/cpd/simulator.py:roi", "src/cpd/simulator.py:payback_anos"],
        cuenta=ecu(mi("ROI"), IG, fr(mr(mn("20"), X, cn(co["flujo"] / 1e6, 3), MENOS, mn("435")), mn("435")), IG, cn(co["roi"], 4)) +
        ecu(mi("Payback"), IG, fr(mn("435"), cn(co["flujo"] / 1e6, 3)), IG, cn(co["payback"], 2), ud("años")),
        ejemplo=(f"<b>Ejemplo · A Coruña, colocation</b>ROI {num(co['roi'], 4)} (un {pct(100 * co['roi'], 1)} en 20 años) y "
                 f"payback {num(co['payback'], 2)} años (cifras en M€). Campus de IA: ROI {num(ia['roi'], 4)} y payback "
                 f"{num(ia['payback'], 2)} años."),
        idea="ROI y payback no descuentan el tiempo; el VAN sí. Por eso pueden contar historias distintas.")

    add(parte=2, clave="equilibrio", titulo="Precio de la luz de equilibrio",
        pregunta="¿A partir de qué precio de la luz deja de salir rentable?",
        ecuacion=ecu(mi("VAN"), par(mi("p")), IG, mi("VAN"), par(mn("0")), MAS, mi("p"), X, cor(mi("VAN"), par(mn("1")), MENOS,
                                                                                           mi("VAN"), par(mn("0")))) +
        ecu(sp(mi("p"), mo("*")), IG, fr(mr(MENOS, mi("VAN"), par(mn("0"))), mr(mi("VAN"), par(mn("1")), MENOS, mi("VAN"), par(mn("0")))),
            PC, mt("  aquí  "), mi("VAN"), par(mn("1")), MENOS, mi("VAN"), par(mn("0")), IG, MENOS, mi("Consumo"), X,
            par(mn("1"), MENOS, mi("r")), X, mi("A")),
        simbolos=[(mi("p"), "precio de la luz (€/MWh): el VAN es una recta en p"),
                  (sp(mi("p"), mo("*")), "precio que deja el VAN en 0"),
                  (mi("r"), "fracción cobrada al cliente (0,8): el CPD solo paga el 20 % de cada subida"),
                  (mi("A"), "factor de anualidad (F17)")],
        codigo=["src/cpd/simulator.py:precio_equilibrio_electricidad_eur_mwh"],
        cuenta=ecu(sp(mi("p"), mo("*")), IG, cn(d["precio"], 2), MAS,
                   fr(cn(co["van"], 0), mr(cn(co["consumo"], 0), X, mn("0,2"), X, cn(co["anualidad"], 3)))) +
        ecu(IG, cn(co["equilibrio"], 2), ud("€/MWh")),
        ejemplo=(f"<b>Ejemplo · A Coruña, colocation</b>Cada €/MWh de más quita {eur(-co['pendiente'])} de VAN. Con "
                 f"{num(d['precio'], 2)} €/MWh el VAN es {millones(co['van'], 2)}: aguanta hasta {num(co['equilibrio'], 2)} €/MWh, solo "
                 f"{num(co['equilibrio'] - d['precio'], 2)} €/MWh más. El campus de IA aguanta hasta {num(ia['equilibrio'], 2)} €/MWh."),
        idea="el margen frente al precio de la luz es estrecho: es la cifra más importante para defender el VAN.")

    esc = co["escenarios"]
    filas_esc = [[e(v["nombre"]), f"{v['desde']} a {v['hasta']}" if v["desde"] != v["hasta"] else v["desde"], num(v["precio"], 2),
                  millones(v["van"], 1)] for v in esc.values()]
    filas_esc.append(["Media de los últimos 12 meses (el mapa)", f"hasta {d['mes_ref']}", num(d["precio"], 2), millones(co["van"], 1)])
    add(parte=2, clave="escenarios_precio", titulo="VAN con precios de la luz que ya han pasado",
        pregunta="¿Y si la luz cuesta como en los 12 meses más baratos o más caros que hemos visto?",
        ecuacion=ecu(mi("VAN"), par(sb(mi("p"), mi("esc"))), IG, mi("VAN"), par(mi("p")), MAS, par(sb(mi("p"), mi("esc")), MENOS, mi("p")),
                     X, cor(mi("VAN"), par(mn("1")), MENOS, mi("VAN"), par(mn("0")))),
        simbolos=[(sb(mi("p"), mi("esc")), "media de los 12 meses seguidos más baratos, de los más caros, o el último mes (€/MWh)")],
        codigo=["frontend/scripts/simular_provincias.py:escenarios_precio", "src/cpd/features/precio.py:resumen_precio_real"],
        cuenta=ecu(cn(co["van"] / 1e6, 2), MAS, par(cn(esc["maximo_12m"]["precio"], 2), MENOS, cn(d["precio"], 2)), X,
                   par(MENOS, cn(-co["pendiente"] / 1e6, 3))) +
        ecu(IG, cn(esc["maximo_12m"]["van"] / 1e6, 1), ud("M€")),
        ejemplo="<b>Ejemplo · A Coruña, colocation</b>" + tabla(["Escenario", "Meses", "€/MWh", "VAN"], filas_esc, {2, 3},
                                                                 destacada=len(filas_esc) - 1),
        extra=figura(fig_precio_van(d), "<b>El VAN es una recta en el precio de la luz.</b> Con los precios de 2021-2022 o con los del "
                                         "último mes, el CPD pierde dinero."),
        idea="con el precio de los 12 meses más caros, las 49 provincias que eran rentables en colocation dejan de serlo (F37).")

    add(parte=2, clave="co2", titulo="Emisiones de CO₂ e impacto en la red local",
        pregunta="¿Cuánto CO₂ emite y qué parte de la electricidad de la zona se lleva?",
        ecuacion=ecu(sb(mi("CO"), mn("2")), IG, mi("Consumo"), X, par(mn("1"), MENOS, mi("f")), X, mi("e")) +
        ecu(mi("Impacto"), IG, mn("100"), X, fr(mi("Consumo"), sb(mi("Consumo"), mi("zona")))),
        simbolos=[(mi("f"), "fracción de energía renovable del CPD (supuesto fijo de 0,8)"),
                  (mi("e"), "factor de emisión: 0,10 t de CO₂ por MWh no renovable"),
                  (sb(mi("Consumo"), mi("zona")), "electricidad de la comunidad en los últimos 12 meses (MWh, Red Eléctrica)")],
        codigo=["src/cpd/simulator.py:co2_t", "src/cpd/simulator.py:impacto_local_pct"],
        cuenta=ecu(cn(co["consumo"], 0), X, mn("0,2"), X, mn("0,1"), IG, cn(co["co2"], 0), ud("t")) +
        ecu(mn("100"), X, fr(cn(co["consumo"], 0), cn(co["consumo_zona"], 0)), IG, cn(co["impacto"], 2), ud("%")),
        ejemplo=(f"<b>Ejemplo · A Coruña, colocation</b>{num(co['co2'])} t de CO₂ al año y un {pct(co['impacto'], 2)} de la "
                 f"electricidad de Galicia. El campus de IA se llevaría un {pct(ia['impacto'], 1)}."),
        idea="los dos son indicadores del bloque «impacto» (menos es mejor), no filtros.")

    dimension = d["mapa"]["tipos_cpd"]
    filas_dim = [[NOMBRE_TIPO[x["id"]], num(x["potencia_ti_mw"]), num(x["densidad_kw_rack"], 1), num(x["racks"]),
                  num(x["superficie_sala_m2"])] for x in dimension]
    ia_dim = next(x for x in dimension if x["id"] == "ia")
    add(parte=2, clave="racks", titulo="Racks y superficie de sala",
        pregunta="¿Cuántos armarios de servidores caben y cuánta sala hace falta?",
        ecuacion=ecu(mi("Racks"), IG, mo("⌈"), fr(mr(mi("TI"), X, mn("1.000")), mi("densidad")), mo("⌉"), PC, mi("Sala"), IG,
                     mi("Racks"), X, mn("3")),
        simbolos=[(mi("densidad"), "kW por rack: 7,5 en general; 120 en el campus de IA (GPU)"),
                  (mr(mo("⌈"), mo("⌉")), "redondeo hacia arriba"), (mn("3"), "m² de sala por rack, con los pasillos")],
        codigo=["src/cpd/simulator.py:dimensionado"],
        cuenta=ecu(fr(mr(mn("300"), X, mn("1.000")), mn("120")), IG, cn(ia_dim["racks"], 0), ud("racks"), mo("→"),
                   cn(ia_dim["superficie_sala_m2"], 0), ud("m²")),
        ejemplo="<b>Ejemplo · los 4 tipos</b>" + tabla(["Tipo", "TI (MW)", "kW/rack", "Racks", "Sala (m²)"], filas_dim, {1, 2, 3, 4}),
        idea="el campus de IA tiene 6 veces la potencia de colocation en casi 3 veces menos sala.")

    gal = d["gal"]
    add(parte=2, clave="cobertura", titulo="Cobertura renovable prevista",
        pregunta="¿La comunidad produce con renovables tanta electricidad como gasta?",
        ecuacion=ecu(mi("Cobertura"), IG, mn("100"), X, fr(mi("renovable prevista"), mi("demanda prevista"))),
        simbolos=[(mi("renovable prevista"), "MWh renovables de la comunidad en los 12 meses siguientes (modelo de generación)"),
                  (mi("demanda prevista"), "MWh de demanda de la comunidad en los 12 meses siguientes (modelo de demanda)"),
                  (mi("Cobertura"), "% (puede pasar de 100); es un indicador del bloque de energía")],
        codigo=["src/cpd/modelos/__main__.py:ejecutar_anual (cobertura_prevista_pct)", "frontend/scripts/simular_provincias.py:entradas"],
        cuenta=ecu(mn("100"), X, fr(cn(gal["renovable_prevista_mwh"], 0), cn(gal["demanda_prevista_mwh"], 0)), IG,
                   cn(d["cobertura"], 1), ud("%")),
        ejemplo=(f"<b>Ejemplo · Galicia (A Coruña)</b>Hoy cubre un {pct(gal['cobertura_actual_pct'])} "
                 f"({num(gal['renovable_12m_mwh'])} de {num(gal['demanda_12m_mwh'])} MWh); para los próximos 12 meses se prevé un "
                 f"{pct(d['cobertura'])}. El mapa usa la prevista."),
        idea="es el único sitio donde dos modelos (demanda y generación renovable) entran en la nota del mapa.")

    f_ = d["fases"]
    flu = f_["flujos"]
    add(parte=2, clave="fases", titulo="VAN con obra y arranque (vida por fases)",
        pregunta="¿Y si contamos los años de obra y que al principio la sala no está llena?",
        ecuacion=ecu(sb(mi("VAN"), mi("fases")), IG, suma(mr(mi("t"), IG, mn("0")), mn("21")), fr(sb(mi("F"), mi("t")),
                                                                                                sp(mn("1,07"), mi("t")))) +
        ecu(sb(mi("F"), mi("obra")), IG, MENOS, mi("I"), X, sb(mi("reparto"), mi("t")), MENOS, mi("suelo"), MENOS, mi("de fuera"), X,
            mn("49,48"), X, mn("365")) +
        ecu(sb(mi("F"), mi("arranque")), IG, fr(sb(mi("ocupación"), mi("t")), mn("0,85")), X, mi("variable"), MENOS, mi("fijo")),
        simbolos=[(mi("t"), "0 y 1 = obra (40 % y 60 % de la inversión); 2 y 3 = arranque (ocupación 0,50 y 0,75); luego 18 años normales"),
                  (mi("suelo"), "precio del suelo urbano × superficie (cota alta), el primer año"),
                  (mi("de fuera"), "obreros del año que no cubren los parados de construcción e industria; dieta de 49,48 €/día"),
                  (mi("variable"), "alquiler + luz cobrada − factura de la luz − agua; fijo = personal + mantenimiento + impuestos")],
        codigo=["src/cpd/fases.py:flujos_provincia", "src/cpd/fases.py:van_fases", "src/cpd/fases.py:payback_fases"],
        cuenta=ecu(sb(mi("F"), mn("0")), IG, MENOS, mn("0,4"), X, mn("435"), MENOS, cn(f_["suelo_urb"] * f_["sup_m2"] / 1e6, 2), IG,
                   cn(flu[0] / 1e6, 2), ud("M€")) +
        ecu(sb(mi("VAN"), mi("fases")), IG, cn(f_["van"] / 1e6, 1), ud("M€")),
        ejemplo=(f"<b>Ejemplo · A Coruña, colocation</b>Suelo: {num(f_['suelo_urb'])} €/m² × {num(f_['sup_m2'])} m². Con "
                 f"{num(f_['parados'])} parados de construcción e industria no hacen falta obreros de fuera. Flujos: obra "
                 f"{millones(flu[0], 1)} y {millones(flu[1], 1)}; arranque {millones(flu[2], 1)} y {millones(flu[3], 1)}; después "
                 f"{millones(flu[4], 1)} al año. <b>VAN por fases {millones(f_['van'], 1)}</b>; se recupera a los "
                 f"{num(f_['payback'], 1)} años desde el inicio de la obra. Recalculado con el código: el mapa publica el rango del "
                 f"tipo ({millones(f_['van_tipo']['min'], 1)} a {millones(f_['van_tipo']['max'], 1)}) y esta cifra cae dentro."),
        idea="con obra y arranque el VAN de colocation es negativo en todas las provincias: el VAN del mapa es optimista.")

    # ===== Parte 3 · Cómo se miden y se eligen los modelos ===========================================================
    pl = d["precio_luz"]
    yt, pt_ = sb(mi("y"), mi("t")), sb(mi("ŷ"), mi("t"))
    add(parte=3, clave="acierto", titulo="Errores y acierto",
        pregunta="¿Cuánto se equivoca un modelo y cómo lo cuento en una cifra que se entienda?",
        ecuacion=ecu(mi("MAE"), IG, fr(mn("1"), mi("n")), suma(), val(yt, MENOS, pt_), PC, mi("RMSE"), IG,
                     raiz(fr(mn("1"), mi("n")), suma(), sp(par(yt, MENOS, pt_), mn("2"))), PC, mi("MAPE"), IG,
                     fr(mn("100"), mi("n")), suma(), fr(val(yt, MENOS, pt_), val(yt))) +
        ecu(mi("Acierto"), IG, mn("100"), X, par(mn("1"), MENOS, mi("WAPE")), mo(","), mi("WAPE"), IG,
            fr(mr(suma(), val(yt, MENOS, pt_)), mr(suma(), val(yt)))),
        simbolos=[(yt, "valor real"), (pt_, "previsión"), (mi("WAPE"), "error absoluto total dividido por el total real"),
                  (mi("Acierto"), "%; control: 85 mínimo, 90 objetivo, más de 99,9 sospechoso (posible fuga de datos)")],
        codigo=["src/cpd/modelos/metricas.py:acierto_pct", "…:mae", "…:rmse", "…:mape", "…:control_acierto"],
        cuenta=ecu(mn("100"), X, par(mn("1"), MENOS, fr(mr(suma(), val(mi("real"), MENOS, mi("Ridge"))), mr(suma(), val(mi("real")))))
                   , IG, cn(pl["acierto_test"], 1), ud("%")),
        ejemplo=(f"<b>Ejemplo · precio de la luz de mañana, prueba ({pl['n_test']} días)</b>Recalculado desde "
                 f"<code>previsiones_precio_luz.csv</code>: el Ridge acierta un {pct(pl['acierto_test'])}; repetir el precio de hoy, un "
                 f"{pct(pl['acierto_regla'])}. Ojo: acierto ≠ 100 − MAPE. La demanda (ETS) tiene MAPE "
                 f"{pct(d['met_val'].loc['ets', 'mape_pct'], 2)} en validación y acierto {pct(d['met_val'].loc['ets', 'acierto_pct'], 2)}."),
        rec=True,
        idea="se usa el WAPE porque no se dispara cuando el valor real está cerca de 0 (días con la luz casi gratis).")

    o = d["origenes"]
    add(parte=3, clave="origenes", titulo="Backtesting con orígenes que avanzan",
        pregunta="¿Cómo pruebo un modelo de series sin hacer trampa con el futuro?",
        ecuacion=ecu(mi("test"), IG, mi("fin"), MENOS, mn("12"), PC, sb(mi("validación"), mi("k")), IG, mi("fin"), MENOS, mn("24"),
                     MENOS, mi("k"), mo(","), mi("k"), IG, mn("0"), mo("…"), mn("47")),
        simbolos=[(mi("fin"), "último mes con dato"),
                  (mi("origen"), "en cada uno, el modelo se entrena solo con lo anterior y prevé los 12 meses siguientes"),
                  (mn("24"), "12 de horizonte + 12 de test: ningún mes de validación cae en el test")],
        codigo=["src/cpd/modelos/anual.py:definir_origenes", "src/cpd/modelos/anual.py:evaluar"],
        cuenta=ecu(mi("fin"), IG, mt("2026-06"), mo("→"), mi("test"), IG, mt(o.test.strftime("%Y-%m"))) +
        ecu(mi("validación"), IG, mt(f"{o.validacion[0].strftime('%Y-%m')} … {o.validacion[-1].strftime('%Y-%m')}")),
        ejemplo=("<b>Ejemplo · demanda eléctrica por comunidad</b>48 orígenes mensuales (cuatro años). Es el mismo esquema en la "
                 "generación renovable, la temperatura y las reservas de agua. Las fechas salen de la función con el fin del dato que "
                 "dice la model card (<code>docs/modelos/demanda_ccaa.md</code>)."),
        extra=figura(fig_origenes(d), "<b>Nunca se mezcla el futuro con el pasado:</b> el test se mira una sola vez, al final."),
        idea="se pasó de 24 a 48 orígenes para que el contraste de significancia (F29) tuviera potencia.")

    mv = d["met_val"]
    orden_c = list(mv.sort_values("mape_pct").index)
    filas_c = [[e(m), pct(mv.loc[m, "mape_pct"], 2), pct(d["met_test"].loc[m, "mape_pct"], 2)] for m in orden_c]
    add(parte=3, clave="combinacion", titulo="Combinación de los 3 mejores y regla del 5 %",
        pregunta="Si varios modelos funcionan, ¿con cuál me quedo?",
        ecuacion=ecu(sb(mi("ŷ"), mi("comb")), IG, fr(mn("1"), mn("3")), suma(mr(mi("m"), mo("∈"), mt("3 mejores"))), sb(mi("ŷ"), mi("m"))) +
        ecu(mt("el mejor solo si  "), sb(mi("error"), mi("mejor")), mo("&lt;"), mn("0,95"), X, sb(mi("error"), mi("comb")),
            mt(";  si no, la combinación")),
        simbolos=[(sb(mi("ŷ"), mi("m")), "previsión del modelo m"),
                  (mi("error"), "MAPE en la demanda; MAE en las demás series; siempre en validación")],
        codigo=["src/cpd/modelos/anual.py:evaluar (MIEMBROS_COMBINACION = 3, MARGEN_COMBINACION = 0,05)"],
        cuenta=ecu(cn(mv.loc["ets", "mape_pct"], 2), mo("&lt;"), mn("0,95"), X, cn(d["comb"], 2), IG, cn(0.95 * d["comb"], 2),
                   mo("→"), mt("ETS")),
        ejemplo="<b>Ejemplo · demanda por comunidad (MAPE)</b>" + tabla(["Modelo", "Validación", "Test"], filas_c, {1, 2},
                                                                        destacada=orden_c.index("ets")),
        rec=True,
        idea="combinar suele bajar el error porque los modelos se equivocan en momentos distintos; el margen evita cambiar por poco.")

    inf, sup_ = d["intervalo"]
    add(parte=3, clave="intervalo", titulo="Intervalo de la previsión (10-90 %)",
        pregunta="¿Entre qué valores caerá lo real casi siempre?",
        ecuacion=ecu(mi("inferior"), IG, mi("ŷ"), X, sp(mi("e"), sb(mi("q"), mn("10"))), PC, mi("superior"), IG, mi("ŷ"), X,
                     sp(mi("e"), sb(mi("q"), mn("90")))),
        simbolos=[(sb(mi("q"), mn("10")), "percentil 10 de ln(real ÷ previsto) en el backtesting de validación"),
                  (sb(mi("q"), mn("90")), "percentil 90; en la temperatura se suman °C en vez de multiplicar")],
        codigo=["src/cpd/modelos/anual.py:prevision_final", "src/cpd/modelos/anual.py:intervalo_media_anual"],
        cuenta=ecu(cn(cor_["demanda_ccaa_prevision_12m_mwh"], 0), X, sp(mi("e"), cn(math.log(inf), 3)), IG,
                   cn(cor_["demanda_ccaa_prevision_inferior_mwh"], 0), ud("MWh")),
        ejemplo=(f"<b>Ejemplo · demanda de Galicia, 12 meses</b>Previsión {num(cor_['demanda_ccaa_prevision_12m_mwh'])} MWh, entre "
                 f"{num(cor_['demanda_ccaa_prevision_inferior_mwh'])} y {num(cor_['demanda_ccaa_prevision_superior_mwh'])}: "
                 f"{pct(100 * (inf - 1), 1)} y +{pct(100 * (sup_ - 1), 1)} sobre la previsión (el exponente sale de esos cocientes)."),
        idea="es un intervalo empírico: sale de los errores que el modelo ya cometió, no de una fórmula teórica.")

    dm = pl["dm"]
    add(parte=3, clave="dm", titulo="Contraste de Diebold-Mariano (con corrección HLN)",
        pregunta="¿El modelo acierta más que la regla sencilla por algo más que suerte?",
        ecuacion=ecu(sb(mi("d"), mi("t")), IG, val(sb(mi("e"), mi("ref,t"))), MENOS, val(sb(mi("e"), mi("mod,t"))), PC, mi("DM"), IG,
                     fr(barra("d"), raiz(fr(mi("V"), mi("n")))), X,
                     raiz(fr(mr(mi("n"), MAS, mn("1"), MENOS, mn("2"), mi("h"), MAS, fr(mr(mi("h"), par(mi("h"), MENOS, mn("1"))), mi("n"))),
                             mi("n")))) +
        ecu(mi("V"), IG, sb(mi("γ"), mn("0")), MAS, mn("2"), suma(mr(mi("k"), IG, mn("1")), mr(mi("h"), MENOS, mn("1"))),
            par(mn("1"), MENOS, fr(mi("k"), mi("h"))), sb(mi("γ"), mi("k")), PC, mi("p"), IG, mi("P"),
            par(sb(mi("t"), mr(mi("n"), MENOS, mn("1"))), mo("&gt;"), mi("DM"))),
        simbolos=[(sb(mi("d"), mi("t")), "error de la referencia menos error del modelo en cada origen (positivo = gana el modelo)"),
                  (barra("d"), "media de las diferencias"),
                  (mi("V"), "varianza de Newey-West (núcleo de Bartlett, h − 1 retardos): las previsiones se solapan"),
                  (sb(mi("γ"), mi("k")), "autocovarianza de d con k pasos de retraso"),
                  (mi("h"), "horizonte (12 meses; 1 día en el precio de mañana)"),
                  (mi("p"), "p-valor unilateral con una t de Student de n − 1 grados")],
        codigo=["src/cpd/modelos/significancia.py:diebold_mariano", "…:_varianza_hac", "…:contraste_backtesting"],
        cuenta=ecu(mi("n"), IG, mn(num(dm["n"])), mo(","), barra("d"), IG, cn(dm["diferencia_media"], 2), ud("€/MWh")) +
        ecu(mo("→"), mi("DM"), IG, cn(dm["estadistico"], 3), mo(","), mi("p"), mo("&lt;"), mn("0,001")),
        ejemplo=(f"<b>Ejemplo · precio de mañana: Ridge frente a «el precio de hoy»</b>Recalculado con la función del proyecto sobre "
                 f"los {num(dm['n'])} días de validación: el Ridge yerra {num(dm['diferencia_media'], 2)} €/MWh menos de media (un "
                 f"{pct(pl['mejora'])} menos de error total). Con h = 1 la varianza es la de siempre y la corrección vale casi 1."),
        rec=True,
        idea="si el modelo no gana con p < 0,05, se usa la referencia (F30): por eso algunos «modelos» del mapa son reglas.")

    nombres = {"anual/demanda": "Demanda por comunidad", "anual/generacion_renovable": "Generación renovable",
               "anual/reservas": "Reservas de agua", "anual/temperatura": "Temperatura", "cpd_municipal": "CPD por municipio",
               "operacion": "Operación del CPD", "precio_luz/1": "Precio de la luz, mañana",
               "precio_luz/365": "Precio de la luz, a 1 año", "sismico": "Terremotos por zona"}
    filas_s = []
    for clave, nombre in nombres.items():
        s_ = d["sig"].get(clave)
        if not isinstance(s_, dict) or s_.get("p_valor") is None:
            continue
        gana = s_.get("significativo") and not s_.get("usa_referencia")
        filas_s.append([nombre, e(s_.get("candidato") or "—"), e(s_.get("referencia") or "—"), num(s_["estadistico"], 2),
                        "&lt; 0,001" if s_["p_valor"] < 0.001 else num(s_["p_valor"], 3),
                        pct(s_["mejora_pct"], 1) if s_.get("mejora_pct") is not None else "—",
                        "<span class='ok'>modelo</span>" if gana else "<span class='ko'>referencia</span>"])
    add(parte=3, clave="regla", titulo="Regla de decisión: modelo o referencia",
        pregunta="Con el p-valor en la mano, ¿qué se publica?",
        ecuacion=ecu(mt("se usa el modelo si  "), mi("p"), mo("&lt;"), mi("α"), IG, mn("0,05"), mt(";  si no, la referencia sin entrenar")),
        simbolos=[(mi("α"), "nivel de significación del 5 % (petición del equipo)"),
                  (mi("referencia"), "mismo mes del año anterior, último valor o climatología; en el precio, la regla del horizonte")],
        codigo=["src/cpd/modelos/significancia.py:elegir_con_significancia", "data/curated/modelos/significancia_modelos.json"],
        cuenta=ecu(mi("operación"), mo(":"), mi("p"), IG, cn(d["sig"]["operacion"]["p_valor"], 3), mo("&gt;"), mn("0,05"), mo("→"),
                   mt("referencia")),
        ejemplo=("<b>Ejemplo · operación del CPD</b>La cadena de modelos (temperatura prevista → PUE → consumo) no gana a su "
                 f"referencia: p = {num(d['sig']['operacion']['p_valor'], 3)}. Se publica la referencia. La tabla de abajo es la "
                 "decisión de todos los modelos (DM, o t donde hay pocas ventanas)."),
        extra=tabla(["Modelo", "Candidato", "Referencia", "DM o t", "p", "Mejora", "Se usa"], filas_s, {3, 4, 5}),
        idea="que el precio a 1 año use la media de 28 días no es un fallo: es la regla funcionando.")

    # ===== Parte 4 · Los modelos uno a uno ============================================================================
    u = pl["ultima"]
    add(parte=4, clave="precio_luz", titulo="Precio de la luz: nivel reciente + corrección",
        pregunta="¿Cuánto costará la luz mañana (o dentro de h días)?",
        ecuacion=ecu(sb(mi("ŷ"), mi("t+h")), IG, mi("máx"), par(mn("0"), mo(","), sb(mi("base"), mi("t")), MAS, mi("f"),
                                                                par(sb(mi("x"), mi("t"))))) +
        ecu(sb(mi("base"), mi("t")), IG, mt("media de 7 días si h ≤ 60; media de 28 días si h > 60")),
        simbolos=[(mi("f"), "Ridge (α = 50), Gradient Boosting (error absoluto) o Extra Trees, entrenado con (real − base)"),
                  (sb(mi("x"), mi("t")), f"{pl['datos']['variables']} variables: precios pasados, gas, tiempo, mezcla de generación, "
                                         "calendario"),
                  (mi("tiempo"), "viento², frío = máx(15 − T, 0), calor = máx(T − 22, 0); estación: sen y cos de 2π·día/365,25"),
                  (mi("reentreno"), "cada trimestre; prueba = los últimos 365 días")],
        codigo=["src/cpd/modelos/precio_luz.py:_validar", "…:variables", "…:prever_precio", "…:elegir"],
        cuenta=ecu(cn(u["media_7d"], 2), MAS, par(cn(u["ridge"] - u["media_7d"], 2)), IG, cn(u["ridge"], 2), ud("€/MWh")) +
        ecu(mt("real: "), cn(u["real"], 2), ud("€/MWh")),
        ejemplo=(f"<b>Ejemplo · último día de la prueba ({u['fecha'].strftime('%d/%m/%Y')})</b>La media de 7 días era "
                 f"{num(u['media_7d'], 2)} €/MWh y el Ridge corrige {num(u['ridge'] - u['media_7d'], 2)}: prevé {num(u['ridge'], 2)}; "
                 f"fue {num(u['real'], 2)}. Repetir el precio de hoy daba {num(u['precio_hoy'], 2)}. En toda la prueba el error medio "
                 f"del Ridge es {num(pl['mae_test'], 2)} €/MWh."),
        idea="aprender la diferencia con la base evita que el modelo confunda una subida general con una señal.")

    ej = d["ahorro"]["ejemplo"]
    fila_m = next(f for f in d["ahorro"]["filas"] if f["id"] == "modelo")
    fila_p = next(f for f in d["ahorro"]["filas"] if f["id"] == "perfecto")
    add(parte=4, clave="ahorro", titulo="Ahorro por mover trabajo de día",
        pregunta="¿Cuánto se ahorra moviendo el trabajo que puede esperar a los días más baratos?",
        ecuacion=ecu(sb(mi("ahorro"), mi("semana")), IG, sb(barra("p"), mt("2 previstos más caros")), MENOS,
                     sb(barra("p"), mt("2 previstos más baratos"))) +
        ecu(mi("MWh movidos"), IG, mi("consumo diario"), X, mn("0,10"), X, mn("2"), X, mn("52"), PC, mi("€/año"), IG,
            mi("MWh movidos"), X, mi("ahorro medio")),
        simbolos=[(barra("p"), "precio real medio (€/MWh) de esos días; los días se escogen con la previsión del domingo"),
                  (mn("0,10"), "10 % de la carga puede esperar (supuesto a calibrar)")],
        codigo=["src/cpd/modelos/precio_luz.py:ahorro_mover_carga", "…:_resumen_ahorro"],
        cuenta=ecu(mn("1.248"), X, mn("0,1"), X, mn("2"), X, mn("52"), IG, cn(ej["mwh_anio"], 1), ud("MWh")) +
        ecu(cn(ej["mwh_anio"], 1), X, cn(fila_m["validacion"], 2), IG, cn(ej["eur_anio"], 0), ud("€/año")),
        ejemplo=(f"<b>Ejemplo · CPD de 50 MW</b>Consumo diario 50 × 0,8 × 1,3 × 24 = 1.248 MWh. Con la previsión se ahorran "
                 f"{num(fila_m['validacion'], 2)} €/MWh movido en validación: el {pct(fila_m['pct_posible_validacion'], 0)} de lo "
                 f"que se ahorraría sabiendo el futuro ({num(fila_p['validacion'], 2)} €/MWh). Con el tiempo mal previsto, "
                 f"{eur(ej['eur_anio_con_error'])} al año."),
        idea="es poco frente a la factura (unos 0,4 de 41 M€): sirve para operar, no cambia el mapa.")

    sis = d["sismico"]
    ll = sis["metricas"]
    add(parte=4, clave="sismico", titulo="Terremotos: log-loss, probabilidad por provincia y t por ventanas",
        pregunta="¿Qué probabilidad hay de un terremoto de magnitud 3 o más en un año?",
        ecuacion=ecu(mi("log-loss"), IG, MENOS, fr(mn("1"), mi("n")), suma(), cor(sb(mi("y"), mi("c")), ln(sb(mi("p"), mi("c"))), MAS,
                                                                               par(mn("1"), MENOS, sb(mi("y"), mi("c"))),
                                                                               ln(par(mn("1"), MENOS, sb(mi("p"), mi("c")))))) +
        ecu(sb(mi("P"), mi("provincia")), IG, mn("1"), MENOS, grande("∏", mi("c")), par(mn("1"), MENOS, sb(mi("p"), mi("c")), X,
                                                                                        sb(mi("a"), mi("c")))) +
        ecu(mi("t"), IG, fr(barra("m"), mr(mi("s"), mo("/"), raiz(mi("n")))), mt("  (m = log-loss de la referencia − la del modelo, por ventana)")),
        simbolos=[(sb(mi("p"), mi("c")), "probabilidad prevista para la celda c (cuadro de 0,25°)"),
                  (sb(mi("y"), mi("c")), "1 si en la celda tembló (M ≥ 3) en la ventana; 0 si no"),
                  (sb(mi("a"), mi("c")), "fracción de la celda que cae en la provincia"),
                  (mr(barra("m"), mo(","), mi("s"), mo(","), mi("n")), "media y desviación de la mejora en las n = 6 ventanas de 12 meses de validación; "
                                  "la referencia es la densidad de terremotos a 30 km")],
        codigo=["src/cpd/modelos/sismico.py:_perdida", "…:por_provincia", "…:contraste"],
        cuenta=ecu(mi("log-loss"), X, mn("1.000"), IG, cn(sis["log_loss"], 3)) +
        ecu(mt(f"{num(sis['n_celdas'])} celdas, {sis['con_terremoto']} con terremoto")),
        ejemplo=(f"<b>Ejemplo · prueba ({sis['n_celdas']} celdas de España)</b>Recalculada desde "
                 f"<code>sismico_celdas.csv</code>, la log-loss ×1000 de la combinación es {num(sis['log_loss'], 3)}; la referencia da "
                 f"{num(ll[(sis['referencia'], 'test')]['log_loss_x1000'], 1)}. En validación la mejora por ventana fue "
                 f"{', '.join(num(m, 1) for m in sis['mejoras'])} % y la t publicada, {num(sis['sig']['estadistico'], 3)} "
                 f"(p = {num(sis['sig']['p_valor'], 4)}); no se recalcula porque la log-loss de cada celda en cada ventana no se guarda. "
                 f"A Coruña: {pct(sis['cor']['prob_pct'])} al año (tampoco se recalcula: no se publica qué parte de cada celda cae en "
                 f"la provincia); {e(sis['max']['nombre'])}, {pct(sis['max']['prob_pct'])}."),
        idea="la log-loss castiga estar muy seguro y fallar; con solo 6 ventanas se usa una t, no Diebold-Mariano.")

    mun = d["municipal"]
    mc = mun["mc"]
    total_mc = mc["vp"] + mc["fp"] + mc["fn"] + mc["vn"]
    add(parte=4, clave="municipal", titulo="CPD por municipio: devianza, captura y matriz de confusión",
        pregunta="¿El modelo pone arriba los municipios a los que luego llegan CPD?",
        ecuacion=ecu(mi("D"), IG, mn("2"), cor(mi("y"), ln(fr(mi("y"), mi("μ"))), MENOS, par(mi("y"), MENOS, mi("μ"))), PC,
                     sb(mi("captura"), mi("k")), IG, mn("100"), X, fr(mt("altas en los k primeros"), mt("altas totales"))) +
        ecu(mi("precisión"), IG, fr(mi("VP"), mr(mi("VP"), MAS, mi("FP"))), PC, mi("sensibilidad"), IG,
            fr(mi("VP"), mr(mi("VP"), MAS, mi("FN"))), PC, mi("F1"), IG, fr(mr(mn("2"), mi("P"), mi("S")), mr(mi("P"), MAS, mi("S")))),
        simbolos=[(mi("y, μ"), "CPD nuevos del municipio en el año y los previstos (Poisson); y·ln(y/μ) = 0 si y = 0"),
                  (mi("VP, FP, FN, VN"), f"aciertos y fallos al marcar los {mun['tope']} primeros como «llegará un CPD»"),
                  (mi("contraste"), "t pareada de la devianza por municipio frente a la referencia (solo población)")],
        codigo=["src/cpd/modelos/cpd_municipal.py:_devianza_fila", "…:metricas_orden", "…:metricas_como_clasificador",
                "…:contraste_devianza"],
        cuenta=ecu(mi("precisión"), IG, fr(mn(str(mc["vp"])), mn(str(mc["vp"] + mc["fp"]))), IG, cn(mc["precision"], 2), PC,
                   mi("sensibilidad"), IG, fr(mn(str(mc["vp"])), mn(str(mc["vp"] + mc["fn"]))), IG, cn(mc["recall"], 2)) +
        ecu(mi("F1"), IG, cn(mc["f1"], 2)),
        ejemplo=(f"<b>Ejemplo · examen en España ({num(mun['met']['municipios'])} municipios, {mun['met']['cpd_nuevos']} CPD nuevos)</b>"
                 f"El random forest acierta {mc['vp']} de los {mc['vp'] + mc['fn']} municipios con altas en sus 50 primeros; la "
                 f"referencia (solo población), {mun['ref_mc']['vp']}. Captura en los 50 primeros: {pct(mun['met']['captura_top50_pct'])} "
                 f"frente a {pct(mun['ref']['captura_top50_pct'])}. Exactitud {pct(100 * mc['exactitud'], 2)}, pero decir siempre «no» "
                 f"ya da un {pct(100 * (mc['vn'] + mc['fp']) / total_mc, 2)}: con clases tan desequilibradas la exactitud no sirve."),
        rec=True,
        idea="importa el orden (captura), no la exactitud; en España la diferencia con la referencia no es concluyente.")

    esc_d = d["escenarios"]
    fin_d = esc_d["final"]
    add(parte=4, clave="escenarios", titulo="Escenarios de demanda eléctrica a 10 años",
        pregunta="Si se construye lo que ya tiene red concedida, ¿cuánto sube la demanda de España?",
        ecuacion=ecu(mi("TWh"), IG, fr(mr(mi("MW"), X, mn("8.760"), X, mi("u")), sp(mn("10"), mn("6"))), PC,
                     sb(mi("Demanda"), mi("año k")), IG, sb(mi("Demanda"), mi("hoy")), MAS, mi("TWh"), X, mi("ρ"), X, fr(mi("k"), mn("10"))),
        simbolos=[(mi("u"), "factor de utilización (0,8)"), (mi("ρ"), "parte que se construye: 25 %, 50 % o 100 %"),
                  (mi("k"), "años desde hoy (rampa lineal hasta el año 10)"),
                  (mi("techo"), "otorgada + pendiente de concesión, entera")],
        codigo=["src/cpd/modelos/escenarios.py:energia_twh", "…:escenarios_nacionales", "…:por_ccaa"],
        cuenta=ecu(fr(mr(cn(esc_d["otorgada_mw"], 0), X, mn("8.760"), X, mn("0,8")), sp(mn("10"), mn("6"))), IG,
                   cn(esc_d["otorgada_twh_anio"], 1), ud("TWh")) +
        ecu(cn(esc_d["ultimo_real"]["valor"], 1), MAS, cn(esc_d["otorgada_twh_anio"], 1), IG, cn(fin_d["otorgada_100"]["demanda_twh"], 1),
            mi("TWh")),
        ejemplo=(f"<b>Ejemplo · España en {esc_d['anio_final']}</b>Hoy {num(esc_d['ultimo_real']['valor'], 1)} TWh "
                 f"({esc_d['ultimo_real']['anio']}). Con el 25 % de la red otorgada: {num(fin_d['otorgada_25']['demanda_twh'], 1)} TWh "
                 f"(+{pct(fin_d['otorgada_25']['cambio_pct'])}); con el 100 %: {num(fin_d['otorgada_100']['demanda_twh'], 1)} "
                 f"(+{pct(fin_d['otorgada_100']['cambio_pct'])}); techo: {num(fin_d['techo']['demanda_twh'], 1)} TWh."),
        rec=True,
        idea="son escenarios con supuestos, no previsiones: no se puede medir su acierto.")

    rp, rd = d["reg_pub"], d["reg_dem"]
    add(parte=4, clave="regresion", titulo="Regresión del VAN sobre la salida de cada modelo",
        pregunta="Entre provincias, ¿cuánto se mueve el VAN cuando cambia lo que prevé un modelo?",
        ecuacion=ecu(sb(mi("VAN"), mi("i")), IG, mi("a"), MAS, mi("b"), sb(mi("x"), mi("i")), MAS, sb(mi("ε"), mi("i")), PC,
                     mi("IC95"), IG, mi("b"), mo("±"), sb(mi("t"), mr(mn("0,975"), mo(";"), mi("n"), MENOS, mn("2"))), X, mi("EE"),
                     par(mi("b"))) +
        ecu(mt("controlada:  "), sb(mi("VAN"), mi("i")), IG, mi("a"), MAS, mi("b"), sb(mi("x"), mi("i")), MAS, mi("c"),
            sb(mi("T"), mi("i")), MAS, sb(mi("ε"), mi("i"))),
        simbolos=[(sb(mi("x"), mi("i")), "salida del modelo en la provincia i (temperatura prevista, demanda prevista…)"),
                  (mi("b"), "pendiente: € de VAN por unidad de x"), (mi("EE"), "error estándar de b; p-valor con t de n − 2 grados"),
                  (sb(mi("T"), mi("i")), "temperatura: se añade como control porque entre provincias el VAN depende casi solo del clima")],
        codigo=["src/cpd/modelos/significancia.py:regresion_lineal", "…:regresion_controlada",
                "frontend/scripts/simular_provincias.py:regresiones_van"],
        cuenta=ecu(mi("b"), IG, cn(d["reg"]["pendiente"], 0), ud("€/°C"), PC, sp(mi("R"), mn("2")), IG, cn(rp["r2"], 4)),
        ejemplo=(f"<b>Ejemplo · colocation</b>Cada °C más de temperatura prevista quita {eur(-d['reg']['pendiente'])} de VAN "
                 f"(R² {num(rp['r2'], 3)}; recalculado). La demanda prevista sale «significativa» sola (p = {num(rd['p_valor'], 4)}, "
                 f"R² {num(rd['r2'], 3)}), pero con la temperatura como control su pendiente es "
                 f"{num(abs((rd.get('controlada') or {}).get('pendiente', 0) or 0), 0)}: era el clima disfrazado."),
        idea="es una asociación entre provincias, no un efecto causal; el control evita conclusiones falsas.")

    nombres_abl = {"cobertura_renovable": "Sin la cobertura renovable prevista", "cobertura_renovable_real": "Cobertura real, no la prevista",
                   "pue_clima": "PUE fijo (sin el clima)", "precio_luz_minimo_12m": "Luz de los 12 meses más baratos",
                   "precio_luz_maximo_12m": "Luz de los 12 meses más caros", "precio_luz_ultimo_mes": "Luz del último mes",
                   "demanda_clientes": "Sin la demanda de clientes", "red_otorgada": "Sin la red otorgada"}
    ab = {tipo: {x["id"]: x for x in d["abl"][tipo]} for tipo in ("colocation", "ia")}

    def tres(x: dict | None) -> list[str]:
        if not x:
            return ["—", "—", "—"]
        return [num(x["cambian_clase"]), num(x["max_salto_puesto"]) if x.get("max_salto_puesto") is not None else "—",
                num(x["spearman"], 3) if x.get("spearman") is not None else "—"]

    filas_a = [[v, *tres(ab["colocation"].get(k_)), *tres(ab["ia"].get(k_))] for k_, v in nombres_abl.items()]
    vt = d["validacion_tipos"]
    add(parte=4, clave="ablacion", titulo="Ablación y correlación de Spearman",
        pregunta="Si quito una pieza, ¿cuánto cambia el mapa? ¿Y se parece el mapa a donde ya hay CPD?",
        ecuacion=ecu(mi("ρ"), IG, mi("corr"), par(mi("puesto"), par(mi("A")), mo(","), mi("puesto"), par(mi("B"))), IG, mn("1"), MENOS,
                     fr(mr(mn("6"), suma(), sp(sb(mi("d"), mi("i")), mn("2"))), mr(mi("n"), par(sp(mi("n"), mn("2")), MENOS, mn("1"))))),
        simbolos=[(mi("A, B"), "dos ordenaciones de las 52 provincias (con y sin la pieza; o idoneidad y CPD que ya existen)"),
                  (sb(mi("d"), mi("i")), "diferencia de puesto de la provincia i (la segunda forma solo vale sin empates)"),
                  (mi("ρ"), "1 = mismo orden; 0 = nada que ver; −1 = orden al revés")],
        codigo=["frontend/scripts/simular_provincias.py:comparar_clases", "…:simular → contraste"],
        cuenta=ecu(mt("idoneidad: "), mi("ρ"), IG, cn(vt["colocation"]["spearman_idoneidad"], 3)) +
        ecu(mt("solo técnica: "), mi("ρ"), IG, cn(vt["colocation"]["spearman_solo_tecnica"], 3)),
        ejemplo=(f"<b>Ejemplo · validación de colocation</b>Frente al número de CPD que ya hay en cada provincia, la idoneidad da "
                 f"ρ = {num(vt['colocation']['spearman_idoneidad'], 3)}; la viabilidad técnica sola, "
                 f"{num(vt['colocation']['spearman_solo_tecnica'], 3)}. La tabla de abajo es la ablación: qué pasa al quitar o "
                 "cambiar cada pieza (provincias que cambian de clase, mayor salto de puesto y ρ con el mapa publicado)."),
        extra=tabla(["Variante", "Colocation: cambian de clase", "salto máx.", "ρ", "IA: cambian de clase", "salto máx.", "ρ"],
                    filas_a, {1, 2, 3, 4, 5, 6}),
        idea="sin la demanda, la idoneidad de colocation se parece al revés a donde hay CPD hoy: por eso la demanda pesa 0,7.")

    aj = d["pue_real"]["ajuste"]
    add(parte=4, clave="pue_real", titulo="PUE real frente a la temperatura",
        pregunta="¿De dónde salen la base 1,11 y la subida de 0,003 por °C de hiperescala e IA?",
        ecuacion=ecu(sb(mi("PUE"), mi("j")), IG, mi("a"), MAS, mi("g"), X, sb(mi("T"), mi("j")), MAS, sb(mi("ε"), mi("j")), PC,
                     sb(mi("PUE"), mn("15")), IG, mi("a"), MAS, mn("15"), mi("g")),
        simbolos=[(mi("j"), f"cada uno de los {aj['n']} CPD de Google con PUE y temperatura publicados"),
                  (mi("g"), "subida del PUE por °C (pendiente de la recta)"),
                  (mi("error medio"), "media de (PUE estimado − PUE real) en esos centros")],
        codigo=["src/cpd/modelos/pue_real.py:ajustar_clima", "…:resumen"],
        cuenta=ecu(mi("g"), IG, cn(d["ajuste_pue"].slope, 4), mt(f" [{num(aj['inferior'], 4)}; {num(aj['superior'], 4)}]"),
                   mo(","), sp(mi("R"), mn("2")), IG, cn(aj["r2"], 3)) +
        ecu(sb(mi("PUE"), mn("15")), IG, cn(aj["pue_15"], 4)),
        ejemplo=(f"<b>Ejemplo · ajuste recalculado</b>La pendiente se redondea a 0,003 y la base se toma de la media de AWS en "
                 f"Europa (1,11). Con la heurística de aire el error medio era {num(d['pue_real']['error_medio']['antes'], 3)}; con la "
                 f"nueva, {num(d['pue_real']['error_medio']['ahora'], 3)}."),
        idea="solo cambia hiperescala e IA: colocation y edge siguen con 1,45 + 0,01 por °C.")
    # Los textos citan fichas por su número (F4, F5, F17, F19, F20, F24, F29, F30, F37, F38): el orden no puede cambiar.
    citadas = {"F3": "minmax", "F4": "bloque", "F5": "tecnica", "F9": "clase", "F12": "agua", "F13": "factura", "F17": "van",
               "F19": "equilibrio", "F20": "escenarios_precio", "F24": "fases", "F29": "dm", "F30": "regla",
               "F37": "ablacion", "F38": "pue_real"}
    por_id = {f["id"]: f["clave"] for f in salida}
    comprobar(all(por_id.get(i) == c for i, c in citadas.items()), "las referencias «Fn» de los textos apuntan a su ficha")
    return salida


# ---------------------------------------------------------------------------------------------------------------------
# Documento
# ---------------------------------------------------------------------------------------------------------------------

PARTES = {
    1: ("De los datos a la nota del mapa", "Filtros, normalización, bloques, viabilidad técnica, demanda, red e idoneidad."),
    2: ("Las cuentas del CPD", "El simulador: PUE, consumo, agua, OPEX, ingresos, VAN, ROI, payback y precio de equilibrio."),
    3: ("Cómo se miden y se eligen los modelos", "Acierto, backtesting, combinación, intervalo y Diebold-Mariano."),
    4: ("Los modelos uno a uno", "Precio de la luz, terremotos, CPD por municipio, escenarios, regresión, ablación y PUE real."),
}


def html_ficha(f: dict) -> str:
    simbolos = "".join(f"<dt>{ecu(s, linea=True)}</dt><dd>{e(texto)}</dd>" for s, texto in f["simbolos"])
    codigo = " · ".join(f"<code>{e(c)}</code>" for c in f["codigo"])
    rec = f" {REC}" if f.get("rec") else ""
    return f"""
<div class="formula" id="{f['id']}">
  <div class="cab"><span class="id">{f['id']}</span><h3>{e(f['titulo'])}</h3>{rec}</div>
  <div class="pregunta">{e(f['pregunta'])}</div>
  <div class="ecuacion">{f['ecuacion']}</div>
  <div class="dos">
    <div><dl class="simbolos">{simbolos}</dl><div class="donde">Código: {codigo}</div></div>
    <div class="ejemplo">{f['ejemplo']}<div class="cuenta">{f.get('cuenta', '')}</div></div>
  </div>
  {f.get('extra', '')}
  <div class="idea">{e(f['idea'])}</div>
</div>"""


def _portada(d: dict, lista: list[dict]) -> str:
    ia = d["calc"]["ia"]
    sub = d["cor"]["perfiles"]["ia"]["sub_scores"]
    ids = {k: [f["id"] for f in lista if f["parte"] == k] for k in PARTES}
    indice = "".join(f"<div><b>{k} · {e(v[0])}</b>{e(v[1])} ({ids[k][0]} a {ids[k][-1]})</div>" for k, v in PARTES.items())
    return f"""
<section class="portada">
  <div class="antetitulo">Proyecto 3 · Viabilidad de un CPD · datos hasta {e(d['mes_ref'])}</div>
  <h1>Las fórmulas del mapa<br>y de los modelos</h1>
  <p class="sub">Cada fórmula con la pregunta que responde, sus símbolos y unidades, dónde está en el código y un ejemplo resuelto
    con cifras reales. Casi todos los ejemplos son de A Coruña.</p>
  <div class="respuesta">
    <span class="q">¿De dónde sale el {num(ia['idoneidad'], 1)} de A Coruña en el campus de IA?</span>
    {ecu(mi("Idoneidad"), IG, mn("0,1"), X, cn(d['red'][COR], 1), MAS, mn("0,9"), X, cn(ia['tecnica'], 1), IG, cn(ia['idoneidad'], 1))}
    La red ya otorgada a grandes consumos en la provincia vale {num(d['red'][COR], 1)} sobre 100 y la viabilidad técnica,
    {num(ia['tecnica'], 1)}: la media de los 8 bloques con los pesos del campus de IA (energía {num(sub['energia'], 1)} × 0,40,
    agua {num(sub['agua_refrigeracion'], 1)} × 0,20…). Cada bloque es la media de sus indicadores pasados a 0-100 con mín-máx.
  </div>
  <div class="fichas">
    <div class="ficha-n"><div class="grande">{len(lista)}</div><div class="texto">fórmulas explicadas, del filtro eliminatorio al
      contraste de Diebold-Mariano</div></div>
    <div class="ficha-n"><div class="grande">{num(d['comprobadas'])}</div><div class="texto">cifras recalculadas con el código del
      proyecto que coinciden con lo publicado (si una falla, no hay PDF)</div></div>
    <div class="ficha-n"><div class="grande">52 × 4</div><div class="texto">provincias por tipo de CPD: edge 5 MW, colocation 50 MW,
      hiperescala 150 MW y campus de IA 300 MW</div></div>
    <div class="ficha-n"><div class="grande">{num(d['precio'], 2)}</div><div class="texto">€/MWh: precio de la luz del mapa, media de los
      12 meses hasta {e(d['mes_ref'])}</div></div>
  </div>
  <div class="etiqueta">La cadena del mapa</div>
  <div class="cadena">
    <div><b>Datos</b>52 provincias, últimos 12 meses</div>
    <div><b>Filtros</b><span class="f">F1-F2</span> ¿entra o no?</div>
    <div><b>0-100</b><span class="f">F3</span> mín-máx</div>
    <div><b>Bloques</b><span class="f">F4</span> media</div>
    <div><b>Técnica</b><span class="f">F5</span> media con pesos</div>
    <div><b>Idoneidad</b><span class="f">F6-F8</span> + demanda o red</div>
    <div><b>Clase</b><span class="f">F9</span> tercios</div>
  </div>
  <div class="indice">{indice}</div>
  <div class="caja"><b>Cómo leer cada ficha</b>Arriba, la pregunta en azul y la fórmula. Debajo, a la izquierda, qué es cada símbolo y
    dónde está en el código; a la derecha, en verde, el ejemplo con cifras reales (el script lo recalcula y lo compara con lo
    publicado). Al final, una frase para decirla en clase. Lo que no viene de clase lleva la marca {REC}.</div>
</section>"""


def _parte(k: int, lista: list[dict]) -> str:
    titulo, texto = PARTES[k]
    cuerpo = "".join(html_ficha(f) for f in lista if f["parte"] == k)
    return f'<section><h2><span class="paso">{k} ·</span> {e(titulo)}</h2><p class="nota">{e(texto)}</p>{cuerpo}</section>'


def diferencias(d: dict) -> list[tuple[str, str]]:
    """Diferencias entre la documentación y el código encontradas al recalcular (título, explicación HTML)."""
    co = d["calc"]["colocation"]
    op = d["op"]
    ficha_op = next(f for f in d["prev"]["fichas_modelos"]["fichas"] if f["id"] == "operacion")
    p_op = d["sig"]["operacion"]["p_valor"]
    return [
        ("El CO₂ del mapa y el del modelo de operación no usan la misma fracción renovable.",
         f"El mapa usa un 80 % fijo (<code>config/settings.yaml → pct_renovable</code>): {num(co['co2'])} t al año en A Coruña "
         f"(colocation). El modelo de operación usa el mix real de la comunidad (un {pct(100 * d['ren_op'], 1)} implícito en "
         f"Galicia): {num(op['emisiones_actual_t'])} t."),
        ("La ficha del modelo de operación da una sola fórmula del PUE.",
         f"Dice «{e(ficha_op['calculo'][0])}». Es la de colocation y edge; hiperescala e IA usan "
         "1,11 + 0,003 × (T − 15) en el mapa, y <code>src/cpd/modelos/operacion.py:operacion_anual</code> siempre usa la de aire."),
        ("El consumo de A Coruña sale 10 MWh distinto en el mapa y en operación.",
         f"{num(co['consumo'])} frente a {num(op['consumo_actual_mwh'])} MWh. Operación parte de la temperatura que publica el modelo "
         f"de temperatura, guardada con 2 decimales ({num(round(co['temp'], 2), 2)} °C → PUE {num(d['pue_op'], 4)}); el mapa no ({num(co['temp'], 4)} °C → "
         f"{num(co['pue'], 4)}). Es un 0,002 %: no cambia nada."),
        ("Operación está marcado como uso «decisión», pero no supera a su referencia.",
         f"Diebold-Mariano p = {num(p_op, 3)}: se usa la referencia, {e(d['sig']['operacion'].get('referencia', ''))}. El mapa no "
         "cambia, porque usa la temperatura real de los últimos 12 meses; solo la etiqueta puede confundir."),
        ("La distancia a la subestación no tiene dato en ninguna provincia.",
         "Es uno de los 4 indicadores del bloque de energía (<code>src/cpd/scoring.py:INDICADORES_POR_BLOQUE</code>) y un filtro "
         "crítico (si TI &gt; 20 MW). Sin dato, el bloque se calcula con los otros 3 y el filtro queda pendiente. Como zona "
         "inundable y Red Natura 2000 tampoco tienen dato, ninguna provincia sale «Viable» en ningún tipo: todas quedan "
         "«Pendiente de verificar» o «No viable»."),
        ("El docstring de <code>pue_estimado</code> escribe «+ 0.01 ×» en la fórmula.",
         "La subida por grado es un parámetro (0,003 en hiperescala e IA). El texto de debajo lo aclara, pero la línea de la fórmula "
         "se lee como si fuera fija."),
        ("El docstring de <code>latencia_rtt_ms</code> escribe 0.01 dentro de la fórmula.",
         "Es el parámetro <code>ms_rtt_por_km</code> de <code>config/settings.yaml</code>. Menor."),
        ("El VAN del mapa no tiene obra ni arranque.",
         f"Usa 20 años iguales desde el año 1. Con las fases de <code>src/cpd/fases.py</code> el VAN de colocation es negativo en todas "
         f"las provincias (A Coruña {millones(d['fases']['van'], 1)}). No es un error del código, pero es la crítica más probable en "
         "la defensa."),
        ("«Acierto» no es 100 − MAPE.",
         f"La documentación lo define bien (100 × (1 − WAPE)), pero las tablas ponen MAPE y acierto juntos y se leen como "
         f"complementarios: en la demanda, MAPE {pct(d['met_val'].loc['ets', 'mape_pct'], 2)} y acierto "
         f"{pct(d['met_val'].loc['ets', 'acierto_pct'], 2)}."),
    ]


def _diferencias(d: dict) -> str:
    items = "".join(f"<li><b>{t}</b> {x}</li>" for t, x in diferencias(d))
    return f"""
<section>
  <h2><span class="paso">5 ·</span> Lo que no cuadra entre la documentación y el código</h2>
  <p>Al recalcular cada ejemplo han salido estas diferencias. Ninguna cambia el mapa publicado, pero conviene saberlas antes de
    defenderlo.</p>
  <ol class="difs">{items}</ol>
  <div class="aviso"><b>Qué no se ha podido recalcular aquí</b>La probabilidad de terremoto de cada provincia (necesita la fracción de
    cada celda que cae en la provincia, que no se publica) y el entrenamiento de los modelos (el script lee sus previsiones guardadas,
    no los vuelve a entrenar).</div>
</section>"""


def ideas_clase(d: dict) -> list[tuple[str, str]]:
    """Cinco ideas para explicar el mapa en clase (título, texto HTML)."""
    co = d["calc"]["colocation"]
    return [
        ("El mapa es relativo.", "Mín-máx (F3) y los tercios (F9) comparan las 52 provincias entre sí: «alta» quiere decir «del tercio "
                                 "de arriba», no «seguro»."),
        ("La idoneidad mezcla técnica y mercado.",
         f"En colocation la demanda pesa 0,7 porque es lo que mejor explica dónde hay CPD hoy (ρ = "
         f"{num(d['validacion_tipos']['colocation']['spearman_idoneidad'], 3)}); en el campus de IA mandan la técnica (0,9) y la red "
         "otorgada (0,1)."),
        ("El clima entra por el PUE.", f"Más calor → más PUE → más factura → menos VAN. Entre provincias el VAN depende casi solo de la "
                                       f"temperatura (R² {num(d['reg_pub']['r2'], 3)})."),
        ("El VAN es frágil.", f"A Coruña gana {millones(co['van'], 1)} con la luz a {num(d['precio'], 2)} €/MWh, pero deja de ser rentable "
                              f"a {num(co['equilibrio'], 2)} €/MWh, y con obra y arranque sale {millones(d['fases']['van'], 1)}."),
        ("Un modelo solo se usa si gana a la regla.", "Diebold-Mariano (F29) con p < 0,05; si no, la referencia (F30). El precio de "
                                                      "mañana gana (p < 0,001); el de dentro de un año, no."),
    ]


def _resumen(d: dict) -> str:
    items = "".join(f"<li><b>{t}</b> {x}</li>" for t, x in ideas_clase(d))
    return f"""
<section>
  <h2><span class="paso">6 ·</span> Cinco ideas para explicarlo en clase</h2>
  <ol class="ideas">{items}</ol>
  <div class="caja"><b>Cómo se ha hecho este documento</b>Lo crea <code>docs/presentacion/formulas/generar.py</code>. Lee la versión
    publicada del mapa ({e(d['version'])}), el almacén DuckDB publicado en solo lectura y los resultados de
    <code>data/curated/modelos/</code>; recalcula cada ejemplo con las funciones del proyecto (<code>cpd.scoring</code>,
    <code>cpd.simulator</code>, <code>cpd.fases</code>, <code>cpd.modelos</code>) y comprueba {num(d['comprobadas'])} cifras con
    <code>assert</code>. Las fórmulas son MathML y los gráficos, SVG; no se descarga nada.</div>
</section>"""


def documento(d: dict) -> str:
    lista = fichas(d)
    d["comprobadas"] = len(COMPROBADAS)  # fichas() añade la de las referencias «Fn»
    cuerpo = _portada(d, lista) + "".join(_parte(k, lista) for k in PARTES) + _diferencias(d) + _resumen(d)
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Las fórmulas del mapa y de los modelos</title>'
            f'<style>{ESTILO}</style></head><body>{cuerpo}</body></html>')


# ---------------------------------------------------------------------------------------------------------------------
# Salida
# ---------------------------------------------------------------------------------------------------------------------

def imprimir(origen: Path, destino: Path) -> Path:
    """Imprime el HTML en PDF con Chrome o Edge sin cabecera ni pie del navegador."""
    navegador = next((n for n in NAVEGADORES if Path(n).exists()), None)
    if navegador is None:
        sys.exit("No se encuentra Chrome ni Edge: instala uno para crear el PDF.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as carpeta:
        salida = Path(carpeta) / "documento.pdf"
        subprocess.run(
            [navegador, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
             f"--user-data-dir={Path(carpeta) / 'perfil'}", f"--print-to-pdf={salida}", origen.as_uri()],
            check=True, capture_output=True, timeout=180,
        )
        if not salida.exists() or salida.stat().st_size == 0:
            raise RuntimeError("El navegador no ha creado el PDF")
        shutil.copyfile(salida, destino)
    return destino


def main() -> None:
    d = reunir()
    SALIDA_HTML.write_text(documento(d), encoding="utf-8")
    imprimir(SALIDA_HTML, SALIDA_PDF)
    print(f"{d['comprobadas']} comprobaciones superadas")
    for ruta in (SALIDA_HTML, SALIDA_PDF):
        print(f"{ruta.relative_to(RAIZ)}  {ruta.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
