"""Crea «Las fórmulas del mapa y de los modelos» en diapositivas: un HTML de 1920 × 1080 para presentar.

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe docs\\presentacion\\formulas\\presentacion.py

Es la versión para proyectar de ``Formulas_del_mapa_y_los_modelos.pdf``. Usa ``generar.reunir()``, que recalcula cada cifra
con el código del proyecto y la compara con lo publicado (si una no cuadra, se para y no escribe nada), y ``generar.fichas()``,
así que el PDF y las diapositivas dicen lo mismo. Escribe dos ficheros que se abren con doble clic y no necesitan internet:
- ``Formulas_diapositivas.html``: las 38 fórmulas del mapa y de los modelos.
- ``Formulas_esenciales.html``: solo las que dan la nota y el color del mapa (filtros, mín-máx, viabilidad técnica, demanda,
  red otorgada, idoneidad y clase), para una exposición corta. Las fichas conservan el número del PDF completo.
- ``Formulas_clave.html``: dos diapositivas con dos fórmulas cada una: viabilidad técnica e idoneidad (la nota del mapa),
  y VAN y regla de decisión (si sale rentable y qué modelo se publica).
En los dos las letras del mapa web van dentro y las fórmulas son MathML (Chrome y Edge las dibujan con Cambria Math,
que viene con Windows).

Al presentar: → o espacio enseñan el bloque siguiente y, al acabar una diapositiva, pasan a la otra; ← vuelve atrás; A enseña o
esconde la diapositiva entera; Inicio y Fin van a la primera y a la última. La dirección acaba en #n (diapositiva n) o #n-todo
(diapositiva n entera). Al imprimir sale una diapositiva por página. Mismo estilo que ``capas-y-limpieza/resumen.py``.
"""
from __future__ import annotations

import base64
import re
import sys
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA))

import generar as g  # noqa: E402
from generar import COR, IG, MAS, PARTES, X, cn, e, ecu, mi, mn, num  # noqa: E402

SALIDA = CARPETA / "Formulas_diapositivas.html"
SALIDA_CORTA = CARPETA / "Formulas_esenciales.html"
# Fórmulas de la versión corta, por su clave en generar.fichas(): de los filtros a la clase que colorea el mapa.
ESENCIALES = ("filtros", "minmax", "tecnica", "demanda", "red", "idoneidad", "clase")
SALIDA_CLAVE = CARPETA / "Formulas_clave.html"
# Versión de dos diapositivas: (antetítulo, título, subtítulo, clave de la izquierda, clave de la derecha).
CLAVE = (
    ("La nota del mapa", "Viabilidad técnica e idoneidad",
     "La técnica junta los 8 bloques; la idoneidad la mezcla con la demanda y la red otorgada. Es el número que colorea el mapa.",
     "tecnica", "idoneidad"),
    ("Rentabilidad y modelos", "VAN y regla de decisión",
     "El VAN dice si el CPD gana dinero en 20 años; la regla dice si se publica la previsión de un modelo o la referencia.",
     "van", "regla"),
)
FUENTES = g.RAIZ / "frontend" / "node_modules" / "@fontsource-variable"

# Colores del mapa web (frontend/src/styles.css), los mismos que las otras diapositivas del proyecto.
SUELO, LINEA = "#111214", "#26282c"
TEXTO, TEXTO_2, TEXTO_3 = "#f1ecdf", "#b6b0a3", "#8f8a80"

# Los gráficos del PDF están pensados para papel blanco. Aquí cada color pasa a su pareja para fondo oscuro; en las clases del
# mapa (alta, media, baja) la más fuerte sigue siendo la más visible.
A_OSCURO = {
    "#fff": SUELO, "#ffffff": SUELO,
    "#22262b": TEXTO, "#3d4148": TEXTO_2, "#555b63": TEXTO_3, "#6b7078": TEXTO_3, "#8a929c": "#9a958b",
    "#9aa1aa": "#4c4f55", "#bcc1c8": "#62656c", "#e3e6ea": LINEA, "#e6e8eb": LINEA, "#eceef1": LINEA,
    "#257de0": "#3987e5", "#9cc3f0": "#24476e", "#1d4f8f": "#b9d5f7",
    "#1d63b8": "#9cc6f5", "#6aa7f0": "#3a7fd0", "#c9d3df": "#2c4566", "#e9b6b0": "#6b3430",
    "#0b7a1c": "#45b36b", "#c0392b": "#eb6263", "#d9822b": "#e7883a",
}


def a_oscuro(html: str) -> str:
    """Cambia los colores de un gráfico del PDF por los de fondo oscuro (una sola pasada: no se encadenan)."""
    return re.sub(r'"(#[0-9a-fA-F]{3,6})"', lambda m: f'"{A_OSCURO.get(m.group(1).lower(), m.group(1))}"', html)


FLECHA = {  # iconos de las teclas, dibujados (la letra no trae flechas)
    "derecha": '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M2 7h9M7.5 3.5 11 7l-3.5 3.5" '
               'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
    "izquierda": '<svg width="14" height="14" viewBox="0 0 14 14" aria-hidden="true"><path d="M12 7H3M6.5 3.5 3 7l3.5 3.5" '
                 'fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>',
}

ESTILO = """
__FUENTES__
:root { --suelo: #111214; --linea: #26282c; --texto: #f1ecdf; --texto-2: #b6b0a3; --texto-3: #8f8a80;
  --ac: #3987e5; --ac-texto: #6aa7f0; --verde: #45b36b; --rojo: #eb6263; --naranja: #e7883a;
  --f-texto: "Archivo P3", "Archivo Variable", "Segoe UI", system-ui, sans-serif;
  --f-num: "Martian Mono P3", "Martian Mono Variable", "Cascadia Mono", Consolas, monospace;
  --suave: cubic-bezier(0.16, 1, 0.3, 1); --escala: 1; }
* { box-sizing: border-box; }
html, body { margin: 0; height: 100%; background: #0b0c0d; overflow: hidden; }
body { font-family: var(--f-texto); color: var(--texto); -webkit-font-smoothing: antialiased; font-kerning: normal; }
::selection { background: rgba(57, 135, 229, 0.38); color: var(--texto); }
h1, h2, h3, p, ol, ul, dl, dd, figure { margin: 0; }
math { font-family: "Cambria Math", "STIX Two Math", math; color: var(--texto); }
code { font-family: var(--f-num); font-size: 0.82em; color: var(--texto); letter-spacing: -0.02em; }
b { font-weight: 650; color: var(--texto); }

.diapo { position: absolute; left: 50%; top: 50%; width: 1920px; height: 1080px; background: var(--suelo);
  transform: translate(-50%, -50%) scale(var(--escala)); transform-origin: center; padding: 58px 80px 96px;
  display: grid; grid-template-rows: auto minmax(0, 1fr) auto; row-gap: 30px; cursor: default;
  visibility: hidden; opacity: 0; transition: opacity 0.35s linear, visibility 0s linear 0.35s; }
.diapo.actual { visibility: visible; opacity: 1; transition: opacity 0.35s linear; }

/* Cabecera de cada diapositiva */
.cab .arriba { display: flex; align-items: center; gap: 16px; font-size: 18px; color: var(--texto-3); }
.cab .id { font-family: var(--f-num); font-size: 19px; font-weight: 600; color: #0d1a2b; background: var(--ac-texto);
  border-radius: 6px; padding: 3px 10px; letter-spacing: -0.02em; }
.cab .tipo { font-family: var(--f-num); font-size: 14px; text-transform: uppercase; letter-spacing: 0.08em; color: var(--texto-2);
  border: 1px solid #3a3d43; border-radius: 5px; padding: 2px 8px; }
.cab h1 { margin-top: 14px; font-size: 54px; line-height: 1.06; font-weight: 720; letter-spacing: -0.022em; text-wrap: balance; }
.cab .pregunta { margin-top: 12px; font-size: 27px; line-height: 1.3; color: var(--ac-texto); font-weight: 560; text-wrap: balance; }
.rec { font-size: 15px; color: #f0a35e; background: #2a1d10; border: 1px solid #4a3218; border-radius: 5px; padding: 2px 9px;
  white-space: nowrap; }

/* Ficha: la fórmula a todo el ancho; debajo, símbolos a la izquierda y ejemplo a la derecha */
.cuerpo { min-height: 0; overflow: hidden; font-size: 19px; }
.ficha .cuerpo { display: grid; grid-template-columns: minmax(0, 1fr) 780px; column-gap: 64px; row-gap: 1.3em;
  align-items: start; align-content: safe center; font-size: 25px; }
.ficha .ecuacion { grid-column: 1 / -1; text-align: center; }
.izq { display: flex; flex-direction: column; gap: 0.9em; min-width: 0; }
.ecuacion { font-size: 2.05em; padding: 0.55em 0.7em; border: 1px solid var(--linea); border-radius: 10px; background: #16171a;
  overflow: hidden; }
.ecuacion math { margin: 0.18em 0; }
dl.simbolos { display: grid; grid-template-columns: auto minmax(0, 1fr); column-gap: 1.3em; row-gap: 0.55em; align-items: baseline; }
dl.simbolos dt { max-width: 420px; font-size: 1.12em; white-space: nowrap; }
dl.simbolos dd { font-size: 1em; line-height: 1.4; color: var(--texto-2); text-wrap: pretty; }
.codigo { font-size: 0.86em; line-height: 1.9; color: var(--texto-3); }
.codigo code { background: #1b1c20; border: 1px solid #2e3035; border-radius: 4px; padding: 1px 6px; color: var(--texto-2);
  white-space: nowrap; }
.der { min-width: 0; }
.ejemplo { border: 1px solid #23382a; border-top: 3px solid var(--verde); border-radius: 8px; background: #131a15;
  padding: 0.95em 1.15em 1em; font-size: 1em; line-height: 1.45; color: var(--texto-2); text-wrap: pretty; }
.ejemplo > b:first-child { display: block; font-size: 0.78em; font-weight: 700; letter-spacing: 0.07em; text-transform: uppercase;
  color: var(--verde); margin-bottom: 0.5em; }
.ejemplo code { font-size: 0.8em; }
.ejemplo .cuenta { margin-top: 0.6em; font-size: 1.32em; overflow: hidden; }
.ejemplo .cuenta math { margin: 0.25em 0; }
.ejemplo table { margin: 0.7em 0 0.3em; font-size: 0.86em; }
.idea { font-size: 23px; line-height: 1.4; color: var(--texto-2); padding: 14px 20px; border-left: 4px solid var(--ac);
  background: #14171d; border-radius: 0 8px 8px 0; text-wrap: pretty; }
.idea b { color: var(--ac-texto); font-weight: 700; margin-right: 6px; }

/* Tablas (en el ejemplo y a pantalla completa) */
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th { text-align: left; font-weight: 600; color: var(--texto-3); font-size: 0.9em; padding: 0.35em 0.6em; border-bottom: 1px solid #3a3d43; }
td { padding: 0.34em 0.6em; border-bottom: 1px solid var(--linea); color: var(--texto-2); }
th.n, td.n { text-align: right; font-family: var(--f-num); letter-spacing: -0.03em; font-size: 0.92em; }
tr.total td { color: var(--texto); font-weight: 650; border-top: 1px solid #3a3d43; border-bottom: 0; }
tr.destacada td { background: #17263a; color: var(--texto); }
td b { color: var(--texto); }

/* Lámina: el gráfico o la tabla de una ficha, en grande */
.lamina .cuerpo { display: flex; flex-direction: column; justify-content: center; font-size: 22px; }
.lamina figure { display: flex; flex-direction: column; align-items: center; }
.lamina svg.grafico { display: block; width: 100%; height: auto; max-height: 600px; overflow: visible; }
.lamina svg text { font-family: var(--f-texto); }
.lamina figcaption { margin-top: 22px; max-width: 1500px; align-self: flex-start; font-size: 23px; line-height: 1.45;
  color: var(--texto-2); text-wrap: pretty; }
.lamina table { font-size: 22px; }

/* Portada y pregunta guía */
.portada { grid-template-rows: minmax(0, 1fr) auto; }
.portada .titulo { align-self: center; }
.antetitulo { font-family: var(--f-num); font-size: 17px; letter-spacing: 0.06em; text-transform: uppercase; color: var(--texto-3); }
.portada h1 { margin-top: 26px; font-size: 104px; line-height: 0.98; font-weight: 740; letter-spacing: -0.035em; }
.portada .sub { margin-top: 30px; max-width: 1180px; font-size: 29px; line-height: 1.4; color: var(--texto-2); text-wrap: pretty; }
.numeros { display: grid; grid-template-columns: repeat(4, 1fr); column-gap: 40px; }
.numeros > div { border-top: 3px solid var(--ac); padding-top: 16px; }
.numeros .grande { font-family: var(--f-num); font-size: 54px; font-weight: 520; letter-spacing: -0.04em; line-height: 1.1; }
.numeros .texto { margin-top: 8px; font-size: 19px; line-height: 1.4; color: var(--texto-2); text-wrap: pretty; }
.guia .cuerpo { display: flex; flex-direction: column; justify-content: safe center; gap: 1.4em; font-size: 30px; }
.guia .ecuacion { font-size: 2.1em; text-align: center; }
.guia .explica { font-size: 1em; line-height: 1.5; color: var(--texto-2); max-width: 1500px; text-wrap: pretty; }
.cadena { display: grid; grid-template-columns: repeat(7, 1fr); column-gap: 14px; }
.cadena > div { position: relative; border: 1px solid var(--linea); border-top: 3px solid var(--ac); border-radius: 8px;
  background: #15161a; padding: 0.6em 0.7em; font-size: 0.8em; line-height: 1.35; color: var(--texto-2); }
.cadena > div:not(:last-child)::after { content: "→"; position: absolute; right: -14px; top: 50%; width: 14px;
  transform: translateY(-50%); text-align: center; color: var(--texto-3); font-size: 18px; }
.cadena b { display: block; font-size: 1.2em; color: var(--texto); margin-bottom: 4px; }
.cadena .f { font-family: var(--f-num); font-size: 0.85em; color: var(--ac-texto); margin-right: 6px; }

/* Separador de parte */
.parte .cuerpo { display: flex; flex-direction: column; justify-content: center; font-size: 24px; }
.parte .numero { font-family: var(--f-num); font-size: 150px; line-height: 1; font-weight: 300; color: var(--ac-texto);
  letter-spacing: -0.05em; }
.parte h1 { margin-top: 18px; font-size: 80px; line-height: 1.02; font-weight: 740; letter-spacing: -0.03em; }
.parte .sub { margin-top: 22px; font-size: 29px; line-height: 1.4; color: var(--texto-2); max-width: 1400px; }
.lista-fichas { margin-top: 54px; display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px 36px; list-style: none; padding: 0; }
.lista-fichas li { display: flex; align-items: baseline; gap: 14px; font-size: 1.16em; line-height: 1.3; color: var(--texto-2);
  padding: 10px 0; border-top: 1px solid var(--linea); }
.lista-fichas .id { font-family: var(--f-num); font-size: 17px; color: var(--ac-texto); min-width: 44px; }
.lista-fichas .r { font-size: 13px; color: #f0a35e; white-space: nowrap; }

/* Dos fórmulas en una diapositiva (Formulas_clave.html) */
.par .cuerpo { display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1fr); column-gap: 64px; align-items: start;
  align-content: safe center; font-size: 22px; }
.mitad { display: flex; flex-direction: column; gap: 0.85em; min-width: 0; }
.mitad h2 { display: flex; align-items: center; gap: 14px; font-size: 1.55em; font-weight: 700; letter-spacing: -0.012em; }
.mitad h2 .id { font-family: var(--f-num); font-size: 0.6em; font-weight: 600; color: #0d1a2b; background: var(--ac-texto);
  border-radius: 5px; padding: 2px 9px; }
.mitad .pregunta { margin-top: -0.45em; font-size: 1.02em; line-height: 1.3; color: var(--ac-texto); font-weight: 560; }
.mitad .ecuacion { text-align: center; font-size: 1.75em; }
.mitad .idea { font-size: 0.95em; padding: 0.6em 0.85em; }

/* Lo que no cuadra y las ideas */
.diapo.cierre .cuerpo { display: flex; flex-direction: column; justify-content: safe center; font-size: 22px; }
.cierre h1 { font-size: 54px; line-height: 1.06; font-weight: 720; letter-spacing: -0.022em; }
.cierre .entrada { margin-top: 12px; font-size: 24px; line-height: 1.4; color: var(--texto-2); }
.difs { display: grid; grid-template-columns: repeat(3, 1fr); gap: 22px 26px; list-style: none; padding: 0; counter-reset: dif;
  font-size: 0.9em; }
.difs li { counter-increment: dif; border: 1px solid var(--linea); border-top: 3px solid var(--naranja); border-radius: 8px;
  background: #16151a; padding: 0.85em 1em 0.95em; line-height: 1.42; color: var(--texto-2); text-wrap: pretty; }
.difs li::before { content: counter(dif); font-family: var(--f-num); font-size: 0.95em; color: var(--naranja); margin-right: 8px; }
.difs li > b:first-of-type { color: var(--texto); font-weight: 650; }
.difs code { font-size: 0.78em; color: var(--texto); }
.ideas { list-style: none; padding: 0; counter-reset: idea; display: flex; flex-direction: column; gap: 0.6em; font-size: 1.26em; }
.ideas li { counter-increment: idea; position: relative; padding: 14px 0 14px 78px; border-top: 1px solid var(--linea);
  line-height: 1.42; color: var(--texto-2); text-wrap: pretty; }
.ideas li::before { content: counter(idea); position: absolute; left: 0; top: 6px; font-family: var(--f-num); font-size: 46px;
  font-weight: 400; color: var(--ac-texto); line-height: 1; }
.ideas li b { display: block; font-size: 1.12em; color: var(--texto); margin-bottom: 2px; }
.dos-cajas { display: grid; grid-template-columns: 1fr 1fr; gap: 26px; margin-top: 1.3em; font-size: 0.92em; }
.dos-cajas > div { border: 1px solid var(--linea); border-radius: 8px; background: #16171a; padding: 14px 18px; line-height: 1.45;
  color: var(--texto-2); text-wrap: pretty; }
.dos-cajas > div.aviso { border-color: #4a3218; background: #1d1710; }
.dos-cajas b { display: block; margin-bottom: 4px; }
.dos-cajas code { font-size: 0.8em; }

/* Pie y pasos */
.pie { position: absolute; left: 80px; right: 80px; bottom: 30px; display: flex; justify-content: space-between;
  align-items: center; font-size: 15px; color: var(--texto-3); }
.controles { display: flex; align-items: center; gap: 18px; }
.controles span { display: inline-flex; align-items: center; gap: 6px; }
kbd { display: inline-flex; align-items: center; justify-content: center; min-width: 26px; height: 24px; padding: 0 6px;
  border: 1px solid #3a3d43; border-bottom-width: 2px; border-radius: 5px; font-family: var(--f-num); font-size: 12px;
  color: var(--texto-2); background: #17181b; }
.contador { font-family: var(--f-num); font-size: 15px; color: var(--texto-2); min-width: 150px; text-align: right; }
[data-paso] { opacity: 0; transform: translateY(14px); filter: blur(6px);
  transition: opacity 0.6s var(--suave), transform 0.6s var(--suave), filter 0.6s var(--suave); }
[data-paso].visible { opacity: 1; transform: none; filter: none; }
@media (prefers-reduced-motion: reduce) {
  [data-paso] { transform: none; filter: none; transition: opacity 0.2s linear; }
  .diapo { transition: none; }
}
@page { size: 1920px 1080px; margin: 0; }
@media print {
  html, body { overflow: visible; height: auto; background: var(--suelo); }
  .diapo { position: relative; left: 0; top: 0; transform: none; visibility: visible; opacity: 1; break-after: page; }
  [data-paso] { opacity: 1 !important; transform: none !important; filter: none !important; }
  .controles { display: none; }
}
"""

GUION = """
(() => {
  const diapos = [...document.querySelectorAll('.diapo')];
  const pasosDe = d => [...d.querySelectorAll('[data-paso]')];
  const totalDe = d => Math.max(0, ...pasosDe(d).map(p => +p.dataset.paso)) + 1;
  let i = 0, k = 0, todo = false;
  const escalar = () => document.documentElement.style.setProperty('--escala',
    Math.min(innerWidth / 1920, innerHeight / 1080));
  function pintar() {
    diapos.forEach((d, j) => d.classList.toggle('actual', j === i));
    for (const p of pasosDe(diapos[i])) p.classList.toggle('visible', todo || +p.dataset.paso <= k);
    history.replaceState(null, '', '#' + (i + 1) + (todo ? '-todo' : ''));
  }
  function ir(j, paso = 0, verTodo = false) {
    i = Math.max(0, Math.min(diapos.length - 1, j));
    const t = totalDe(diapos[i]);
    k = paso < 0 ? t - 1 : Math.min(paso, t - 1);
    todo = verTodo;
    pintar();
  }
  function siguiente() {
    if (!todo && k < totalDe(diapos[i]) - 1) { k++; pintar(); }
    else if (i < diapos.length - 1) ir(i + 1);
  }
  function anterior() {
    if (!todo && k > 0) { k--; pintar(); }
    else if (i > 0) ir(i - 1, -1);
  }
  addEventListener('keydown', ev => {
    if (ev.altKey || ev.ctrlKey || ev.metaKey) return;
    const t = ev.key;
    if (['ArrowRight', 'ArrowDown', 'PageDown', ' ', 'Enter'].includes(t)) siguiente();
    else if (['ArrowLeft', 'ArrowUp', 'PageUp', 'Backspace'].includes(t)) anterior();
    else if (t === 'Home') ir(0);
    else if (t === 'End') ir(diapos.length - 1, -1);
    else if (t === 'a' || t === 'A') ir(i, todo ? k : -1, !todo);
    else return;
    ev.preventDefault();
  });
  addEventListener('click', ev => { if (!ev.target.closest('a')) siguiente(); });
  addEventListener('contextmenu', ev => { ev.preventDefault(); anterior(); });
  addEventListener('resize', escalar);
  addEventListener('beforeprint', () => diapos.forEach(d => pasosDe(d).forEach(p => p.classList.add('visible'))));
  addEventListener('afterprint', pintar);

  // Ajuste: si una fórmula o una ficha no caben, se reduce su letra (nunca se recorta en silencio).
  const escalaDe = el => (el.getBoundingClientRect().width / el.offsetWidth) || 1;
  const anchoDe = m => {
    // Todos los descendientes: Chrome a veces da a un <mrow> menos ancho que el de lo que lleva dentro.
    const rs = [...m.querySelectorAll('*')].map(x => x.getBoundingClientRect()).filter(r => r.width > 0);
    return rs.length ? Math.max(...rs.map(r => r.right)) - Math.min(...rs.map(r => r.left)) : 0;
  };
  const libreDe = c => { const s = getComputedStyle(c); return c.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight); };
  const mayorDe = c => Math.max(0, ...[...c.querySelectorAll('math')].map(anchoDe)) / escalaDe(c);
  function ajustarAlto(c) {
    for (let n = 0; n < 12 && c.scrollHeight > c.clientHeight + 1; n++)
      c.style.fontSize = parseFloat(getComputedStyle(c).fontSize) * 0.95 + 'px';
  }
  function ajustarAncho(c) {
    for (let n = 0; n < 10; n++) {
      const mayor = mayorDe(c), libre = libreDe(c);
      if (mayor <= libre + 0.5) break;
      c.style.fontSize = parseFloat(getComputedStyle(c).fontSize) * libre / mayor * 0.98 + 'px';
    }
  }
  function ajustar() {
    document.querySelectorAll('.cuerpo').forEach(ajustarAlto);
    document.querySelectorAll('.ecuacion, .cuenta').forEach(ajustarAncho);
    // Revisión que se puede leer desde fuera (p. ej. Chrome sin ventana): qué diapositivas aún se salen.
    const fuera = [];
    diapos.forEach((d, j) => {
      const c = d.querySelector('.cuerpo');
      if (c && c.scrollHeight > c.clientHeight + 1) fuera.push(`${j + 1} alto`);
      d.querySelectorAll('.ecuacion, .cuenta').forEach(x => { if (mayorDe(x) > libreDe(x) + 1) fuera.push(`${j + 1} ancho`); });
    });
    document.documentElement.dataset.desbordes = JSON.stringify(fuera);
  }
  escalar();
  const marca = location.hash.slice(1).match(/^(\\d+)(-todo)?$/);
  if (marca) ir(+marca[1] - 1, marca[2] ? -1 : 0, !!marca[2]); else ir(0);
  (document.fonts ? document.fonts.ready : Promise.resolve()).then(ajustar);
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


def _pie(texto: str, contador: str) -> str:
    return (f'<footer class="pie"><span>{texto}</span><span class="controles"><span><kbd>{FLECHA["derecha"]}</kbd> siguiente</span>'
            f'<span><kbd>{FLECHA["izquierda"]}</kbd> atrás</span><span><kbd>A</kbd> todo</span>'
            f'<span class="contador">{contador}</span></span></footer>')


def _tipo_lamina(f: dict) -> str:
    return "gráfico" if f["extra"].lstrip().startswith("<figure") else "tabla"


def _arriba(f: dict, tipo: str = "") -> str:
    """Primera línea de la cabecera de una ficha: número, tipo de lámina, parte y marca de recomendación."""
    rec = f" {g.REC}" if f.get("rec") else ""
    etiqueta = f'<span class="tipo">{e(tipo)}</span>' if tipo else ""
    return (f'<div class="arriba"><span class="id">{f["id"]}</span>{etiqueta}'
            f'<span>{f["parte"]} · {e(PARTES[f["parte"]][0])}</span>{rec}</div>')


# En el PDF la tabla de una ficha va justo debajo; en las diapositivas va en la siguiente (lámina) o no está.
_TABLA_DEBAJO = (("(tabla de abajo)", "(tabla de la diapositiva siguiente)"),
                 ("La tabla de abajo es", "La tabla de la diapositiva siguiente es"),
                 ("en la tabla.", "en la tabla de la diapositiva siguiente."))


def _ejemplo(f: dict, con_lamina: bool = True) -> str:
    """Texto del ejemplo adaptado a diapositivas: la tabla se cita en la diapositiva siguiente, o se quita la frase si no hay."""
    texto = f["ejemplo"]
    if con_lamina:
        for viejo, nuevo in _TABLA_DEBAJO:
            texto = texto.replace(viejo, nuevo)
    else:
        texto = re.sub(r"(?<=[.)])\s+[^.<]*\btabla\b[^.<]*\.", "", texto)
        assert "tabla" not in texto.split("</b>", 1)[-1], f"{f['id']}: el ejemplo aún cita una tabla que no está"
    return texto


def diapositiva_ficha(f: dict) -> str:
    """Una fórmula: pregunta y ecuación (paso 0), símbolos y código (1), ejemplo con cifras reales (2) y frase para clase (3)."""
    simbolos = "".join(f"<dt>{ecu(s, linea=True)}</dt><dd>{e(texto)}</dd>" for s, texto in f["simbolos"])
    codigo = " ".join(f"<code>{e(c)}</code>" for c in f["codigo"])
    return f"""
<header class="cab" data-paso="0">{_arriba(f)}<h1>{e(f['titulo'])}</h1><p class="pregunta">{e(f['pregunta'])}</p></header>
<div class="cuerpo">
 <div class="ecuacion" data-paso="0">{f['ecuacion']}</div>
 <div class="izq" data-paso="1"><dl class="simbolos">{simbolos}</dl><p class="codigo">Código: {codigo}</p></div>
 <div class="der" data-paso="2"><div class="ejemplo">{_ejemplo(f)}<div class="cuenta">{f.get('cuenta', '')}</div></div></div>
</div>
<p class="idea" data-paso="3"><b>En clase:</b>{e(f['idea'])}</p>"""


def _mitad(f: dict) -> str:
    """Una fórmula en media diapositiva: título, pregunta, ecuación, símbolos, ejemplo con cifras reales y frase para clase."""
    simbolos = "".join(f"<dt>{ecu(s, linea=True)}</dt><dd>{e(texto)}</dd>" for s, texto in f["simbolos"])
    return (f'<h2><span class="id">{f["id"]}</span>{e(f["titulo"])}</h2><p class="pregunta">{e(f["pregunta"])}</p>'
            f'<div class="ecuacion">{f["ecuacion"]}</div><dl class="simbolos">{simbolos}</dl>'
            f'<div class="ejemplo">{_ejemplo(f, con_lamina=False)}<div class="cuenta">{f.get("cuenta", "")}</div></div>'
            f'<p class="idea"><b>En clase:</b>{e(f["idea"])}</p>')


def diapositiva_par(antetitulo: str, titulo: str, sub: str, izq: dict, der: dict) -> str:
    """Dos fórmulas lado a lado: la de la izquierda en el paso 0 y la de la derecha en el 1."""
    return f"""
<header class="cab" data-paso="0"><div class="arriba"><span class="tipo">{e(antetitulo)}</span></div>
 <h1>{e(titulo)}</h1><p class="pregunta">{e(sub)}</p></header>
<div class="cuerpo">
 <div class="mitad" data-paso="0">{_mitad(izq)}</div>
 <div class="mitad" data-paso="1">{_mitad(der)}</div>
</div>"""


def diapositiva_lamina(f: dict) -> str:
    """El gráfico o la tabla de una ficha, a pantalla completa."""
    return f"""
<header class="cab" data-paso="0">{_arriba(f, _tipo_lamina(f))}<h1>{e(f['titulo'])}</h1>
 <p class="pregunta">{e(f['pregunta'])}</p></header>
<div class="cuerpo" data-paso="0">{a_oscuro(f['extra'])}</div>
<p class="idea" data-paso="0"><b>En clase:</b>{e(f['idea'])}</p>"""


def diapositiva_portada(d: dict, lista: list[dict], corta: bool = False) -> str:
    if corta:
        titulo = "Las fórmulas esenciales<br>del mapa"
        sub = ("Las fórmulas que deciden la nota y el color de cada provincia, de los filtros a la clase. Cada una con la pregunta "
               "que responde, sus símbolos, dónde está en el código y un ejemplo con cifras reales de A Coruña.")
        cuantas = "fórmulas: filtros, mín-máx, viabilidad técnica, demanda, red otorgada, idoneidad y clase"
        cuarta = (f'<div><div class="grande">{num(d["calc"]["ia"]["idoneidad"], 1)}</div><div class="texto">idoneidad de A Coruña '
                  'en el campus de IA: la cifra que se explica paso a paso</div></div>')
    else:
        titulo = "Las fórmulas del mapa<br>y de los modelos"
        sub = ("Cada fórmula con la pregunta que responde, sus símbolos y unidades, dónde está en el código y un ejemplo resuelto "
               "con cifras reales. Casi todos los ejemplos son de A Coruña.")
        cuantas = "fórmulas, del filtro eliminatorio al contraste de Diebold-Mariano"
        cuarta = (f'<div><div class="grande">{num(d["precio"], 2)}</div><div class="texto">€/MWh: precio de la luz del mapa, media '
                  f'de los 12 meses hasta {e(d["mes_ref"])}</div></div>')
    return f"""
<div class="titulo" data-paso="0">
 <div class="antetitulo">Proyecto 3 · Viabilidad de un CPD · datos hasta {e(d['mes_ref'])}</div>
 <h1>{titulo}</h1>
 <p class="sub">{e(sub)}</p>
</div>
<div class="numeros" data-paso="1">
 <div><div class="grande">{len(lista)}</div><div class="texto">{e(cuantas)}</div></div>
 <div><div class="grande">{num(d['comprobadas'])}</div><div class="texto">cifras recalculadas con el código del proyecto que coinciden
  con lo publicado</div></div>
 <div><div class="grande">52 × 4</div><div class="texto">provincias por tipo de CPD: edge 5 MW, colocation 50 MW, hiperescala 150 MW
  y campus de IA 300 MW</div></div>
 {cuarta}
</div>"""


def diapositiva_guia(d: dict) -> str:
    """La pregunta que ordena todo: de dónde sale la idoneidad de A Coruña en el campus de IA."""
    ia = d["calc"]["ia"]
    sub = d["cor"]["perfiles"]["ia"]["sub_scores"]
    pregunta = f"¿De dónde sale el {num(ia['idoneidad'], 1)} de A Coruña en el campus de IA?"
    formula = ecu(mi("Idoneidad"), IG, mn("0,1"), X, cn(d["red"][COR], 1), MAS, mn("0,9"), X, cn(ia["tecnica"], 1), IG,
                  cn(ia["idoneidad"], 1))
    pasos = [("Datos", "", "52 provincias, últimos 12 meses"), ("Filtros", "F1-F2", "¿entra o no?"), ("0-100", "F3", "mín-máx"),
             ("Bloques", "F4", "media"), ("Técnica", "F5", "media con pesos"), ("Idoneidad", "F6-F8", "+ demanda o red"),
             ("Clase", "F9", "tercios")]
    cadena = "".join(f'<div><b>{e(a)}</b>{f"<span class=f>{e(b)}</span>" if b else ""}{e(c)}</div>' for a, b, c in pasos)
    return f"""
<header class="cab" data-paso="0"><div class="arriba"><span class="tipo">La pregunta que guía todo</span></div>
 <h1>{e(pregunta)}</h1></header>
<div class="cuerpo">
 <div class="ecuacion" data-paso="0">{formula}</div>
 <p class="explica" data-paso="1">La red ya otorgada a grandes consumos en la provincia vale <b>{num(d['red'][COR], 1)}</b> sobre 100 y
  la viabilidad técnica, <b>{num(ia['tecnica'], 1)}</b>: la media de los 8 bloques con los pesos del campus de IA (energía
  {num(sub['energia'], 1)} × 0,40, agua {num(sub['agua_refrigeracion'], 1)} × 0,20…). Cada bloque es la media de sus indicadores
  pasados a 0-100 con mín-máx.</p>
 <div class="cadena" data-paso="2">{cadena}</div>
</div>"""


def diapositiva_parte(k: int, lista: list[dict]) -> str:
    titulo, texto = PARTES[k]
    items = "".join(f'<li><span class="id">{f["id"]}</span><span>{e(f["titulo"])}'
                    f'{" <span class=r>recomendación</span>" if f.get("rec") else ""}</span></li>'
                    for f in lista if f["parte"] == k)
    return f"""
<div></div>
<div class="cuerpo" data-paso="0">
 <div class="numero">{k}</div><h1>{e(titulo)}</h1><p class="sub">{e(texto)}</p>
 <ul class="lista-fichas">{items}</ul>
</div>"""


def diapositiva_diferencias(d: dict) -> str:
    items = g.diferencias(d)
    lis = "".join(f'<li data-paso="{1 + n // 3}"><b>{t}</b> {x}</li>' for n, (t, x) in enumerate(items))
    return f"""
<header class="cab cierre" data-paso="0"><div class="arriba"><span class="tipo">Antes de defenderlo</span></div>
 <h1>Lo que no cuadra entre la documentación y el código</h1>
 <p class="entrada">Al recalcular cada ejemplo han salido estas diferencias. Ninguna cambia el mapa publicado.</p></header>
<div class="cuerpo"><ol class="difs">{lis}</ol></div>"""


def diapositiva_ideas(d: dict) -> str:
    ideas = g.ideas_clase(d)
    items = "".join(f'<li data-paso="{n}"><b>{t}</b>{x}</li>' for n, (t, x) in enumerate(ideas))
    return f"""
<header class="cab cierre"><div class="arriba"><span class="tipo">Para cerrar</span></div>
 <h1>Cinco ideas para explicarlo en clase</h1></header>
<div class="cuerpo">
 <ol class="ideas">{items}</ol>
 <div class="dos-cajas" data-paso="{len(ideas)}">
  <div class="aviso"><b>Qué no se ha podido recalcular</b>La probabilidad de terremoto de cada provincia (necesita la fracción de
   cada celda que cae en la provincia, que no se publica) y el entrenamiento de los modelos (se leen sus previsiones guardadas, no
   se vuelven a entrenar).</div>
  <div><b>Cómo se han hecho</b>Las crea <code>docs/presentacion/formulas/presentacion.py</code> con las mismas cuentas que el PDF
   (<code>generar.py</code>): lee el mapa publicado ({e(d['version'])}) y el almacén DuckDB en solo lectura, recalcula cada ejemplo
   con las funciones del proyecto y comprueba {num(d['comprobadas'])} cifras con <code>assert</code>.</div>
 </div>
</div>"""


def diapositiva_cierre_corta(d: dict) -> str:
    """Cierre de la versión corta: las dos ideas del mapa, el dato que falta y dónde está todo lo demás."""
    ideas = g.ideas_clase(d)[:2]   # «El mapa es relativo» y «La idoneidad mezcla técnica y mercado»
    items = "".join(f'<li data-paso="{n}"><b>{t}</b>{x}</li>' for n, (t, x) in enumerate(ideas))
    titulo, texto = next((t, x) for t, x in g.diferencias(d) if t.startswith("La distancia a la subestación"))
    return f"""
<header class="cab cierre"><div class="arriba"><span class="tipo">Para cerrar</span></div>
 <h1>Dos ideas para explicarlo en clase</h1></header>
<div class="cuerpo">
 <ol class="ideas">{items}</ol>
 <div class="dos-cajas" data-paso="{len(ideas)}">
  <div class="aviso"><b>{titulo}</b>{texto}</div>
  <div><b>El resto, en la versión completa</b>Consumo, costes, VAN, precio de equilibrio y cómo se eligen y se examinan los
   modelos están en <code>Formulas_del_mapa_y_los_modelos.pdf</code> y en <code>Formulas_diapositivas.html</code> (38 fórmulas,
   con la misma numeración). Las cifras se recalculan con el código del proyecto: {num(d['comprobadas'])} comprobaciones.</div>
 </div>
</div>"""


def documento(d: dict, todas: list[dict], claves: tuple[str, ...] | None = None) -> tuple[str, int]:
    """HTML completo y número de diapositivas. Con ``claves``, solo esas fichas (versión corta, sin separadores de parte)."""
    corta = claves is not None
    lista = [f for f in todas if not corta or f["clave"] in claves]
    if corta:
        faltan = set(claves) - {f["clave"] for f in lista}
        assert not faltan, f"Fichas que no existen en generar.fichas(): {faltan}"
    diapos: list[tuple[str, str, str]] = [("portada", "Portada", diapositiva_portada(d, lista, corta)),
                                          ("guia", "Pregunta", diapositiva_guia(d))]
    for k in PARTES:
        de_parte = [x for x in lista if x["parte"] == k]
        if de_parte and not corta:
            diapos.append(("parte", f"Parte {k}", diapositiva_parte(k, lista)))
        for f in de_parte:
            diapos.append(("ficha", f["id"], diapositiva_ficha(f)))
            if f.get("extra"):
                diapos.append(("lamina", f'{f["id"]} · {_tipo_lamina(f)}', diapositiva_lamina(f)))
    if corta:
        diapos.append(("cierre", "Ideas", diapositiva_cierre_corta(d)))
    else:
        diapos += [("cierre", "No cuadra", diapositiva_diferencias(d)), ("cierre", "Ideas", diapositiva_ideas(d))]

    nombre = "Las fórmulas esenciales del mapa" if corta else "Las fórmulas del mapa y de los modelos"
    return _html(d, nombre, diapos)


def documento_clave(d: dict, todas: list[dict]) -> tuple[str, int]:
    """Las dos diapositivas de ``CLAVE``: cuatro fórmulas, dos por diapositiva."""
    por_clave = {f["clave"]: f for f in todas}
    faltan = {k for *_, a, b in CLAVE for k in (a, b)} - set(por_clave)
    assert not faltan, f"Fichas que no existen en generar.fichas(): {faltan}"
    diapos = [("par", f'{por_clave[a]["id"]} + {por_clave[b]["id"]}', diapositiva_par(ante, tit, sub, por_clave[a], por_clave[b]))
              for ante, tit, sub, a, b in CLAVE]
    return _html(d, "Las fórmulas clave del mapa", diapos)


def _html(d: dict, nombre: str, diapos: list[tuple[str, str, str]]) -> tuple[str, int]:
    """Página completa a partir de (clase, etiqueta, contenido) de cada diapositiva; devuelve el HTML y cuántas hay."""
    pie = f"Proyecto 3 · {nombre} · datos hasta {e(d['mes_ref'])}"
    total = len(diapos)
    secciones = "".join(f'<section class="diapo {clase}" data-etiqueta="{e(etiqueta)}">{cuerpo}'
                        f'{_pie(pie, f"{e(etiqueta)} · {n} / {total}")}</section>'
                        for n, (clase, etiqueta, cuerpo) in enumerate(diapos, start=1))
    fuentes = "\n".join(x for x in (
        _fuente("archivo", "archivo-latin-wght-normal.woff2", "Archivo P3", "100 900"),
        _fuente("martian-mono", "martian-mono-latin-wght-normal.woff2", "Martian Mono P3", "100 800"),
    ) if x)
    html = (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width">'
            f'<title>{nombre} · Proyecto 3</title>'
            f'<style>{ESTILO.replace("__FUENTES__", fuentes)}</style></head>'
            f'<body>{secciones}<script>{GUION}</script></body></html>')
    return html, total


def main() -> None:
    d = g.reunir()
    todas = g.fichas(d)
    d["comprobadas"] = len(g.COMPROBADAS)  # fichas() añade la de las referencias «Fn»
    salidas = [(SALIDA, documento(d, todas)), (SALIDA_CORTA, documento(d, todas, ESENCIALES)),
               (SALIDA_CLAVE, documento_clave(d, todas))]
    for ruta, (html, total) in salidas:
        ruta.write_text(html, encoding="utf-8")
        print(f"{ruta.relative_to(g.RAIZ)}  {total} diapositivas  {ruta.stat().st_size / 1e3:.0f} kB")
    print(f"{d['comprobadas']} comprobaciones superadas")


if __name__ == "__main__":
    main()
