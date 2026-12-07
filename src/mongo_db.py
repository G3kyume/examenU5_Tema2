"""Fase 3: carga y verificacion de los datos limpios en MongoDB."""

from math import isfinite
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
from bson import BSON
from pymongo import MongoClient, UpdateOne, WriteConcern
from pymongo.errors import PyMongoError

from src.limpieza import METRICAS
from src.scraping import _url_valida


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


def validar_registros(df: pd.DataFrame) -> list[dict]:
    requeridos = {"url", "titulo", "estilo", *METRICAS}
    if df.empty or not requeridos.issubset(df.columns):
        raise ValueError("El CSV limpio está vacío o carece de campos obligatorios.")
    registros = []
    urls = set()
    for numero, fila in enumerate(df.to_dict(orient="records"), start=2):
        doc = {clave: _valor_bson(valor) for clave, valor in fila.items()}
        if "_id" in doc:
            raise ValueError("El CSV no debe incluir un identificador BSON _id.")
        for campo in ("url", "titulo", "estilo"):
            if not isinstance(doc[campo], str) or not doc[campo].strip():
                raise ValueError(f"Fila {numero}: campo {campo} vacío o inválido.")
            doc[campo] = doc[campo].strip()
        url = doc["url"]
        if not _url_valida(url) or url in urls:
            raise ValueError(f"Fila {numero}: URL inválida o duplicada ({url}).")
        urls.add(url)
        for campo in METRICAS:
            try:
                valor = float(doc[campo])
                if isinstance(doc[campo], bool) or not isfinite(valor):
                    raise ValueError()
            except (TypeError, ValueError, OverflowError) as error:
                raise ValueError(f"Fila {numero}: {campo.upper()} debe ser numérico y finito.") from error
            doc[campo] = valor
        BSON.encode(doc)
        registros.append(doc)
    return registros


def _verificar(coleccion) -> dict:
    documentos = list(coleccion.find({}, {"_id": 0}).limit(10))
    etapas = [{"$group": {
        "_id": None,
        **{campo: {"$addToSet": {"$type": f"${campo}"}} for campo in METRICAS},
        "campos": {"$addToSet": {"$map": {
            "input": {"$objectToArray": "$$ROOT"}, "as": "campo", "in": "$$campo.k",
        }}},
    }}]
    tipos = next(iter(coleccion.aggregate(etapas)), {})
    campos = {campo for grupo in tipos.get("campos", []) for campo in grupo} - {"_id"}
    return {
        "status": "ok",
        "conexion": "disponible",
        "base": DB_NAME,
        "coleccion": COLLECTION_NAME,
        "total_verificado": coleccion.count_documents({}),
        "campos": sorted(campos),
        "ejemplos": documentos[:3],
        "tipos_bson": {campo: sorted(tipos.get(campo, [])) for campo in METRICAS},
    }


def cargar_y_verificar_mongo(
    ruta_csv: str | Path = CSV_LIMPIO,
    uri: str = MONGO_URI,
    log: Callable = print,
    *,
    sincronizar: bool = False,
) -> dict:
    """Valida y actualiza por URL. La eliminación de obsoletos es explícita."""
    registros = validar_registros(pd.read_csv(ruta_csv, encoding="utf-8"))
    urls = [doc["url"] for doc in registros]
    try:
        with obtener_cliente(uri) as cliente:
            cliente.admin.command("ping")
            coleccion = cliente[DB_NAME].get_collection(
                COLLECTION_NAME, write_concern=WriteConcern(w="majority"),
            )
            conflictos = list(coleccion.aggregate([
                {"$group": {"_id": "$url", "cantidad": {"$sum": 1}}},
                {"$match": {"cantidad": {"$gt": 1}}},
                {"$limit": 10},
            ]))
            if conflictos:
                raise ValueError(f"Conflictos de URL existentes en MongoDB: {conflictos}")
            coleccion.create_index("url", unique=True)
            operaciones = [
                UpdateOne({"url": doc["url"]}, {"$set": doc}, upsert=True)
                for doc in registros
            ]
            resultado = coleccion.bulk_write(operaciones, ordered=False)
            if not resultado.acknowledged or resultado.matched_count + resultado.upserted_count != len(urls):
                raise RuntimeError("MongoDB no confirmó todos los upserts.")
            filtro = {"url": {"$in": urls}}
            if coleccion.count_documents(filtro) != len(urls):
                raise RuntimeError("El conteo verificado no coincide con el lote recibido.")
            eliminados = (
                coleccion.delete_many({"url": {"$nin": urls}}).deleted_count if sincronizar else 0
            )
            verificacion = _verificar(coleccion)
            verificacion.update(
                recibidos=len(registros),
                insertados=resultado.upserted_count,
                actualizados=resultado.modified_count,
                sin_cambios=resultado.matched_count - resultado.modified_count,
                eliminados=eliminados,
            )
            log(f"MongoDB {DB_NAME}.{COLLECTION_NAME}: {len(registros)} recibidos, "
                f"{resultado.upserted_count} insertados, {resultado.modified_count} actualizados, "
                f"{verificacion['total_verificado']} documentos en total.")
            return verificacion
    except PyMongoError as error:
        mensaje = f"MongoDB no confirmó la carga: {error}"
        log(mensaje)
        return {"status": "error", "mensaje": mensaje, "recibidos": len(registros)}


def verificar_coleccion(uri: str = MONGO_URI) -> dict:
    try:
        with obtener_cliente(uri) as cliente:
            cliente.admin.command("ping")
            return _verificar(cliente[DB_NAME][COLLECTION_NAME])
    except PyMongoError as error:
        return {"status": "error", "mensaje": f"No se pudo verificar MongoDB: {error}"}

def obtener_recetas_df(uri: str = MONGO_URI) -> pd.DataFrame:
    cliente = obtener_cliente(uri)
    try:
        cliente.admin.command("ping")
        documentos = list(cliente[DB_NAME][COLLECTION_NAME].find({}, {"_id": 0}))
        return pd.DataFrame(documentos)
    finally:
        cliente.close()


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Carga de recetas en MongoDB")
    parser.add_argument("--sincronizar", action="store_true",
                        help="Elimina los documentos ajenos al CSV después de verificar la carga.")
    args = parser.parse_args()
    resultado = cargar_y_verificar_mongo(sincronizar=args.sincronizar)
    print(resultado)
    raise SystemExit(resultado["status"] != "ok")
