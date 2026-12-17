"""Crea las diapositivas «Bronze, Silver y Gold»: dos HTML de 1920 × 1080 para presentar.

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe docs\\presentacion\\capas-y-limpieza\\resumen.py

Es el resumen de ``Capas_y_limpieza.pdf``: lee y comprueba los datos con ``generar.reunir()`` y escribe dos ficheros que
se abren con doble clic y no necesitan internet (las letras van dentro):
- ``diapositiva_1_capas.html``: qué es cada capa, un dato real que las cruza y las reglas.
- ``diapositiva_2_limpieza.html``: qué se limpió para la demanda por comunidad y para el precio de la luz de mañana.
Al presentar: → o espacio muestran el bloque siguiente; al final de la primera, → abre la segunda (tienen que estar en
la misma carpeta). ← vuelve atrás, A lo enseña todo e Inicio vuelve al principio. Mismo estilo que ``resumen_a_coruna.html``.
"""
from __future__ import annotations

import base64
import json
import sys
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA))

import generar as g  # noqa: E402
from generar import MESES, MESES_LARGOS, corta, e, mes, num, pct  # noqa: E402

SALIDA_1 = CARPETA / "diapositiva_1_capas.html"
SALIDA_2 = CARPETA / "diapositiva_2_limpieza.html"
FUENTES = g.RAIZ / "frontend" / "node_modules" / "@fontsource-variable"

# Colores del mapa web (frontend/src/styles.css), los mismos que la diapositiva de A Coruña.
SUELO, LINEA = "#111214", "#26282c"
TEXTO, TEXTO_2, TEXTO_3 = "#f1ecdf", "#b6b0a3", "#8f8a80"
AZUL, CONTEXTO = "#3987e5", "#62656c"
# Capas: tonos metálicos para fondo oscuro. Siempre van con su nombre escrito al lado, así que el color no es la única pista.
BRONCE, PLATA, ORO = "#c98a4f", "#a9b3bf", "#d6aa2c"
APARTADO = "#eb6263"  # rojo de la paleta de la web: dato que no entra al modelo
VENTAJA = "#e76624"   # naranja: el tiempo real de mañana, la ventaja que se vigila
# Motivos del registro de calidad: huecos 1 a 4 de la paleta categórica oscura (validate_palette.js, todo PASS sobre #111214).
MOTIVOS = {
    "cociente interanual fuera de [0.6, 1.6]": ("Salto imposible frente al año anterior", "#338ced"),
    "fallo de la fuente en el mes": ("Fallo de la fuente en el mes", "#e76624"),
    "demanda ≤ 0": ("Demanda negativa", "#00a888"),
    "mes en curso (incompleto)": ("Mes sin terminar", "#d28e05"),
}


def svg(ancho: float, alto: float, etiqueta: str, cuerpo: str) -> str:
    """SVG a tamaño real (1 unidad = 1 px de la diapositiva)."""
    return (f'<svg class="grafico" width="{ancho:.0f}" height="{alto:.0f}" viewBox="0 0 {ancho:.0f} {alto:.0f}" role="img" '
            f'aria-label="{e(etiqueta)}">{cuerpo}</svg>')


def t(x: float, y: float, contenido: str, clase: str = "", ancla: str = "start") -> str:
    """Texto de un SVG centrado en vertical en y."""
    return (f'<text x="{x:.1f}" y="{y:.1f}" class="{clase}" text-anchor="{ancla}" dominant-baseline="central">'
            f'{e(contenido)}</text>')


def r(*ids: str) -> str:
    """Etiqueta de regla del proyecto (R-1…R-21), como en docs/metodologia/04_Reglas_de_datos.md."""
    return "".join(f'<span class="regla">{e(i)}</span>' for i in ids)


# ---------------------------------------------------------------------------------------------------------------------
# Gráficos (SVG dibujado a mano para que se vea nítido a 1920 × 1080)
# ---------------------------------------------------------------------------------------------------------------------

def grafico_madrid(dem: dict, ancho: int = 640, alto: int = 214) -> str:
    """Demanda mensual de Madrid en GWh desde 2023, con los meses apartados en rojo."""
    s = dem["silver"]
    s = s[(s["codigo_ccaa"] == g.MADRID) & (s["fecha"] >= "2023-01-01")].sort_values("fecha")
    apartados = set(dem["ejemplo"]["todos"]["mes"])
    meses = list(s["fecha"])
    gwh = s.set_index("fecha")["demanda_mwh"] / 1e3
    izq, der, arr, aba = 52, 250, 10, 26
    tope = 3000
    x = lambda i: izq + i / (len(meses) - 1) * (ancho - izq - der)  # noqa: E731
    y = lambda v: arr + (1 - v / tope) * (alto - arr - aba)  # noqa: E731
    partes = []
    for v in (0, 1000, 2000, 3000):
        partes.append(f'<line x1="{izq}" x2="{ancho - der}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="rejilla"/>')
        partes.append(t(izq - 8, y(v), num(v), "tic", "end"))
    for i, m in enumerate(meses):
        if m.month == 1:
            partes.append(t(x(i), alto - 10, str(m.year), "tic-texto", "middle"))
    validos = [i for i, m in enumerate(meses) if m not in apartados]
    tramos, tramo = [], []
    for i in range(len(meses)):
        if i in validos:
            tramo.append(i)
        elif tramo:
            tramos, tramo = tramos + [tramo], []
    tramos += [tramo] if tramo else []
    for tr in tramos:
        puntos = " ".join(f"{x(i):.1f},{y(gwh.iloc[i]):.1f}" for i in tr)
        partes.append(f'<polyline points="{puntos}" fill="none" stroke="{TEXTO_2}" stroke-width="2.4" stroke-linejoin="round"/>')
    rojos = [i for i, m in enumerate(meses) if m in apartados]
    for i in rojos:
        partes.append(f'<circle cx="{x(i):.1f}" cy="{y(gwh.iloc[i]):.1f}" r="6" fill="{APARTADO}" stroke="{SUELO}" stroke-width="2"/>')
    if rojos:
        i0 = rojos[-1]
        normal = gwh[[m for m in meses if m.month == meses[rojos[0]].month and m not in apartados]].iloc[-1]
        xa, ya = x(i0) + 18, y(gwh.iloc[i0])
        partes.append(t(xa, ya - 62, f"{MESES[meses[rojos[0]].month - 1]} y {MESES[meses[i0].month - 1]} {meses[i0].year}:",
                        "valor-rojo"))
        partes.append(t(xa, ya - 42, f"{num(gwh.iloc[rojos[0]])} y {num(gwh.iloc[i0])} GWh", "valor-rojo"))
        partes.append(t(xa, ya - 20, f"un {MESES_LARGOS[meses[rojos[0]].month - 1]} normal:", "nota-svg"))
        partes.append(t(xa, ya - 2, f"unos {num(round(normal, -2))} GWh", "nota-svg"))
    return svg(ancho, alto, "Demanda mensual de Madrid con los meses apartados", "".join(partes))


def grafico_apartados(reg: pd.DataFrame, ancho: int = 546, alto: int = 176) -> str:
    """Meses de demanda apartados por mes, apilados por motivo."""
    meses = list(pd.date_range(reg["mes"].min() - pd.DateOffset(months=3), reg["mes"].max(), freq="MS"))
    cuenta = reg.groupby(["mes", "motivo"]).size()
    tope = max(reg.groupby("mes").size().max(), 1)
    izq, der, arr, aba = 8, 8, 24, 40
    paso = (ancho - izq - der) / len(meses)
    barra = paso * 0.62
    y = lambda v: arr + (1 - v / tope) * (alto - arr - aba)  # noqa: E731
    partes = [f'<line x1="{izq}" x2="{ancho - der}" y1="{y(0):.1f}" y2="{y(0):.1f}" class="base"/>']
    for j, m in enumerate(meses):
        xc = izq + paso * (j + 0.5)
        base = 0
        for motivo, (_, color) in MOTIVOS.items():
            n = int(cuenta.get((m, motivo), 0))
            if n:
                y0, y1 = y(base), y(base + n)
                alto_seg = max(y0 - y1 - 2, 1)  # 2 px de hueco entre trozos
                partes.append(f'<rect x="{xc - barra / 2:.1f}" y="{y1:.1f}" width="{barra:.1f}" height="{alto_seg:.1f}" rx="2" fill="{color}"/>')
                base += n
        if base:
            partes.append(t(xc, y(base) - 12, str(base), "valor-ac", "middle"))
        partes.append(t(xc, alto - 28, MESES[m.month - 1], "tic", "middle"))
        if j == 0 or m.month == 1:
            partes.append(t(xc, alto - 10, str(m.year), "tic-texto", "middle"))
    return svg(ancho, alto, "Meses de demanda apartados, por mes y motivo", "".join(partes))


def grafico_cuartos(pre: dict, ancho: int = 546, alto: int = 168) -> str:
    """Los precios de un día tal como llegan (Bronze) y su media, que es lo que guarda Silver."""
    ej = pre["ejemplo"]
    v = ej["valores"]["value"].to_numpy()
    n = len(v)
    tope = 250 if v.max() < 240 else float(v.max()) * 1.08
    izq, der, arr, aba = 44, 140, 8, 26
    paso = (ancho - izq - der) / n
    y = lambda val: arr + (1 - val / tope) * (alto - arr - aba)  # noqa: E731
    partes = []
    for val in (0, 100, 200):
        partes.append(f'<line x1="{izq}" x2="{ancho - der}" y1="{y(val):.1f}" y2="{y(val):.1f}" class="rejilla"/>')
        partes.append(t(izq - 8, y(val), num(val), "tic", "end"))
    for i, val in enumerate(v):
        partes.append(f'<rect x="{izq + i * paso + 0.4:.2f}" y="{y(val):.1f}" width="{paso * 0.7:.2f}" '
                      f'height="{y(0) - y(val):.1f}" fill="{BRONCE}"/>')
    for h in (0, 6, 12, 18, 24):
        partes.append(t(izq + h * n / 24 * paso, alto - 10, f"{h} h", "tic-texto", "middle"))
    ym = y(ej["media"])
    partes.append(f'<line x1="{izq}" x2="{ancho - der + 6}" y1="{ym:.1f}" y2="{ym:.1f}" stroke="{TEXTO}" stroke-width="2.4" '
                  f'stroke-dasharray="8 5"/>')
    partes.append(t(ancho - der + 14, ym - 11, "media del día", "eje-peq"))
    partes.append(t(ancho - der + 14, ym + 11, f"{num(ej['media'], 2)} €/MWh", "valor-ac"))
    return svg(ancho, alto, "Precios de un día y su media", "".join(partes))


def grafico_que_sabe_hoy(ancho: int = 354, alto: int = 238) -> str:
    """Hasta dónde conoce el modelo cada dato el día de hoy, para prever el precio de mañana."""
    columnas = ["antes", "ayer", "hoy", "mañana"]
    filas = [  # (dato, primera columna, última columna, color)
        ("Precio de la luz", 0, 2, AZUL), ("Precio del gas", 0, 1, AZUL), ("Tiempo", 0, 1, AZUL),
        ("Mezcla (−2 meses)", 0, 0, AZUL), ("Calendario", 3, 3, AZUL), ("Tiempo de mañana", 3, 3, VENTAJA),
    ]
    izq, arriba, alto_f = 136, 26, 27
    ancho_c = (ancho - izq) / len(columnas)
    partes = []
    for j, c in enumerate(columnas):
        partes.append(t(izq + (j + 0.5) * ancho_c, 10, c, "eje-ac" if c in ("hoy", "mañana") else "tic-texto", "middle"))
    xl = izq + 3 * ancho_c
    partes.append(f'<line x1="{xl:.1f}" x2="{xl:.1f}" y1="{arriba - 4}" y2="{arriba + alto_f * len(filas) + 30}" '
                  f'stroke="{TEXTO_3}" stroke-dasharray="4 4"/>')
    for i, (nombre, ini, fin, color) in enumerate(filas):
        yc = arriba + i * alto_f + alto_f / 2
        partes.append(t(izq - 10, yc, nombre, "eje-peq", "end"))
        x0 = izq + ini * ancho_c + 3
        x1 = izq + (fin + 1) * ancho_c - 3
        if ini == fin == 0:  # la mezcla se conoce hasta hace dos meses: media columna
            x1 = izq + ancho_c * 0.55
        partes.append(f'<rect x="{x0:.1f}" y="{yc - 8:.1f}" width="{x1 - x0:.1f}" height="16" rx="3" fill="{color}"/>')
    yo = arriba + alto_f * len(filas) + 8
    partes.append(f'<rect x="{xl + 3:.1f}" y="{yo}" width="{ancho_c - 6:.1f}" height="24" rx="4" fill="{TEXTO}"/>'
                  + t(xl + ancho_c / 2, yo + 12, "precio", "dentro", "middle")
                  + t(xl - 10, yo + 12, "lo que el modelo adivina", "nota-svg", "end"))
    return svg(ancho, alto, "Qué sabe el modelo hoy para prever el precio de mañana", "".join(partes))


def grafico_historico(pre: dict, ancho: int = 354, alto: int = 206) -> str:
    """Precio spot diario desde 2015 (media semanal para dibujar), con el máximo y el mínimo diarios marcados."""
    p = pre["precios"].set_index("fecha")["precio_spot_eur_mwh"]
    semanal = p.resample("W").mean().dropna()
    desde, hasta = p.index.min(), p.index.max()
    tope = 600
    izq, der, arr, aba = 40, 8, 10, 24
    x = lambda f: izq + (f.toordinal() - desde.toordinal()) / (hasta.toordinal() - desde.toordinal()) * (ancho - izq - der)  # noqa: E731
    y = lambda v: arr + (1 - v / tope) * (alto - arr - aba)  # noqa: E731
    partes = []
    for v in (0, 200, 400, 600):
        partes.append(f'<line x1="{izq}" x2="{ancho - der}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="rejilla"/>')
        partes.append(t(izq - 7, y(v), num(v), "tic", "end"))
    for anio in range(desde.year, hasta.year + 1, 2):
        partes.append(t(x(pd.Timestamp(anio, 7, 1)), alto - 9, f"’{str(anio)[2:]}", "tic-texto", "middle"))
    puntos = " ".join(f"{x(f):.1f},{y(v):.1f}" for f, v in semanal.items())
    partes.append(f'<polyline points="{puntos}" fill="none" stroke="{TEXTO_2}" stroke-width="1.6" stroke-linejoin="round"/>')
    mx, mn = pre["maximo"], pre["minimo"]
    xm, ym = x(mx["fecha"]), y(mx["precio_spot_eur_mwh"])
    partes.append(f'<circle cx="{xm:.1f}" cy="{ym:.1f}" r="5" fill="{TEXTO}" stroke="{SUELO}" stroke-width="2"/>')
    partes.append(t(xm - 10, ym, f"{num(mx['precio_spot_eur_mwh'], 2)} · {corta(mx['fecha'])}", "valor-ac", "end"))
    # El mínimo se rotula a media altura a la derecha, donde la línea semanal no pasa de 320 €/MWh (la subida de 2022 queda a la
    # izquierda) y lejos del rótulo del máximo.
    xn, yn = x(mn["fecha"]), y(mn["precio_spot_eur_mwh"])
    assert semanal[semanal.index >= pd.Timestamp(2023, 1, 1)].max() < 320, "la línea pasa por donde va el rótulo del mínimo"
    ye = y(445)
    partes.append(f'<line x1="{xn:.1f}" y1="{yn - 6:.1f}" x2="{xn:.1f}" y2="{ye + 30:.1f}" stroke="{TEXTO_3}" stroke-width="1"/>')
    partes.append(f'<circle cx="{xn:.1f}" cy="{yn:.1f}" r="5" fill="{TEXTO}" stroke="{SUELO}" stroke-width="2"/>')
    partes.append(t(xn + 4, ye, num(mn["precio_spot_eur_mwh"], 2), "valor-ac", "end"))
    partes.append(t(xn + 4, ye + 19, corta(mn["fecha"]), "valor-ac", "end"))
    return svg(ancho, alto, "Precio diario de la luz desde 2015, con el máximo y el mínimo", "".join(partes))


def grafico_validacion(dem: dict, pre: dict, ancho: int = 354, alto: int = 206) -> str:
    """Periodos de validación (eligen el modelo) y de prueba (se mira una vez) de los dos modelos, sobre un eje de años."""
    ori = dem["origenes"]
    per = {k: [pd.Timestamp(x) for x in v] for k, v in pre["resultado"]["periodos"].items()}
    grupos = [
        ("Demanda", (ori.validacion[0] + pd.DateOffset(months=1), ori.validacion[-1] + pd.DateOffset(months=12)),
         (ori.test + pd.DateOffset(months=1), ori.fin + pd.offsets.MonthEnd(0))),
        ("Precio", (per["validacion"][0], per["validacion"][1]), (per["test"][0], per["test"][1])),
    ]
    desde, hasta = pd.Timestamp(2015, 1, 1), pd.Timestamp(2027, 1, 1)
    izq, der, arr = 88, 8, 6
    x = lambda f: izq + (pd.Timestamp(f).toordinal() - desde.toordinal()) / (hasta.toordinal() - desde.toordinal()) * (ancho - izq - der)  # noqa: E731
    partes = []
    alto_g = 66
    for anio in range(2015, 2028, 3):
        xa = x(pd.Timestamp(anio, 1, 1))
        partes.append(f'<line x1="{xa:.1f}" x2="{xa:.1f}" y1="{arr}" y2="{arr + alto_g * len(grupos)}" class="rejilla"/>')
        partes.append(t(xa, arr + alto_g * len(grupos) + 14, str(anio), "tic-texto", "middle"))
    for i, (nombre, val, prueba) in enumerate(grupos):
        y0 = arr + i * alto_g + 10
        partes.append(t(izq - 12, y0 + 19, nombre, "eje", "end"))
        partes.append(f'<rect x="{x(val[0]):.1f}" y="{y0}" width="{x(val[1]) - x(val[0]):.1f}" height="16" rx="3" fill="#2a4d75"/>')
        partes.append(f'<rect x="{x(prueba[0]):.1f}" y="{y0 + 22}" width="{x(prueba[1]) - x(prueba[0]):.1f}" height="16" rx="3" fill="{AZUL}"/>')
    yl = arr + alto_g * len(grupos) + 40
    partes.append(f'<rect x="0" y="{yl - 7}" width="14" height="14" rx="3" fill="#2a4d75"/>' + t(20, yl, "validación: para elegir", "eje-peq"))
    partes.append(f'<rect x="190" y="{yl - 7}" width="14" height="14" rx="3" fill="{AZUL}"/>' + t(210, yl, "prueba: examen final", "eje-peq"))
    return svg(ancho, alto, "Validación y prueba de los dos modelos", "".join(partes))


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
  --ac: #3987e5; --ac-texto: #6aa7f0; --bronce: #c98a4f; --plata: #a9b3bf; --oro: #d6aa2c; --rojo: #eb6263;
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
h1, h2, h3, p, ol, ul { margin: 0; }
h1 { font-size: 64px; line-height: 1.03; font-weight: 720; letter-spacing: -0.025em; text-wrap: balance; }
.b { color: var(--bronce); } .s { color: var(--plata); } .g { color: var(--oro); } .ac { color: var(--ac-texto); }
.respuesta { margin-top: 24px; font-size: 23px; line-height: 1.42; color: var(--texto-2); text-wrap: pretty; }
.respuesta b { color: var(--texto); font-weight: 600; }
.izquierda { display: flex; flex-direction: column; min-height: 0; }
.izquierda h2 { font-size: 23px; font-weight: 640; letter-spacing: -0.005em; }
.cadena { margin-top: 36px; }
.cadena ol { list-style: none; padding: 0; margin-top: 18px; }
.cadena li { position: relative; padding-left: 42px; height: 66px; }
.cadena li::before { content: ""; position: absolute; left: 6px; top: 9px; width: 14px; height: 14px; border-radius: 50%;
  border: 2px solid var(--c, var(--texto-3)); background: var(--suelo); z-index: 1; }
.cadena li:not(:last-child)::after { content: ""; position: absolute; left: 13px; top: 25px; height: 48px; width: 2px;
  background: var(--linea); }
.cadena li.lleno::before { background: var(--c); }
.cadena li.final::before { background: var(--ac); border-color: var(--ac); width: 18px; height: 18px; left: 4px; top: 7px; }
.cadena .que { display: block; font-size: 16px; color: var(--texto-3); line-height: 1.2; }
.cadena .valor { font-family: var(--f-num); font-size: 25px; font-weight: 500; letter-spacing: -0.02em; line-height: 1.5;
  font-variant-numeric: tabular-nums; }
.cadena .palabra { font-size: 26px; font-weight: 650; line-height: 1.45; color: var(--c, var(--texto)); }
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
.capas .derecha { grid-template-rows: auto 1fr; }
.fila { display: grid; min-height: 0; }
.fila-3 { grid-template-columns: 1fr 1fr 1fr; column-gap: 46px; }
.fila-2 { grid-template-columns: 1fr 1fr; column-gap: 64px; }
.fila-ej { grid-template-columns: 640px 1fr; column-gap: 64px; }
.panel { display: flex; flex-direction: column; min-width: 0; min-height: 0; padding-top: 18px; border-top: 1px solid var(--linea); }
.panel.capa { border-top: 3px solid var(--c); padding-top: 16px; }
.panel h2 { font-size: 23px; line-height: 1.22; font-weight: 640; letter-spacing: -0.008em; text-wrap: balance; }
.panel h2 .nombre { color: var(--c); font-weight: 720; margin-right: 8px; }
.panel .medida { margin-top: 6px; font-size: 15.5px; color: var(--texto-3); line-height: 1.35; }
.panel .medida code { font-family: var(--f-num); font-size: 14px; color: var(--texto-2); }
.panel .grafico { display: block; margin-top: 14px; overflow: visible; flex: none; }
.panel .nota { margin-top: auto; padding-top: 12px; font-size: 16px; line-height: 1.42; color: var(--texto-2); text-wrap: pretty; }
.panel .nota b { color: var(--texto); font-weight: 600; }
.lista { list-style: none; padding: 0; margin-top: 14px; }
.lista { margin-bottom: 14px; }
.lista li { position: relative; padding-left: 18px; font-size: 16.5px; line-height: 1.4; color: var(--texto-2); margin-bottom: 9px;
  text-wrap: pretty; }
.lista li::before { content: ""; position: absolute; left: 0; top: 9px; width: 7px; height: 7px; border-radius: 1px; background: var(--c, var(--texto-3)); }
.lista b { color: var(--texto); font-weight: 600; }
.no-se { margin-top: auto; padding: 11px 14px; border-radius: 6px; background: #1a1b1e; border: 1px solid var(--linea);
  font-size: 16px; line-height: 1.4; color: var(--texto-2); text-wrap: pretty; }
.no-se b { color: var(--texto); font-weight: 650; }
.regla { display: inline-block; font-family: var(--f-num); font-size: 12.5px; letter-spacing: -0.01em; color: var(--texto);
  background: #24262a; border: 1px solid #34373d; border-radius: 4px; padding: 0 5px; margin-left: 5px; vertical-align: 1px;
  white-space: nowrap; }
code { font-family: var(--f-num); font-size: 0.86em; color: var(--texto); letter-spacing: -0.02em; }
.ejemplo { display: grid; grid-template-columns: 1fr 22px 1fr 22px 1fr; margin-top: 14px; }
.ejemplo .flecha { display: flex; align-items: center; justify-content: center; color: var(--texto-3); }
.ejemplo .paso { border: 1px solid var(--linea); border-top: 3px solid var(--c); border-radius: 6px; padding: 9px 11px;
  background: #15161a; min-height: 128px; }
.ejemplo .capa-nom { font-size: 13px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: var(--c); }
.ejemplo .dato { font-family: var(--f-num); font-size: 13px; line-height: 1.55; color: var(--texto); margin-top: 5px;
  letter-spacing: -0.02em; white-space: pre; }
.ejemplo .dato .k { color: var(--texto-3); }
.ejemplo .dato .vacio { color: var(--rojo); font-weight: 600; }
.ejemplo .pie-paso { font-size: 13.5px; line-height: 1.35; color: var(--texto-2); margin-top: 4px; }
.reglas { list-style: none; padding: 0; margin-top: 14px; }
.reglas li { display: grid; grid-template-columns: 118px 1fr; column-gap: 12px; align-items: baseline; padding: 7px 0;
  border-top: 1px solid var(--linea); font-size: 16.5px; line-height: 1.35; color: var(--texto-2); }
.reglas li .regla { margin-left: 0; margin-right: 4px; }
.reglas b { color: var(--texto); font-weight: 600; }
.capas3 { display: grid; grid-template-columns: 22px 1fr; row-gap: 7px; column-gap: 10px; margin-top: 12px; }
.capas3 .punto { width: 12px; height: 12px; border-radius: 50%; margin-top: 6px; }
.capas3 p { font-size: 15.5px; line-height: 1.38; color: var(--texto-2); text-wrap: pretty; }
.capas3 p b { font-weight: 650; }
.leyenda { display: flex; flex-wrap: wrap; gap: 6px 20px; margin-top: 8px; font-size: 14.5px; color: var(--texto-2); }
.leyenda span { display: inline-flex; align-items: center; gap: 7px; }
.leyenda i { width: 13px; height: 13px; border-radius: 3px; display: inline-block; }
.explica { margin-top: auto; padding: 16px 18px; border-radius: 6px; border: 1px solid #3a3420; background: #18170f; }
.explica h2 { font-size: 21px; color: var(--oro); }
.explica p { margin-top: 8px; font-size: 16.5px; line-height: 1.45; color: var(--texto-2); text-wrap: pretty; }
.explica b { color: var(--texto); font-weight: 650; }
.explica .fuera { margin-top: 8px; font-size: 13.5px; color: var(--texto-3); }
svg text { font-family: var(--f-texto); }
svg .rejilla { stroke: #24262a; stroke-width: 1; }
svg .base { stroke: #3a3d43; stroke-width: 1.4; }
svg .eje { font-size: 16px; fill: var(--texto-2); }
svg .eje-peq { font-size: 14px; fill: var(--texto-2); }
svg .eje-ac { font-size: 14.5px; fill: var(--ac-texto); font-weight: 700; }
svg .valor-ac, svg .valor-rojo, svg .tic { font-family: var(--f-num); letter-spacing: -0.02em; }
svg .valor-ac { font-size: 14.5px; fill: var(--texto); font-weight: 600; }
svg .valor-rojo { font-size: 14.5px; fill: var(--rojo); font-weight: 600; }
svg .dentro { font-size: 13px; fill: #111214; font-weight: 700; }
svg .tic { font-size: 12.5px; fill: var(--texto-3); }
svg .tic-texto { font-size: 13.5px; fill: var(--texto-3); }
svg .nota-svg { font-size: 13.5px; fill: var(--texto-2); }
.pie { position: absolute; left: 80px; right: 80px; bottom: 30px; display: flex; justify-content: space-between;
  align-items: center; font-size: 14px; color: var(--texto-3); }
.controles { display: flex; align-items: center; gap: 18px; }
.controles span { display: inline-flex; align-items: center; gap: 6px; }
kbd { display: inline-flex; align-items: center; justify-content: center; min-width: 26px; height: 24px; padding: 0 6px;
  border: 1px solid #3a3d43; border-bottom-width: 2px; border-radius: 5px; font-family: var(--f-num); font-size: 12px;
  color: var(--texto-2); background: #17181b; }
.contador { font-family: var(--f-num); font-size: 15px; color: var(--texto-2); min-width: 150px; text-align: right; }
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
  const {numero = '', anterior, siguiente} = document.body.dataset;
  let actual = 0, todo = false;
  const escalar = () => document.documentElement.style.setProperty('--escala',
    Math.min(innerWidth / 1920, innerHeight / 1080));
  function pintar() {
    for (const p of pasos) {
      const k = +p.dataset.paso, vis = todo || k <= actual;
      p.classList.toggle('visible', vis);
      p.classList.toggle('atras', vis && !todo && p.classList.contains('panel') && k < actual);   // lo ya explicado se apaga un poco
    }
    document.querySelector('.contador').textContent = `${numero} · ` + (todo ? 'todo' : `${actual + 1} de ${total}`);
    history.replaceState(null, '', '#' + (todo ? 'todo' : actual + 1));
  }
  function ir(k, verTodo = false) { actual = Math.max(0, Math.min(total - 1, k)); todo = verTodo; pintar(); }
  function siguienteBloque() {
    if (todo) { if (siguiente) location.href = siguiente; }   // al acabar, la otra diapositiva
    else if (actual === total - 1) ir(actual, true);
    else ir(actual + 1);
  }
  function bloqueAnterior() {
    if (todo) ir(total - 1);
    else if (actual === 0) { if (anterior) location.href = anterior; }
    else ir(actual - 1);
  }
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
        print(f"Aviso: falta {ruta.relative_to(g.RAIZ)} (ejecuta «npm install» en frontend); se usará la letra del sistema.")
        return ""
    contenido = base64.b64encode(ruta.read_bytes()).decode("ascii")
    return (f"@font-face {{ font-family: '{nombre}'; font-style: normal; font-weight: {pesos}; font-display: block; "
            f"src: url(data:font/woff2;base64,{contenido}) format('woff2'); }}")


def _pie(texto: str) -> str:
    return (f'<footer class="pie"><span>{texto}</span><span class="controles"><span><kbd>{FLECHA["derecha"]}</kbd> siguiente</span>'
            f'<span><kbd>{FLECHA["izquierda"]}</kbd> atrás</span><span><kbd>A</kbd> todo</span><span class="contador"></span></span></footer>')


def diapositiva_capas(d: dict[str, Any], pie: str) -> str:
    """Diapositiva 1: qué es cada capa, un dato real que las cruza y las reglas."""
    capas, dem = d["capas"], d["dem"]
    ej, r_ = dem["ejemplo"], dem["ejemplo"]["registro"]
    pt, s = ej["punto"], ej["silver"]
    nombre_mes = MESES_LARGOS[r_["mes"].month - 1]
    hora = str(pt["datetime"])
    assert hora.startswith(str(r_["mes"].date())), "el ejemplo de Bronze no es del mes apartado"
    return f"""
<main class="escenario capas" aria-label="Bronze, Silver y Gold: qué es cada capa">
 <section class="izquierda">
  <div data-paso="0">
   <h1><span class="b">Bronze</span>, <span class="s">Silver</span> y <span class="g">Gold</span></h1>
   <p class="respuesta">Cada dato pasa por tres capas: <b>tal como llega</b>, <b>ordenado</b> y <b>listo para usar</b>.
   Solo avanza con código, así que todo se puede volver a hacer.{r('R-20')}</p>
  </div>
  <div class="cadena" data-paso="1">
   <h2>El camino de un dato</h2>
   <ol>
    <li><span class="que">De dónde sale</span><span class="palabra">Fuentes</span><span class="detalle">Red Eléctrica, MIBGAS, NASA, INE…</span></li>
    <li class="lleno" style="--c:var(--bronce)"><span class="que"><code>data/raw</code> · tal como llega</span><span class="palabra">Bronze</span><span class="detalle">{num(capas.get('bronze', 0))} tablas</span></li>
    <li class="lleno" style="--c:var(--plata)"><span class="que"><code>data/curated/tablas</code> · ordenado</span><span class="palabra">Silver</span><span class="detalle">{num(capas.get('silver', 0))} tablas</span></li>
    <li class="lleno" style="--c:var(--oro)"><span class="que">almacén DuckDB · listo para usar</span><span class="palabra">Gold</span><span class="detalle">{num(capas.get('gold', 0))} tablas</span></li>
    <li class="final"><span class="que">Quién lo usa</span><span class="palabra">Modelos y mapa web</span><span class="detalle">solo leen{r('R-21')}</span></li>
   </ol>
  </div>
  <div class="debiles" data-paso="7">
   <h2>Por qué merece la pena</h2>
   <ul>
    <li><b>Se puede rehacer todo:</b> si algo sale mal, se borran Silver y Gold y se vuelven a crear desde Bronze.</li>
    <li><b>Se sabe de dónde sale cada cifra:</b> el almacén guarda qué tablas usa cada modelo.</li>
    <li><b>Los errores de la fuente no se esconden:</b> se quedan en Bronze y se apartan con su motivo.</li>
   </ul>
  </div>
 </section>
 <section class="derecha">
  <div class="fila fila-3">
   <article class="panel capa" style="--c:var(--bronce)" data-paso="2">
    <h2><span class="nombre">Bronze</span>Tal como llega</h2>
    <p class="medida"><code>data/raw</code> · JSON, CSV, Excel, ZIP y PDF</p>
    <ul class="lista">
     <li><b>Descargar solo lo que falta;</b> lo que ya está se lee del disco.{r('R-18')}</li>
     <li><b>Apuntar cada descarga:</b> qué, de dónde, cuándo y cuánto ocupa.{r('R-17')}</li>
     <li>Guardar el fichero <b>sin tocarlo</b>, en su formato.</li>
    </ul>
    <p class="no-se"><b>No se hace:</b> cambiar un valor o borrar una fila, aunque esté mal.{r('R-2')}</p>
   </article>
   <article class="panel capa" style="--c:var(--plata)" data-paso="3">
    <h2><span class="nombre">Silver</span>Ordenado</h2>
    <p class="medida"><code>data/curated/tablas</code> · CSV y Parquet</p>
    <ul class="lista">
     <li><b>Cada dato en su formato:</b> fechas en hora de Madrid y números como números.</li>
     <li><b>Juntar</b> las horas en días o meses.</li>
     <li><b>Nombres claros:</b> códigos con su cero (<code>"08"</code>){r('R-4')} y la unidad en el nombre (<code>demanda_mwh</code>).{r('R-5')}</li>
    </ul>
    <p class="no-se"><b>No se hace:</b> decidir qué está mal. Guarda el valor y apunta aparte lo sospechoso.</p>
   </article>
   <article class="panel capa" style="--c:var(--oro)" data-paso="4">
    <h2><span class="nombre">Gold</span>Listo para usar</h2>
    <p class="medida">almacén DuckDB · {dem['panel_provincias']} provincias × {dem['panel_meses']} meses</p>
    <ul class="lista">
     <li><b>Apartar lo imposible</b> y apuntar por qué. Lo raro pero real, como 2020, se queda.{r('R-10')}</li>
     <li><b>Unir las tablas</b> por fecha y lugar para los modelos y el mapa.</li>
     <li>Usar solo <b>lo que ya se sabía</b> en cada fecha.{r('R-8')}</li>
    </ul>
    <p class="no-se"><b>No se hace:</b> inventar lo que falta. Se deja vacío.{r('R-1')}</p>
   </article>
  </div>
  <div class="fila fila-ej">
   <article class="panel" data-paso="5">
    <h2>Un dato real, capa a capa: Madrid, {nombre_mes} de {r_['mes'].year}</h2>
    <div class="ejemplo">
     <div class="paso" style="--c:var(--bronce)"><div class="capa-nom">Bronze</div>
      <div class="dato"><span class="k">"value":</span> {e(pt['value'])}
<span class="k">"datetime":</span> "{e(hora[:10])}…"</div>
      <div class="pie-paso">en <code>{e(ej['geo'])}_{r_['mes'].year}.json</code>, tal cual</div></div>
     <div class="flecha">{FLECHA['derecha']}</div>
     <div class="paso" style="--c:var(--plata)"><div class="capa-nom">Silver</div>
      <div class="dato"><span class="k">codigo_ccaa</span> "{e(s['codigo_ccaa'])}"
<span class="k">fecha</span>       {s['fecha'].date()}
<span class="k">demanda_mwh</span> {num(s['demanda_mwh'], 1)}</div>
      <div class="pie-paso">el mismo valor, ordenado</div></div>
     <div class="flecha">{FLECHA['derecha']}</div>
     <div class="paso" style="--c:var(--oro)"><div class="capa-nom">Gold</div>
      <div class="dato"><span class="k">demanda_ccaa_mwh</span>
<span class="vacio">vacío</span></div>
      <div class="pie-paso">solo un {num(r_['cociente_interanual'] * 100, 1)} % de {nombre_mes} de {r_['mes'].year - 1}: imposible</div></div>
    </div>
    {grafico_madrid(dem)}
   </article>
   <article class="panel" data-paso="6">
    <h2>Las reglas que lo garantizan</h2>
    <ul class="reglas">
     <li><span>{r('R-1')}</span><span><b>No inventar:</b> lo que falta queda vacío.</span></li>
     <li><span>{r('R-2')}</span><span><b>Bronze no se toca</b> a mano.</span></li>
     <li><span>{r('R-17', 'R-18')}</span><span><b>Cada descarga se apunta</b> y no se repite.</span></li>
     <li><span>{r('R-4', 'R-5')}</span><span><b>Códigos con su cero</b> y la unidad en el nombre.</span></li>
     <li><span>{r('R-8')}</span><span><b>Nada del futuro</b> al entrenar ni al probar.</span></li>
     <li><span>{r('R-9')}</span><span><b>Huecos explicados:</b> lo rellenado va marcado.</span></li>
     <li><span>{r('R-10')}</span><span><b>Lo imposible se aparta</b> con su motivo.</span></li>
     <li><span>{r('R-20', 'R-21')}</span><span><b>Tres capas</b>, y el mapa solo lee.</span></li>
    </ul>
   </article>
  </div>
 </section>
 {_pie(pie)}
</main>"""


def _franja(valores: pd.DataFrame, desde: int, hasta: int) -> float:
    """Precio medio (€/MWh) de los cuartos de hora entre las horas ``desde`` y ``hasta`` (sin incluir), hora de Madrid."""
    h = valores["hora"].dt.hour
    return float(valores.loc[(h >= desde) & (h < hasta), "value"].mean())


def _gas_del_dia(fecha: pd.Timestamp) -> float:
    """Precio del gas en el mercado español (MIBGAS, €/MWh) del día ``fecha``, leído del almacén publicado (solo lectura)."""
    con = duckdb.connect(str(g.ruta_almacen_publicado()), read_only=True)
    try:
        fila = con.execute("SELECT gas_mibgas_es_eur_mwh FROM silver.gas_diario WHERE fecha = ?",
                           [pd.Timestamp(fecha).date()]).fetchone()
    finally:
        con.close()
    assert fila and fila[0] is not None, f"no hay precio del gas el {fecha:%d/%m/%Y}"
    return float(fila[0])


def _cuartos_del_dia(fecha: pd.Timestamp) -> pd.Series:
    """Precios de la luz (€/MWh) de cada cuarto de hora del día ``fecha``, leídos del JSON de Red Eléctrica en data/raw."""
    fichero = g.RAIZ / "data" / "raw" / "api" / "ree" / "precios" / f"{pd.Timestamp(fecha):%Y%m}.json"
    spot = pd.DataFrame(g.ree._serie(json.loads(fichero.read_text(encoding="utf-8")), g.ree.NOMBRE_SERIE_SPOT))
    hora = spot["datetime"].map(g.ree._hora_local)
    return spot.loc[hora.dt.strftime("%Y-%m-%d") == f"{pd.Timestamp(fecha):%Y-%m-%d}", "value"]


def diapositiva_modelos(d: dict[str, Any], pie: str) -> str:
    """Diapositiva 2: qué se limpió para la demanda por comunidad y para el precio de la luz de mañana."""
    dem, pre = d["dem"], d["pre"]
    reg, res, h1 = dem["registro"], dem["resultado"], pre["h1"]
    cuenta = reg["motivo"].value_counts()
    desconocidos = set(cuenta.index) - set(MOTIVOS)
    assert not desconocidos, f"motivos nuevos en el registro de calidad: {desconocidos}"
    leyenda = "".join(f'<span><i style="background:{color}"></i>{e(texto)} ({int(cuenta.get(clave, 0))})</span>'
                      for clave, (texto, color) in MOTIVOS.items())
    imp = dem["imputados"]
    ej = pre["ejemplo"]
    assert h1["modelo"] == "ridge" and res["modelo"] == "ets", "los modelos elegidos han cambiado: revisa el texto"
    assert h1["sin_tiempo_test"] > h1["regla_test"], "sin el tiempo de mañana el modelo ya no gana a repetir el precio de hoy"
    mediodia, tarde = _franja(ej["valores"], 12, 15), _franja(ej["valores"], 18, 22)
    assert mediodia < tarde / 2, "el ejemplo ya no tiene el valle de mediodía que explica el texto"
    mx, mn = pre["maximo"], pre["minimo"]
    gas_max, gas_min = _gas_del_dia(mx["fecha"]), _gas_del_dia(mn["fecha"])
    cuartos_min = _cuartos_del_dia(mn["fecha"])
    bajo_cero = int((cuartos_min < 0).sum())
    assert abs(cuartos_min.mean() - mn["precio_spot_eur_mwh"]) < 0.01, "el mínimo de Silver no cuadra con el JSON de Bronze"
    assert bajo_cero > 0 and gas_max > gas_min, "el texto del máximo y el mínimo ya no cuadra con los datos"
    dia_min = pd.Timestamp(mn["fecha"])
    assert dia_min.day_of_week == 6 and dia_min.month in (3, 4, 5), "el mínimo ya no es un domingo de primavera: revisa el texto"
    cat = d["cat"]
    return f"""
<main class="escenario" aria-label="Qué limpiamos para cada modelo">
 <section class="izquierda">
  <div data-paso="0">
   <h1>Qué limpiamos, <span class="ac">modelo a modelo</span></h1>
   <p class="respuesta">En la <b>demanda</b>, quitar lo imposible sin inventar nada. En el <b>precio de mañana</b>,
   pasar 96 precios al día a uno y juntarlo con el gas, el tiempo y el calendario.</p>
  </div>
  <div class="cadena" data-paso="1">
   <h2>En cifras</h2>
   <ol>
    <li><span class="que">Meses de demanda apartados</span><span class="valor">{len(reg)}</span><span class="detalle">con su motivo, ninguno inventado</span></li>
    <li><span class="que">Huecos rellenados</span><span class="valor">{len(imp)}</span><span class="detalle">marcados, y nunca se usan para medir</span></li>
    <li><span class="que">Días de precio limpios</span><span class="valor">{num(len(pre['precios']))}</span><span class="detalle">sin recortar ninguno</span></li>
    <li><span class="que">Datos por día para el precio</span><span class="valor">{pre['resultado']['datos']['variables']}</span><span class="detalle">precio, gas, tiempo y calendario</span></li>
    <li class="final"><span class="que">Acierto en el examen final</span><span class="palabra">Precio: ML</span><span class="detalle">Ridge {pct(h1['acierto_test'])} · demanda: ETS {pct(res['acierto_test'])}</span></li>
   </ol>
  </div>
  <div class="explica" data-paso="7">
   <h2>¿Por qué baja la luz a mediodía?</h2>
   <p>El {e(g.fecha(ej['dia']))} costó <b>{num(mediodia)}&nbsp;€/MWh</b> de 12 a 15&nbsp;h y <b>{num(tarde)}&nbsp;€/MWh</b> de 18 a 22&nbsp;h.
   A mediodía hay mucha <b>energía solar</b>, que es barata. El precio de cada cuarto de hora lo marca la última central
   que hace falta: con sol no se encienden las de gas, que son caras. Al anochecer se va el sol, sube el consumo y
   vuelven a entrar.</p>
   <p class="fuera">Cómo funciona el mercado eléctrico; no sale de los datos del proyecto.</p>
  </div>
 </section>
 <section class="derecha">
  <div class="fila fila-2">
   <article class="panel" data-paso="2">
    <h2>Demanda por comunidad: apartar lo imposible</h2>
    <div class="capas3">
     <span class="punto" style="background:var(--bronce)"></span><p><b class="b">Bronze</b> · {num(cat[('bronze', 'api_ree_demanda_ccaa')].ficheros)} JSON de Red Eléctrica: {dem['comunidades']} comunidades × {dem['anios']} años.</p>
     <span class="punto" style="background:var(--plata)"></span><p><b class="s">Silver</b> · un valor por comunidad y mes, en MWh; apunta aparte {len(reg)} meses imposibles.</p>
     <span class="punto" style="background:var(--oro)"></span><p><b class="g">Gold</b> · esos meses quedan vacíos; {len(imp)} huecos se rellenan y se marcan.{r('R-9')}</p>
    </div>
    {grafico_apartados(reg)}
    <div class="leyenda">{leyenda}</div>
   </article>
   <article class="panel" data-paso="3">
    <h2>Precio de mañana: de 96 precios al día a uno</h2>
    <div class="capas3">
     <span class="punto" style="background:var(--bronce)"></span><p><b class="b">Bronze</b> · {num(cat[('bronze', 'api_ree_precios')].ficheros)} JSON de precios, {num(cat[('bronze', 'api_mibgas_mibgas_data')].ficheros)} Excel de gas y {num(cat[('bronze', 'api_nasa_power_diario')].ficheros)} JSON del tiempo (NASA).</p>
     <span class="punto" style="background:var(--plata)"></span><p><b class="s">Silver</b> · un precio por día (la media), el gas de España y el viento en km/h.</p>
     <span class="punto" style="background:var(--oro)"></span><p><b class="g">Gold</b> · una fila por día: precio, gas de ayer, tiempo de {pre['peninsulares']} capitales y calendario.</p>
    </div>
    {grafico_cuartos(pre)}
    <p class="nota">{e(g.fecha(ej['dia']).capitalize())}: las barras son los {len(ej['valores'])} precios que llegan; la línea, su media. El hueco de mediodía es el sol (abajo a la izquierda).</p>
   </article>
  </div>
  <div class="fila fila-3">
   <article class="panel" data-paso="4">
    <h2>Qué ve el modelo{r('R-8')}</h2>
    <p class="medida">Lo que sabe hoy para prever el precio de mañana</p>
    {grafico_que_sabe_hoy()}
    <p class="nota">En naranja, el tiempo de mañana: es el que hizo de verdad, porque no se guardan previsiones. Sin él,
    acierta un <b>{pct(h1['sin_tiempo_test'])}</b>.</p>
   </article>
   <article class="panel" data-paso="5">
    <h2>Lo raro pero real se queda{r('R-10')}</h2>
    <p class="medida">Solo la luz: media de cada día en el mercado mayorista, en €/MWh (1&nbsp;MWh = 1.000&nbsp;kWh)</p>
    {grafico_historico(pre)}
    <p class="nota"><b>{corta(mx['fecha'])}:</b> el gas, a {num(gas_max)}&nbsp;€/MWh, subió la luz a {num(mx['precio_spot_eur_mwh'])}&nbsp;€/MWh
    ({num(mx['precio_spot_eur_mwh'] / 1000, 2)}&nbsp;€ el kWh). <b>{corta(mn['fecha'])}:</b> domingo de primavera, {bajo_cero} de
    {len(cuartos_min)} cuartos de hora bajo cero. Son precios reales, <b>no errores</b>.</p>
   </article>
   <article class="panel" data-paso="6">
    <h2>Examen con fechas que no ha visto</h2>
    <p class="medida">Aprende con lo anterior, se elige y se examina</p>
    {grafico_validacion(dem, pre)}
    <p class="nota">En el examen final: ETS <b>{pct(res['acierto_test'])}</b> en la demanda y Ridge
    <b>{pct(h1['acierto_test'])}</b> en el precio.</p>
   </article>
  </div>
 </section>
 {_pie(pie)}
</main>"""


def pagina(titulo: str, numero: str, escenario: str, anterior: str = "", siguiente: str = "") -> str:
    """HTML completo de una diapositiva. ``anterior`` y ``siguiente`` son las otras diapositivas (ficheros hermanos)."""
    fuentes = "\n".join(x for x in (
        _fuente("archivo", "archivo-latin-wght-normal.woff2", "Archivo P3", "100 900"),
        _fuente("martian-mono", "martian-mono-latin-wght-normal.woff2", "Martian Mono P3", "100 800"),
    ) if x)
    datos = f' data-numero="{numero}"'
    datos += f' data-anterior="{e(anterior)}"' if anterior else ""
    datos += f' data-siguiente="{e(siguiente)}"' if siguiente else ""
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>{e(titulo)} · Proyecto 3</title><style>{ESTILO.replace("__FUENTES__", fuentes)}</style></head>'
            f'<body{datos}>{escenario}<script>{GUION}</script></body></html>')


def main() -> None:
    d = g.reunir()
    publicacion = g.ruta_almacen_publicado().parent.name
    pie = (f"Datos del almacén publicado {e(publicacion)} · cifras leídas con el código del proyecto · "
           f"detalle en Capas_y_limpieza.pdf")
    ficheros = {
        SALIDA_1: pagina("Bronze, Silver y Gold", "1/2", diapositiva_capas(d, pie), siguiente=f"{SALIDA_2.name}#1"),
        SALIDA_2: pagina("Qué limpiamos, modelo a modelo", "2/2", diapositiva_modelos(d, pie),
                         anterior=f"{SALIDA_1.name}#todo"),
    }
    for ruta, html in ficheros.items():
        ruta.write_text(html, encoding="utf-8")
        print(f"{ruta.relative_to(g.RAIZ)}  {ruta.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
