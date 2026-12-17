"""Páginas HTML: una por tabla y la portada con las tres capas."""
from __future__ import annotations

import base64
import html
import json
import re
from pathlib import Path

from cpd.tablas_html.resumen import Grafico, Resumen, cantidad, miles, tipo_columna

AQUI = Path(__file__).parent
CAPAS = ("bronze", "silver", "gold")
QUE_ES = {
    "bronze": "Lo que llegó: las descargas, tal cual.",
    "silver": "Lo que es correcto: una tabla limpia por fuente.",
    "gold": "Lo que es útil: el panel final y los resultados de los modelos.",
}
PRIMERAS = ("panel_provincia_mes", "provincias_actual")  # las tablas principales de Gold abren su lista
_FUENTES = (
    ("Archivo Variable", "100 900", "62% 125%", "archivo/files/archivo-latin-wdth-normal.woff2"),
    ("Martian Mono Variable", "100 800", "75% 112.5%", "martian-mono/files/martian-mono-latin-wdth-normal.woff2"),
)
_TEMA = """
const raiz = document.documentElement, boton = document.getElementById("tema");
const poner = (t) => { raiz.dataset.tema = t; boton.textContent = t === "claro" ? "Fondo oscuro" : "Fondo claro"; };
let tema = "oscuro"; try { tema = localStorage.getItem("p3-tema") || tema; } catch {}
poner(tema);
boton.addEventListener("click", () => { poner(raiz.dataset.tema === "claro" ? "oscuro" : "claro");
  try { localStorage.setItem("p3-tema", raiz.dataset.tema); } catch {} });
"""
_BUSCAR_PORTADA = """
const normal = (t) => t.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
const vistas = { modelo: document.getElementById("por-modelo"), capa: document.getElementById("por-capa") };
const botones = [...document.querySelectorAll("[data-vista]")];
function mostrar(cual, guardar) {
  if (!vistas[cual]) return;
  for (const [k, v] of Object.entries(vistas)) if (v) v.hidden = k !== cual;
  for (const b of botones) { const si = b.dataset.vista === cual; b.setAttribute("aria-selected", String(si)); b.tabIndex = si ? 0 : -1; }
  if (guardar) { history.replaceState(null, "", "#" + cual); try { localStorage.setItem("p3-vista", cual); } catch {} }
}
for (const b of botones) b.addEventListener("click", () => mostrar(b.dataset.vista, true));
document.querySelector("[role=tablist]")?.addEventListener("keydown", (e) => {
  if (e.key !== "ArrowLeft" && e.key !== "ArrowRight") return;
  const b = botones[(botones.indexOf(document.activeElement) + 1) % botones.length];
  b.focus(); mostrar(b.dataset.vista, true);
});
let vista = location.hash.slice(1); try { vista = vista || localStorage.getItem("p3-vista"); } catch {}
if (vista) mostrar(vista);
const filas = [...document.querySelectorAll(".capas li")].map((li) => [li, normal(li.textContent)]);
const modelos = [...document.querySelectorAll(".modelo")].map((m) => [m, normal(m.dataset.buscar)]);
document.getElementById("buscar").addEventListener("input", (e) => {
  const partes = normal(e.target.value.trim()).split(/\\s+/).filter(Boolean);
  for (const [li, texto] of filas) li.hidden = !partes.every((p) => texto.includes(p));
  for (const s of document.querySelectorAll(".capas section")) s.querySelector(".nada").hidden = !!s.querySelector("li:not([hidden])");
  for (const [m, texto] of modelos) m.hidden = !partes.every((p) => texto.includes(p));
  const nada = document.getElementById("nada-modelo");
  if (nada) nada.hidden = modelos.some(([m]) => !m.hidden);
});
"""


def _e(texto) -> str:
    return html.escape(str(texto or ""))


def _medida(tabla: dict) -> str:
    if tabla["hojas"] > 1:
        return f"filas en {tabla['hojas']} hojas"
    return f"filas × {tabla['columnas']} columna{'' if tabla['columnas'] == 1 else 's'}"


def _recurso(nombre: str) -> str:
    return (AQUI / nombre).read_text(encoding="utf-8")


def hoja_de_fuentes(modulos: Path) -> str:
    """CSS con las letras de la web incrustadas. Si no están instaladas, el navegador usa las del sistema."""
    reglas = []
    for familia, peso, ancho, ruta in _FUENTES:
        fichero = modulos / "@fontsource-variable" / ruta
        if fichero.is_file():
            datos = base64.b64encode(fichero.read_bytes()).decode()
            reglas.append(f'@font-face{{font-family:"{familia}";font-style:normal;font-weight:{peso};font-stretch:{ancho};'
                          f"font-display:block;src:url(data:font/woff2;base64,{datos}) format('woff2')}}")
    return "\n".join(reglas)


def _documento(titulo: str, estilos: str, cuerpo: str, guion: str, raiz: str, capa: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="es" data-tema="oscuro">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(titulo)}</title>
<link rel="stylesheet" href="{raiz}datos/letras.css">
<style>
{estilos}</style>
</head>
<body{f' data-capa="{capa}"' if capa else ""}>
{cuerpo}
<script>{guion}</script>
</body>
</html>
"""


def _selector(hojas: list[dict]) -> str:
    """Desplegable con las hojas, agrupadas por fichero si vienen de varios."""
    if len(hojas) < 2:
        return ""
    partes, grupo = [], None
    for k, h in enumerate(hojas):
        if h["grupo"] != grupo:
            partes.append(("</optgroup>" if grupo else "") + (f'<optgroup label="{_e(h["grupo"])}">' if h["grupo"] else ""))
            grupo = h["grupo"]
        rotulo = f'{h["grupo"]} · {h["nombre"]}' if h["grupo"] else h["nombre"]
        partes.append(f'<option value="{k}">{_e(rotulo)} ({miles(h["filas"])} filas)</option>')
    return (f'<label class="hojas">Esta fuente trae {len(hojas)} hojas. Estás viendo <select class="campo" id="hoja">'
            f'{"".join(partes)}{"</optgroup>" if grupo else ""}</select></label>')


def _enlaces(relacion: str | None, existentes: dict[str, set[str]], raiz: str = "../") -> str:
    """«Sale de bronze: a, b; alimenta gold: c» con cada tabla enlazada a su página."""
    if not relacion:
        return ""
    partes = []
    for trozo in re.split(r";\s*", relacion):
        m = re.match(r"(?P<verbo>.+?) (?P<capa>bronze|silver|gold): (?P<tablas>.+)", trozo.strip())
        if not m:
            continue
        capa = m["capa"]
        tablas = ", ".join(f'<a href="{raiz}{capa}/{_e(t)}.html">{_e(t)}</a>' if t in existentes.get(capa, set()) else _e(t)
                           for t in re.split(r",\s*", m["tablas"]))
        partes.append(f"<span>{_e(m['verbo'])} {capa.capitalize()}: {tablas}</span>")
    return "".join(partes)


def hoja_inicial(capa: str, hojas: list[dict]) -> int:
    """Hoja que se ve al abrir la tabla: en Bronze, la que tiene más datos (los Excel empiezan por avisos legales);
    en el resto, la primera."""
    if capa != "bronze" or not hojas:
        return 0
    return max(range(len(hojas)), key=lambda k: hojas[k]["filas"] * len(hojas[k]["columnas"]))


def pagina_tabla(capa: str, nombre: str, titulo: str, origen: str, relacion: str | None, hojas: list[dict],
                 incrustados: dict[int, str], existentes: dict[str, set[str]]) -> str:
    """Página de una tabla: sus hojas, el primer trozo de filas y el visor que pide los demás."""
    inicial = hoja_inicial(capa, hojas)
    meta = json.dumps({"ruta": f"{capa}/{nombre}", "inicial": inicial, "hojas": hojas}, ensure_ascii=False, separators=(",", ":"))
    seguro = {k: v.replace("</", "<\\/") for k, v in incrustados.items()}
    trozos = "\n".join(f'<script type="application/json" data-trozo="{k}">{v}</script>' for k, v in seguro.items())
    origen_html = (f"<span>Original: <code>{_e(origen)}</code></span>" if origen.startswith("data/") else "")
    cuerpo = f"""<header>
  <div class="linea-1">
    <a class="pildora" href="../index.html">Todas las tablas</a>
    <h1><a class="capa" href="../{capa}.html" title="Resumen de {capa.capitalize()}">{capa.capitalize()}</a> {_e(titulo or nombre)}</h1>
    <div class="mandos">
      <input class="campo" id="buscar" type="search" placeholder="Buscar en toda la tabla" aria-label="Buscar en toda la tabla">
      <form id="ir-a"><label for="ir">Ir a la fila</label><input class="campo" id="ir" type="number" min="1" inputmode="numeric"></form>
      <button class="pildora" id="tema" type="button">Fondo claro</button>
    </div>
  </div>
  <p class="datos"><span><code>{_e(nombre)}</code></span><span class="cifra" id="medidas"></span>{origen_html}{_enlaces(relacion, existentes)}</p>
  {_selector(hojas)}
  <p id="nota"></p>
</header>
<canvas id="mapa" role="img" aria-label="Parte de la tabla ya cargada"></canvas>
<div id="lienzo" tabindex="0" role="region" aria-label="Filas de la tabla">
  <div id="alto"><div id="marco"><table id="tabla">
    <colgroup id="anchos"></colgroup><thead><tr id="cabecera"></tr></thead><tbody id="cuerpo"></tbody>
  </table></div></div>
</div>
<footer><span id="donde"></span><span id="aviso" role="status"></span><span id="cargado"></span></footer>
<script type="application/json" id="meta">{meta.replace("</", "<" + chr(92) + "/")}</script>
{trozos}"""
    return _documento(f"{nombre} · {capa.capitalize()}", _recurso("comun.css") + _recurso("visor.css"), cuerpo,
                      _TEMA + _recurso("visor.js"), "../", capa)


def _nombre_pagina(capa: str, esquema: str | None, tabla: str) -> str:
    """Nombre de la página de una tabla: la tabla, o esquema_tabla si el esquema no es el de la capa (dw en Gold)."""
    return tabla if esquema in (None, capa) else f"{esquema}_{tabla}"


def _por_modelo(tablas: list[dict], linaje: list[dict]) -> str:
    """Una tarjeta por modelo con las tablas que usa y escribe en Bronze, Silver y Gold, cada una enlazada a su página.

    El papel se marca cuando no es el de siempre en esa capa: en Bronze y Silver se usa (entrada); en Gold se escribe
    (salida). «vía panel»: le llega a través de panel_provincia_mes.
    """
    por_nombre = {(t["capa"], t["nombre"]): t for t in tablas}
    grupos: dict[str, list[dict]] = {}
    for fila in linaje:
        grupos.setdefault(fila["modelo"], []).append(fila)
    nombres = {m: filas[0].get("nombre_modelo") or m for m, filas in grupos.items()}
    tarjetas = []
    for modelo, filas in grupos.items():
        columnas, buscar = [], [modelo, nombres[modelo]]
        for capa in CAPAS:
            habitual = "salida" if capa == "gold" else "entrada"
            items = []
            for f in (f for f in filas if f["capa"] == capa):
                nombre = _nombre_pagina(capa, f.get("esquema"), f["tabla"])
                tabla = por_nombre.get((capa, nombre))
                buscar += [nombre, (tabla or {}).get("titulo") or ""]
                papel = (f.get("papel") or "").replace("entrada (vía panel)", "vía panel")
                marca = f' <span class="papel">{_e(papel)}</span>' if papel and papel != habitual else ""
                if tabla:
                    ayuda = f'{tabla["titulo"] or nombre} · {miles(tabla["filas"])} filas'
                    enlace = f'<a href="{capa}/{_e(nombre)}.html" title="{_e(ayuda)}">{_e(nombre)}</a>'
                else:
                    enlace = f"<span>{_e(nombre)}</span>"
                items.append(f'<li class="m">{enlace}{marca}</li>')
            vacia = '<li class="m vacio">—</li>'
            columnas.append(f'<div class="col {capa}"><h4><a href="{capa}.html">{capa.capitalize()}</a></h4>'
                            f'<ul>{"".join(items) or vacia}</ul></div>')
        otros = [f["tabla"] for f in filas if f["capa"] == "modelo"]
        extra = ("<p class=\"otros\">Usa también lo que calculan: " + ", ".join(
            f'<a href="#m-{_e(o)}">{_e(nombres.get(o, o))}</a>' for o in otros) + ".</p>") if otros else ""
        usa = sum(1 for f in filas if f["capa"] in CAPAS and (f.get("papel") or "").startswith("entrada"))
        escribe = sum(1 for f in filas if f.get("papel") == "salida")
        cuenta = " · ".join(x for x in (f"usa {usa}" if usa else "", f"escribe {escribe}" if escribe else "") if x)
        tarjetas.append(f'<article class="modelo" id="m-{_e(modelo)}" data-buscar="{_e(" ".join(buscar))}">'
                        f'<h3>{_e(nombres[modelo])} <code>{_e(modelo)}</code><span class="cuenta">{cuenta}</span></h3>'
                        f'{extra}<div class="flujo">{"".join(columnas)}</div></article>')
    return f"""<div id="por-modelo" role="tabpanel" aria-labelledby="pes-modelo">
    <p class="ayuda">Qué tablas usa cada modelo en cada capa y cuáles escribe. En Bronze y Silver las usa; en Gold, las
      escribe, salvo las marcadas «entrada». «vía panel»: le llega a través de <code>panel_provincia_mes</code>. Pulsa una
      tabla para abrir sus filas.</p>
    <div class="modelos">{"".join(tarjetas)}</div>
    <p class="nada" id="nada-modelo" hidden>Ningún modelo usa una tabla que coincida.</p>
  </div>"""


def portada(tablas: list[dict], fecha: str, linaje: list[dict] | None = None) -> str:
    """Portada con dos vistas: por modelo (si hay meta.linaje) y por capa, en tres columnas.

    Args:
        tablas: cada una con capa, nombre, titulo, filas, columnas y hojas.
        linaje: filas de meta.linaje (modelo, nombre_modelo, capa, esquema, tabla, papel).
    """
    secciones = []
    for capa in CAPAS:
        propias = [t for t in tablas if t["capa"] == capa]
        filas = "".join(
            f'<li><a href="{capa}/{_e(t["nombre"])}.html"><span class="que">{_e(t["titulo"] or t["nombre"])}</span>'
            f'<span class="nombre">{_e(t["nombre"])}</span><span class="filas cifra">{miles(t["filas"])}</span>'
            f'<span class="cols">{_medida(t)}</span></a></li>'
            for t in sorted(propias, key=lambda t: t["nombre"] not in PRIMERAS))
        secciones.append(
            f'<section class="{capa}" aria-labelledby="h-{capa}"><div class="cabeza"><h2 id="h-{capa}">'
            f'<a class="ir-capa" href="{capa}.html">{capa.capitalize()}<span class="flecha" aria-hidden="true">→</span></a>'
            f'<span class="cifra">{len(propias)} tablas, {miles(sum(t["filas"] for t in propias))} filas</span></h2>'
            f'<p>{QUE_ES[capa]} <a class="ver" href="{capa}.html">Qué se hizo, gráficos y columnas</a></p></div>'
            f'<ul>{filas}</ul><p class="nada" hidden>Ninguna tabla coincide.</p></section>')
    modelos = _por_modelo(tablas, linaje) if linaje else ""
    pestanas = ("""<div class="vistas" role="tablist" aria-label="Cómo ver las tablas">
    <button class="pildora" type="button" role="tab" id="pes-modelo" aria-controls="por-modelo" aria-selected="true" data-vista="modelo">Por modelo</button>
    <button class="pildora" type="button" role="tab" id="pes-capa" aria-controls="por-capa" aria-selected="false" tabindex="-1" data-vista="capa">Por capa</button>
  </div>""" if modelos else "")
    capas = (f'<div id="por-capa" role="tabpanel" aria-labelledby="pes-capa" hidden><div class="capas">{"".join(secciones)}'
             f'</div></div>' if modelos else f'<div id="por-capa"><div class="capas">{"".join(secciones)}</div></div>')
    cuerpo = f"""<main>
  <div class="arriba">
    <div><h1>Los datos del proyecto, tabla a tabla</h1>
      <p>De la descarga original al resultado. Pulsa una capa para ver qué se hizo en ella, con gráficos y las columnas de cada tabla, o una tabla para abrir sus filas: se cargan al bajar. Copia hecha el {_e(fecha)}; los ficheros originales no se tocan.</p></div>
    <div class="mandos"><input class="campo" id="buscar" type="search" placeholder="Buscar una tabla o un modelo (paro, NASA, demanda…)" aria-label="Buscar una tabla o un modelo">
      <button class="pildora" id="tema" type="button">Fondo claro</button></div>
  </div>
  {pestanas}
  {modelos}
  {capas}
</main>"""
    return _documento("Los datos del proyecto: Bronze, Silver y Gold", _recurso("comun.css") + _recurso("portada.css"),
                      cuerpo, _TEMA + _BUSCAR_PORTADA, "")


_BUSCAR_CAPA = """
const normal = (t) => t.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
const tablas = [...document.querySelectorAll(".tabla")].map((li) => [li, normal(li.textContent),
  normal(li.querySelector(".cabeza-tabla").textContent + li.querySelector(".datos").textContent)]);
const cuenta = document.getElementById("cuenta"), nada = document.querySelector(".nada");
document.getElementById("buscar").addEventListener("input", (e) => {
  const partes = normal(e.target.value.trim()).split(/\\s+/).filter(Boolean);
  let vistas = 0;
  for (const [li, texto, cabeza] of tablas) {
    li.hidden = !partes.every((p) => texto.includes(p));
    vistas += li.hidden ? 0 : 1;
    // Si solo coincide una columna, se abre la lista de columnas para verla.
    const detalles = li.querySelector("details");
    if (detalles && partes.length) detalles.open = !li.hidden && !partes.every((p) => cabeza.includes(p));
  }
  cuenta.textContent = partes.length ? `${vistas} de ${tablas.length}` : "";
  nada.hidden = vistas > 0;
});
"""


def _con_codigo(texto: str) -> str:
    """Escapa el texto y pinta como código lo que va entre `comillas invertidas`."""
    return "".join(f"<code>{p}</code>" if k % 2 else p for k, p in enumerate(_e(texto).split("`")))


def _grafico(grafico: Grafico) -> str:
    """Barras horizontales en HTML: la etiqueta, la barra (proporcional a la mayor) y el valor escrito."""
    tope = max((b.valor for b in grafico.barras), default=0) or 1
    filas = "".join(
        f'<li title="{_e(b.etiqueta)}: {_e(b.texto)}"><span class="et">{_e(b.etiqueta)}</span>'
        f'<span class="pista"><span class="b" style="width:{max(b.valor / tope * 100, 0.5):.2f}%"></span></span>'
        f'<span class="v cifra">{_e(b.texto)}</span></li>' for b in grafico.barras)
    return (f'<figure class="grafico"><figcaption><h3>{_e(grafico.titulo)}</h3><p>{_e(grafico.nota)}</p>'
            f'</figcaption><ol class="barras">{filas}</ol></figure>')


def _recorrido(actual: str, totales: dict[str, tuple[int, int]]) -> str:
    """Bronze → Silver → Gold, con las tablas y filas de cada capa; la actual, marcada."""
    pasos = []
    for capa in CAPAS:
        tablas, filas = totales.get(capa, (0, 0))
        de = " de" if filas >= 1_000_000 else ""
        marca = ' aria-current="page"' if capa == actual else ""
        pasos.append(f'<li class="{capa}"><a href="{capa}.html"{marca}><span class="nombre">{capa.capitalize()}</span>'
                     f'<span class="cifra">{miles(tablas)} tablas · {cantidad(filas)}{de} filas</span></a></li>')
    return f'<nav class="recorrido" aria-label="Las tres capas"><ol>{"".join(pasos)}</ol></nav>'


def _columnas(tabla: dict) -> str:
    """Lista desplegable con las columnas de la tabla: posición, nombre, tipo y, si la hay, qué es."""
    campos = tabla.get("campos") or []
    if not campos:
        return ""
    descripciones = tabla.get("descripciones") or {}
    con_que = any((descripciones.get(n) or (None, None))[1] for n, _ in campos)
    filas = []
    for k, (nombre, tipo_visor) in enumerate(campos, 1):
        tipo, que = descripciones.get(nombre) or (None, None)
        filas.append(f'<tr><td class="cifra">{k}</td><td><code>{_e(nombre)}</code></td>'
                     f'<td>{_e(tipo_columna(tipo, tipo_visor))}</td>{f"<td>{_e(que)}</td>" if con_que else ""}</tr>')
    hojas = (f'<p class="nota-hojas">Esta fuente trae {tabla["hojas"]} hojas; aquí, las columnas de '
             f'«{_e(tabla["hoja"])}». Las demás se eligen al abrir la tabla.</p>'
             if tabla.get("hojas", 1) > 1 and tabla.get("hoja") else "")
    cabecera = "<th>#</th><th>Columna</th><th>Tipo</th>" + ("<th>Qué es</th>" if con_que else "")
    n = len(campos)
    return (f'<details><summary>Ver sus {n} columna{"" if n == 1 else "s"}</summary>{hojas}<div class="marco-col">'
            f'<table class="columnas-tabla"><thead><tr>{cabecera}</tr></thead><tbody>{"".join(filas)}</tbody></table>'
            f'</div></details>')


def _ficha(capa: str, tabla: dict, existentes: dict[str, set[str]]) -> str:
    enlace = f'{capa}/{_e(tabla["nombre"])}.html'
    n = tabla["columnas"]
    forma = f'en {tabla["hojas"]} hojas' if tabla.get("hojas", 1) > 1 else f'{n} columna{"" if n == 1 else "s"}'
    origen = tabla.get("origen") or ""
    datos = f'<span><code>{_e(tabla["nombre"])}</code></span>'
    if origen.startswith("data/"):
        datos += f"<span>Original: <code>{_e(origen)}</code></span>"
    datos += _enlaces(tabla.get("relacion"), existentes, "")
    return (f'<li class="tabla" id="t-{_e(tabla["nombre"])}"><div class="cabeza-tabla">'
            f'<a class="que" href="{enlace}">{_e(tabla["titulo"] or tabla["nombre"])}</a>'
            f'<span class="filas cifra">{miles(tabla["filas"])} filas · {forma}</span>'
            f'<a class="pildora abrir" href="{enlace}">Abrir tabla <span aria-hidden="true">→</span></a></div>'
            f'<p class="datos">{datos}</p>{_columnas(tabla)}</li>')


def pagina_capa(capa: str, tablas: list[dict], resumen: Resumen, totales: dict[str, tuple[int, int]],
                existentes: dict[str, set[str]], fecha: str) -> str:
    """Página de una capa: qué se hizo en ella (cifras, pasos y gráficos) y debajo todas sus tablas.

    Args:
        tablas: las de la capa, con nombre, titulo, filas, columnas y hojas; y, si se saben, hoja, campos
            ([[columna, tipo del visor], ...]), origen, relacion y descripciones ({columna: (tipo DuckDB, qué es)}).
        totales: (tablas, filas) de cada capa, para el recorrido Bronze → Silver → Gold.
        existentes: nombres de las tablas de cada capa, para enlazar las relaciones.
    """
    nombre = capa.capitalize()
    cifras = "".join(f'<li><span class="num cifra">{_e(valor)}</span><span class="que">{_e(que)}</span></li>'
                     for valor, que in resumen.cifras)
    pasos = "".join(f"<li>{_con_codigo(p)}</li>" for p in resumen.puntos)
    fichas = "".join(_ficha(capa, t, existentes)
                     for t in sorted(tablas, key=lambda t: (t["nombre"] not in PRIMERAS, t["nombre"])))
    cuerpo = f"""<header class="arriba-capa">
  <div class="migas"><a class="pildora" href="index.html"><span aria-hidden="true">←</span> Todas las tablas</a>
    <button class="pildora" id="tema" type="button">Fondo claro</button></div>
  <h1><span class="capa">{nombre}</span><span class="lema">{_e(QUE_ES[capa])}</span></h1>
  {_recorrido(capa, totales)}
</header>
<main>
  <section class="hecho" aria-labelledby="h-hecho">
    <h2 id="h-hecho">Qué se ha hecho</h2>
    <div class="hecho-rejilla"><ol class="pasos">{pasos}</ol><ul class="cifras">{cifras}</ul></div>
    <div class="graficos">{"".join(_grafico(g) for g in resumen.graficos)}</div>
  </section>
  <section class="lista" aria-labelledby="h-tablas">
    <div class="cabeza-lista"><h2 id="h-tablas">Las {len(tablas)} tablas de {nombre}</h2>
      <input class="campo" id="buscar" type="search" placeholder="Buscar tabla o columna" aria-label="Buscar tabla o columna">
      <span id="cuenta" role="status"></span></div>
    <ul class="tablas">{fichas}</ul>
    <p class="nada" hidden>Ninguna tabla ni columna coincide.</p>
  </section>
  <p class="pie">Página hecha el {_e(fecha)}. Las cifras y los gráficos salen de los metadatos del almacén
    (<code>meta.catalogo</code>, <code>meta.linaje</code> y <code>meta.columnas</code>) y de las filas de cada tabla.</p>
</main>"""
    return _documento(f"{nombre}: qué se hizo y sus tablas", _recurso("comun.css") + _recurso("capa.css"), cuerpo,
                      _TEMA + _BUSCAR_CAPA, "", capa)
