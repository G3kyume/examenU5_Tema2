"""Fase 3: carga y verificacion de los datos limpios en MongoDB."""

from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
from pymongo import MongoClient


RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CSV_LIMPIO = RAIZ_PROYECTO / "data" / "cervezas_limpios.csv"
MONGO_URI = "mongodb://localhost:27017"
DB_NAME = "proyecto_cervezas"
COLLECTION_NAME = "recetas"


def obtener_cliente(uri: str = MONGO_URI) -> MongoClient:
    return MongoClient(uri, serverSelectionTimeoutMS=3000)


def _valor_bson(valor):
    if isinstance(valor, float) and np.isnan(valor):
        return None
    if pd.isna(valor):
        return None
    if isinstance(valor, np.integer):
        return int(valor)
    if isinstance(valor, np.floating):
        return float(valor)
    if isinstance(valor, (bool, np.bool_)):
        return bool(valor)
    return valor


def cargar_y_verificar_mongo(
    ruta_csv: str | Path = CSV_LIMPIO,
    uri: str = MONGO_URI,
    log: Callable = print,
) -> dict:
    """Carga el CSV limpio, reemplazando la coleccion para evitar duplicados."""
    ruta_csv = Path(ruta_csv)
    if not ruta_csv.exists():
        raise FileNotFoundError(f"No existe el CSV limpio: {ruta_csv}")

    df = pd.read_csv(ruta_csv, encoding="utf-8")
    registros = []
    for fila in df.to_dict(orient="records"):
        registros.append({clave: _valor_bson(valor) for clave, valor in fila.items()})

    cliente = obtener_cliente(uri)
    try:
        cliente.admin.command("ping")
        coleccion = cliente[DB_NAME][COLLECTION_NAME]
        eliminados = coleccion.count_documents({})
        coleccion.delete_many({})
        insertados = 0
        if registros:
            resultado = coleccion.insert_many(registros)
            insertados = len(resultado.inserted_ids)
        total = coleccion.count_documents({})
        campos = sorted(set().union(*(doc.keys() for doc in coleccion.find({}, {"_id": 0}).limit(10))))
        ejemplos = list(coleccion.find({}, {"_id": 0}).limit(3))
        log(f"MongoDB: se reemplazaron {eliminados} documentos y se cargaron {insertados}.")
        log(f"Coleccion: {DB_NAME}.{COLLECTION_NAME}; total verificado: {total}.")
        return {
            "status": "ok",
            "eliminados": eliminados,
            "insertados": insertados,
            "total_verificado": total,
            "campos": campos,
            "ejemplos": ejemplos,
        }
    finally:
        cliente.close()


def verificar_coleccion(uri: str = MONGO_URI) -> dict:
    cliente = obtener_cliente(uri)
    try:
        cliente.admin.command("ping")
        coleccion = cliente[DB_NAME][COLLECTION_NAME]
        total = coleccion.count_documents({})
        documentos = list(coleccion.find({}, {"_id": 0}).limit(10))
        campos = sorted(set().union(*(doc.keys() for doc in documentos)))
        ejemplos = documentos[:3]
        return {
            "status": "ok",
            "total_verificado": total,
            "campos": campos,
            "ejemplos": ejemplos,
        }
    finally:
        cliente.close()


def obtener_recetas_df(uri: str = MONGO_URI) -> pd.DataFrame:
    cliente = obtener_cliente(uri)
    try:
        cliente.admin.command("ping")
        documentos = list(cliente[DB_NAME][COLLECTION_NAME].find({}, {"_id": 0}))
        return pd.DataFrame(documentos)
    finally:
        cliente.close()


if __name__ == "__main__":
    print(cargar_y_verificar_mongo())
