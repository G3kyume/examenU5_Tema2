# Gráfica 5: Cantidad de recetas por familia de estilo

![Cantidad de recetas por familia de estilo](img/barras_por_estilo.png)

| | |
|---|---|
| **Tipo** | Barras horizontales ordenadas de menor a mayor; la barra mayor va en dorado |
| **Variables** | `estilo` (conteo de recetas) |
| **Código** | [`src/graficas/barras_estilo.py`](../../src/graficas/barras_estilo.py) → `barras_por_estilo` |
| **Llamada** | `barras_por_estilo(df)` |

## Pregunta que responde

¿Cuántas recetas hay de cada familia? ¿La muestra está balanceada?

## Cómo leerla

- Total: **241 recetas** en 14 familias.
- **IPA** domina con **70 recetas** (29 %), seguida de Lager (30), Belgian/Saison (21) y Wheat (21).
- Sour (2) y Other (1) tienen muy pocas recetas: sus cajas en los boxplots deben leerse con cautela.

## Cómo generarla

```python
import pandas as pd
from src.graficas import barras_por_estilo

df = pd.read_csv("data/cervezas_limpios.csv")
fig = barras_por_estilo(df)  # devuelve una matplotlib.figure.Figure
fig.savefig("barras_por_estilo.png", dpi=110, bbox_inches="tight")
```

## Código

Usa la paleta, las etiquetas y las funciones auxiliares `_datos` (convierte a número y descarta valores infinitos) y `_sin_datos` (mensaje cuando no hay datos) de [`src/graficas/_comun.py`](../../src/graficas/_comun.py).

```python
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
```

[← Volver al índice de gráficas](README.md)
