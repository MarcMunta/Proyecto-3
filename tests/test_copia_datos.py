"""La copia pública de los datos no lleva lo que su fuente no deja redistribuir ni datos personales."""
from __future__ import annotations

import datetime as dt
import runpy
import zipfile
from pathlib import Path

import pytest

COPIA = runpy.run_path(str(Path(__file__).resolve().parents[1] / "scripts" / "crear_copia_datos.py"))


def _raiz(tmp_path: Path, ficheros: dict[str, str]) -> Path:
    for nombre, texto in ficheros.items():
        ruta = tmp_path / "repo" / nombre
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(texto, encoding="utf-8")
    return tmp_path / "repo"


def test_deja_fuera_las_fuentes_con_restricciones(tmp_path):
    raiz = _raiz(tmp_path, {
        "data/raw/api/ine/tabla_1.json": "{}",
        "data/raw/api/ree_capacidad/2026_11_03_GRT_demanda.csv": "nudo;mw",
        "data/raw/api/ree/co2/2025.json": "{}",
        "data/raw/api/emsc_v2/2025.json": "{}",
        "data/raw/api/peeringdb/fac_ES.json": '{"sales_email": "ventas@ejemplo.com"}',
        "data/raw/_registro_descargas.csv": "fuente",
        "data/curated/tablas/cpd_europa.csv": "id",
        "data/curated/tablas/terremotos.csv": "fecha",
        "data/curated/tablas/sismos.csv": "codigo_provincia",
    })
    ruta_zip, manifiesto = COPIA["crear"](tmp_path / "salida", raiz, dt.date(2026, 12, 14))
    with zipfile.ZipFile(ruta_zip) as copia:
        dentro = set(copia.namelist())
    publicables = {"data/raw/api/ine/tabla_1.json", "data/raw/api/ree_capacidad/2026_11_03_GRT_demanda.csv",
                   "data/curated/tablas/sismos.csv"}
    assert dentro == publicables | {"data/curated/LEEME_COPIA_DATOS.txt"}
    assert {linea.split(",")[0] for linea in manifiesto.read_text(encoding="utf-8").splitlines()[1:]} == publicables


def test_se_para_si_hay_un_correo(tmp_path):
    raiz = _raiz(tmp_path, {"data/curated/tablas/nueva.csv": "contacto\npersona@ejemplo.com\n"})
    with pytest.raises(ValueError, match="persona@ejemplo.com"):
        COPIA["crear"](tmp_path / "salida", raiz)
    assert not list((tmp_path / "salida").glob("*.zip"))
