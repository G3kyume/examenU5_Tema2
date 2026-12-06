# Guia tecnica y explicativa — Recetas de Cerveza

Este documento explica las dependencias, el flujo de datos, las funciones
principales de cada modulo y como interpretar las graficas. Esta escrito como
material de consulta y apoyo para exponer el proyecto.

## 1. Objetivo del proyecto

El proyecto obtiene recetas publicadas en Brewer's Friend, organiza sus datos,
los limpia y analiza descriptivamente cinco variables:

| Variable | Significado | Como leerla |
|---|---|---|
| **OG** (*Original Gravity*) | Densidad especifica antes de fermentar; aproxima la cantidad de azucares disueltos disponibles. | Un valor mayor suele indicar mas extracto fermentable al inicio. |
| **FG** (*Final Gravity*) | Densidad especifica despues de fermentar; refleja lo que queda al final. | Un valor mayor puede indicar mas azucares residuales o una cerveza con mas cuerpo. |
| **ABV** (*Alcohol by Volume*) | Porcentaje de alcohol por volumen en la cerveza terminada. | Por ejemplo, 5.5 significa aproximadamente 5.5 % de alcohol por volumen. |
| **IBU** (*International Bitterness Units*) | Medida calculada del amargor asociado a los iso-alfa-acidos del lupulo. | A mayor IBU, mayor amargor estimado; no debe interpretarse como una percepcion exacta para todas las personas. |
| **SRM** (*Standard Reference Method*) | Escala numerica de color de la cerveza. | Valores bajos suelen corresponder a colores claros y valores altos a cervezas oscuras. |

El resultado es un **analisis descriptivo** del conjunto recopilado. No es un
modelo predictivo ni una prueba de causalidad.

## 2. Dependencias y librerias

Las versiones instaladas se declaran en [`../requirements.txt`](../requirements.txt).
Se pueden instalar desde la carpeta del proyecto con:

```powershell
python -m pip install -r requirements.txt
```

| Libreria o herramienta | Uso en el proyecto |
|---|---|
| **Flet** (`flet`) | Construye la interfaz grafica, el menu lateral, botones, textos, tablas, selector de metrica e imagenes de las graficas. |
| **Requests** (`requests`) | Hace solicitudes HTTP al catalogo y a las paginas de recetas. |
| **Beautiful Soup 4** (`bs4`) | Interpreta el HTML y busca enlaces, titulos, tablas y campos de las recetas. |
| **lxml** | Parser HTML rapido que Beautiful Soup utiliza para leer las paginas. |
| **pandas** | Lee y escribe los CSV y organiza los registros como `DataFrame` para limpieza y analisis. |
| **NumPy** (`numpy`) | Representa valores faltantes como `NaN` y apoya las operaciones numericas. |
| **Matplotlib** | Calcula y dibuja boxplots, dispersion, barras y el mapa de correlacion. |
| **PyMongo** (`pymongo`) | Conecta Python con MongoDB, inserta documentos y consulta la coleccion. |
| **ipykernel** | Permite que Jupyter Notebook/VS Code ejecute celdas con el entorno Python del proyecto. |
| **MongoDB 7** | Base de datos local ejecutada en Docker; no es una libreria Python. Almacena documentos BSON. |
| **Python standard library** | `csv`, `re`, `random`, `time`, `os`, `argparse`, `pathlib`, `urllib`, `io`, `subprocess` y `sys` apoyan el scraping, rutas, pausas, CLI, exportacion y ejecucion. No se instalan con pip. |

## 3. Estructura y recorrido de los datos

```text
Brewer's Friend
      |
      v
src/scraping.py -----> data/cervezas.csv
                              |
                              v
src/limpieza.py -----> data/cervezas_limpios.csv
                              |
                     +--------+---------+
                     |                  |
                     v                  v
             src/mongo_db.py      src/graficas.py
                     |                  |
                     +--------+---------+
                              v
                         src/app.py
                    (interfaz Flet)

entrega.ipynb documenta y ejecuta el flujo por fases y al final abre app.py.
```

### Entregables de datos

- [`../data/cervezas.csv`](../data/cervezas.csv): valores recopilados, en su
  mayoria todavia como texto con etiquetas y unidades.
- [`../data/cervezas_limpios.csv`](../data/cervezas_limpios.csv): datos
  numericos, unidades normalizadas, estilos agrupados y marcas de outliers.
- [`reglas_regex.md`](reglas_regex.md): patrones y decisiones usados al extraer
  los datos.
- [`reglas_limpieza.md`](reglas_limpieza.md): reporte generado con las reglas,
  conteos de filas afectadas y detalle de outliers.

En la ejecucion documentada se obtuvieron **250 filas crudas** y quedaron **241
recetas limpias**, agrupadas en **14 familias**. Se quitaron cuatro bebidas que
no son cerveza, tres duplicados por nombre-estilo y dos filas sin estilo. El
reporte registra 51 recetas marcadas con al menos un outlier. Estos conteos
describen la version actual del CSV y pueden cambiar si se vuelve a recopilar o
limpiar otro conjunto.

## 4. Fase 1 — Scraping (`src/scraping.py`)

### Que hace

1. Abre el catalogo de recetas y recorre hasta 13 paginas.
2. Encuentra enlaces unicos a recetas y recupera el estilo del listado.
3. Abre la pagina de cada receta.
4. Extrae titulo, estilo, metodo, OG, FG, ABV, IBU, SRM, tiempo de hervor,
   volumen del lote, eficiencia, temperatura y levadura.
5. Guarda cada resultado en el CSV crudo y lo vacia a disco para conservar el
   avance si el proceso se interrumpe.

Los valores de las metricas se guardan deliberadamente como texto en esta fase,
por ejemplo `ABV (standard): 6.5%`. La conversion a numero y de unidades se deja
para la Fase 2.

### Funciones principales

| Funcion | Responsabilidad |
|---|---|
| `crear_sesion()` | Crea una sesion `requests` con encabezados HTTP y un User-Agent. |
| `peticion_segura(sesion, url, ...)` | Solicita una pagina; maneja errores de red, reintentos, HTTP 429 y HTTP 403 con pausas. |
| `cargar_urls_procesadas(archivo_csv)` | Lee URLs ya guardadas para poder reanudar y no repetirlas. |
| `obtener_enlaces_y_estilos(sesion, paginas, ...)` | Recorre el catalogo paginado y devuelve enlaces unicos y metadatos de estilo. |
| `extraer_levadura(soup)` | Busca el bloque HTML de la levadura. |
| `_primera(patron, texto)` | Regresa la primera coincidencia completa de una expresion regular o `None`. |
| `extraer_campos_receta(html, meta_listado)` | Analiza una ficha HTML y devuelve un diccionario con las columnas del CSV. |
| `ejecutar_scraping_cervezas(...)` | Coordina el scraping, la reanudacion y la escritura incremental del CSV. |

### Expresiones regulares

Los patrones se definen en `RE_METODO`, `RE_OG`, `RE_FG`, `RE_ABV`, `RE_IBU`,
`RE_SRM`, `RE_BOIL`, `RE_BATCH`, `RE_EFF`, `RE_ESTILO` y `RE_TEMP`. Todas se
compilan con `re.IGNORECASE`; se toma la primera coincidencia que aparece.

Antes de buscarlas se aplana el texto HTML y se colapsan tabuladores y saltos de
linea. Las metricas ABV, IBU y SRM requieren el metodo entre parentesis, por
ejemplo `IBU (tinseth)`, para evitar leer los datos resumidos de recetas
sugeridas. La ficha de la receta es la fuente principal; el estilo del listado
se usa antes que la expresion regular de respaldo.

La explicacion completa de cada patron y sus ejemplos esta en
[`reglas_regex.md`](reglas_regex.md).

### Particularidades

- El scraping usa pausas deliberadas entre paginas y recetas, y pausas mas
  largas cada 25 peticiones. Por eso descargar las 250 recetas puede tardar
  decenas de minutos.
- La Flet ejecuta ese proceso en un hilo de trabajo para no congelar la ventana.
- El maximo cuenta las filas unicas que ya existen y las que faltan. Al reanudar,
  solo se solicitan las necesarias para alcanzar el limite; el archivo nunca
  debe exceder el valor de `max_recetas`.
- En la aplicacion, si `cervezas.csv` ya tiene exactamente 250 filas, el boton
  muestra esas filas sin volver a solicitar recetas. Si tiene mas, se ajusta al
  limite de 250 sin solicitudes nuevas.
- Desde terminal, `python -m src.scraping --max 5` sirve como prueba corta.

## 5. Fase 2 — Limpieza (`src/limpieza.py`)

### Orden del proceso

`limpiar()` coordina los pasos en este orden:

1. Lee el CSV crudo.
2. Convierte texto a numeros y normaliza unidades.
3. Excluye bebidas que no son cerveza.
4. Invalida valores fuera de rangos razonables.
5. Agrupa nombres de estilos en familias.
6. Elimina duplicados por URL y por titulo + estilo original.
7. Elimina filas sin estilo o con menos de tres de las cinco metricas
   principales.
8. Recalcula o imputa valores faltantes.
9. Marca outliers por familia, sin borrar esas recetas.
10. Escribe el CSV limpio y el reporte de reglas.

### Funciones y clase

| Funcion o clase | Responsabilidad |
|---|---|
| `Registro` | Guarda el nombre de cada regla, la fase y cuantas filas/valores afecto. Tambien envia mensajes al callback `log`. |
| `_numero(serie)` | Extrae el numero final de una cadena etiquetada y lo convierte a `float`; cadenas sin numero quedan como faltantes. |
| `plato_a_sg(plato)` | Convierte grados Plato a gravedad especifica con `SG = 1 + P / (258.6 - 0.88 * P)`. |
| `convertir_a_numerico(crudo, reg)` | Normaliza nombres de columnas, numeros y unidades. |
| `invalidar_rangos(df, reg)` | Marca como faltantes metricas fisicamente o practicamente imposibles segun los limites definidos. |
| `familia_estilo(estilo)` | Busca palabras clave y asigna una familia; si no encuentra coincidencia, devuelve `Other`. |
| `excluir_no_cerveza(df, reg)` | Descarta menciones a hidromiel, sidra, perry, root beer, kombucha, seltzer y vino. |
| `normalizar_estilos(df, reg)` | Agrega la familia normalizada a cada fila. El orden de las familias es importante cuando un nombre coincide con mas de una palabra clave. |
| `eliminar_duplicados(df, reg)` | Elimina primero URLs repetidas y luego combinaciones repetidas de titulo y estilo original. |
| `tratar_faltantes(df, reg)` | Filtra filas insuficientes, recalcula ABV cuando hay OG/FG y completa valores numericos usando medianas. |
| `detectar_outliers(df, reg, min_por_estilo=5)` | Aplica el criterio IQR a OG, FG, ABV, IBU y SRM por familia y crea `es_outlier` y `outlier_en`. |
| `_tabla_md(df)` | Convierte una tabla de pandas a formato Markdown. |
| `escribir_reporte(...)` | Genera el registro legible de limpieza y el detalle de outliers. |
| `limpiar(entrada, salida, reporte, log)` | Ejecuta el pipeline completo y devuelve `(DataFrame_limpio, resumen)`. |

### Conversiones importantes

- **OG y FG:** si la unidad es grados Plato (`°P`) o el valor parece Plato, se
  convierte a gravedad especifica.
- **Color EBC a SRM:** `SRM = EBC / 1.97`.
- **Tamano de lote:** galones a litros, multiplicando por `3.785`.
- **Temperatura:** Fahrenheit a Celsius, `(F - 32) * 5 / 9`.
- **ABV faltante:** si existen OG y FG, se estima como
  `(OG - FG) * 131.25`.

### Rangos y valores faltantes

El modulo considera validos OG de 1.000 a 1.200, FG de 0.990 a 1.060, ABV de
0.5 a 20 %, IBU de 0 a 150 y SRM de 1 a 80. Tambien invalida FG mayor o igual a
OG, eficiencia mayor a 100 %, cantidades no positivas y temperaturas de
fermentacion fuera de 0–40 °C.

Los valores invalidos se convierten en faltantes, no se borran inmediatamente.
Si una receta no tiene al menos tres de las cinco metricas principales (OG, FG,
ABV, IBU, SRM), se elimina. El resto de los campos numericos se completa con la
mediana del estilo; si no existe mediana para esa familia, se usa la mediana
global. La levadura vacia queda como `Desconocida`.

### Deteccion de outliers

Para cada estilo con al menos cinco recetas y para cada metrica se calculan:

```text
IQR = Q3 - Q1
limite inferior = Q1 - 1.5 * IQR
limite superior = Q3 + 1.5 * IQR
```

Un valor afuera de esos limites se marca como atipico para ese estilo y metrica.
La fila se conserva porque puede representar una receta real. `es_outlier` indica
si la receta es atipica en al menos una metrica y `outlier_en` enumera las
metricas afectadas.

## 6. Fase 3 — MongoDB (`src/mongo_db.py`)

La aplicacion utiliza:

- URI: `mongodb://localhost:27017`
- Base de datos: `proyecto_cervezas`
- Coleccion: `recetas`

| Funcion | Responsabilidad |
|---|---|
| `obtener_cliente(uri)` | Crea el cliente MongoDB con un limite de tiempo para seleccionar servidor. |
| `_valor_bson(valor)` | Convierte valores faltantes y tipos NumPy/Pandas a tipos que BSON puede guardar. |
| `cargar_y_verificar_mongo(ruta_csv, uri, log)` | Lee el CSV limpio, reemplaza el contenido de la coleccion, inserta documentos y verifica el total. |
| `verificar_coleccion(uri)` | Comprueba conexion, cuenta documentos y obtiene campos y ejemplos. |
| `obtener_recetas_df(uri)` | Lee documentos de MongoDB y los devuelve como `DataFrame` para las graficas. |

**Importante:** `cargar_y_verificar_mongo()` ejecuta `delete_many({})` sobre la
coleccion `proyecto_cervezas.recetas` antes de insertar. Esto reemplaza todos los
documentos de esa coleccion con el contenido del CSV; es una operacion
intencional para que cargar varias veces no duplique registros.

Para iniciar la base local se necesita Docker Desktop y, desde la carpeta del
proyecto:

```powershell
docker compose up -d
```

En la carga documentada se insertan y verifican **241 documentos**.

## 7. Fase 4 — Graficas (`src/graficas.py`)

Las cuatro funciones reciben un `DataFrame` y devuelven un objeto `Figure` de
Matplotlib. Los datos se leen primero desde MongoDB en la aplicacion; si no se
puede consultar o la coleccion esta vacia, la interfaz intenta usar el CSV
limpio local.

### 7.1 Boxplot por estilo: IBU, ABV o SRM

Funcion: `boxplot_por_estilo(df, metrica="ibu")`.

En Flet se puede elegir IBU, ABV o SRM en el menu **Boxplots**.

**Como esta construido**

1. Quita filas sin estilo.
2. Ordena alfabeticamente las familias de estilo.
3. Separa los valores de la metrica seleccionada para cada familia.
4. Dibuja un boxplot de Matplotlib por familia. No filtra `es_outlier`, por lo
   que todas las recetas permanecen en la distribucion.

**Como leerlo**

- **Eje X:** familia de cerveza.
- **Eje Y:** valor de la metrica elegida.
- **Linea dentro de la caja:** mediana; la mitad de las observaciones esta a
  cada lado de ella.
- **Borde inferior y superior de la caja:** primer cuartil (Q1, percentil 25) y
  tercer cuartil (Q3, percentil 75). La caja contiene el 50 % central de los
  datos.
- **Altura de la caja:** rango intercuartil `IQR = Q3 - Q1`; una caja alta
  significa mas dispersion en la mitad central de ese estilo.
- **Bigotes:** llegan hasta los valores mas extremos que Matplotlib considera
  dentro de 1.5 IQR desde la caja.
- **Puntos fuera de los bigotes, si aparecen:** valores extremos estadisticos
  de ese boxplot. No significan automaticamente errores.

**Interpretacion**

- Una mediana de IBU mas alta indica que la receta tipica de esa familia tiene
  mayor IBU en este conjunto; no prueba que cada cerveza de ese estilo sea mas
  amarga.
- Si dos cajas y sus medianas se separan claramente, la metrica puede ayudar a
  describir diferencias entre familias.
- Si se superponen mucho, esa metrica por si sola no distingue bien esos
  estilos.
- Una caja estrecha indica consistencia relativa; una caja ancha indica mayor
  variacion en las recetas reunidas.
- El boxplot no muestra por si solo cuantas recetas tiene cada estilo. Una caja
  de un estilo con pocas filas puede parecer tan importante visualmente como
  una con muchas.

**Frase para exponer:** “El boxplot compara mediana y dispersion de IBU, ABV o
SRM por familia. La caja contiene el 50 % central, la linea central es la
mediana y los bigotes resumen el rango no atipico segun la regla de 1.5 IQR.”

### 7.2 Dispersion: SRM contra IBU

Funcion: `scatter_srm_ibu(df)`.

**Como esta construido**

- Descarta filas sin SRM, IBU o estilo.
- Dibuja un punto por receta.
- Usa IBU en el eje horizontal (X), SRM en el vertical (Y).
- Dibuja cada familia como un grupo con color asignado por Matplotlib y crea una
  leyenda.
- La transparencia parcial permite ver mejor zonas con puntos cercanos o
  superpuestos.

**Como leerlo**

- Un punto mas a la derecha tiene un IBU mayor: mas amargor calculado.
- Un punto mas arriba tiene SRM mayor: color mas intenso/oscuro.
- La leyenda permite identificar la familia de cada grupo de puntos.
- Grupos compactos indican que las recetas de esa familia tienden a ocupar una
  region parecida en estas dos variables.
- Si colores distintos ocupan regiones separadas, SRM e IBU describen
  diferencias visibles entre esos estilos.
- Si los colores se mezclan o se superponen, las dos variables no separan
  claramente esos estilos por si solas.
- Un punto apartado puede ser una receta inusual o una observacion que conviene
  revisar; no debe borrarse solo por verse lejos.

**Alcance:** “separabilidad” aqui es una inspeccion visual descriptiva. No se
entrena un clasificador ni se calculan precision, fronteras de decision o
probabilidades. La figura tampoco demuestra que una variable cause la otra.
En los datos actuales el reporte previo observa una relacion baja entre IBU y
SRM (aproximadamente `r = 0.10`), por lo que no se espera una linea estrecha
que los conecte.

**Frase para exponer:** “Cada punto es una receta: su posicion compara amargor
con color y el color del marcador indica el estilo. El solapamiento muestra que
IBU y SRM no bastan para identificar perfectamente una familia.”

### 7.3 Barras: cantidad de recetas por estilo

Funcion: `barras_por_estilo(df)`.

**Como esta construido**

- Cuenta las filas por `estilo` usando `value_counts()`.
- Ordena los conteos de menor a mayor.
- Dibuja barras horizontales y escribe el total al final de cada una.

**Como leerlo**

- **Eje Y:** familia de estilo.
- **Eje X:** numero de recetas limpias de esa familia.
- Como el conteo se ordena ascendentemente, la barra menor queda abajo y la
  mayor arriba.
- Barras largas indican familias con mas recetas dentro de la muestra; barras
  cortas indican pocas observaciones.

En el archivo actual IPA es la familia con mas registros (70); hay familias con
solo una o dos recetas, como Other y Sour. Esto ayuda a contextualizar las otras
graficas: una familia con mas recetas suele tener una distribucion mas
representativa que otra con muy pocas.

**Cuidado:** estas barras describen la muestra recolectada, no necesariamente
la popularidad real de estilos en todo el mercado. La muestra depende del
catalogo, la paginacion y las recetas accesibles del sitio.

**Frase para exponer:** “La grafica muestra el tamano de cada grupo analizado.
Tambien revela el desbalance: IPA tiene muchas observaciones y algunos estilos
muy pocas, lo que debe considerarse al comparar distribuciones.”

### 7.4 Mapa de calor de correlacion

Funcion: `heatmap_correlacion(df)`.

Compara pares de `OG`, `FG`, `ABV`, `IBU` y `SRM` con el coeficiente de
correlacion de Pearson:

```text
r = covarianza(X, Y) / (desviacion_estandar(X) * desviacion_estandar(Y))
```

El resultado `r` esta entre -1 y 1:

| Coeficiente | Lectura descriptiva |
|---|---|
| Cercano a **+1** | Asociacion lineal positiva: cuando una variable sube, la otra tiende a subir. |
| Cercano a **-1** | Asociacion lineal negativa: cuando una sube, la otra tiende a bajar. |
| Cercano a **0** | No se aprecia una asociacion lineal marcada. Puede haber relaciones no lineales que Pearson no detecta. |

**Como leer el mapa**

- Las filas y columnas son las mismas cinco variables.
- Cada celda contiene el coeficiente `r` redondeado a dos decimales.
- La diagonal compara cada variable consigo misma y por eso vale 1.
- El mapa es simetrico: la correlacion OG–ABV es igual a ABV–OG.
- La escala de color va de -1 a +1; el numero de la celda es la referencia mas
  precisa. Los colores indican direccion e intensidad, no significancia
  estadistica.

En los datos actuales se observa una correlacion alta entre OG y ABV
(aproximadamente `r = 0.96`): recetas con densidad original mayor tienden a
presentar mas alcohol en este conjunto. OG–FG tambien presenta asociacion
positiva, aproximadamente `r = 0.75`; IBU–SRM es baja, aproximadamente `r =
0.10`.

**Limites de la interpretacion**

- Correlacion no significa causalidad.
- No se calcula aqui un valor p ni intervalo de confianza.
- Una correlacion alta puede depender de la composicion y cantidad de filas.
- Las medianas imputadas de faltantes pueden afectar las correlaciones; el
  resultado debe leerse junto con las reglas de limpieza.

**Frase para exponer:** “Cada celda resume la relacion lineal de Pearson entre
dos metricas. El valor cercano a 1 entre OG y ABV refleja que las recetas que
inician con mas densidad suelen terminar con mas alcohol; esto es asociacion,
no una prueba de causalidad.”

## 8. Como se conectan las graficas con Flet

El modulo [`../app.py`](../app.py) crea la ventana y el menu de siete opciones:

1. **Scraping:** genera o reutiliza el CSV crudo. El CSV existente con 250 filas
   se muestra sin repetir solicitudes al sitio.
2. **Limpieza:** ejecuta `limpiar()` y muestra el resumen y los mensajes de
   reglas.
3. **MongoDB:** carga el CSV limpio o verifica documentos, campos y ejemplos.
4. **Boxplots:** presenta el selector IBU/ABV/SRM.
5. **SRM vs IBU:** muestra el scatter con leyenda por estilo.
6. **Cantidades:** muestra el conteo por familia.
7. **Correlacion:** muestra el mapa de calor.

`cargar_datos()` intenta obtener los documentos con `obtener_recetas_df()`. Si
MongoDB no responde o no hay documentos, la aplicacion usa
`data/cervezas_limpios.csv` si existe. Para mostrar Matplotlib en Flet,
`figura_a_imagen()` guarda la figura en memoria como PNG (`BytesIO`) y la pasa a
un control `ft.Image`; no necesita crear archivos PNG temporales.

Las operaciones que pueden tardar (scraping, limpieza y MongoDB) se envian a
`page.run_thread()` para mantener responsiva la ventana. Los mensajes de
progreso se actualizan en pantalla.

## 9. Notebook y formas de ejecutar

El punto de entrada solicitado para la presentacion por fases es
[`../entrega.ipynb`](../entrega.ipynb). Debe abrirse desde la carpeta del
proyecto y ejecutarse con el kernel Python donde se instalaron los requisitos.

1. Celda inicial: prepara imports y comprueba la carpeta de trabajo.
2. Fase 1: lee `cervezas.csv`; solo inicia scraping si el archivo falta.
3. Fase 2: ejecuta limpieza y muestra el resumen y primeras filas.
4. Fase 3: intenta iniciar Docker Compose, carga y verifica MongoDB.
5. Fase 4: dibuja las cuatro graficas directamente en el notebook.
6. Celda final: inicia `app.py` como proceso separado y abre la ventana Flet.

Instalacion y preparacion desde PowerShell:

```powershell
cd D:\Tec\Topicos\ProyectoRaspadoCerveza\examenU5_Tema2
python -m pip install -r requirements.txt
docker compose up -d
```

Despues, abrir `entrega.ipynb` en VS Code, escoger el kernel Python correcto y
usar **Run All**. Para abrir solo la interfaz, desde esa misma carpeta:

```powershell
python app.py
```

Para ejecutar fases individuales desde terminal:

```powershell
python -m src.scraping --max 5
python -m src.limpieza
python -m src.mongo_db
```

El comando `--max 5` es solo para una prueba del scraping. La descarga completa
puede tardar mucho y no es necesario repetirla si ya existe el CSV de 250
recetas.

## 10. Presentacion breve sugerida

> “Primero recopilamos 250 recetas y conservamos los datos originales en un
> CSV. Luego convertimos las metricas y sus unidades, filtramos datos
> inconsistentes, agrupamos estilos y documentamos faltantes y outliers. Los
> 241 registros resultantes se pueden cargar en MongoDB. Finalmente analizamos
> las distribuciones por estilo, la relacion visual entre color y amargor, el
> balance de recetas y las correlaciones entre OG, FG, ABV, IBU y SRM. Las
> figuras describen esta muestra; no son predicciones ni conclusiones causales.”

### Preguntas que pueden hacer

- **Por que se conservaron los outliers?** Porque pueden ser recetas reales; se
  marcan y documentan para que el analista decida si las incluye.
- **Por que imputar con la mediana del estilo?** La mediana es menos sensible a
  valores extremos y mantiene valores plausibles para la familia; si no hay
  datos suficientes se usa la mediana global.
- **Que significa que OG y ABV correlacionen?** En esta muestra tienden a subir
  juntos. No significa que la grafica pruebe causalidad ni que la relacion sea
  igual para toda cerveza.
- **IBU alto siempre se percibe como mucho mas amargo?** IBU es una medida
  calculada; la percepcion tambien depende de otros componentes y de la receta.
- **Una familia con mas barras es mas popular?** Solo tiene mas filas en este
  conjunto recolectado; no se puede generalizar al mercado completo.
- **Que pasa si MongoDB no esta disponible?** La app puede recurrir al CSV limpio
  local para las graficas; para cargar o verificar la base hay que iniciar
  Docker y MongoDB.

## 11. Referencia de columnas del CSV limpio

| Columna | Contenido |
|---|---|
| `titulo` | Nombre de la receta. |
| `estilo` | Familia normalizada usada para agrupar y graficar. |
| `estilo_original` | Nombre detallado publicado en el sitio. |
| `metodo_coccion` | Metodo, como All Grain, BIAB o Extract. |
| `og`, `fg`, `abv`, `ibu`, `srm` | Cinco metricas principales en formato numerico y unidades normalizadas. |
| `tiempo_hervor_min` | Tiempo de hervor en minutos. |
| `tamano_lote_l` | Volumen del lote en litros. |
| `eficiencia_pct` | Eficiencia de elaboracion en porcentaje. |
| `temp_fermentacion_c` | Temperatura de fermentacion en Celsius. |
| `levadura` | Nombre de levadura; faltantes quedan como `Desconocida`. |
| `es_outlier` | `True` si la receta excede al menos un limite IQR de su familia. |
| `outlier_en` | Metricás que marcaron outlier, separadas por coma. |
| `url` | Enlace de la receta fuente. |

