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
VERDE_OSCURO = "#24463A"
VERDE_ACENTO = "#79A88D"
DORADO = "#E6AD57"
GRIS_TEXTO = "#526159"
GRIS_REJILLA = "#E4EAE5"


def boxplot_por_estilo(df: pd.DataFrame, metrica: str = "ibu"):
    if metrica not in METRICAS:
        raise ValueError(f"metrica debe ser una de: {METRICAS}")
    datos = df[df["estilo"].notna()].copy()
    familias = sorted(datos["estilo"].unique())
    grupos = [datos.loc[datos["estilo"] == estilo, metrica].dropna() for estilo in familias]

    fig, ax = plt.subplots(figsize=(12, 6))
    cajas = ax.boxplot(
        grupos,
        tick_labels=familias,
        vert=True,
        patch_artist=True,
        medianprops={"color": DORADO, "linewidth": 2},
        whiskerprops={"color": VERDE_OSCURO},
        capprops={"color": VERDE_OSCURO},
        flierprops={"markerfacecolor": DORADO, "markeredgecolor": DORADO, "alpha": 0.65},
    )
    for caja in cajas["boxes"]:
        caja.set(facecolor="#DDE9E0", edgecolor=VERDE_ACENTO, linewidth=1.2)
    ax.set_title(f"Distribucion de {metrica.upper()} por familia de estilo", color=VERDE_OSCURO, pad=14)
    ax.set_xlabel("Estilo", color=GRIS_TEXTO)
    ax.set_ylabel(ETIQUETAS_EJE[metrica], color=GRIS_TEXTO)
    ax.tick_params(axis="x", rotation=45, colors=GRIS_TEXTO)
    ax.tick_params(axis="y", colors=GRIS_TEXTO)
    ax.grid(axis="y", color=GRIS_REJILLA, linewidth=0.9)
    ax.set_axisbelow(True)
    fig.tight_layout()
    return fig


def scatter_srm_ibu(df: pd.DataFrame):
    datos = df.dropna(subset=["srm", "ibu", "estilo"]).copy()
    fig, ax = plt.subplots(figsize=(11, 7))
    grupos = list(datos.groupby("estilo"))
    colores = plt.get_cmap("tab20")(range(len(grupos)))
    for (estilo, grupo), color in zip(grupos, colores):
        ax.scatter(
            grupo["ibu"],
            grupo["srm"],
            s=48,
            alpha=0.78,
            label=estilo,
            color=color,
            edgecolors="white",
            linewidths=0.45,
        )
    ax.set_title("Color (SRM) vs. amargor (IBU)", color=VERDE_OSCURO, pad=14)
    ax.set_xlabel(f"{ETIQUETAS_EJE['ibu']} - amargor", color=GRIS_TEXTO)
    ax.set_ylabel(ETIQUETAS_EJE["srm"], color=GRIS_TEXTO)
    ax.tick_params(colors=GRIS_TEXTO)
    ax.grid(color=GRIS_REJILLA, linewidth=0.9)
    ax.set_axisbelow(True)
    ax.legend(
        title="Estilo",
        bbox_to_anchor=(1.02, 1),
        loc="upper left",
        fontsize=8,
        frameon=False,
        title_fontsize=9,
    )
    fig.tight_layout()
    return fig


def barras_por_estilo(df: pd.DataFrame):
    conteos = df["estilo"].value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(10, 7))
    colores = [VERDE_ACENTO] * len(conteos)
    if colores:
        colores[-1] = DORADO
    ax.barh(conteos.index, conteos.values, color=colores, height=0.72)
    ax.set_title("Cantidad de recetas por familia de estilo", color=VERDE_OSCURO, pad=14)
    ax.set_xlabel("Numero de recetas", color=GRIS_TEXTO)
    ax.set_ylabel("Estilo", color=GRIS_TEXTO)
    ax.tick_params(colors=GRIS_TEXTO)
    ax.grid(axis="x", color=GRIS_REJILLA, linewidth=0.9)
    ax.set_axisbelow(True)
    for i, valor in enumerate(conteos.values):
        ax.text(valor + 0.3, i, str(valor), va="center", fontsize=9)
    fig.tight_layout()
    return fig


def heatmap_correlacion(df: pd.DataFrame):
    columnas = [c for c in CORRELACION if c in df.columns]
    correlacion = df[columnas].corr(numeric_only=True)
    fig, ax = plt.subplots(figsize=(8, 7))
    imagen = ax.imshow(correlacion, cmap="RdYlGn", vmin=-1, vmax=1)
    ax.set_xticks(range(len(correlacion.columns)), correlacion.columns, rotation=45)
    ax.set_yticks(range(len(correlacion.index)), correlacion.index)
    ax.set_title("Mapa de correlacion entre variables", color=VERDE_OSCURO, pad=14)
    ax.tick_params(colors=GRIS_TEXTO)
    for i in range(len(correlacion.index)):
        for j in range(len(correlacion.columns)):
            ax.text(j, i, f"{correlacion.iloc[i, j]:.2f}", ha="center", va="center",
                    color="white" if abs(correlacion.iloc[i, j]) > 0.55 else "black")
    fig.colorbar(imagen, ax=ax, label="Coeficiente de Pearson")
    fig.tight_layout()
    return fig
