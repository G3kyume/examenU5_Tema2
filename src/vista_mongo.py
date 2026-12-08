import flet as ft
import json
from src.mongo_db import cargar_y_verificar_mongo, verificar_coleccion, CSV_LIMPIO, MONGO_URI


def construir_vista_mongo():
    txt_ruta = ft.TextField(
        label="Ruta del CSV limpio",
        value=str(CSV_LIMPIO),
        width=320
    )
    txt_uri = ft.TextField(
        label="URI de conexión MongoDB",
        value=MONGO_URI,
        width=320
    )

    lbl_estado = ft.Text("Listo para conectar a proyecto_cervezas.recetas", size=14, weight=ft.FontWeight.BOLD)
    lbl_metricas = ft.Text("", size=13)
    txt_ejemplos = ft.TextField(
        label="Documentos de ejemplo en MongoDB (máx. 3)",
        multiline=True,
        read_only=True,
        min_lines=12,
        max_lines=16,
        width=700,
        text_style=ft.TextStyle(font_family="monospace", size=12)
    )

    def mostrar_resultado(resultado: dict, accion: str, page: ft.Page):
        if resultado["status"] == "ok":
            lbl_estado.value = f"{accion} exitosa en {resultado['base']}.{resultado['coleccion']}"
            lbl_estado.color = ft.Colors.GREEN
            lbl_metricas.value = (
                f"Total de documentos verificados: {resultado['total_verificado']} | "
                f"Campos ({len(resultado['campos'])}): {', '.join(resultado['campos'])}"
            )
            txt_ejemplos.value = json.dumps(resultado["ejemplos"], indent=2, ensure_ascii=False, default=str)
        else:
            lbl_estado.value = f"Error: {resultado['mensaje']}"
            lbl_estado.color = ft.Colors.RED
            lbl_metricas.value = ""
            txt_ejemplos.value = ""
        page.update()

    def on_cargar(e):
        lbl_estado.value = "Cargando datos en MongoDB..."
        lbl_estado.color = ft.Colors.BLUE
        e.page.update()
        try:
            res = cargar_y_verificar_mongo(txt_ruta.value.strip(), txt_uri.value.strip())
        except (OSError, ValueError) as error:
            res = {"status": "error", "mensaje": str(error)}
        mostrar_resultado(res, "Carga", e.page)

    def on_verificar(e):
        lbl_estado.value = "Consultando colección..."
        lbl_estado.color = ft.Colors.BLUE
        e.page.update()
        res = verificar_coleccion(txt_uri.value.strip())
        mostrar_resultado(res, "Verificación", e.page)

    btn_cargar = ft.ElevatedButton(
        "Cargar CSV a MongoDB",
        icon=ft.Icons.UPLOAD_FILE,
        on_click=on_cargar
    )
    btn_verificar = ft.OutlinedButton(
        "Verificar Colección",
        icon=ft.Icons.FACT_CHECK,
        on_click=on_verificar
    )

    return ft.Column(
        controls=[
            ft.Text("Fase 3: Almacenamiento en MongoDB", size=22, weight=ft.FontWeight.BOLD),
            ft.Row([txt_ruta, txt_uri]),
            ft.Row([btn_cargar, btn_verificar]),
            ft.Divider(),
            lbl_estado,
            lbl_metricas,
            txt_ejemplos
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO
    )