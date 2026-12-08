"""Fase 4: graficas descriptivas con matplotlib.

Cada gráfica vive en su propio módulo; este paquete las reexporta para que
`from src.graficas import ...` siga funcionando igual que antes.
Documentación de cada gráfica: docs/graficas/.
"""

from src.graficas._comun import (
    CORRELACION,
    DEFINICIONES_METRICAS,
    DORADO,
    ETIQUETAS_EJE,
    GRIS_REJILLA,
    GRIS_TEXTO,
    METRICAS,
    VERDE_ACENTO,
    VERDE_OSCURO,
)
from src.graficas.barras_estilo import barras_por_estilo
from src.graficas.boxplot_estilo import boxplot_por_estilo
from src.graficas.heatmap_correlacion import heatmap_correlacion
from src.graficas.scatter_srm_ibu import scatter_srm_ibu

__all__ = [
    "CORRELACION",
    "DEFINICIONES_METRICAS",
    "DORADO",
    "ETIQUETAS_EJE",
    "GRIS_REJILLA",
    "GRIS_TEXTO",
    "METRICAS",
    "VERDE_ACENTO",
    "VERDE_OSCURO",
    "barras_por_estilo",
    "boxplot_por_estilo",
    "heatmap_correlacion",
    "scatter_srm_ibu",
]
