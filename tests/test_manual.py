"""Comprueba que los enlaces, anclas e imágenes de la carpeta Manual existen."""
import re
from pathlib import Path
from urllib.parse import unquote

import pytest

MANUAL = Path(__file__).resolve().parents[1] / "Manual"
DOCUMENTOS = sorted(MANUAL.glob("*.md"))


def _sin_codigo(texto: str) -> str:
    """Quita los bloques de código, donde un «#» es un comentario y no un título."""
    return re.sub(r"^```.*?^```", "", texto, flags=re.M | re.S)


def _anclas(texto: str) -> set[str]:
    """Anclas que GitHub crea para los títulos de un documento."""
    titulos = re.findall(r"^#{1,6} +(.+?) *$", _sin_codigo(texto), flags=re.M)
    return {re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-") for t in titulos}


@pytest.mark.parametrize("documento", DOCUMENTOS, ids=lambda d: d.name)
def test_enlaces_del_manual(documento):
    texto = _sin_codigo(documento.read_text(encoding="utf-8"))
    rotos = []
    for destino in re.findall(r"\]\(([^)\s]+)\)", texto):
        if re.match(r"(https?|mailto):", destino):
            continue
        ruta, _, ancla = unquote(destino).partition("#")
        fichero = (documento.parent / ruta).resolve() if ruta else documento
        if not fichero.exists():
            rotos.append(destino)
        elif ancla and fichero.suffix == ".md" and ancla not in _anclas(fichero.read_text(encoding="utf-8")):
            rotos.append(destino)
    assert rotos == []


def test_no_sobran_imagenes():
    """Toda captura y todo diagrama se usa en algún documento."""
    textos = "".join(d.read_text(encoding="utf-8") for d in DOCUMENTOS)
    sueltas = [
        p.name for carpeta in ("capturas", "diagramas") for p in (MANUAL / carpeta).iterdir()
        if f"{carpeta}/{p.name}" not in textos
    ]
    assert sueltas == []
