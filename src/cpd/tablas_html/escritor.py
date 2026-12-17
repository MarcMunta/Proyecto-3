"""
Escribe las filas de una hoja en trozos que el navegador carga de uno en uno al bajar por la tabla.

Cada trozo es un fichero .js que llama a P3(hoja, trozo, columnas). Se usa .js y no .json porque una página abierta con
doble clic (file://) no puede pedir ficheros con fetch, pero sí cargar scripts.

Dentro de un trozo las columnas van por separado. Si una columna repite valores, se guarda la lista de valores distintos
y la posición de cada fila: {"v": [...], "i": [...]}; si solo tiene un valor, {"v": [x]}.
"""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

from cpd.tablas_html.lectores import Hoja

BYTES_TROZO = 200_000
MAX_FILAS_TROZO = 2_000
MIN_FILAS_TROZO = 100
_NUMERO = re.compile(r"^\s*[-+]?\d[\d.,]*(?:[eE][-+]?\d+)?\s*$")
_CODIGO = re.compile(r"^\s*0\d+$")
_MILES = re.compile(r"^\s*[-+]?\d{1,3}(?:\.\d{3})+$")


def _normal(valor):
    """Valor que admite JSON: los huecos (None, NaN) quedan como null."""
    if isinstance(valor, float) and not math.isfinite(valor):
        return None if math.isnan(valor) else str(valor)
    if valor is None or isinstance(valor, (bool, int, float, str)):
        return valor
    return str(valor)


class _Columna:
    """Lo que hay que saber de una columna para pintarla: tipo, formato de los números y ancho en caracteres."""

    def __init__(self, nombre: str, tipo: str | None) -> None:
        self.nombre, self.tipo, self.ancho = nombre, tipo, 1
        self.numeros = self.otros = 0
        self.codigo = self.coma = self.punto_decimal = False

    def mirar(self, unicos: list) -> None:
        for v in unicos:
            if v is None:
                continue
            if self.tipo == "num":
                texto = f"{v:,.4f}".rstrip("0").rstrip(".") if isinstance(v, float) else f"{v:,}"
            else:
                texto = str(v)
            if len(texto) > self.ancho:
                self.ancho = len(texto)
            if self.tipo is not None or texto == "":
                continue
            if _NUMERO.match(texto):
                self.numeros += 1
                self.codigo = self.codigo or bool(_CODIGO.match(texto))
                self.coma = self.coma or "," in texto
                if "." in texto and not _MILES.match(texto):
                    self.punto_decimal = True
            else:
                self.otros += 1

    def resumen(self) -> dict:
        tipo, formato = self.tipo, None
        if tipo is None:
            es_numero = self.numeros and not self.codigo and self.numeros >= 4 * self.otros
            tipo = "crudo" if es_numero else "txt"
            formato = "es" if self.coma or not self.punto_decimal else "en"
        datos = {"n": self.nombre, "t": tipo, "a": min(self.ancho, 400)}
        return {**datos, "f": formato} if tipo == "crudo" else datos


def codificar(columnas: list[list], estado: list[_Columna] | None = None) -> str:
    """Trozo en JSON compacto, con las columnas que repiten valores guardadas como lista de distintos y posiciones."""
    salida = []
    for j, valores in enumerate(columnas):
        valores = [_normal(v) for v in valores]
        # La clave lleva el tipo: en Python 1, 1.0 y True son iguales, pero en el original no son lo mismo.
        posiciones: dict = {}
        indices = [posiciones.setdefault((type(v), v), len(posiciones)) for v in valores]
        unicos = [v for _, v in posiciones]
        if estado is not None:
            estado[j].mirar(unicos)
        if len(unicos) == 1 and len(valores) > 1:
            salida.append({"v": unicos})
        elif len(unicos) <= len(valores) / 2:
            salida.append({"v": unicos, "i": indices})
        else:
            salida.append(valores)
    return json.dumps(salida, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def _filas_por_trozo(columnas: list[list]) -> int:
    """Filas por trozo para que cada fichero ronde BYTES_TROZO, redondeadas a centenas."""
    muestra = [c[:MAX_FILAS_TROZO] for c in columnas]
    filas = len(muestra[0])
    por_fila = max(1.0, len(codificar(muestra).encode()) / filas)
    return min(MAX_FILAS_TROZO, max(MIN_FILAS_TROZO, int(BYTES_TROZO / por_fila) // 100 * 100))


def escribir_hoja(hoja: Hoja, carpeta: Path, numero: int, espacio: int) -> tuple[dict, str | None]:
    """Escribe los trozos de una hoja en `carpeta` y devuelve sus datos para la página.

    Si el primer trozo cabe en `espacio` bytes no va a un fichero: se devuelve para incrustarlo en la página, que así se
    abre sin esperar. Una tabla pequeña queda entera dentro de su .html.

    Returns:
        (datos de la hoja, primer trozo en JSON o None si se ha escrito en un fichero)
    """
    estado = [_Columna(n, hoja.tipos[j] if hoja.tipos else None) for j, n in enumerate(hoja.columnas)]
    pendientes: list[list] = [[] for _ in hoja.columnas]
    tamano = total = trozos = 0
    incrustado: str | None = None

    def volcar(n: int) -> None:
        nonlocal trozos, incrustado
        texto = codificar([c[:n] for c in pendientes], estado)
        for c in pendientes:
            del c[:n]
        if trozos == 0 and len(texto) <= espacio:
            incrustado = texto
        else:
            carpeta.mkdir(parents=True, exist_ok=True)
            (carpeta / f"h{numero}_{trozos:05d}.js").write_text(f"P3({numero},{trozos},{texto});", encoding="utf-8")
        trozos += 1

    for lote in hoja.lotes:
        if not lote or not lote[0]:
            continue
        for destino, valores in zip(pendientes, lote, strict=True):
            destino.extend(valores)
        total += len(lote[0])
        if not tamano and len(pendientes[0]) >= MAX_FILAS_TROZO:
            tamano = _filas_por_trozo(pendientes)
        while tamano and len(pendientes[0]) >= tamano:
            volcar(tamano)
    if pendientes and pendientes[0]:
        tamano = tamano or _filas_por_trozo(pendientes)
        while pendientes[0]:
            volcar(min(tamano, len(pendientes[0])))
    datos = {"nombre": hoja.nombre, "grupo": hoja.grupo, "nota": hoja.nota, "filas": total, "tam": tamano or 1,
             "trozos": trozos, "columnas": [c.resumen() for c in estado]}
    return datos, incrustado
