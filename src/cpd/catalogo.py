"""
Catálogo de todos los datos del proyecto (Bronze, Silver y Gold) para abrirlos a mano.

Lee el almacén DuckDB (por defecto, el de la publicación activa) y escribe en data/almacen/catalogo/:

  index.html                    por modelo y por capa, cada tabla con TODAS sus columnas (tipo y descripción), su
                                origen y enlaces para abrir el fichero original, su carpeta y sus filas
  filas/<capa>/<tabla>.html     todas las filas de cada tabla Silver y Gold (se cargan por tramos al bajar, con
                                filtro y orden por columna); de Bronze CSV, las primeras filas
  datos/<capa>/<tabla>.csv      cada tabla Silver y Gold en CSV para Excel en español (separador «;», coma decimal,
                                UTF-8 con BOM). Las tablas que son documentos JSON se copian tal cual (.json)

Bronze no se copia: sus ficheros ya están en data/raw y el catálogo enlaza a ellos.

Uso:
  python -m cpd.catalogo            genera el catálogo del almacén publicado
  python -m cpd.catalogo --abrir    y lo abre en el navegador
"""
from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import math
import shutil
import webbrowser
from pathlib import Path

import duckdb
import pandas as pd

from cpd.config import RUTA_RAIZ

SALIDA = RUTA_RAIZ / "data" / "almacen" / "catalogo"
TRAMO = 100  # filas que se añaden en el visor cada vez que el final de la tabla entra en pantalla
MAX_FILAS_VISOR = 250_000
FILAS_MUESTRA_BRONZE = 2_000
CARACTERES_EXTRACTO_JSON = 6_000
CAPAS = ("bronze", "silver", "gold")
QUE_ES = {
    "bronze": "Lo que llegó: descargas y respuestas de las APIs tal cual (data/raw). No se toca nunca.",
    "silver": "Lo que es correcto: una tabla limpia, tipada y validada por fuente (data/curated/tablas).",
    "gold": "Lo que es útil: panel provincia-mes, salidas de los modelos y tablas del almacén.",
}
VACIOS = ("", "nan", "NaN", "None", "<NA>", "NaT", "inf", "-inf")


def _e(texto) -> str:
    if texto is None or texto is pd.NA or (isinstance(texto, float) and math.isnan(texto)):
        return ""
    return html.escape(str(texto))


def _nombre_fichero(esquema: str, tabla: str) -> str:
    return tabla if esquema in CAPAS else f"{esquema}_{tabla}"


def _num(valor, decimales: int = 0) -> str:
    """Número con formato español: 1.234.567 o 1.234,5."""
    if valor is None or valor is pd.NA or (isinstance(valor, float) and math.isnan(valor)):
        return "—"
    texto = f"{float(valor):,.{decimales}f}" if decimales else f"{int(round(float(valor))):,}"
    return texto.replace(",", " ").replace(".", ",").replace(" ", ".")


def _presente(valor) -> bool:
    return valor is not None and valor is not pd.NA and not (isinstance(valor, float) and math.isnan(valor)) \
        and valor != ""


# ----------------------------------------------------------------------------------------------------------------
# Visor de filas
# ----------------------------------------------------------------------------------------------------------------
_ESTILO_BASE = """
:root { color-scheme: light dark; --fondo:#f7f7f5; --papel:#fff; --tinta:#1b1b1f; --suave:#5d5d66; --linea:#e2e2e6;
  --cabecera:#f0f0f2; --marca:#fff1c9; --foco:#2f5bd3; --bronze:#8a5a2b; --silver:#56606c; --gold:#7d6300; }
@media (prefers-color-scheme: dark) { :root { --fondo:#141417; --papel:#1c1c20; --tinta:#ececf0; --suave:#a3a3ad;
  --linea:#303037; --cabecera:#25252b; --marca:#3a3220; --foco:#8fb0ff; --bronze:#d9a066; --silver:#b4bcc8;
  --gold:#e3c45a; } }
* { box-sizing:border-box; }
body { margin:0; font:14px/1.5 system-ui, "Segoe UI", sans-serif; background:var(--fondo); color:var(--tinta); }
a { color:var(--foco); }
:focus-visible { outline:2px solid var(--foco); outline-offset:2px; }
code, pre { font:12.5px/1.45 ui-monospace, "Cascadia Mono", Consolas, monospace; }
"""

_SCRIPT_FILAS = """
const { columnas, filas } = JSON.parse(document.getElementById("datos").textContent);
const TRAMO = __TRAMO__;
const fmt = new Intl.NumberFormat("es-ES", { maximumFractionDigits: 3 });
const entero = new Intl.NumberFormat("es-ES");
const normal = (t) => String(t).normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
const texto = (v, c) => v === null ? "" : c.tipo === "num" ? fmt.format(v) : c.tipo === "bool" ? (v ? "Sí" : "No") : v;
let indice = null;
const indiceDe = () => indice ??= filas.map((f) => normal(f.map((v, i) => texto(v, columnas[i]) + " " + (v ?? "")).join(" ")));
let vista = filas.map((_, i) => i), pintadas = 0, orden = { col: -1, dir: 1 };
const cuerpo = document.getElementById("cuerpo"), estado = document.getElementById("estado");
const pie = document.getElementById("pie"), fin = document.getElementById("fin");
const cabecera = document.getElementById("cabecera");
const escapar = (t) => t.replace(/[&<>"]/g, (x) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[x]);
cabecera.innerHTML = '<th class="n" scope="col"><button type="button" disabled>#</button></th>' + columnas.map((c, i) =>
  `<th scope="col" class="${c.tipo === "num" ? "num" : ""}" aria-sort="none"><button type="button" data-col="${i}">${escapar(c.nombre)}</button></th>`).join("");
const fijarAlto = () => document.documentElement.style.setProperty("--alto-cabecera", document.querySelector("header").offsetHeight + "px");
fijarAlto(); addEventListener("resize", fijarAlto);
function pintarTramo() {
  const hasta = Math.min(pintadas + TRAMO, vista.length), trozo = document.createDocumentFragment();
  for (let k = pintadas; k < hasta; k++) {
    const fila = filas[vista[k]], tr = document.createElement("tr");
    const n = document.createElement("td"); n.className = "n"; n.textContent = entero.format(vista[k] + 1); tr.append(n);
    fila.forEach((v, i) => {
      const td = document.createElement("td"), c = columnas[i];
      td.textContent = v === null ? "—" : texto(v, c);
      if (v === null) td.className = "vacio"; else if (c.tipo === "num") td.className = "num";
      else if (c.tipo === "bool" && v) td.className = "si";
      if (c.tipo === "txt" && v && v.length > 60) td.title = v;
      tr.append(td);
    });
    trozo.append(tr);
  }
  cuerpo.append(trozo); pintadas = hasta;
  estado.textContent = `Mostrando ${entero.format(pintadas)} de ${entero.format(vista.length)} filas` +
    (vista.length < filas.length ? ` (filtradas de ${entero.format(filas.length)})` : "");
  pie.textContent = pintadas < vista.length ? "Baja para cargar más filas…" : (vista.length ? "Fin de la tabla." : "Ninguna fila coincide con el filtro.");
}
function rellenar() { while (pintadas < vista.length && fin.getBoundingClientRect().top < innerHeight + 600) pintarTramo(); }
function reiniciar() { cuerpo.replaceChildren(); pintadas = 0; pintarTramo(); rellenar(); }
new IntersectionObserver((e) => { if (e.some((x) => x.isIntersecting) && pintadas < vista.length) { pintarTramo(); rellenar(); } },
  { rootMargin: "0px 0px 600px 0px" }).observe(fin);
function aplicar() {
  const q = normal(document.getElementById("filtro").value.trim());
  const partes = q ? q.split(/\\s+/) : [];
  vista = filas.map((_, i) => i);
  if (partes.length) { const ind = indiceDe(); vista = vista.filter((i) => partes.every((p) => ind[i].includes(p))); }
  if (orden.col >= 0) {
    const i = orden.col;
    vista.sort((a, b) => { const x = filas[a][i], y = filas[b][i];
      if (x === null && y === null) return a - b; if (x === null) return 1; if (y === null) return -1;
      return (x < y ? -1 : x > y ? 1 : 0) * orden.dir || a - b; });
  }
  reiniciar();
}
let espera;
document.getElementById("filtro").addEventListener("input", () => { clearTimeout(espera); espera = setTimeout(aplicar, 150); });
cabecera.addEventListener("click", (e) => {
  const boton = e.target.closest("button[data-col]"); if (!boton) return;
  const col = Number(boton.dataset.col);
  orden = { col, dir: orden.col === col ? -orden.dir : 1 };
  cabecera.querySelectorAll("th").forEach((th) => th.setAttribute("aria-sort", "none"));
  boton.parentElement.setAttribute("aria-sort", orden.dir === 1 ? "ascending" : "descending");
  aplicar();
});
aplicar();
"""

_ESTILO_FILAS = """
header { position:sticky; top:0; z-index:2; background:var(--papel); border-bottom:1px solid var(--linea);
  padding:10px 20px; display:flex; flex-wrap:wrap; gap:4px 20px; align-items:center; }
h1 { font-size:16px; margin:0; font-weight:600; }
.sub { color:var(--suave); font-size:12.5px; width:100%; margin:0; }
.estado { color:var(--suave); font-variant-numeric:tabular-nums; }
.buscador { margin-left:auto; }
.buscador input { font:inherit; color:inherit; background:var(--fondo); border:1px solid var(--linea);
  border-radius:6px; padding:6px 10px; width:min(320px, 80vw); }
main { padding:0 20px 40px; }
table { border-collapse:separate; border-spacing:0; font-size:13px; margin-top:12px; min-width:100%;
  background:var(--papel); }
th, td { padding:5px 12px; border-bottom:1px solid var(--linea); white-space:nowrap; text-align:left;
  max-width:520px; overflow:hidden; text-overflow:ellipsis; }
th { position:sticky; top:var(--alto-cabecera, 64px); z-index:1; background:var(--cabecera); font-weight:600;
  padding:0; }
th button { all:unset; display:block; padding:7px 12px; cursor:pointer; width:100%; box-sizing:border-box; }
th button:focus-visible { outline:2px solid var(--foco); outline-offset:-2px; }
th[aria-sort="ascending"] button::after { content:" ▲"; font-size:10px; }
th[aria-sort="descending"] button::after { content:" ▼"; font-size:10px; }
.num { text-align:right; font-variant-numeric:tabular-nums; }
.n { color:var(--suave); text-align:right; font-variant-numeric:tabular-nums; }
td.si { background:var(--marca); font-weight:600; }
td.vacio { color:var(--suave); }
#fin { height:1px; }
.pie { color:var(--suave); padding:14px 0; }
"""


def _columnas_visor(df: pd.DataFrame) -> tuple[list[dict], list[list]]:
    """Columnas con su tipo (num, bool, txt) y filas listas para JSON (vacíos como null)."""
    def a_texto(v) -> str:
        if v is None or v is pd.NA:
            return ""
        if not isinstance(v, (list, dict, tuple)) and pd.isna(v):
            return ""
        return str(v)

    df = df.copy()
    for nombre in df.columns:
        serie = df[nombre]
        # Las columnas DATE llegan de DuckDB como fecha y hora a medianoche: se muestran solo como fecha.
        if pd.api.types.is_datetime64_any_dtype(serie) and serie.dropna().dt.normalize().equals(serie.dropna()):
            df[nombre] = serie.dt.strftime("%Y-%m-%d")
    texto = df.apply(lambda serie: serie.map(a_texto)) if len(df.columns) else df
    columnas = []
    for nombre in texto.columns:
        valores = texto[nombre]
        llenos = valores[~valores.isin(VACIOS)]
        if not llenos.empty and llenos.isin(["True", "False"]).all():
            tipo = "bool"
        elif (not llenos.empty and pd.to_numeric(llenos, errors="coerce").notna().all()
              and not llenos.str.match(r"^0\d").any()):
            tipo = "num"
        else:
            tipo = "txt"
        columnas.append({"nombre": str(nombre), "tipo": tipo})
    filas = []
    for registro in texto.itertuples(index=False):
        fila = []
        for valor, col in zip(registro, columnas):
            if valor in VACIOS:
                fila.append(None)
            elif col["tipo"] == "num":
                numero = float(valor)
                fila.append(numero if math.isfinite(numero) else None)
            elif col["tipo"] == "bool":
                fila.append(valor == "True")
            else:
                fila.append(valor)
        filas.append(fila)
    return columnas, filas


def pagina_filas(df: pd.DataFrame, titulo: str, subtitulo: str, volver: str = "../../index.html") -> str:
    """Página HTML con todas las filas de df: carga por tramos al bajar, filtro sin tildes y orden por columna.

    subtitulo es HTML ya escapado.
    """
    columnas, filas = _columnas_visor(df)
    datos = json.dumps({"columnas": columnas, "filas": filas}, ensure_ascii=False, separators=(",", ":"),
                       allow_nan=False).replace("</", "<\\/")
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_e(titulo)} · P3 CPD</title>
<style>{_ESTILO_BASE}{_ESTILO_FILAS}</style>
</head>
<body>
<header>
  <h1><a href="{_e(volver)}">Catálogo</a> / {_e(titulo)}</h1>
  <span class="estado" id="estado" aria-live="polite"></span>
  <label class="buscador"><input id="filtro" type="search" placeholder="Filtrar filas (p. ej. Madrid 2025-10)"
    aria-label="Filtrar filas"></label>
  <p class="sub">{subtitulo}</p>
</header>
<main>
  <table>
    <thead><tr id="cabecera"></tr></thead>
    <tbody id="cuerpo"></tbody>
  </table>
  <div id="fin"></div>
  <p class="pie" id="pie"></p>
</main>
<script id="datos" type="application/json">{datos}</script>
<script>{_SCRIPT_FILAS.replace("__TRAMO__", str(TRAMO))}</script>
</body>
</html>
"""


# ----------------------------------------------------------------------------------------------------------------
# Exportación por tabla
# ----------------------------------------------------------------------------------------------------------------
def _columnas_de(con: duckdb.DuckDBPyConnection, esquema: str, tabla: str) -> list[str]:
    return [c for (c,) in con.execute(
        "SELECT column_name FROM information_schema.columns WHERE table_schema = ? AND table_name = ? "
        "ORDER BY ordinal_position", [esquema, tabla]).fetchall()]


def exportar_tablas(con: duckdb.DuckDBPyConnection, catalogo: pd.DataFrame, salida: Path,
                    raiz: Path) -> dict[tuple[str, str], dict[str, str]]:
    """Escribe el CSV y la página de filas de cada tabla.

    Devuelve {(esquema, tabla): {"csv": ruta, "filas": ruta}} con rutas relativas a la carpeta del catálogo.
    """
    enlaces: dict[tuple[str, str], dict[str, str]] = {}
    for fila in catalogo.itertuples(index=False):
        if fila.tipo == "fichero":
            continue
        nombre = _nombre_fichero(fila.esquema, fila.tabla)
        objeto = f"{fila.esquema}.{fila.tabla}"
        destino: dict[str, str] = {}
        if fila.capa == "bronze":
            if fila.formato != "csv":
                continue
            df = con.execute(f"SELECT * FROM {objeto} LIMIT {FILAS_MUESTRA_BRONZE}").df()
            subtitulo = (f"Bronze · primeras {_num(len(df))} filas de <code>{_e(fila.origen)}</code> tal cual "
                         f"(todas las columnas como texto). Todas las filas, en DuckDB: <code>SELECT * FROM "
                         f"{_e(objeto)}</code>.")
        else:
            carpeta_datos = salida / "datos" / fila.capa
            carpeta_datos.mkdir(parents=True, exist_ok=True)
            if _columnas_de(con, fila.esquema, fila.tabla) == ["documento"]:
                original = raiz / str(fila.origen)
                if original.is_file():
                    shutil.copy2(original, carpeta_datos / f"{nombre}.json")
                    destino["csv"] = f"datos/{fila.capa}/{nombre}.json"
                enlaces[(fila.esquema, fila.tabla)] = destino
                continue
            completo = con.execute(f"SELECT * FROM {objeto}").df()
            completo.to_csv(carpeta_datos / f"{nombre}.csv", sep=";", decimal=",", index=False, encoding="utf-8-sig")
            destino["csv"] = f"datos/{fila.capa}/{nombre}.csv"
            recorte = len(completo) > MAX_FILAS_VISOR
            df = completo.head(MAX_FILAS_VISOR)
            subtitulo = (f"{fila.capa.capitalize()} · {_num(fila.filas)} filas × {_num(fila.columnas)} columnas · "
                         f"origen <code>{_e(fila.origen)}</code>"
                         + (f" · se muestran las primeras {_num(MAX_FILAS_VISOR)} (todas, en el CSV)" if recorte else ""))
        carpeta_filas = salida / "filas" / fila.capa
        carpeta_filas.mkdir(parents=True, exist_ok=True)
        (carpeta_filas / f"{nombre}.html").write_text(pagina_filas(df, objeto, subtitulo), encoding="utf-8")
        destino["filas"] = f"filas/{fila.capa}/{nombre}.html"
        enlaces[(fila.esquema, fila.tabla)] = destino
    return enlaces


def _extractos_json(con: duckdb.DuckDBPyConnection, catalogo: pd.DataFrame) -> dict[str, str]:
    """Primer documento de cada vista Bronze JSON, con sangría y recortado."""
    extractos = {}
    vistas = catalogo[(catalogo.capa == "bronze") & (catalogo.formato == "json") & (catalogo.tipo == "vista")]
    for fila in vistas.itertuples(index=False):
        try:
            nombre, texto = con.execute(f"SELECT filename, documento::VARCHAR FROM bronze.{fila.tabla} "
                                        f"ORDER BY length(documento::VARCHAR) LIMIT 1").fetchall()[0]
            bonito = json.dumps(json.loads(texto), ensure_ascii=False, indent=2)
        except (duckdb.Error, IndexError, ValueError):
            continue
        recorte = bonito[:CARACTERES_EXTRACTO_JSON]
        if len(bonito) > CARACTERES_EXTRACTO_JSON:
            recorte += f"\n… ({_num(len(bonito))} caracteres en total)"
        extractos[fila.tabla] = f"{Path(nombre).name}\n{recorte}"
    return extractos


# ----------------------------------------------------------------------------------------------------------------
# Índice
# ----------------------------------------------------------------------------------------------------------------
def _ancla(esquema: str, tabla: str) -> str:
    return f"t-{esquema}-{tabla}"


def _uri(raiz: Path, relativa: str) -> str | None:
    ruta = raiz / relativa
    return ruta.as_uri() if ruta.exists() else None


def _tarjeta(fila, columnas: pd.DataFrame, enlaces: dict, extracto: str | None, raiz: Path) -> str:
    """Una tabla del catálogo: resumen plegado y, al abrirlo, enlaces, relaciones y todas sus columnas."""
    cols = columnas[(columnas.esquema == fila.esquema) & (columnas.tabla == fila.tabla)].sort_values("posicion")
    objeto = f"{fila.esquema}.{fila.tabla}"
    origen = str(fila.origen)
    botones = []
    if origen.startswith("data/"):
        uri = _uri(raiz, origen)
        if uri:
            es_carpeta = (raiz / origen).is_dir()
            botones.append(f'<a href="{uri}">{"Abrir carpeta original" if es_carpeta else "Abrir fichero original"}</a>')
            if not es_carpeta and (carpeta := _uri(raiz, Path(origen).parent.as_posix())):
                botones.append(f'<a href="{carpeta}">Abrir su carpeta</a>')
    propios = enlaces.get((fila.esquema, fila.tabla), {})
    if "filas" in propios:
        botones.append(f'<a href="{propios["filas"]}">'
                       f'{"Ver primeras filas" if fila.capa == "bronze" else "Ver todas las filas"}</a>')
    if "csv" in propios:
        botones.append(f'<a href="{propios["csv"]}">'
                       f'{"Copia del JSON" if propios["csv"].endswith(".json") else "CSV para Excel"}</a>')

    datos = []
    if _presente(fila.filas):
        datos.append(f"{_num(fila.filas)} filas")
    if _presente(fila.columnas):
        datos.append(f"{_num(fila.columnas)} columnas")
    if fila.capa == "bronze" and _presente(fila.ficheros):
        datos.append(f"{_num(fila.ficheros)} fichero{'' if fila.ficheros == 1 else 's'}")
    if _presente(fila.megabytes):
        datos.append(f"{_num(fila.megabytes, 1)} MB")
    datos.append(str(fila.formato) if _presente(fila.formato) else str(fila.tipo))

    filas_cols = "".join(
        f'<tr><td class="n">{_num(c.posicion)}</td><td><code>{_e(c.columna)}</code></td><td>{_e(c.tipo)}</td>'
        f"<td>{_e(c.descripcion)}</td></tr>" for c in cols.itertuples(index=False))
    tabla_cols = (f'<table class="cols"><thead><tr><th class="n">#</th><th>Columna</th><th>Tipo</th>'
                  f"<th>Descripción</th></tr></thead><tbody>{filas_cols}</tbody></table>") if filas_cols else ""
    partes = []
    if _presente(fila.nota):
        partes.append(f'<p class="nota">{_e(fila.nota)}</p>')
    if _presente(fila.relacion):
        partes.append(f'<p class="rel">{_e(fila.relacion)}</p>')
    if _presente(fila.modelos):
        partes.append(f'<p class="rel">Modelos que la usan o la producen: {_e(fila.modelos)}</p>')
    if fila.tipo != "fichero":
        partes.append(f'<p class="sql">En DuckDB: <code>SELECT * FROM {_e(objeto)} LIMIT 100;</code></p>')
    if extracto:
        partes.append(f'<details class="doc"><summary>Primer documento (el más corto)</summary>'
                      f"<pre>{_e(extracto)}</pre></details>")
    buscable = " ".join([objeto, origen, str(fila.modelos or ""), " ".join(map(str, cols.columna))]).lower()
    sin_botones = '<span class="suave">Sin fichero propio: consúltala en DuckDB.</span>'
    return f"""
<details class="tarjeta {fila.capa}" id="{_ancla(fila.esquema, fila.tabla)}" data-buscar="{_e(buscable)}">
  <summary><span class="capa">{fila.capa}</span><span class="nombre">{_e(objeto)}</span>
    <span class="datos">{" · ".join(_e(d) for d in datos)}</span></summary>
  <div class="cuerpo">
    <p class="origen">Origen: <code>{_e(origen)}</code></p>
    <p class="botones">{" ".join(botones) or sin_botones}</p>
    {"".join(partes)}{tabla_cols}
  </div>
</details>"""


_ESTILO_INDICE = """
.envoltura { max-width:1180px; margin:0 auto; padding:24px 20px 60px; }
h1 { font-size:22px; margin:0 0 4px; }
.suave { color:var(--suave); }
.kpis { display:grid; grid-template-columns:repeat(auto-fit, minmax(240px, 1fr)); gap:12px; margin:18px 0; }
.kpi { background:var(--papel); border:1px solid var(--linea); border-top:3px solid var(--c); border-radius:8px;
  padding:12px 14px; }
.kpi h2 { margin:0; font-size:15px; color:var(--c); }
.kpi p { margin:4px 0 0; font-size:13px; color:var(--suave); }
.kpi .cifra { color:var(--tinta); font-weight:600; font-variant-numeric:tabular-nums; }
.bronze { --c:var(--bronze); } .silver { --c:var(--silver); } .gold { --c:var(--gold); }
.ayuda { background:var(--papel); border:1px solid var(--linea); border-radius:8px; padding:8px 14px; }
.ayuda summary { cursor:pointer; }
.ayuda pre { background:var(--fondo); border:1px solid var(--linea); border-radius:6px; padding:8px 10px;
  overflow:auto; }
.barra { position:sticky; top:0; z-index:3; background:var(--fondo); padding:10px 0; margin-top:14px; display:flex;
  gap:12px; align-items:center; flex-wrap:wrap; border-bottom:1px solid var(--linea); }
.barra input { font:inherit; color:inherit; background:var(--papel); border:1px solid var(--linea); border-radius:6px;
  padding:7px 10px; width:min(460px, 100%); }
.pestanas { display:flex; gap:4px; }
.pestanas button { font:inherit; color:inherit; background:var(--papel); border:1px solid var(--linea);
  border-radius:6px; padding:6px 12px; cursor:pointer; }
.pestanas button[aria-selected="true"] { background:var(--tinta); color:var(--papel); border-color:var(--tinta); }
.modelo { background:var(--papel); border:1px solid var(--linea); border-radius:8px; padding:10px 14px; margin:10px 0; }
.modelo h3 { margin:0 0 6px; font-size:15px; } .modelo h3 code { color:var(--suave); font-weight:400; }
.flujo { display:grid; grid-template-columns:repeat(3, 1fr); gap:10px; }
.flujo .col { border-left:3px solid var(--c); padding-left:10px; min-width:0; }
.flujo h4 { margin:0; font-size:12px; text-transform:uppercase; letter-spacing:.04em; color:var(--c); }
.flujo ul { margin:4px 0 0; padding-left:16px; font-size:13px; overflow-wrap:anywhere; }
.papel { color:var(--suave); font-size:12px; }
.capa-sec h2 { margin:26px 0 2px; font-size:18px; }
.tarjeta { background:var(--papel); border:1px solid var(--linea); border-left:3px solid var(--c); border-radius:8px;
  margin:6px 0; }
.tarjeta > summary { cursor:pointer; padding:8px 12px; display:flex; flex-wrap:wrap; gap:4px 12px;
  align-items:baseline; }
.tarjeta .capa { font-size:11px; text-transform:uppercase; letter-spacing:.05em; color:var(--c); font-weight:600; }
.tarjeta .nombre { font-weight:600; font-family:ui-monospace, Consolas, monospace; font-size:13px;
  overflow-wrap:anywhere; }
.tarjeta .datos { color:var(--suave); font-size:12.5px; font-variant-numeric:tabular-nums; }
.tarjeta .cuerpo { padding:0 12px 12px; border-top:1px solid var(--linea); overflow-x:auto; }
.tarjeta p { margin:8px 0 0; font-size:13px; overflow-wrap:anywhere; }
.botones a { display:inline-block; margin:0 6px 4px 0; padding:4px 10px; border:1px solid var(--linea);
  border-radius:6px; text-decoration:none; background:var(--fondo); }
.nota { color:var(--bronze); } .rel { color:var(--suave); }
.cols { border-collapse:collapse; width:100%; margin-top:10px; font-size:12.5px; }
.cols th, .cols td { text-align:left; padding:4px 8px; border-bottom:1px solid var(--linea); vertical-align:top; }
.cols th { background:var(--cabecera); }
.cols td:nth-child(2) { overflow-wrap:anywhere; }
.cols .n { color:var(--suave); text-align:right; width:36px; }
.doc pre { max-height:360px; overflow:auto; background:var(--fondo); border:1px solid var(--linea); border-radius:6px;
  padding:8px 10px; }
[hidden] { display:none !important; }
@media (max-width:720px) { .flujo { grid-template-columns:1fr; } }
"""

_SCRIPT_INDICE = """
const filtro = document.getElementById("filtro");
const vistas = { modelo: document.getElementById("por-modelo"), capa: document.getElementById("por-capa") };
const normal = (t) => t.normalize("NFD").replace(/[\\u0300-\\u036f]/g, "").toLowerCase();
function mostrar(cual) {
  for (const [k, v] of Object.entries(vistas)) v.hidden = k !== cual;
  document.querySelectorAll(".pestanas button").forEach((b) => b.setAttribute("aria-selected", String(b.dataset.vista === cual)));
}
document.querySelectorAll(".pestanas button").forEach((b) => b.addEventListener("click", () => mostrar(b.dataset.vista)));
function filtrar() {
  const partes = normal(filtro.value.trim()).split(/\\s+/).filter(Boolean);
  document.querySelectorAll("[data-buscar]").forEach((el) => {
    el.hidden = partes.length > 0 && !partes.every((p) => normal(el.dataset.buscar).includes(p));
  });
  // Una columna o un fichero solo aparecen en la vista por capa: si por modelo no queda nada, se cambia de vista.
  const visibles = (vista) => [...vistas[vista].querySelectorAll("[data-buscar]")].some((el) => !el.hidden);
  if (partes.length && !vistas.modelo.hidden && !visibles("modelo") && visibles("capa")) mostrar("capa");
  document.getElementById("sin-resultados").hidden = !partes.length || visibles("modelo") || visibles("capa");
}
filtro.addEventListener("input", filtrar);
document.addEventListener("click", (e) => {
  const a = e.target.closest('a[href^="#t-"]'); if (!a) return;
  mostrar("capa");
  const destino = document.querySelector(a.getAttribute("href"));
  if (destino) { destino.hidden = false; destino.open = true; }
});
"""

_EJEMPLOS_SQL = """-- Todo lo de un modelo, capa a capa
SELECT capa, papel, esquema, tabla FROM meta.linaje WHERE modelo = 'demanda';

-- Todas las columnas de una tabla
SELECT columna, tipo, descripcion FROM meta.columnas WHERE tabla = 'ccaa_demanda';

-- Bronze: respuesta cruda de la API de REE (un documento JSON por fichero)
SELECT filename, json_extract(documento, '$.included[0].attributes.values[0]') AS primer_valor
FROM bronze.api_ree_demanda_ccaa LIMIT 5;

-- Silver y Gold
SELECT * FROM silver.ccaa_demanda LIMIT 10;
SELECT * FROM gold.anual_prevision_demanda LIMIT 10;"""


def pagina_indice(catalogo: pd.DataFrame, columnas: pd.DataFrame, linaje: pd.DataFrame, enlaces: dict,
                  extractos: dict, origen_bd: str, raiz: Path, carpeta_datos: Path) -> str:
    """Página principal del catálogo: resumen, cómo abrir la base de datos, vista por modelo y vista por capa."""
    resumen = []
    for capa in CAPAS:
        parte = catalogo[catalogo.capa == capa]
        if capa == "bronze":
            detalle = (f"{_num(len(parte))} vistas y ficheros · {_num(parte.ficheros.dropna().sum())} ficheros · "
                       f"{_num(parte.megabytes.dropna().sum())} MB")
        else:
            detalle = f"{_num(len(parte))} tablas · {_num(parte.filas.dropna().sum())} filas"
        resumen.append(f'<div class="kpi {capa}"><h2>{capa.capitalize()}</h2><p class="cifra">{detalle}</p>'
                       f"<p>{_e(QUE_ES[capa])}</p></div>")

    bloques = []
    for modelo, grupo in linaje.groupby("modelo", sort=False):
        nombre = grupo.nombre_modelo.iloc[0]
        cols_html = []
        for capa in CAPAS:
            items = grupo[grupo.capa == capa]
            lis = "".join(
                f'<li><a href="#{_ancla(i.esquema, i.tabla)}">{_e(i.tabla)}</a>'
                + (f' <span class="papel">{_e(i.papel)}</span>' if i.papel not in ("entrada", "salida") else "")
                + (' <span class="papel">salida</span>' if i.papel == "salida" and capa != "gold" else "")
                + "</li>" for i in items.itertuples(index=False))
            cols_html.append(f'<div class="col {capa}"><h4>{capa.capitalize()}</h4>'
                             f'<ul>{lis or "<li class=suave>—</li>"}</ul></div>')
        otros = grupo[grupo.capa == "modelo"].tabla.tolist()
        extra = f'<p class="suave">Usa también las previsiones de: {_e(", ".join(otros))}.</p>' if otros else ""
        buscable = " ".join([str(modelo), str(nombre), *grupo.tabla.astype(str)]).lower()
        bloques.append(f'<article class="modelo" data-buscar="{_e(buscable)}"><h3>{_e(nombre)} <code>{_e(modelo)}'
                       f'</code></h3>{extra}<div class="flujo">{"".join(cols_html)}</div></article>')

    secciones = []
    for capa in CAPAS:
        parte = catalogo[catalogo.capa == capa].sort_values(["esquema", "tabla"])
        tarjetas = "".join(_tarjeta(f, columnas, enlaces, extractos.get(f.tabla) if capa == "bronze" else None, raiz)
                           for f in parte.itertuples(index=False))
        secciones.append(f'<section class="capa-sec" aria-labelledby="h-{capa}"><h2 id="h-{capa}">'
                         f'{capa.capitalize()} <span class="suave">· {_num(len(parte))}</span></h2>'
                         f'<p class="suave">{_e(QUE_ES[capa])}</p>{tarjetas}</section>')

    ahora = dt.datetime.now().strftime("%d/%m/%Y %H:%M")
    enlace_datos = carpeta_datos.as_uri() if carpeta_datos.exists() else "datos/"
    enlace_raw = (raiz / "data" / "raw").as_uri()
    return f"""<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Catálogo de datos · Bronze, Silver y Gold · P3 CPD</title>
<style>{_ESTILO_BASE}{_ESTILO_INDICE}</style>
</head>
<body>
<div class="envoltura">
  <h1>Todos los datos del proyecto: Bronze, Silver y Gold</h1>
  <p class="suave">Generado el {ahora} desde <code>{_e(origen_bd)}</code>. Cada tabla con todas sus columnas, su
    origen y enlaces para abrirla a mano.</p>
  <div class="kpis">{"".join(resumen)}</div>
  <details class="ayuda">
    <summary><strong>Cómo abrir la base de datos y los ficheros</strong></summary>
    <p>Base de datos (DuckDB, interfaz web en el navegador), desde la raíz del repositorio:</p>
    <pre>powershell -ExecutionPolicy Bypass -File scripts\\abrir_datos.ps1</pre>
    <p>Esquemas: <code>bronze</code> (data/raw tal cual), <code>silver</code> (tablas limpias), <code>gold</code>
      (panel, salidas de los modelos y tablas del panel de datos) y <code>dw</code> (modelo en estrella). El índice
      de todo está en <code>meta.catalogo</code>, <code>meta.columnas</code> y <code>meta.linaje</code>.</p>
    <pre>{_e(_EJEMPLOS_SQL)}</pre>
    <p>Ficheros: cada tabla Silver y Gold está en CSV para Excel en <a href="{enlace_datos}">datos/</a> (una carpeta
      por capa); los de Bronze, en <a href="{enlace_raw}">data/raw</a>. Las vistas Bronze leen esos ficheros al
      consultarlas: si mueves el repositorio, vuelve a publicar.</p>
  </details>
  <div class="barra">
    <div class="pestanas" role="tablist" aria-label="Vista">
      <button type="button" role="tab" data-vista="modelo" aria-selected="true">Por modelo</button>
      <button type="button" role="tab" data-vista="capa" aria-selected="false">Por capa</button>
    </div>
    <input id="filtro" type="search" placeholder="Buscar tabla, columna, fichero o modelo (p. ej. demanda_ccaa_mwh)"
      aria-label="Buscar tabla, columna, fichero o modelo">
  </div>
  <p id="sin-resultados" class="suave" hidden>Ninguna tabla, columna, fichero ni modelo coincide con la búsqueda.</p>
  <div id="por-modelo">
    <p class="suave">Qué datos usa cada modelo en cada capa (entrada) y qué produce (salida). «Vía panel»: llega a
      través del panel provincia-mes. Pulsa una tabla para ver sus columnas.</p>
    {"".join(bloques)}
  </div>
  <div id="por-capa" hidden>{"".join(secciones)}</div>
</div>
<script>{_SCRIPT_INDICE}</script>
</body>
</html>
"""


# ----------------------------------------------------------------------------------------------------------------
def generar(ruta_almacen: Path, salida: Path = SALIDA, raiz: Path = RUTA_RAIZ) -> Path:
    """Genera el catálogo completo a partir del almacén y devuelve la ruta de index.html."""
    with duckdb.connect(str(ruta_almacen), read_only=True) as con:
        tablas = {t for (t,) in con.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'meta'").fetchall()}
        if not {"catalogo", "columnas", "linaje"} <= tablas:
            raise ValueError(f"{ruta_almacen} no tiene meta.catalogo: vuelve a construir el almacén o a publicar")
        if salida.exists():
            shutil.rmtree(salida)
        salida.mkdir(parents=True)
        catalogo = con.execute("SELECT * FROM meta.catalogo").df()
        columnas = con.execute("SELECT * FROM meta.columnas").df()
        linaje = con.execute("SELECT * FROM meta.linaje").df()
        enlaces = exportar_tablas(con, catalogo, salida, raiz)
        extractos = _extractos_json(con, catalogo)
    try:
        origen = ruta_almacen.resolve().relative_to(raiz.resolve()).as_posix()
    except ValueError:
        origen = str(ruta_almacen)
    indice = salida / "index.html"
    indice.write_text(pagina_indice(catalogo, columnas, linaje, enlaces, extractos, origen, raiz, salida / "datos"),
                      encoding="utf-8")
    return indice


def main() -> None:
    parser = argparse.ArgumentParser(description="Genera el catálogo HTML de todos los datos (Bronze, Silver, Gold).")
    parser.add_argument("--almacen", type=Path, help="almacén DuckDB (por defecto, el de la publicación activa)")
    parser.add_argument("--salida", type=Path, default=SALIDA)
    parser.add_argument("--abrir", action="store_true", help="abrir el catálogo en el navegador al terminar")
    args = parser.parse_args()
    if args.almacen is None:
        from cpd.publicar import ruta_almacen_publicado
        args.almacen = ruta_almacen_publicado()
    indice = generar(args.almacen, args.salida)
    print(f"Catálogo: {indice}")
    if args.abrir:
        webbrowser.open(indice.as_uri())


if __name__ == "__main__":
    main()
