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
