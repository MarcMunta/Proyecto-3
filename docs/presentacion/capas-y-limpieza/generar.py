"""Crea el documento «Bronze, Silver y Gold: qué limpiamos en cada capa» (HTML y PDF).

Lo explica con dos modelos del proyecto: la demanda eléctrica por comunidad a 1 año (`demanda`) y el precio de la luz
de mañana (`precio_luz`, horizonte de 1 día).

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe docs\\presentacion\\capas-y-limpieza\\generar.py

Todas las cifras salen del almacén publicado (`cpd.publicar.ruta_almacen_publicado`, solo lectura), de los resultados de
los modelos (`data/curated/modelos/`) y de ficheros reales de `data/raw/`, que solo se leen. Los gráficos son SVG
dibujados aquí, sin matplotlib. El PDF se imprime con Chrome o Edge, igual que «Por qué A Coruña».
"""
from __future__ import annotations

import html
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

CARPETA = Path(__file__).resolve().parent
RAIZ = CARPETA.parents[2]
sys.path.insert(0, str(RAIZ / "src"))

from cpd.features.demanda import preparar_serie_modelo, serie_demanda_ccaa  # noqa: E402
from cpd.fuentes import ree  # noqa: E402
from cpd.modelos import anual  # noqa: E402
from cpd.modelos import precio_luz as pl  # noqa: E402
from cpd.publicar import ruta_almacen_publicado  # noqa: E402

SALIDA_HTML = CARPETA / "capas_y_limpieza.html"
SALIDA_PDF = CARPETA / "Capas_y_limpieza.pdf"
MODELOS = RAIZ / "data" / "curated" / "modelos"
NAVEGADORES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)
MADRID = "13"  # código INE de la comunidad del ejemplo
MESES = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
MESES_LARGOS = ("enero", "febrero", "marzo", "abril", "mayo", "junio", "julio", "agosto", "septiembre", "octubre",
                "noviembre", "diciembre")
BRONCE, PLATA, ORO = "#a4622c", "#6f7a86", "#a77c00"
AZUL, GRIS, OSCURO, VALIDO = "#257de0", "#bcc1c8", "#22262b", "#d6e4d0"
# Motivo del registro de calidad (cpd.fuentes.calidad) → (texto para leer, color).
MOTIVOS = {
    "cociente interanual fuera de [0.6, 1.6]": ("Salto imposible frente al mismo mes del año anterior", "#e08a2c"),
    "fallo de la fuente en el mes": ("Fallo de la fuente: falla la mitad o más de las peninsulares", "#c0392b"),
    "demanda ≤ 0": ("Demanda negativa o cero", "#7b3fa0"),
    "mes en curso (incompleto)": ("Mes aún sin terminar", "#5f6b78"),
}
NOMBRES = {
    "ets": "ETS (Holt-Winters amortiguado)", "ridge": "Ridge (regresión regularizada)",
    "estacional": "Mismo mes del año anterior", "estacional_tendencia": "Mismo mes del año anterior × tendencia",
    "combinacion": "Combinación (media de los 3 mejores)", "gradient_boosting": "Gradient boosting",
    "extra_trees": "Extra trees", "precio_hoy": "Repetir el precio de hoy",
    "mismo_dia_semana": "Precio del mismo día de la semana pasada", "media_7d": "Media de los últimos 7 días",
    "media_28d": "Media de los últimos 28 días",
}
TIPOS = {"ets": "estadístico", "ridge": "ML", "gradient_boosting": "ML", "extra_trees": "ML", "combinacion": "mezcla"}

ESTILO = """
@page { size: A4; margin: 15mm 16mm 16mm;
  @bottom-left { content: "Proyecto 3 · Bronze, Silver y Gold"; font: 8pt "Segoe UI", Arial; color: #6b7078; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 8pt "Segoe UI", Arial; color: #6b7078; } }
* { box-sizing: border-box; }
body { margin: 0; font: 9.6pt/1.5 "Segoe UI", Arial, sans-serif; color: #191919; }
section { break-before: page; }
section.portada { break-before: auto; }
section.seguida { break-before: auto; margin-top: 9mm; }
table.junta { break-inside: avoid; }
h1 { font-size: 38pt; line-height: 1.02; margin: 0 0 3mm; letter-spacing: -0.6pt; }
h1 .b { color: #a4622c; } h1 .s { color: #6f7a86; } h1 .g { color: #a77c00; }
h2 { font-size: 17pt; line-height: 1.2; margin: 0 0 2.5mm; }
h2 .paso { color: #257de0; }
h3 { font-size: 11.5pt; margin: 5mm 0 1.6mm; break-after: avoid; display: flex; align-items: center; gap: 2mm; }
p, ul, ol { margin: 0 0 2.4mm; orphans: 3; widows: 3; }
ul, ol { padding-left: 5mm; } li { margin-bottom: 1mm; }
strong, b { font-weight: 600; }
code { font: 8.6pt Consolas, "Cascadia Mono", monospace; background: #f1f3f6; border-radius: 3px; padding: 0 1mm; }
.antetitulo { font-size: 9pt; letter-spacing: 0.4pt; text-transform: uppercase; color: #666; margin: 14mm 0 4mm; }
.sub { font-size: 13pt; line-height: 1.4; color: #3d4148; max-width: 160mm; margin-bottom: 7mm; }
.respuesta { border: 1.5px solid #257de0; background: #f2f7fd; border-radius: 8px; padding: 4mm 5mm; margin: 0 0 6mm; }
.respuesta .q { display: block; font-size: 12pt; color: #1d63b8; font-weight: 700; margin-bottom: 1.2mm; }
.respuesta .si { font-size: 15pt; font-weight: 700; color: #0b7a1c; }
.fichas { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; margin: 0 0 6mm; }
.ficha { border: 1px solid #dde1e6; border-radius: 6px; padding: 3mm 3.5mm; break-inside: avoid; }
.ficha .grande { font-size: 21pt; font-weight: 700; line-height: 1.05; color: #1d63b8; }
.ficha .texto { font-size: 8.6pt; color: #3d4148; margin-top: 1mm; line-height: 1.35; }
.indice { display: grid; grid-template-columns: repeat(4, 1fr); gap: 3mm; }
.indice div { border-top: 2px solid #22262b; padding-top: 1.5mm; font-size: 9pt; }
.indice b { display: block; font-size: 10pt; }
.capa { display: inline-block; font-size: 7.6pt; font-weight: 700; letter-spacing: 0.5pt; text-transform: uppercase;
  color: #fff; border-radius: 3px; padding: 0.3mm 1.6mm; vertical-align: middle; }
.capa.bronze { background: #a4622c; } .capa.silver { background: #6f7a86; } .capa.gold { background: #a77c00; }
.tres { display: grid; grid-template-columns: 1fr 7mm 1fr 7mm 1fr; align-items: stretch; margin: 2mm 0 3mm; }
.flecha { display: flex; align-items: center; justify-content: center; font-size: 16pt; color: #9aa1aa; }
.caja-capa { border-radius: 8px; padding: 3mm 3.5mm; border: 1.5px solid; break-inside: avoid; }
.caja-capa.bronze { border-color: #a4622c; background: #fbf4ee; } .caja-capa.silver { border-color: #6f7a86; background: #f4f6f8; }
.caja-capa.gold { border-color: #a77c00; background: #fcf8ea; }
.caja-capa h4 { margin: 0; font-size: 14pt; } .caja-capa.bronze h4 { color: #8a4f22; }
.caja-capa.silver h4 { color: #535d68; } .caja-capa.gold h4 { color: #7f5f00; }
.caja-capa .lema { font-size: 9pt; font-weight: 600; color: #3d4148; margin-bottom: 1.5mm; }
.caja-capa ul { padding-left: 4mm; margin: 0; font-size: 8.7pt; line-height: 1.4; }
.caja-capa .cuantas { margin-top: 2mm; font-size: 8.4pt; color: #555b63; }
.cocina { display: grid; grid-template-columns: 1fr 7mm 1fr 7mm 1fr; margin: 0 0 4mm; }
.cocina div.c { font-size: 8.8pt; line-height: 1.4; color: #2f3338; padding: 2mm 3mm; background: #f7f8fa; border-radius: 6px; }
.cocina div.c b { display: block; }
.etiqueta { font-size: 8pt; letter-spacing: 0.4pt; text-transform: uppercase; color: #6b7078; margin: 3mm 0 1mm; }
.flujo { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3mm; margin: 2mm 0 4mm; border: 1px solid #dde1e6;
  border-radius: 8px; padding: 3mm 3.5mm; break-inside: avoid; }
.flujo .col { border-left: 3px solid; padding-left: 2.6mm; }
.flujo .col.bronze { border-color: #a4622c; } .flujo .col.silver { border-color: #6f7a86; } .flujo .col.gold { border-color: #a77c00; }
.flujo .col h5 { margin: 0 0 1mm; font-size: 8pt; letter-spacing: 0.6pt; text-transform: uppercase; }
.flujo .col.bronze h5 { color: #8a4f22; } .flujo .col.silver h5 { color: #535d68; } .flujo .col.gold h5 { color: #7f5f00; }
.flujo .t { font: 8.2pt Consolas, "Cascadia Mono", monospace; display: block; margin-top: 1.1mm; }
.flujo .d { font-size: 7.9pt; color: #555b63; display: block; line-height: 1.3; }
.flujo .papel { font: 7.2pt "Segoe UI", Arial; color: #fff; background: #8a929c; border-radius: 2px; padding: 0 1mm; margin-left: 1mm; }
.ejemplo { display: grid; grid-template-columns: 1fr 6mm 1fr 6mm 1fr; margin: 1mm 0 4mm; break-inside: avoid; }
.ejemplo .paso { border: 1px solid #dde1e6; border-top: 3px solid; border-radius: 6px; padding: 2.2mm 2.6mm; font-size: 8.4pt; }
.ejemplo .paso.bronze { border-top-color: #a4622c; } .ejemplo .paso.silver { border-top-color: #6f7a86; }
.ejemplo .paso.gold { border-top-color: #a77c00; }
.ejemplo pre { font: 7.3pt/1.4 Consolas, "Cascadia Mono", monospace; background: #f4f5f7; border-radius: 4px; padding: 1.6mm 2mm;
  margin: 1mm 0; white-space: pre; overflow: hidden; }
.ejemplo .pie { font-size: 7.8pt; color: #555b63; line-height: 1.35; }
.ejemplo table { margin: 1mm 0; font-size: 7.9pt; }
.ejemplo td { padding: 0.5mm 1.2mm; } .ejemplo td:first-child { color: #555b63; }
.vacio { color: #c0392b; font-weight: 700; }
.caja { border: 1px solid #dde1e6; background: #f7f8fa; border-radius: 6px; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.aviso { border: 1px solid #ebc79b; background: #fdf5ea; border-radius: 6px; padding: 3mm 4mm; margin: 2mm 0 4mm; break-inside: avoid; }
.caja > b:first-child, .aviso > b:first-child { display: block; margin-bottom: 1mm; }
.pasos { counter-reset: paso; list-style: none; padding-left: 0; }
.pasos li { counter-increment: paso; position: relative; padding-left: 7.5mm; margin-bottom: 1.6mm; }
.pasos li::before { content: counter(paso); position: absolute; left: 0; top: 0.2mm; width: 5mm; height: 5mm; border-radius: 50%;
  background: #22262b; color: #fff; font-size: 7.6pt; font-weight: 700; text-align: center; line-height: 5mm; }
table { border-collapse: collapse; width: 100%; margin: 1.5mm 0 4mm; font-size: 8.7pt; line-height: 1.35; }
th, td { text-align: left; vertical-align: top; padding: 1.2mm 2mm; border-bottom: 1px solid #e3e6ea; }
th { background: #f1f3f6; font-weight: 600; } tr { break-inside: avoid; } thead { display: table-header-group; }
td.n, th.n { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
tr.destacada td { background: #eef4fc; font-weight: 600; }
tr.total td { border-top: 1.5px solid #9aa1aa; font-weight: 700; }
td.barra-celda { width: 38mm; white-space: nowrap; }
.barra { height: 3mm; background: #257de0; border-radius: 0 2px 2px 0; display: inline-block; vertical-align: middle; }
.barra.gris { background: #bcc1c8; }
.tipo { font-size: 7.6pt; border-radius: 2px; padding: 0 1.2mm; color: #fff; white-space: nowrap; }
.tipo.ml { background: #257de0; } .tipo.est { background: #5f6b78; } .tipo.regla { background: #9aa1aa; }
.tipo.mezcla { background: #7d63c7; }
figure { margin: 2mm 0 4mm; break-inside: avoid; }
figure svg.grafico { width: 100%; height: auto; display: block; }
svg.grafico text { font-family: "Segoe UI", Arial, sans-serif; }
figcaption { font-size: 8.4pt; color: #555b63; margin-top: 1mm; line-height: 1.4; }
figcaption b { color: #22262b; }
.leyenda { display: flex; flex-wrap: wrap; gap: 1.5mm 5mm; font-size: 8.2pt; margin: 1mm 0 0; color: #2f3338; }
.leyenda span::before { content: ""; display: inline-block; width: 3mm; height: 3mm; border-radius: 1px; margin-right: 1.4mm;
  vertical-align: -0.4mm; background: var(--c); border: 1px solid var(--borde, transparent); }
.nota { font-size: 8.2pt; color: #555b63; }
.ideas { counter-reset: idea; list-style: none; padding: 0; break-inside: avoid; }
.ideas li { counter-increment: idea; border-left: 3px solid #257de0; background: #f5f8fc; padding: 2mm 3mm 2mm 10mm;
  border-radius: 0 5px 5px 0; margin-bottom: 2mm; position: relative; break-inside: avoid; }
.ideas li::before { content: counter(idea); position: absolute; left: 3mm; top: 2mm; font-weight: 700; color: #1d63b8; }
"""


# ---------------------------------------------------------------------------------------------------------------------
# Formato
# ---------------------------------------------------------------------------------------------------------------------

def num(x: float, d: int = 0) -> str:
    """Número con formato español: 1.234,5."""
    return f"{x:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def pct(x: float, d: int = 1) -> str:
    return f"{num(x, d)} %"


def e(texto: Any) -> str:
    return html.escape(str(texto))


def mes(t: pd.Timestamp) -> str:
    """«jul 2026»."""
    t = pd.Timestamp(t)
    return f"{MESES[t.month - 1]} {t.year}"


def fecha(t: pd.Timestamp) -> str:
    """«8 de marzo de 2022»."""
    t = pd.Timestamp(t)
    return f"{t.day} de {MESES_LARGOS[t.month - 1]} de {t.year}"


def corta(t: pd.Timestamp) -> str:
    """«8/3/2022»."""
    t = pd.Timestamp(t)
    return f"{t.day}/{t.month}/{t.year}"


# ---------------------------------------------------------------------------------------------------------------------
# Datos: todo sale del almacén publicado, de los resultados de los modelos y de data/raw (solo lectura)
# ---------------------------------------------------------------------------------------------------------------------

def _valores_demanda(datos: dict) -> list[dict]:
    """Valores de demanda de un JSON de REData, igual que `cpd.fuentes.ree.demanda_ccaa_mensual`."""
    return ree._serie(datos, "Demanda en b.c.") or ree._valores_primer_bloque(datos)


def reunir() -> dict[str, Any]:
    """Cifras, ejemplos y series del documento. Comprueba que los ejemplos de cada capa cuadran entre sí."""
    con = duckdb.connect(str(ruta_almacen_publicado()), read_only=True)
    q = lambda sql: con.execute(sql).df()  # noqa: E731
    d: dict[str, Any] = {"hoy": date.today()}
    d["capas"] = q("SELECT capa, count(*) AS n FROM meta.catalogo GROUP BY capa").set_index("capa")["n"].to_dict()
    cat = q("SELECT capa, tabla, formato, ficheros, megabytes, filas, columnas FROM meta.catalogo")
    d["cat"] = {(f.capa, f.tabla): f for f in cat.itertuples()}

    # ---- Demanda
    silver = q("SELECT * FROM silver.ccaa_demanda")
    silver["codigo_ccaa"] = silver["codigo_ccaa"].astype(str).str.zfill(2)
    silver["fecha"] = pd.to_datetime(silver["fecha"])
    registro = q("SELECT * FROM silver.calidad_demanda_ccaa")
    registro["codigo_ccaa"] = registro["codigo_ccaa"].astype(str).str.zfill(2)
    registro["mes"] = pd.to_datetime(registro["mes"])
    panel = q("SELECT * FROM gold.panel_provincia_mes")
    panel["mes"] = pd.to_datetime(panel["mes"])
    serie = preparar_serie_modelo(serie_demanda_ccaa(panel))
    peninsulares = silver[~silver["codigo_ccaa"].isin(pl.COMUNIDADES_FUERA)]
    fin_modelo = serie[~serie["imputado"]].groupby("codigo_ccaa")["mes"].max()
    d["dem"] = {
        "silver": silver, "registro": registro, "serie": serie,
        "comunidades": silver["codigo_ccaa"].nunique(), "desde": silver["fecha"].min(), "hasta": silver["fecha"].max(),
        "hasta_peninsula": peninsulares.dropna(subset=["demanda_mwh"])["fecha"].max(),
        "anios": silver["fecha"].dt.year.nunique(),
        "panel_filas": len(panel), "panel_columnas": panel.shape[1], "panel_provincias": panel["codigo_provincia"].nunique(),
        "panel_meses": panel["mes"].nunique(),
        "panel_con_demanda": int(panel["demanda_ccaa_mwh"].notna().sum()),
        "imputados": serie[serie["imputado"]][["ccaa", "mes"]],
        "fin_peninsula": fin_modelo[~fin_modelo.index.isin(pl.COMUNIDADES_FUERA)].max(),
        "n_fin_peninsula": int((~fin_modelo.index.isin(pl.COMUNIDADES_FUERA)).sum()),
        "origenes": anual.definir_origenes(fin_modelo.min()),
        "metricas": q("SELECT * FROM gold.anual_metricas_demanda"),
        "resultado": json.loads((MODELOS / "previsiones_1_anio.json").read_text(encoding="utf-8"))["demanda"],
    }
    # Ejemplo de Madrid en el primer mes apartado: Bronze (JSON) → Silver (fila) → Gold (vacío y motivo).
    mad = registro[registro["codigo_ccaa"] == MADRID].sort_values("mes")
    assert not mad.empty, "Madrid ya no tiene meses apartados: cambia el ejemplo"
    ejemplo = mad.iloc[0]
    geo = ree._ccaa_ree()[MADRID]
    crudo = json.loads((RAIZ / "data/raw/api/ree/demanda_ccaa" / f"{geo}_{ejemplo['mes'].year}.json").read_text(encoding="utf-8"))
    punto = next(p for p in _valores_demanda(crudo)
                 if ree._hora_local(p["datetime"]).to_period("M") == ejemplo["mes"].to_period("M"))
    fila_silver = silver[(silver["codigo_ccaa"] == MADRID) & (silver["fecha"] == ejemplo["mes"])].iloc[0]
    fila_gold = panel[(panel["codigo_ccaa"].astype(str).str.zfill(2) == MADRID) & (panel["mes"] == ejemplo["mes"])].iloc[0]
    assert abs(float(punto["value"]) - fila_silver["demanda_mwh"]) < 0.01 and pd.isna(fila_gold["demanda_ccaa_mwh"])
    anterior = silver[(silver["codigo_ccaa"] == MADRID) & (silver["fecha"] == ejemplo["mes"] - pd.DateOffset(years=1))]
    d["dem"]["ejemplo"] = {"geo": geo, "punto": punto, "silver": fila_silver, "gold": fila_gold, "registro": ejemplo,
                           "anterior": float(anterior["demanda_mwh"].iloc[0]), "todos": mad}

    # ---- Precio de la luz
    precios = q("SELECT * FROM silver.precios_diarios ORDER BY fecha")
    precios["fecha"] = pd.to_datetime(precios["fecha"])
    gas = q("SELECT min(fecha) AS desde, max(fecha) AS hasta, count(*) AS n FROM silver.gas_diario").iloc[0]
    clima = q("SELECT count(*) AS n, count(DISTINCT codigo_provincia) AS prov, count(*) - count(tmedia_c) AS vacios_t, "
              "count(*) - count(viento_medio_kmh) AS vacios_v FROM silver.clima_diario").iloc[0]
    provincias = q("SELECT codigo_ccaa FROM silver.provincias")
    resultado = json.loads((MODELOS / "precio_luz.json").read_text(encoding="utf-8"))
    # Ejemplo: el último día completo del último fichero de precios de data/raw.
    fichero = sorted((RAIZ / "data/raw/api/ree/precios").glob("*.json"))[-1]
    spot = pd.DataFrame(ree._serie(json.loads(fichero.read_text(encoding="utf-8")), ree.NOMBRE_SERIE_SPOT))
    spot["hora"] = spot["datetime"].map(ree._hora_local)
    spot["dia"] = spot["hora"].dt.normalize()
    por_dia = spot.groupby("dia").size()
    dia = por_dia[por_dia == por_dia.max()].index.max()
    valores = spot[spot["dia"] == dia].sort_values("hora")
    media = float(valores["value"].mean())
    en_silver = float(precios.loc[precios["fecha"] == dia, "precio_spot_eur_mwh"].iloc[0])
    assert abs(media - en_silver) < 0.01, (media, en_silver)
    d["pre"] = {
        "precios": precios, "gas": gas, "clima": clima, "resultado": resultado,
        "h1": next(h for h in resultado["horizontes"] if h["dias"] == 1),
        "peninsulares": int((~provincias["codigo_ccaa"].astype(str).str.zfill(2).isin(pl.COMUNIDADES_FUERA)).sum()),
        "ejemplo": {"fichero": fichero, "dia": dia, "valores": valores, "media": media},
        "maximo": precios.loc[precios["precio_spot_eur_mwh"].idxmax()],
        "minimo": precios.loc[precios["precio_spot_eur_mwh"].idxmin()],
        "pvpc": int(precios["precio_pvpc_eur_mwh"].notna().sum()),
        "metricas": q("SELECT * FROM gold.metricas_precio_luz WHERE horizonte_dias = 1"),
        "ventana_anios": pl.DIAS_ENTRENAMIENTO // 365,
    }
    con.close()
    return d


# ---------------------------------------------------------------------------------------------------------------------
# Gráficos (SVG). Ancho lógico 700: en A4 ocupa 178 mm, así que 10 unidades de texto son unos 7 pt.
# ---------------------------------------------------------------------------------------------------------------------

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
        """Líneas horizontales de referencia con su valor a la izquierda."""
        partes = []
        for v in marcas:
            y = self.y(v)
            partes.append(f'<line x1="{self.izq}" x2="{self.ancho - self.der}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e6e8eb"/>'
                          f'<text x="{self.izq - 5}" y="{y + 3.5:.1f}" font-size="10" fill="#6b7078" text-anchor="end">{formato(v)}</text>')
        return "".join(partes)


def svg(ancho: float, alto: float, cuerpo: str, titulo: str) -> str:
    return (f'<svg class="grafico" viewBox="0 0 {ancho:.0f} {alto:.0f}" xmlns="http://www.w3.org/2000/svg" role="img" '
            f'aria-label="{e(titulo)}">{cuerpo}</svg>')


def grafico_madrid(dem: dict) -> str:
    """Demanda mensual de Madrid en GWh desde 2023, con los meses apartados en rojo."""
    s = dem["silver"]
    s = s[(s["codigo_ccaa"] == MADRID) & (s["fecha"] >= "2023-01-01")].sort_values("fecha")
    apartados = set(dem["ejemplo"]["todos"]["mes"])
    meses = list(s["fecha"])
    pos = {m: i for i, m in enumerate(meses)}
    gwh = s.set_index("fecha")["demanda_mwh"] / 1e3
    L = Lienzo(700, 250, (52, 14, 14, 28), (0, len(meses) - 1), (0, float(gwh.max()) * 1.12))
    partes = [L.rejilla_y(list(range(0, int(L.y1) + 1, 500)), num),
              '<text x="8" y="10" font-size="10" fill="#6b7078">GWh</text>']
    for m in meses:
        if m.month == 1:
            x = L.x(pos[m])
            partes.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{L.alto - L.aba}" y2="{L.alto - L.aba + 4}" stroke="#9aa1aa"/>'
                          f'<text x="{x:.1f}" y="{L.alto - 9}" font-size="10" fill="#6b7078" text-anchor="middle">{m.year}</text>')
    tramos, tramo = [], []
    for m in meses:
        if m in apartados:
            tramos, tramo = tramos + ([tramo] if tramo else []), []
        else:
            tramo.append(m)
    tramos += [tramo] if tramo else []
    for t in tramos:
        puntos = " ".join(f"{L.x(pos[m]):.1f},{L.y(gwh[m]):.1f}" for m in t)
        partes.append(f'<polyline points="{puntos}" fill="none" stroke="{OSCURO}" stroke-width="2" stroke-linejoin="round"/>')
        partes += [f'<circle cx="{L.x(pos[m]):.1f}" cy="{L.y(gwh[m]):.1f}" r="2.2" fill="{OSCURO}"/>' for m in t]
    rojos = [m for m in meses if m in apartados]
    partes += [f'<circle cx="{L.x(pos[m]):.1f}" cy="{L.y(gwh[m]):.1f}" r="5" fill="#c0392b" stroke="#fff" stroke-width="2"/>'
               for m in rojos]
    if rojos:
        m0 = rojos[0]
        x, y = L.x(pos[m0]), L.y(gwh[m0])
        normal = gwh[[m for m in meses if m.month == m0.month and m not in apartados]].iloc[-1]
        texto = " y ".join(f"{MESES[m.month - 1]} {m.year}: {num(gwh[m])} GWh" for m in rojos)
        partes.append(f'<line x1="{x - 6:.1f}" y1="{y - 6:.1f}" x2="{x - 56:.1f}" y2="{y - 64:.1f}" stroke="#c0392b"/>'
                      f'<text x="{x - 60:.1f}" y="{y - 82:.1f}" font-size="10.5" fill="#c0392b" text-anchor="end" font-weight="700">{e(texto)}</text>'
                      f'<text x="{x - 60:.1f}" y="{y - 68:.1f}" font-size="10" fill="#3d4148" text-anchor="end">'
                      f'Imposible: un {MESES_LARGOS[m0.month - 1]} normal ronda los {num(round(normal, -2))} GWh</text>')
    return svg(L.ancho, L.alto, "".join(partes), "Demanda mensual de Madrid con los meses apartados")


def mapa_calor(dem: dict) -> str:
    """Casillas comunidad × mes: dato válido, apartado (color de su motivo) o aún sin publicar, con su leyenda."""
    s, reg = dem["silver"], dem["registro"]
    meses = list(pd.date_range(reg["mes"].min() - pd.DateOffset(months=3), s["fecha"].max(), freq="MS"))
    nombres = s.drop_duplicates("codigo_ccaa").set_index("codigo_ccaa")["ccaa"].sort_values()
    con_dato = s.dropna(subset=["demanda_mwh"])
    hay = set(zip(con_dato["codigo_ccaa"], con_dato["fecha"]))
    motivo = {(f.codigo_ccaa, f.mes): f.motivo for f in reg.itertuples()}
    izq, ancho_c, alto_c, arriba = 150, 29, 12.5, 30
    partes = []
    for j, m in enumerate(meses):
        x = izq + j * ancho_c + ancho_c / 2
        partes.append(f'<text x="{x:.1f}" y="{arriba - 14}" font-size="9" fill="#555b63" text-anchor="middle">{MESES[m.month - 1]}</text>')
        if j == 0 or m.month == 1:
            partes.append(f'<text x="{x:.1f}" y="{arriba - 3}" font-size="9" fill="#22262b" text-anchor="middle" font-weight="700">{m.year}</text>')
    for i, (codigo, nombre) in enumerate(nombres.items()):
        y = arriba + i * alto_c
        partes.append(f'<text x="{izq - 6}" y="{y + 9}" font-size="9.2" fill="#22262b" text-anchor="end">{e(nombre)}</text>')
        for j, m in enumerate(meses):
            color = (MOTIVOS.get(motivo[(codigo, m)], ("", "#c0392b"))[1] if (codigo, m) in motivo
                     else VALIDO if (codigo, m) in hay else "#ffffff")
            borde = "#d5d9de" if color == "#ffffff" else "none"
            partes.append(f'<rect x="{izq + j * ancho_c + 1}" y="{y + 1:.1f}" width="{ancho_c - 2}" height="{alto_c - 2}" rx="1.5" '
                          f'fill="{color}" stroke="{borde}"/>')
    cuenta = reg["motivo"].value_counts()
    leyenda = [f'<span style="--c:{VALIDO}">Dato válido</span>']
    leyenda += [f'<span style="--c:{color}">{e(texto)} ({cuenta.get(clave, 0)})</span>' for clave, (texto, color) in MOTIVOS.items()]
    leyenda.append('<span style="--c:#ffffff; --borde:#c9ced4">Aún sin publicar</span>')
    dibujo = svg(izq + ancho_c * len(meses) + 6, arriba + alto_c * len(nombres) + 4, "".join(partes),
                 "Meses de demanda apartados por comunidad")
    return dibujo + f'<div class="leyenda">{"".join(leyenda)}</div>'


def linea_tiempo(filas: list[tuple[str, tuple[pd.Timestamp, pd.Timestamp, str, str]]],
                 desde: pd.Timestamp, hasta: pd.Timestamp, titulo: str) -> str:
    """Una barra por fila sobre un eje de años: (etiqueta, (inicio, fin, color, texto))."""
    izq, alto_f = 150, 28
    alto = 30 + alto_f * len(filas)
    L = Lienzo(700, alto, (izq, 10, 4, 22), (desde.toordinal(), hasta.toordinal()), (0, 1))
    partes = []
    for anio in range(desde.year, hasta.year):
        x = L.x(pd.Timestamp(anio, 1, 1).toordinal())
        partes.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="4" y2="{alto - 20}" stroke="#eceef1"/>')
        partes.append(f'<text x="{L.x(pd.Timestamp(anio, 7, 1).toordinal()):.1f}" y="{alto - 7}" font-size="9" fill="#6b7078" '
                      f'text-anchor="middle">{"’" + str(anio)[2:] if anio > desde.year else anio}</text>')
    for i, (etiqueta, (ini, fin, color, texto)) in enumerate(filas):
        y = 6 + i * alto_f
        partes.append(f'<text x="{izq - 8}" y="{y + 14}" font-size="10" fill="#22262b" text-anchor="end" font-weight="600">{e(etiqueta)}</text>')
        x0, x1 = L.x(pd.Timestamp(ini).toordinal()), L.x(pd.Timestamp(fin).toordinal())
        partes.append(f'<rect x="{x0:.1f}" y="{y + 3}" width="{max(x1 - x0, 2):.1f}" height="16" rx="3" fill="{color}"/>')
        dentro = x1 - x0 > len(texto) * 5.3 + 10
        claro = color in (GRIS, "#cfe0f6")
        if dentro:
            partes.append(f'<text x="{(x0 + x1) / 2:.1f}" y="{y + 15}" font-size="9.2" text-anchor="middle" '
                          f'fill="{"#22262b" if claro else "#fff"}">{e(texto)}</text>')
        else:
            partes.append(f'<text x="{x0 - 5:.1f}" y="{y + 15}" font-size="9.2" text-anchor="end" fill="#22262b">{e(texto)}</text>')
    return svg(L.ancho, alto, "".join(partes), titulo)


def grafico_cuartos(pre: dict) -> str:
    """Los precios de un día tal como llegan (Bronze) y su media (Silver)."""
    ej = pre["ejemplo"]
    v = ej["valores"]["value"].to_numpy()
    n = len(v)
    tope = max(float(v.max()) * 1.15, ej["media"] * 1.3)
    paso = 50 if tope > 150 else 25
    L = Lienzo(700, 210, (46, 112, 22, 24), (0, n), (0, tope))
    partes = [L.rejilla_y(list(range(0, int(tope) + 1, paso)), num),
              '<text x="4" y="10" font-size="10" fill="#6b7078">€/MWh</text>']
    ancho_barra = (L.x(1) - L.x(0)) * 0.72
    for i, valor in enumerate(v):
        partes.append(f'<rect x="{L.x(i) + 0.4:.1f}" y="{L.y(valor):.1f}" width="{ancho_barra:.2f}" '
                      f'height="{L.y(0) - L.y(valor):.1f}" fill="{BRONCE}" opacity="0.8"/>')
    for h in (0, 6, 12, 18, 24):
        partes.append(f'<text x="{L.x(h * n / 24):.1f}" y="{L.alto - 8}" font-size="9.5" fill="#6b7078" text-anchor="middle">{h} h</text>')
    y = L.y(ej["media"])
    partes.append(f'<line x1="{L.izq}" x2="{L.x(n):.1f}" y1="{y:.1f}" y2="{y:.1f}" stroke="{OSCURO}" stroke-width="2.2" stroke-dasharray="7 4"/>'
                  f'<text x="{L.x(n) + 8:.1f}" y="{y - 4:.1f}" font-size="10.5" fill="#22262b" font-weight="700">Media del día</text>'
                  f'<text x="{L.x(n) + 8:.1f}" y="{y + 10:.1f}" font-size="10.5" fill="#22262b">{num(ej["media"], 2)} €/MWh</text>')
    return svg(L.ancho, L.alto, "".join(partes), "Precios de un día y su media")


def grafico_historico(pre: dict) -> str:
    """Precio spot diario desde 2015 (media semanal para dibujar), con el máximo y el mínimo diarios marcados."""
    p = pre["precios"].set_index("fecha")["precio_spot_eur_mwh"]
    semanal = p.resample("W").mean().dropna()
    desde, hasta = p.index.min(), p.index.max()
    L = Lienzo(700, 230, (46, 16, 14, 24), (desde.toordinal(), hasta.toordinal()),
               (0, float(pre["maximo"]["precio_spot_eur_mwh"]) * 1.08))
    partes = [L.rejilla_y([0, 100, 200, 300, 400, 500], num),
              '<text x="4" y="10" font-size="10" fill="#6b7078">€/MWh</text>']
    for anio in range(desde.year, hasta.year + 1):
        partes.append(f'<text x="{L.x(pd.Timestamp(anio, 7, 1).toordinal()):.1f}" y="{L.alto - 8}" font-size="9.5" fill="#6b7078" '
                      f'text-anchor="middle">{anio}</text>')
    puntos = " ".join(f"{L.x(t.toordinal()):.1f},{L.y(v):.1f}" for t, v in semanal.items())
    partes.append(f'<polyline points="{puntos}" fill="none" stroke="{PLATA}" stroke-width="1.6" stroke-linejoin="round"/>')
    for fila, nombre, ancla in ((pre["maximo"], "Máximo del día", "start"), (pre["minimo"], "Mínimo del día", "end")):
        x, y = L.x(fila["fecha"].toordinal()), L.y(fila["precio_spot_eur_mwh"])
        texto = f'{nombre}: {num(fila["precio_spot_eur_mwh"], 2)} €/MWh ({corta(fila["fecha"])})'
        if ancla == "start":  # el máximo, arriba: etiqueta a la derecha del punto
            partes.append(f'<text x="{x + 9:.1f}" y="{y + 4:.1f}" font-size="10" fill="#22262b" font-weight="600">{texto}</text>')
        else:  # el mínimo, abajo del todo: etiqueta encima de la línea, unida con una guía
            ye = L.y(330)
            partes.append(f'<line x1="{x:.1f}" y1="{y - 5:.1f}" x2="{x:.1f}" y2="{ye + 5:.1f}" stroke="#22262b" stroke-width="0.8"/>'
                          f'<text x="{x + 4:.1f}" y="{ye:.1f}" font-size="10" fill="#22262b" text-anchor="end" font-weight="600">{texto}</text>')
        partes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="{OSCURO}" stroke="#fff" stroke-width="1.5"/>')
    return svg(L.ancho, L.alto, "".join(partes), "Precio diario de la luz desde 2015")


def camino_de_un_dato(capas: dict[str, int]) -> str:
    """Esquema de la portada: fuentes → Bronze → Silver → Gold → uso, con lo que hace cada paso."""
    cajas = [  # (título, color del borde, fondo, líneas de texto, si la línea central es una ruta)
        ("Fuentes", "#5f6b78", "#f4f5f7", ["Red Eléctrica,", "MIBGAS, NASA, INE…", "APIs y descargas"], False),
        ("Bronze", BRONCE, "#fbf4ee", ["tal cual llega", "data/raw", f"{num(capas.get('bronze', 0))} tablas"], True),
        ("Silver", PLATA, "#f4f6f8", ["limpio y con tipos", "data/curated/tablas", f"{num(capas.get('silver', 0))} tablas"], True),
        ("Gold", ORO, "#fcf8ea", ["listo para usar", "almacén DuckDB", f"{num(capas.get('gold', 0))} tablas"], False),
        ("Uso", OSCURO, "#f4f5f7", ["modelos, mapa web", "y paneles", "solo leen"], False),
    ]
    verbos = ["descarga", "limpia", "prepara", "lee"]
    ancho_c, hueco, alto_c = 103, 46, 86
    partes = []
    for i, (titulo, color, fondo, lineas, ruta) in enumerate(cajas):
        x = i * (ancho_c + hueco)
        cx = x + ancho_c / 2
        partes.append(f'<rect x="{x + 1}" y="6" width="{ancho_c - 2}" height="{alto_c}" rx="7" fill="{fondo}" stroke="{color}" stroke-width="1.6"/>'
                      f'<text x="{cx}" y="27" font-size="13" font-weight="700" fill="{color}" text-anchor="middle">{titulo}</text>')
        for k, linea in enumerate(lineas):
            fuente = ' font-family="Consolas, monospace" font-size="8.6"' if ruta and k == 1 else ' font-size="9.6"'
            partes.append(f'<text x="{cx}" y="{47 + k * 15}"{fuente} fill="#3d4148" text-anchor="middle">{e(linea)}</text>')
        if i < len(verbos):
            x0, x1 = x + ancho_c + 5, x + ancho_c + hueco - 5
            partes.append(f'<line x1="{x0}" x2="{x1 - 5}" y1="52" y2="52" stroke="#9aa1aa" stroke-width="1.6"/>'
                          f'<path d="M{x1 - 6},47 L{x1},52 L{x1 - 6},57 Z" fill="#9aa1aa"/>'
                          f'<text x="{(x0 + x1) / 2}" y="43" font-size="8.8" fill="#555b63" text-anchor="middle">{verbos[i]}</text>')
    return svg(len(cajas) * ancho_c + (len(cajas) - 1) * hueco, alto_c + 12, "".join(partes), "El camino de un dato")


def que_sabe_hoy() -> str:
    """Esquema: hasta dónde conoce el modelo cada dato el día de hoy, para prever el precio de mañana."""
    columnas = ["hace 2 meses", "…", "hace 7 días", "ayer", "hoy", "mañana"]
    filas = [  # (dato, primera columna, última columna, nota, color)
        ("Precio de la luz", 0, 4, "conocido hasta hoy", AZUL),
        ("Precio del gas", 0, 3, "hasta ayer: el de hoy no llega a tiempo", AZUL),
        ("Tiempo (viento, sol, temperatura)", 0, 3, "hasta ayer", AZUL),
        ("Tiempo del día que se prevé", 5, 5, "el que hizo de verdad: ventaja vigilada", "#e08a2c"),
        ("Mezcla de generación", 0, 0, "2 meses de retraso: lo que tarda en publicarse", AZUL),
        ("Calendario (día, festivo)", 5, 5, "el de mañana ya se sabe hoy", AZUL),
    ]
    izq, ancho_c, alto_f, arriba = 190, 81, 25, 26
    ancho = izq + ancho_c * len(columnas) + 4
    alto = arriba + alto_f * len(filas) + 36
    partes = []
    for j, c in enumerate(columnas):
        peso = "700" if c in ("hoy", "mañana") else "400"
        partes.append(f'<text x="{izq + j * ancho_c + ancho_c / 2:.1f}" y="{arriba - 10}" font-size="10" fill="#22262b" '
                      f'text-anchor="middle" font-weight="{peso}">{c}</text>')
    x_hoy = izq + 5 * ancho_c
    partes.append(f'<line x1="{x_hoy}" x2="{x_hoy}" y1="{arriba - 4}" y2="{arriba + alto_f * len(filas)}" stroke="#22262b" '
                  f'stroke-dasharray="3 3"/>')
    for i, (nombre, ini, fin, nota, color) in enumerate(filas):
        y = arriba + i * alto_f
        partes.append(f'<text x="{izq - 8}" y="{y + 15}" font-size="10" fill="#22262b" text-anchor="end">{e(nombre)}</text>')
        x0, x1 = izq + ini * ancho_c + 3, izq + (fin + 1) * ancho_c - 3
        partes.append(f'<rect x="{x0}" y="{y + 4}" width="{x1 - x0}" height="15" rx="3" fill="{color}"/>')
        if fin - ini >= 2:
            partes.append(f'<text x="{x0 + 6}" y="{y + 15}" font-size="9.2" fill="#fff">{e(nota)}</text>')
        elif ini >= 4:
            partes.append(f'<text x="{x0 - 6}" y="{y + 15}" font-size="9.2" fill="#3d4148" text-anchor="end">{e(nota)}</text>')
        else:
            partes.append(f'<text x="{x1 + 6}" y="{y + 15}" font-size="9.2" fill="#3d4148">{e(nota)}</text>')
    yo = arriba + alto_f * len(filas) + 10
    xm = izq + 5 * ancho_c + 3
    partes.append(f'<rect x="{xm}" y="{yo}" width="{ancho_c - 6}" height="20" rx="4" fill="#22262b"/>'
                  f'<text x="{xm + (ancho_c - 6) / 2:.1f}" y="{yo + 14}" font-size="10" fill="#fff" text-anchor="middle" '
                  f'font-weight="700">objetivo</text>'
                  f'<text x="{xm - 8}" y="{yo + 14}" font-size="10" fill="#22262b" text-anchor="end">'
                  f'Lo que se quiere adivinar: el precio de mañana →</text>')
    return svg(ancho, alto, "".join(partes), "Qué sabe el modelo hoy para prever mañana")


def real_frente_a_prevision(pre: dict) -> str:
    """Precio real y previsión hecha el día antes, en los últimos días de la prueba."""
    s = pd.DataFrame(pre["resultado"]["serie"])
    s["fecha"] = pd.to_datetime(s["fecha"])
    s = s.dropna(subset=["real", "dia"])
    desde, hasta = s["fecha"].min(), s["fecha"].max()
    tope = float(max(s["real"].max(), s["dia"].max())) * 1.1
    paso = 50 if tope > 150 else 25
    L = Lienzo(700, 230, (46, 70, 22, 24), (desde.toordinal(), hasta.toordinal()), (0, tope))
    partes = [L.rejilla_y(list(range(0, int(tope) + 1, paso)), num),
              '<text x="4" y="10" font-size="10" fill="#6b7078">€/MWh</text>']
    for m in pd.date_range(desde, hasta, freq="MS"):
        partes.append(f'<text x="{L.x(m.toordinal()):.1f}" y="{L.alto - 8}" font-size="9.5" fill="#6b7078" text-anchor="middle">{mes(m)}</text>')
    for col, color, grosor in (("real", OSCURO, 2.2), ("dia", AZUL, 1.8)):
        puntos = " ".join(f"{L.x(t.toordinal()):.1f},{L.y(v):.1f}" for t, v in zip(s["fecha"], s[col]))
        partes.append(f'<polyline points="{puntos}" fill="none" stroke="{color}" stroke-width="{grosor}" stroke-linejoin="round"/>')
    ultimo = s.iloc[-1]
    y_real, y_prev = L.y(ultimo["real"]), L.y(ultimo["dia"])
    if abs(y_real - y_prev) < 14:
        medio = (y_real + y_prev) / 2
        y_real, y_prev = (medio - 7, medio + 7) if ultimo["real"] >= ultimo["dia"] else (medio + 7, medio - 7)
    xf = L.x(hasta.toordinal()) + 6
    partes.append(f'<text x="{xf:.1f}" y="{y_real + 4:.1f}" font-size="10" fill="{OSCURO}" font-weight="700">Real</text>'
                  f'<text x="{xf:.1f}" y="{y_prev + 4:.1f}" font-size="10" fill="{AZUL}" font-weight="700">Previsto</text>')
    return svg(L.ancho, L.alto, "".join(partes), "Precio real frente a la previsión del día antes")


def grafico_horizontes(pre: dict) -> str:
    """Acierto en la prueba del mejor modelo (azul) y de la mejor regla (gris), por días de antelación."""
    hs = pre["resultado"]["horizontes"]
    L = Lienzo(700, 250, (46, 10, 28, 40), (0, len(hs)), (0, 100))
    partes = []
    gana = [i for i, h in enumerate(hs) if h["contraste"] and h["contraste"]["significativo"]]
    if gana:
        x0, x1 = L.x(min(gana)) + 2, L.x(max(gana) + 1) - 2
        x2, x3 = L.x(max(gana) + 1) + 2, L.x(len(hs)) - 2
        partes.append(f'<rect x="{x0:.1f}" y="4" width="{x1 - x0:.1f}" height="{L.alto - L.aba - 4}" fill="#eef4fc" rx="4"/>'
                      f'<text x="{(x0 + x1) / 2:.1f}" y="18" font-size="10" fill="#1d63b8" text-anchor="middle" font-weight="700">'
                      f'El ML gana a la regla (con significación)</text>'
                      f'<text x="{(x2 + x3) / 2:.1f}" y="18" font-size="10" fill="#555b63" text-anchor="middle" font-weight="700">'
                      f'No gana: se usa la regla</text>')
    partes.append(L.rejilla_y([0, 25, 50, 75, 100], lambda x: f"{num(x)} %"))
    ancho = (L.x(1) - L.x(0)) * 0.34
    for i, h in enumerate(hs):
        xc = (L.x(i) + L.x(i + 1)) / 2
        for valor, color, x in ((h["acierto_test"], AZUL, xc - ancho - 1), (h["regla_test"], GRIS, xc + 1)):
            partes.append(f'<rect x="{x:.1f}" y="{L.y(valor):.1f}" width="{ancho:.1f}" height="{L.y(0) - L.y(valor):.1f}" '
                          f'fill="{color}" rx="1.5"/>')
        partes.append(f'<text x="{xc - ancho / 2 - 1:.1f}" y="{L.y(h["acierto_test"]) - 4:.1f}" font-size="8.8" fill="#1d63b8" '
                      f'text-anchor="middle" font-weight="700">{num(h["acierto_test"])}</text>')
        etiqueta = "mañana" if h["dias"] == 1 else ("1 año" if h["dias"] == 365 else f"{h['dias']} días")
        partes.append(f'<text x="{xc:.1f}" y="{L.alto - 24}" font-size="9.5" fill="#22262b" text-anchor="middle">{etiqueta}</text>')
    partes.append(f'<text x="{L.izq + (L.ancho - L.izq - L.der) / 2:.1f}" y="{L.alto - 6}" font-size="9.5" fill="#6b7078" '
                  f'text-anchor="middle">Días de antelación · azul: mejor modelo · gris: mejor regla</text>')
    return svg(L.ancho, L.alto, "".join(partes), "Acierto por días de antelación")


# ---------------------------------------------------------------------------------------------------------------------
# Piezas HTML
# ---------------------------------------------------------------------------------------------------------------------

def figura(contenido: str, pie: str) -> str:
    return f"<figure>{contenido}<figcaption>{pie}</figcaption></figure>"


def capa(nombre: str) -> str:
    return f'<span class="capa {nombre}">{nombre.capitalize()}</span>'


def tabla_flujo(columnas: dict[str, list[tuple[str, str, str]]]) -> str:
    """Tarjeta Bronze → Silver → Gold con las tablas de un modelo: (tabla, detalle, papel)."""
    partes = []
    for nombre_capa, filas in columnas.items():
        items = "".join(f'<span class="t">{e(t)}{f"<span class=papel>{e(p)}</span>" if p else ""}</span>'
                        f'<span class="d">{e(x)}</span>' for t, x, p in filas)
        partes.append(f'<div class="col {nombre_capa}"><h5>{nombre_capa.capitalize()}</h5>{items}</div>')
    return f'<div class="flujo">{"".join(partes)}</div>'


def de_bronze(d: dict, tabla: str, que: str) -> tuple[str, str, str]:
    f = d["cat"][("bronze", tabla)]
    formato = {"json": "JSON", "csv": "CSV", "fichero": "Excel"}.get(f.formato, f.formato)
    return tabla, f"{que}: {num(f.ficheros)} {formato} · {num(f.megabytes, 1)} MB", ""


def de_capa(d: dict, capa_: str, tabla: str, texto: str, papel: str = "") -> tuple[str, str, str]:
    assert (capa_, tabla) in d["cat"], (capa_, tabla)
    return tabla, texto, papel


def tabla_candidatos(metricas: pd.DataFrame, elegido: str, columna: str) -> str:
    """Candidatos ordenados por acierto en validación, con barras de validación y de prueba."""
    v = metricas[metricas["particion"] == "validacion"].set_index("modelo")[columna]
    t = metricas[metricas["particion"] == "test"].set_index("modelo")[columna]
    minimo = 60.0

    def barra(x: float, gris: bool = False) -> str:
        ancho = max((x - minimo) / (100 - minimo), 0.02) * 24
        return f'<span class="barra{" gris" if gris else ""}" style="width:{ancho:.1f}mm"></span> {pct(x)}'

    filas = []
    for modelo in v.sort_values(ascending=False).index:
        tipo = TIPOS.get(modelo, "regla")
        clase = {"ML": "ml", "estadístico": "est", "mezcla": "mezcla"}.get(tipo, "regla")
        marca = " · elegido" if modelo == elegido else ""
        filas.append(f'<tr{" class=destacada" if modelo == elegido else ""}><td>{e(NOMBRES.get(modelo, modelo))}{marca}</td>'
                     f'<td><span class="tipo {clase}">{tipo}</span></td><td class="barra-celda">{barra(v[modelo])}</td>'
                     f'<td class="barra-celda">{barra(t[modelo], gris=True)}</td></tr>')
    return ('<table><thead><tr><th>Candidato</th><th>Tipo</th><th>Acierto en validación</th><th>Acierto en la prueba</th>'
            f'</tr></thead><tbody>{"".join(filas)}</tbody></table>'
            '<p class="nota">Acierto = 100 − error medio en %. Las barras empiezan en el 60 % para que se vean las diferencias.</p>')


# ---------------------------------------------------------------------------------------------------------------------
# Documento
# ---------------------------------------------------------------------------------------------------------------------

def _portada(d: dict) -> str:
    dem, pre, capas = d["dem"], d["pre"], d["capas"]
    h1 = pre["h1"]
    return f"""
<section class="portada">
  <div class="antetitulo">Proyecto 3 · Datos del CPD · {e(fecha(pd.Timestamp(d["hoy"])))}</div>
  <h1><span class="b">Bronze</span>, <span class="s">Silver</span> y <span class="g">Gold</span></h1>
  <p class="sub">Qué es cada capa de datos y qué limpieza hicimos en cada una, explicado con dos modelos: la demanda
    eléctrica por comunidad a 1 año y el precio de la luz de mañana.</p>
  <div class="respuesta">
    <span class="q">¿El precio de la luz de mañana es ML?</span>
    <span class="si">Sí.</span> Es una <b>regresión Ridge</b> de scikit-learn: un modelo de aprendizaje automático que aprende de
    {pre["resultado"]["datos"]["variables"]} variables (el precio de los últimos días, el gas, el tiempo, la mezcla de generación y el
    calendario) y se vuelve a entrenar cada trimestre. En la prueba (el último año, que no vio al entrenar) acierta un
    <b>{pct(h1["acierto_test"])}</b>; repetir el precio de hoy acierta un {pct(h1["regla_test"])}.<br>
    La demanda por comunidad, en cambio, <b>no acabó siendo ML</b>: compitieron un modelo de ML (Ridge), uno estadístico (ETS)
    y reglas sencillas, y en la validación ganó el <b>ETS</b>, que es estadístico.
  </div>
  <div class="fichas">
    <div class="ficha"><div class="grande">{num(sum(capas.values()))}</div>
      <div class="texto">tablas en el almacén DuckDB: {num(capas.get("bronze", 0))} Bronze, {num(capas.get("silver", 0))} Silver y
      {num(capas.get("gold", 0))} Gold</div></div>
    <div class="ficha"><div class="grande">{len(dem["registro"])}</div><div class="texto">meses de demanda apartados por
      imposibles, cada uno con su motivo; ninguno inventado</div></div>
    <div class="ficha"><div class="grande">{num(len(pre["precios"]))}</div><div class="texto">días de precio de la luz limpios,
      de {pre["precios"]["fecha"].min().year} a {pre["precios"]["fecha"].max().year}</div></div>
    <div class="ficha"><div class="grande">{pct(h1["acierto_test"])}</div><div class="texto">acierto del precio de mañana en la
      prueba (Ridge)</div></div>
  </div>
  <div class="etiqueta">El camino de un dato</div>
  {figura(camino_de_un_dato(capas), "Cada dato entra por Bronze y solo avanza con código. Si algo sale mal, se borra Silver o Gold y se "
          "vuelve a crear desde Bronze, que nunca se toca a mano.")}
  <div class="indice">
    <div><b>1 · Las tres capas</b>Qué es Bronze, Silver y Gold, y qué limpieza toca en cada una.</div>
    <div><b>2 · Demanda eléctrica</b>De los JSON de Red Eléctrica a la previsión a 12 meses.</div>
    <div><b>3 · Precio de mañana</b>Precio, gas, tiempo y mezcla alineados por días sin mirar al futuro.</div>
    <div><b>4 · Resumen</b>Los dos modelos lado a lado y cinco ideas para contarlo.</div>
  </div>
</section>"""


def _tres_capas(d: dict) -> str:
    capas, dem = d["capas"], d["dem"]
    return f"""
<section>
  <h2><span class="paso">1 ·</span> Tres capas: lo que llegó, lo correcto y lo útil</h2>
  <p>Los datos pasan por tres capas, y cada una tiene su regla: <b>Bronze no se toca</b>, <b>Silver se limpia</b> y
    <b>Gold se prepara para usarlo</b> (regla R-20 del proyecto). Así siempre se puede rehacer todo desde lo que llegó y
    saber de dónde sale cada cifra.</p>
  <div class="tres">
    <div class="caja-capa bronze"><h4>Bronze</h4><div class="lema">Lo que llegó, tal cual</div><ul>
      <li>Ficheros como los da cada fuente: JSON, CSV, Excel, ZIP, PDF.</li>
      <li>Carpeta <code>data/raw</code>.</li>
      <li>No se edita a mano. Cada descarga se apunta en un registro con fecha y tamaño.</li></ul>
      <div class="cuantas">{num(capas.get("bronze", 0))} tablas en el almacén: vistas que leen los ficheros sin copiarlos.</div></div>
    <div class="flecha">→</div>
    <div class="caja-capa silver"><h4>Silver</h4><div class="lema">Lo correcto: limpio y con tipos</div><ul>
      <li>Una tabla por tema, con tipos, unidades y códigos bien escritos.</li>
      <li>Carpeta <code>data/curated/tablas</code>, en CSV y Parquet.</li>
      <li>Se vuelve a crear con código desde Bronze, nunca a mano.</li></ul>
      <div class="cuantas">{num(capas.get("silver", 0))} tablas en el almacén.</div></div>
    <div class="flecha">→</div>
    <div class="caja-capa gold"><h4>Gold</h4><div class="lema">Lo útil: listo para modelos y mapa</div><ul>
      <li>El panel provincia × mes, los resultados de los modelos y el modelo en estrella.</li>
      <li>Lo leen los modelos, el mapa web y los paneles.</li>
      <li>El mapa y los paneles solo leen: nunca limpian ni descargan (R-21).</li></ul>
      <div class="cuantas">{num(capas.get("gold", 0))} tablas en el almacén.</div></div>
  </div>
  <div class="etiqueta">Comparación para entenderlo: una cocina</div>
  <div class="cocina">
    <div class="c"><b>La compra</b>Lo que llega del mercado, con su ticket. No se cambia: si algo viene mal, se ve.</div><div></div>
    <div class="c"><b>Los ingredientes preparados</b>Lavados, cortados y en botes con etiqueta: qué es y en qué unidad.</div><div></div>
    <div class="c"><b>El plato servido</b>Lo que se come: mezclado, en su punto y sin lo que estaba en mal estado.</div>
  </div>
  <h3>Qué limpieza toca en cada capa</h3>
  <table>
    <thead><tr><th style="width:17mm">Capa</th><th>Qué se hace</th><th>Qué no se hace</th><th style="width:42mm">Ejemplo</th></tr></thead>
    <tbody>
      <tr><td>{capa("bronze")}</td><td>Descargar bien: pedir solo lo que falta, reintentar si la API falla y apuntar cada
        descarga (R-17, R-18).</td><td>Cambiar un valor o borrar filas, aunque estén mal.</td>
        <td>Los JSON de Red Eléctrica tal como llegan.</td></tr>
      <tr><td>{capa("silver")}</td><td>Dar formato: tipos, unidades en el nombre (<code>demanda_mwh</code>, R-5), códigos INE con su
        cero (<code>"08"</code>, R-4), hora de Madrid, pasar de horas a días o meses y convertir los «-999» de la NASA en vacíos.</td>
        <td>Decidir qué dato es imposible: eso necesita mirar el contexto. Silver guarda el valor que dio la fuente.</td>
        <td><code>precios_diarios</code>: una fila por día, en €/MWh.</td></tr>
      <tr><td>{capa("gold")}</td><td>Decisiones del análisis: apartar lo imposible y apuntar por qué (R-10), unir tablas,
        alinear fechas y no usar nada del futuro (R-8).</td><td>Inventar un valor que falta (R-1): se deja vacío.</td>
        <td><code>panel_provincia_mes</code>: {dem["panel_provincias"]} provincias × {dem["panel_meses"]} meses.</td></tr>
    </tbody>
  </table>
  <div class="caja"><b>Reglas del proyecto que salen en este documento</b>
    R-1 nunca inventar valores · R-4 códigos INE como texto · R-5 unidades en el nombre de la columna · R-6 separar por fechas ·
    R-8 sin fuga de información (no usar el futuro) · R-9 ausencias explicadas · R-10 atípicos: decidir y registrar · R-17 registro
    de cada descarga · R-18 no descargar dos veces lo mismo · R-20 capas Bronze, Silver y Gold · R-21 el dashboard solo lee.
    Están en <code>docs/metodologia/04_Reglas_de_datos.md</code>.</div>
</section>"""


def _demanda(d: dict) -> str:
    dem = d["dem"]
    reg, ej, res = dem["registro"], dem["ejemplo"], dem["resultado"]
    cuenta = {k: int(reg["motivo"].value_counts().get(k, 0)) for k in MOTIVOS}
    metricas = dem["metricas"]
    err = metricas.set_index(["modelo", "particion"])["mape_pct"]
    aci = metricas.set_index(["modelo", "particion"])["acierto_pct"]
    mejora = (err[("combinacion", "validacion")] - err[(res["modelo"], "validacion")]) / err[("combinacion", "validacion")] * 100
    ori = dem["origenes"]
    imp = dem["imputados"]
    huecos = (f"{', '.join(sorted(imp['ccaa']))}, en {mes(imp['mes'].iloc[0])}" if imp["mes"].nunique() == 1
              else ", ".join(f"{f.ccaa} ({mes(f.mes)})" for f in imp.itertuples()))
    pt, s, g, r = ej["punto"], ej["silver"], ej["gold"], ej["registro"]
    nombre_mes = MESES_LARGOS[r["mes"].month - 1]
    flujo = tabla_flujo({
        "bronze": [de_bronze(d, "api_ree_demanda_ccaa", "Red Eléctrica")],
        "silver": [de_capa(d, "silver", "ccaa_demanda", f"{num(len(dem['silver']))} filas: comunidad × mes"),
                   de_capa(d, "silver", "calidad_demanda_ccaa", f"{len(reg)} meses apartados, con su motivo"),
                   de_capa(d, "silver", "provincias", "52 provincias y su comunidad")],
        "gold": [de_capa(d, "gold", "panel_provincia_mes", f"{num(dem['panel_filas'])} filas × {dem['panel_columnas']} columnas", "entrada"),
                 de_capa(d, "gold", "anual_prevision_demanda", "previsión de 12 meses por comunidad"),
                 de_capa(d, "gold", "anual_metricas_demanda", "acierto de cada candidato"),
                 de_capa(d, "gold", "atipicos_demanda", "los meses apartados, para la web")],
    })
    tiempo = linea_tiempo([
        ("Datos limpios", (dem["desde"], dem["fin_peninsula"] + pd.offsets.MonthEnd(0), GRIS,
                           f"{mes(dem['desde'])} – {mes(dem['fin_peninsula'])}")),
        ("Validación (48 veces)", (ori.validacion[0] + pd.DateOffset(months=1), ori.validacion[-1] + pd.DateOffset(months=12),
                                   "#cfe0f6", f"orígenes de {mes(ori.validacion[0])} a {mes(ori.validacion[-1])}")),
        ("Prueba (1 vez)", (ori.test + pd.DateOffset(months=1), ori.fin + pd.offsets.MonthEnd(0), AZUL,
                            f"{mes(ori.test + pd.DateOffset(months=1))} – {mes(ori.fin)}")),
    ], pd.Timestamp("2015-01-01"), pd.Timestamp(ori.fin.year + 1, 1, 1), "Validación y prueba de la demanda")
    return f"""
<section>
  <h2><span class="paso">2 ·</span> Demanda eléctrica por comunidad a 1 año</h2>
  <p><b>Pregunta del modelo:</b> ¿cuánta electricidad consumirá cada comunidad en los próximos 12 meses? El dato sale de
    Red Eléctrica (REData): una cifra por comunidad y mes, en MWh. Estas son sus tablas en cada capa:</p>
  {flujo}
  <div class="etiqueta">Ejemplo real: Madrid, {nombre_mes} de {r["mes"].year}, capa a capa</div>
  <div class="ejemplo">
    <div class="paso bronze">{capa("bronze")}<pre>{{"value": {pt["value"]},
 "datetime":
  "{e(pt["datetime"])}"}}</pre>
      <div class="pie">Dentro de <code>{e(ej["geo"])}_{r["mes"].year}.json</code>, tal cual lo envió Red Eléctrica.</div></div>
    <div class="flecha">→</div>
    <div class="paso silver">{capa("silver")}<table>
      <tr><td>codigo_ccaa</td><td><code>"{e(s["codigo_ccaa"])}"</code></td></tr><tr><td>ccaa</td><td>{e(s["ccaa"])}</td></tr>
      <tr><td>fecha</td><td>{s["fecha"].date()}</td></tr><tr><td>demanda_mwh</td><td>{num(s["demanda_mwh"], 1)}</td></tr></table>
      <div class="pie">Mismo valor, ya con código, nombre, mes en hora de Madrid y la unidad en el nombre.</div></div>
    <div class="flecha">→</div>
    <div class="paso gold">{capa("gold")}<table>
      <tr><td>provincia</td><td>{e(g["provincia"])}</td></tr><tr><td>mes</td><td>{g["mes"].date()}</td></tr>
      <tr><td>demanda_ccaa_mwh</td><td class="vacio">vacío</td></tr></table>
      <div class="pie">Apartado: es un {num(r["cociente_interanual"] * 100, 1)} % de lo de {nombre_mes} del año anterior
        ({num(ej["anterior"])} MWh). El valor original y el motivo quedan en <code>calidad_demanda_ccaa</code>.</div></div>
  </div>
  <h3>{capa("bronze")} Guardar lo que da Red Eléctrica</h3>
  <ul>
    <li>Se pide cada comunidad y cada año: {dem["comunidades"]} comunidades × {dem["anios"]} años =
      {num(d["cat"][("bronze", "api_ree_demanda_ccaa")].ficheros)} ficheros JSON.</li>
    <li>Un año ya cerrado no se vuelve a pedir: se lee del fichero guardado (R-18). Como Red Eléctrica corrige los datos
      provisionales durante meses, el código espera {ree.MESES_CONSOLIDACION_DEMANDA} meses antes de dar un año por cerrado;
      lo más reciente se vuelve a descargar.</li>
    <li>Cada descarga deja una línea en <code>data/raw/_registro_descargas.csv</code>: qué, de dónde, cuándo y tamaño (R-17).</li>
    <li><b>Limpieza: ninguna.</b> Si Red Eléctrica envía un valor absurdo, en Bronze se queda tal cual, para que se pueda ver.</li>
  </ul>
  <h3>{capa("silver")} De JSON a una tabla con tipos</h3>
  <ol class="pasos">
    <li>Se saca la serie de demanda de cada JSON (Red Eléctrica la anida dentro de <code>included</code>).</li>
    <li>La fecha llega con desfase horario (<code>+02:00</code>): se pasa a hora de Madrid y al primer día del mes.</li>
    <li>Se añade el código INE de la comunidad como texto de dos cifras (<code>"01"</code> es Andalucía, R-4) y su nombre;
      la unidad va en el nombre de la columna, <code>demanda_mwh</code> (R-5).</li>
    <li>Resultado: <code>ccaa_demanda</code>, {num(len(dem["silver"]))} filas de {dem["comunidades"]} comunidades, de
      {mes(dem["desde"])} a {mes(dem["hasta"])}. Las peninsulares llegan hasta {mes(dem["hasta_peninsula"])}: Red Eléctrica
      aún no había publicado más.</li>
  </ol>
  <p>Silver <b>no cambia ningún valor</b>. El control de calidad apunta en <code>calidad_demanda_ccaa</code> cada mes imposible,
    con su valor original y el motivo (R-10). Usa cuatro reglas:</p>
  <table class="junta">
    <thead><tr><th>Regla</th><th>Por qué</th><th class="n">Meses</th></tr></thead>
    <tbody>
      <tr><td>Demanda negativa o cero</td><td>Una comunidad siempre consume electricidad.</td>
        <td class="n">{cuenta["demanda ≤ 0"]}</td></tr>
      <tr><td>Frente al mismo mes del año anterior, menos de 0,6 veces o más de 1,6 veces</td><td>Se compara con el mismo mes
        para no confundir la estacionalidad real (el verano turístico) con un error.</td>
        <td class="n">{cuenta["cociente interanual fuera de [0.6, 1.6]"]}</td></tr>
      <tr><td>Fallo de la fuente: la mitad o más de las comunidades peninsulares (y al menos 3) fallan el mismo mes</td>
        <td>Entonces el mes entero es sospechoso y se aparta en todas.</td>
        <td class="n">{cuenta["fallo de la fuente en el mes"]}</td></tr>
      <tr><td>Mes en curso</td><td>Red Eléctrica lo da con los días que lleva: no se puede comparar con un mes completo.</td>
        <td class="n">{cuenta["mes en curso (incompleto)"]}</td></tr>
      <tr class="total"><td colspan="2">Total apartado</td><td class="n">{len(reg)}</td></tr>
    </tbody>
  </table>
  {figura(grafico_madrid(dem), "<b>Por qué hace falta.</b> Demanda de Madrid por mes, en GWh (1 GWh = 1.000 MWh). En julio y "
          "agosto de 2026, Red Eléctrica aún no había publicado la electricidad que entra desde otras comunidades, así que la "
          "cifra era solo lo que se genera en Madrid. Los puntos rojos no entran al modelo. El confinamiento de 2020 (bajadas a "
          "0,7-0,9 veces) no se aparta: es un caso real, no un error.")}
  {figura(mapa_calor(dem), "<b>Todos los meses apartados.</b> Cada casilla es una comunidad y un mes. En julio y agosto de 2026 "
          "fallaron casi todas las peninsulares a la vez; en octubre de 2025, solo tres. Las casillas en blanco aún no se habían "
          "publicado cuando se construyó el almacén.")}
  <h3>{capa("gold")} El panel y la serie que entra al modelo</h3>
  <ol class="pasos">
    <li><code>panel_provincia_mes</code> pone todo junto: una fila por provincia y mes, {dem["panel_provincias"]} ×
      {dem["panel_meses"]} = {num(dem["panel_filas"])} filas y {dem["panel_columnas"]} columnas (clima, agua, energía, población,
      paro…). La demanda es de la comunidad y se repite en cada una de sus provincias.</li>
    <li>Los {len(reg)} meses apartados quedan <b>vacíos</b>, nunca inventados (R-1): {num(dem["panel_con_demanda"])} de las
      {num(dem["panel_filas"])} filas tienen demanda.</li>
    <li>Antes de entrenar, el modelo toma <b>una fila por comunidad y mes</b>, para no contar la misma cifra varias veces.</li>
    <li>Corta el final que no vale: las {dem["n_fin_peninsula"]} comunidades peninsulares terminan en {mes(dem["fin_peninsula"])}.</li>
    <li>Un hueco en medio de la serie ({huecos}) se rellena con el mismo mes del año anterior y se marca como
      <code>imputado</code> (R-9). Solo sirve como dato de entrada: nunca se usa para medir el acierto.</li>
    <li>Las variables solo miran meses anteriores al que se prevé (R-8): demanda de meses anteriores, medias, tendencia, mes del
      año y el confinamiento de 2020.</li>
  </ol>
  {figura(tiempo, f"<b>Cómo se comprueba sin hacer trampa (R-6).</b> En cada uno de los 48 orígenes de validación, cada candidato "
          f"entrena solo con los meses anteriores y prevé los 12 siguientes. La prueba usa un único origen ({mes(ori.test)}) y se mira "
          f"una sola vez.")}
  {tabla_candidatos(metricas, res["modelo"], "acierto_pct")}
  <div class="caja"><b>¿Por qué ganó el ETS y no la combinación?</b> La regla del proyecto usa la media de los 3 mejores salvo que
    uno solo tenga más de un 5 % menos de error en validación. ETS: {num(err[(res["modelo"], "validacion")], 2)} % de error;
    combinación: {num(err[("combinacion", "validacion")], 2)} %, es decir, un {num(mejora, 1)} % menos para el ETS. En la prueba,
    que se mira una sola vez, la combinación habría acertado algo más ({pct(aci[("combinacion", "test")])} frente a
    {pct(aci[(res["modelo"], "test")])}); se publica tal cual, sin cambiar la elección.</div>
</section>"""


def _precio(d: dict) -> str:
    pre = d["pre"]
    h1, ej, clima = pre["h1"], pre["ejemplo"], pre["clima"]
    periodos = {k: [pd.Timestamp(x) for x in v] for k, v in pre["resultado"]["periodos"].items()}
    primero, ultimo = pre["precios"]["fecha"].min(), pd.Timestamp(pre["resultado"]["datos"]["hasta"])
    gana = [h["dias"] for h in pre["resultado"]["horizontes"] if h["contraste"] and h["contraste"]["significativo"]]
    flujo = tabla_flujo({
        "bronze": [de_bronze(d, "api_ree_precios", "Red Eléctrica, precios"),
                   de_bronze(d, "api_mibgas_mibgas_data", "MIBGAS, gas"),
                   de_bronze(d, "api_nasa_power_diario", "NASA POWER, tiempo"),
                   de_bronze(d, "api_ree_generacion_ccaa", "Red Eléctrica, generación"),
                   de_bronze(d, "api_ine_tabla", "INE, población"),
                   de_bronze(d, "api_ine_padron_municipios_29005", "INE, padrón")],
        "silver": [de_capa(d, "silver", "precios_diarios", f"{num(len(pre['precios']))} días"),
                   de_capa(d, "silver", "gas_diario", f"{num(pre['gas']['n'])} días"),
                   de_capa(d, "silver", "clima_diario", f"{num(clima['n'])} filas: {clima['prov']} capitales × días"),
                   de_capa(d, "silver", "generacion_nacional_detalle", "generación de España por mes y tecnología"),
                   de_capa(d, "silver", "ccaa_generacion_tecnologia", "generación por comunidad y tecnología"),
                   de_capa(d, "silver", "poblacion", "habitantes por provincia y año"),
                   de_capa(d, "silver", "provincias", "52 provincias y su comunidad")],
        "gold": [de_capa(d, "gold", "previsiones_precio_luz", "previsión de cada día y candidato"),
                 de_capa(d, "gold", "metricas_precio_luz", "acierto por plazo y candidato"),
                 de_capa(d, "gold", "ahorro_precio_luz", "ahorro de mover consumo a días baratos"),
                 de_capa(d, "gold", "precio_luz", "resumen para la web (JSON)")],
    })
    tiempo = linea_tiempo([
        ("Datos limpios", (primero, ultimo, GRIS, f"{corta(primero)} – {corta(ultimo)}")),
        ("Validación", (periodos["validacion"][0], periodos["validacion"][1], "#cfe0f6",
                        f"{corta(periodos['validacion'][0])} – {corta(periodos['validacion'][1])}")),
        ("Prueba (último año)", (periodos["test"][0], periodos["test"][1], AZUL,
                                 f"{corta(periodos['test'][0])} – {corta(periodos['test'][1])}")),
    ], pd.Timestamp(primero.year, 1, 1), pd.Timestamp(ultimo.year + 1, 1, 1), "Validación y prueba del precio")
    minutos = int(24 * 60 / len(ej["valores"]))
    return f"""
<section>
  <h2><span class="paso">3 ·</span> Precio de la luz de mañana</h2>
  <p><b>Pregunta del modelo:</b> ¿cuánto costará mañana la electricidad en el mercado mayorista (precio <i>spot</i>, en €/MWh)?
    El modelo es el mismo de mañana a un año; aquí se mira el de 1 día. Sus datos vienen de cuatro organismos: Red Eléctrica,
    MIBGAS, la NASA y el INE.</p>
  {flujo}
  <p class="nota">Este modelo no usa el panel mensual: trabaja por días. Lee las tablas Silver, prepara sus series al entrenar
    y deja en Gold sus resultados.</p>
  <h3>{capa("bronze")} Cuatro organismos, tal como llegan</h3>
  <ul>
    <li><b>Red Eléctrica, precios:</b> la API solo da el precio por horas o por cuartos de hora, así que se pide mes a mes: un
      JSON por mes.</li>
    <li><b>MIBGAS, gas:</b> un Excel por año con el índice diario del gas en España. DuckDB no lee Excel sin extensiones: en el
      almacén aparece como fichero, para abrirlo a mano.</li>
    <li><b>NASA POWER, tiempo:</b> un JSON por provincia y bloque de años, con viento, sol, temperatura y lluvia de cada capital.</li>
    <li><b>Red Eléctrica, generación</b> por comunidad y tecnología, e <b>INE</b>, población (tablas del INE y padrón municipal),
      que sirve para pesar el tiempo de cada provincia.</li>
    <li>Igual que en la demanda: un periodo cerrado no se vuelve a pedir y cada descarga queda en el registro.
      <b>Limpieza: ninguna.</b></li>
  </ul>
  <h3>{capa("silver")} De horas a días, de Excel a tabla</h3>
  {figura(grafico_cuartos(pre), f"<b>Ejemplo real: {fecha(ej['dia'])}.</b> Las barras son los {len(ej['valores'])} precios del día "
          f"tal como llegan en <code>{e(ej['fichero'].name)}</code> (Bronze), uno cada {minutos} minutos. Silver guarda una sola "
          f"cifra por día, su media: {num(ej['media'], 2)} €/MWh en <code>precios_diarios</code>.")}
  <table>
    <thead><tr><th style="width:46mm">Tabla Silver</th><th style="width:40mm">Qué tiene</th><th>Qué se hizo</th></tr></thead>
    <tbody>
      <tr><td><code>precios_diarios</code></td><td>{num(len(pre["precios"]))} días, del {corta(primero)} al
        {corta(pre["precios"]["fecha"].max())}</td><td>Hora de Madrid y media de todos los valores del día. Dos precios: el
        <i>spot</i>, que usa el modelo, y el PVPC ({num(pre["pvpc"])} días con dato).</td></tr>
      <tr><td><code>gas_diario</code></td><td>{num(pre["gas"]["n"])} días, del {corta(pre["gas"]["desde"])} al
        {corta(pre["gas"]["hasta"])}</td><td>Del Excel se lee la hoja de índices y solo la zona ES. Fechas y números se convierten;
        lo que no se puede leer se quita. Un día repetido en dos ficheros queda una sola vez.</td></tr>
      <tr><td><code>clima_diario</code></td><td>{num(clima["n"])} filas: {clima["prov"]} capitales × días</td><td>La NASA marca con
        «-999» lo que no tiene: pasa a vacío. El viento pasa de m/s a km/h. Solo hasta ayer, porque la NASA publica con retraso.
        Vacíos en temperatura y viento: {num(clima["vacios_t"])} y {num(clima["vacios_v"])}.</td></tr>
      <tr><td><code>ccaa_generacion_tecnologia</code></td><td>generación mensual por comunidad</td><td>Las tecnologías se agrupan en
        solar, eólica, hidráulica, otras renovables y no renovable.</td></tr>
      <tr><td><code>generacion_nacional_detalle</code></td><td>generación mensual de España</td><td>Suma de todas las comunidades por
        tecnología (eólica, solar, hidráulica, nuclear, ciclo combinado, carbón) y total.</td></tr>
    </tbody>
  </table>
  {figura(grafico_historico(pre), f"<b>Ningún precio se recorta.</b> Precio diario desde {primero.year} (la línea es la media de cada "
          f"semana). El máximo diario, {num(pre['maximo']['precio_spot_eur_mwh'], 2)} €/MWh el {fecha(pre['maximo']['fecha'])}, y el "
          f"mínimo, {num(pre['minimo']['precio_spot_eur_mwh'], 2)} €/MWh el {fecha(pre['minimo']['fecha'])}, son precios de mercado, "
          f"no errores: se quedan (R-10, distinguir un error de un caso real).")}
  <h3>{capa("gold")} Alinear todo por días sin mirar al futuro</h3>
  {figura(que_sabe_hoy(), "<b>La regla de oro (R-8):</b> para prever mañana, el modelo solo puede usar lo que se sabe hoy. Cada "
          "fila es una fuente y la barra marca hasta dónde la conoce. La única excepción es el tiempo de mañana, explicada abajo.")}
  <ol class="pasos">
    <li><b>Calendario sin huecos:</b> una fila por día desde el {corta(primero)}.</li>
    <li><b>Gas:</b> se pega a los días del precio; un día sin índice toma el último conocido. Y se usa el de <b>ayer</b>, porque el
      de hoy no se sabe a tiempo.</li>
    <li><b>Tiempo:</b> una sola serie para la península, media de sus {pre["peninsulares"]} capitales (sin Baleares, Canarias, Ceuta
      ni Melilla, que tienen otro sistema eléctrico). El viento pesa según la eólica de cada comunidad, el sol según la solar, y la
      temperatura y la lluvia según los habitantes. Los pesos salen de datos anteriores a 2020, para no mirar la validación.</li>
    <li><b>Mezcla de generación</b> (parte solar, eólica e hidráulica de los últimos 12 meses): se retrasa 2 meses, lo que tarda
      en publicarse.</li>
    <li>Un día con algún dato vacío <b>no se usa</b> ni para entrenar ni para medir el acierto.</li>
    <li>Con todo eso se crean <b>{pre["resultado"]["datos"]["variables"]} variables por día</b>. El modelo aprende cuánto se separará
      mañana el precio de la media de los últimos 7 días.</li>
  </ol>
  <div class="aviso"><b>Lo que hay que decir en la presentación: el tiempo de mañana</b> Hasta 7 días hay previsión
    meteorológica, pero el proyecto no guarda previsiones pasadas, así que para entrenar y probar se usa el tiempo que hizo de
    verdad. Es una ventaja, y por eso se publica también el acierto sin ese dato ({pct(h1["sin_tiempo_test"])}) y con un error
    metido a propósito ({pct(h1["con_error_test"])}). Incluso sin el tiempo de mañana, el modelo supera a repetir el precio de hoy
    ({pct(h1["regla_test"])}).</div>
  {figura(tiempo, f"<b>Cómo se comprueba.</b> En la validación se vuelve a entrenar cada trimestre solo con el pasado (para mañana, "
          f"con los últimos {pre['ventana_anios']} años) y se prevé el trimestre siguiente. El candidato se elige con la validación; "
          f"la prueba, el último año, se mira una sola vez.")}
  {tabla_candidatos(pre["metricas"], h1["modelo"], "acierto_pct")}
  <p class="nota">La ventaja de Ridge sobre la mejor regla en validación es significativa: prueba de Diebold-Mariano con
    p &lt; 0,001 y un {num(h1["contraste"]["mejora_pct"], 1)} % menos de error.</p>
  {figura(real_frente_a_prevision(pre), f"<b>Lo que predijo frente a lo que pasó.</b> Últimos días de la prueba: en negro, el precio "
          f"real; en azul, el que el modelo dio el día antes. Error medio en la prueba: {num(h1['error_test'], 1)} €/MWh.")}
  {figura(grafico_horizontes(pre), f"<b>Hasta dónde llega.</b> Acierto en la prueba según los días de antelación. Hasta "
          f"{max(gana) if gana else 0} días el ML gana con significación; a más plazo ya no, y la web usa la regla.")}
</section>"""


def _resumen(d: dict) -> str:
    dem, pre = d["dem"], d["pre"]
    h1, res = pre["h1"], dem["resultado"]
    return f"""
<section class="seguida">
  <h2><span class="paso">4 ·</span> Resumen: los dos modelos lado a lado</h2>
  <table>
    <thead><tr><th style="width:18mm">Capa</th><th>Demanda eléctrica por comunidad</th><th>Precio de la luz de mañana</th></tr></thead>
    <tbody>
      <tr><td>{capa("bronze")}</td><td>{num(d["cat"][("bronze", "api_ree_demanda_ccaa")].ficheros)} JSON de Red Eléctrica, uno por
        comunidad y año. Sin tocar.</td><td>JSON de precios (uno por mes), Excel del gas (uno por año), JSON de la NASA, generación
        y población. Sin tocar.</td></tr>
      <tr><td>{capa("silver")}</td><td>Hora de Madrid, mes, código INE <code>"01"</code>, <code>demanda_mwh</code>. Registro de
        {len(dem["registro"])} meses imposibles con su motivo.</td><td>Horas → media del día; hoja y zona del Excel; «-999» → vacío;
        m/s → km/h; tecnologías agrupadas.</td></tr>
      <tr><td>{capa("gold")}</td><td>Panel de {num(dem["panel_filas"])} filas con los meses imposibles vacíos; una fila por
        comunidad; final cortado; {len(dem["imputados"])} huecos rellenos y marcados; variables solo del pasado.</td>
        <td>Calendario diario; gas de ayer; tiempo peninsular ponderado; mezcla con 2 meses de retraso; días incompletos fuera;
        {pre["resultado"]["datos"]["variables"]} variables.</td></tr>
      <tr><td><b>Modelo</b></td><td>ETS (estadístico): {pct(res["acierto_validacion"])} en validación y
        {pct(res["acierto_test"])} en la prueba.</td><td><b>Ridge (ML)</b>: {pct(h1["acierto_validacion"])} en validación y
        {pct(h1["acierto_test"])} en la prueba, frente al {pct(h1["regla_test"])} de repetir el precio de hoy.</td></tr>
    </tbody>
  </table>
  <h3>Cinco ideas para contarlo en clase</h3>
  <ol class="ideas">
    <li><b>Bronze no se toca.</b> Si la fuente se equivoca, el error se queda guardado y se puede enseñar, como la demanda de
      Madrid de julio de 2026.</li>
    <li><b>Silver da formato, no opina.</b> Tipos, unidades, códigos y horas. El valor que dio la fuente se conserva.</li>
    <li><b>Gold decide y lo apunta.</b> {len(dem["registro"])} meses de demanda apartados, cada uno con su motivo; ninguno
      inventado.</li>
    <li><b>Nada del futuro.</b> Gas de ayer, mezcla con 2 meses de retraso, pesos de antes de 2020 y validación por fechas.</li>
    <li><b>El precio de mañana es ML</b> (Ridge, {pct(h1["acierto_test"])}); la demanda la gana un modelo estadístico (ETS,
      {pct(res["acierto_test"])}). Se elige el que mejor valida, sea o no ML.</li>
  </ol>
  <div class="caja"><b>Dónde verlo en el ordenador</b>
    Abre <code>data/almacen/tablas_html/index.html</code>, pestaña «Por modelo»: las tarjetas «Demanda eléctrica por comunidad a
    1 año» y «Precio de la luz, de mañana a 1 año» enlazan cada tabla de este documento con todas sus filas. Este PDF se vuelve
    a crear con <code>.\\.venv\\Scripts\\python.exe docs\\presentacion\\capas-y-limpieza\\generar.py</code>, que lee el almacén
    publicado: cada cifra sale de los datos, no está escrita a mano.</div>
</section>"""


def documento(d: dict) -> str:
    cuerpo = _portada(d) + _tres_capas(d) + _demanda(d) + _precio(d) + _resumen(d)
    return (f'<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Bronze, Silver y Gold: qué limpiamos en cada '
            f'capa</title><style>{ESTILO}</style></head><body>{cuerpo}</body></html>')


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
    for ruta in (SALIDA_HTML, SALIDA_PDF):
        print(f"{ruta.relative_to(RAIZ)}  {ruta.stat().st_size / 1e3:.0f} kB")


if __name__ == "__main__":
    main()
