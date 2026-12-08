"""Gráfica 5: cantidad de recetas por familia de estilo (barras horizontales)."""

from matplotlib.figure import Figure
import pandas as pd

from src.graficas._comun import (
    DORADO, GRIS_REJILLA, GRIS_TEXTO, VERDE_ACENTO, VERDE_OSCURO, _datos, _sin_datos,
)


def barras_por_estilo(df: pd.DataFrame):
    conteos = _datos(df, ["estilo"])["estilo"].value_counts().sort_values(ascending=True)
    fig = Figure(figsize=(10, 7))
    ax = fig.subplots()
    colores = [VERDE_ACENTO] * len(conteos)
    if colores:
        colores[-1] = DORADO
    if conteos.empty:
        _sin_datos(ax)
    else:
        ax.barh(conteos.index, conteos.values, color=colores, height=0.72)
    ax.set_title("Cantidad de recetas por familia de estilo", color=VERDE_OSCURO, pad=14)
    ax.set_xlabel("Número de recetas", color=GRIS_TEXTO)
    ax.set_ylabel("Estilo", color=GRIS_TEXTO)
    ax.tick_params(colors=GRIS_TEXTO)
    ax.grid(axis="x", color=GRIS_REJILLA, linewidth=0.9)
    ax.set_axisbelow(True)
    for i, valor in enumerate(conteos.values):
        ax.text(valor + 0.3, i, str(valor), va="center", fontsize=9)
    fig.tight_layout()
    return fig
