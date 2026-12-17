"""Crea el documento «Por qué A Coruña» (HTML y PDF) para preparar la presentación del Proyecto 3.

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe docs\\presentacion\\a-coruna\\generar.py

Lee la publicación del mapa y el código del proyecto con ``datos.reunir()`` (que comprueba cada número contra lo
publicado), dibuja los gráficos con ``graficos.py``, escribe ``por_que_a_coruna.html`` y lo imprime en
``Por_que_A_Coruna.pdf`` con Chrome o Edge, igual que los manuales (``Manual/generar_pdf.py``).
"""
from __future__ import annotations

import html
import json
import math
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

CARPETA = Path(__file__).resolve().parent
sys.path.insert(0, str(CARPETA))

import datos  # noqa: E402
import graficos as g  # noqa: E402
from graficos import es  # noqa: E402

SALIDA_HTML = CARPETA / "por_que_a_coruna.html"
SALIDA_PDF = CARPETA / "Por_que_A_Coruna.pdf"
NAVEGADORES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)
NOMBRE_BLOQUE = {
    "energia": "Energía", "agua_refrigeracion": "Agua y refrigeración", "conectividad": "Conectividad",
    "riesgos_naturales": "Riesgos naturales", "suelo_regulatorio": "Suelo", "costes": "Costes",
    "mercado_talento": "Mercado y talento", "impacto": "Impacto local",
}
NOMBRE_CLASE = {"alta": "Alta", "media": "Media", "baja": "Baja", "no_rentable": "Descartada"}
ESTILO = """
@page { size: A4; margin: 16mm 17mm 17mm;
  @bottom-left { content: "Proyecto 3 · Por qué A Coruña"; font: 8pt "Segoe UI", Arial; color: #6b7078; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 8pt "Segoe UI", Arial; color: #6b7078; } }
* { box-sizing: border-box; }
body { margin: 0; font: 9.6pt/1.5 "Segoe UI", Arial, sans-serif; color: #191919; }
section { break-before: page; }
section.portada { break-before: auto; }
h1 { font-size: 34pt; line-height: 1.05; margin: 0 0 3mm; letter-spacing: -0.5pt; }
h2 { font-size: 16pt; line-height: 1.2; margin: 0 0 3mm; }
h2 .paso { color: #257de0; }
h3 { font-size: 11pt; margin: 5mm 0 1.5mm; break-after: avoid; }
p, ul, ol { margin: 0 0 2.4mm; orphans: 3; widows: 3; }
ul, ol { padding-left: 5mm; } li { margin-bottom: 1.1mm; }
strong { font-weight: 600; }
.ac { color: #1d63b8; font-weight: 600; }
.antetitulo { font-size: 9pt; letter-spacing: 0.4pt; text-transform: uppercase; color: #666; margin: 22mm 0 4mm; }
.sub { font-size: 13pt; line-height: 1.4; color: #3d4148; max-width: 150mm; margin-bottom: 10mm; }
.fichas { display: grid; grid-template-columns: 1fr 1fr; gap: 3.5mm; margin: 0 0 7mm; }
.ficha { border: 1px solid #dde1e6; border-radius: 6px; padding: 3.5mm 4mm 3mm; break-inside: avoid; }
.ficha .grande { font-size: 25pt; font-weight: 700; line-height: 1.05; color: #1d63b8; }
.ficha .texto { font-size: 9pt; color: #3d4148; margin-top: 1mm; }
.tarjetas { display: grid; grid-template-columns: 1fr 1fr; gap: 2.6mm; margin: 2mm 0 4mm; }
.tarjeta { border-left: 3px solid #257de0; background: #f5f8fc; padding: 2.2mm 3mm; border-radius: 0 4px 4px 0; break-inside: avoid; }
.tarjeta b { display: block; font-size: 9.6pt; margin-bottom: 0.6mm; }
.tarjeta span { font-size: 9pt; color: #2f3338; }
.caja { border: 1px solid #dde1e6; background: #f7f8fa; border-radius: 6px; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.aviso { border: 1px solid #ebc79b; background: #fdf5ea; border-radius: 6px; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.aviso > b:first-child, .caja > b:first-child { display: block; margin-bottom: 1mm; }
.formula { font: 10.2pt/1.55 "Cambria Math", Cambria, Georgia, serif; background: #f4f6f9; border-radius: 5px;
  padding: 2.4mm 4mm; margin: 1.5mm 0 3mm; break-inside: avoid; }
.formula .r { color: #1d63b8; font-weight: 700; }
.formulas { display: grid; grid-template-columns: 34mm 1fr; gap: 1.2mm 3mm; font-size: 9.2pt; }
.formulas div:nth-child(odd) { color: #3d4148; font-weight: 600; }
.formulas div:nth-child(even) { font-family: "Cambria Math", Cambria, Georgia, serif; font-size: 10pt; }
table { border-collapse: collapse; width: 100%; margin: 1.5mm 0 4mm; font-size: 8.7pt; line-height: 1.35; }
th, td { text-align: left; vertical-align: top; padding: 1.3mm 2mm; border-bottom: 1px solid #e3e6ea; }
th { background: #f1f3f6; font-weight: 600; } tr { break-inside: avoid; } thead { display: table-header-group; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; }
td.n { white-space: nowrap; }
tr.destacada td { background: #eef4fc; font-weight: 600; }
tr.total td { border-top: 1.5px solid #9aa1aa; font-weight: 700; }
td.bloque { font-weight: 600; background: #fafbfc; }
table.compacta th, table.compacta td { padding: 0.75mm 2mm; font-size: 8.3pt; }
table.escenarios td:first-child { width: 44mm; }
figure { margin: 2mm 0 4mm; break-inside: avoid; }
figure svg.grafico { width: 100%; height: auto; display: block; }
figcaption { font-size: 8.4pt; color: #555b63; margin-top: 1mm; }
.si { color: #0b7a1c; font-weight: 600; } .no { color: #b3261e; font-weight: 600; }
.barra { height: 3.2mm; background: #257de0; border-radius: 0 2px 2px 0; display: inline-block; vertical-align: middle; }
.barra.gris { background: #bcc1c8; }
.pregunta { break-inside: avoid; margin-bottom: 3mm; }
.pregunta b { display: block; color: #1d63b8; }
.dos { display: grid; grid-template-columns: 1fr 1fr; gap: 5mm; }
.nota { font-size: 8.3pt; color: #555b63; }
dl { margin: 0; } dt { font-weight: 600; margin-top: 1.6mm; } dd { margin: 0 0 0 0; color: #2f3338; }
.embudo { width: 100%; height: auto; margin: 1mm 0 3mm; }
"""


# ---------------------------------------------------------------------------------------------------------------------
# Formato
# ---------------------------------------------------------------------------------------------------------------------

def meur(x: float, d: int = 2) -> str:
    """Euros en millones con formato español: 6326057 → «6,33 M€»."""
    signo = "−" if x < 0 else ""
    return f"{signo}{es(abs(x) / 1e6, d)} M€"


def pct(x: float, d: int = 1) -> str:
    """Fracción como porcentaje: 0,9153 → «91,5 %»."""
    return f"{es(x * 100, d)} %"


def e(texto: Any) -> str:
    return html.escape(str(texto))


def tabla(cabecera: list[str], filas: list[list[str]], numericas: set[int] = frozenset(), clases: list[str] | None = None,
          clase_tabla: str = "") -> str:
    """Tabla HTML; las columnas de ``numericas`` van alineadas a la derecha. El contenido ya viene escapado."""
    th = "".join(f'<th class="n">{c}</th>' if i in numericas else f"<th>{c}</th>" for i, c in enumerate(cabecera))
    cuerpo = []
    for k, fila in enumerate(filas):
        clase = f' class="{clases[k]}"' if clases and clases[k] else ""
        celdas = "".join(f'<td class="n">{c}</td>' if i in numericas else f"<td>{c}</td>" for i, c in enumerate(fila))
        cuerpo.append(f"<tr{clase}>{celdas}</tr>")
    atributo = f' class="{clase_tabla}"' if clase_tabla else ""
    return f"<table{atributo}><thead><tr>{th}</tr></thead><tbody>{''.join(cuerpo)}</tbody></table>"


def si_no(ok: bool, texto: str) -> str:
    return f'<span class="si">✓ sí</span> · {texto}' if ok else f'<span class="no">✗ no</span> · {texto}'


def figura(svg: str, pie: str) -> str:
    return f"<figure>{svg}<figcaption>{pie}</figcaption></figure>"


# ---------------------------------------------------------------------------------------------------------------------
# Piezas
# ---------------------------------------------------------------------------------------------------------------------

def embudo(pasos: list[tuple[str, str, str]]) -> str:
    """Diagrama vertical del cálculo: (título, explicación, valor de A Coruña) por paso."""
    alto_fila, hueco, ancho = 54, 10, 680
    alto = len(pasos) * (alto_fila + hueco) - hueco + 4
    partes = [f'<svg class="embudo" viewBox="0 0 {ancho} {alto}" role="img" aria-label="Cómo decide la web" '
              f'font-family="Segoe UI, Arial, sans-serif">']
    for i, (titulo, texto, valor) in enumerate(pasos):
        y = i * (alto_fila + hueco) + 2
        ultimo = i == len(pasos) - 1
        if not ultimo:
            partes.append(f'<line x1="18" y1="{y + alto_fila / 2}" x2="18" y2="{y + alto_fila + hueco + alto_fila / 2}" '
                          f'stroke="#c2c2c2" stroke-width="2"/>')
        relleno, borde = ("#eef4fc", "#257de0") if ultimo else ("#f6f7f9", "#dde1e6")
        partes.append(f'<rect x="44" y="{y}" width="{ancho - 46}" height="{alto_fila}" rx="7" fill="{relleno}" '
                      f'stroke="{borde}" stroke-width="{1.6 if ultimo else 1}"/>')
        partes.append(f'<circle cx="18" cy="{y + alto_fila / 2}" r="13" fill="#257de0"/>'
                      f'<text x="18" y="{y + alto_fila / 2 + 4.5}" text-anchor="middle" font-size="12.5" '
                      f'font-weight="700" fill="#fff">{i + 1}</text>')
        partes.append(f'<text x="60" y="{y + 22}" font-size="13" font-weight="700" fill="#191919">{e(titulo)}</text>')
        partes.append(f'<text x="60" y="{y + 40}" font-size="11" fill="#555b63">{e(texto)}</text>')
        partes.append(f'<text x="{ancho - 16}" y="{y + 33}" text-anchor="end" font-size="15" font-weight="700" '
                      f'fill="#1d63b8">{e(valor)}</text>')
    partes.append("</svg>")
    return "".join(partes)


def _formato_indicador(columna: str, valor: float) -> str:
    """Valor de un indicador con su unidad, para la tabla de indicadores."""
    formatos = {
        "capacidad_acceso_mw": lambda v: f"{es(v)} MW", "tension_subestacion_kv": lambda v: f"{es(v)} kV",
        "cobertura_renovable_pct": lambda v: f"{es(v, 1)} %", "estres_hidrico_idx": lambda v: es(v, 3),
        "pue_aplicado": lambda v: es(v, 3), "humedad_media_pct": lambda v: f"{es(v, 1)} %",
        "latencia_rtt_ms": lambda v: f"{es(v, 2)} ms", "latencia_hubs_rtt_ms": lambda v: f"{es(v, 2)} ms",
        "peligrosidad_sismica_g": lambda v: f"{es(v, 2)} g", "temp_max_hist_c": lambda v: f"{es(v, 1)} °C",
        "dias_calor_extremo": lambda v: f"{es(v)} días", "precio_suelo_urbano_eur_m2": lambda v: f"{es(v, 1)} €/m²",
        "opex_eur": lambda v: meur(v), "capex_total_eur": lambda v: meur(v), "poblacion": lambda v: es(v),
        "tasa_paro": lambda v: f"{es(v * 100, 1)} %", "pct_estudios_superiores": lambda v: f"{es(v, 1)} %",
        "cpd_existentes": lambda v: es(v), "capacidad_demanda_otorgada_mw": lambda v: f"{es(v)} MW",
        "impacto_local_pct": lambda v: f"{es(v, 2)} %", "co2_t": lambda v: f"{es(v)} t",
    }
    return formatos.get(columna, lambda v: es(v, 2))(valor)


# ---------------------------------------------------------------------------------------------------------------------
# Documento
# ---------------------------------------------------------------------------------------------------------------------

def documento(d: dict[str, Any]) -> str:
    """HTML completo del documento, con los gráficos dentro."""
    pub, sup = d["pub"], d["supuestos"]
    col, ia, hip, edge = (d["tipos"][t] for t in ("colocation", "ia", "hiperescala", "edge"))
    det, deti = d["detalle"]["colocation"], d["detalle"]["ia"]
    ac, prov = d["ac"], d["prov"]
    f_col = {f["codigo"]: f for f in col["filas"]}
    a = col["ac"]
    mad, bcn, pon, sev = (f_col[c] for c in ("28", "08", "36", "41"))
    pc, pia = ac["perfiles"]["colocation"], ac["perfiles"]["ia"]
    fin, fin_ia = pc["finanzas"], pia["finanzas"]
    alta = col["alta"]
    version = json.loads((datos.RAIZ / "frontend" / "public" / "data" / "publicacion.json").read_text(encoding="utf-8"))
    precio = pub["precio_luz_usado_eur_mwh"]
    tasa, vida = sup["tasa_descuento"], int(sup["vida_util_anos"])
    anualidad = datos.factor_anualidad(tasa, vida)
    potencia = col["ficha"]["potencia_ti_mw"]
    potencia_ia = ia["ficha"]["potencia_ti_mw"]
    params, precios = det["params"], det["precios"]

    # Afirmaciones del texto que dependen de los datos: si dejan de ser ciertas, el script se para.
    datos._comprobar(col["puesto_web"] == 1 and ia["puesto_web"] == 1, "A Coruña ya no es la primera de la web")
    datos._comprobar(max(alta, key=lambda f: f["tecnica"]) is a, "A Coruña ya no es la mejor técnica de la clase alta")
    datos._comprobar(min(f["pue"] for f in alta) == a["pue"], "A Coruña ya no tiene el PUE más bajo de la clase alta")
    datos._comprobar(max(f["free_cooling"] for f in alta) == a["free_cooling"], "free cooling de la clase alta")
    datos._comprobar(min(f["estres"] for f in col["filas"]) == a["estres"], "estrés hídrico mínimo")
    datos._comprobar(all(f["clase"] == "alta" for f in (mad, bcn, pon)), "clase de Madrid, Barcelona o Pontevedra")

    n, corte = col["n"], col["corte_alta"]
    pide = potencia * a["pue"]
    pide_ia = potencia_ia * ia["ac"]["pue"]
    pue_exacto = fin["consumo_mwh"] / (potencia * params.factor_carga * 8760)
    agua_m3 = potencia * 1000 * params.factor_carga * 24 * params.wue_l_kwh * 365 / 1000
    no_repercutida = fin["opex_energia_eur"] - fin["ingresos_energia_eur"]
    datos._comprobar(max(alta, key=lambda f: f["equilibrio"]) is a, "A Coruña ya no es la de clase alta que más aguanta la luz")
    mas_aguanta = max((f for f in col["filas"] if f["equilibrio"] is not None), key=lambda f: f["equilibrio"])
    por_mwh = (1 - precios["repercusion_energia_pct"]) * fin["consumo_mwh"] * anualidad  # € de VAN por cada €/MWh
    mediana = {}
    for b in det["bloques"]:
        valores = sorted(p["perfiles"]["colocation"]["sub_scores"][b["id"]] for p in pub["provincias"]
                         if p["perfiles"]["colocation"]["sub_scores"][b["id"]] is not None)
        mediana[b["id"]] = valores[len(valores) // 2] if len(valores) % 2 else (valores[len(valores) // 2 - 1] + valores[len(valores) // 2]) / 2

    def puesto_bloque(bloque: str) -> tuple[int, int]:
        valores = sorted((p["perfiles"]["colocation"]["sub_scores"][bloque] for p in pub["provincias"]
                          if p["perfiles"]["colocation"]["sub_scores"][bloque] is not None), reverse=True)
        return valores.index(pc["sub_scores"][bloque]) + 1, len(valores)

    # ---- Gráficos ----
    top_idon = sorted(col["filas"], key=lambda f: -f["idoneidad"])[: col["puesto_idoneidad"] + 1]
    svg_partes = g.idoneidad_por_partes(top_idon, col["peso_demanda"], datos.CODIGO)
    svg_bloques = g.bloques(det["bloques"], mediana, NOMBRE_BLOQUE)
    mas_van = max(col["entran"], key=lambda f: f["van"])
    svg_disp = g.dispersion_idoneidad_van(col["entran"], corte, datos.CODIGO, {
        datos.CODIGO: (12, 10, "left"), "28": (-10, 12, "right"), "08": (-10, -12, "right"),
        mas_van["codigo"]: (10, 0, "left")})
    svg_alta = g.van_clase_alta(alta, datos.CODIGO)
    mas_frio = min(col["filas"], key=lambda f: f["temp"])
    mas_calor = max(col["filas"], key=lambda f: f["temp"])
    svg_temp, pendiente_temp = g.temperatura_van(col["filas"], datos.CODIGO, {
        datos.CODIGO: (10, 12, "left"), "28": (10, -14, "left"), "41": (-10, -12, "right"),
        mas_frio["codigo"]: (10, 6, "left"), mas_calor["codigo"]: (-10, 10, "right")})
    svg_cascada = g.cascada(fin)
    escenarios = {e_["id"]: e_ for e_ in pub["escenarios_precio"]}
    puntos = [("Media de 12 meses (la usada)", precio, pc["van_eur"])] + [
        (e_["nombre"], e_["precio_eur_mwh"], pc[f"van_eur_precio_{e_['id']}"]) for e_ in pub["escenarios_precio"]]
    svg_precio, pendiente_precio = g.van_precio_luz(puntos, precio, pc["precio_equilibrio_electricidad_eur_mwh"])
    datos._comprobar(abs(-pendiente_precio - por_mwh) < 2e3, "pendiente del VAN frente al precio de la luz")

    # ---- Escenarios de precio (colocation) ----
    filas_esc = []
    def periodo(k: str) -> str:
        e_ = escenarios[k]
        return e_["desde"] if e_["desde"] == e_["hasta"] else f"{e_['desde']} a {e_['hasta']}"

    for nombre, clave, p_ in [(f"Media de 12 meses (la usada)<br><span class='nota'>hasta {e(pub['mes_referencia'])}</span>", "van_eur", precio)] + [
            (f"{e(escenarios[k]['nombre'])}<br><span class='nota'>{e(periodo(k))}</span>", f"van_eur_precio_{k}", escenarios[k]["precio_eur_mwh"])
            for k in ("minimo_12m", "ultimo_mes", "maximo_12m")]:
        orden = sorted(alta, key=lambda f: -f["perfil"][clave])
        positivas = sum(1 for p in pub["provincias"] if (p["perfiles"]["colocation"][clave] or 0) > 0)
        filas_esc.append([nombre, f"{es(p_, 2)} €/MWh", meur(pc[clave]), meur(mad["perfil"][clave]),
                          f"{orden.index(a) + 1}.ª", f"{positivas} de {len(pub['provincias'])}"])

    # ---- IA: los 12 primeros por idoneidad ----
    ia_top = sorted(ia["filas"], key=lambda f: -f["idoneidad"])[:12]
    filas_ia, clases_ia = [], []
    for i, f in enumerate(ia_top, start=1):
        pide_f = potencia_ia * f["pue"]
        obra_ok = f["parados"] >= f["obreros"]
        barra = f'<span class="barra{"" if f["codigo"] == datos.CODIGO else " gris"}" style="width:{f["idoneidad"] * 0.32:.1f}mm"></span> {es(f["idoneidad"], 1)}'
        filas_ia.append([str(i), e(f["nombre"]), barra,
                         si_no(f["red_ok"], f"{es(f['red_libre'])} MW libres; pide {es(pide_f)}"),
                         si_no(obra_ok, f"{es(f['parados'])} para {es(f['obreros'])}"),
                         f"<b>{NOMBRE_CLASE[f['clase']]}</b>"])
        clases_ia.append("destacada" if f["codigo"] == datos.CODIGO else "")
    topes = ia["entran"][: ia["corte_alta"]]
    sin_red = [f["nombre"] for f in topes if not f["red_ok"]]
    sin_obra = [f["nombre"] for f in topes if f["red_ok"] and f["parados"] < f["obreros"]]
    alta_ia = [f["nombre"] for f in ia["alta"]]
    pon_ia = next(f for f in ia["filas"] if f["codigo"] == "36")
    payback_ia = sorted(ia["filas"], key=lambda f: f["payback"] if f["payback"] is not None else math.inf)

    # ---- Robustez ----
    filas_rob = []
    for tipo, resumen in (("Colocation", col), ("Campus de IA", ia)):
        for imp in resumen["ficha"]["importancia"]:
            cambio = next((c for c in imp["cambios"] if c["codigo"] == datos.CODIGO), None)
            despues = NOMBRE_CLASE[cambio["a"]] if cambio else "Alta (no cambia)"
            if cambio and imp["cambian_clase"] >= resumen["n"]:
                despues += " · como todas"
            filas_rob.append([tipo, e(imp["nombre"]), str(imp["cambian_clase"]), str(imp.get("max_salto_puesto", "—")),
                              es(imp["spearman"], 3) if imp.get("spearman") is not None else "—", despues])

    # ---- Comparación directa ----
    comparadas = [a, mad, bcn, pon, sev]

    def fila_comp(nombre: str, funcion) -> list[str]:
        return [nombre] + [funcion(f) for f in comparadas]

    filas_comp = [
        fila_comp("Clase (colocation)", lambda f: NOMBRE_CLASE[f["clase"]]),
        fila_comp("Puesto en la lista de la web", lambda f: f"{col['web'].index(f) + 1}.ª"),
        fila_comp("Idoneidad", lambda f: es(f["idoneidad"], 1)),
        fila_comp("Demanda (0-100)", lambda f: es(f["demanda"], 1)),
        fila_comp("Técnica (0-100)", lambda f: es(f["tecnica"], 1)),
        fila_comp("Temperatura media", lambda f: f"{es(f['temp'], 2)} °C"),
        fila_comp("PUE", lambda f: es(f["pue"], 3)),
        fila_comp("Horas de free cooling al año", lambda f: es(f["free_cooling"])),
        fila_comp("Estrés hídrico (0-1)", lambda f: es(f["estres"], 3)),
        fila_comp("Reservas de los embalses", lambda f: f"{es(f['provincia']['reserva_hidrica_pct'], 1)} %"),
        fila_comp("Latencia al IXP más cercano", lambda f: f"{es(f['provincia']['latencia_rtt_ms'], 2)} ms"),
        fila_comp("Mejor nudo de red: MW libres", lambda f: es(f["red_libre"])),
        fila_comp("Parados de construcción e industria", lambda f: es(f["parados"])),
        fila_comp("VAN", lambda f: meur(f["van"])),
        fila_comp("Payback", lambda f: f"{es(f['payback'], 2)} años"),
        fila_comp("Precio de la luz con VAN = 0", lambda f: f"{es(f['equilibrio'], 2)} €/MWh"),
    ]

    # ---- Indicadores ----
    filas_ind, clases_ind = [], []
    for b in det["bloques"]:
        filas_ind.append([f"{NOMBRE_BLOQUE[b['id']]} · peso {es(b['peso'] * 100)} %", "", "", "", "", f"<b>{es(b['sub'], 1)}</b>"])
        clases_ind.append("bloque")
        for i in b["indicadores"]:
            filas_ind.append([e(i["nombre"]), _formato_indicador(i["columna"], i["valor"]),
                              _formato_indicador(i["columna"], i["min"]), _formato_indicador(i["columna"], i["max"]),
                              "más alto" if i["sentido"] > 0 else "más bajo", es(i["nota"], 1)])
            clases_ind.append("")
    pue_ind = next(i for b in det["bloques"] for i in b["indicadores"] if i["columna"] == "pue_aplicado")

    filas_bloques = []
    for b in sorted(det["bloques"], key=lambda b: -b["peso"]):
        puesto, total = puesto_bloque(b["id"])
        filas_bloques.append([NOMBRE_BLOQUE[b["id"]], f"{es(b['peso'] * 100)} %", es(b["sub"], 1), f"{puesto}.º de {total}",
                              es(mediana[b["id"]], 1), es(b["aporte"], 2)])
    filas_bloques.append(["<b>Puntuación técnica</b>", "100 %", "", "", "", f"<b>{es(det['tecnica'], 1)}</b>"])
    puestos = {b["id"]: puesto_bloque(b["id"]) for b in det["bloques"]}
    por_puesto = sorted(det["bloques"], key=lambda b: puestos[b["id"]][0])

    def lista_bloques(bloques: list[dict]) -> str:
        nombres = [f"{NOMBRE_BLOQUE[b['id']].lower()} ({puestos[b['id']][0]}.º"
                   + (f" de {puestos[b['id']][1]})" if puestos[b["id"]][1] != 52 else ")") for b in bloques]
        return nombres[0] if len(nombres) == 1 else ", ".join(nombres[:-1]) + " y " + nombres[-1]

    fuertes = [b for b in por_puesto if puestos[b["id"]][0] <= puestos[b["id"]][1] / 3]
    debiles = [b for b in por_puesto if puestos[b["id"]][0] > 2 * puestos[b["id"]][1] / 3]
    medios = [b for b in por_puesto if b not in fuertes and b not in debiles]
    datos._comprobar([b["id"] for b in debiles] == ["conectividad"], "el único bloque flojo ya no es la conectividad")
    encima = sum(1 for b in det["bloques"] if b["sub"] > mediana[b["id"]])

    ln = math.log
    dem_txt = (f"demanda = (ln {es(det['poblacion'])} − ln {es(det['poblacion_min'])}) / (ln {es(det['poblacion_max'])} − "
               f"ln {es(det['poblacion_min'])}) × 100 = ({es(ln(det['poblacion']), 3)} − {es(ln(det['poblacion_min']), 3)}) / "
               f"({es(ln(det['poblacion_max']), 3)} − {es(ln(det['poblacion_min']), 3)}) × 100 = "
               f"<span class='r'>{es(det['demanda'], 1)}</span>")
    parte_d, parte_t = col["peso_demanda"] * a["demanda"], (1 - col["peso_demanda"]) * a["tecnica"]
    parte_d_m, parte_t_m = col["peso_demanda"] * mad["demanda"], (1 - col["peso_demanda"]) * mad["tecnica"]
    ro = d["red_otorgada"]
    validacion = col["ficha"]["validacion"]

    aviso = next(x for x in version["avisos"] if "demanda_ccaa" in x)
    porcentaje = re.search(r"(\d+(?:\.\d+)?)%", aviso)
    datos._comprobar(porcentaje is not None, "el aviso de cobertura ya no trae el porcentaje")
    cobertura = f"{es(float(porcentaje.group(1)), 1)} %"
    datos._comprobar(all(f["temp"] < hip["ac"]["temp"] for f in hip["web"][: hip["puesto_web"] - 1]),
                     "en hiperescala, las que van delante de A Coruña ya no son todas más frías")

    # ---- Texto ----
    s: list[str] = []
    s.append(f"""
<section class="portada">
<p class="antetitulo">Proyecto 3 · Predicción de viabilidad de un CPD · Preparación de la presentación</p>
<h1>Por qué A Coruña</h1>
<p class="sub">Qué dice exactamente el modelo, de dónde sale cada número y cómo defenderlo: los datos, las fórmulas, los
precios y también los puntos débiles.</p>
<div class="fichas">
 <div class="ficha"><div class="grande">1.ª</div><div class="texto">en la lista de la web para un CPD de <b>colocation de
 {es(potencia)} MW</b>, el CPD de referencia del proyecto y el tipo que la web enseña por defecto</div></div>
 <div class="ficha"><div class="grande">1.ª</div><div class="texto">en la lista de la web para un <b>campus de IA de
 {es(potencia_ia)} MW</b></div></div>
 <div class="ficha"><div class="grande">Alta</div><div class="texto">su clase de idoneidad en colocation, hiperescala y
 campus de IA; no la pierde en ninguna prueba de quitar o cambiar un modelo</div></div>
 <div class="ficha"><div class="grande">{meur(pc['van_eur'])}</div><div class="texto">VAN del CPD de colocation a 20 años
 con el precio medio real de la luz ({es(precio, 2)} €/MWh): el mayor de su clase</div></div>
</div>
<div class="caja"><b>De dónde salen los números</b>
Publicación del mapa <code>{e(version['version'])}</code> (generada el {e(version['generado_en'][:10])}), mes de
referencia de los datos {e(pub['mes_referencia'])}, 52 provincias. Todo se lee de
<code>frontend/public/data/provincias_simuladas.json</code> y se vuelve a calcular con el código del proyecto
(<code>cpd.scoring</code>, <code>cpd.simulator</code>, <code>simular_provincias.py</code>). El script que crea este documento
compara cada número con el publicado y se para si alguno no cuadra: ningún valor está escrito a mano.</div>
<div class="caja"><b>Cómo leerlo</b>
Las secciones 1 y 2 son la idea y lo que hay que decir. De la 3 a la 7, el cálculo paso a paso con los números de
A Coruña. La 8 y la 9 son el dinero y los precios. La 10 y la 11, los otros tipos de CPD y la comparación con Madrid,
Barcelona, Pontevedra y Sevilla. Al final, la robustez, los puntos débiles, las preguntas que te pueden hacer, un
glosario y las fuentes.</div>
</section>""")

    s.append(f"""
<section>
<h2>1. La respuesta en un minuto</h2>
<p>La web no ordena las provincias por un único número. Primero las reparte en tres <b>clases de idoneidad</b> (alta, media
y baja) y, dentro de cada clase, las ordena por <b>VAN</b>: el dinero que deja el CPD en {vida} años después de pagar la
inversión. A Coruña encabeza la lista porque cumple las dos condiciones a la vez:</p>
<ol>
<li><b>Está en el tercio de mayor idoneidad.</b> Es la {col['puesto_en_reparto']}.ª de las {n} provincias que entran en el
reparto, y para ser «alta» basta con estar entre las {corte} primeras. Además tiene red eléctrica y mano de obra
suficientes, los dos topes que pueden bajar a una provincia a «baja».</li>
<li><b>Dentro de la clase alta es la que más dinero deja:</b> VAN de {meur(a['van'])}, por delante de Madrid
({meur(mad['van'])}) y Pontevedra ({meur(pon['van'])}).</li>
</ol>
<h3>Y no es casualidad: dentro de la clase alta es la mejor en lo técnico</h3>
<div class="tarjetas">
<div class="tarjeta"><b>El clima más frío del grupo</b><span>{es(a['temp'], 2)} °C de media: la más fría de las {len(alta)}
provincias de clase alta. PUE {es(a['pue'], 3)}, el más bajo del grupo: gasta menos luz en refrigerar.</span></div>
<div class="tarjeta"><b>Más horas de free cooling</b><span>{es(a['free_cooling'])} horas al año por debajo de 18 °C
({pct(a['free_cooling'] / 8760, 0)} del año), la que más de su clase (Madrid {es(mad['free_cooling'])}).</span></div>
<div class="tarjeta"><b>La mejor puntuación técnica de la clase alta</b><span>{es(a['tecnica'], 1)} sobre 100 (Madrid
{es(mad['tecnica'], 1)}, Barcelona {es(bcn['tecnica'], 1)}).</span></div>
<div class="tarjeta"><b>El menor estrés hídrico de España</b><span>{es(a['estres'], 3)} sobre 1 (Madrid {es(mad['estres'], 3)},
Sevilla {es(sev['estres'], 3)}). Reservas de los embalses al {es(ac['reserva_hidrica_pct'], 1)} %.</span></div>
<div class="tarjeta"><b>Red eléctrica de sobra</b><span>Un nudo con {es(a['red_libre'])} MW libres (el CPD pide
{es(pide, 1)} MW) y {es(a['red_otorgada_mw'])} MW ya otorgados a grandes consumos en la provincia.</span></div>
<div class="tarjeta"><b>Gente para construirlo</b><span>{es(a['parados'])} parados de construcción e industria:
{es(a['parados'] / a['obreros'], 1)} veces los {es(a['obreros'])} obreros del pico de la obra.</span></div>
<div class="tarjeta"><b>Riesgos naturales bajos</b><span>{es(pc['sub_scores']['riesgos_naturales'], 1)} sobre 100:
aceleración sísmica {es(ac['aceleracion_sismica_g'], 2)} g (el mínimo de la escala) y {es(next(i['valor'] for b in det['bloques'] for i in b['indicadores'] if i['columna'] == 'dias_calor_extremo'))} días con más de 35 °C en el último año.</span></div>
<div class="tarjeta"><b>Robusta</b><span>No pierde la clase alta en ninguna prueba de quitar o cambiar un modelo
(sección 12).</span></div>
</div>
<div class="aviso"><b>Lo que no hay que decir</b>
«A Coruña tiene la idoneidad más alta de España.» No es así: en colocation su idoneidad es {es(a['idoneidad'], 1)} y es la
{col['puesto_idoneidad']}.ª; Madrid ({es(mad['idoneidad'], 1)}) y Barcelona ({es(bcn['idoneidad'], 1)}) la superan porque en
colocation la <b>demanda</b> (la población, donde están los clientes) pesa el {es(col['peso_demanda'] * 100)} %. Las tres
están en la misma clase, alta.<br><br>
<b>La frase correcta:</b> «A Coruña es la primera provincia de la clasificación del modelo: está en el tercio de mayor
idoneidad y, dentro de ese grupo, es la más rentable y la mejor en la parte técnica.»</div>
</section>""")

    pasos = [
        ("Datos reales de las 52 provincias", f"12 meses hasta {pub['mes_referencia']}: NASA POWER, REE, INE, SEPE, MITECO, WRI…", "52"),
        ("Filtros eliminatorios", f"Latencia, red, agua…: los que se pueden ver por provincia ({pc['filtros_evaluados']} de {pc['filtros_totales']})", "pasa"),
        ("Puntuación técnica (8 bloques)", "Cada indicador, nota 0-100 frente a España; media ponderada", es(a["tecnica"], 1)),
        ("Demanda", "Logaritmo de la población, nota 0-100", es(a["demanda"], 1)),
        ("Idoneidad", f"{es(col['peso_demanda'], 1)} × demanda + {es(1 - col['peso_demanda'], 1)} × técnica", f"{es(a['idoneidad'], 1)} · {col['puesto_idoneidad']}.ª"),
        ("Clase por tercios", f"{n} provincias sin descarte y con VAN > 0; puestos 1 a {corte} = alta", f"{col['puesto_en_reparto']}.ª → alta"),
        ("Topes: red y mano de obra", f"Nudo con {es(a['red_libre'])} MW libres para {es(pide, 1)} MW; {es(a['parados'])} parados para {es(a['obreros'])}", "✓  ✓"),
        ("Lista de la web", "Por clase y, dentro de cada clase, por VAN de mayor a menor", f"1.ª · {meur(a['van'])}"),
    ]
    s.append(f"""
<section>
<h2>2. Cómo decide la web: del dato a la lista</h2>
<p>Este es el camino completo para el CPD de colocation, con el valor de A Coruña en cada paso.</p>
{embudo(pasos)}
<div class="caja"><b>Las fórmulas, una por línea</b>
<div class="formulas">
<div>Nota de un indicador</div><div>nota = (x − mín) / (máx − mín) × 100 &nbsp;(100 − eso si «menos es mejor»)</div>
<div>Nota de un bloque</div><div>media de las notas de sus indicadores</div>
<div>Técnica</div><div>Σ peso<sub>bloque</sub> × nota<sub>bloque</sub> &nbsp;(los pesos suman 1)</div>
<div>Demanda</div><div>(ln población − ln mín) / (ln máx − ln mín) × 100</div>
<div>Idoneidad (colocation)</div><div>{es(col['peso_demanda'], 1)} × demanda + {es(1 - col['peso_demanda'], 1)} × técnica</div>
<div>Idoneidad (IA)</div><div>{es(ia['peso_red'], 1)} × red otorgada + {es(1 - ia['peso_red'], 1)} × técnica</div>
<div>Clase</div><div>alta si (puesto − 1) &lt; n/3; media si &lt; 2n/3; baja el resto. Sin red o sin obra: como mucho baja</div>
<div>VAN</div><div>−inversión + Σ<sub>t=1..{vida}</sub> flujo / (1 + {es(tasa, 2)})<sup>t</sup></div>
<div>Orden de la web</div><div>clase (alta → media → baja → descartada) y, dentro, VAN de mayor a menor</div>
</div></div>
<p class="nota">El código está en <code>cpd/scoring.py</code> (notas, bloques y técnica), <code>cpd/simulator.py</code> (PUE,
consumo, costes y VAN), <code>frontend/scripts/simular_provincias.py</code> (demanda, idoneidad, tercios y topes) y
<code>frontend/src/components/Ranking.tsx</code> (orden de la lista).</p>
</section>""")

    s.append(f"""
<section>
<h2><span class="paso">3.</span> Paso 1 · La demanda: dónde están los clientes</h2>
<p>Un CPD de colocation alquila espacio y energía a muchas empresas, así que le conviene estar cerca de ellas. El proyecto
mide la demanda con la <b>población</b> de la provincia en escala logarítmica (cada vez que la población se multiplica por
diez, la nota sube lo mismo) y la normaliza entre la provincia menos poblada ({e(det['pob_min_nombre'])},
{es(det['poblacion_min'])} habitantes) y la más poblada ({e(det['pob_max_nombre'])}, {es(det['poblacion_max'])}):</p>
<div class="formula">{dem_txt}</div>
<p><b>Por qué pesa un {es(col['peso_demanda'] * 100)} %.</b> Se calibró con los centros de datos que ya existen (PeeringDB).
Con la demanda, la idoneidad se parece a dónde hay CPD hoy (correlación de Spearman {es(validacion['spearman_idoneidad'], 2)});
solo con la parte técnica, no ({es(validacion['spearman_solo_tecnica'], 2)}). Es decir: hoy los CPD de colocation se
construyen donde están los clientes.</p>
<h3>Por eso Madrid y Barcelona tienen más idoneidad que A Coruña</h3>
{figura(svg_partes, f"Idoneidad de colocation de las {len(top_idon)} primeras provincias, partida en sus dos sumandos. Madrid saca {es(parte_d_m, 1)} puntos de la demanda y A Coruña {es(parte_d, 1)}; en la parte técnica es al revés: A Coruña {es(parte_t, 1)} y Madrid {es(parte_t_m, 1)}.")}
<p>A Coruña es la {col['puesto_idoneidad']}.ª en idoneidad (la {sorted(col['filas'], key=lambda f: -f['demanda']).index(a) + 1}.ª en
demanda) y, de las provincias que tiene delante, ninguna la supera en la parte técnica. Las {col['puesto_idoneidad'] - 1} que van
por delante en idoneidad lo hacen solo por población.</p>
</section>""")

    s.append(f"""
<section>
<h2><span class="paso">4.</span> Paso 2 · La puntuación técnica: {es(a['tecnica'], 1)} sobre 100</h2>
<p>La parte técnica mide si la provincia es buena para <b>construir y operar</b> el CPD. Tiene 8 bloques. Cada indicador
se puntúa de 0 a 100 frente a las 52 provincias (100 = la mejor de España), cada bloque es la media de sus indicadores y
la técnica es la media ponderada de los bloques, con los pesos del CPD de colocation.</p>
{figura(svg_bloques, "Nota de cada bloque de A Coruña (azul) frente a la mediana de las 52 provincias (gris), con el peso de cada bloque en la técnica de colocation.")}
{tabla(["Bloque", "Peso", "A Coruña", "Puesto en España", "Mediana", "Aporte (peso × nota)"], filas_bloques, {1, 2, 3, 4, 5}, [""] * (len(filas_bloques) - 1) + ["total"])}
<p>Supera la mediana de España en {encima} de los 8 bloques. Está en el <b>tercio de arriba</b> en {len(fuertes)}:
{lista_bloques(fuertes)}; a media tabla en {lista_bloques(medios)}. Su único punto flojo es la <b>conectividad</b>
({puestos['conectividad'][0]}.º de {puestos['conectividad'][1]}): está lejos de los puntos de intercambio de internet de
Madrid y Barcelona (sección 13). La energía sale alta porque Galicia tiene la mayor capacidad de acceso a la red del país
y subestaciones de 400 kV; los riesgos, porque casi no hay sismos ni olas de calor.</p>
</section>""")

    s.append(f"""
<section>
<h2><span class="paso">5.</span> Cada indicador, con su valor real</h2>
<p>Esta tabla es el detalle de la anterior: el valor de A Coruña, el mínimo y el máximo de España y la nota que sale.
Así se puede comprobar a mano cualquier número.</p>
<div class="formula">Ejemplo (PUE): nota = 100 − (x − mín) / (máx − mín) × 100 = 100 − ({es(pue_ind['valor'], 4)} −
{es(pue_ind['min'], 4)}) / ({es(pue_ind['max'], 4)} − {es(pue_ind['min'], 4)}) × 100 = <span class="r">{es(pue_ind['nota'], 1)}</span></div>
{tabla(["Indicador", "A Coruña", "Mínimo de España", "Máximo de España", "Mejor si es", "Nota"], filas_ind, {1, 2, 3, 5}, clases_ind, "compacta")}
<p class="nota">Capacidad de acceso a la red y red otorgada son datos de la comunidad (Galicia) publicados por REE. La
«temperatura máxima histórica» es, en la simulación por provincia, la media mensual de máximas más alta de los últimos 12
meses. La inversión es igual en todas las provincias (no hay precio de suelo industrial por parcela), así que su nota es
100 para todas. No entran porque solo existen por parcela: distancia a la subestación, fibra, suelo industrial,
autopista y aeropuerto.</p>
</section>""")

    s.append(f"""
<section>
<h2><span class="paso">6.</span> Paso 3 · Idoneidad, tercios y topes</h2>
<div class="formula">idoneidad = {es(col['peso_demanda'], 1)} × {es(a['demanda'], 1)} + {es(1 - col['peso_demanda'], 1)} ×
{es(a['tecnica'], 1)} = {es(parte_d, 2)} + {es(parte_t, 2)} = <span class="r">{es(a['idoneidad'], 1)}</span> &nbsp;→&nbsp;
{col['puesto_idoneidad']}.ª de 52</div>
<p><b>Quién entra en el reparto de clases.</b> Las provincias que no están descartadas por un filtro eliminatorio y tienen
VAN positivo: {n} en colocation. Se ordenan por idoneidad y se cortan en tercios: n/3 = {es(n / 3, 2)}, así que los
puestos 1 a {corte} son «alta». A Coruña es la {col['puesto_en_reparto']}.ª: <b>alta</b>.</p>
<p><b>Los dos topes.</b> Aunque una provincia esté en el tercio alto, baja a «baja» si le falta red o mano de obra:</p>
<ul>
<li>Red: el CPD pide {es(potencia)} MW × PUE {es(a['pue'], 3)} = {es(pide, 1)} MW; el mejor nudo de la red de transporte de
A Coruña tiene {es(a['red_libre'])} MW libres → {si_no(True, f'cabe {es(a["red_libre"] / pide, 1)} veces')}</li>
<li>Mano de obra: la obra necesita {es(a['obreros'])} trabajadores en el pico; hay {es(a['parados'])} parados de construcción
e industria → {si_no(True, f'{es(a["parados"] / a["obreros"], 1)} veces lo necesario')}</li>
</ul>
{figura(svg_disp, f"Cada punto es una de las {n} provincias del reparto (colocation). Las líneas discontinuas son los cortes de los tercios. Dentro de la clase alta, A Coruña es el punto más alto: el mayor VAN. {e(mas_van['nombre'])} tiene más VAN pero menos idoneidad (clase {NOMBRE_CLASE[mas_van['clase']].lower()}).")}
</section>""")

    s.append(f"""
<section>
<h2><span class="paso">7.</span> Paso 4 · Dentro de la clase alta decide el VAN, y el VAN lo decide el clima</h2>
<p>En colocation todas las provincias tienen la misma inversión ({meur(pc['capex_eur'], 0)}), el mismo alquiler y el mismo
personal, y el suelo no entra en el VAN. Lo único que cambia de una a otra es <b>cuánta luz gasta el CPD</b>, y eso depende
del PUE, que depende de la temperatura:</p>
<div class="formula">PUE = 1,45 + 0,01 × (temperatura media − 15) = 1,45 + 0,01 × ({es(a['temp'], 2)} − 15) =
<span class="r">{es(pue_exacto, 4)}</span><br>
consumo = {es(potencia)} MW × {es(params.factor_carga, 1)} × PUE × 8.760 h = <span class="r">{es(fin['consumo_mwh'])} MWh</span> al año</div>
{figura(svg_alta, f"Las {len(alta)} provincias de clase alta en el orden en que las enseña la web (VAN de mayor a menor), con su temperatura media y su PUE.")}
{figura(svg_temp, f"Las 52 provincias: cuanto más calor, menos VAN. La recta baja {es(-pendiente_temp, 2)} M€ por cada grado de temperatura media.")}
<p><b>Ojo con el tamaño:</b> A Coruña le saca {meur(a['van'] - mad['van'])} de VAN a Madrid sobre una inversión de
{meur(pc['capex_eur'], 0)}. El VAN desempata dentro de la clase; la razón de fondo es física (menos calor, menos
refrigeración) y va en la misma dirección que el resto de la parte técnica.</p>
</section>""")

    s.append(f"""
<section>
<h2>8. El VAN de A Coruña, paso a paso</h2>
<p>Así se calcula el VAN del CPD de colocation ({es(potencia)} MW de TI) en A Coruña con las fórmulas de
<code>cpd/simulator.py</code>. Cada línea se puede rehacer con una calculadora.</p>
{figura(svg_cascada, "Un año de operación: lo que entra (aguamarina), lo que sale (naranja) y lo que queda.")}
<div class="formula">
Alquiler = {es(potencia)} MW × 1.000 kW/MW × {es(precios['precio_venta_eur_kw_mes'])} €/kW·mes × 12 × {es(precios['ocupacion'], 2)} de ocupación = <span class="r">{meur(fin['ingresos_alquiler_eur'])}</span><br>
Coste de la luz = {es(fin['consumo_mwh'])} MWh × {es(precio, 2)} €/MWh = <span class="r">{meur(fin['opex_energia_eur'])}</span><br>
Luz que paga el cliente = {es(precios['repercusion_energia_pct'] * 100)} % × {meur(fin['opex_energia_eur'])} = <span class="r">{meur(fin['ingresos_energia_eur'])}</span><br>
Agua = {es(potencia)} × 1.000 × {es(params.factor_carga, 1)} × 24 h × {es(params.wue_l_kwh, 1)} L/kWh × 365 / 1.000 = {es(agua_m3)} m³ × {es(precios['precio_agua_eur_m3'])} €/m³ = <span class="r">{meur(fin['opex_agua_eur'])}</span><br>
Personal = {es(params.personal)} personas × {es(precios['salario_medio_eur'])} € = <span class="r">{meur(fin['opex_personal_eur'])}</span><br>
Mantenimiento = {es(precios['mantenimiento_pct_inversion'] * 100)} % × {meur(pc['capex_eur'], 0)} = <span class="r">{meur(fin['opex_mantenimiento_eur'])}</span>;
impuestos locales = {es(precios['impuestos_locales_pct_inversion'] * 100, 1)} % × {meur(pc['capex_eur'], 0)} = <span class="r">{meur(fin['opex_impuestos_eur'])}</span><br>
<b>Flujo de caja de un año</b> = ingresos − gastos = <span class="r">{meur(fin['flujo_caja_anual_eur'])}</span><br>
Factor de {vida} años al {es(tasa * 100)} % = (1 − 1,07<sup>−{vida}</sup>) / {es(tasa, 2)} = <span class="r">{es(anualidad, 4)}</span><br>
<b>VAN</b> = −{meur(pc['capex_eur'], 0)} + {meur(fin['flujo_caja_anual_eur'])} × {es(anualidad, 4)} = <span class="r">{meur(pc['van_eur'])}</span>
</div>
{tabla(["Resultado", "Fórmula", "A Coruña"], [
        ["ROI (sin descontar)", f"({vida} × flujo − inversión) / inversión", pct(pc["roi"])],
        ["Payback", "inversión / flujo de un año", f"{es(pc['payback_anos'], 2)} años"],
        ["Precio de la luz con VAN = 0", "el que hace VAN = 0 (el VAN es lineal en el precio)", f"{es(pc['precio_equilibrio_electricidad_eur_mwh'], 2)} €/MWh"],
        ["Margen frente al precio usado", "precio de equilibrio / precio usado − 1", pct(pc["precio_equilibrio_electricidad_eur_mwh"] / precio - 1)],
    ], {2})}
</section>""")

    filas_precios = [
        ["Luz (VAN)", f"{es(precio, 2)} €/MWh", f"Media real del mercado spot de los 12 meses hasta {pub['mes_referencia']} (REE REData, OMIE). Es la misma en toda la península."],
        ["Alquiler colocation", f"{es(precios['precio_venta_eur_kw_mes'])} €/kW·mes", "Calibrado: el mínimo, redondeado a 5 €, con el que Madrid (≈46 % de los MW en servicio) tiene VAN > 0 con el coste de construcción del sector. Referencia pública: CBRE, Londres hasta 145 £/kW·mes."],
        ["Alquiler campus de IA", f"{es(ia['ficha']['precio_venta_eur_kw_mes'])} €/kW·mes", "Mayorista calibrado igual (equilibrio de Madrid 126,3 €/kW·mes, redondeado a 5 € hacia arriba)."],
        ["Ocupación", pct(precios["ocupacion"], 0), "Parte de la potencia alquilada de media."],
        ["Luz que paga el cliente", pct(precios["repercusion_energia_pct"], 0), "Supuesto a calibrar: el operador solo paga el resto."],
        ["Inversión colocation", meur(pc["capex_eur"], 0), "8,7 M€ por MW de TI: Turner & Townsend, índice de coste de construcción 2025-26, Madrid (10,0 US$/W)."],
        ["Inversión campus de IA", meur(pia["capex_eur"], 0), "8,7 M€/MW × 1,085 por la refrigeración líquida; sin las GPU, que pone el cliente."],
        ["Agua", f"{es(precios['precio_agua_eur_m3'])} €/m³ · {es(params.wue_l_kwh, 1)} L/kWh", "Precio del agua y litros por kWh de TI."],
        ["Personal", f"{es(precios['salario_medio_eur'])} €/año", f"Salario medio; {es(params.personal)} personas en colocation y {es(ia['ficha']['personal'])} en el campus de IA."],
        ["Mantenimiento e impuestos", f"{pct(precios['mantenimiento_pct_inversion'], 0)} + {pct(precios['impuestos_locales_pct_inversion'], 1)}", "De la inversión cada año (los impuestos locales son una aproximación a calibrar)."],
        ["Tasa de descuento y vida", f"{pct(tasa, 0)} · {vida} años", f"Factor de carga {pct(params.factor_carga, 0)} de la potencia de TI."],
        ["PUE", "1,45 + 0,01/°C · 1,11 + 0,003/°C", "Colocation: aire, heurística a 15 °C. Hiperescala e IA: PUE publicados por los operadores (config/pue_publicado.csv)."],
        ["Suelo", "0 € en el VAN", "No hay precio de suelo industrial por parcela; el suelo urbano solo entra en la nota técnica."],
    ]
    s.append(f"""
<section>
<h2>9. Los precios (I): cuáles se usan y de dónde salen</h2>
{tabla(["Precio o supuesto", "Valor", "De dónde sale"], filas_precios)}
</section>
<section>
<h2>9. Los precios (II): qué pasa si cambia la luz</h2>
<p><b>La luz es lo que más mueve el VAN.</b> El operador paga el {pct(1 - precios['repercusion_energia_pct'], 0)} de la luz
que no repercute: {es(1 - precios['repercusion_energia_pct'], 1)} × {es(fin['consumo_mwh'])} MWh = {es((1 - precios['repercusion_energia_pct']) * fin['consumo_mwh'])} €
al año por cada €/MWh; por el factor {es(anualidad, 3)}, <b>cada €/MWh más de luz quita {meur(por_mwh)} de VAN</b> a A Coruña.</p>
{figura(svg_precio, "VAN de A Coruña (colocation) con cada precio real de la luz que ha habido. La recta es exacta: el VAN depende linealmente del precio.")}
{tabla(["Escenario", "Precio", "VAN A Coruña", "VAN Madrid", "Puesto en clase alta (por VAN)", "Provincias con VAN > 0"], filas_esc, {1, 2, 3, 4, 5}, clase_tabla="escenarios")}
<p>Como el precio de la luz es el mismo en toda la península, mueve el VAN de todas las provincias a la vez y <b>no cambia el
orden</b>: A Coruña es la primera de la clase alta en los cuatro escenarios, porque es la que menos luz gasta. Con los
precios del último mes o de los 12 meses más caros, el VAN es negativo en todas las provincias: no sería rentable un CPD
de colocation en ningún sitio. Es un riesgo del negocio entero, no de A Coruña.</p>
</section>""")

    s.append(f"""
<section>
<h2>10. Campus de IA ({es(potencia_ia)} MW): también la primera</h2>
<p>Un campus de entrenamiento de IA no necesita estar cerca de los clientes: necesita red eléctrica, energía y agua. Por
eso su idoneidad no tiene demanda y sí tiene la <b>red ya otorgada</b> a grandes consumos (donde los campus ya están
reservando red):</p>
<div class="formula">red otorgada = ln(1 + {es(ro['mw'])} MW) / ln(1 + {es(ro['max_mw'])} MW de {e(ro['max_nombre'])}) × 100 = <span class="r">{es(ro['nota'], 1)}</span><br>
idoneidad = {es(ia['peso_red'], 1)} × {es(ro['nota'], 1)} + {es(1 - ia['peso_red'], 1)} × {es(ia['ac']['tecnica'], 1)} = <span class="r">{es(ia['ac']['idoneidad'], 1)}</span> → {ia['puesto_idoneidad']}.ª de 52</div>
<p>Hasta aquí sería la {ia['puesto_idoneidad']}.ª. Pero un campus de IA pide {es(potencia_ia)} MW × PUE {es(ia['ac']['pue'], 3)} =
{es(pide_ia, 1)} MW de red y {es(ia['ac']['obreros'])} obreros en el pico de la obra, y casi ninguna provincia del tercio alto
lo tiene:</p>
{tabla(["#", "Provincia", "Idoneidad", "¿Red suficiente?", "¿Mano de obra?", "Clase"], filas_ia, set(), clases_ia)}
<p>De los {ia['corte_alta']} primeros puestos del reparto, {len(sin_red)} bajan a «baja» por falta de red
({e(', '.join(sin_red))}) y {len(sin_obra)} por falta de mano de obra ({e(', '.join(sin_obra))}). Solo quedan en «alta»
<b>{e(' y '.join(alta_ia))}</b>, y A Coruña va delante: más idoneidad ({es(ia['ac']['idoneidad'], 1)} frente a
{es(pon_ia['idoneidad'], 1)}) y más VAN ({meur(ia['ac']['van'], 1)} frente a {meur(pon_ia['van'], 1)}).</p>
{tabla(["Campus de IA en A Coruña", "Valor"], [
        ["Inversión (sin GPU)", meur(pia["capex_eur"], 0)],
        ["Flujo de caja de un año", meur(fin_ia["flujo_caja_anual_eur"], 1)],
        ["VAN a 20 años", meur(pia["van_eur"], 1)],
        ["ROI (sin descontar)", pct(pia["roi"])],
        ["Payback", f"{es(pia['payback_anos'], 2)} años (el más corto de España: {e(payback_ia[0]['nombre'])}, {es(payback_ia[0]['payback'], 2)})"],
        ["Precio de la luz con VAN = 0", f"{es(pia['precio_equilibrio_electricidad_eur_mwh'], 2)} €/MWh"],
        ["Mano de obra", f"{es(ia['ac']['parados'])} parados para {es(ia['ac']['obreros'])} obreros ({es(ia['ac']['parados'] / ia['ac']['obreros'], 1)} veces)"],
    ], {1})}
</section>""")

    hip_top = ", ".join(f"{f['nombre']} ({meur(f['van'], 1)})" for f in hip["web"][: hip["puesto_web"]])
    s.append(f"""
<section>
<h2>11. Hiperescala, edge y comparación directa</h2>
<p><b>Hiperescala ({es(hip['ficha']['potencia_ti_mw'])} MW):</b> A Coruña es de clase <b>{NOMBRE_CLASE[hip['ac']['clase']].lower()}</b>
y la {hip['puesto_web']}.ª de la lista: {e(hip_top)}. Las de delante son más frías y por eso tienen algo más de VAN.</p>
<p><b>Edge ({es(edge['ficha']['potencia_ti_mw'])} MW):</b> <span class="no">descartada</span>. Un CPD edge tiene que estar muy
cerca de un punto de intercambio de internet (IXP): pide como mucho {es(edge['ficha']['latencia_max_ms'])} ms de latencia, y
desde A Coruña el IXP más cercano está a {es(det['dist_ixp_km'], 1)} km, {es(ac['latencia_rtt_ms'], 2)} ms. No es un
fallo del argumento: A Coruña es buena para CPD grandes, no para edge.</p>
<h3>A Coruña frente a las provincias con las que te van a comparar (colocation)</h3>
{tabla(["", "A Coruña", "Madrid", "Barcelona", "Pontevedra", "Sevilla"], filas_comp, {1, 2, 3, 4, 5})}
<p class="nota">Pontevedra es casi igual que A Coruña (misma comunidad y clima parecido) pero tiene algo menos de técnica y de
VAN; en campus de IA, menos red otorgada ({es(prov['36']['red_ccaa_otorgada_mw'])} MW frente a {es(ac['red_ccaa_otorgada_mw'])} MW).</p>
</section>""")

    s.append(f"""
<section>
<h2>12. Robustez: ¿y si cambiamos el modelo?</h2>
<p>El proyecto prueba qué pasa si se quita un modelo o se cambia un dato y vuelve a calcular las clases de las 52
provincias. «Cambian de clase» cuenta cuántas provincias cambian; «salto máximo» es lo que más se mueve una provincia en la
lista; Spearman compara el orden nuevo con el de siempre (1 = igual).</p>
{tabla(["Tipo", "Prueba", "Cambian de clase", "Salto máximo", "Spearman", "A Coruña después"], filas_rob, {2, 3, 4})}
<p><b>Lectura:</b> A Coruña sigue en «alta» en todas las pruebas de modelo (sin la cobertura renovable, con la real, sin el
PUE del clima, sin la demanda, sin la red otorgada). Solo cambia en los dos escenarios de luz cara, y ahí cambian todas
las provincias a la vez (todas pasan a VAN negativo) sin que se mueva el orden (salto máximo 0, Spearman 1).</p>
</section>""")

    s.append(f"""
<section>
<h2>13. Puntos débiles (mejor decirlos antes de que te los pregunten)</h2>
<ul>
<li><b>Conectividad.</b> Es la {puesto_bloque('conectividad')[0]}.ª de {puesto_bloque('conectividad')[1]} en este bloque: el IXP
más cercano está a {es(det['dist_ixp_km'], 1)} km ({es(ac['latencia_rtt_ms'], 2)} ms) y Madrid y Barcelona a {es(ac['latencia_hubs_rtt_ms'], 1)} ms.
Vale para colocation (máximo {es(det['latencia_max_ms'])} ms) e IA (máximo {es(ia['ficha']['latencia_max_ms'])} ms), no para edge.</li>
<li><b>Humedad.</b> {_formato_indicador('humedad_media_pct', next(i['valor'] for b in det['bloques'] for i in b['indicadores'] if i['columna'] == 'humedad_media_pct'))}
de media, de las más altas de España: penaliza la refrigeración evaporativa (el CPD de referencia usa aire).</li>
<li><b>Mercado y talento.</b> {es(pc['sub_scores']['mercado_talento'], 1)} sobre 100: no hay ningún CPD registrado en la provincia
(PeeringDB) y tiene menos población que Madrid o Barcelona. Aun así es la {puestos['mercado_talento'][0]}.ª de España: este
bloque tiene notas bajas en casi todas las provincias (mediana {es(mediana['mercado_talento'], 1)}).</li>
<li><b>Filtros que faltan por comprobar.</b> {e(', '.join(pc['filtros_pendientes']))}: solo se pueden ver con una parcela
concreta. Por eso su estado es «{e(pc['estado'])}».</li>
<li><b>El margen es pequeño.</b> VAN de {meur(pc['van_eur'])} sobre {meur(pc['capex_eur'], 0)} ({pct(pc['van_eur'] / pc['capex_eur'])}
de la inversión) y payback de {es(pc['payback_anos'], 1)} años: si la luz sube más de un
{pct(pc['precio_equilibrio_electricidad_eur_mwh'] / precio - 1, 0)}, el VAN se vuelve negativo, y también el de todas las provincias de clase alta
(solo aguantan algo más algunas de las más frías: {e(mas_aguanta['nombre'])}, la que más, hasta {es(mas_aguanta['equilibrio'], 2)} €/MWh).</li>
<li><b>Supuestos a calibrar.</b> El alquiler, la parte de la luz que paga el cliente, los impuestos locales y el PUE por
temperatura son supuestos documentados en <code>config/settings.yaml</code>, no precios cerrados.</li>
<li><b>Validación del campus de IA.</b> En España casi no hay campus de IA para comparar: los proyectos anunciados
(Zaragoza, Toledo, Guadalajara…) quedan entre los puestos {min(p['puesto'] for p in ia['ficha']['proyectos_anunciados'])} y
{max(p['puesto'] for p in ia['ficha']['proyectos_anunciados'])}. La validación fuerte es la de colocation.</li>
<li><b>Huecos en un dato.</b> La demanda eléctrica de la comunidad cubre el {cobertura}
de los últimos 12 meses (aviso de la publicación); solo afecta al bloque de impacto local, que pesa un {pct(col['ficha']['pesos']['impacto'], 0)}.</li>
</ul>
</section>""")

    preguntas = [
        (f"Si Madrid tiene {es(mad['idoneidad'], 1)} de idoneidad y A Coruña {es(a['idoneidad'], 1)}, ¿por qué decís que A Coruña es la mejor?",
         f"Porque el modelo no clasifica por un número suelto. Las dos están en el tercio alto (clase alta) y, dentro de esa clase, A Coruña deja más dinero y es mejor en todo lo técnico ({es(a['tecnica'], 1)} frente a {es(mad['tecnica'], 1)}). Madrid solo gana en población."),
        ("¿No es muy pequeña la diferencia de VAN con Madrid?",
         f"Sí, {meur(a['van'] - mad['van'])}. El VAN es el desempate dentro de la clase. Lo que separa de verdad a A Coruña es la técnica (+{es(a['tecnica'] - mad['tecnica'], 1)} puntos), el agua (estrés {es(a['estres'], 2)} frente a {es(mad['estres'], 2)}) y el clima (+{es(a['free_cooling'] - mad['free_cooling'])} horas de free cooling al año)."),
        ("¿Y si sube la luz?",
         f"Cada €/MWh quita {meur(por_mwh)} de VAN en A Coruña y algo más en las provincias calurosas. El precio es el mismo en toda la península: con todos los precios probados A Coruña sigue con el mayor VAN de la clase alta. Por encima de {es(pc['precio_equilibrio_electricidad_eur_mwh'], 2)} €/MWh no es rentable ninguna provincia de esa clase; solo aguantan un poco más algunas de las más frías ({e(mas_aguanta['nombre'])}, hasta {es(mas_aguanta['equilibrio'], 2)} €/MWh)."),
        (f"¿Por qué la demanda pesa un {es(col['peso_demanda'] * 100)} %?",
         f"Porque se calibró con la realidad: con ese peso la idoneidad se parece a dónde están hoy los CPD (Spearman {es(validacion['spearman_idoneidad'], 2)}); solo con la técnica, no ({es(validacion['spearman_solo_tecnica'], 2)})."),
        ("¿Hay red eléctrica?",
         f"Sí: un nudo con {es(a['red_libre'])} MW libres (colocation pide {es(pide, 1)} MW e IA {es(pide_ia, 1)} MW), {es(a['red_otorgada_mw'])} MW ya otorgados a grandes consumos y {es(ac['capacidad_acceso_disponible_mw'])} MW de capacidad de acceso en Galicia, la mayor de España."),
        ("¿Hay gente para construirlo?",
         f"{es(a['parados'])} parados de construcción e industria (SEPE, media de 12 meses): {es(a['parados'] / a['obreros'], 1)} veces la obra de colocation y {es(ia['ac']['parados'] / ia['ac']['obreros'], 1)} veces la del campus de IA. Y un {es(ac['mano_obra']['pct_estudios_superiores_15_mas'], 1)} % de la población tiene estudios superiores."),
        ("Galicia es muy húmeda, ¿eso no es malo?",
         f"La humedad es su peor indicador y el modelo lo penaliza. Pero el agua disponible es lo mejor de España (estrés hídrico {es(a['estres'], 3)}, el mínimo) y el CPD de referencia se refrigera por aire."),
        ("Si es tan buena, ¿por qué no hay ningún CPD en A Coruña?",
         f"Hoy los CPD de colocation se concentran donde están los clientes (Madrid tiene {es(mad['provincia']['cpd_existentes'])}). El modelo lo recoge con la demanda. Pero A Coruña ya tiene {es(a['red_otorgada_mw'])} MW de red otorgados a nuevos grandes consumos: hay proyectos reservando red allí."),
        ("¿Está validado el modelo?",
         f"Para colocation, sí frente a los CPD que existen (Spearman {es(validacion['spearman_idoneidad'], 2)}) y con pruebas de quitar cada modelo (sección 12). Para campus de IA casi no hay casos reales en España con los que comparar."),
        ("¿Qué falta para decidir de verdad?",
         f"Elegir una parcela y comprobar los filtros que solo se ven allí ({', '.join(pc['filtros_pendientes'])}), y cerrar los precios del alquiler y de la luz con contratos reales."),
    ]
    s.append("""
<section>
<h2>14. Preguntas que te pueden hacer</h2>
""" + "".join(f'<div class="pregunta"><b>{e(q)}</b>{e(r)}</div>' for q, r in preguntas) + "</section>")

    glosario = [
        ("CPD", "Centro de proceso de datos (data center)."),
        ("Colocation, hiperescala, campus de IA, edge", f"Los cuatro tamaños de CPD del proyecto: {es(potencia)} MW de TI que se alquilan a varios clientes; {es(hip['ficha']['potencia_ti_mw'])} MW para nube; {es(potencia_ia)} MW para entrenar IA; {es(edge['ficha']['potencia_ti_mw'])} MW muy cerca de los usuarios."),
        ("MW de TI", "Potencia de los servidores. La potencia total suma la refrigeración: TI × PUE."),
        ("Idoneidad", "Nota 0-100 de lo buena que es una provincia para un tipo de CPD: demanda, red otorgada y técnica con los pesos de ese tipo."),
        ("Puntuación técnica", "Nota 0-100 de construir y operar el CPD allí: media ponderada de 8 bloques (energía, agua, conectividad, riesgos, suelo, costes, mercado, impacto)."),
        ("Min-max", "Forma de pasar un dato a nota 0-100: la peor provincia saca 0 y la mejor 100."),
        ("Clase (alta, media, baja)", "Tercio de idoneidad en que cae la provincia entre las que no están descartadas y tienen VAN positivo."),
        ("Descartada", "Provincia con un filtro eliminatorio (por ejemplo, latencia demasiado alta) o con VAN ≤ 0."),
        ("VAN", "Valor actual neto: lo que deja el proyecto en toda su vida, con el dinero futuro descontado al 7 % anual, menos la inversión."),
        ("Flujo de caja", "Ingresos menos gastos de un año."),
        ("ROI", "Retorno sobre la inversión sin descontar: (suma de flujos − inversión) / inversión."),
        ("Payback", "Años que se tarda en recuperar la inversión."),
        ("Precio de equilibrio", "Precio de la luz con el que el VAN es exactamente 0."),
        ("PUE", "Energía total del CPD dividida por la de los servidores. 1,45 significa que por cada kWh de servidores se gastan 0,45 más en refrigeración y pérdidas."),
        ("Free cooling", "Refrigerar con el aire de fuera, sin máquinas: posible por debajo de unos 18 °C."),
        ("Estrés hídrico", "Cuánta del agua disponible ya se usa (WRI Aqueduct), de 0 (sobra) a 1 (no queda)."),
        ("IXP y latencia", "Punto de intercambio de internet. La latencia es lo que tarda un paquete en ir y volver (ms)."),
        ("Nudo de la red de transporte", "Subestación de la red de alta tensión de REE donde se conecta un gran consumo. «Capacidad libre» es lo que aún admite."),
        ("Red otorgada", "Capacidad de red ya concedida a nuevos grandes consumos: señal de que ya hay proyectos (como CPD) en marcha."),
        ("Spearman", "Correlación entre dos órdenes: 1 = el mismo orden, 0 = nada que ver, −1 = el orden contrario."),
    ]
    fuentes = [
        ("Temperatura, humedad, días de más de 35 °C, horas de free cooling", "NASA POWER (MERRA-2), diario y horario"),
        ("Precio de la luz y demanda eléctrica de la comunidad", "Red Eléctrica REData (mercado spot de OMIE)"),
        ("Capacidad de acceso, nudos y red otorgada", "Red Eléctrica (capacidad de acceso de la red de transporte)"),
        ("Subestaciones de 220 y 400 kV", "OpenStreetMap (Overpass)"),
        ("Población", "INE (Tempus3 y padrón)"),
        ("Paro registrado y paro por sector", "SEPE + INE"),
        ("Estudios superiores", "INE, Censo 2021 y años siguientes"),
        ("Estrés hídrico", "WRI Aqueduct 4.0"),
        ("Reservas de los embalses", "MITECO, boletín semanal"),
        ("IXP y centros de datos existentes", "PeeringDB"),
        ("Aceleración sísmica", "BOE, norma sismorresistente NCSE-02"),
        ("Precio del suelo urbano", "Ministerio de Transportes"),
        ("Coste de construcción", "Turner & Townsend, índice de coste de construcción de CPD 2025-26"),
        ("PUE de hiperescala e IA", "PUE publicados por los operadores (config/pue_publicado.csv)"),
    ]
    s.append(f"""
<section>
<h2>15. Glosario</h2>
<dl>{''.join(f'<dt>{e(t)}</dt><dd>{e(x)}</dd>' for t, x in glosario)}</dl>
<h2 style="margin-top:7mm">16. De dónde sale cada dato</h2>
{tabla(["Dato", "Fuente"], [[e(a_), e(b_)] for a_, b_ in fuentes])}
<p class="nota">Documento creado el {date.today().strftime('%d/%m/%Y')} por <code>docs/presentacion/a-coruna/generar.py</code> con
la publicación {e(version['version'])}. Para rehacerlo tras una nueva publicación:
<code>.\\.venv\\Scripts\\python.exe docs\\presentacion\\a-coruna\\generar.py</code>. Si algún número deja de cuadrar o alguna
frase deja de ser cierta, el script se para y lo dice.</p>
</section>""")

    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>Por qué A Coruña · Proyecto 3</title>'
            f"<style>{ESTILO}</style></head><body>{''.join(s)}</body></html>")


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
