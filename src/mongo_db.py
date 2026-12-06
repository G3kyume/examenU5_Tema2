import pandas as pd
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import pprint

DEFAULT_URI = "mongodb://localhost:27017/"
DEFAULT_DB = "proyecto_cervezas"
DEFAULT_COLLECTION = "recetas"
DEFAULT_CSV = "data/cervezas_limpios.csv"


def conectar_coleccion(uri: str = DEFAULT_URI, db_name: str = DEFAULT_DB, col_name: str = DEFAULT_COLLECTION):
    client = MongoClient(uri, serverSelectionTimeoutMS=5000)
    client.admin.command("ping")
    return client, client[db_name][col_name]


def cargar_y_verificar_mongo(ruta_csv: str = DEFAULT_CSV, uri: str = DEFAULT_URI):
    try:
        client, coleccion = conectar_coleccion(uri)

        # 1. Leer CSV limpio generado en Fase 2
        df = pd.read_csv(ruta_csv)

        # 2. Asegurar tipos numéricos en minúsculas (según reglas_limpieza.md)
        cols_numericas = [
            "og", "fg", "abv", "ibu", "srm",
            "tiempo_hervor_min", "tamano_lote_l", "eficiencia_pct", "temp_fermentacion_c"
        ]
        for col in cols_numericas:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # Convertir NaN de pandas a None (null en BSON/MongoDB)
        df_limpio = df.where(pd.notnull(df), None)
        documentos = df_limpio.to_dict(orient="records")

        if not documentos:
            return {"status": "error", "mensaje": "El archivo CSV limpio está vacío."}

        # 3. Limpiar colección previa e insertar
        coleccion.delete_many({})
        resultado = coleccion.insert_many(documentos)

        # 4. Verificación requerida: conteo, campos y 3 documentos de ejemplo
        resumen = verificar_coleccion(uri)
        resumen["insertados"] = len(resultado.inserted_ids)
        return resumen

    except FileNotFoundError:
        return {"status": "error", "mensaje": f"No se encontró el archivo: {ruta_csv}"}
    except ConnectionFailure:
        return {"status": "error", "mensaje": "No se pudo conectar a MongoDB. Ejecuta: docker compose up -d"}
    except Exception as e:
        return {"status": "error", "mensaje": str(e)}


def verificar_coleccion(uri: str = DEFAULT_URI):
    try:
        _, coleccion = conectar_coleccion(uri)
        total_docs = coleccion.count_documents({})
        ejemplos = list(coleccion.find({}, {"_id": 0}).limit(3))
        campos = list(ejemplos[0].keys()) if ejemplos else []

        return {
            "status": "ok",
            "base_datos": DEFAULT_DB,
            "coleccion": DEFAULT_COLLECTION,
            "total_verificado": total_docs,
            "campos": campos,
            "ejemplos": ejemplos
        }
    except Exception as e:
        return {"status": "error", "mensaje": str(e)}


def obtener_recetas_df(uri: str = DEFAULT_URI) -> pd.DataFrame:
    """Función auxiliar para que Fase 4 (src/graficas.py) lea directo desde MongoDB."""
    _, coleccion = conectar_coleccion(uri)
    datos = list(coleccion.find({}, {"_id": 0}))
    return pd.DataFrame(datos)


if __name__ == "__main__":
    res = cargar_y_verificar_mongo()
    pprint.pprint(res)