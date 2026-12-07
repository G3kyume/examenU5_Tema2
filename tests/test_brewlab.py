"""Pruebas de BrewLab con archivos temporales y HTTP simulado."""

import ast
import csv
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import requests

from src import graficas, limpieza, mongo_db, scraping


def respuesta(html="", codigo=200, headers=None):
    r = requests.Response()
    r.status_code = codigo
    r._content = html.encode("utf-8")
    r._content_consumed = True
    r.encoding = "utf-8"
    r.headers.update(headers or {})
    return r


def listado(*ids):
    return "<table>" + "".join(
        f'<tr><td><a href="/homebrew/recipe/view/{i}/demo">R{i}</a></td>'
        '<td><a href="/styles/ipa">IPA</a></td></tr>' for i in ids
    ) + "</table>"


class ScrapingTest(unittest.TestCase):
    def test_csv_academico_y_sin_red(self):
        ruta = scraping.CSV_CRUDO
        antes = hashlib.sha256(ruta.read_bytes()).digest()
        with ruta.open(encoding="utf-8-sig", newline="") as archivo:
            lector = csv.DictReader(archivo)
            self.assertEqual(lector.fieldnames, scraping.COLUMNAS)
            filas = list(lector)
        self.assertEqual(len(filas), 250)
        self.assertEqual(len(scraping.cargar_urls_procesadas(ruta)), 250)
        with patch.object(scraping, "crear_sesion") as sesion:
            scraping.ejecutar_scraping_cervezas(archivo_salida=ruta, log=lambda _: None)
            sesion.assert_not_called()
        self.assertEqual(hashlib.sha256(ruta.read_bytes()).digest(), antes)

    def test_regex_de_ficha(self):
        ficha = scraping.extraer_campos_receta(
            "<h1>IPA</h1> All Grain Style: IPA Boil Time: +60 min "
            "Original Gravity: +1.062 SG Final Gravity: 3.5 °P ABV (standard): -5.0 % "
            "IBU (tinseth): −35.5 SRM (morey): 12 EBC Batch Size: 5.75 gallons "
            "Efficiency: +70% Fermentation Temp: -4 °C",
            {"url": "https://example.com/ipa"},
        )
        esperado = {
            "og": "Original Gravity: +1.062 SG", "fg": "Final Gravity: 3.5 °P",
            "abv": "ABV (standard): -5.0 %", "ibu": "IBU (tinseth): −35.5",
            "srm": "SRM (morey): 12 EBC", "tiempo_hervor": "Boil Time: +60 min",
            "tamano_lote": "Batch Size: 5.75 gallons", "eficiencia": "Efficiency: +70%",
            "temp_fermentacion": "Fermentation Temp: -4 °C",
            "estilo": "IPA", "metodo_coccion": "All Grain",
        }
        self.assertEqual({c: ficha[c] for c in esperado}, esperado)

    def test_reanuda_y_amplia_paginacion_ante_fallos(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal) / "crudo.csv"
            with ruta.open("w", newline="", encoding="utf-8") as archivo:
                escritor = csv.DictWriter(archivo, fieldnames=scraping.COLUMNAS)
                escritor.writeheader()
                escritor.writerow({"url": scraping.URL_BASE + "/homebrew/recipe/view/1/demo",
                                  "titulo": "Conservada", "ibu": "IBU (tinseth): 15"})
            prefijo = ruta.read_bytes()
            mensajes = []
            with patch.object(scraping, "crear_sesion") as fabrica, patch.object(scraping.time, "sleep"):
                sesion = fabrica.return_value.__enter__.return_value
                sesion.get.side_effect = [
                    respuesta(listado(1, 2, 3)), respuesta(codigo=404),
                    respuesta("<h1>Ficha incompleta</h1>"), respuesta(listado(4, 5)),
                    respuesta("<h1>Nueva</h1> IBU (tinseth): -1"),
                ]
                scraping.ejecutar_scraping_cervezas(1, 2, ruta, mensajes.append, paginas_extra=1)
            self.assertTrue(ruta.read_bytes().startswith(prefijo))
            self.assertEqual(len(scraping.cargar_urls_procesadas(ruta)), 2)
            self.assertEqual(sesion.get.call_count, 5)
            self.assertIn("errores: 2", mensajes[-1])
            self.assertIn("duplicados: 1", mensajes[-1])

    def test_http_limite_y_red(self):
        sesion = MagicMock()
        sesion.get.side_effect = [
            respuesta(codigo=429, headers={"Retry-After": "60"}),
            requests.Timeout("sin respuesta"), respuesta("<html>OK</html>"),
        ]
        with patch.object(scraping.time, "sleep") as dormir:
            r, usada = scraping.peticion_segura(sesion, "https://example.com", log=lambda _: None)
        self.assertEqual(r.status_code, 200)
        self.assertIs(usada, sesion)
        self.assertEqual([c.args[0] for c in dormir.call_args_list], [60, 30])

    def test_403_detiene_y_cierra(self):
        with tempfile.TemporaryDirectory() as temporal, patch.object(scraping, "crear_sesion") as fabrica:
            sesion = fabrica.return_value.__enter__.return_value
            sesion.get.return_value = respuesta(codigo=403)
            mensajes = []
            scraping.ejecutar_scraping_cervezas(
                paginas=1, archivo_salida=Path(temporal) / "crudo.csv", log=mensajes.append,
            )
            self.assertIn("parcial", mensajes[-1])
            self.assertIn("403", mensajes[-1])
            self.assertFalse((Path(temporal) / "crudo.csv").exists())
            sesion.get.assert_called_once()
            fabrica.return_value.__exit__.assert_called_once()


class LimpiezaTest(unittest.TestCase):
    def test_numeros_y_unidades(self):
        textos = ["IBU: 35.5", "IBU: -35.5", "ABV: -5.0%", "ABV: 6.5%",
                  "Original Gravity: 1.062 SG", "Final Gravity: 3.5 °P",
                  "Batch Size: +.5 liters", "IBU: -1,5", "IBU 123", "1.2.3", ""]
        valores = limpieza._numero(pd.Series(textos))
        self.assertEqual(valores[:8].tolist(), [35.5, -35.5, -5, 6.5, 1.062, 3.5, 0.5, -1.5])
        self.assertTrue(valores[8:].isna().all())
        fila = dict.fromkeys(scraping.COLUMNAS)
        fila.update({"og": textos[4], "fg": textos[5], "abv": textos[2], "ibu": textos[1],
                     "srm": "SRM (EBC): 19.7", "tamano_lote": "Batch Size: 2 gallons",
                     "temp_fermentacion": "Fermentation Temp: 68 °F"})
        registro = limpieza.Registro(lambda _: None)
        df = limpieza.convertir_a_numerico(pd.DataFrame([fila]), registro)
        self.assertEqual(df.loc[0, ["og", "fg", "srm", "tamano_lote_l", "temp_fermentacion_c"]].tolist(),
                         [1.062, 1.014, 10, 7.57, 20])
        validado = limpieza.invalidar_rangos(df, registro)
        self.assertTrue(validado.loc[0, ["abv", "ibu"]].isna().all())

    def test_imputacion_y_atipicos(self):
        self.assertEqual(limpieza.familia_estilo("Belgian IPA"), "IPA")
        reg = limpieza.Registro(lambda _: None)
        filas = pd.DataFrame([
            {"url": str(i), "titulo": str(i), "estilo_original": estilo, "estilo": estilo,
             "og": 1.05, "fg": 1.01, "abv": 5, "ibu": ibu, "srm": 5, "levadura": None,
             "tiempo_hervor_min": 60, "tamano_lote_l": 20, "eficiencia_pct": 75,
             "temp_fermentacion_c": 20}
            for i, (estilo, ibu) in enumerate([("IPA", 10)] * 5 + [("IPA", 100), ("IPA", None), ("Sour", None)])
        ])
        duplicado = pd.concat([filas, filas.iloc[[0]]], ignore_index=True)
        sin_duplicado = limpieza.eliminar_duplicados(duplicado, reg)
        self.assertEqual(len(sin_duplicado), 8)
        df = limpieza.tratar_faltantes(sin_duplicado, reg)
        self.assertEqual(df["ibu"].iloc[-2:].tolist(), [10, 10])
        df, detalle = limpieza.detectar_outliers(df, reg)
        self.assertEqual(len(detalle), 1)
        self.assertTrue(df["es_outlier"].iloc[5])
        self.assertTrue(pd.isna(df["es_outlier"].iloc[-1]))

    def test_plato_negativo_no_se_redondea_a_una_gravedad_valida(self):
        fila = dict.fromkeys(scraping.COLUMNAS)
        fila["og"] = "Original Gravity: -0.01 °P"
        fila["fg"] = "Final Gravity: -1.5 °P"
        reg = limpieza.Registro(lambda _: None)
        df = limpieza.convertir_a_numerico(pd.DataFrame([fila]), reg)
        self.assertEqual(df.loc[0, ["og", "fg"]].tolist(), [-0.01, -1.5])
        self.assertTrue(limpieza.invalidar_rangos(df, reg)[["og", "fg"]].isna().all().all())
    def test_regresion_sin_escribir_archivos_originales(self):
        with tempfile.TemporaryDirectory() as temporal:
            ruta = Path(temporal)
            entrada = ruta / "entrada.csv"
            pd.read_csv(limpieza.CSV_CRUDO).to_csv(entrada, index=False, encoding="utf-8-sig")
            df, resumen = limpieza.limpiar(
                entrada=entrada,
                salida=ruta / "limpio.csv",
                reporte=ruta / "reglas.md",
                log=lambda _: None,
            )
            self.assertEqual(resumen["filas_crudas"], 250)
            self.assertEqual(resumen["filas_eliminadas"], 9)
            self.assertEqual(resumen["familias_estilo"], 14)
            self.assertEqual(resumen["recetas_con_outlier"], 51)
            self.assertEqual(resumen["recetas_no_evaluadas"], 3)
            self.assertEqual(len(df), 241)
            self.assertFalse(df[limpieza.METRICAS].isna().any().any())
            self.assertIn("Título y estilo original repetidos", (ruta / "reglas.md").read_text("utf-8"))


class GraficasTest(unittest.TestCase):
    def test_seis_figuras_y_datos_incompletos(self):
        funciones = [lambda df, m=m: graficas.boxplot_por_estilo(df, m) for m in graficas.METRICAS]
        funciones += [graficas.scatter_srm_ibu, graficas.barras_por_estilo, graficas.heatmap_correlacion]
        limpio = pd.read_csv(limpieza.CSV_LIMPIO)
        invalido = pd.DataFrame({"estilo": ["Sour"], "srm": ["inválido"]})
        for df in (limpio, pd.DataFrame(), invalido):
            for funcion in funciones:
                figura = funcion(df)
                with BytesIO() as archivo:
                    figura.savefig(archivo, format="png")
                    self.assertTrue(archivo.getvalue().startswith(b"\x89PNG"))
                self.assertTrue(figura.axes[0].get_title())
                figura.clear()
        fig = graficas.scatter_srm_ibu(limpio)
        ax = fig.axes[0]
        self.assertTrue(ax.get_xlabel().startswith("SRM"))
        self.assertTrue(ax.get_ylabel().startswith("IBU"))
        self.assertEqual(len(ax.get_legend().texts), limpio["estilo"].nunique())
        fig.clear()


class MongoTest(unittest.TestCase):
    def test_valida_antes_de_conectar(self):
        df = pd.read_csv(limpieza.CSV_LIMPIO).head(2)
        registros = mongo_db.validar_registros(df)
        self.assertTrue(all(isinstance(registros[0][metrica], float) for metrica in limpieza.METRICAS))
        invalido = df.copy()
        invalido["abv"] = "inválido"
        with self.assertRaisesRegex(ValueError, "ABV"):
            mongo_db.validar_registros(invalido)
        with tempfile.TemporaryDirectory() as temporal, patch.object(mongo_db, "obtener_cliente") as cliente:
            ruta = Path(temporal) / "duplicados.csv"
            pd.concat([df, df]).to_csv(ruta, index=False)
            with self.assertRaisesRegex(ValueError, "duplicada"):
                mongo_db.cargar_y_verificar_mongo(ruta)
            cliente.assert_not_called()

    def test_conflicto_existente_impide_escritura(self):
        with patch.object(mongo_db, "obtener_cliente") as fabrica:
            coleccion = fabrica.return_value.__enter__.return_value.__getitem__.return_value.get_collection.return_value
            coleccion.aggregate.return_value = [{"_id": "https://example.com", "cantidad": 2}]
            with self.assertRaisesRegex(ValueError, "Conflictos"):
                mongo_db.cargar_y_verificar_mongo()
            coleccion.create_index.assert_not_called()
            coleccion.bulk_write.assert_not_called()
            coleccion.delete_many.assert_not_called()

    def test_upserts_sin_borrado(self):
        with patch.object(mongo_db, "obtener_cliente") as fabrica:
            coleccion = fabrica.return_value.__enter__.return_value.__getitem__.return_value.get_collection.return_value
            coleccion.aggregate.side_effect = [[], []]
            coleccion.bulk_write.return_value.matched_count = 0
            coleccion.bulk_write.return_value.upserted_count = 241
            coleccion.bulk_write.return_value.modified_count = 0
            coleccion.count_documents.return_value = 241
            resultado = mongo_db.cargar_y_verificar_mongo(log=lambda _: None)
            operaciones = coleccion.bulk_write.call_args.args[0]
            self.assertEqual(len({op._filter["url"] for op in operaciones}), 241)
            self.assertTrue(all(op._upsert for op in operaciones))
            self.assertEqual(resultado["insertados"], 241)
            coleccion.delete_many.assert_not_called()

    def test_mongo_no_disponible(self):
        from pymongo.errors import ServerSelectionTimeoutError

        with patch.object(mongo_db, "obtener_cliente") as fabrica:
            cliente = fabrica.return_value.__enter__.return_value
            cliente.admin.command.side_effect = ServerSelectionTimeoutError("servidor inaccesible")
            carga = mongo_db.cargar_y_verificar_mongo(log=lambda _: None)
            verificacion = mongo_db.verificar_coleccion()
            self.assertEqual(carga["status"], "error")
            self.assertEqual(verificacion["status"], "error")
            cliente.__getitem__.assert_not_called()
    @unittest.skipUnless(os.getenv("BREWLAB_MONGO_PRUEBAS"), "Indica la URI de una instancia de prueba")
    def test_mongo_real(self):
        from uuid import uuid4

        uri = os.environ["BREWLAB_MONGO_PRUEBAS"]
        nombre = f"brewlab_prueba_{uuid4().hex}"
        with patch.object(mongo_db, "DB_NAME", nombre), mongo_db.obtener_cliente(uri) as cliente:
            try:
                primera = mongo_db.cargar_y_verificar_mongo(uri=uri, log=lambda _: None)
                segunda = mongo_db.cargar_y_verificar_mongo(uri=uri, log=lambda _: None)
                self.assertEqual(primera["insertados"], 241, primera)
                self.assertEqual(segunda["insertados"], 0)
                self.assertEqual(segunda["sin_cambios"], 241)
                self.assertEqual(segunda["total_verificado"], 241)
                self.assertTrue(all(tipos == ["double"] for tipos in segunda["tipos_bson"].values()))
                coleccion = cliente[nombre][mongo_db.COLLECTION_NAME]
                coleccion.insert_one({"url": "https://example.com/obsoleta"})
                with tempfile.TemporaryDirectory() as temporal:
                    ruta = Path(temporal) / "actualizado.csv"
                    df = pd.read_csv(limpieza.CSV_LIMPIO)
                    df.loc[0, "ibu"] += 1
                    df.to_csv(ruta, index=False)
                    tercera = mongo_db.cargar_y_verificar_mongo(ruta, uri=uri, log=lambda _: None)
                    self.assertEqual(tercera["actualizados"], 1)
                    self.assertEqual(tercera["total_verificado"], 242)
                    sincronizada = mongo_db.cargar_y_verificar_mongo(
                        ruta, uri=uri, sincronizar=True, log=lambda _: None,
                    )
                    self.assertEqual(sincronizada["eliminados"], 1)
                    self.assertEqual(sincronizada["total_verificado"], 241)
            finally:
                cliente.drop_database(nombre)


class EntornoTest(unittest.TestCase):
    def test_sintaxis(self):
        raiz = limpieza.RAIZ_PROYECTO
        for archivo in [raiz / "app.py", *raiz.glob("src/**/*.py"), *raiz.glob("tests/**/*.py")]:
            ast.parse(archivo.read_text("utf-8"), filename=str(archivo))

    def test_respaldo_csv_de_brewlab(self):
        import app

        with patch.object(app, "obtener_recetas_df", return_value=pd.DataFrame()):
            datos, fuente = app.cargar_datos()
            self.assertEqual(fuente, "CSV limpio")
            self.assertEqual(len(datos), 241)
        with tempfile.TemporaryDirectory() as temporal:
            with patch.object(app, "CSV_LIMPIO", Path(temporal) / "no-existe.csv"):
                with patch.object(app, "obtener_recetas_df", return_value=pd.DataFrame()):
                    datos, fuente = app.cargar_datos()
                    self.assertTrue(datos.empty)
                    self.assertEqual(fuente, "")
    def test_dependencias(self):
        subprocess.run([sys.executable, "-m", "pip", "check"], check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()

