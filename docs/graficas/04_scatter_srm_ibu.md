# Gráfica 4: Color (SRM) vs. amargor (IBU)

![Color (SRM) vs. amargor (IBU)](img/scatter_srm_ibu.png)

| | |
|---|---|
| **Tipo** | Diagrama de dispersión, un color por estilo (paleta `tab20`) |
| **Variables** | `srm` (eje X), `ibu` (eje Y) y `estilo` (color del punto) |
| **Código** | [`src/graficas/scatter_srm_ibu.py`](../../src/graficas/scatter_srm_ibu.py) → `scatter_srm_ibu` |
| **Llamada** | `scatter_srm_ibu(df)` |

## Pregunta que responde

¿Las cervezas más oscuras son también más amargas?

## Cómo leerla

- Cada punto es una receta; las filas sin `srm`, `ibu` o `estilo` se descartan.
- La correlación de Pearson entre SRM e IBU es de solo **0.10**: el color y el amargor son prácticamente independientes.
- Los estilos forman grupos visibles: IPA ocupa la franja clara (SRM ≈ 4–14) con los IBU más altos, mientras Stout y Porter se agrupan a la derecha (SRM > 30) con amargor medio.

## Cómo generarla

```python
import pandas as pd
from src.graficas import scatter_srm_ibu

df = pd.read_csv("data/cervezas_limpios.csv")
fig = scatter_srm_ibu(df)  # devuelve una matplotlib.figure.Figure
fig.savefig("scatter_srm_ibu.png", dpi=110, bbox_inches="tight")
```

## Código

Usa la paleta, las etiquetas y las funciones auxiliares `_datos` (convierte a número y descarta valores infinitos) y `_sin_datos` (mensaje cuando no hay datos) de [`src/graficas/_comun.py`](../../src/graficas/_comun.py).

```python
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
```

[← Volver al índice de gráficas](README.md)
