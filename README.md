# BrewLab · Análisis de recetas de cerveza

Proyecto del examen de la Unidad 5. BrewLab reúne cuatro fases para describir las diferencias entre familias de cerveza en gravedad original y final (OG y FG), volumen de alcohol (ABV), amargor (IBU) e intensidad del color (SRM).

Usa Python, Flet, Requests, Beautiful Soup, lxml, Pandas, NumPy, Matplotlib, MongoDB con PyMongo y Jupyter. Docker Compose permite ejecutar un servidor local opcional.

## Estructura

| Ruta | Contenido |
|---|---|
| `app.py` | BrewLab, carga de CSV y sus siete vistas |
| `src/` | Extracción, limpieza, carga MongoDB y gráficas (`src/graficas/`, un archivo por gráfica) |
| `data/` | CSV de origen y CSV limpio de la entrega |
| `entrega.ipynb` | Reglas, resultados y gráficas ejecutadas |
| `docs/` | Documentación, informe, entregables y capturas |
| `tests/` | Pruebas automatizadas con HTTP simulado y MongoDB opcional |

## Instalación y ejecución

Desde la raíz del proyecto en PowerShell, con Python 3.11 disponible:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe app.py
```

Al abrir, la primera vista no muestra ni procesa datos. Pulsa **Generar recetas** para cargar `data/cervezas.csv` y continuar desde la interfaz con la limpieza, las gráficas y la carga a MongoDB. La interfaz no inicia scraping ni carga resultados anteriores.

Para ejecutar las fases individualmente:

```powershell
.\.venv\Scripts\python.exe -m src.scraping
.\.venv\Scripts\python.exe -m src.limpieza
docker compose up -d
.\.venv\Scripts\python.exe -m src.mongo_db
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Usa Docker Compose o un servicio local de MongoDB, con la URI `mongodb://localhost:27017`. La base es `proyecto_cervezas` y la colección es `recetas`. Los upserts usan la URL. Los documentos de cargas anteriores se conservan por defecto. La bandera `--sincronizar` elimina documentos ajenos al CSV tras verificar la nueva carga y se reserva para una sincronización deliberada. En las gráficas, BrewLab muestra si consulta MongoDB o el CSV limpio.

Abre `entrega.ipynb` en VS Code con la extensión Jupyter, selecciona el intérprete de `.venv` y ejecuta las celdas en orden. El notebook usa datos locales, escribe la limpieza en un directorio temporal y contiene resultados guardados. Las seis gráficas se generan con el paquete `src/graficas/` (un módulo por gráfica, documentadas en [docs/graficas](docs/graficas/README.md)). La prueba de integración MongoDB se habilita con la variable `BREWLAB_MONGO_PRUEBAS` apuntando a una instancia de prueba.

## Resultados y alcance

El CSV crudo incluye 250 recetas con URL única. La limpieza conserva 241 recetas en 14 familias y elimina nueve filas. Detecta 51 recetas con atípicos entre las 238 evaluadas mediante IQR. Las otras tres pertenecen a familias con menos de cinco observaciones. Las cinco métricas principales quedan completas.

Las recetas proceden de un catálogo de recetas publicadas por usuarios. Su representatividad está limitada por la selección y el tamaño de cada familia. Los rangos de limpieza son criterios operativos del equipo y las imputaciones pueden cambiar las distribuciones y correlaciones. El sitio puede limitar la extracción. Un CSV completo permite ejecutar el proyecto localmente sin nuevas peticiones.

Consulta el [registro de limpieza](docs/reglas_limpieza.md), los [entregables](docs/entregables.md) y el [informe de correcciones](docs/informe_correcciones.md).
