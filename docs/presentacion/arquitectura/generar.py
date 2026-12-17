"""Crea «Arquitectura_scoring.pdf»: cómo puntúa el mapa, paso a paso y con las cifras del mapa publicado.

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe docs\\presentacion\\arquitectura\\generar.py

Explica la diapositiva «Arquitectura del scoring» (ahora ``diapositiva_arquitectura.html``): los cinco pasos que van de los
datos al color de cada provincia, por qué los pesos cambian con el tipo de CPD, qué modelos entran y qué decía mal la
versión original. Todas las cifras salen de ``datos.reunir()``, que las lee del código, de ``config/settings.yaml`` y de la
versión publicada del mapa, y las comprueba. Escribe ``arquitectura_scoring.html`` y lo imprime en PDF con Chrome o Edge
sin ventana (mismo método que ``capas-y-limpieza/generar.py``).
"""
from __future__ import annotations

import math
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import date
from pathlib import Path
from typing import Any

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA))

import datos  # noqa: E402
from datos import e, num, pct  # noqa: E402
from resumen import orden_bloques  # noqa: E402

SALIDA_HTML = CARPETA / "arquitectura_scoring.html"
SALIDA_PDF = CARPETA / "Arquitectura_scoring.pdf"
NAVEGADORES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)
MESES_LARGOS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                "noviembre", "diciembre")
# Paleta categórica clara (validate_palette.js --mode light: todo PASS). Azul = técnica y energía; naranja = cerca de la
# gente (demanda, conectividad); ámbar = mercado y talento; verde azulado = red ya otorgada.
AZUL, NARANJA, VERDE, AMBAR = "#257de0", "#e0661c", "#00876c", "#b07800"
GRIS, OSCURO = "#c3c8cf", "#22262b"
CLASE = {"alta": "#40b97a", "media": "#dcbc55", "baja": "#e47b2f", "no_rentable": "#b8383f"}
NOMBRE_CLASE = {"alta": "alta", "media": "media", "baja": "baja", "no_rentable": "descartada"}
USO_CORTO = {"decision": "cambia la clase", "contexto": "solo en la ficha", "operar": "operar el CPD",
             "comparar": "solo comparar"}
REFERENCIAS = {
    "estacional": "el año anterior", "estacional (temperatura)": "el año anterior",
    "precio_hoy": "el precio de hoy", "media_28d": "media de 28 días",
    "densidad_30km": "sismos en 30 km", "poisson_poblacion": "Poisson con población",
}

ESTILO = """
@page { size: A4; margin: 15mm 16mm 16mm;
  @bottom-left { content: "Proyecto 3 · Cómo puntúa el mapa"; font: 8pt "Segoe UI", Arial; color: #6b7078; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 8pt "Segoe UI", Arial; color: #6b7078; } }
* { box-sizing: border-box; }
body { margin: 0; font: 9.6pt/1.5 "Segoe UI", Arial, sans-serif; color: #191919; }
section { break-before: page; }
section.portada { break-before: auto; }
section.seguida { break-before: auto; margin-top: 8mm; }
h1 { font-size: 38pt; line-height: 1.02; margin: 0 0 3mm; letter-spacing: -0.6pt; }
h2 { font-size: 17pt; line-height: 1.2; margin: 0 0 2.5mm; }
h2 .paso { color: #257de0; }
h3 { font-size: 11.5pt; margin: 5mm 0 1.6mm; break-after: avoid; }
p, ul, ol { margin: 0 0 2.4mm; orphans: 3; widows: 3; }
ul, ol { padding-left: 5mm; } li { margin-bottom: 1mm; }
strong, b { font-weight: 600; }
code { font: 8.6pt Consolas, "Cascadia Mono", monospace; background: #f1f3f6; border-radius: 3px; padding: 0 1mm; }
.antetitulo { font-size: 9pt; letter-spacing: 0.4pt; text-transform: uppercase; color: #666; margin: 12mm 0 4mm; }
.sub { font-size: 12.5pt; line-height: 1.42; color: #3d4148; max-width: 165mm; margin-bottom: 6mm; }
.respuesta { border: 1.5px solid #257de0; background: #f2f7fd; border-radius: 8px; padding: 4mm 5mm; margin: 0 0 5mm; }
.respuesta .q { display: block; font-size: 12pt; color: #1d63b8; font-weight: 700; margin-bottom: 1.2mm; }
.fichas { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 0 0 5mm; }
.ficha { border: 1px solid #dde1e6; border-radius: 6px; padding: 3mm 3.5mm; break-inside: avoid; }
.ficha .grande { font-size: 21pt; font-weight: 700; line-height: 1.05; color: #1d63b8; }
.ficha .texto { font-size: 8.6pt; color: #3d4148; margin-top: 1mm; line-height: 1.35; }
.indice { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin-top: 4mm; }
.indice div { border-top: 2px solid #22262b; padding-top: 1.5mm; font-size: 8.6pt; line-height: 1.35; }
.indice b { display: block; font-size: 9.6pt; }
.etiqueta { font-size: 8pt; letter-spacing: 0.4pt; text-transform: uppercase; color: #6b7078; margin: 3mm 0 1mm; }
.caja { border: 1px solid #dde1e6; background: #f7f8fa; border-radius: 6px; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.aviso { border: 1px solid #ebc79b; background: #fdf5ea; border-radius: 6px; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.caja > b:first-child, .aviso > b:first-child { display: block; margin-bottom: 1mm; }
.aviso ul, .caja ul { margin-bottom: 0; }
.formula { font: 10.4pt/1.5 Consolas, "Cascadia Mono", monospace; background: #f4f7fb; border-left: 3px solid #257de0;
  border-radius: 0 5px 5px 0; padding: 2.4mm 4mm; margin: 2mm 0 3mm; break-inside: avoid; }
.formula .donde { display: block; font: 8.6pt/1.45 "Segoe UI", Arial, sans-serif; color: #555b63; margin-top: 1.2mm; }
.formula .donde code { font-size: 8pt; }
.pasos { counter-reset: paso; list-style: none; padding-left: 0; }
.pasos li { counter-increment: paso; position: relative; padding-left: 7.5mm; margin-bottom: 1.6mm; }
.pasos li::before { content: counter(paso); position: absolute; left: 0; top: 0.2mm; width: 5mm; height: 5mm; border-radius: 50%;
  background: #22262b; color: #fff; font-size: 7.6pt; font-weight: 700; text-align: center; line-height: 5mm; }
table { border-collapse: collapse; width: 100%; margin: 1.5mm 0 4mm; font-size: 8.7pt; line-height: 1.35; }
th, td { text-align: left; vertical-align: top; padding: 1.2mm 2mm; border-bottom: 1px solid #e3e6ea; }
th { background: #f1f3f6; font-weight: 600; } tr { break-inside: avoid; } thead { display: table-header-group; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
td.c, th.c { text-align: center; }
tr.destacada td { background: #eef4fc; font-weight: 600; }
tr.total td { border-top: 1.5px solid #9aa1aa; font-weight: 700; }
table.compacta td { padding-top: 0.75mm; padding-bottom: 0.75mm; }
td.calor { text-align: center; font-variant-numeric: tabular-nums; font-weight: 600; border-bottom: 2px solid #fff; }
td.barra-celda { width: 42mm; white-space: nowrap; }
.barra { height: 3mm; background: #257de0; border-radius: 0 2px 2px 0; display: inline-block; vertical-align: middle; }
.sin-dato { color: #9aa1aa; text-decoration: line-through; }
.marca { font-size: 7.6pt; border-radius: 2px; padding: 0 1.2mm; color: #fff; white-space: nowrap; background: #9aa1aa; }
.marca.modelo { background: #257de0; } .marca.formula { background: #5f6b78; }
.chip { white-space: nowrap; }
.chip::before { content: ""; display: inline-block; width: 2.4mm; height: 2.4mm; border-radius: 50%; background: var(--c);
  margin-right: 1.2mm; vertical-align: -0.2mm; }
.si { color: #0b7a1c; font-weight: 600; } .no { color: #b8383f; font-weight: 600; }
figure { margin: 2mm 0 4mm; break-inside: avoid; }
figure svg.grafico { width: 100%; height: auto; display: block; }
svg.grafico text { font-family: "Segoe UI", Arial, sans-serif; }
figcaption { font-size: 8.4pt; color: #555b63; margin-top: 1mm; line-height: 1.4; }
figcaption b { color: #22262b; }
.leyenda { display: flex; flex-wrap: wrap; gap: 1.5mm 5mm; font-size: 8.2pt; margin: 1mm 0 0; color: #2f3338; }
.leyenda span::before { content: ""; display: inline-block; width: 3mm; height: 3mm; border-radius: 1px; margin-right: 1.4mm;
  vertical-align: -0.4mm; background: var(--c); }
.nota { font-size: 8.2pt; color: #555b63; }
.dos { display: grid; grid-template-columns: 1fr 1fr; gap: 6mm; }
.ideas { counter-reset: idea; list-style: none; padding: 0; }
.ideas li { counter-increment: idea; border-left: 3px solid #257de0; background: #f5f8fc; padding: 2mm 3mm 2mm 10mm;
  border-radius: 0 5px 5px 0; margin-bottom: 2mm; position: relative; break-inside: avoid; }
.ideas li::before { content: counter(idea); position: absolute; left: 3mm; top: 2mm; font-weight: 700; color: #1d63b8; }
.ideas li b:first-child { display: block; }
"""


# ---------------------------------------------------------------------------------------------------------------------
# Ayudas
# ---------------------------------------------------------------------------------------------------------------------

def svg(ancho: float, alto: float, cuerpo: str, titulo: str) -> str:
    """SVG que ocupa todo el ancho de la figura."""
    return (f'<svg class="grafico" viewBox="0 0 {ancho:.0f} {alto:.0f}" role="img" aria-label="{e(titulo)}">'
            f'<title>{e(titulo)}</title>{cuerpo}</svg>')


def t(x: float, y: float, texto: str, tam: float = 13, color: str = "#2f3338", ancla: str = "start", peso: int = 400) -> str:
    """Texto de un SVG centrado en vertical en y."""
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-size="{tam}" fill="{color}" text-anchor="{ancla}" font-weight="{peso}" '
            f'dominant-baseline="central">{e(texto)}</text>')


def figura(contenido: str, pie: str) -> str:
    return f"<figure>{contenido}<figcaption>{pie}</figcaption></figure>"


def chip(clase: str) -> str:
    return f'<span class="chip" style="--c:{CLASE[clase]}">{NOMBRE_CLASE[clase]}</span>'


def fecha_hoy() -> str:
    hoy = date.today()
    return f"{hoy.day} de {MESES_LARGOS[hoy.month - 1]} de {hoy.year}"


def mes_largo(texto: str) -> str:
    """«2026-10» → «octubre de 2026»."""
    anio, mes = texto.split("-")
    return f"{MESES_LARGOS[int(mes) - 1]} de {anio}"


def _separar(posiciones: list[float], hueco: float, tope: float | None = None) -> list[float]:
    """Mueve etiquetas en vertical lo justo para que no se pisen, sin pasar de ``tope`` por abajo."""
    orden = sorted(range(len(posiciones)), key=lambda i: posiciones[i])
    salida = list(posiciones)
    for a, b in zip(orden, orden[1:]):
        if salida[b] - salida[a] < hueco:
            salida[b] = salida[a] + hueco
    if tope is not None and salida[orden[-1]] > tope:
        salida[orden[-1]] = tope
        for a, b in zip(reversed(orden[:-1]), reversed(orden[1:])):
            salida[a] = min(salida[a], salida[b] - hueco)
    return salida


def _tipo(d: dict[str, Any], tid: str) -> dict[str, Any]:
    return next(x for x in d["tipos"] if x["id"] == tid)


# ---------------------------------------------------------------------------------------------------------------------
# Gráficos
# ---------------------------------------------------------------------------------------------------------------------

def embudo(d: dict[str, Any]) -> str:
    """Los cinco pasos, con A Coruña (campus de IA) recorriéndolos."""
    ej = d["ejemplos"]["ia"]
    ia = _tipo(d, "ia")
    puesto = 1 if ia["primera_web"] == "A Coruña" else None
    pasos = [
        ("Filtros", ["aparta lo imposible:", "red, latencia, agua"], "sigue", "A Coruña no se descarta"),
        ("8 bloques", ["cada indicador de 0 a 100;", "el bloque, su media"], num(ej["sub"]["conectividad"], 1),
         "su nota de conectividad"),
        ("Técnica", ["suma de bloque × peso;", "pesos según el tipo"], num(ej["tecnica"], 1), "viabilidad técnica"),
        ("Idoneidad", ["técnica + demanda", "o red ya otorgada"], num(ej["idoneidad"], 1), "idoneidad"),
        ("Clase", ["tercios por idoneidad;", "VAN ≤ 0: descartada"], NOMBRE_CLASE[ej["clase"]],
         f"{puesto}.ª en la web" if puesto else "clase"),
    ]
    ancho_caja, hueco, alto = 158, 27, 170
    cuerpo = []
    for i, (titulo, lineas, cifra, etiqueta) in enumerate(pasos):
        x = i * (ancho_caja + hueco)
        final = i == len(pasos) - 1
        cuerpo.append(f'<rect x="{x}" y="2" width="{ancho_caja}" height="{alto - 4}" rx="8" fill="{"#eef4fc" if final else "#f6f8fb"}" '
                      f'stroke="{AZUL if final else "#dde1e6"}" stroke-width="{1.6 if final else 1}"/>')
        cuerpo.append(f'<circle cx="{x + 20}" cy="24" r="10" fill="{AZUL if final else OSCURO}"/>')
        cuerpo.append(t(x + 20, 24.5, str(i + 1), 11.5, "#fff", "middle", 700))
        cuerpo.append(t(x + 38, 24, titulo, 15, "#191919", "start", 700))
        for k, linea in enumerate(lineas):
            cuerpo.append(t(x + 12, 54 + k * 17, linea, 12, "#3d4148"))
        cuerpo.append(f'<line x1="{x + 12}" x2="{x + ancho_caja - 12}" y1="96" y2="96" stroke="#dde1e6"/>')
        color = CLASE.get(ej["clase"], AZUL) if final else "#1d63b8"
        cuerpo.append(t(x + 12, 121, cifra, 22, color, "start", 700))
        cuerpo.append(t(x + 12, 147, etiqueta, 11, "#555b63"))
        if not final:
            xa = x + ancho_caja + hueco / 2
            cuerpo.append(f'<path d="M{xa - 5} {alto / 2 - 8} l8 8 -8 8" fill="none" stroke="#9aa1aa" stroke-width="2" '
                          'stroke-linecap="round" stroke-linejoin="round"/>')
    total = len(pasos) * ancho_caja + (len(pasos) - 1) * hueco
    return svg(total, alto, cuerpo="".join(cuerpo), titulo="Los cinco pasos del mapa, con A Coruña en el campus de IA")


def normalizacion(d: dict[str, Any]) -> str:
    """Dos reglas de 0 a 100: dónde cae A Coruña entre la mejor y la peor provincia en cada latencia."""
    nombres = {"latencia_rtt_ms": ("Latencia al punto de intercambio", "menos es mejor"),
               "latencia_hubs_rtt_ms": ("Latencia a Madrid y Barcelona", "menos es mejor")}
    x0, x1, alto = 270, 870, 210
    cuerpo = []
    for k, ind in enumerate(d["conectividad"]):
        y = 58 + k * 100
        nom, sentido = nombres[ind["columna"]]
        cuerpo.append(t(0, y - 9, nom, 13.5, "#191919", "start", 600))
        cuerpo.append(t(0, y + 10, sentido, 12, "#555b63"))
        cuerpo.append(f'<line x1="{x0}" x2="{x1}" y1="{y}" y2="{y}" stroke="#9aa1aa" stroke-width="2"/>')
        x = x0 + (x1 - x0) * (ind["valor"] - ind["min"]) / (ind["max"] - ind["min"])
        for xx, valor, prov, nota in ((x0, ind["min"], ind["min_de"], 100), (x1, ind["max"], ind["max_de"], 0)):
            ancla = "start" if xx == x0 else "end"
            cuerpo.append(f'<line x1="{xx}" x2="{xx}" y1="{y - 7}" y2="{y + 7}" stroke="#5f6b78" stroke-width="2"/>')
            cuerpo.append(t(xx, y + 22, f"{num(valor, 1)} ms · {prov.split('/')[0]}", 11.5, "#3d4148", ancla))
            cuerpo.append(t(xx, y - 19, f"nota {nota}", 11.5, "#555b63", ancla, 600))
        cuerpo.append(f'<circle cx="{x:.1f}" cy="{y}" r="7" fill="{NARANJA}" stroke="#fff" stroke-width="2"/>')
        cuerpo.append(t(x, y - 19, f"A Coruña: {num(ind['valor'], 2)} ms → nota {num(ind['nota'], 1)}", 12.5, "#191919",
                        "middle", 700))
    return svg(x1 + 10, alto, "".join(cuerpo), "Normalización de las dos latencias de A Coruña")


def pendiente(d: dict[str, Any]) -> str:
    """Peso de cada bloque de edge a campus de IA; energía, conectividad y mercado resaltados."""
    tipos = d["tipos"]
    resaltar = {"energia": AZUL, "conectividad": NARANJA, "mercado_talento": AMBAR}
    ancho, alto, izq, der, arriba, abajo = 500, 300, 42, 168, 12, 44
    xs = [izq + i * (ancho - izq - der) / (len(tipos) - 1) for i in range(len(tipos))]
    tope = 45.0
    y = lambda v: arriba + (alto - arriba - abajo) * (1 - v / tope)  # noqa: E731
    cuerpo = []
    for v in (0, 10, 20, 30, 40):
        cuerpo.append(f'<line x1="{izq}" x2="{xs[-1]}" y1="{y(v):.1f}" y2="{y(v):.1f}" stroke="{"#9aa1aa" if v == 0 else "#eceef1"}"/>')
        cuerpo.append(t(izq - 10, y(v), f"{v} %", 11, "#6b7078", "end"))
    nombres = {b["id"]: b["nombre"] for b in d["bloques"]}
    for bid in [b for b in nombres if b not in resaltar] + list(resaltar):
        vals = [tp["pesos"][bid] * 100 for tp in tipos]
        puntos = " ".join(f"{x:.1f},{y(v):.1f}" for x, v in zip(xs, vals))
        color, grosor = resaltar.get(bid, GRIS), (2.6 if bid in resaltar else 1.4)
        cuerpo.append(f'<polyline points="{puntos}" fill="none" stroke="{color}" stroke-width="{grosor}" stroke-linejoin="round"/>')
        if bid in resaltar:
            cuerpo += [f'<circle cx="{x:.1f}" cy="{y(v):.1f}" r="4.5" fill="{color}" stroke="#fff" stroke-width="1.5"/>'
                       for x, v in zip(xs, vals)]
    # Etiqueta a la derecha de todos los bloques (los grises, más claros), sin pisarse.
    ids = list(nombres)
    ys = _separar([y(tipos[-1]["pesos"][b] * 100) for b in ids], 15, tope=y(0))
    for b, yy in zip(ids, ys):
        destacado = b in resaltar
        cuerpo.append(t(xs[-1] + 12, yy, f"{num(tipos[-1]['pesos'][b] * 100)} % {nombres[b].lower()}", 11.5,
                        "#191919" if destacado else "#8a9099", "start", 600 if destacado else 400))
    for x, tp in zip(xs, tipos):
        cuerpo.append(t(x, alto - abajo + 18, tp["nombre"], 12, "#2f3338", "middle", 600))
        cuerpo.append(t(x, alto - abajo + 34, f"{num(tp['potencia_mw'])} MW", 11, "#6b7078", "middle"))
    return svg(ancho, alto, "".join(cuerpo), "Peso de cada bloque de edge a campus de IA")


def escala_demanda(d: dict[str, Any]) -> str:
    """Eje logarítmico de población con la nota de demanda de cuatro provincias."""
    dem = d["demanda"]
    puntos = [(dem["menor"][0], dem["menor"][1], 0.0), (dem["comparada"][0], dem["comparada"][1], dem["comparada"][2]),
              (dem["ejemplo"][0], dem["ejemplo"][1], dem["ejemplo"][2]), (dem["mayor"][0], dem["mayor"][1], 100.0)]
    x0, x1, alto = 30, 870, 132
    lmin, lmax = math.log10(50_000), math.log10(10_000_000)
    x = lambda p: x0 + (x1 - x0) * (math.log10(p) - lmin) / (lmax - lmin)  # noqa: E731
    yeje = 78
    cuerpo = [f'<line x1="{x0}" x2="{x1}" y1="{yeje}" y2="{yeje}" stroke="#9aa1aa" stroke-width="1.5"/>']
    for p, texto in ((100_000, "100.000"), (1_000_000, "1 millón"), (10_000_000, "10 millones")):
        cuerpo.append(f'<line x1="{x(p):.1f}" x2="{x(p):.1f}" y1="{yeje - 5}" y2="{yeje + 5}" stroke="#9aa1aa"/>')
        cuerpo.append(t(x(p), yeje + 18, texto, 11, "#6b7078", "end" if p == 10_000_000 else "middle"))
    cuerpo.append(t(x0, yeje + 40, "habitantes (escala logarítmica: cada marca es ×10)", 11, "#6b7078"))
    for k, (nom, pob, nota) in enumerate(puntos):
        color = NARANJA if nom == "A Coruña" else OSCURO
        cuerpo.append(f'<circle cx="{x(pob):.1f}" cy="{yeje}" r="6.5" fill="{color}" stroke="#fff" stroke-width="2"/>')
        ancla = "start" if k == 0 else "end" if k == len(puntos) - 1 else "middle"
        cuerpo.append(t(x(pob), yeje - 38, nom.split("/")[0], 12.5, "#191919", ancla, 700))
        cuerpo.append(t(x(pob), yeje - 21, f"{num(pob)} hab. · nota {num(nota, 1)}", 11.5, "#3d4148", ancla))
    return svg(x1 + 10, alto, "".join(cuerpo), "Nota de demanda según la población, en escala logarítmica")


def barras_idoneidad(d: dict[str, Any]) -> str:
    """Barras 100 %: demanda, red otorgada y técnica en la idoneidad de cada tipo."""
    etiqueta, alto_barra, paso = 150, 30, 42
    ancho = 880
    largo = ancho - etiqueta
    cuerpo = []
    for k, tp in enumerate(d["tipos"]):
        y0 = 4 + k * paso
        cuerpo.append(t(0, y0 + alto_barra / 2, f"{tp['nombre']} · {num(tp['potencia_mw'])} MW", 12.5, "#191919", "start", 600))
        x = etiqueta
        partes = [("demanda", tp["peso_demanda"], NARANJA), ("red otorgada", tp["peso_red"], VERDE),
                  ("viabilidad técnica", tp["peso_tecnica"], AZUL)]
        partes = [p for p in partes if p[1] > 0]
        for i, (nombre, w, color) in enumerate(partes):
            ancho_parte = largo * w - (2 if i < len(partes) - 1 else 0)
            cuerpo.append(f'<rect x="{x:.1f}" y="{y0}" width="{ancho_parte:.1f}" height="{alto_barra}" rx="3" fill="{color}"/>')
            if ancho_parte > 150:
                cuerpo.append(t(x + 10, y0 + alto_barra / 2, f"{pct(w * 100)} {nombre}", 12, "#fff", "start", 700))
            else:
                cuerpo.append(t(x + ancho_parte / 2, y0 + alto_barra / 2, pct(w * 100), 11.5, "#fff", "middle", 700))
            x += largo * w
    return svg(ancho, 4 + paso * len(d["tipos"]), "".join(cuerpo), "Reparto de la idoneidad por tipo de CPD")


def ranking(d: dict[str, Any]) -> str:
    """Puntos: provincias con más idoneidad que A Coruña en el campus de IA y la clase que les queda."""
    ej = d["ejemplos"]["ia"]
    filas = d["por_delante"] + [{"provincia": "A Coruña", "idoneidad": ej["idoneidad"], "clase": ej["clase"], "motivo": ""}]
    ancho, nombre, motivo, paso = 880, 130, 200, 23
    x0, x1 = nombre + 10, ancho - motivo - 20
    lo = 5 * int(min(f["idoneidad"] for f in filas) // 5)
    hi = 5 * int(max(f["idoneidad"] for f in filas) // 5 + 1)
    x = lambda v: x0 + (x1 - x0) * (v - lo) / (hi - lo)  # noqa: E731
    fondo = paso * len(filas) + 4
    cuerpo = []
    for v in range(lo, hi + 1, 5):
        cuerpo.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="0" y2="{fondo}" stroke="#eceef1"/>')
        cuerpo.append(t(x(v), fondo + 12, num(v), 11, "#6b7078", "middle"))
    cuerpo.append(t((x0 + x1) / 2, fondo + 30, "idoneidad (0-100)", 11, "#6b7078", "middle"))
    for k, f in enumerate(filas):
        yc = 4 + paso * k + paso / 2
        es_ej = f["provincia"] == "A Coruña"
        if es_ej:
            cuerpo.append(f'<rect x="0" y="{yc - paso / 2 + 1:.1f}" width="{ancho}" height="{paso - 2}" rx="3" fill="#eef4fc"/>')
        cuerpo.append(t(6, yc, f["provincia"], 12.5, "#191919", "start", 700 if es_ej else 400))
        cuerpo.append(f'<line x1="{x0}" x2="{x(f["idoneidad"]):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="#dde1e6" stroke-width="2"/>')
        cuerpo.append(f'<circle cx="{x(f["idoneidad"]):.1f}" cy="{yc:.1f}" r="6" fill="{CLASE[f["clase"]]}" stroke="#fff" stroke-width="1.5"/>')
        cuerpo.append(t(x(f["idoneidad"]) + 11, yc, num(f["idoneidad"], 1), 11.5, "#3d4148"))
        causa = {"red": "sin red suficiente", "obra": "sin obreros para la obra"}.get(f["motivo"], "")
        texto = NOMBRE_CLASE[f["clase"]] + (f": {causa}" if causa else "")
        cuerpo.append(f'<circle cx="{ancho - motivo + 6}" cy="{yc:.1f}" r="4.5" fill="{CLASE[f["clase"]]}"/>')
        cuerpo.append(t(ancho - motivo + 16, yc, texto, 12, "#191919", "start", 700 if es_ej else 400))
    return svg(ancho, fondo + 40, "".join(cuerpo), "Provincias con más idoneidad que A Coruña en el campus de IA")


# ---------------------------------------------------------------------------------------------------------------------
# Tablas
# ---------------------------------------------------------------------------------------------------------------------

def tabla_pesos(d: dict[str, Any]) -> str:
    """Mapa de calor de pesos: bloques en filas, tipos en columnas, y de dónde sale cada bloque."""
    tipos = d["tipos"]
    maximo = max(w for tp in tipos for w in tp["pesos"].values())
    cab = "".join(f'<th class="c" style="white-space:nowrap">{e(tp["nombre"])}<br><span class="nota">{num(tp["potencia_mw"])} MW</span></th>'
                  for tp in tipos)
    filas = []
    for b in orden_bloques(d):
        celdas = []
        for tp in tipos:
            w = tp["pesos"][b["id"]]
            a = 0.08 + 0.8 * w / maximo
            color = "#fff" if a >= 0.5 else "#191919"
            celdas.append(f'<td class="calor" style="background:rgba(37,125,224,{a:.2f});color:{color}">{num(w * 100)} %</td>')
        if "renovable" in b["modelos"]:
            sale = '<span class="marca modelo">modelos</span> renovable ÷ demanda'
        elif "operacion" in b["modelos"]:
            sale = '<span class="marca formula">fórmulas</span> PUE con la temperatura real'
        else:
            sale = "datos medidos"
        filas.append(f'<tr><td><b>{e(b["nombre"])}</b></td>{"".join(celdas)}<td>{sale}</td></tr>')
    return (f'<table class="compacta"><thead><tr><th>Bloque</th>{cab}<th>De dónde sale</th></tr></thead>'
            f'<tbody>{"".join(filas)}</tbody></table>')


def tabla_bloques(d: dict[str, Any]) -> str:
    """Los 8 bloques con sus indicadores, el sentido y si hay dato por provincia."""
    filas = []
    for b in d["bloques"]:
        ind = []
        for i in b["indicadores"]:
            flecha = "↑" if i["mejor"] == "mayor" else "↓"
            texto = f"{flecha} {e(i['nombre'])}"
            if i["modelo"] == "renovable":
                texto += ' <span class="marca modelo">modelo</span>'
            elif i["modelo"] == "operacion":
                texto += ' <span class="marca formula">fórmula</span>'
            ind.append(texto if i["con_datos"] else f'<span class="sin-dato">{texto}</span>')
        mejor_prov, mejor_nota = d["mejor_bloque"][b["id"]]
        con = sum(i["con_datos"] for i in b["indicadores"])
        filas.append(f'<tr><td><b>{e(b["nombre"])}</b><br><span class="nota">{con} de {len(b["indicadores"])} con dato</span></td>'
                     f'<td>{"<br>".join(ind)}</td><td class="n">{num(mejor_nota, 1)}<br><span class="nota">{e(mejor_prov.split("/")[0])}</span></td></tr>')
    return ('<table><thead><tr><th style="width:34mm">Bloque</th><th>Indicadores (↑ más es mejor · ↓ menos es mejor · '
            'tachado: sin dato por provincia)</th><th class="n" style="width:27mm">Mejor nota del bloque</th></tr></thead>'
            f'<tbody>{"".join(filas)}</tbody></table>')


def tabla_filtros(d: dict[str, Any]) -> str:
    """Las reglas de cpd.scoring.aplicar_filtros_detallados con los umbrales de settings.yaml."""
    um, lat = d["umbrales"], d["latencias"]
    sin, con = '<span class="no">no</span>', '<span class="si">sí</span>'
    latencias = " · ".join(f"{_tipo(d, tid)['nombre']} {num(v)} ms" for tid, v in lat.items())
    filas = [
        ("Zona inundable", "la parcela está en zona inundable", "No viable", "M5", sin),
        ("Red Natura 2000", "la parcela está dentro", "No viable", "M4", sin),
        ("Subestación lejos", f"a más de {num(um['dist_subestacion_max_km'])} km, solo si el CPD pasa de "
                              f"{num(um['umbral_potencia_subestacion_mw'])} MW", "No viable", "M1", sin),
        ("Capacidad de acceso a la red", "menor que la potencia total del CPD; si la red ya otorgada en la zona la cubre, "
                                         "pasa a condición", "No viable", "M1", con),
        ("Latencia", f"mayor que el máximo del tipo: {latencias}", "No viable", "M3", con),
        ("Estrés hídrico", f"≥ {num(um['estres_hidrico_alto'], 1)} con refrigeración evaporativa o adiabática "
                           "(con aire o inmersión, solo condición)", "No viable", "M6", con),
        ("Sismicidad", f"aceleración ≥ {num(um['peligrosidad_sismica_condicionado_g'], 2)} g", "Condición", "M5", con),
        ("Calor extremo", f"temperatura máxima histórica ≥ {num(um['temperatura_max_hist_condicionado_c'])} °C", "Condición",
         "M6", con),
        ("Poco suelo industrial", f"menos de {num(um['suelo_industrial_min_ha'])} ha disponibles", "Condición", "M4", sin),
    ]
    cuerpo = "".join(f'<tr><td><b>{a}</b></td><td>{b}</td><td>{c}</td><td class="c">{m}</td><td class="c">{x}</td></tr>'
                     for a, b, c, m, x in filas)
    return ('<table><thead><tr><th style="width:38mm">Filtro</th><th>Se activa si…</th><th style="width:20mm">Resultado</th>'
            '<th class="c" style="width:12mm">Req.</th><th class="c" style="width:22mm">¿Dato por provincia?</th></tr></thead>'
            f'<tbody>{cuerpo}</tbody></table>')


def _tipo_motivo(texto: str) -> str:
    for clave, nombre in (("Latencia", "latencia"), ("Capacidad de acceso", "red"), ("Estrés hídrico", "agua"),
                          ("subestación", "subestación")):
        if clave in texto:
            return nombre
    return "otro"


def tabla_descartes(d: dict[str, Any]) -> str:
    filas = []
    for tp in d["tipos"]:
        motivos = Counter(_tipo_motivo(x["motivo"]) for x in tp["descartadas"])
        por = ", ".join(f"{n} por {m}" for m, n in motivos.most_common()) or "—"
        ejemplos = ", ".join(x["provincia"].split("/")[0] for x in tp["descartadas"][:4])
        ejemplos += "…" if len(tp["descartadas"]) > 4 else ""
        filas.append(f'<tr><td><b>{e(tp["nombre"])}</b> · {num(tp["potencia_mw"])} MW</td><td class="n">{num(tp["latencia_ms"])} ms</td>'
                     f'<td class="n">{len(tp["descartadas"])}</td><td>{e(por)}</td><td>{e(ejemplos)}</td></tr>')
    return ('<table><thead><tr><th>Tipo de CPD</th><th class="n">Latencia máx.</th><th class="n">No viables</th>'
            f'<th>Por qué</th><th>Cuáles</th></tr></thead><tbody>{"".join(filas)}</tbody></table>')


def tabla_aportes(d: dict[str, Any], tid: str) -> str:
    """Viabilidad técnica de A Coruña: nota de cada bloque × su peso."""
    tp, ej = _tipo(d, tid), d["ejemplos"][tid]
    nombres = {b["id"]: b["nombre"] for b in d["bloques"]}
    filas = []
    for b in sorted(ej["aportes"], key=lambda k: -ej["aportes"][k]):
        filas.append(f'<tr><td>{e(nombres[b])}</td><td class="n">{num(ej["sub"][b], 1)}</td><td class="n">× {pct(tp["pesos"][b] * 100)}</td>'
                     f'<td class="n">= {num(ej["aportes"][b], 1)}</td><td class="barra-celda"><span class="barra" '
                     f'style="width:{ej["aportes"][b] / 30 * 40:.1f}mm"></span></td></tr>')
    total = sum(ej["aportes"].values())
    filas.append(f'<tr class="total"><td>Viabilidad técnica</td><td></td><td class="n">100 %</td><td class="n">= {num(total, 1)}</td>'
                 f'<td class="nota">publicada: {num(ej["tecnica"], 1)}</td></tr>')
    return ('<table class="compacta"><thead><tr><th>Bloque</th><th class="n">Nota (0-100)</th><th class="n">Peso</th><th class="n">Aporta</th>'
            f'<th></th></tr></thead><tbody>{"".join(filas)}</tbody></table>')


def tabla_clases(d: dict[str, Any]) -> str:
    filas = []
    for tp in d["tipos"]:
        c = tp["clases"]
        filas.append(f'<tr><td><b>{e(tp["nombre"])}</b></td>'
                     + "".join(f'<td class="n">{c.get(k, 0)}</td>' for k in ("alta", "media", "baja", "no_rentable"))
                     + f'<td class="n">{tp["topados_red"]}</td><td class="n">{tp["topados_obra"]}</td>'
                       f'<td>{e(tp["primera_web"].split("/")[0])}</td><td class="n">{tp["puesto_web_ejemplo"]}.º</td></tr>')
    cab = "".join(f'<th class="n">{chip(k)}</th>' for k in ("alta", "media", "baja", "no_rentable"))
    return (f'<table><thead><tr><th>Tipo</th>{cab}<th class="n">Bajan por red</th><th class="n">Bajan por obra</th>'
            f'<th>1.ª en la web</th><th class="n">A Coruña</th></tr></thead><tbody>{"".join(filas)}</tbody></table>'
            '<p class="nota">«Bajan por red / por obra»: provincias que por idoneidad estarían en el primer o el segundo tercio y '
            'quedan en «baja». La web ordena por clase y, dentro de cada clase, por VAN.</p>')


def tabla_modelos(d: dict[str, Any]) -> str:
    orden = {"decision": 0, "contexto": 1, "operar": 2, "comparar": 3}
    filas = []
    for m in sorted(d["modelos"], key=lambda x: orden[x["uso"]]):
        p = "< 0,001" if m["p"] < 0.001 else num(m["p"], 3)
        sig = '<span class="si">sí</span>' if m["significativo"] else '<span class="no">no</span>'
        usa = "referencia" if m["usa_referencia"] else "modelo"
        clase = ' class="destacada"' if m["uso"] == "decision" else ""
        filas.append(f'<tr{clase}><td>{e(m["nombre"])}</td><td>{USO_CORTO[m["uso"]]}</td>'
                     f'<td>{e(REFERENCIAS.get(m["referencia"], m["referencia"]))}</td><td class="n">{p}</td>'
                     f'<td class="n">{num(m["mejora"], 1)} %</td><td class="c">{sig}</td><td>{usa}</td></tr>')
    return ('<table><thead><tr><th style="width:52mm">Modelo</th><th style="width:26mm">Para qué sirve</th><th>Se compara con (sin entrenar)</th><th class="n">p</th>'
            '<th class="n">Mejora</th><th class="c">¿Gana?</th><th>Se usa</th></tr></thead>'
            f'<tbody>{"".join(filas)}</tbody></table>')


def tabla_ablacion(d: dict[str, Any]) -> str:
    col, ia = _tipo(d, "colocation"), _tipo(d, "ia")
    pruebas = [("cobertura_renovable", "Sin la cobertura renovable prevista (2 modelos)"),
               ("cobertura_renovable_real", "Cobertura renovable real en vez de la prevista"),
               ("pue_clima", "Mismo PUE en todas las provincias (sin el clima)"),
               ("demanda_clientes", "Sin la demanda (población)"),
               ("red_otorgada", "Sin la red ya otorgada")]
    filas = []
    for fid, nombre in pruebas:
        celdas = []
        for tp in (col, ia):
            f = tp["importancia"].get(fid)
            if f is None:
                celdas.append('<td class="n">—</td>')
            else:
                cambios = ", ".join(x["provincia"].split("/")[0] for x in f["cambios"][:2]) + ("…" if len(f["cambios"]) > 2 else "")
                celdas.append(f'<td class="n">{f["cambian_clase"]}</td><td class="nota">{e(cambios)}</td>')
        filas.append(f'<tr><td>{e(nombre)}</td>{"".join(c if c.count("<td") == 2 else c + "<td></td>" for c in celdas)}</tr>')
    return ('<table><thead><tr><th>Si se quita o se cambia…</th><th class="n">Colocation</th><th>ejemplos</th>'
            f'<th class="n">Campus IA</th><th>ejemplos</th></tr></thead><tbody>{"".join(filas)}</tbody></table>'
            '<p class="nota">Provincias (de 52) que cambian de clase. «—»: ese tipo no usa esa pieza.</p>')


# ---------------------------------------------------------------------------------------------------------------------
# Secciones
# ---------------------------------------------------------------------------------------------------------------------

def _portada(d: dict[str, Any]) -> str:
    ia, col = _tipo(d, "ia"), _tipo(d, "colocation")
    descartes = [len(tp["descartadas"]) for tp in d["tipos"]]
    deciden = sum(m["uso"] == "decision" for m in d["modelos"])
    return f"""
<section class="portada">
  <div class="antetitulo">Proyecto 3 · Mapa de viabilidad de CPD · {e(fecha_hoy())}</div>
  <h1>Cómo puntúa el mapa</h1>
  <p class="sub">Explicación de la diapositiva «Arquitectura del scoring»: los cinco pasos que llevan de los datos al color
    de cada provincia, por qué los pesos cambian con el tipo de CPD y qué modelos entran. Cada cifra se ha leído del código,
    de <code>config/settings.yaml</code> y de la versión publicada del mapa ({e(mes_largo(d['mes']))}).</p>
  <div class="respuesta">
    <span class="q">En una frase</span>
    El mapa <b>aparta lo imposible</b>, puntúa cada provincia de 0 a 100 en <b>8 bloques</b>, los suma con
    <b>pesos que dependen del tipo de CPD</b>, añade la <b>demanda</b> (CPD pequeños) o la <b>red ya concedida</b> (CPD grandes)
    y reparte el resultado en <b>tercios</b>. Un CPD pequeño busca gente; uno grande, energía.
  </div>
  <div class="fichas">
    <div class="ficha"><div class="grande">{d['n_indicadores']}</div><div class="texto">indicadores en 8 bloques; {d['n_con_dato']}
      tienen dato por provincia</div></div>
    <div class="ficha"><div class="grande">{min(descartes)}–{max(descartes)}</div><div class="texto">provincias descartadas
      por los filtros, según el tipo de CPD</div></div>
    <div class="ficha"><div class="grande">{deciden} de {len(d['modelos'])}</div><div class="texto">modelos cambian la clase del
      mapa; el resto se ve en la ficha o sirve para operar</div></div>
    <div class="ficha"><div class="grande">{num(col['peso_demanda'] * 100)} %</div><div class="texto">pesa la demanda en
      colocation; en el campus de IA, {num(ia['peso_demanda'] * 100)} %</div></div>
  </div>
  <div class="etiqueta">Los cinco pasos, con A Coruña en el campus de IA</div>
  {figura(embudo(d), "Las cifras de abajo son las de A Coruña en el campus de IA, el tipo que se presentó. Cada paso usa el "
          "resultado del anterior.")}
  <div class="aviso"><b>Qué decía mal la diapositiva original (ya corregido)</b>
    <ul>
      <li><b>Paso 1.</b> Los filtros no son «inundable, espacio protegido, subestación lejos, sin agua». Descartan la red, la
        latencia y el agua; inundable, Red Natura y subestación <b>no tienen dato por provincia</b> y dejan la provincia
        «pendiente de verificar».</li>
      <li><b>Paso 2.</b> No es verdad que «la mejor provincia saca 100 en cada bloque». El 0-100 se hace <b>por indicador</b>;
        el bloque es la media, así que la mejor en energía saca {num(d['mejor_bloque']['energia'][1], 1)}.</li>
      <li><b>Paso 5.</b> Faltaban dos reglas: «No viable» también es descartada, y <b>sin red o sin obreros</b> la provincia
        queda como mucho en «baja». Los tercios son de <b>idoneidad</b>.</li>
    </ul>
  </div>
  <div class="indice">
    <div><b>1 · Filtros</b>Qué se aparta y por qué casi todas quedan «pendientes».</div>
    <div><b>2-3 · Bloques y técnica</b>De 0 a 100 por indicador y la suma con pesos.</div>
    <div><b>4-5 · Idoneidad y clase</b>Demanda o red, tercios y las dos reglas de corte.</div>
    <div><b>6-7 · Modelos y preguntas</b>Qué modelos entran y cómo defenderlo.</div>
  </div>
</section>"""


def _filtros(d: dict[str, Any]) -> str:
    col = _tipo(d, "colocation")
    pendientes = col["estados"].get("Pendiente de verificar", 0)
    grandes = " y ".join(x["provincia"].split("/")[0] for x in _tipo(d, "ia")["descartadas"])
    return f"""
<section>
  <h2><span class="paso">Paso 1 ·</span> Filtros: qué se aparta</h2>
  <p>Antes de puntuar, el mapa aparta las provincias donde el CPD no puede funcionar. Las reglas están en
    <code>cpd.scoring.aplicar_filtros_detallados</code> y los umbrales en <code>config/settings.yaml</code> (el propio fichero
    los marca «a calibrar»). Hay tres resultados:</p>
  <ul>
    <li><b>No viable:</b> se descarta y sale en rojo («descartada»).</li>
    <li><b>Viable con condiciones:</b> sigue, pero con un aviso (por ejemplo, terremotos o calor extremo).</li>
    <li><b>Pendiente de verificar:</b> falta un dato crítico; sigue y se puntúa. Un descarte demostrado gana siempre a un
      «pendiente».</li>
  </ul>
  {tabla_filtros(d)}
  <h3>Qué se descarta en cada tipo de CPD</h3>
  {tabla_descartes(d)}
  <p>El edge pide la latencia más baja (es el que está cerca de los usuarios), por eso es el que más provincias pierde. En
    hiperescala y campus de IA lo que descarta es la red: {e(grandes)} no tienen capacidad de acceso para cientos de MW.</p>
  <div class="caja"><b>¿Por qué casi todas salen «Pendiente de verificar»?</b>
    En colocation, {pendientes} de 52. Tres filtros críticos (zona inundable, Red Natura y distancia a la subestación) se
    deciden con la <b>parcela</b>, no con la provincia: el mapa no tiene ese dato y no lo inventa. Por eso ninguna provincia
    sale «Viable» sin más: las que no se descartan quedan pendientes y se puntúan igual. Las condiciones (sismo, calor) se
    ven como avisos en la ficha. Para un emplazamiento real hay que mirar la parcela concreta.</div>
</section>"""


def _bloques(d: dict[str, Any]) -> str:
    c1, c2 = d["conectividad"]
    ej = d["ejemplos"]["ia"]
    return f"""
<section>
  <h2><span class="paso">Paso 2 ·</span> Cada indicador, de 0 a 100; el bloque, su media</h2>
  <p>Los indicadores tienen unidades distintas (ms, MW, €/m², %…). Para poder sumarlos, cada uno se pasa a una nota de 0 a
    100 entre las 52 provincias, donde 100 es siempre lo mejor. Está en <code>cpd.scoring.normalizar_min_max</code>.</p>
  <div class="formula">nota = (x − mínimo) ÷ (máximo − mínimo) × 100<br>si «menos es mejor»: nota = 100 − nota
    <span class="donde">x es el valor de la provincia; mínimo y máximo, los de las 52 provincias. Si todas tienen el mismo valor,
    todas sacan 100. Si a una provincia le falta el dato, ese indicador no cuenta para ella (no se rellena).</span></div>
  <div class="formula">nota del bloque = media de las notas de sus indicadores con dato
    <span class="donde"><code>cpd.scoring.calcular_sub_scores</code>. Dentro de un bloque todos los indicadores pesan lo mismo.</span></div>
  <h3>Ejemplo: la conectividad de A Coruña</h3>
  {figura(normalizacion(d), f"<b>Latencia al punto de intercambio:</b> 100 − ({num(c1['valor'], 2)} − {num(c1['min'], 1)}) ÷ "
          f"({num(c1['max'], 2)} − {num(c1['min'], 1)}) × 100 = <b>{num(c1['nota'], 1)}</b>. "
          f"<b>Latencia a Madrid y Barcelona:</b> 100 − ({num(c2['valor'], 1)} − {num(c2['min'], 1)}) ÷ "
          f"({num(c2['max'], 1)} − {num(c2['min'], 1)}) × 100 = <b>{num(c2['nota'], 1)}</b>. La cobertura de fibra no tiene dato "
          f"por provincia, así que no cuenta. Bloque = ({num(c1['nota'], 1)} + {num(c2['nota'], 1)}) ÷ 2 = "
          f"<b>{num((c1['nota'] + c2['nota']) / 2, 1)}</b>, lo mismo que publica el mapa ({num(ej['sub']['conectividad'], 1)}).")}
  <div class="aviso"><b>Por eso la mejor provincia no saca siempre 100 en un bloque</b>
    Para sacar 100 en un bloque hay que ser la mejor en <b>todos</b> sus indicadores a la vez. En energía, la mejor saca
    {num(d['mejor_bloque']['energia'][1], 1)}; en agua y refrigeración, {num(d['mejor_bloque']['agua_refrigeracion'][1], 1)}; en
    mercado y talento, {num(d['mejor_bloque']['mercado_talento'][1], 1)}. Solo llegan a 100 los bloques donde una provincia gana
    en todo (o donde hay un único indicador con dato, como el suelo).</div>
</section>
<section>
  <h3 style="margin-top:0">Los 8 bloques y sus {d['n_indicadores']} indicadores</h3>
  {tabla_bloques(d)}
  <p class="nota">«Modelo»: sale de una previsión (generación renovable ÷ demanda de la comunidad). «Fórmula»: sale del consumo
    del CPD, que depende del PUE calculado con la temperatura real de los últimos 12 meses (paso 6). Lo demás son datos
    medidos de fuentes oficiales. Mejor nota: colocation, versión publicada.</p>
</section>"""


def _tecnica(d: dict[str, Any]) -> str:
    ia, edge = _tipo(d, "ia"), _tipo(d, "edge")
    return f"""
<section>
  <h2><span class="paso">Paso 3 ·</span> Viabilidad técnica: la suma con pesos</h2>
  <p>Cada tipo de CPD reparte 100 puntos de peso entre los 8 bloques. La viabilidad técnica es la suma de nota × peso
    (<code>cpd.scoring.calcular_score_global</code>).</p>
  <div class="formula">viabilidad técnica = Σ peso<sub>bloque</sub> × nota<sub>bloque</sub> ÷ Σ peso<sub>bloque con nota</sub>
    <span class="donde">Los pesos suman 1, así que el resultado va de 0 a 100. Un bloque sin nota repartiría su peso entre los
    demás (en la versión publicada, los 8 tienen nota).</span></div>
  <div class="etiqueta">Los pesos de cada tipo</div>
  {tabla_pesos(d)}
  <div class="dos" style="grid-template-columns:1.3fr 1fr;align-items:center">
  <figure>{pendiente(d)}</figure>
  <div><p><b>Un CPD pequeño busca gente; uno grande, energía.</b> De edge ({num(edge['potencia_mw'])} MW) a campus de IA
    ({num(ia['potencia_mw'])} MW), la energía pasa de {pct(edge['pesos']['energia'] * 100)} a {pct(ia['pesos']['energia'] * 100)}
    y la conectividad de {pct(edge['pesos']['conectividad'] * 100)} a {pct(ia['pesos']['conectividad'] * 100)} (en gris, los otros
    cinco bloques).</p>
  <p><b>Por qué:</b> el edge sirve a usuarios cercanos: le importan la latencia (máx. {num(edge['latencia_ms'])} ms) y la
    gente. El campus de IA entrena modelos, admite {num(ia['latencia_ms'])} ms y necesita cientos de MW, agua y suelo. Los
    pesos son supuestos del proyecto, en <code>config/settings.yaml</code>.</p></div>
  </div>
  <h3>Ejemplo: A Coruña en el campus de IA</h3>
  {tabla_aportes(d, 'ia')}
</section>"""


def _idoneidad(d: dict[str, Any]) -> str:
    col, ia, hip = _tipo(d, "colocation"), _tipo(d, "ia"), _tipo(d, "hiperescala")
    dem = d["demanda"]
    ej_ia, ej_col = d["ejemplos"]["ia"], d["ejemplos"]["colocation"]
    v_col, v_ia = col["validacion"], ia["validacion"]
    sin_dem = col["importancia"].get("demanda_clientes", {}).get("cambian_clase")
    sin_red = ia["importancia"].get("red_otorgada", {}).get("cambian_clase")
    return f"""
<section>
  <h2><span class="paso">Paso 4 ·</span> Idoneidad: técnica + demanda o red</h2>
  <p>La viabilidad técnica dice si el sitio <b>sirve</b>; la idoneidad, si además está donde un CPD de ese tipo
    <b>quiere estar</b>. Es la cifra que ordena las provincias (<code>frontend/scripts/simular_provincias.py</code>).</p>
  <div class="formula">idoneidad = p<sub>d</sub> × demanda + p<sub>r</sub> × red otorgada + (1 − p<sub>d</sub> − p<sub>r</sub>) × técnica
    <span class="donde">p<sub>d</sub> = <code>peso_demanda</code> y p<sub>r</sub> = <code>peso_red_otorgada</code> de cada tipo
    en <code>settings.yaml</code>.</span></div>
  {figura(barras_idoneidad(d), "Edge y colocation: 70 % demanda y 30 % técnica. Hiperescala y campus de IA: 10 % red ya otorgada y "
          "90 % técnica.")}
  <div class="dos">
    <div>
      <h3>Demanda = población en escala logarítmica</h3>
      <div class="formula">demanda = min-max de ln(población)</div>
      <p>Se usa el logaritmo porque lo que importa es la proporción: pasar de 100.000 a 1 millón de habitantes cuenta lo mismo
        que de 1 a 10 millones. Así Madrid no aplasta al resto.</p>
    </div>
    <div>
      <h3>Red otorgada = MW ya concedidos</h3>
      <div class="formula">red = min-max de ln(1 + MW otorgados)</div>
      <p>MW de acceso que Red Eléctrica ya ha concedido a nuevos grandes consumos en la provincia: es donde los campus
        reservan red. Sin registro cuenta como 0 MW (no se inventa).</p>
    </div>
  </div>
  {figura(escala_demanda(d), f"A Coruña ({num(dem['ejemplo'][1])} hab.) saca {num(dem['ejemplo'][2], 1)} y León "
          f"({num(dem['comparada'][1])} hab.) {num(dem['comparada'][2], 1)}: A Coruña tiene 2,5 veces más gente.")}
  <h3>Por qué el campus de IA no mira la población</h3>
  <p>Se comprobó con los CPD que ya existen en cada provincia (correlación de Spearman, sin contar ese indicador en la nota):
    en colocation, la idoneidad con demanda se parece a la realidad (ρ = {num(v_col.get('spearman_idoneidad'), 3)}) y la técnica
    sola no ({num(v_col.get('spearman_solo_tecnica'), 3)}). En el campus de IA la correlación es negativa
    ({num(v_ia.get('spearman_idoneidad'), 3)}): los campus no van donde hay CPD hoy, sino donde hay red y suelo. Un campus que
    entrena modelos no vende a la provincia; lo que lo limita es conseguir cientos de MW. Por eso su peso de demanda es 0 y
    cuenta la red ya concedida.</p>
  <div class="caja"><b>Cuánto pesa cada pieza</b>
    <ul>
      <li>Colocation: si se quita la demanda, <b>{sin_dem} de 52</b> provincias cambian de clase. Campus de IA: si se quita la
        red otorgada, cambian <b>{sin_red}</b>.</li>
      <li>En la idoneidad, un bloque pesa su peso × la parte técnica: energía, {pct(ia['pesos']['energia'] * 100)} ×
        {num(ia['peso_tecnica'], 1)} = <b>{pct(ia['pesos']['energia'] * ia['peso_tecnica'] * 100)}</b> en IA,
        {pct(hip['pesos']['energia'] * 100)} × {num(hip['peso_tecnica'], 1)} = <b>{pct(hip['pesos']['energia'] * hip['peso_tecnica'] * 100, 1)}</b>
        en hiperescala y {pct(col['pesos']['energia'] * 100)} × {num(col['peso_tecnica'], 1)} =
        <b>{pct(col['pesos']['energia'] * col['peso_tecnica'] * 100, 1)}</b> en colocation. Es lo que enseña el panel «Qué decide»
        de la web (la nota «35 % → 32 %» de la diapositiva original es la de hiperescala, redondeada).</li>
      <li>A Coruña: campus de IA {num(ia['peso_red'], 1)} × {num(ej_ia['red'], 1)} + {num(ia['peso_tecnica'], 1)} ×
        {num(ej_ia['tecnica'], 1)} = <b>{num(ej_ia['idoneidad'], 1)}</b>; colocation {num(col['peso_demanda'], 1)} ×
        {num(ej_col['demanda'], 1)} + {num(col['peso_tecnica'], 1)} × {num(ej_col['tecnica'], 1)} = <b>{num(ej_col['idoneidad'], 1)}</b>.</li>
    </ul>
  </div>
</section>"""


def _clase(d: dict[str, Any]) -> str:
    ia = _tipo(d, "ia")
    ej, leon = d["ejemplos"]["ia"], d["comparada"]
    delante = d["por_delante"]
    n_obra = sum(x["motivo"] == "obra" for x in delante)
    n_red = sum(x["motivo"] == "red" for x in delante)
    esc = {x["id"]: x for x in d["escenarios_precio"]}
    col = _tipo(d, "colocation")
    caro = col["importancia"]["precio_luz_maximo_12m"]["cambian_clase"]
    ultimo = col["importancia"]["precio_luz_ultimo_mes"]["cambian_clase"]
    barato = col["importancia"]["precio_luz_minimo_12m"]["cambian_clase"]
    return f"""
<section>
  <h2><span class="paso">Paso 5 ·</span> Clase: el color del mapa</h2>
  <p>La clase sale de <code>clases_idoneidad</code> (<code>frontend/scripts/simular_provincias.py</code>) con tres reglas, en
    este orden:</p>
  <ol class="pasos">
    <li><b>Descartada</b> si los filtros la dan por «No viable» o si su VAN es ≤ 0 (no se recupera la inversión).</li>
    <li>Las demás se ordenan por <b>idoneidad</b> y se parten en <b>tercios</b>: alta, media y baja.</li>
    <li><b>Como mucho «baja»</b> si ningún nudo de la red de transporte de la comunidad tiene la potencia que pide el CPD, o
      si la provincia no tiene parados de la construcción y la industria suficientes para el pico de la obra.</li>
  </ol>
  {tabla_clases(d)}
  <h3>Campus de IA: las {len(delante)} provincias con más idoneidad que A Coruña quedan en «baja»</h3>
  {figura(ranking(d), f"{n_obra} bajan por falta de obreros y {n_red} por falta de red. León es la primera por idoneidad "
          f"({num(leon['idoneidad'], 1)}), pero tiene {num(leon['obra'])} parados de la construcción y la industria para "
          f"{num(leon['obra_pide'])} obreros en el pico de la obra. A Coruña ({num(ej['idoneidad'], 1)}) es alta y, de las "
          f"{len(ia['altas'])} altas, la de mayor VAN ({num(ia['altas'][0]['van'] / 1e6, 1)} M€): sale la 1.ª en la web.")}
  <div class="caja"><b>¿Por qué no se ordena por VAN?</b>
    Porque apenas cambia entre provincias: los ingresos son los mismos en todas (mismo alquiler por kW) y el precio de la luz
    es la media real del mercado mayorista de los últimos 12 meses ({num(d['precio_luz'], 2)} €/MWh, igual en toda España). En
    el campus de IA, el VAN de las provincias que siguen va de {num(ia['van_min'] / 1e6, 1)} a {num(ia['van_max'] / 1e6, 1)} M€.
    Por eso el VAN solo decide si se descarta (≤ 0) y, dentro de una clase, el orden de la web.</div>
  <div class="aviso"><b>Lo que más mueve el mapa: el precio de la luz</b>
    Con el precio de los 12 meses más baratos ({num(esc['minimo_12m']['precio_eur_mwh'], 1)} €/MWh) cambian {barato} provincias
    en colocation. Con el de los 12 más caros ({num(esc['maximo_12m']['precio_eur_mwh'], 1)} €/MWh) o el del último mes
    ({num(esc['ultimo_mes']['precio_eur_mwh'], 1)} €/MWh) cambian {caro} y {ultimo}: casi todas pasan a descartadas, porque el
    VAN se vuelve negativo. A Coruña, en el campus de IA, deja de ser rentable por encima de unos
    {num(ej['equilibrio'] or 0)} €/MWh. El mapa usa la media de 12 meses a propósito: un mes suelto no sirve para una
    inversión de 20 años.</div>
</section>"""


def _modelos(d: dict[str, Any]) -> str:
    pue, col, ia = d["pue"], _tipo(d, "colocation"), _tipo(d, "ia")
    op = next(m for m in d["modelos"] if m["id"] == "operacion")
    return f"""
<section>
  <h2><span class="paso">6 ·</span> Qué modelos entran en el mapa</h2>
  <p>Un modelo solo se usa si <b>gana con significación</b> a una regla sencilla sin entrenar (Diebold-Mariano con la
    corrección HLN, o una t pareada); si no, se usa la regla. Para cambiar la clase, además, tiene que dar una cifra por
    provincia y a largo plazo. Solo {sum(m['uso'] == 'decision' for m in d['modelos'])}
    cumplen las dos cosas (filas resaltadas).</p>
  {tabla_modelos(d)}
  <h3>Qué pasa si se quitan</h3>
  {tabla_ablacion(d)}
  <h3>«Operación» son fórmulas, no aprendizaje automático</h3>
  <p>El modelo de operación encadena la temperatura prevista con fórmulas de consumo, pero no gana a su referencia
    (p = {num(op['p'], 2)}, {num(op['mejora'], 1)} %). Por eso el mapa usa la <b>temperatura real de los últimos 12 meses</b> y
    estas fórmulas (<code>cpd.simulator</code>):</p>
  <div class="formula">PUE = base + subida por grado × (temperatura media − 15 °C)
    <span class="donde">El ajuste se limita a entre −0,10 y +0,15, y el PUE nunca baja de 1,02. Es una heurística, no un modelo
    físico calibrado.</span></div>
  <div class="formula">consumo (MWh/año) = potencia TI (MW) × factor de carga × PUE × 8.760 h
    <span class="donde">Del consumo salen el coste de la energía (OPEX), las emisiones de CO₂ y el peso del CPD en el consumo
    local: por eso los bloques de agua, costes e impacto dependen del clima.</span></div>
  <p>A Coruña tiene {num(pue['temp'], 2)} °C de media: en colocation (aire), {num(pue['colocation']['base'], 2)} +
    {num(pue['colocation']['grado'], 2)} × ({num(pue['temp'], 2)} − 15) = <b>PUE {num(pue['colocation']['valor'], 3)}</b>; en el
    campus de IA, {num(pue['ia']['base'], 2)} + {num(pue['ia']['grado'], 3)} × ({num(pue['temp'], 2)} − 15) =
    <b>PUE {num(pue['ia']['valor'], 3)}</b>. Con el mismo PUE para todas, {col['importancia']['pue_clima']['cambian_clase']}
    provincias cambiarían de clase en colocation y {ia['importancia']['pue_clima']['cambian_clase']} en el campus de IA.</p>
</section>"""


def _preguntas(d: dict[str, Any]) -> str:
    ia, col = _tipo(d, "ia"), _tipo(d, "colocation")
    leon = d["comparada"]
    return f"""
<section>
  <h2><span class="paso">7 ·</span> Si te preguntan</h2>
  <ol class="ideas">
    <li><b>«¿Por qué la mejor provincia no tiene 100 en energía?»</b> Porque el 0-100 es por indicador y el bloque es la media.
      Para sacar 100 habría que ser la mejor en capacidad de acceso, tensión y renovables a la vez; nadie lo es (máximo
      {num(d['mejor_bloque']['energia'][1], 1)}).</li>
    <li><b>«¿Por qué el campus de IA no mira la población?»</b> Porque no vende a la provincia: entrena modelos para clientes
      de cualquier sitio. Lo que lo limita es la red. Con los CPD de hoy, la correlación es negativa
      ({num(ia['validacion'].get('spearman_idoneidad'), 3)}), así que meter la población lo empeoraría.</li>
    <li><b>«León tiene más idoneidad, ¿por qué sale A Coruña?»</b> Porque León queda en «baja»: tiene {num(leon['obra'])}
      parados de la construcción y la industria para {num(leon['obra_pide'])} obreros en el pico de la obra. Las 9 que superan
      a A Coruña en idoneidad caen a «baja» por obra o por red.</li>
    <li><b>«¿De dónde salen los pesos?»</b> Son supuestos del proyecto, por tipo de CPD, en <code>config/settings.yaml</code>.
      Se comprueban con la realidad: con la demanda, la idoneidad de colocation se parece a dónde hay CPD hoy
      (ρ = {num(col['validacion'].get('spearman_idoneidad'), 3)}).</li>
    <li><b>«¿El mapa usa aprendizaje automático?»</b> Sí, en lo que decide: la demanda eléctrica (ETS) y la generación renovable
      (combinación de modelos), elegidos con backtesting porque ganan a «repetir el año anterior». La operación son fórmulas
      con la temperatura real, porque su modelo no ganó.</li>
    <li><b>«¿Qué pasa si sube la luz?»</b> Es lo que más mueve el mapa: con el precio del último mes casi todas pasan a
      descartadas. Por eso se usa la media real de 12 meses, y la web enseña los tres escenarios de precio.</li>
    <li><b>«¿Está todo comprobado?»</b> A escala de provincia faltan tres datos críticos (inundable, Red Natura, subestación):
      por eso las provincias salen «pendiente de verificar». El mapa dice dónde mirar primero; la parcela hay que
      comprobarla.</li>
  </ol>
  <h3>Qué se podría mejorar</h3>
  <ul>
    <li>Recomendación (no viene de clase): calibrar los pesos de cada tipo con proyectos reales anunciados, igual que ya se hace
      con el peso de la red en el campus de IA.</li>
    <li>Recomendación (no viene de clase): añadir capas de parcela (inundable, Red Natura y subestaciones) para que las
      provincias dejen de quedar «pendientes».</li>
  </ul>
</section>"""


def documento(d: dict[str, Any]) -> str:
    cuerpo = _portada(d) + _filtros(d) + _bloques(d) + _tecnica(d) + _idoneidad(d) + _clase(d) + _modelos(d) + _preguntas(d)
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Cómo puntúa el mapa · Proyecto 3</title>'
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
    d = datos.reunir()
    SALIDA_HTML.write_text(documento(d), encoding="utf-8")
    imprimir(SALIDA_HTML, SALIDA_PDF)
    for ruta in (SALIDA_HTML, SALIDA_PDF):
        print(f"{ruta.relative_to(datos.RAIZ)}  {ruta.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
