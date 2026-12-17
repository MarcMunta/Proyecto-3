"""Crea la diapositiva «Por qué A Coruña sale la primera»: una sola página HTML de 1920 × 1080 para presentar.

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe docs\\presentacion\\a-coruna\\resumen.py

Lee y comprueba los datos con ``datos.reunir()`` (los mismos que ``Por_que_A_Coruna.pdf``) y escribe
``resumen_a_coruna.html``, que se abre con doble clic y no necesita internet (las letras van dentro del fichero).
Al presentar: → o espacio muestran el bloque siguiente, ← vuelve atrás, A lo enseña todo e Inicio vuelve al principio.
F11 pone el navegador a pantalla completa; en una pantalla que no sea Full HD la página se escala sin deformarse.
"""
from __future__ import annotations

import base64
import html
import json
import math
import sys
from pathlib import Path
from typing import Any

import numpy as np

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA))

import datos  # noqa: E402

SALIDA = CARPETA / "resumen_a_coruna.html"
FUENTES = datos.RAIZ / "frontend" / "node_modules" / "@fontsource-variable"

# Colores del mapa web (frontend/src/styles.css). Azul de A Coruña y gris de contexto; demanda y técnica con la pareja
# violeta y aguamarina de la web, validada para fondo oscuro con validate_palette.js (skill dataviz).
SUELO, LINEA = "#111214", "#26282c"
TEXTO, TEXTO_2, TEXTO_3 = "#f1ecdf", "#b6b0a3", "#8f8a80"
AC, CONTEXTO, DEMANDA, TECNICA = "#3987e5", "#62656c", "#9887ef", "#00a888"


# ---------------------------------------------------------------------------------------------------------------------
# Formato
# ---------------------------------------------------------------------------------------------------------------------

def es(x: float, d: int = 0) -> str:
    """Número con formato español: miles con punto y decimales con coma (1234.5 → «1.234,5»)."""
    texto = f"{abs(x):,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")
    return ("−" if x < 0 and round(abs(x), d) != 0 else "") + texto


def meur(x: float, d: int = 2) -> str:
    """Euros en millones: 6326057 → «6,33 M€»."""
    return f"{es(x / 1e6, d)} M€"


def e(texto: Any) -> str:
    return html.escape(str(texto))


def svg(ancho: int, alto: int, etiqueta: str, cuerpo: str) -> str:
    """SVG a tamaño real (1 unidad = 1 px de la diapositiva)."""
    return (f'<svg class="grafico" width="{ancho}" height="{alto}" viewBox="0 0 {ancho} {alto}" role="img" '
            f'aria-label="{e(etiqueta)}">{cuerpo}</svg>')


def _texto(x: float, y: float, contenido: str, clase: str = "", ancla: str = "start") -> str:
    return (f'<text x="{x:.1f}" y="{y:.1f}" class="{clase}" text-anchor="{ancla}" dominant-baseline="central">'
            f'{e(contenido)}</text>')


# ---------------------------------------------------------------------------------------------------------------------
# Gráficos (SVG dibujado a mano, sin matplotlib, para que se vea nítido a 1920 × 1080)
# ---------------------------------------------------------------------------------------------------------------------

def grafico_idoneidad(filas: list[dict], peso_demanda: float, codigo: str, ancho: int = 548, alto: int = 250) -> str:
    """Barras apiladas de la idoneidad: peso_demanda × demanda + (1 − peso_demanda) × técnica, en puntos (0-100)."""
    x0, alto_barra = 140, 22
    escala = (ancho - x0 - 62) / 100
    fila_alto = alto / len(filas)
    partes = []
    for i, f in enumerate(filas):
        y = i * fila_alto + (fila_alto - alto_barra) / 2
        centro = y + alto_barra / 2
        es_ac = f["codigo"] == codigo
        demanda, tecnica = peso_demanda * f["demanda"], (1 - peso_demanda) * f["tecnica"]
        ancho_d, ancho_t = demanda * escala, tecnica * escala
        if es_ac:
            partes.append(f'<rect x="0" y="{y - 4:.1f}" width="{ancho}" height="{alto_barra + 8}" rx="6" '
                          f'fill="{AC}" fill-opacity="0.16"/>')
        partes.append(_texto(x0 - 14, centro, f["nombre"], "eje-ac" if es_ac else "eje", "end"))
        partes.append(f'<rect x="{x0}" y="{y:.1f}" width="{max(ancho_d - 1, 0):.1f}" height="{alto_barra}" rx="3" '
                      f'fill="{DEMANDA}"/>')
        partes.append(f'<rect x="{x0 + ancho_d + 1:.1f}" y="{y:.1f}" width="{max(ancho_t - 1, 0):.1f}" '
                      f'height="{alto_barra}" rx="3" fill="{TECNICA}"/>')
        if ancho_d > 44:
            partes.append(_texto(x0 + ancho_d / 2, centro, es(demanda, 1), "dentro", "middle"))
        if ancho_t > 44:
            partes.append(_texto(x0 + ancho_d + ancho_t / 2, centro, es(tecnica, 1), "dentro", "middle"))
        partes.append(_texto(x0 + ancho_d + ancho_t + 10, centro, es(f["idoneidad"], 1), "valor-ac" if es_ac else "valor"))
    return svg(ancho, alto, "Idoneidad de las primeras provincias partida en demanda y técnica", "".join(partes))


def grafico_van_alta(alta: list[dict], codigo: str, ancho: int = 548, alto: int = 292) -> str:
    """Barras del VAN (€) de las provincias de clase alta en el orden de la web."""
    x0 = 168
    vmax = max(f["van"] for f in alta)
    escala = (ancho - x0 - 100) / vmax
    fila_alto = alto / len(alta)
    alto_barra = min(14.0, fila_alto - 5)
    partes = []
    for i, f in enumerate(alta):
        y = i * fila_alto + (fila_alto - alto_barra) / 2
        centro = y + alto_barra / 2
        es_ac = f["codigo"] == codigo
        largo = f["van"] * escala
        partes.append(_texto(x0 - 12, centro, f"{i + 1}. {f['nombre']}", "eje-ac" if es_ac else "eje-peq", "end"))
        partes.append(f'<rect x="{x0}" y="{y:.1f}" width="{largo:.1f}" height="{alto_barra:.1f}" rx="3" '
                      f'fill="{AC if es_ac else CONTEXTO}"/>')
        partes.append(_texto(x0 + largo + 8, centro, meur(f["van"]), "valor-ac" if es_ac else "valor-peq"))
    return svg(ancho, alto, "VAN de las provincias de clase alta", "".join(partes))


def grafico_clima(filas: list[dict], codigo: str, ancho: int = 354, alto: int = 226) -> tuple[str, float]:
    """Dispersión temperatura media (°C) frente a VAN (M€) de todas las provincias, con su recta.

    Returns:
        El SVG y la pendiente de la recta (M€ de VAN por cada °C).
    """
    puntos = [(f["temp"], f["van"] / 1e6, f["codigo"] == codigo) for f in filas
              if f["temp"] is not None and f["van"] is not None]
    x = np.array([p[0] for p in puntos])
    y = np.array([p[1] for p in puntos])
    pendiente, ordenada = np.polyfit(x, y, 1)
    izq, der, arriba, abajo = 30, 12, 10, 24
    x_min, x_max = math.floor(x.min()), math.ceil(x.max())
    y_min, y_max = math.floor(y.min()), math.ceil(y.max())

    def px(t: float) -> float:
        return izq + (t - x_min) / (x_max - x_min) * (ancho - izq - der)

    def py(v: float) -> float:
        return arriba + (y_max - v) / (y_max - y_min) * (alto - arriba - abajo)

    partes = []
    for v in range(y_min, y_max + 1):
        partes.append(f'<line x1="{izq}" x2="{ancho - der}" y1="{py(v):.1f}" y2="{py(v):.1f}" stroke="{LINEA}"/>')
        partes.append(_texto(izq - 8, py(v), str(v), "tic", "end"))
    for t in range(x_min + (x_min % 2), x_max + 1, 2):
        partes.append(_texto(px(t), alto - abajo + 14, str(t), "tic", "middle"))
    partes.append(f'<line x1="{px(x_min):.1f}" y1="{py(pendiente * x_min + ordenada):.1f}" x2="{px(x_max):.1f}" '
                  f'y2="{py(pendiente * x_max + ordenada):.1f}" stroke="{TEXTO_3}" stroke-width="1.5" '
                  f'stroke-dasharray="5 5"/>')
    for t, v, es_ac in sorted(puntos, key=lambda p: p[2]):
        if es_ac:
            partes.append(f'<circle cx="{px(t):.1f}" cy="{py(v):.1f}" r="8" fill="{AC}" stroke="{SUELO}" stroke-width="2.5"/>')
            partes.append(_texto(px(t) + 13, py(v) - 13, "A Coruña", "eje-ac"))
        else:
            partes.append(f'<circle cx="{px(t):.1f}" cy="{py(v):.1f}" r="4" fill="{CONTEXTO}"/>')
    return svg(ancho, alto, "Temperatura media y VAN de las provincias", "".join(partes)), float(pendiente)


def grafico_luz(puntos: list[tuple[str, float, float]], usado: float, equilibrio: float,
                ancho: int = 354, alto: int = 226) -> tuple[str, float]:
    """VAN de A Coruña (M€) frente al precio de la luz (€/MWh): la recta exacta y los precios reales.

    Args:
        puntos: (etiqueta corta, precio €/MWh, VAN €) de cada escenario, incluido el precio usado.
        usado: precio usado en el VAN (€/MWh).
        equilibrio: precio con VAN = 0 (€/MWh).

    Returns:
        El SVG y la pendiente (M€ de VAN por cada €/MWh).
    """
    p = np.array([q[1] for q in puntos])
    v = np.array([q[2] for q in puntos]) / 1e6
    pendiente, ordenada = np.polyfit(p, v, 1)
    if np.max(np.abs(pendiente * p + ordenada - v)) > 1e-3:
        raise ValueError("El VAN no es lineal en el precio de la luz: revisa los datos")
    izq, der, arriba, abajo = 40, 12, 10, 24
    x_max = 210
    y_max = 50 * math.ceil(ordenada / 50)
    y_min = 50 * math.floor((pendiente * x_max + ordenada) / 50)

    def px(t: float) -> float:
        return izq + t / x_max * (ancho - izq - der)

    def py(w: float) -> float:
        return arriba + (y_max - w) / (y_max - y_min) * (alto - arriba - abajo)

    partes = []
    for w in range(int(y_min), int(y_max) + 1, 50):
        partes.append(f'<line x1="{izq}" x2="{ancho - der}" y1="{py(w):.1f}" y2="{py(w):.1f}" '
                      f'stroke="{TEXTO_3 if w == 0 else LINEA}" stroke-width="{1.5 if w == 0 else 1}"/>')
        partes.append(_texto(izq - 8, py(w), es(w), "tic", "end"))
    for t in range(0, x_max + 1, 50):
        partes.append(_texto(px(t), alto - abajo + 14, str(t), "tic", "middle"))
    partes.append(f'<line x1="{px(equilibrio):.1f}" x2="{px(equilibrio):.1f}" y1="{arriba}" y2="{alto - abajo}" '
                  f'stroke="{TEXTO_3}" stroke-dasharray="4 4"/>')
    # Abajo a la izquierda de la línea discontinua no pasa la recta (allí el VAN es positivo y alto).
    partes.append(_texto(px(equilibrio) - 8, alto - abajo - 32, "VAN = 0 con", "nota-svg", "end"))
    partes.append(_texto(px(equilibrio) - 8, alto - abajo - 14, f"{es(equilibrio, 2)} €/MWh", "nota-svg", "end"))
    partes.append(f'<line x1="{px(0):.1f}" y1="{py(ordenada):.1f}" x2="{px(x_max):.1f}" '
                  f'y2="{py(pendiente * x_max + ordenada):.1f}" stroke="{AC}" stroke-width="3" stroke-linecap="round"/>')
    for etiqueta, precio, van in puntos:
        lleno = precio == usado
        partes.append(f'<circle cx="{px(precio):.1f}" cy="{py(van / 1e6):.1f}" r="{7 if lleno else 5.5}" '
                      f'fill="{AC if lleno else SUELO}" stroke="{AC}" stroke-width="2.5"/>')
        if precio < equilibrio and not lleno:
            partes.append(_texto(px(precio) + 10, py(van / 1e6) - 12, etiqueta, "nota-svg"))
        else:
            partes.append(_texto(px(precio) - 10, py(van / 1e6) + 16, etiqueta, "eje-ac" if lleno else "nota-svg", "end"))
    return svg(ancho, alto, "VAN de A Coruña según el precio de la luz", "".join(partes)), float(pendiente)


def grafico_ia(top: list[dict], codigo: str, ancho: int = 350, alto: int = 74) -> str:
    """Una marca por provincia del tercio alto de idoneidad (campus de IA), en orden: sin red, sin obra o con las dos."""
    paso = ancho / len(top)
    y = 22
    partes = [f'<line x1="{paso / 2:.1f}" x2="{ancho - paso / 2:.1f}" y1="{y}" y2="{y}" stroke="{LINEA}" stroke-width="2"/>']
    for i, f in enumerate(top):
        cx = paso / 2 + i * paso
        if not f["red_ok"]:
            partes.append(f'<circle cx="{cx:.1f}" cy="{y}" r="7" fill="{SUELO}" stroke="{TEXTO_3}" stroke-width="2"/>')
        elif f["parados"] < f["obreros"]:
            partes.append(f'<circle cx="{cx:.1f}" cy="{y}" r="8" fill="{CONTEXTO}"/>')
        else:
            partes.append(f'<circle cx="{cx:.1f}" cy="{y}" r="9" fill="{AC}" stroke="{SUELO}" stroke-width="2"/>')
        if f["codigo"] == codigo:
            partes.append(f'<line x1="{cx:.1f}" x2="{cx:.1f}" y1="{y + 12}" y2="{y + 26}" stroke="{AC}" stroke-width="2"/>')
            partes.append(_texto(cx, y + 38, f"A Coruña, {i + 1}.ª", "eje-ac", "middle"))
    partes.append(_texto(paso / 2, y - 18, "1.ª", "tic-texto", "middle"))
    partes.append(_texto(ancho - paso / 2, y - 18, f"{len(top)}.ª", "tic-texto", "middle"))
    return svg(ancho, alto, "Provincias del tercio alto de idoneidad para un campus de IA", "".join(partes))


def marca(tipo: str) -> str:
    """Marca de la leyenda del gráfico de IA, igual que en el gráfico."""
    dibujo = {
        "sin_red": f'<circle cx="9" cy="9" r="6" fill="{SUELO}" stroke="{TEXTO_3}" stroke-width="2"/>',
        "sin_obra": f'<circle cx="9" cy="9" r="7" fill="{CONTEXTO}"/>',
        "pasa": f'<circle cx="9" cy="9" r="7.5" fill="{AC}"/>',
    }[tipo]
    return f'<svg class="marca" width="18" height="18" viewBox="0 0 18 18" aria-hidden="true">{dibujo}</svg>'


FLECHA = {  # iconos de las teclas, dibujados (la letra no trae flechas)
    "derecha": '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M2 7h9M7.5 3.5 11 7l-3.5 3.5" '
               'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "izquierda": '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M12 7H3M6.5 3.5 3 7l3.5 3.5" '
                 'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}


# ---------------------------------------------------------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------------------------------------------------------

ESTILO = """
__FUENTES__
:root { --suelo: #111214; --linea: #26282c; --texto: #f1ecdf; --texto-2: #b6b0a3; --texto-3: #8f8a80;
  --ac: #3987e5; --ac-texto: #6aa7f0;
  --f-texto: "Archivo P3", "Archivo Variable", "Segoe UI", system-ui, sans-serif;
  --f-num: "Martian Mono P3", "Martian Mono Variable", "Cascadia Mono", Consolas, monospace;
  --suave: cubic-bezier(0.16, 1, 0.3, 1); --escala: 1; }
* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; background: #0b0c0d; overflow: hidden; }
body { font-family: var(--f-texto); color: var(--texto); -webkit-font-smoothing: antialiased; font-kerning: normal; }
::selection { background: rgba(57, 135, 229, 0.38); color: var(--texto); }
.escenario { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; background: var(--suelo);
  transform: translate(-50%, -50%) scale(var(--escala)); transform-origin: center;
  display: grid; grid-template-columns: 520px 1fr; column-gap: 84px; padding: 64px 80px 84px; cursor: default; }
h1, h2, p, ol, ul { margin: 0; }
h1 { font-size: 64px; line-height: 1.03; font-weight: 720; letter-spacing: -0.025em; text-wrap: balance; }
h1 .ac { color: var(--ac-texto); }
.respuesta { margin-top: 24px; font-size: 23px; line-height: 1.42; color: var(--texto-2); text-wrap: pretty; }
.respuesta b { color: var(--texto); font-weight: 600; }
.izquierda { display: flex; flex-direction: column; min-height: 0; }
.izquierda h2 { font-size: 23px; font-weight: 640; letter-spacing: -0.005em; }
.cadena { margin-top: 46px; }
.cadena ol { list-style: none; padding: 0; margin-top: 18px; }
.cadena li { position: relative; padding-left: 42px; height: 66px; }
.cadena li::before { content: ""; position: absolute; left: 6px; top: 9px; width: 14px; height: 14px; border-radius: 50%;
  border: 2px solid var(--texto-3); background: var(--suelo); z-index: 1; }
.cadena li:not(:last-child)::after { content: ""; position: absolute; left: 13px; top: 25px; height: 48px; width: 2px;
  background: var(--linea); }
.cadena li.final::before { background: var(--ac); border-color: var(--ac); width: 18px; height: 18px; left: 4px; top: 7px; }
.cadena .que { display: block; font-size: 16px; color: var(--texto-3); line-height: 1.2; }
.cadena .valor { font-family: var(--f-num); font-size: 25px; font-weight: 500; letter-spacing: -0.02em; line-height: 1.5;
  font-variant-numeric: tabular-nums; }
.cadena .palabra { font-size: 26px; font-weight: 650; line-height: 1.45; }
.cadena .detalle { font-size: 17px; color: var(--texto-2); margin-left: 12px; }
.cadena li.final .palabra { color: var(--ac-texto); font-size: 30px; font-weight: 720; }
.debiles { margin-top: auto; }
.debiles ul { list-style: none; padding: 0; margin-top: 12px; }
.debiles li { font-size: 17px; line-height: 1.4; color: var(--texto-2); padding: 7px 0 7px 18px; position: relative;
  border-top: 1px solid var(--linea); }
.debiles li::before { content: ""; position: absolute; left: 0; top: 16px; width: 7px; height: 7px; background: var(--texto-3);
  border-radius: 1px; }
.debiles li b { color: var(--texto); font-weight: 600; }
.derecha { display: grid; grid-template-rows: 1fr 1fr; row-gap: 52px; min-height: 0; }
.fila { display: grid; min-height: 0; }
.fila-1 { grid-template-columns: 1fr 1fr; column-gap: 64px; }
.fila-2 { grid-template-columns: 1fr 1fr 1fr; column-gap: 46px; }
.panel { display: flex; flex-direction: column; min-width: 0; min-height: 0; padding-top: 18px; border-top: 1px solid var(--linea); }
.panel h2 { font-size: 23px; line-height: 1.22; font-weight: 640; letter-spacing: -0.008em; text-wrap: balance; }
.panel .medida { margin-top: 6px; font-size: 15.5px; color: var(--texto-3); line-height: 1.35; }
.panel .grafico { display: block; margin-top: 16px; overflow: visible; flex: none; }
.panel .nota { margin-top: auto; padding-top: 12px; font-size: 16px; line-height: 1.42; color: var(--texto-2); text-wrap: pretty; }
.panel .nota b { color: var(--texto); font-weight: 600; }
.leyenda { display: flex; gap: 22px; margin-top: 12px; font-size: 15.5px; color: var(--texto-2); }
.leyenda span { display: inline-flex; align-items: center; gap: 8px; }
.leyenda i { width: 14px; height: 14px; border-radius: 3px; display: inline-block; }
.grupos { list-style: none; padding: 0; margin-top: 14px; }
.grupos li { display: grid; grid-template-columns: 18px 1fr; column-gap: 10px; font-size: 15px; line-height: 1.38;
  color: var(--texto-2); margin-bottom: 8px; }
.grupos li .marca { margin-top: 1px; }
.grupos b { color: var(--texto); font-weight: 600; }
.grupos li.pasa b { color: var(--ac-texto); }
.num { font-family: var(--f-num); font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }
svg text { font-family: var(--f-texto); }
svg .eje { font-size: 17px; fill: var(--texto-2); }
svg .eje-peq { font-size: 14.5px; fill: var(--texto-2); }
svg .eje-ac { font-size: 16px; fill: var(--ac-texto); font-weight: 700; }
svg .valor, svg .valor-ac, svg .valor-peq, svg .dentro, svg .tic { font-family: var(--f-num); letter-spacing: -0.02em; }
svg .valor { font-size: 16px; fill: var(--texto-2); }
svg .valor-peq { font-size: 13.5px; fill: var(--texto-3); }
svg .valor-ac { font-size: 16px; fill: var(--texto); font-weight: 600; }
svg .dentro { font-size: 13.5px; fill: #111214; font-weight: 600; }
svg .tic { font-size: 12.5px; fill: var(--texto-3); }
svg .tic-texto { font-size: 14px; fill: var(--texto-3); }
svg .nota-svg { font-size: 13.5px; fill: var(--texto-2); }
.pie { position: absolute; left: 80px; right: 80px; bottom: 30px; display: flex; justify-content: space-between;
  align-items: center; font-size: 14px; color: var(--texto-3); }
.controles { display: flex; align-items: center; gap: 18px; }
.controles span { display: inline-flex; align-items: center; gap: 6px; }
kbd { display: inline-flex; align-items: center; justify-content: center; min-width: 26px; height: 24px; padding: 0 6px;
  border: 1px solid #3a3d43; border-bottom-width: 2px; border-radius: 5px; font-family: var(--f-num); font-size: 12px;
  color: var(--texto-2); background: #17181b; }
#contador { font-family: var(--f-num); font-size: 15px; color: var(--texto-2); min-width: 64px; text-align: right; }
[data-paso] { opacity: 0; transform: translateY(14px); filter: blur(6px);
  transition: opacity 0.7s var(--suave), transform 0.7s var(--suave), filter 0.7s var(--suave); }
[data-paso].visible { opacity: 1; transform: none; filter: none; }
[data-paso].visible.atras { opacity: 0.4; }
@media (prefers-reduced-motion: reduce) {
  [data-paso] { transform: none; filter: none; transition: opacity 0.2s linear; }
}
@page { size: 1920px 1080px; margin: 0; }
@media print {
  html, body { overflow: visible; background: var(--suelo); }
  .escenario { position: static; transform: none; }
  [data-paso] { opacity: 1 !important; transform: none !important; filter: none !important; }
  .controles { display: none; }
}
"""

GUION = """
(() => {
  const pasos = [...document.querySelectorAll('[data-paso]')];
  const total = Math.max(...pasos.map(p => +p.dataset.paso)) + 1;   // el estado «total» lo enseña todo
  const contador = document.getElementById('contador');
  let actual = 0;
  const escalar = () => document.documentElement.style.setProperty('--escala',
    Math.min(innerWidth / 1920, innerHeight / 1080));
  function ir(n) {
    actual = Math.max(0, Math.min(total, n));
    const todo = actual === total;
    for (const p of pasos) {
      const k = +p.dataset.paso;
      p.classList.toggle('visible', todo || k <= actual);
      p.classList.toggle('atras', !todo && k >= 2 && k < actual);   // los gráficos ya explicados se apagan un poco
    }
    contador.textContent = todo ? 'Todo' : `${actual + 1} / ${total}`;
    history.replaceState(null, '', '#' + (todo ? 'todo' : actual + 1));
  }
  addEventListener('keydown', ev => {
    if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
    const k = ev.key;
    if (['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter'].includes(k)) ir(actual + 1);
    else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(k)) ir(actual - 1);
    else if (k === 'Home') ir(0);
    else if (k === 'End' || k === 'a' || k === 'A') ir(total);
    else return;
    ev.preventDefault();
  });
  addEventListener('click', ev => { if (!ev.target.closest('a')) ir(actual + 1); });
  addEventListener('contextmenu', ev => { ev.preventDefault(); ir(actual - 1); });
  addEventListener('resize', escalar);
  addEventListener('beforeprint', () => ir(total));
  escalar();
  const marca = location.hash.slice(1);
  ir(marca === 'todo' ? total : (parseInt(marca, 10) || 1) - 1);
})();
"""


def _fuente(carpeta: str, fichero: str, nombre: str, pesos: str) -> str:
    """@font-face con la letra del mapa web metida en el HTML (sale de frontend/node_modules, licencia OFL)."""
    ruta = FUENTES / carpeta / "files" / fichero
    if not ruta.exists():
        print(f"Aviso: falta {ruta.relative_to(datos.RAIZ)} (ejecuta «npm install» en frontend); "
              "se usará la letra del sistema.")
        return ""
    contenido = base64.b64encode(ruta.read_bytes()).decode("ascii")
    return (f"@font-face {{ font-family: '{nombre}'; font-style: normal; font-weight: {pesos}; font-display: block; "
            f"src: url(data:font/woff2;base64,{contenido}) format('woff2'); }}")


def pagina(d: dict[str, Any]) -> str:
    """HTML completo de la diapositiva."""
    pub, sup = d["pub"], d["supuestos"]
    col, ia, edge = (d["tipos"][t] for t in ("colocation", "ia", "edge"))
    ac = d["ac"]
    pc = ac["perfiles"]["colocation"]
    a, a_ia = col["ac"], ia["ac"]
    mad = next(f for f in col["filas"] if f["codigo"] == "28")
    alta = sorted(col["alta"], key=lambda f: -f["van"])
    version = json.loads((datos.RAIZ / "frontend" / "public" / "data" / "publicacion.json").read_text(encoding="utf-8"))
    precio = pub["precio_luz_usado_eur_mwh"]
    equilibrio = pc["precio_equilibrio_electricidad_eur_mwh"]
    potencia = col["ficha"]["potencia_ti_mw"]

    # Cada frase que depende de los datos se comprueba: si deja de ser cierta, el script se para.
    datos._comprobar(col["puesto_web"] == 1 and ia["puesto_web"] == 1, "A Coruña ya no es la primera de la web")
    datos._comprobar([f["codigo"] for f in alta] == [f["codigo"] for f in col["web"] if f["clase"] == "alta"],
                     "el orden por VAN de la clase alta no es el de la web")
    top_idon = sorted(col["filas"], key=lambda f: -f["idoneidad"])[: col["puesto_idoneidad"] + 1]
    datos._comprobar(max(top_idon, key=lambda f: f["tecnica"]) is a, "A Coruña ya no tiene la mejor técnica de las primeras")
    datos._comprobar(all(f["clase"] == "alta" for f in top_idon[:2]), "Madrid o Barcelona ya no son de clase alta")
    datos._comprobar(max(alta, key=lambda f: f["tecnica"]) is a, "A Coruña ya no tiene la mejor técnica de la clase alta")
    datos._comprobar(max(alta, key=lambda f: f["equilibrio"]) is a, "A Coruña ya no es la de clase alta que más aguanta la luz")
    datos._comprobar(min(alta, key=lambda f: f["temp"]) is a and min(alta, key=lambda f: f["pue"]) is a,
                     "A Coruña ya no es la más fría o la de menor PUE de la clase alta")
    escenarios = {x["id"]: x for x in pub["escenarios_precio"]}
    for clave in ["van_eur"] + [f"van_eur_precio_{k}" for k in escenarios]:
        datos._comprobar(max(alta, key=lambda f: f["perfil"][clave]) is a, f"A Coruña ya no es la 1.ª de su clase con {clave}")
    topes = ia["entran"][: ia["corte_alta"]]
    sin_red = [f for f in topes if not f["red_ok"]]
    sin_obra = [f for f in topes if f["red_ok"] and f["parados"] < f["obreros"]]
    pasan = sorted((f for f in topes if f["red_ok"] and f["parados"] >= f["obreros"]), key=lambda f: -f["van"])
    datos._comprobar(len(pasan) == 2 and pasan[0] is a_ia, "A Coruña ya no va delante en el campus de IA")
    datos._comprobar(sorted(f["codigo"] for f in ia["alta"]) == sorted(f["codigo"] for f in pasan), "clase alta del campus de IA")
    conectividad = sorted((p["perfiles"]["colocation"]["sub_scores"]["conectividad"] for p in pub["provincias"]
                           if p["perfiles"]["colocation"]["sub_scores"]["conectividad"] is not None), reverse=True)
    puesto_con = conectividad.index(pc["sub_scores"]["conectividad"]) + 1
    datos._comprobar(edge["ac"]["clase"] == "no_rentable", "A Coruña ya no está descartada para edge")
    otra = pasan[1]

    svg_idon = grafico_idoneidad(top_idon, col["peso_demanda"], datos.CODIGO)
    svg_van = grafico_van_alta(alta, datos.CODIGO)
    svg_clima, pendiente_temp = grafico_clima(col["filas"], datos.CODIGO)
    cortas = {"minimo_12m": "mínimo", "ultimo_mes": "último mes", "maximo_12m": "máximo"}
    puntos = [("usado", precio, pc["van_eur"])] + [
        (cortas.get(k, x["nombre"]), x["precio_eur_mwh"], pc[f"van_eur_precio_{k}"]) for k, x in escenarios.items()]
    svg_luz, pendiente_luz = grafico_luz(puntos, precio, equilibrio)
    svg_ia = grafico_ia(topes, datos.CODIGO)

    def nombres(filas: list[dict]) -> str:
        n = [e(f["nombre"]) for f in filas]
        return n[0] if len(n) == 1 else ", ".join(n[:-1]) + " y " + n[-1]

    fuentes = "\n".join(x for x in (
        _fuente("archivo", "archivo-latin-wght-normal.woff2", "Archivo P3", "100 900"),
        _fuente("martian-mono", "martian-mono-latin-wght-normal.woff2", "Martian Mono P3", "100 800"),
    ) if x)
    estilo = ESTILO.replace("__FUENTES__", fuentes)
    anos = int(sup["vida_util_anos"])

    cuerpo = f"""
<main class="escenario" aria-label="Por qué A Coruña sale la primera">
 <section class="izquierda">
  <div data-paso="0">
   <h1>Por qué <span class="ac">A&nbsp;Coruña</span> sale la primera</h1>
   <p class="respuesta">Para un CPD de colocation de {es(potencia)} MW, A Coruña está en el <b>tercio de provincias con más
   idoneidad</b> y, dentro de ese grupo, es <b>la que más dinero deja</b> y <b>la mejor en lo técnico</b>.</p>
  </div>
  <div class="cadena" data-paso="1">
   <h2>Cómo ordena la web</h2>
   <ol>
    <li><span class="que">Idoneidad (0-100)</span><span class="valor">{es(a['idoneidad'], 1)}</span><span class="detalle">{col['puesto_en_reparto']}.ª de {col['n']} en el reparto</span></li>
    <li><span class="que">Clase por tercios de idoneidad</span><span class="palabra">Alta</span><span class="detalle">puestos 1 a {col['corte_alta']}, con red y mano de obra</span></li>
    <li><span class="que">Dentro de la clase, por VAN a {anos} años</span><span class="valor">{meur(a['van'])}</span><span class="detalle">1.ª de {len(alta)}</span></li>
    <li class="final"><span class="que">Lista de la web</span><span class="palabra">1.ª</span><span class="detalle">y también en campus de IA</span></li>
   </ol>
  </div>
  <div class="debiles" data-paso="7">
   <h2>Lo que hay que reconocer</h2>
   <ul>
    <li><b>Conectividad: {puesto_con}.ª de {len(conectividad)}.</b> Está lejos de los puntos de intercambio de internet de Madrid y Barcelona.</li>
    <li><b>No vale para edge:</b> {es(ac['latencia_rtt_ms'], 2)} ms de latencia y el máximo es {es(edge['ficha']['latencia_max_ms'])} ms.</li>
    <li><b>Margen pequeño:</b> deja {meur(pc['van_eur'])} sobre {meur(pc['capex_eur'], 0)} invertidos ({es(pc['van_eur'] / pc['capex_eur'] * 100, 1)} %). Si la luz pasa de {es(precio, 2)} a más de {es(equilibrio, 2)} €/MWh (+{es((equilibrio / precio - 1) * 100, 1)} %), deja de ser rentable, como toda la clase alta.</li>
   </ul>
  </div>
 </section>
 <section class="derecha">
  <div class="fila fila-1">
   <article class="panel" data-paso="2">
    <h2>Madrid y Barcelona tienen más idoneidad porque tienen más clientes</h2>
    <div class="leyenda"><span><i style="background:{DEMANDA}"></i>{es(col['peso_demanda'], 1)} × demanda (población)</span><span><i style="background:{TECNICA}"></i>{es(1 - col['peso_demanda'], 1)} × viabilidad técnica</span></div>
    {svg_idon}
    <p class="nota">A Coruña es la {col['puesto_idoneidad']}.ª en idoneidad, pero <b>la mejor en viabilidad técnica de las {len(top_idon)}</b>:
    <span class="num">{es(a['tecnica'], 1)}</span> (la cifra de la ficha de la web) frente a <span class="num">{es(mad['tecnica'], 1)}</span> de Madrid. Las tres están en la clase alta.</p>
   </article>
   <article class="panel" data-paso="3">
    <h2>En la clase alta, A Coruña es la que más dinero deja</h2>
    <p class="medida">VAN a {anos} años de las {len(alta)} provincias de clase alta, en el orden de la web</p>
    {svg_van}
    <p class="nota">Todas tienen la misma inversión ({meur(pc['capex_eur'], 0)}) y el mismo alquiler: <b>lo que cambia es la luz que gasta el CPD</b>.</p>
   </article>
  </div>
  <div class="fila fila-2">
   <article class="panel" data-paso="4">
    <h2>Más frío, menos luz para refrigerar</h2>
    <p class="medida">Temperatura media (°C) y VAN (M€) de las {len(col['filas'])} provincias</p>
    {svg_clima}
    <p class="nota">La más fría de la clase alta: <b>{es(a['temp'], 1)} °C, PUE {es(a['pue'], 3)} y {es(a['free_cooling'])} h de free cooling</b>. Cada °C más quita {es(-pendiente_temp, 2)} M€ de VAN.</p>
   </article>
   <article class="panel" data-paso="5">
    <h2>Aunque suba o baje la luz, sigue la 1.ª de las {len(alta)}</h2>
    <p class="medida">VAN de A Coruña (M€) con cada precio real de la luz (€/MWh)</p>
    {svg_luz}
    <p class="nota">El precio es el mismo en toda la península: con los {len(puntos)} precios, A Coruña tiene <b>el mayor VAN de las {len(alta)}</b>. Cada €/MWh le quita {es(-pendiente_luz, 2)} M€.</p>
   </article>
   <article class="panel" data-paso="6">
    <h2>Campus de IA ({es(ia['ficha']['potencia_ti_mw'])}&nbsp;MW): también la 1.ª</h2>
    <p class="medida">Las {len(topes)} con más idoneidad para IA, en orden</p>
    {svg_ia}
    <ul class="grupos">
     <li>{marca('sin_red')}<span><b>{len(sin_red)} sin red suficiente:</b> {nombres(sin_red)}</span></li>
     <li>{marca('sin_obra')}<span><b>{len(sin_obra)} sin mano de obra:</b> {nombres(sin_obra)}</span></li>
     <li class="pasa">{marca('pasa')}<span><b>{len(pasan)} con las dos:</b> A Coruña (VAN {meur(a_ia['van'], 1)}) y {e(otra['nombre'])} ({meur(otra['van'], 1)})</span></li>
    </ul>
   </article>
  </div>
 </section>
 <footer class="pie">
  <span>Datos reales de 12 meses hasta {e(pub['mes_referencia'])} · publicación del mapa {e(version['version'])} · cifras recalculadas con el código del proyecto · detalle en Por_que_A_Coruna.pdf</span>
  <span class="controles"><span><kbd>{FLECHA['derecha']}</kbd> siguiente</span><span><kbd>{FLECHA['izquierda']}</kbd> atrás</span><span><kbd>A</kbd> todo</span><span id="contador">1 / 8</span></span>
 </footer>
</main>"""
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>Por qué A Coruña sale la primera · Proyecto 3</title><style>{estilo}</style></head>'
            f'<body>{cuerpo}<script>{GUION}</script></body></html>')


def main() -> None:
    SALIDA.write_text(pagina(datos.reunir()), encoding="utf-8")
    print(f"{SALIDA.relative_to(datos.RAIZ)}  {SALIDA.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
