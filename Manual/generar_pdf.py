"""Crea los PDF de los dos manuales a partir de sus ficheros Markdown.

Uso, desde la raíz del proyecto:  .\\.venv\\Scripts\\python.exe Manual\\generar_pdf.py

Convierte solo el Markdown que usan estos manuales (títulos, tablas, listas, citas, código,
imágenes y enlaces) y lo imprime con Chrome o Edge. No necesita internet ni más dependencias.
"""
from __future__ import annotations

import html
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

CARPETA = Path(__file__).resolve().parent
DOCUMENTOS = ("1_Manual_de_instalacion_y_despliegue.md", "2_Manual_de_uso.md")
REPOSITORIO = "https://github.com/MarcMunta/Proyecto-3/blob/main/"
NAVEGADORES = (
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
)
ESTILO = """
@page { size: A4; margin: 18mm 17mm 18mm;
  @bottom-left { content: "Proyecto 3 · CPD"; font: 8pt "Segoe UI", Arial; color: #6b7078; }
  @bottom-right { content: counter(page) " / " counter(pages); font: 8pt "Segoe UI", Arial; color: #6b7078; } }
* { box-sizing: border-box; }
body { margin: 0; font: 10pt/1.5 "Segoe UI", Arial, sans-serif; color: #17181a; }
h1 { font-size: 25pt; line-height: 1.15; margin: 0 0 3mm; }
h2 { font-size: 15.5pt; line-height: 1.25; margin: 9mm 0 2.5mm; padding-top: 2.5mm; border-top: 1px solid #cfcabe; }
h3 { font-size: 11.5pt; margin: 5.5mm 0 1.5mm; }
h2, h3 { break-after: avoid; }
p, ul, ol { margin: 0 0 2.6mm; orphans: 3; widows: 3; }
ul, ol { padding-left: 5.5mm; } li { margin-bottom: 1mm; } li > p { margin-bottom: 1.5mm; }
a { color: #1f5fe0; text-decoration: none; }
code { font: 8.8pt Consolas, monospace; background: #f1efe8; padding: 0 1mm; border-radius: 2px; overflow-wrap: anywhere; }
pre { font: 8.4pt/1.45 Consolas, monospace; background: #f6f4ee; border: 1px solid #dcd8cc; border-radius: 4px;
  padding: 2.2mm 3mm; margin: 0 0 3mm; white-space: pre-wrap; overflow-wrap: anywhere; break-inside: avoid; }
pre code { font: inherit; background: none; padding: 0; }
table { border-collapse: collapse; width: 100%; margin: 0 0 4mm; font-size: 9pt; line-height: 1.4; }
th, td { text-align: left; vertical-align: top; padding: 1.5mm 2.2mm; border-bottom: 1px solid #dcd8cc; }
th { background: #f1efe8; } tr { break-inside: avoid; } thead { display: table-header-group; }
blockquote { margin: 0 0 4mm; padding: 2.5mm 4mm 0.5mm; background: #fdf3e7; border: 1px solid #ebc79b; border-radius: 4px; break-inside: avoid; }
figure { margin: 1mm 0 5mm; break-inside: avoid; text-align: center; }
img { max-width: 100%; max-height: 205mm; border-radius: 4px; }
"""


def ancla(titulo: str) -> str:
    """Identificador que GitHub da a un título."""
    return re.sub(r"[^\w\- ]", "", titulo.lower()).replace(" ", "-")


def enlace(destino: str) -> str:
    """Los enlaces a otros ficheros del repositorio apuntan a GitHub: el PDF se lee suelto."""
    if destino.startswith(("http", "#", "mailto:")):
        return destino
    ruta, _, parte = destino.partition("#")
    relativa = (CARPETA / ruta).resolve().relative_to(CARPETA.parent).as_posix()
    return REPOSITORIO + relativa + (f"#{parte}" if parte else "")


def figura(texto: str, destino: str) -> str:
    """Imagen con su ancho: las capturas altas o estrechas no se estiran a toda la página."""
    ruta = (CARPETA / destino).resolve()
    ancho = "100%"
    if ruta.suffix == ".png":
        px, alto = struct.unpack(">II", ruta.read_bytes()[16:24])
        estrecha = px <= 1000
        if alto > 0.9 * px:
            ancho = "74mm" if estrecha else "112mm"
        elif estrecha:
            ancho = "125mm"
    return f'<figure><img src="{ruta.as_uri()}" alt="{html.escape(texto)}" style="width:{ancho}"></figure>'


def en_linea(texto: str) -> str:
    """Negrita, cursiva, código y enlaces dentro de una línea."""
    codigos: list[str] = []

    def guardar(m: re.Match) -> str:
        codigos.append(f"<code>{html.escape(m[1], quote=False)}</code>")
        return f"\x00{len(codigos) - 1}\x00"

    texto = re.sub(r"`([^`]+)`", guardar, texto)
    texto = re.sub(r"<(https?://[^>]+)>", r"[\1](\1)", texto)
    texto = html.escape(texto, quote=False)
    texto = re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", lambda m: f'<a href="{html.escape(enlace(html.unescape(m[2])))}">{m[1]}</a>', texto)
    texto = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", texto)
    texto = re.sub(r"(?<![\w\\*])\*([^*\s][^*]*?)\*(?!\w)", r"<em>\1</em>", texto)
    texto = texto.replace("\\*", "*")
    return re.sub(r"\x00(\d+)\x00", lambda m: codigos[int(m[1])], texto)


def bloques(lineas: list[str]) -> str:
    """Convierte una lista de líneas Markdown en HTML. Las listas y las citas se resuelven por recursión."""
    salida: list[str] = []
    i = 0
    while i < len(lineas):
        linea = lineas[i]
        if not linea.strip():
            i += 1
        elif linea.startswith("```"):
            fin = next(j for j in range(i + 1, len(lineas)) if lineas[j].startswith("```"))
            salida.append(f"<pre><code>{html.escape(chr(10).join(lineas[i + 1:fin]), quote=False)}</code></pre>")
            i = fin + 1
        elif m := re.match(r"(#{1,6}) +(.+)", linea):
            n = len(m[1])
            salida.append(f'<h{n} id="{ancla(m[2])}">{en_linea(m[2])}</h{n}>')
            i += 1
        elif m := re.fullmatch(r"!\[([^\]]*)\]\(([^)]+)\)", linea.strip()):
            salida.append(figura(m[1], m[2]))
            i += 1
        elif linea.startswith("|"):
            fin = i
            while fin < len(lineas) and lineas[fin].startswith("|"):
                fin += 1
            filas = [[c.strip() for c in re.split(r"(?<!\\)\|", f.strip().strip("|"))] for f in lineas[i:fin]]
            cabeza = "".join(f"<th>{en_linea(c)}</th>" for c in filas[0])
            cuerpo = "".join("<tr>" + "".join(f"<td>{en_linea(c)}</td>" for c in f) + "</tr>" for f in filas[2:])
            salida.append(f"<table><thead><tr>{cabeza}</tr></thead><tbody>{cuerpo}</tbody></table>")
            i = fin
        elif linea.startswith(">"):
            fin = i
            while fin < len(lineas) and lineas[fin].startswith(">"):
                fin += 1
            salida.append(f"<blockquote>{bloques([re.sub(r'^> ?', '', f) for f in lineas[i:fin]])}</blockquote>")
            i = fin
        elif m := re.match(r"(- |\d+\. +)", linea):
            etiqueta = "ul" if linea.startswith("-") else "ol"
            marca = r"- " if etiqueta == "ul" else r"\d+\. +"
            puntos: list[list[str]] = []
            while i < len(lineas):
                if m := re.match(marca, lineas[i]):
                    puntos.append([lineas[i][m.end():]])
                elif not lineas[i].strip() or lineas[i].startswith("  "):
                    puntos[-1].append(re.sub(r"^ {1,3}", "", lineas[i]))
                else:
                    break
                i += 1
            contenido = "".join(f"<li>{bloques(p) if any(x.strip() for x in p[1:]) else en_linea(p[0])}</li>" for p in puntos)
            salida.append(f"<{etiqueta}>{contenido}</{etiqueta}>")
        else:
            fin = i
            while fin < len(lineas) and lineas[fin].strip() and not re.match(r"(```|#|\||>|- |\d+\. |!\[)", lineas[fin]):
                fin += 1
            fin = max(fin, i + 1)
            salida.append(f"<p>{en_linea(' '.join(f.strip() for f in lineas[i:fin]))}</p>")
            i = fin
    return "\n".join(salida)


def pagina(documento: Path) -> str:
    """HTML completo de un manual, listo para imprimir."""
    texto = documento.read_text(encoding="utf-8")
    titulo = re.search(r"^# +(.+)", texto, flags=re.M)[1]
    return (f'<!doctype html><html lang="es"><head><meta charset="utf-8"><title>{html.escape(titulo)} · Proyecto 3</title>'
            f"<style>{ESTILO}</style></head><body>{bloques(texto.splitlines())}</body></html>")


def imprimir(navegador: str, documento: Path) -> Path:
    """Imprime un manual en PDF junto a su Markdown y devuelve la ruta."""
    destino = documento.with_suffix(".pdf")
    # El perfil del navegador puede seguir abierto un instante al terminar: se ignora si no se puede borrar.
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as carpeta:
        origen = Path(carpeta) / "manual.html"
        salida = Path(carpeta) / "manual.pdf"
        origen.write_text(pagina(documento), encoding="utf-8")
        subprocess.run(
            [navegador, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--generate-pdf-document-outline",
             "--allow-file-access-from-files", f"--user-data-dir={Path(carpeta) / 'perfil'}",
             f"--print-to-pdf={salida}", origen.as_uri()],
            check=True, capture_output=True, timeout=180,
        )
        if not salida.exists() or salida.stat().st_size == 0:
            raise RuntimeError(f"El navegador no ha creado el PDF de {documento.name}")
        shutil.copyfile(salida, destino)
    return destino


def main() -> None:
    navegador = next((n for n in NAVEGADORES if Path(n).exists()), None)
    if navegador is None:
        sys.exit("No se encuentra Chrome ni Edge: instala uno para crear los PDF.")
    for nombre in DOCUMENTOS:
        destino = imprimir(navegador, CARPETA / nombre)
        print(f"{destino.relative_to(CARPETA.parent)}  {destino.stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
