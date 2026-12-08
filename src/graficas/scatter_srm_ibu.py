"""Gráfica 4: dispersión color (SRM) vs. amargor (IBU), coloreada por estilo."""

from matplotlib import colormaps
from matplotlib.figure import Figure
import pandas as pd

from src.graficas._comun import (
    ETIQUETAS_EJE, GRIS_REJILLA, GRIS_TEXTO, VERDE_OSCURO, _datos, _sin_datos,
)


def scatter_srm_ibu(df: pd.DataFrame):
    datos = _datos(df, ["srm", "ibu", "estilo"]).dropna()
    fig = Figure(figsize=(11, 7))
    ax = fig.subplots()
    grupos = list(datos.groupby("estilo"))
    paleta = colormaps["tab20"].resampled(max(20, len(grupos)))
    colores = paleta(range(len(grupos)))
    for (estilo, grupo), color in zip(grupos, colores):
        ax.scatter(
            grupo["srm"],
            grupo["ibu"],
            s=48,
            alpha=0.78,
            label=estilo,
            color=color,
            edgecolors="white",
            linewidths=0.45,
        )
    ax.set_title("Color (SRM) vs. amargor (IBU)", color=VERDE_OSCURO, pad=14)
    ax.set_xlabel(ETIQUETAS_EJE["srm"], color=GRIS_TEXTO)
    ax.set_ylabel(ETIQUETAS_EJE["ibu"], color=GRIS_TEXTO)
    ax.tick_params(colors=GRIS_TEXTO)
    ax.grid(color=GRIS_REJILLA, linewidth=0.9)
    ax.set_axisbelow(True)
    if grupos:
        ax.legend(
            title="Estilo",
            bbox_to_anchor=(1.02, 1),
            loc="upper left",
            fontsize=8,
            frameon=False,
            title_fontsize=9,
        )
    else:
        _sin_datos(ax)
    fig.tight_layout()
    return fig
