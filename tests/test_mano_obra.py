"""Tests de la mano de obra por provincia (SEPE por sector y Censo de estudios), con ficheros sintéticos."""

import pandas as pd
import pytest

from cpd.fuentes import mano_obra

CABECERA_SEPE = (
    "Código mes ;mes;Código de CA;Comunidad Autónoma;Codigo Provincia;Provincia;Codigo Municipio; Municipio;"
    "total Paro Registrado;Paro hombre edad < 25;Paro hombre edad 25 -45 ;Paro hombre edad >=45;Paro mujer edad < 25;"
    "Paro mujer edad 25 -45 ;Paro mujer edad >=45;Paro Agricultura;Paro Industria;Paro Construcción;Paro Servicios;"
    "Paro Sin empleo Anterior"
)


def _sepe(ruta, anio, filas):
    """CSV del SEPE en latin-1 con su línea de título; filas = (mes, provincia, industria, construccion, servicios)."""
    lineas = [";;;;PARO REGISTRADO POR MUNICIPIOS;;;;", CABECERA_SEPE]
    for mes, prov, ind, cons, serv in filas:
        lineas.append(f"{anio}{mes:02d};Mes;1;CA;{int(prov)};P;{prov}001;M;0;0;0;0;0;0;0;0;{ind};{cons};{serv};0")
    ruta.write_bytes("\n".join(lineas).encode("latin-1"))


def test_paro_por_sector_media_de_los_ultimos_12_meses_y_menos_de_5(tmp_path):
    filas_2025 = [(m, "08", 10, 20, 100) for m in range(1, 13)]
    filas_2026 = [(1, "08", "<5", 40, 200), (2, "08", 10, 40, 200)]
    _sepe(tmp_path / "Paro_por_municipios_2025_csv.csv", 2025, filas_2025)
    _sepe(tmp_path / "Paro_por_municipios_2026_csv.csv", 2026, filas_2026)
    tabla = mano_obra.paro_por_sector(tmp_path).set_index("codigo_provincia")
    fila = tabla.loc["08"]
    # Últimos 12 meses: mar-2025 a feb-2026 → 10 meses de 2025 y 2 de 2026 («<5» cuenta como 0).
    assert fila["paro_industria"] == pytest.approx(round((10 * 10 + 0 + 10) / 12))
    assert fila["paro_construccion"] == pytest.approx(round((20 * 10 + 40 * 2) / 12))
    assert (fila["paro_desde"], fila["paro_hasta"]) == ("2025-03", "2026-02")


def test_estudios_superiores_solo_15_o_mas_y_ultimo_anio(tmp_path):
    grande = tmp_path / "grande.csv"
    pd.DataFrame([
        ["08019 Barcelona", "Total", "15 y más años", "Total", "2024", "1.000"],
        ["08019 Barcelona", "Total", "15 y más años", "Educación superior", "2024", "400"],
        ["08019 Barcelona", "Total", "De 30 a 34 años", "Educación superior", "2024", "999"],  # tramo: no cuenta
        ["08019 Barcelona", "Hombres", "15 y más años", "Educación superior", "2024", "999"],  # por sexo: no cuenta
        ["08019 Barcelona", "Total", "15 y más años", "Total", "2023", "5"],                   # año anterior
    ], columns=["Municipios de 500 habitantes o más", "Sexo", "Edad", "Nivel de estudios", "Periodo", "Total"]).to_csv(
        grande, sep=";", index=False, encoding="utf-8-sig")
    pequeno = tmp_path / "pequeno.csv"
    pd.DataFrame([
        ["08001 Pueblo", "Total", "Total", "2024", "100"],
        ["08001 Pueblo", "Total", "Educación superior", "2024", "20"],
    ], columns=["Municipios entre 50 y 500 habitantes", "Sexo", "Nivel de estudios", "Periodo", "Total"]).to_csv(
        pequeno, sep=";", index=False, encoding="utf-8-sig")
    fila = mano_obra.estudios_superiores((grande, pequeno)).set_index("codigo_provincia").loc["08"]
    assert fila["poblacion_15_mas"] == 1100
    assert fila["estudios_superiores_15_mas"] == 420
    assert fila["pct_estudios_superiores_15_mas"] == pytest.approx(38.2)
    assert fila["anio_estudios"] == 2024


def test_sin_ficheros_devuelve_tablas_vacias(tmp_path):
    assert mano_obra.paro_por_sector(tmp_path).empty
    assert mano_obra.estudios_superiores((tmp_path / "no.csv",)).empty
