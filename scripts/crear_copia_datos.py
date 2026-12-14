"""Crea la copia de los datos que se publica en GitHub Releases (regla R-14: los datos grandes van fuera de git).

Uso, desde la raíz del repositorio:

    .\\.venv\\Scripts\\python.exe scripts\\crear_copia_datos.py <carpeta de salida>

Escribe `P3_datos_<fecha>.zip` (con rutas desde la raíz del repositorio) y `manifiesto_datos_<fecha>.csv` (ruta, bytes
y SHA-256 de cada fichero), y enseña la huella del ZIP. Solo lee `data/`: no cambia ni borra nada.

No todo se puede volver a publicar. Los ficheros de `EXCLUIDOS` se quedan fuera por las condiciones de su fuente
(`docs/entrega/informe_origen_datos.md`, §1.4) y cada persona los descarga de su origen con `cpd.publicar --actualizar`.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import re
import sys
import zipfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
CARPETAS = ("data/raw", "data/clean", "data/curated")

# Prefijo de la ruta → motivo por el que no se publica.
EXCLUIDOS: dict[str, str] = {
    "data/raw/api/peeringdb/": "PeeringDB no permite redistribuir sus registros, que además llevan correos y teléfonos",
    "data/curated/tablas/cpd_europa.": "PeeringDB no permite redistribuir sus registros",
    "data/raw/api/emsc": "EMSC pide permiso por escrito para redistribuir una parte sustancial de su catálogo",
    "data/curated/tablas/terremotos.": "EMSC pide permiso por escrito para redistribuir una parte sustancial de su catálogo",
    "data/raw/api/ree/": "Red Eléctrica pide autorización por escrito para copiar sus contenidos",
    "data/raw/ree/": "Red Eléctrica pide autorización por escrito para copiar sus contenidos",
    "data/raw/energia/ree/": "Red Eléctrica pide autorización por escrito para copiar sus contenidos",
}
YA_EN_GIT = (".gitkeep", "_registro_descargas.csv")
TEXTO = (".csv", ".json", ".geojson", ".txt", ".md")
CORREO = re.compile(rb"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[A-Za-z]{2,}")

LEEME = """Copia de los datos del Proyecto 3 (viabilidad de un CPD en España) · {fecha}

Se descomprime en la raíz del repositorio https://github.com/MarcMunta/Proyecto-3
Los pasos están en Manual/1_Manual_de_instalacion_y_despliegue.md, parte 4.

Datos de terceros, reutilizados citando a su autor:
- INE (www.ine.es), CC BY 4.0
- Origen de los datos: SEPE, CC BY 4.0
- MITECO (embalses y masas de agua)
- Dirección General del Catastro (estadísticas por municipio)
- Ministerio de Transportes y Movilidad Sostenible, Estadística de Precios de Suelo
- Fuente de los datos: Agencia Estatal Boletín Oficial del Estado (norma NCSE-02), https://www.boe.es
- Source: European Environment Agency (EEA), Natura 2000, CC BY 4.0
- NASA POWER (MERRA-2), CC BY 4.0
- Open-Meteo, CC BY 4.0 (la API gratuita, solo para uso no comercial)
- Source: WRI Aqueduct 4.0, CC BY 4.0
- © EuroGeographics para los límites administrativos (Eurostat GISCO, LAU 2024)
- © colaboradores de OpenStreetMap: las subestaciones están bajo la licencia ODbL 1.0, https://www.openstreetmap.org/copyright
- MIBGAS (ficheros originales, sin cambios)
- Fuente: Red Eléctrica de España (REE): tablas derivadas y capacidad de acceso de demanda. Uso informativo y académico
- EMSC-CSEM SeismicPortal, CC BY 4.0, y PeeringDB: solo recuentos por provincia o municipio y salidas de modelos

Lo que no va en la copia, y por qué:
{excluidos}

Se descarga de cada fuente con: .\\.venv\\Scripts\\python.exe -m cpd.publicar --actualizar --permitir-demanda-incompleta
"""


def motivo_exclusion(ruta: str) -> str | None:
    """Motivo por el que no se publica un fichero (ruta con barras normales desde la raíz), o None si se publica."""
    return next((motivo for prefijo, motivo in EXCLUIDOS.items() if ruta.startswith(prefijo)), None)


def ficheros_publicables(raiz: Path) -> list[str]:
    """Rutas (con barras normales, ordenadas) de los ficheros de datos que sí se pueden publicar."""
    rutas = (p.relative_to(raiz).as_posix() for carpeta in CARPETAS for p in (raiz / carpeta).rglob("*")
             if p.is_file() and p.name not in YA_EN_GIT)
    return sorted(r for r in rutas if motivo_exclusion(r) is None)


def datos_personales(ruta: Path, contenido: bytes) -> str | None:
    """Primer correo (en ficheros de texto) o ruta de la carpeta personal (en cualquiera), o None si no hay."""
    nombre = ruta.name.lower()
    if nombre.endswith(".gz"):
        contenido, nombre = gzip.decompress(contenido), nombre[:-3]
    casa = str(Path.home())
    for forma in (casa, casa.replace("\\", "/"), casa.replace("\\", "\\\\")):
        if forma.encode() in contenido:
            return "la carpeta personal"
    correo = CORREO.search(contenido) if nombre.endswith(TEXTO) else None
    return f"el correo {correo.group().decode()}" if correo else None


def crear(salida: Path, raiz: Path = RAIZ, fecha: dt.date | None = None) -> tuple[Path, Path]:
    """Escribe el ZIP y su manifiesto. Se para, sin dejar el ZIP, si encuentra datos personales."""
    dia = (fecha or dt.date.today()).isoformat()
    salida.mkdir(parents=True, exist_ok=True)
    ruta_zip, ruta_manifiesto = salida / f"P3_datos_{dia}.zip", salida / f"manifiesto_datos_{dia}.csv"
    motivos = "\n".join(f"- {prefijo}* : {motivo}" for prefijo, motivo in EXCLUIDOS.items())
    filas, problemas = [], []
    with zipfile.ZipFile(ruta_zip, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as copia:
        copia.writestr("data/curated/LEEME_COPIA_DATOS.txt", LEEME.format(fecha=dia, excluidos=motivos))
        for nombre in ficheros_publicables(raiz):
            contenido = (raiz / nombre).read_bytes()
            if hallazgo := datos_personales(raiz / nombre, contenido):
                problemas.append(f"{nombre}: contiene {hallazgo}")
                continue
            copia.writestr(nombre, contenido)
            filas.append((nombre, len(contenido), hashlib.sha256(contenido).hexdigest()))
    if problemas:
        ruta_zip.unlink()
        raise ValueError("Hay datos personales y no se crea la copia:\n  " + "\n  ".join(problemas))
    with ruta_manifiesto.open("w", encoding="utf-8", newline="") as f:
        csv.writer(f).writerows([("ruta", "bytes", "sha256"), *filas])
    print(f"{len(filas)} ficheros, {sum(f[1] for f in filas) / 1e6:.0f} MB sin comprimir")
    return ruta_zip, ruta_manifiesto


def main() -> int:
    parser = argparse.ArgumentParser(description="Crea la copia de datos para GitHub Releases")
    parser.add_argument("salida", type=Path, help="carpeta donde se escriben el ZIP y el manifiesto")
    try:
        ruta_zip, _ = crear(parser.parse_args().salida)
    except ValueError as error:
        print(error, file=sys.stderr)
        return 1
    with ruta_zip.open("rb") as f:
        huella = hashlib.file_digest(f, "sha256").hexdigest()
    print(f"{ruta_zip} · {ruta_zip.stat().st_size / 1e6:.0f} MB\nSHA-256: {huella}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
