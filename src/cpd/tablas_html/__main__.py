"""Línea de comandos: python -m cpd.tablas_html."""
from __future__ import annotations

import argparse
import webbrowser
from pathlib import Path

from cpd.tablas_html import SALIDA, generar


def main() -> None:
    parser = argparse.ArgumentParser(description="Todas las tablas (Bronze, Silver y Gold) en páginas .html.")
    parser.add_argument("--almacen", type=Path, help="almacén DuckDB (por defecto, el de la publicación activa)")
    parser.add_argument("--salida", type=Path, default=SALIDA)
    parser.add_argument("--solo", help="trozos de nombre separados por comas: rehace solo esas tablas")
    parser.add_argument("--abrir", action="store_true", help="abrir la portada en el navegador al terminar")
    args = parser.parse_args()
    if args.almacen is None:
        from cpd.publicar import ruta_almacen_publicado
        args.almacen = ruta_almacen_publicado()
    indice = generar(args.almacen, args.salida, solo=args.solo.split(",") if args.solo else None,
                     avisar=lambda texto: print(texto, flush=True))
    print(f"Portada: {indice}")
    if args.abrir:
        webbrowser.open(indice.as_uri())


if __name__ == "__main__":
    main()
