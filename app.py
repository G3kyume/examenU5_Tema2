"""Aplicacion Flet de la practica. Ejecutar: python app.py"""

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


def figura_a_imagen(figura) -> ft.Image:
    buffer = BytesIO()
    figura.savefig(buffer, format="png", dpi=120, bbox_inches="tight")
    buffer.seek(0)
    imagen = ft.Image(src=buffer.getvalue(), fit=ft.BoxFit.CONTAIN, expand=True)
    figura.clear()
    return imagen


def cargar_datos() -> pd.DataFrame:
    try:
        df = obtener_recetas_df()
        if not df.empty:
            return df
    except Exception:
        pass
    if CSV_LIMPIO.exists():
        return pd.read_csv(CSV_LIMPIO)
    return pd.DataFrame()


def main(page: ft.Page):
    page.title = "Recetas de Cerveza"
    page.padding = 10
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window.width = 1200
    page.window.height = 760

    titulo = ft.Text("Analisis de recetas de cerveza", size=24, weight=ft.FontWeight.BOLD)
    glosario = ft.Text(
        " | ".join(f"{nombre.upper()}: {definicion}" for nombre, definicion in DEFINICIONES_METRICAS.items()),
        size=12,
    )
    contenido = ft.Column(expand=True, scroll=ft.ScrollMode.AUTO)

    def vista_texto(titulo_vista: str, elementos):
        contenido.controls = [ft.Text(titulo_vista, size=20, weight=ft.FontWeight.BOLD), *elementos]
        page.update()

    def vista_scraping(e=None):
        salida = ft.Text()
        barra = ft.ProgressBar(visible=False)
        tabla = ft.Column(scroll=ft.ScrollMode.AUTO)
        boton = ft.Button("Generar o reanudar 250 recetas")

        def actualizar_log(mensaje):
            salida.value = f"{salida.value}\n{mensaje}" if salida.value else mensaje
            page.update()

        def mostrar_csv(df):
            tabla.controls = [ft.DataTable(
                columns=[ft.DataColumn(ft.Text(c)) for c in df.columns[:8]],
                rows=[
                    ft.DataRow(cells=[
                        ft.DataCell(ft.Text(str(fila[c])[:40]))
                        for c in df.columns[:8]
                    ])
                    for _, fila in df.head(10).iterrows()
                ],
            )]
            page.update()

        def ejecutar():
            try:
                ruta = ejecutar_scraping_cervezas(log=actualizar_log)
                df = pd.read_csv(ruta)
                mostrar_csv(df)
                actualizar_log(f"Scraping terminado: {len(df)} recetas en {ruta.name}.")
            except Exception as ex:
                actualizar_log(f"Error durante el scraping: {ex}")
            finally:
                barra.visible = False
                boton.disabled = False
                page.update()

        def iniciar(e=None):
            if CSV_CRUDO.exists():
                df_existente = pd.read_csv(CSV_CRUDO)
                if len(df_existente) == 250:
                    salida.value = (
                        "El CSV ya contiene 250 recetas; "
                        "se muestra el archivo existente sin repetir las solicitudes al sitio."
                    )
                    mostrar_csv(df_existente)
                    page.update()
                    return

            boton.disabled = True
            barra.visible = True
            if CSV_CRUDO.exists() and len(df_existente) > 250:
                salida.value = (
                    f"El CSV tiene {len(df_existente)} filas; se ajustara al limite "
                    "de 250 recetas sin volver a descargar datos."
                )
            else:
                salida.value = (
                    "Scraping iniciado. Puede tardar varios minutos; "
                    "el progreso aparecerá aquí."
                )
            page.update()
            page.run_thread(ejecutar)

        boton.on_click = iniciar
        vista_texto("1. Scraping / Generar CSV", [
            ft.Text("El CSV existente se reutiliza si ya tiene las 250 recetas."),
            boton,
            barra,
            salida,
            tabla,
        ])

    def vista_limpieza(e=None):
        salida = ft.Text()
        resultado = ft.Text()
        boton = ft.Button("Ejecutar limpieza")

        def ejecutar_limpieza():
            try:
                def registrar(mensaje):
                    salida.value = f"{salida.value}\n{mensaje}" if salida.value else mensaje
                    page.update()

                _, resumen = limpiar(log=registrar)
                resultado.value = (
                    f"Filas: {resumen['filas_crudas']} -> {resumen['filas_limpias']}  |  "
                    f"Familias: {resumen['familias_estilo']}  |  "
                    f"Nulos despues: {resumen['nulos_despues']}  |  "
                    f"Outliers: {resumen['recetas_con_outlier']}"
                )
            except Exception as ex:
                resultado.value = f"Error: {ex}"
            finally:
                boton.disabled = False
                page.update()

        def limpiar_datos(e=None):
            boton.disabled = True
            resultado.value = "Limpieza iniciada..."
            salida.value = ""
            page.update()
            page.run_thread(ejecutar_limpieza)

        boton.on_click = limpiar_datos
        vista_texto("2. Limpieza de datos", [
            boton,
            resultado,
            salida,
        ])

    def vista_mongo(e=None):
        estado = ft.Text()
        detalle = ft.Column()
        boton_cargar = ft.Button("Cargar CSV limpio")
        boton_verificar = ft.Button("Verificar coleccion")

        def cargar_en_segundo_plano():
            try:
                resultado = cargar_y_verificar_mongo()
                estado.value = (
                    f"Total: {resultado['total_verificado']} documentos; "
                    f"insertados: {resultado['insertados']}"
                )
                detalle.controls = [
                    ft.Text("Campos: " + ", ".join(resultado["campos"])),
                    ft.Text("Ejemplos:"),
                    *[ft.Container(ft.Text(str(doc), selectable=True), padding=8,
                                   bgcolor=ft.Colors.with_opacity(0.05, ft.Colors.BLUE)) 
                      for doc in resultado["ejemplos"]],
                ]
            except Exception as ex:
                estado.value = f"Error MongoDB: {ex}"
                detalle.controls = [ft.Text("Inicie Docker Desktop y: docker compose up -d")]
            finally:
                boton_cargar.disabled = False
                page.update()

        def cargar(e=None):
            boton_cargar.disabled = True
            estado.value = "Cargando datos en MongoDB..."
            page.update()
            page.run_thread(cargar_en_segundo_plano)

        def verificar_en_segundo_plano():
            try:
                resultado = verificar_coleccion()
                estado.value = f"Verificacion: {resultado['total_verificado']} documentos"
                detalle.controls = [ft.Text("Campos: " + ", ".join(resultado["campos"]))]
            except Exception as ex:
                estado.value = f"Error MongoDB: {ex}"
            finally:
                boton_verificar.disabled = False
                page.update()

        def verificar(e=None):
            boton_verificar.disabled = True
            estado.value = "Verificando MongoDB..."
            page.update()
            page.run_thread(verificar_en_segundo_plano)

        boton_cargar.on_click = cargar
        boton_verificar.on_click = verificar
        vista_texto("3. MongoDB", [
            ft.Row([
                boton_cargar,
                boton_verificar,
            ]),
            estado,
            detalle,
        ])

    def vista_grafica(tipo: str):
        df = cargar_datos()
        if df.empty:
            vista_texto(tipo, [ft.Text("No hay datos. Ejecute limpieza y MongoDB primero.")])
            return

        if tipo.startswith("4."):
            metrica_actual = "ibu"
            imagen = figura_a_imagen(boxplot_por_estilo(df, metrica_actual))
            indicador = ft.Text("Variable graficada: IBU")
            contenedor = ft.Column([imagen])

            def actualizar_box(valor):
                imagen_actualizada = figura_a_imagen(boxplot_por_estilo(df, valor))
                imagen.src = imagen_actualizada.src
                indicador.value = (
                    f"Variable graficada: {valor.upper()} - "
                    f"{DEFINICIONES_METRICAS[valor]}"
                )
                page.update()

            selector = ft.Row([
                ft.Text("Variable:"),
                ft.Button("IBU", on_click=lambda e: actualizar_box("ibu")),
                ft.Button("ABV", on_click=lambda e: actualizar_box("abv")),
                ft.Button("SRM", on_click=lambda e: actualizar_box("srm")),
            ])
            indicador.value = (
                f"Variable graficada: IBU - {DEFINICIONES_METRICAS['ibu']}"
            )
            vista_texto(tipo, [selector, indicador, contenedor])
        elif tipo.startswith("5."):
            vista_texto(tipo, [figura_a_imagen(scatter_srm_ibu(df)),
                               ft.Text(
                                   f"IBU: {DEFINICIONES_METRICAS['ibu']} "
                                   f"SRM: {DEFINICIONES_METRICAS['srm']} "
                                   "Interpretacion: el solapamiento indica que estas variables no separan completamente los estilos."
                               )])
        elif tipo.startswith("6."):
            vista_texto(tipo, [figura_a_imagen(barras_por_estilo(df)),
                               ft.Text("Interpretacion: las barras detectan familias sobresimuladas y estilos con pocos registros.")])
        else:
            vista_texto(tipo, [figura_a_imagen(heatmap_correlacion(df)),
                               ft.Text(
                                   " | ".join(
                                       f"{nombre.upper()}: {definicion}"
                                       for nombre, definicion in DEFINICIONES_METRICAS.items()
                                   )
                                   + " Correlacion: valores cercanos a 1 indican relacion positiva fuerte."
                               )])

    destinos = [
        ft.NavigationRailDestination(icon=ft.Icons.UPLOAD_FILE, label="Scraping"),
        ft.NavigationRailDestination(icon=ft.Icons.CLEANING_SERVICES, label="Limpieza"),
        ft.NavigationRailDestination(icon=ft.Icons.STORAGE, label="MongoDB"),
        ft.NavigationRailDestination(icon=ft.Icons.BAR_CHART, label="Boxplots"),
        ft.NavigationRailDestination(icon=ft.Icons.SCATTER_PLOT, label="SRM vs IBU"),
        ft.NavigationRailDestination(icon=ft.Icons.BAR_CHART, label="Cantidades"),
        ft.NavigationRailDestination(icon=ft.Icons.GRID_VIEW, label="Correlacion"),
    ]

    def cambiar(e):
        opciones = [
            vista_scraping,
            vista_limpieza,
            vista_mongo,
            lambda _: vista_grafica("4. Boxplots de IBU, ABV y SRM"),
            lambda _: vista_grafica("5. Separabilidad: SRM vs IBU"),
            lambda _: vista_grafica("6. Cantidad de recetas por estilo"),
            lambda _: vista_grafica("7. Mapa de correlacion"),
        ]
        opciones[e.control.selected_index](e)

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=180,
        destinations=destinos,
        on_change=cambiar,
    )

    page.add(ft.Row([rail, ft.Column([titulo, glosario, contenido], expand=True)], expand=True))
    vista_scraping()


if __name__ == "__main__":
    ft.run(main)
