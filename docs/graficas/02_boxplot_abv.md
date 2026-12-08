# Gráfica 2: Distribución de ABV por familia de estilo

![Distribución de ABV por familia de estilo](img/boxplot_abv.png)

| | |
|---|---|
| **Tipo** | Diagrama de caja (boxplot) |
| **Variables** | `estilo` (eje X) y `abv` (eje Y, % de alcohol por volumen) |
| **Código** | [`src/graficas/boxplot_estilo.py`](../../src/graficas/boxplot_estilo.py) → `boxplot_por_estilo` |
| **Llamada** | `boxplot_por_estilo(df, "abv")` |

## Pregunta que responde

¿Cuánto alcohol tienen las recetas de cada familia de estilo?

## Cómo leerla

- Mediana global: **5.9 % ABV**.
- **Blonde/Cream** es la familia con menor mediana (≈ 4.9 %).
- **Other** muestra la mediana más alta (10 %), pero tiene **una sola receta**, así que no es representativa; entre las familias con varias recetas conviene comparar Stout, Belgian/Saison e IPA.

## Cómo generarla

```python
import pandas as pd
from src.graficas import boxplot_por_estilo

df = pd.read_csv("data/cervezas_limpios.csv")
fig = boxplot_por_estilo(df, "abv")  # devuelve una matplotlib.figure.Figure
fig.savefig("boxplot_abv.png", dpi=110, bbox_inches="tight")
```

## Código

Usa la paleta, las etiquetas y las funciones auxiliares `_datos` (convierte a número y descarta valores infinitos) y `_sin_datos` (mensaje cuando no hay datos) de [`src/graficas/_comun.py`](../../src/graficas/_comun.py).

```python
"""Gráficas 1-3: distribución de IBU, ABV o SRM por familia de estilo (boxplot)."""

from matplotlib.figure import Figure
import pandas as pd

from src.graficas._comun import (
    DORADO, ETIQUETAS_EJE, GRIS_REJILLA, GRIS_TEXTO, METRICAS, VERDE_ACENTO, VERDE_OSCURO,
    _datos, _sin_datos,
)


def boxplot_por_estilo(df: pd.DataFrame, metrica: str = "ibu"):
    if metrica not in METRICAS:
        raise ValueError(f"metrica debe ser una de: {METRICAS}")
    datos = _datos(df, ["estilo", metrica]).dropna()
    familias = sorted(datos["estilo"].unique())
    grupos = [datos.loc[datos["estilo"] == estilo, metrica].dropna() for estilo in familias]

    fig = Figure(figsize=(12, 6))
    ax = fig.subplots()
    if grupos:
        cajas = ax.boxplot(
            grupos,
            tick_labels=familias,
            patch_artist=True,
            medianprops={"color": DORADO, "linewidth": 2},
            whiskerprops={"color": VERDE_OSCURO},
            capprops={"color": VERDE_OSCURO},
            flierprops={"markerfacecolor": DORADO, "markeredgecolor": DORADO, "alpha": 0.65},
        )
        for caja in cajas["boxes"]:
            caja.set(facecolor="#DDE9E0", edgecolor=VERDE_ACENTO, linewidth=1.2)
    else:
        _sin_datos(ax)
    ax.set_title(f"Distribución de {metrica.upper()} por familia de estilo", color=VERDE_OSCURO, pad=14)
    ax.set_xlabel("Estilo", color=GRIS_TEXTO)
    ax.set_ylabel(ETIQUETAS_EJE[metrica], color=GRIS_TEXTO)
    ax.tick_params(axis="x", rotation=45, colors=GRIS_TEXTO)
    ax.tick_params(axis="y", colors=GRIS_TEXTO)
    ax.grid(axis="y", color=GRIS_REJILLA, linewidth=0.9)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig
```

[← Volver al índice de gráficas](README.md)
