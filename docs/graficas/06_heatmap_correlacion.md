# Gráfica 6: Mapa de correlación entre variables

![Mapa de correlación entre variables](img/heatmap_correlacion.png)

| | |
|---|---|
| **Tipo** | Mapa de calor (heatmap) con escala `RdYlGn` de -1 a 1 |
| **Variables** | `og`, `fg`, `abv`, `ibu`, `srm` (correlación de Pearson, mínimo 2 pares por celda) |
| **Código** | [`src/graficas/heatmap_correlacion.py`](../../src/graficas/heatmap_correlacion.py) → `heatmap_correlacion` |
| **Llamada** | `heatmap_correlacion(df)` |

## Pregunta que responde

¿Qué variables numéricas se mueven juntas?

## Cómo leerla

- **OG – ABV: 0.96**. Más azúcar inicial permite más alcohol; es la relación más fuerte.
- **OG – FG: 0.75**. Mostos más densos dejan más azúcar residual.
- **IBU – SRM: 0.10**. El amargor y el color casi no se relacionan (lo confirma la gráfica 4).
- Si no hay datos suficientes, la gráfica muestra el mensaje *Datos insuficientes para calcular la correlación*.

## Cómo generarla

```python
import pandas as pd
from src.graficas import heatmap_correlacion

df = pd.read_csv("data/cervezas_limpios.csv")
fig = heatmap_correlacion(df)  # devuelve una matplotlib.figure.Figure
fig.savefig("heatmap_correlacion.png", dpi=110, bbox_inches="tight")
```

## Código

Usa la paleta, las etiquetas y las funciones auxiliares `_datos` (convierte a número y descarta valores infinitos) y `_sin_datos` (mensaje cuando no hay datos) de [`src/graficas/_comun.py`](../../src/graficas/_comun.py).

```python
"""Gráfica 6: mapa de calor de la correlación de Pearson entre OG, FG, ABV, IBU y SRM."""

from matplotlib.figure import Figure
import pandas as pd

from src.graficas._comun import CORRELACION, GRIS_TEXTO, VERDE_OSCURO, _datos, _sin_datos


def heatmap_correlacion(df: pd.DataFrame):
    correlacion = _datos(df, CORRELACION).corr(min_periods=2)
    fig = Figure(figsize=(8, 7))
    ax = fig.subplots()
    if correlacion.isna().all().all():
        ax.set_title("Mapa de correlación entre variables", color=VERDE_OSCURO, pad=14)
        _sin_datos(ax, "Datos insuficientes para calcular la correlación")
        return fig
    imagen = ax.imshow(correlacion, cmap="RdYlGn", vmin=-1, vmax=1)
    ax.set_xticks(range(len(correlacion.columns)), correlacion.columns, rotation=45)
    ax.set_yticks(range(len(correlacion.index)), correlacion.index)
    ax.set_title("Mapa de correlación entre variables", color=VERDE_OSCURO, pad=14)
    ax.tick_params(colors=GRIS_TEXTO)
    for i in range(len(correlacion.index)):
        for j in range(len(correlacion.columns)):
            ax.text(j, i, "—" if pd.isna(correlacion.iloc[i, j]) else f"{correlacion.iloc[i, j]:.2f}", ha="center", va="center",
                    color="white" if abs(correlacion.iloc[i, j]) > 0.55 else "black")
    fig.colorbar(imagen, ax=ax, label="Coeficiente de Pearson")
    fig.tight_layout()
    return fig
```

[← Volver al índice de gráficas](README.md)
