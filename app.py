"""Aplicacion Flet de la practica. Ejecutar: python app.py"""

import asyncio
from io import BytesIO
from pathlib import Path

import flet as ft
import pandas as pd

from src.graficas import (
    DEFINICIONES_METRICAS,
    barras_por_estilo,
    boxplot_por_estilo,
    heatmap_correlacion,
    scatter_srm_ibu,
)
from src.limpieza import limpiar
from src.mongo_db import cargar_y_verificar_mongo, obtener_recetas_df, verificar_coleccion
from src.scraping import CSV_CRUDO, ejecutar_scraping_cervezas


RAIZ = Path(__file__).resolve().parent
CSV_LIMPIO = RAIZ / "data" / "cervezas_limpios.csv"

VERDE_OSCURO = "#142820"
VERDE_MEDIO = "#24463A"
VERDE_ACENTO = "#79A88D"
DORADO = "#E6AD57"
FONDO = "#F3F6F3"
BLANCO = "#FFFFFF"
TEXTO = "#24322B"
SECUNDARIO = "#748078"
BORDES = "#E4EAE5"


def figura_a_imagen(figura) -> ft.Image:
    try:
        with BytesIO() as buffer:
            figura.savefig(buffer, format="png", dpi=140, bbox_inches="tight", facecolor=BLANCO)
            return ft.Image(src=buffer.getvalue(), fit=ft.BoxFit.CONTAIN, expand=True)
    finally:
        figura.clear()


def cargar_datos() -> tuple[pd.DataFrame, str]:
    try:
        df = obtener_recetas_df()
        if not df.empty:
            return df, "MongoDB"
    except Exception as ex:
        print(f"MongoDB no disponible; usando el CSV limpio como respaldo: {ex}")
    if CSV_LIMPIO.exists():
        return pd.read_csv(CSV_LIMPIO), "CSV limpio"
    return pd.DataFrame(), ""

async def main(page: ft.Page):
    page.title = "BrewLab | Análisis de recetas"
    page.padding = 0
    page.bgcolor = FONDO
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window.width = 1440
    page.window.height = 900

    contenido = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO, spacing=18)
    titulo_vista = ft.Text(size=27, weight=ft.FontWeight.BOLD, color=TEXTO)
    descripcion_vista = ft.Text(size=13, color=SECUNDARIO)
    tarjetas_metricas = []
    elementos_nav = []
    indice_activo = 0
    revision_vista = 0
    operaciones = set()

    def tarjeta(contenido_tarjeta, padding=22):
        return ft.Container(
            content=contenido_tarjeta,
            padding=padding,
            bgcolor=BLANCO,
            border=ft.Border.all(1, BORDES),
            border_radius=18,
        )

    def texto_cuerpo(valor, size=14, color=TEXTO, **kwargs):
        return ft.Text(valor, size=size, color=color, **kwargs)

    def boton_accion(etiqueta, icono, callback, primario=True):
        return ft.Button(
            etiqueta,
            icon=icono,
            on_click=callback,
            bgcolor=VERDE_MEDIO if primario else "#EDF2EE",
            color=BLANCO if primario else VERDE_OSCURO,
        )

    def actualizar_metricas():
        crudas = pd.read_csv(CSV_CRUDO) if CSV_CRUDO.exists() else pd.DataFrame()
        limpias = pd.read_csv(CSV_LIMPIO) if CSV_LIMPIO.exists() else pd.DataFrame()
        cantidad_outliers = (
            int(limpias["es_outlier"].astype("string").str.lower().eq("true").sum())
            if "es_outlier" in limpias.columns
            else 0
        )
        valores = [
            (len(crudas), "RECETAS RECOPILADAS", "Archivo de origen", ft.Icons.CLOUD_DOWNLOAD, VERDE_ACENTO),
            (len(limpias), "RECETAS PROCESADAS", "Datos listos para analizar", ft.Icons.CLEANING_SERVICES, DORADO),
            (limpias["estilo"].nunique() if "estilo" in limpias.columns else 0, "FAMILIAS DE ESTILO", "Clasificación disponible", ft.Icons.GRID_VIEW, "#7596B2"),
            (cantidad_outliers, "REGISTROS ATÍPICOS", "Detectados en la limpieza", ft.Icons.AUTO_GRAPH, "#B77D75"),
        ]
        for tarjeta_metrica, (valor, etiqueta, detalle, icono, acento) in zip(tarjetas_metricas, valores):
            tarjeta_metrica.content.controls[0].controls[0].value = str(valor)
            tarjeta_metrica.content.controls[1].value = etiqueta
            tarjeta_metrica.content.controls[2].value = detalle
            tarjeta_metrica.content.controls[0].controls[1].content.color = acento

    metricas = ft.Row(spacing=12, wrap=True)
    definiciones_metricas = [
        ("0", "RECETAS RECOPILADAS", "Archivo de origen", ft.Icons.CLOUD_DOWNLOAD, VERDE_ACENTO),
        ("0", "RECETAS PROCESADAS", "Datos listos para analizar", ft.Icons.CLEANING_SERVICES, DORADO),
        ("0", "FAMILIAS DE ESTILO", "Clasificación disponible", ft.Icons.GRID_VIEW, "#7596B2"),
        ("0", "REGISTROS ATÍPICOS", "Detectados en la limpieza", ft.Icons.AUTO_GRAPH, "#B77D75"),
    ]
    for valor, etiqueta, detalle, icono, acento in definiciones_metricas:
        tarjeta_metrica = ft.Container(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Text(valor, size=26, weight=ft.FontWeight.BOLD, color=TEXTO),
                            ft.Container(
                                content=ft.Icon(icono, size=19, color=acento),
                                width=38,
                                height=38,
                                alignment=ft.Alignment(0, 0),
                                bgcolor="#F4F7F4",
                                border_radius=12,
                            ),
                        ],
                        alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    ),
                    ft.Text(etiqueta, size=10, weight=ft.FontWeight.BOLD, color=SECUNDARIO),
                    ft.Text(detalle, size=11, color=SECUNDARIO),
                ],
                spacing=4,
            ),
            padding=16,
            bgcolor=BLANCO,
            border=ft.Border.all(1, BORDES),
            border_radius=16,
            width=220,
            height=108,
        )
        metricas.controls.append(tarjeta_metrica)
        tarjetas_metricas.append(tarjeta_metrica)

    try:
        actualizar_metricas()
    except Exception as ex:
        print(f"No se pudieron cargar las métricas de los CSV: {ex}")

    def mostrar_vista(titulo: str, descripcion: str, controles):
        titulo_vista.value = titulo
        descripcion_vista.value = descripcion
        contenido.controls = list(controles)
        page.update()

    async def ejecutar_operacion(clave, boton, barra, operacion):
        if clave in operaciones:
            return
        operaciones.add(clave)
        boton.disabled = barra.visible = True
        page.update()
        try:
            await operacion()
        finally:
            operaciones.remove(clave)
            boton.disabled = barra.visible = False
            page.update()

    def log_en_pagina(salida):
        bucle = asyncio.get_running_loop()

        def mostrar(mensaje):
            salida.value = f"{salida.value}\n{mensaje}" if salida.value else mensaje
            page.update()

        return lambda mensaje: bucle.call_soon_threadsafe(mostrar, mensaje)

    def vista_scraping(e=None):
        salida = ft.Text(color=SECUNDARIO, selectable=True)
        barra = ft.ProgressBar(visible=False, color=VERDE_ACENTO, bgcolor="#E7ECE8")
        tabla = ft.Column(scroll=ft.ScrollMode.AUTO)
        boton = boton_accion("Generar o reanudar las 250 recetas", ft.Icons.PLAY_ARROW, None)

        def mostrar_csv(df):
            tabla.controls = [
                ft.DataTable(
                    columns=[ft.DataColumn(ft.Text(c, weight=ft.FontWeight.BOLD)) for c in df.columns[:8]],
                    rows=[
                        ft.DataRow(
                            cells=[ft.DataCell(ft.Text(
                                "" if pd.isna(fila[c]) else str(fila[c]),
                                width=230 if c == "url" else 130,
                                max_lines=2, overflow=ft.TextOverflow.ELLIPSIS,
                            )) for c in df.columns[:8]]
                        )
                        for _, fila in df.head(10).iterrows()
                    ],
                    border=ft.Border.all(1, BORDES),
                    border_radius=10,
                    heading_row_color="#F3F6F3",
                    data_row_min_height=44,
                )
            ]
            page.update()

        async def ejecutar():
            salida.value = "Revisando el CSV y las recetas pendientes…"
            try:
                ruta = await asyncio.to_thread(ejecutar_scraping_cervezas, log=log_en_pagina(salida))
                mostrar_csv(pd.read_csv(ruta))
                actualizar_metricas()
            except Exception as ex:
                salida.value = f"{salida.value}\nError durante el scraping: {ex}"

        async def iniciar(e=None):
            await ejecutar_operacion("scraping", boton, barra, ejecutar)

        if CSV_CRUDO.exists():
            try:
                mostrar_csv(pd.read_csv(CSV_CRUDO))
            except (OSError, ValueError) as ex:
                salida.value = f"No se pudo leer el CSV: {ex}"
        boton.on_click = iniciar
        mostrar_vista(
            "Recolección de recetas",
            "Obtén las recetas desde la fuente y revisa una muestra del archivo generado.",
            [
                tarjeta(
                    ft.Column(
                        [
                            ft.Row(
                                [
                                    ft.Column(
                                        [
                                            ft.Text("Extracción de datos", size=18, weight=ft.FontWeight.BOLD, color=TEXTO),
                                            texto_cuerpo(
                                                "El proceso puede reanudarse usando el CSV existente. "
                                                "Si ya contiene 250 recetas, no vuelve a consultar el sitio."
                                            ),
                                        ],
                                        spacing=8,
                                        expand=True,
                                    ),
                                    ft.Container(
                                        content=ft.Icon(ft.Icons.CLOUD_DOWNLOAD, size=28, color=VERDE_MEDIO),
                                        width=60,
                                        height=60,
                                        alignment=ft.Alignment(0, 0),
                                        bgcolor="#EAF1EC",
                                        border_radius=16,
                                    ),
                                ],
                                vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            ),
                            boton,
                            barra,
                            salida,
                        ],
                        spacing=18,
                    )
                ),
                tarjeta(ft.Column([
                    ft.Text("Vista previa del CSV", size=17, weight=ft.FontWeight.BOLD, color=TEXTO),
                    ft.Row([tabla], scroll=ft.ScrollMode.AUTO),
                ], spacing=12)),
            ],
        )

    def vista_limpieza(e=None):
        salida = ft.Text(color=SECUNDARIO, selectable=True)
        resultado = ft.Text(color=VERDE_MEDIO, weight=ft.FontWeight.BOLD, selectable=True)
        boton = boton_accion("Ejecutar limpieza", ft.Icons.CLEANING_SERVICES, None)

        barra = ft.ProgressBar(visible=False, color=VERDE_ACENTO)
        previa = ft.Column()

        async def ejecutar_limpieza():
            resultado.value = "Limpieza iniciada…"
            salida.value = ""
            try:
                datos, resumen = await asyncio.to_thread(limpiar, log=log_en_pagina(salida))
                resultado.value = (
                    f"Filas: {resumen['filas_crudas']} → {resumen['filas_limpias']}  |  "
                    f"Familias: {resumen['familias_estilo']}  |  "
                    f"Métricas faltantes: {resumen['nulos_metricas']}  |  "
                    f"Outliers: {resumen['recetas_con_outlier']}"
                )
                mostrar_previa(datos)
                actualizar_metricas()
            except Exception as ex:
                resultado.value = f"Error: {ex}"

        def mostrar_previa(datos):
            previa.controls = [
                ft.Text("Vista previa del CSV limpio", weight=ft.FontWeight.BOLD),
                *[ft.Text(f"{fila.titulo} · {fila.estilo}") for fila in datos.head().itertuples()],
            ]

        async def limpiar_datos(e=None):
            await ejecutar_operacion("limpieza", boton, barra, ejecutar_limpieza)

        if CSV_LIMPIO.exists():
            try:
                mostrar_previa(pd.read_csv(CSV_LIMPIO))
            except (OSError, ValueError) as ex:
                resultado.value = f"No se pudo leer el CSV limpio: {ex}"
        boton.on_click = limpiar_datos
        mostrar_vista(
            "Preparación de datos",
            "Normaliza los registros, trata valores faltantes y detecta observaciones atípicas.",
            [
                tarjeta(
                    ft.Column(
                        [
                            ft.Text("Pipeline de limpieza", size=18, weight=ft.FontWeight.BOLD, color=TEXTO),
                            texto_cuerpo("Ejecuta las reglas de preprocesamiento y genera el conjunto limpio para las siguientes etapas."),
                            boton,
                            barra,
                            resultado,
                            previa,
                            ft.Divider(color=BORDES, height=1),
                            salida,
                        ],
                        spacing=15,
                    )
                )
            ],
        )

    def vista_mongo(e=None):
        estado = ft.Text(color=SECUNDARIO, selectable=True)
        detalle = ft.Column(spacing=10)
        boton_cargar = boton_accion("Cargar CSV limpio", ft.Icons.UPLOAD_FILE, None)
        boton_verificar = boton_accion("Verificar colección", ft.Icons.REFRESH, None, primario=False)

        barra = ft.ProgressBar(visible=False, color=VERDE_ACENTO)

        async def consultar(carga):
            estado.value = "Cargando datos en MongoDB…" if carga else "Verificando MongoDB…"
            detalle.controls = []
            page.update()
            try:
                funcion = cargar_y_verificar_mongo if carga else verificar_coleccion
                resultado = await asyncio.to_thread(funcion)
                if resultado["status"] != "ok":
                    raise RuntimeError(resultado["mensaje"])
                estado.value = f"Conexión disponible. Total: {resultado['total_verificado']} documentos."
                if carga:
                    estado.value += (
                        f" Recibidos: {resultado['recibidos']}. Insertados: {resultado['insertados']}. "
                        f"Actualizados: {resultado['actualizados']}. Sin cambios: {resultado['sin_cambios']}."
                    )
                detalle.controls = [
                    texto_cuerpo("Campos: " + ", ".join(resultado["campos"])),
                    texto_cuerpo("Tipos BSON: " + ", ".join(
                        f"{campo.upper()} ({', '.join(tipos)})"
                        for campo, tipos in resultado["tipos_bson"].items()
                    )),
                    texto_cuerpo("Documentos de ejemplo", weight=ft.FontWeight.BOLD),
                    *[
                        ft.Container(
                            ft.Text(str(doc), selectable=True, size=12, color=TEXTO),
                            padding=12, bgcolor="#F5F7F5", border_radius=10,
                        )
                        for doc in resultado["ejemplos"]
                    ],
                ]
                actualizar_metricas()
            except Exception as ex:
                estado.value = f"Error MongoDB: {ex}"

        async def cargar(e=None):
            await ejecutar_operacion("mongo", boton_cargar, barra, lambda: consultar(True))

        async def verificar(e=None):
            await ejecutar_operacion("mongo", boton_verificar, barra, lambda: consultar(False))
        boton_cargar.on_click = cargar
        boton_verificar.on_click = verificar
        mostrar_vista(
            "Almacenamiento MongoDB",
            "Carga el conjunto procesado y valida el contenido de la colección de recetas.",
            [
                tarjeta(
                    ft.Column(
                        [
                            ft.Text("Administración de la colección", size=18, weight=ft.FontWeight.BOLD, color=TEXTO),
                            texto_cuerpo("Base de datos: proyecto_cervezas  ·  Colección: recetas", color=SECUNDARIO),
                            ft.Row([boton_cargar, boton_verificar], wrap=True, spacing=10),
                            barra,
                            estado,
                            ft.Divider(color=BORDES, height=1),
                            detalle,
                        ],
                        spacing=16,
                    )
                )
            ],
        )

    async def vista_grafica(tipo: str):
        revision = revision_vista
        mostrar_vista(tipo, "Cargando datos para la gráfica…", [ft.ProgressBar()])
        try:
            df, fuente = await asyncio.to_thread(cargar_datos)
        except (OSError, ValueError) as ex:
            if revision == revision_vista:
                mostrar_vista(tipo, "Error al leer los datos", [texto_cuerpo(str(ex))])
            return
        if revision != revision_vista:
            return
        if df.empty:
            mostrar_vista(
                tipo,
                "Visualización de las características del conjunto de recetas.",
                [
                    tarjeta(
                        ft.Row(
                            [
                                ft.Icon(ft.Icons.INFO_OUTLINE, color=DORADO, size=26),
                                texto_cuerpo("No hay datos disponibles. Ejecuta la limpieza o carga el CSV limpio en MongoDB.", expand=True),
                            ],
                            spacing=14,
                        )
                    )
                ],
            )
            return

        if tipo.startswith("4."):
            metrica_actual = "ibu"
            imagen = figura_a_imagen(boxplot_por_estilo(df, metrica_actual))
            indicador = ft.Text(
                f"Variable graficada: IBU — {DEFINICIONES_METRICAS['ibu']}",
                size=13,
                color=SECUNDARIO,
            )

            async def actualizar_box(valor):
                imagen_actualizada = figura_a_imagen(boxplot_por_estilo(df, valor))
                imagen.src = imagen_actualizada.src
                indicador.value = f"Variable graficada: {valor.upper()} — {DEFINICIONES_METRICAS[valor]}"
                page.update()

            def seleccionar_metrica(valor):
                async def manejar(e):
                    await actualizar_box(valor)

                return manejar

            selector = ft.Row(
                [
                    ft.Text("Métrica", size=13, weight=ft.FontWeight.BOLD, color=TEXTO),
                    boton_accion("IBU", ft.Icons.BAR_CHART, seleccionar_metrica("ibu"), primario=False),
                    boton_accion("ABV", ft.Icons.BAR_CHART, seleccionar_metrica("abv"), primario=False),
                    boton_accion("SRM", ft.Icons.BAR_CHART, seleccionar_metrica("srm"), primario=False),
                ],
                wrap=True,
                spacing=8,
            )
            controles = [selector, indicador, ft.Container(imagen, height=470)]
            titulo = "Distribución por estilo"
            descripcion = "Compara la variabilidad de IBU, ABV y color entre las familias de cerveza."
        elif tipo.startswith("5."):
            controles = [
                ft.Container(figura_a_imagen(scatter_srm_ibu(df)), height=540),
                texto_cuerpo(
                    f"IBU: {DEFINICIONES_METRICAS['ibu']}  "
                    f"SRM: {DEFINICIONES_METRICAS['srm']}  "
                    "El solapamiento indica que estas variables no separan completamente los estilos.",
                    color=SECUNDARIO,
                ),
            ]
            titulo = "Relación entre color y amargor"
            descripcion = "Explora la distribución de las recetas por SRM e IBU."
        elif tipo.startswith("6."):
            controles = [
                ft.Container(figura_a_imagen(barras_por_estilo(df)), height=540),
                texto_cuerpo(
                    "Las barras permiten identificar familias sobrerrepresentadas y estilos con pocos registros.",
                    color=SECUNDARIO,
                ),
            ]
            titulo = "Recetas por familia"
            descripcion = "Observa cómo se distribuyen las recetas entre los estilos disponibles."
        else:
            controles = [
                ft.Container(figura_a_imagen(heatmap_correlacion(df)), height=520),
                texto_cuerpo(
                    " ".join(
                        f"{nombre.upper()}: {definicion}"
                        for nombre, definicion in DEFINICIONES_METRICAS.items()
                    )
                    + " Correlación: valores cercanos a 1 indican relación positiva fuerte.",
                    color=SECUNDARIO,
                ),
            ]
            titulo = "Mapa de correlaciones"
            descripcion = "Examina la relación entre las principales variables de las recetas."

        mostrar_vista(
            titulo,
            descripcion,
            [tarjeta(ft.Column([texto_cuerpo(f"Fuente: {fuente}", color=SECUNDARIO), *controles], spacing=14))],
        )

    titulos_nav = [
        "Recolección de recetas",
        "Preparación de datos",
        "Almacenamiento MongoDB",
        "Distribución por estilo",
        "Relación entre color y amargor",
        "Recetas por familia",
        "Mapa de correlaciones",
    ]
    descripciones_nav = [
        "Obtener los datos de las recetas",
        "Limpiar y preparar el conjunto",
        "Persistir y verificar registros",
        "Comparar métricas por estilo",
        "Explorar SRM e IBU",
        "Revisar el balance de estilos",
        "Analizar relaciones entre variables",
    ]
    iconos_nav = [
        ft.Icons.CLOUD_DOWNLOAD,
        ft.Icons.CLEANING_SERVICES,
        ft.Icons.STORAGE,
        ft.Icons.BAR_CHART,
        ft.Icons.SCATTER_PLOT,
        ft.Icons.AUTO_GRAPH,
        ft.Icons.GRID_VIEW,
    ]
    opciones = [vista_scraping, vista_limpieza, vista_mongo]
    def estilizar_nav():
        for indice, item in enumerate(elementos_nav):
            activo = indice == indice_activo
            item.bgcolor = "#29463A" if activo else VERDE_OSCURO
            item.content.controls[0].color = "#E6AD57" if activo else "#A9B7AF"
            item.content.controls[1].controls[0].color = BLANCO if activo else "#E1E9E3"
            item.content.controls[1].controls[1].color = "#B8C9BF" if activo else "#85958C"

    async def seleccionar_vista(indice):
        nonlocal indice_activo, revision_vista
        revision_vista += 1
        indice_activo = indice
        estilizar_nav()
        if indice < len(opciones):
            opciones[indice]()
        else:
            await vista_grafica(f"{indice + 1}. {titulos_nav[indice]}")

    def seleccionar_al_pulsar(indice):
        async def manejar(e):
            await seleccionar_vista(indice)

        return manejar

    for indice, (etiqueta, descripcion, icono) in enumerate(
        zip(titulos_nav, descripciones_nav, iconos_nav)
    ):
        elemento = ft.Container(
            content=ft.Row(
                [
                    ft.Icon(icono, size=20, color="#A9B7AF"),
                    ft.Column(
                        [
                            ft.Text(etiqueta, size=13, weight=ft.FontWeight.BOLD, color="#E1E9E3"),
                            ft.Text(descripcion, size=10, color="#85958C"),
                        ],
                        spacing=3,
                        expand=True,
                    ),
                ],
                spacing=12,
            ),
            padding=12,
            border_radius=12,
            bgcolor=VERDE_OSCURO,
            on_click=seleccionar_al_pulsar(indice),
        )
        elementos_nav.append(elemento)

    logo = ft.Container(
        content=ft.Icon(ft.Icons.LOCAL_DRINK, size=23, color=VERDE_OSCURO),
        width=43,
        height=43,
        alignment=ft.Alignment(0, 0),
        bgcolor="#DCE9DF",
        border_radius=14,
    )
    barra_lateral = ft.Container(
        content=ft.Column(
            [
                ft.Row(
                    [
                        logo,
                        ft.Text("BREWLAB", size=17, weight=ft.FontWeight.BOLD, color=BLANCO),
                    ],
                    spacing=11,
                ),
                ft.Container(height=20),
                ft.Text("ESPACIO DE TRABAJO", size=9, weight=ft.FontWeight.BOLD, color="#81938A"),
                ft.Column(elementos_nav, spacing=5),
                ft.Container(expand=True),
                ft.Divider(color="#33483E", height=1),
                ft.Row(
                    [
                        ft.Icon(ft.Icons.CHECK_CIRCLE, size=16, color="#8DB99C"),
                        ft.Column(
                            [
                                ft.Text("Entorno local", size=11, color="#E1E9E3", weight=ft.FontWeight.BOLD),
                                ft.Text("Flet · MongoDB", size=10, color="#85958C"),
                            ],
                            spacing=2,
                        ),
                    ],
                    spacing=9,
                ),
            ],
            spacing=12,
            expand=True,
        ),
        width=255,
        padding=20,
        bgcolor=VERDE_OSCURO,
    )

    encabezado = ft.Row(
        [
            ft.Column(
                [
                    ft.Text("ANÁLISIS DE RECETAS DE CERVEZA", size=10, weight=ft.FontWeight.BOLD, color=VERDE_MEDIO),
                    titulo_vista,
                    descripcion_vista,
                ],
                spacing=4,
                expand=True,
            ),
        ],
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    area_principal = ft.Container(
        content=ft.Column(
            [
                encabezado,
                metricas,
                contenido,
            ],
            spacing=18,
            expand=True,
        ),
        padding=ft.Padding.only(left=30, right=30, top=26, bottom=22),
        expand=True,
    )

    page.add(ft.Row([barra_lateral, area_principal], spacing=0, expand=True))
    estilizar_nav()
    vista_scraping()


if __name__ == "__main__":
    ft.run(main)
