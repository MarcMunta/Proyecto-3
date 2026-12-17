"""Crea la diapositiva «Cómo puntúa el mapa»: un HTML de 1920 × 1080 para presentar.

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe docs\\presentacion\\arquitectura\\resumen.py

Es la diapositiva «Arquitectura del scoring» rehecha con el estilo de las nuestras (``a-coruna`` y ``capas-y-limpieza``)
y corregida con el código del proyecto:
- los filtros son los de ``cpd.scoring.aplicar_filtros_detallados`` (red, latencia y agua descartan; sismo, calor y suelo
  ponen condiciones; inundable, Red Natura y subestación no tienen dato por provincia);
- el 0-100 se calcula por indicador y el bloque es la media de sus indicadores (no «la mejor provincia saca 100 en cada
  bloque»);
- la clase también baja a «baja» si falta red o mano de obra, y los tercios se hacen por idoneidad.
Lee y comprueba las cifras con ``datos.reunir()`` y escribe ``diapositiva_arquitectura.html``, que se abre con doble clic
y no necesita internet (las letras van dentro). → o espacio muestran el bloque siguiente, ← vuelve, A lo enseña todo e
Inicio vuelve al principio.
"""
from __future__ import annotations

import base64
import sys
from pathlib import Path
from typing import Any

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA))

import datos  # noqa: E402
from datos import e, num, pct  # noqa: E402

SALIDA = CARPETA / "diapositiva_arquitectura.html"
FUENTES = datos.RAIZ / "frontend" / "node_modules" / "@fontsource-variable"

# Colores del mapa web (frontend/src/styles.css y model/colores.ts).
CLASE = {"alta": "#40b97a", "media": "#dcbc55", "baja": "#e47b2f", "no_rentable": "#b8383f"}
NOMBRE_CLASE = {"alta": "alta", "media": "media", "baja": "baja", "no_rentable": "descartada"}
# Huecos 1-4 de la paleta categórica oscura (validada sobre #111214). Azul = técnica y energía; naranja = cerca de la gente
# (demanda, conectividad); ámbar = mercado y talento; verde azulado = red ya otorgada. Siempre van con su nombre escrito al lado.
AZUL, NARANJA, VERDE, AMBAR = "#338ced", "#e76624", "#00a888", "#d28e05"
CONTEXTO = "#3a3d43"


def svg(ancho: float, alto: float, etiqueta: str, cuerpo: str) -> str:
    """SVG a tamaño real (1 unidad = 1 px de la diapositiva)."""
    return (f'<svg class="grafico" width="{ancho:.0f}" height="{alto:.0f}" viewBox="0 0 {ancho:.0f} {alto:.0f}" role="img" '
            f'aria-label="{e(etiqueta)}">{cuerpo}</svg>')


def t(x: float, y: float, contenido: str, clase: str = "", ancla: str = "start", color: str = "") -> str:
    """Texto de un SVG centrado en vertical en y."""
    relleno = f' fill="{color}"' if color else ""
    return (f'<text x="{x:.1f}" y="{y:.1f}" class="{clase}" text-anchor="{ancla}" dominant-baseline="central"{relleno}>'
            f'{e(contenido)}</text>')


def _separar(posiciones: list[float], hueco: float) -> list[float]:
    """Mueve etiquetas en vertical lo justo para que no se pisen (mantiene el orden)."""
    orden = sorted(range(len(posiciones)), key=lambda i: posiciones[i])
    salida = list(posiciones)
    for a, b in zip(orden, orden[1:]):
        if salida[b] - salida[a] < hueco:
            salida[b] = salida[a] + hueco
    return salida


# ---------------------------------------------------------------------------------------------------------------------
# Piezas
# ---------------------------------------------------------------------------------------------------------------------

def orden_bloques(d: dict[str, Any]) -> list[dict[str, Any]]:
    """Bloques de lo que más peso gana de edge a campus de IA a lo que más pierde."""
    peso = {t["id"]: t["pesos"] for t in d["tipos"]}
    return sorted(d["bloques"], key=lambda b: -(peso["ia"][b["id"]] - peso["edge"][b["id"]]))


def _sale_de(b: dict[str, Any]) -> tuple[str, str]:
    """Texto y clase CSS de «de dónde sale» un bloque."""
    if "renovable" in b["modelos"]:
        return "2 modelos + red", "modelo"
    if "operacion" in b["modelos"]:
        return "fórmulas (PUE)", "formula"
    return "datos", ""


def mapa_pesos(d: dict[str, Any]) -> str:
    """Mapa de calor: peso de cada bloque (filas) en cada tipo de CPD (columnas), con de dónde sale cada bloque."""
    tipos = d["tipos"]
    maximo = max(w for t in tipos for w in t["pesos"].values())
    celdas = ['<div class="cab"></div>']
    celdas += [f'<div class="cab">{e(t["nombre"])}<small>{num(t["potencia_mw"])} MW</small></div>' for t in tipos]
    celdas.append('<div class="cab izq">Sale de</div>')
    for b in orden_bloques(d):
        con = sum(i["con_datos"] for i in b["indicadores"])
        celdas.append(f'<div class="nom">{e(b["nombre"])}<small title="indicadores con dato por provincia">'
                      f'{con}/{len(b["indicadores"])}</small></div>')
        for t in tipos:
            w = t["pesos"][b["id"]]
            a = 0.07 + 0.78 * w / maximo
            fuerte = " fuerte" if a >= 0.45 else ""
            celdas.append(f'<div class="celda{fuerte}" style="--a:{a:.2f}">{num(w * 100)}</div>')
        texto, clase = _sale_de(b)
        celdas.append(f'<div class="sale {clase}">{e(texto)}</div>')
    return f'<div class="pesos" role="table" aria-label="Peso de cada bloque por tipo de CPD">{"".join(celdas)}</div>'


def grafico_pendiente(d: dict[str, Any], ancho: int = 404, alto: int = 342) -> str:
    """Pendiente: cómo cambia el peso de cada bloque de edge a campus de IA. Tres resaltados, el resto en gris."""
    tipos = d["tipos"]
    resaltar = {"energia": AZUL, "conectividad": NARANJA, "mercado_talento": AMBAR}
    izq, der, arriba, abajo = 34, 118, 14, 50
    xs = [izq + i * (ancho - izq - der) / (len(tipos) - 1) for i in range(len(tipos))]
    tope = max(w for t in tipos for w in t["pesos"].values()) * 100
    tope = 5 * round(tope / 5 + 0.5)
    y = lambda v: arriba + (alto - arriba - abajo) * (1 - v / tope)  # noqa: E731
    cuerpo = [f'<line x1="{izq}" x2="{xs[-1]}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="base"/>']
    for x in xs:
        cuerpo.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{arriba}" y2="{y(0):.1f}" class="rejilla"/>')
    nombres = {b["id"]: b["nombre"] for b in d["bloques"]}
    for bid in [b for b in nombres if b not in resaltar] + list(resaltar):
        vals = [t["pesos"][bid] * 100 for t in tipos]
        puntos = " ".join(f"{x:.1f},{y(v):.1f}" for x, v in zip(xs, vals))
        color, grosor = resaltar.get(bid, CONTEXTO), (2.5 if bid in resaltar else 1.5)
        cuerpo.append(f'<polyline points="{puntos}" fill="none" stroke="{color}" stroke-width="{grosor}" '
                      f'stroke-linejoin="round" stroke-linecap="round"/>')
        if bid in resaltar:
            cuerpo += [f'<circle cx="{x:.1f}" cy="{y(v):.1f}" r="4.5" fill="{color}" stroke="#111214" stroke-width="2"/>'
                       for x, v in zip(xs, vals)]
    # Etiquetas: valor de edge a la izquierda; nombre y valor del campus de IA a la derecha, sin pisarse.
    ids = list(resaltar)
    ys_izq = _separar([y(tipos[0]["pesos"][b] * 100) for b in ids], 18)
    ys_der = _separar([y(tipos[-1]["pesos"][b] * 100) for b in ids], 19)
    for b, yi, yd in zip(ids, ys_izq, ys_der):
        cuerpo.append(t(xs[0] - 10, yi, num(tipos[0]["pesos"][b] * 100), "valor-ac", "end"))
        cuerpo.append(f'<text x="{xs[-1] + 12:.1f}" y="{yd:.1f}" dominant-baseline="central" class="eje-peq">'
                      f'<tspan class="valor-ac">{num(tipos[-1]["pesos"][b] * 100)} %</tspan>'
                      f'<tspan dx="7">{e(nombres[b].split(" y ")[0].lower())}</tspan></text>')
    for x, tp in zip(xs, tipos):
        cuerpo.append(t(x, alto - abajo + 18, tp["nombre"], "tic-texto", "middle"))
        cuerpo.append(t(x, alto - abajo + 36, f'{num(tp["potencia_mw"])} MW', "tic", "middle"))
    return svg(ancho, alto, "Peso de energía, conectividad y mercado de edge a campus de IA", "".join(cuerpo))


def grafico_idoneidad(d: dict[str, Any], ancho: int = 560, alto: int = 184) -> str:
    """Barras 100 %: qué parte de la idoneidad es demanda, red otorgada y viabilidad técnica en cada tipo."""
    etiqueta, alto_barra, paso = 132, 32, 45
    largo = ancho - etiqueta
    cuerpo = []
    for k, tp in enumerate(d["tipos"]):
        y0 = 6 + k * paso
        cuerpo.append(t(0, y0 + alto_barra / 2, tp["nombre"], "eje"))
        x = etiqueta
        partes = [("demanda", tp["peso_demanda"], NARANJA), ("red", tp["peso_red"], VERDE), ("técnica", tp["peso_tecnica"], AZUL)]
        partes = [p for p in partes if p[1] > 0]
        for i, (nombre, w, color) in enumerate(partes):
            ancho_parte = largo * w - (2 if i < len(partes) - 1 else 0)
            cuerpo.append(f'<rect x="{x:.1f}" y="{y0}" width="{ancho_parte:.1f}" height="{alto_barra}" rx="4" fill="{color}"/>')
            if ancho_parte > 120:
                cuerpo.append(t(x + 12, y0 + alto_barra / 2, f"{pct(w * 100)} {nombre}", "dentro"))
            else:
                cuerpo.append(t(x + ancho_parte / 2, y0 + alto_barra / 2, pct(w * 100), "dentro-peq", "middle"))
            x += largo * w
    return svg(ancho, alto, "Reparto de la idoneidad por tipo de CPD", "".join(cuerpo))


def grafico_ranking(d: dict[str, Any], ancho: int = 524, alto: int = 240) -> str:
    """Puntos: las provincias con más idoneidad que A Coruña (campus de IA) y la clase que les queda."""
    ej = d["ejemplos"][datos.TIPO_EJEMPLO]
    filas = d["por_delante"] + [{"provincia": "A Coruña", "idoneidad": ej["idoneidad"], "clase": ej["clase"], "motivo": ""}]
    nombre, motivo, arriba, paso = 104, 132, 2, 21
    x0, x1 = nombre + 14, ancho - motivo - 10
    lo = 5 * int(min(f["idoneidad"] for f in filas) // 5)
    hi = 5 * int(max(f["idoneidad"] for f in filas) // 5 + 1)
    x = lambda v: x0 + (x1 - x0) * (v - lo) / (hi - lo)  # noqa: E731
    fondo = arriba + paso * len(filas)
    cuerpo = []
    for v in range(lo, hi + 1, 5):
        cuerpo.append(f'<line x1="{x(v):.1f}" x2="{x(v):.1f}" y1="{arriba - 4}" y2="{fondo}" class="rejilla"/>')
        cuerpo.append(t(x(v), fondo + 14, num(v), "tic", "middle"))
    for k, f in enumerate(filas):
        yc = arriba + paso * k + paso / 2
        es_ej = f["provincia"] == "A Coruña"
        if es_ej:
            cuerpo.append(f'<rect x="-6" y="{yc - paso / 2 + 1:.1f}" width="{ancho + 6}" height="{paso - 2}" rx="4" fill="#1b2230"/>')
        cuerpo.append(t(0, yc, f["provincia"], "eje-ac" if es_ej else "eje-peq"))
        cuerpo.append(f'<line x1="{x0}" x2="{x(f["idoneidad"]):.1f}" y1="{yc:.1f}" y2="{yc:.1f}" stroke="#2c2f35" stroke-width="2"/>')
        cuerpo.append(f'<circle cx="{x(f["idoneidad"]):.1f}" cy="{yc:.1f}" r="5.5" fill="{CLASE[f["clase"]]}" '
                      f'stroke="#111214" stroke-width="2"/>')
        cuerpo.append(t(x(f["idoneidad"]) + 11, yc, num(f["idoneidad"], 1), "tic"))
        causa = {"red": "sin red", "obra": "sin obreros", "tercio": ""}.get(f["motivo"], "")
        texto = NOMBRE_CLASE[f["clase"]] + (f": {causa}" if causa else "")
        cuerpo.append(f'<circle cx="{ancho - motivo + 6}" cy="{yc:.1f}" r="4.5" fill="{CLASE[f["clase"]]}"/>')
        cuerpo.append(t(ancho - motivo + 17, yc, texto, "eje-ac" if es_ej else "eje-peq"))
    return svg(ancho, alto, "Provincias con más idoneidad que A Coruña en el campus de IA y su clase", "".join(cuerpo))


# ---------------------------------------------------------------------------------------------------------------------
# Página
# ---------------------------------------------------------------------------------------------------------------------

FLECHA = {  # iconos de las teclas, dibujados (la letra no trae flechas)
    "derecha": '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M2 7h9M7.5 3.5 11 7l-3.5 3.5" '
               'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "izquierda": '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M12 7H3M6.5 3.5 3 7l3.5 3.5" '
                 'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}

ESTILO = """
__FUENTES__
:root { --suelo: #111214; --linea: #26282c; --texto: #f1ecdf; --texto-2: #b6b0a3; --texto-3: #8f8a80;
  --ac: #3987e5; --ac-texto: #6aa7f0; --rojo: #eb6263;
  --alta: #40b97a; --media: #dcbc55; --baja: #e47b2f; --descartada: #b8383f;
  --f-texto: "Archivo P3", "Archivo Variable", "Segoe UI", system-ui, sans-serif;
  --f-num: "Martian Mono P3", "Martian Mono Variable", "Cascadia Mono", Consolas, monospace;
  --suave: cubic-bezier(0.16, 1, 0.3, 1); --escala: 1; }
* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; background: #0b0c0d; overflow: hidden; }
body { font-family: var(--f-texto); color: var(--texto); -webkit-font-smoothing: antialiased; font-kerning: normal; }
::selection { background: rgba(57, 135, 229, 0.38); color: var(--texto); }
.escenario { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; background: var(--suelo);
  transform: translate(-50%, -50%) scale(var(--escala)); transform-origin: center;
  display: grid; grid-template-columns: 500px 1fr; column-gap: 80px; padding: 64px 80px 84px; cursor: default; }
h1, h2, h3, p, ol, ul { margin: 0; }
h1 { font-size: 64px; line-height: 1.03; font-weight: 720; letter-spacing: -0.025em; text-wrap: balance; }
.ac { color: var(--ac-texto); }
.respuesta { margin-top: 22px; font-size: 23px; line-height: 1.42; color: var(--texto-2); text-wrap: pretty; }
.respuesta b { color: var(--texto); font-weight: 600; }
.izquierda { display: flex; flex-direction: column; min-height: 0; }
.izquierda h2 { font-size: 23px; font-weight: 640; letter-spacing: -0.005em; }
.cadena { margin-top: 34px; }
.cadena ol { list-style: none; padding: 0; margin-top: 16px; }
.cadena li { position: relative; padding-left: 42px; height: 64px; }
.cadena li::before { content: ""; position: absolute; left: 6px; top: 9px; width: 14px; height: 14px; border-radius: 50%;
  border: 2px solid var(--texto-3); background: var(--suelo); z-index: 1; }
.cadena li:not(:last-child)::after { content: ""; position: absolute; left: 13px; top: 25px; height: 46px; width: 2px;
  background: var(--linea); }
.cadena li.final::before { background: var(--ac); border-color: var(--ac); width: 18px; height: 18px; left: 4px; top: 7px; }
.cadena .que { display: block; font-size: 16px; color: var(--texto-3); line-height: 1.2; }
.cadena .que code { font-size: 14px; color: var(--texto-3); }
.cadena .palabra { font-size: 26px; font-weight: 650; line-height: 1.45; color: var(--texto); }
.cadena .detalle { font-size: 17px; color: var(--texto-2); margin-left: 12px; }
.cadena li.final .palabra { color: var(--ac-texto); font-size: 30px; font-weight: 720; }
.clases { display: inline-flex; gap: 12px; margin-left: 14px; font-size: 15.5px; color: var(--texto-2); vertical-align: 3px; }
.clases span { display: inline-flex; align-items: center; gap: 5px; }
.clases i { width: 10px; height: 10px; border-radius: 50%; background: var(--c); display: inline-block; }
.debiles { margin-top: auto; }
.debiles ul { list-style: none; padding: 0; margin-top: 10px; }
.debiles li { font-size: 16.5px; line-height: 1.4; color: var(--texto-2); padding: 7px 0 7px 18px; position: relative;
  border-top: 1px solid var(--linea); text-wrap: pretty; }
.debiles li::before { content: ""; position: absolute; left: 0; top: 16px; width: 7px; height: 7px; background: var(--texto-3);
  border-radius: 1px; }
.debiles li b { color: var(--texto); font-weight: 600; }
.derecha { display: grid; grid-template-rows: auto 1fr; row-gap: 46px; min-height: 0; }
.fila { display: grid; min-height: 0; column-gap: 60px; }
.fila-1 { grid-template-columns: 1fr 404px; column-gap: 52px; }
.fila-2 { grid-template-columns: 1fr 524px; }
.panel { display: flex; flex-direction: column; min-width: 0; min-height: 0; padding-top: 18px; border-top: 1px solid var(--linea); }
.panel h2 { font-size: 23px; line-height: 1.22; font-weight: 640; letter-spacing: -0.008em; text-wrap: balance; }
.panel .medida { margin-top: 6px; font-size: 15.5px; color: var(--texto-3); line-height: 1.35; }
.panel .medida code { font-family: var(--f-num); font-size: 13.5px; color: var(--texto-2); }
.panel .grafico { display: block; margin-top: 14px; overflow: visible; flex: none; }
.panel .nota { margin-top: auto; padding-top: 12px; font-size: 16px; line-height: 1.42; color: var(--texto-2); text-wrap: pretty; }
.panel .nota b { color: var(--texto); font-weight: 600; }
.panel .nota code { font-size: 14px; }
code { font-family: var(--f-num); font-size: 0.86em; color: var(--texto); letter-spacing: -0.02em; }
.pesos { display: grid; grid-template-columns: 206px repeat(4, 1fr) 150px; gap: 3px; margin-top: 14px; }
.pesos .cab { font-size: 15px; font-weight: 650; color: var(--texto); text-align: center; line-height: 1.1; padding-bottom: 7px;
  align-self: end; }
.pesos .cab small { display: block; font-family: var(--f-num); font-size: 12px; font-weight: 400; color: var(--texto-3); margin-top: 4px; }
.pesos .cab.izq { text-align: left; padding-left: 14px; font-weight: 500; color: var(--texto-3); font-size: 14px; }
.pesos .nom { height: 34px; display: flex; align-items: center; justify-content: space-between; padding-right: 12px;
  font-size: 16.5px; color: var(--texto); }
.pesos .nom small { font-family: var(--f-num); font-size: 12px; color: var(--texto-3); }
.pesos .celda { height: 34px; display: flex; align-items: center; justify-content: center; border-radius: 4px;
  background: rgb(57 135 229 / var(--a)); font-family: var(--f-num); font-size: 15.5px; color: var(--texto-2);
  font-variant-numeric: tabular-nums; letter-spacing: -0.02em; }
.pesos .celda.fuerte { color: #fff; font-weight: 600; }
.pesos .sale { display: flex; align-items: center; padding-left: 14px; font-size: 14.5px; color: var(--texto-3); }
.pesos .sale.modelo, .pesos .sale.formula { color: var(--texto); }
.pesos .sale.modelo::before, .pesos .sale.formula::before { content: ""; flex: none; width: 9px; height: 9px; margin-right: 8px;
  border: 2px solid var(--texto-2); border-radius: 50%; }
.pesos .sale.modelo::before { background: var(--texto-2); }
.leyenda { display: flex; flex-wrap: wrap; gap: 6px 20px; margin-top: 8px; font-size: 14.5px; color: var(--texto-2); }
.leyenda span { display: inline-flex; align-items: center; gap: 7px; }
.leyenda i { width: 13px; height: 13px; border-radius: 3px; display: inline-block; }
.leyenda i.circulo { border-radius: 50%; width: 10px; height: 10px; border: 2px solid var(--texto-2); }
.leyenda i.circulo.lleno { background: var(--texto-2); }
.ecuacion { margin-top: 12px; font-family: var(--f-num); font-size: 15px; color: var(--texto-2); letter-spacing: -0.02em; }
.ecuacion b { color: var(--texto); font-weight: 600; }
svg text { font-family: var(--f-texto); }
svg .rejilla { stroke: #24262a; stroke-width: 1; }
svg .base { stroke: #3a3d43; stroke-width: 1.4; }
svg .eje { font-size: 16px; fill: var(--texto); }
svg .eje-peq { font-size: 14.5px; fill: var(--texto-2); }
svg .eje-ac { font-size: 14.5px; fill: var(--texto); font-weight: 700; }
svg .valor-ac, svg .tic { font-family: var(--f-num); letter-spacing: -0.02em; }
svg .valor-ac { font-size: 14px; fill: var(--texto); font-weight: 600; }
svg .dentro { font-size: 14px; fill: #fff; font-weight: 650; }
svg .dentro-peq { font-size: 12.5px; fill: #fff; font-weight: 650; }
svg .tic { font-size: 12.5px; fill: var(--texto-3); }
svg .tic-texto { font-size: 13.5px; fill: var(--texto-2); }
.pie { position: absolute; left: 80px; right: 80px; bottom: 30px; display: flex; justify-content: space-between;
  align-items: center; font-size: 14px; color: var(--texto-3); }
.controles { display: flex; align-items: center; gap: 18px; }
.controles span { display: inline-flex; align-items: center; gap: 6px; }
kbd { display: inline-flex; align-items: center; justify-content: center; min-width: 26px; height: 24px; padding: 0 6px;
  border: 1px solid #3a3d43; border-bottom-width: 2px; border-radius: 5px; font-family: var(--f-num); font-size: 12px;
  color: var(--texto-2); background: #17181b; }
.contador { font-family: var(--f-num); font-size: 15px; color: var(--texto-2); min-width: 120px; text-align: right; }
[data-paso] { opacity: 0; transform: translateY(14px); filter: blur(6px);
  transition: opacity 0.7s var(--suave), transform 0.7s var(--suave), filter 0.7s var(--suave); }
[data-paso].visible { opacity: 1; transform: none; filter: none; }
[data-paso].visible.atras { opacity: 0.4; }
@media (prefers-reduced-motion: reduce) {
  [data-paso] { transform: none; filter: none; transition: opacity 0.2s linear; }
}
@page { size: 1920px 1080px; margin: 0; }
@media print {
  html, body { overflow: visible; height: auto; background: var(--suelo); }
  .escenario { position: relative; left: 0; top: 0; transform: none; }
  [data-paso] { opacity: 1 !important; transform: none !important; filter: none !important; }
  .controles { display: none; }
}
"""

GUION = """
(() => {
  const pasos = [...document.querySelectorAll('[data-paso]')];
  const total = Math.max(...pasos.map(p => +p.dataset.paso)) + 1;
  let actual = 0, todo = false;
  const escalar = () => document.documentElement.style.setProperty('--escala',
    Math.min(innerWidth / 1920, innerHeight / 1080));
  function pintar() {
    for (const p of pasos) {
      const k = +p.dataset.paso, vis = todo || k <= actual;
      p.classList.toggle('visible', vis);
      p.classList.toggle('atras', vis && !todo && p.classList.contains('panel') && k < actual);   // lo ya explicado se apaga un poco
    }
    document.querySelector('.contador').textContent = todo ? 'todo' : `${actual + 1} de ${total}`;
    history.replaceState(null, '', '#' + (todo ? 'todo' : actual + 1));
  }
  function ir(k, verTodo = false) { actual = Math.max(0, Math.min(total - 1, k)); todo = verTodo; pintar(); }
  function siguienteBloque() { if (!todo) { if (actual === total - 1) ir(actual, true); else ir(actual + 1); } }
  function bloqueAnterior() { if (todo) ir(total - 1); else ir(actual - 1); }
  addEventListener('keydown', ev => {
    if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
    const k = ev.key;
    if (['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter'].includes(k)) siguienteBloque();
    else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(k)) bloqueAnterior();
    else if (k === 'Home') ir(0);
    else if (k === 'End' || k === 'a' || k === 'A') ir(total - 1, true);
    else return;
    ev.preventDefault();
  });
  addEventListener('click', ev => { if (!ev.target.closest('a')) siguienteBloque(); });
  addEventListener('contextmenu', ev => { ev.preventDefault(); bloqueAnterior(); });
  addEventListener('resize', escalar);
  addEventListener('beforeprint', () => ir(total - 1, true));
  escalar();
  const marca = location.hash.slice(1);
  if (marca === 'todo') ir(total - 1, true);
  else ir((parseInt(marca, 10) || 1) - 1);
})();
"""


def _fuente(carpeta: str, fichero: str, nombre: str, pesos: str) -> str:
    """@font-face con la letra del mapa web metida en el HTML (sale de frontend/node_modules, licencia OFL)."""
    ruta = FUENTES / carpeta / "files" / fichero
    if not ruta.exists():
        print(f"Aviso: falta {ruta.relative_to(datos.RAIZ)} (ejecuta «npm install» en frontend); se usará la letra del sistema.")
        return ""
    contenido = base64.b64encode(ruta.read_bytes()).decode("ascii")
    return (f"@font-face {{ font-family: '{nombre}'; font-style: normal; font-weight: {pesos}; font-display: block; "
            f"src: url(data:font/woff2;base64,{contenido}) format('woff2'); }}")


def _pie(texto: str) -> str:
    return (f'<footer class="pie"><span>{texto}</span><span class="controles"><span><kbd>{FLECHA["derecha"]}</kbd> siguiente</span>'
            f'<span><kbd>{FLECHA["izquierda"]}</kbd> atrás</span><span><kbd>A</kbd> todo</span><span class="contador"></span></span></footer>')


def diapositiva(d: dict[str, Any], pie: str) -> str:
    """La diapositiva entera."""
    tipos = {t["id"]: t for t in d["tipos"]}
    ia, col = tipos["ia"], tipos["colocation"]
    ej = d["ejemplos"]["ia"]
    delante = d["por_delante"]
    n_obra = sum(x["motivo"] == "obra" for x in delante)
    n_red = sum(x["motivo"] == "red" for x in delante)
    assert n_obra + n_red == len(delante), "Hay provincias por delante de A Coruña que no bajan por red ni por obra"
    altas = ia["altas"]
    assert altas[0]["provincia"] == "A Coruña" and ia["primera_web"] == "A Coruña"
    clases = "".join(f'<span><i style="--c:var(--{c})"></i>{c}</span>' for c in ("alta", "media", "baja", "descartada"))
    return f"""
<main class="escenario" aria-label="Cómo puntúa el mapa: el sitio ideal depende del tipo de CPD">
 <section class="izquierda">
  <div data-paso="0">
   <h1>Cómo puntúa el mapa</h1>
   <p class="respuesta">Cinco pasos, iguales para las 52 provincias. Lo que cambia con el tipo de CPD son los pesos:
   <b>uno pequeño busca gente; uno grande, energía.</b></p>
  </div>
  <div class="cadena" data-paso="1">
   <h2>De los datos al color del mapa</h2>
   <ol>
    <li><span class="que">1 · aparta lo imposible</span><span class="palabra">Filtros</span><span class="detalle">sin red, latencia o agua: fuera</span></li>
    <li><span class="que">2 · cada indicador, de 0 a 100</span><span class="palabra">8 bloques</span><span class="detalle">media de sus indicadores</span></li>
    <li><span class="que">3 · suma de bloque × peso</span><span class="palabra">Viabilidad técnica</span><span class="detalle">pesos por tipo</span></li>
    <li><span class="que">4 · técnica + demanda o red</span><span class="palabra">Idoneidad</span><span class="detalle">ordena las provincias</span></li>
    <li class="final"><span class="que">5 · tercios por idoneidad</span><span class="palabra">Clase</span><span class="clases">{clases}</span></li>
   </ol>
  </div>
  <div class="debiles" data-paso="6">
   <h2>Lo que hay que saber</h2>
   <ul>
    <li><b>De 0 a 100 por indicador, no por bloque:</b> la mejor provincia no saca siempre 100 en un bloque.</li>
    <li><b>Sin dato por provincia:</b> zona inundable, Red Natura y subestación. Quedan «pendiente de verificar».</li>
    <li><b>«Operación» son fórmulas,</b> no aprendizaje automático: PUE con la temperatura real de 12 meses.</li>
   </ul>
  </div>
 </section>
 <section class="derecha">
  <div class="fila fila-1">
   <article class="panel" data-paso="2">
    <h2>Peso de cada bloque en la viabilidad técnica (%)</h2>
    <p class="medida">De <code>config/settings.yaml</code> · de lo que más gana peso con el tamaño a lo que más pierde ·
    <code>3/4</code>: indicadores con dato</p>
    {mapa_pesos(d)}
    <div class="leyenda"><span><i class="circulo lleno"></i>previsión de modelos</span><span><i class="circulo"></i>fórmulas con la temperatura real</span>
    <span>datos: medidos, sin modelo</span></div>
   </article>
   <article class="panel" data-paso="3">
    <h2>Pequeño busca gente, grande busca energía</h2>
    <p class="medida">Peso del bloque (%), de edge a campus de IA · en gris, los otros 5</p>
    {grafico_pendiente(d)}
   </article>
  </div>
  <div class="fila fila-2">
   <article class="panel" data-paso="4">
    <h2>Idoneidad = viabilidad técnica + demanda o red</h2>
    <p class="medida">Lo que ordena las provincias y decide su color</p>
    {grafico_idoneidad(d)}
    <div class="leyenda"><span><i style="background:{NARANJA}"></i>demanda (población, escala log)</span>
    <span><i style="background:{VERDE}"></i>red ya otorgada a grandes consumos</span><span><i style="background:{AZUL}"></i>viabilidad técnica</span></div>
    <p class="nota"><b>Edge y colocation</b> venden cerca: pesa dónde vive la gente. <b>Hiperescala e IA</b> no: pesa la red
    ya concedida. Por eso, en la idoneidad, un bloque pesa su peso × la parte técnica: energía, {pct(ia['pesos']['energia'] * 100)} ×
    {num(ia['peso_tecnica'], 1)} = {pct(ia['pesos']['energia'] * ia['peso_tecnica'] * 100)} en IA y {pct(col['pesos']['energia'] * 100)} ×
    {num(col['peso_tecnica'], 1)} = {pct(col['pesos']['energia'] * col['peso_tecnica'] * 100, 1)} en colocation.</p>
   </article>
   <article class="panel" data-paso="5">
    <h2>Campus de IA: las {len(delante)} por delante, en «baja»</h2>
    <p class="medida">Idoneidad (0-100) · {n_obra} sin obreros para la obra · {n_red} sin red suficiente</p>
    {grafico_ranking(d)}
    <p class="nota"><b>A Coruña:</b> <code>{num(ia['peso_red'], 1)} × {num(ej['red'], 1)} + {num(ia['peso_tecnica'], 1)} × {num(ej['tecnica'], 1)} = {num(ej['idoneidad'], 1)}</code>.
    Alta y con el mayor VAN de las altas ({num(altas[0]['van'] / 1e6, 1)} M€): sale la 1.ª.</p>
   </article>
  </div>
 </section>
 {_pie(pie)}
</main>"""


def pagina(titulo: str, escenario: str) -> str:
    """HTML completo de la diapositiva."""
    fuentes = "\n".join(x for x in (
        _fuente("archivo", "archivo-latin-wght-normal.woff2", "Archivo P3", "100 900"),
        _fuente("martian-mono", "martian-mono-latin-wght-normal.woff2", "Martian Mono P3", "100 800"),
    ) if x)
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>{e(titulo)} · Proyecto 3</title><style>{ESTILO.replace("__FUENTES__", fuentes)}</style></head>'
            f'<body>{escenario}<script>{GUION}</script></body></html>')


def main() -> None:
    d = datos.reunir()
    pie = (f"Pesos de config/settings.yaml · cifras del mapa publicado ({e(d['mes'])}) · "
           f"detalle en Arquitectura_scoring.pdf")
    SALIDA.write_text(pagina("Cómo puntúa el mapa", diapositiva(d, pie)), encoding="utf-8")
    print(f"{SALIDA.relative_to(datos.RAIZ)}  {SALIDA.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
