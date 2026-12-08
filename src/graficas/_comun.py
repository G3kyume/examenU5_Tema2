"""Constantes, paleta y utilidades compartidas por todas las gráficas."""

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


def _datos(df: pd.DataFrame, columnas: list[str]) -> pd.DataFrame:
    datos = df.reindex(columns=columnas).copy()
    for columna in columnas:
        if columna != "estilo":
            datos[columna] = pd.to_numeric(datos[columna], errors="coerce").replace(
                [float("inf"), float("-inf")], float("nan")
            )
    return datos


def _sin_datos(ax, mensaje: str = "Sin datos válidos para esta gráfica") -> None:
    ax.text(0.5, 0.5, mensaje, ha="center", va="center", transform=ax.transAxes,
            color=GRIS_TEXTO)
