"""Fase 4: graficas descriptivas con matplotlib."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd


METRICAS = ["ibu", "abv", "srm"]
CORRELACION = ["og", "fg", "abv", "ibu", "srm"]
DEFINICIONES_METRICAS = {
    "ibu": "mg de iso-alfa-ácidos por litro; indicador del amargor.",
    "abv": "porcentaje de alcohol por volumen en la cerveza terminada.",
    "srm": "intensidad del color de la cerveza.",
    "og": "azúcares fermentables disueltos antes de añadir la levadura.",
    "fg": "azúcares residuales no consumidos por la levadura.",
}
ETIQUETAS_EJE = {
    "ibu": "IBU (mg iso-alfa-ácidos/L)",
    "abv": "ABV (% alcohol por volumen)",
    "srm": "SRM (intensidad del color)",
}


def boxplot_por_estilo(df: pd.DataFrame, metrica: str = "ibu"):
    if metrica not in METRICAS:
        raise ValueError(f"metrica debe ser una de: {METRICAS}")
    datos = df[df["estilo"].notna()].copy()
    familias = sorted(datos["estilo"].unique())
    grupos = [datos.loc[datos["estilo"] == estilo, metrica].dropna() for estilo in familias]

    fig, ax = plt.subplots(figsize=(12, 6))
    ax.boxplot(grupos, tick_labels=familias, vert=True)
    ax.set_title(f"Distribucion de {metrica.upper()} por familia de estilo")
    ax.set_xlabel("Estilo")
    ax.set_ylabel(ETIQUETAS_EJE[metrica])
    ax.tick_params(axis="x", rotation=45)
    ax.grid(axis="y", alpha=0.25)
    fig.tight_layout()
    return fig


def scatter_srm_ibu(df: pd.DataFrame):
    datos = df.dropna(subset=["srm", "ibu", "estilo"]).copy()
    fig, ax = plt.subplots(figsize=(11, 7))
    for estilo, grupo in datos.groupby("estilo"):
        ax.scatter(grupo["ibu"], grupo["srm"], s=48, alpha=0.72, label=estilo)
    ax.set_title("Color (SRM) vs. amargor (IBU)")
    ax.set_xlabel(f"{ETIQUETAS_EJE['ibu']} - amargor")
    ax.set_ylabel(ETIQUETAS_EJE["srm"])
    ax.grid(alpha=0.25)
    ax.legend(title="Estilo", bbox_to_anchor=(1.02, 1), loc="upper left", fontsize=8)
    fig.tight_layout()
    return fig


def barras_por_estilo(df: pd.DataFrame):
    conteos = df["estilo"].value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(10, 7))
    ax.barh(conteos.index, conteos.values)
    ax.set_title("Cantidad de recetas por familia de estilo")
    ax.set_xlabel("Numero de recetas")
    ax.set_ylabel("Estilo")
    ax.grid(axis="x", alpha=0.25)
    for i, valor in enumerate(conteos.values):
        ax.text(valor + 0.3, i, str(valor), va="center", fontsize=9)
    fig.tight_layout()
    return fig


def heatmap_correlacion(df: pd.DataFrame):
    columnas = [c for c in CORRELACION if c in df.columns]
    correlacion = df[columnas].corr(numeric_only=True)
    fig, ax = plt.subplots(figsize=(8, 7))
    imagen = ax.imshow(correlacion, cmap="coolwarm", vmin=-1, vmax=1)
    ax.set_xticks(range(len(correlacion.columns)), correlacion.columns, rotation=45)
    ax.set_yticks(range(len(correlacion.index)), correlacion.index)
    ax.set_title("Mapa de correlacion entre variables")
    for i in range(len(correlacion.index)):
        for j in range(len(correlacion.columns)):
            ax.text(j, i, f"{correlacion.iloc[i, j]:.2f}", ha="center", va="center",
                    color="white" if abs(correlacion.iloc[i, j]) > 0.55 else "black")
    fig.colorbar(imagen, ax=ax, label="Coeficiente de Pearson")
    fig.tight_layout()
    return fig
