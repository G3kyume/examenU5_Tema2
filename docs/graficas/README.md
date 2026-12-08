# Gráficas descriptivas (Fase 4)

Cada gráfica está en su propio módulo dentro de [`src/graficas/`](../../src/graficas/) y tiene su propia ficha de documentación. Todas reciben el DataFrame limpio (`data/cervezas_limpios.csv` o la colección de MongoDB) y devuelven una `matplotlib.figure.Figure`.

| # | Gráfica | Documentación | Código |
|---|---|---|---|
| 1 | Distribución de IBU por familia de estilo | [01_boxplot_ibu.md](01_boxplot_ibu.md) | [`boxplot_estilo.py`](../../src/graficas/boxplot_estilo.py) |
| 2 | Distribución de ABV por familia de estilo | [02_boxplot_abv.md](02_boxplot_abv.md) | [`boxplot_estilo.py`](../../src/graficas/boxplot_estilo.py) |
| 3 | Distribución de SRM por familia de estilo | [03_boxplot_srm.md](03_boxplot_srm.md) | [`boxplot_estilo.py`](../../src/graficas/boxplot_estilo.py) |
| 4 | Color (SRM) vs. amargor (IBU) | [04_scatter_srm_ibu.md](04_scatter_srm_ibu.md) | [`scatter_srm_ibu.py`](../../src/graficas/scatter_srm_ibu.py) |
| 5 | Cantidad de recetas por familia de estilo | [05_barras_por_estilo.md](05_barras_por_estilo.md) | [`barras_estilo.py`](../../src/graficas/barras_estilo.py) |
| 6 | Mapa de correlación entre variables | [06_heatmap_correlacion.md](06_heatmap_correlacion.md) | [`heatmap_correlacion.py`](../../src/graficas/heatmap_correlacion.py) |

## Estructura del código

```text
src/graficas/
├── __init__.py             # reexporta todo: `from src.graficas import ...` funciona igual que antes
├── _comun.py               # paleta, etiquetas, METRICAS, _datos() y _sin_datos()
├── boxplot_estilo.py       # gráficas 1-3 (una función, parámetro metrica = ibu | abv | srm)
├── scatter_srm_ibu.py      # gráfica 4
├── barras_estilo.py        # gráfica 5
└── heatmap_correlacion.py  # gráfica 6
```

Las imágenes de `img/` se generaron con los 241 registros de `data/cervezas_limpios.csv` (dpi 110).
