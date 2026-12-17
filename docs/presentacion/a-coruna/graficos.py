"""Gráficos del documento «Por qué A Coruña», en SVG con matplotlib (el texto queda como texto en el PDF).

Colores: A Coruña en azul y el resto en gris (un solo acento); demanda y técnica en violeta y aguamarina; ingresos en
aguamarina y gastos en naranja. Paleta comprobada con el validador de la guía de visualización (sin fallos; las notas
de contraste bajo se compensan con etiquetas directas en cada marca).
"""
from __future__ import annotations

import io
import re
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

TINTA = "#191919"
TINTA_2 = "#666666"
EJE = "#c2c2c2"
REJILLA = "#ececec"
AC = "#257de0"          # A Coruña
GRIS = "#bcc1c8"        # el resto de provincias
DEMANDA = "#6a4ce2"
TECNICA = "#00b894"
INGRESO = "#00b894"
GASTO = "#f47230"
RESULTADO = "#3d4148"
ANCHO = 6.9             # pulgadas (176 mm, el ancho útil de un A4 con márgenes de 17 mm)

plt.rcParams.update({
    "svg.fonttype": "none", "font.family": ["Segoe UI", "DejaVu Sans"], "font.size": 8.5,
    "axes.edgecolor": EJE, "axes.labelcolor": TINTA_2, "axes.linewidth": 0.8, "xtick.color": TINTA_2,
    "ytick.color": TINTA_2, "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.spines.top": False,
    "axes.spines.right": False, "text.color": TINTA, "axes.titlesize": 9, "legend.frameon": False,
    "legend.fontsize": 8,
})


def es(x: float, d: int = 0) -> str:
    """Número con formato español (punto de miles y coma decimal)."""
    texto = f"{x:,.{d}f}"
    return texto.replace(",", "·").replace(".", ",").replace("·", ".")


def _svg(fig: plt.Figure, nombre: str) -> str:
    salida = io.StringIO()
    fig.savefig(salida, format="svg", bbox_inches="tight", pad_inches=0.04, metadata={"Date": None})
    plt.close(fig)
    svg = salida.getvalue()
    svg = svg[svg.index("<svg"):]
    svg = re.sub(r'<svg([^>]*?) width="[^"]+" height="[^"]+"', rf'<svg\1 class="grafico" role="img" aria-label="{nombre}"', svg, count=1)
    return svg


def _rejilla_x(ax: plt.Axes) -> None:
    ax.grid(axis="x", color=REJILLA, linewidth=0.7)
    ax.set_axisbelow(True)


def idoneidad_por_partes(filas: list[dict[str, Any]], peso_demanda: float, ac: str) -> str:
    """Barras apiladas: parte de la idoneidad que viene de la demanda y parte que viene de la técnica."""
    filas = filas[::-1]
    fig, ax = plt.subplots(figsize=(ANCHO, 0.33 * len(filas) + 0.7))
    y = np.arange(len(filas))
    dem = np.array([peso_demanda * f["demanda"] for f in filas])
    tec = np.array([(1 - peso_demanda) * f["tecnica"] for f in filas])
    ax.barh(y, dem, height=0.62, color=DEMANDA, edgecolor="white", linewidth=1.2, label=f"{es(peso_demanda * 100)} % × demanda")
    ax.barh(y, tec, left=dem, height=0.62, color=TECNICA, edgecolor="white", linewidth=1.2,
            label=f"{es((1 - peso_demanda) * 100)} % × técnica")
    for i, f in enumerate(filas):
        ax.text(dem[i] / 2, i, es(dem[i], 1), ha="center", va="center", color="white", fontsize=7.5)
        ax.text(dem[i] + tec[i] / 2, i, es(tec[i], 1), ha="center", va="center", color=TINTA, fontsize=7.5)
        ax.text(dem[i] + tec[i] + 1, i, f"{es(f['idoneidad'], 1)}", va="center", fontsize=8.5,
                fontweight="bold" if f["codigo"] == ac else "normal")
    ax.set_yticks(y, [f["nombre"] for f in filas])
    for etiqueta, f in zip(ax.get_yticklabels(), filas):
        if f["codigo"] == ac:
            etiqueta.set_color(AC)
            etiqueta.set_fontweight("bold")
    ax.set_xlim(0, 100)
    ax.set_xlabel("Idoneidad (0-100)")
    _rejilla_x(ax)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2, handlelength=1.2)
    return _svg(fig, "Idoneidad por partes")


def bloques(detalle: list[dict[str, Any]], mediana: dict[str, float], nombres: dict[str, str]) -> str:
    """Puntuación de cada bloque técnico: A Coruña frente a la mediana de las 52 provincias."""
    orden = sorted(detalle, key=lambda b: b["peso"])
    fig, ax = plt.subplots(figsize=(ANCHO, 3.0))
    for i, b in enumerate(orden):
        m, v = mediana[b["id"]], b["sub"]
        ax.plot([m, v], [i, i], color=EJE, linewidth=2, solid_capstyle="round", zorder=1)
        ax.scatter([m], [i], s=46, color=GRIS, edgecolor="white", linewidth=1.5, zorder=2)
        ax.scatter([v], [i], s=58, color=AC, edgecolor="white", linewidth=1.5, zorder=3)
        derecha = v >= m
        ax.text(v + (2.2 if derecha else -2.2), i, es(v, 1), va="center", ha="left" if derecha else "right",
                fontsize=8.5, fontweight="bold")
    ax.set_yticks(range(len(orden)), [f"{nombres[b['id']]} · {es(b['peso'] * 100)} %" for b in orden])
    ax.set_xlim(0, 108)
    ax.set_xticks(range(0, 101, 20))
    ax.set_xlabel("Puntuación del bloque (0-100, 100 = la mejor provincia de España)")
    _rejilla_x(ax)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    ax.scatter([], [], s=58, color=AC, label="A Coruña")
    ax.scatter([], [], s=46, color=GRIS, label="Mediana de las 52 provincias")
    ax.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2, handletextpad=0.3)
    return _svg(fig, "Bloques técnicos")


def dispersion_idoneidad_van(entran: list[dict[str, Any]], corte_alta: int, ac: str, etiquetas: dict[str, tuple]) -> str:
    """Idoneidad (x) frente a VAN (y) de las provincias que entran en el reparto, con los tercios marcados."""
    fig, ax = plt.subplots(figsize=(ANCHO, 3.5))
    x = np.array([f["idoneidad"] for f in entran])
    y = np.array([f["van"] / 1e6 for f in entran])
    n = len(entran)
    corte_media = max(i + 1 for i in range(n) if i < 2 * n / 3)
    limites = [(x[corte_alta - 1] + x[corte_alta]) / 2, (x[corte_media - 1] + x[corte_media]) / 2]
    for lim in limites:
        ax.axvline(lim, color=TINTA_2, linewidth=0.8, linestyle=(0, (3, 3)), zorder=0)
    x0, x1 = x.min() - 3, x.max() + 4
    ax.set_xlim(x0, x1)
    techo = y.max() + (y.max() - y.min()) * 0.22
    for texto, a, b in (("Clase baja", x0, limites[1]), ("Clase media", limites[1], limites[0]), ("Clase alta", limites[0], x1)):
        ax.text((a + b) / 2, techo, texto, ha="center", va="top", color=TINTA_2, fontsize=8, fontweight="bold",
                bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.5})
    otros = [i for i, f in enumerate(entran) if f["codigo"] != ac]
    ax.scatter(x[otros], y[otros], s=26, color=GRIS, edgecolor="white", linewidth=1, zorder=2)
    i_ac = next(i for i, f in enumerate(entran) if f["codigo"] == ac)
    ax.scatter([x[i_ac]], [y[i_ac]], s=90, color=AC, edgecolor="white", linewidth=2, zorder=3)
    for i, f in enumerate(entran):
        if f["codigo"] in etiquetas:
            dx, dy, ha = etiquetas[f["codigo"]]
            ax.annotate(f["nombre"], (x[i], y[i]), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                        fontsize=8.5, fontweight="bold" if f["codigo"] == ac else "normal",
                        color=AC if f["codigo"] == ac else TINTA,
                        arrowprops={"arrowstyle": "-", "color": EJE, "linewidth": 0.7, "shrinkA": 0, "shrinkB": 4})
    ax.set_ylim(y.min() - (y.max() - y.min()) * 0.08, techo + (y.max() - y.min()) * 0.02)
    ax.set_xlabel("Idoneidad (0-100)")
    ax.set_ylabel("VAN (millones de €)")
    ax.grid(color=REJILLA, linewidth=0.7)
    ax.set_axisbelow(True)
    return _svg(fig, "Idoneidad frente a VAN")


def van_clase_alta(alta: list[dict[str, Any]], ac: str) -> str:
    """VAN de las provincias de clase alta en el orden de la web, con su temperatura media."""
    filas = alta[::-1]
    fig, ax = plt.subplots(figsize=(ANCHO, 0.2 * len(filas) + 0.55))
    y = np.arange(len(filas))
    van = np.array([f["van"] / 1e6 for f in filas])
    colores = [AC if f["codigo"] == ac else GRIS for f in filas]
    ax.barh(y, van, height=0.68, color=colores, edgecolor="white", linewidth=1)
    for i, f in enumerate(filas):
        negrita = "bold" if f["codigo"] == ac else "normal"
        ax.text(van[i] + 0.08, i, f"{es(van[i], 2)} M€", va="center", fontsize=8, fontweight=negrita)
        ax.text(van.max() + 1.75, i, f"{es(f['temp'], 1)} °C", va="center", ha="right", fontsize=8, color=TINTA_2,
                fontweight=negrita)
        ax.text(van.max() + 2.65, i, es(f["pue"], 3), va="center", ha="right", fontsize=8, color=TINTA_2,
                fontweight=negrita)
    ax.text(van.max() + 1.75, len(filas) - 0.2, "Temp. media", ha="right", va="bottom", fontsize=7.5, color=TINTA_2)
    ax.text(van.max() + 2.65, len(filas) - 0.2, "PUE", ha="right", va="bottom", fontsize=7.5, color=TINTA_2)
    ax.set_yticks(y, [f"{len(filas) - i}. {f['nombre']}" for i, f in enumerate(filas)])
    for etiqueta, f in zip(ax.get_yticklabels(), filas):
        if f["codigo"] == ac:
            etiqueta.set_color(AC)
            etiqueta.set_fontweight("bold")
    ax.set_xlim(0, van.max() + 2.75)
    ax.set_xticks(np.arange(0, np.floor(van.max()) + 1, 1))
    ax.set_xlabel("VAN con el precio medio de la luz (millones de €)")
    _rejilla_x(ax)
    ax.tick_params(axis="y", length=0)
    ax.spines["left"].set_visible(False)
    return _svg(fig, "VAN de la clase alta")


def temperatura_van(filas: list[dict[str, Any]], ac: str, etiquetas: dict[str, tuple]) -> tuple[str, float]:
    """Temperatura media (x) frente a VAN (y) de todas las provincias; devuelve el SVG y la pendiente (M€ por °C)."""
    filas = [f for f in filas if f["van"] is not None and f["temp"] is not None]
    x = np.array([f["temp"] for f in filas])
    y = np.array([f["van"] / 1e6 for f in filas])
    pendiente, ordenada = np.polyfit(x, y, 1)
    fig, ax = plt.subplots(figsize=(ANCHO, 2.5))
    xs = np.linspace(x.min() - 0.3, x.max() + 0.3, 2)
    ax.plot(xs, pendiente * xs + ordenada, color=EJE, linewidth=1.2, zorder=1)
    otros = [i for i, f in enumerate(filas) if f["codigo"] != ac]
    ax.scatter(x[otros], y[otros], s=24, color=GRIS, edgecolor="white", linewidth=1, zorder=2)
    i_ac = next(i for i, f in enumerate(filas) if f["codigo"] == ac)
    ax.scatter([x[i_ac]], [y[i_ac]], s=90, color=AC, edgecolor="white", linewidth=2, zorder=3)
    for i, f in enumerate(filas):
        if f["codigo"] in etiquetas:
            dx, dy, ha = etiquetas[f["codigo"]]
            ax.annotate(f["nombre"], (x[i], y[i]), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center",
                        fontsize=8.5, fontweight="bold" if f["codigo"] == ac else "normal",
                        color=AC if f["codigo"] == ac else TINTA,
                        arrowprops={"arrowstyle": "-", "color": EJE, "linewidth": 0.7, "shrinkA": 0, "shrinkB": 4})
    ax.text(x.max() + 0.2, y.max(), f"Recta: {es(pendiente, 2)} M€ por cada °C más", ha="right", va="top", fontsize=8,
            color=TINTA_2)
    ax.set_xlabel("Temperatura media de los últimos 12 meses (°C)")
    ax.set_ylabel("VAN (millones de €)")
    ax.grid(color=REJILLA, linewidth=0.7)
    ax.set_axisbelow(True)
    return _svg(fig, "Temperatura frente a VAN"), float(pendiente)


def cascada(finanzas: dict[str, float]) -> str:
    """Cascada del flujo de caja de un año: ingresos, gastos y lo que queda (millones de €)."""
    partes = [
        ("Alquiler", finanzas["ingresos_alquiler_eur"]),
        ("Energía\nrepercutida", finanzas["ingresos_energia_eur"]),
        ("Energía", -finanzas["opex_energia_eur"]),
        ("Agua", -finanzas["opex_agua_eur"]),
        ("Personal", -finanzas["opex_personal_eur"]),
        ("Manteni-\nmiento", -finanzas["opex_mantenimiento_eur"]),
        ("Impuestos\nlocales", -finanzas["opex_impuestos_eur"]),
    ]
    fig, ax = plt.subplots(figsize=(ANCHO, 2.6))
    acumulado = 0.0
    for i, (nombre, valor) in enumerate(partes):
        v = valor / 1e6
        base = acumulado if v >= 0 else acumulado + v
        ax.bar(i, abs(v), bottom=base, width=0.66, color=INGRESO if v >= 0 else GASTO, edgecolor="white", linewidth=1)
        ax.text(i, base + abs(v) + 1.2, ("+" if v >= 0 else "−") + es(abs(v), 2), ha="center", va="bottom", fontsize=8)
        if i < len(partes) - 1:
            ax.plot([i + 0.33, i + 0.67], [acumulado + v] * 2, color=EJE, linewidth=0.8)
        acumulado += v
    total = finanzas["flujo_caja_anual_eur"] / 1e6
    ax.bar(len(partes), total, width=0.66, color=RESULTADO, edgecolor="white", linewidth=1)
    ax.text(len(partes), total + 1.2, "= " + es(total, 2), ha="center", va="bottom", fontsize=8.5, fontweight="bold")
    ax.plot([len(partes) - 1 + 0.33, len(partes) - 0.33], [acumulado] * 2, color=EJE, linewidth=0.8)
    ax.set_xticks(range(len(partes) + 1), [p[0] for p in partes] + ["Flujo de caja\nde un año"])
    ax.set_ylabel("Millones de € al año")
    ax.set_ylim(0, (finanzas["ingresos_alquiler_eur"] + finanzas["ingresos_energia_eur"]) / 1e6 * 1.12)
    ax.grid(axis="y", color=REJILLA, linewidth=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(axis="x", length=0)
    ax.legend(handles=[Patch(color=INGRESO, label="Ingresos"), Patch(color=GASTO, label="Gastos")], loc="upper right", ncol=2)
    return _svg(fig, "Cascada del flujo de caja")


def van_precio_luz(puntos: list[tuple[str, float, float]], usado: float, equilibrio: float) -> tuple[str, float]:
    """VAN de A Coruña frente al precio de la luz, con los precios reales de los escenarios.

    Args:
        puntos: (nombre, precio €/MWh, VAN €) de cada escenario publicado (incluido el precio usado).
        usado: precio medio de 12 meses (€/MWh).
        equilibrio: precio de la luz con VAN = 0 (€/MWh).

    Returns:
        El SVG y la pendiente (€ de VAN por cada €/MWh).
    """
    p = np.array([q[1] for q in puntos])
    v = np.array([q[2] for q in puntos])
    pendiente, ordenada = np.polyfit(p, v, 1)
    if np.max(np.abs(pendiente * p + ordenada - v)) > 1e3:
        raise ValueError("El VAN de los escenarios no es lineal en el precio: revisa los datos")
    fig, ax = plt.subplots(figsize=(ANCHO, 2.7))
    xs = np.array([0, 210])
    ax.axhline(0, color=TINTA_2, linewidth=0.8)
    ax.plot(xs, (pendiente * xs + ordenada) / 1e6, color=AC, linewidth=2)
    ax.axvline(equilibrio, color=TINTA_2, linewidth=0.8, linestyle=(0, (3, 3)))
    ax.text(equilibrio - 3, (pendiente * 205 + ordenada) / 1e6 * 0.55,
            f"VAN = 0 con\n{es(equilibrio, 2)} €/MWh", fontsize=8, color=TINTA_2, va="center", ha="right")
    colocacion = [(8, 10, "left"), (8, 12, "left"), (8, 14, "left"), (-8, -14, "right")]
    for i, (nombre, precio, van) in enumerate(sorted(puntos, key=lambda q: q[1])):
        ax.scatter([precio], [van / 1e6], s=60, color=AC if precio == usado else "white", edgecolor=AC, linewidth=1.8,
                   zorder=3)
        dx, dy, ha = colocacion[min(i, len(colocacion) - 1)]
        signo = "+" if van >= 0 else "−"
        ax.annotate(f"{nombre}\n{es(precio, 2)} €/MWh → {signo}{es(abs(van) / 1e6, 1)} M€", (precio, van / 1e6),
                    xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=7.8,
                    fontweight="bold" if precio == usado else "normal",
                    bbox={"facecolor": "white", "edgecolor": "none", "pad": 1})
    ax.set_xlim(0, 210)
    # Hueco debajo para la etiqueta del escenario más caro.
    ax.set_ylim(bottom=min((pendiente * 210 + ordenada) / 1e6, v.min() / 1e6) - 45)
    ax.set_xlabel("Precio de la luz (€/MWh)")
    ax.set_ylabel("VAN de A Coruña (millones de €)")
    ax.grid(color=REJILLA, linewidth=0.7)
    ax.set_axisbelow(True)
    return _svg(fig, "VAN frente al precio de la luz"), float(pendiente)
