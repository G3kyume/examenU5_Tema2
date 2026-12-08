# Bitácora de desarrollo — Recetas de Cerveza

Registro cronológico de **pasos de creación, decisiones, problemas encontrados y
novedades importantes** del proyecto. Se actualiza en cada avance (la entrada más
reciente va al final de cada día).

**Entrega:** lunes 8 de diciembre · Plan completo: [`docs/plan_de_accion.md`](docs/plan_de_accion.md)

---

## Resumen de estado

| Fase | Estado | Fecha |
|---|---|---|
| Estructura del repositorio | ✅ Creada | 05-dic |
| Fase 1 — Scraping | ✅ 250/250 recetas en `data/cervezas.csv` | 05-dic |
| Fase 2 — Limpieza | ✅ 241 recetas en `data/cervezas_limpios.csv` + `docs/reglas_limpieza.md` | 05-dic |
| Fase 3 — MongoDB | ✅ 241 recetas en `proyecto_cervezas.recetas` (`src/mongo_db.py`) | 06-dic |
| Fase 4 — Gráficas | ⏳ Pendiente | — |
| App Flet | ⏳ Pendiente | — |

---

## Viernes 05-dic-2026

### 1. Diagnóstico inicial
- Material de partida (carpeta `U5/`):
  - `instrucciones.md`: enunciado (4 fases + menú de la app Flet).
  - `scrap incompleto para recets_cervezsatxt.txt`: script de scraping incompleto.
    Se conserva copia intacta en `docs/scrap_original_profesor.txt`.
- Entorno revisado: Python 3.14, flet 1.0.5, pandas, matplotlib, bs4, lxml, requests
  instalados. **Faltan** `pymongo` y MongoDB (se usará Docker).
- El sitio `brewersfriend.com/homebrew-recipes/` responde HTTP 200 → scraping viable.
- Listado: **20 recetas por página** → 13 páginas = 260 enlaces ≥ 250 requeridas.

### 2. Creación de la estructura del repositorio
Pasos ejecutados:
```bash
mkdir -p recetas-cerveza-flet/{src,data,docs/capturas}
touch recetas-cerveza-flet/src/__init__.py      # src como paquete: python -m src.scraping
```
Archivos creados:

| Archivo | Propósito |
|---|---|
| `README.md` | Portada del repo: descripción, instalación, uso, menú, flujo Git |
| `BITACORA.md` | Este documento |
| `requirements.txt` | flet, requests, beautifulsoup4, lxml, pandas, matplotlib, pymongo |
| `.gitignore` | Excluye `__pycache__`, `.venv`, `.env`, configuración de editores |
| `docker-compose.yml` | MongoDB 7 local en el puerto 27017 con volumen persistente |
| `docs/plan_de_accion.md` | Plan, roles, cronograma y checklist de entrega |
| `docs/reglas_regex.md` | Explicación de cada expresión regular (requisito del enunciado) |
| `src/scraping.py` | Fase 1 |

**Decisión:** el CSV crudo (`data/cervezas.csv`) **sí se versiona** en Git, para que
el resto del equipo no tenga que repetir los ~30 min de scraping (y no sobrecargar el sitio).

### 3. Fase 1 — Completar el scraper (`src/scraping.py`)
Trabajo realizado sobre el script del profesor:
1. Agregados los imports faltantes: `csv`, `os`, `random`, `re` (+ `argparse`, `pathlib`).
2. Eliminado un `"""` suelto que rompía la sintaxis.
3. Escritas las **10 expresiones regulares** solicitadas (método, OG, FG, ABV, IBU, SRM,
   hervor, lote, eficiencia, temperatura). Se compilan una sola vez al inicio del módulo.
4. Salida por defecto: `data/cervezas.csv` (nombre del entregable).
5. Parámetro `log=print` en las funciones → la app Flet podrá redirigir el progreso a pantalla.
6. CLI: `--max`, `--paginas`, `--salida` para pruebas rápidas.

### 4. Problemas encontrados al probar contra el sitio real (novedades importantes)

| # | Problema | Causa | Solución |
|---|---|---|---|
| 1 | **Columna `estilo` vacía en todas las recetas** | El sitio ya no pone el estilo en la misma celda que el título; ahora está en la celda siguiente como enlace `<a href="/styles/...">` | Buscar en toda la fila `a[href^="/styles/"]`. Respaldo adicional: regex `Style:\s*(.+?)\s+Boil Time:` en la ficha de la receta |
| 2 | **Columna `levadura` vacía** | El encabezado "Yeast" es un `<div class="ui large label">`, no un `h2/h3/th/strong` | Incluir `div` y `span` en la búsqueda del encabezado |
| 3 | `SRM\t\t\t\t\t(morey): 5.2` con tabuladores en el CSV | El HTML trae tabuladores dentro de la etiqueta | Colapsar espacios: `re.sub(r"\s+", " ", texto)` antes de aplicar las regex |
| 4 | Riesgo: `ABV: 6.8%` de *otra* receta en la barra lateral | Recetas sugeridas muestran ABV/IBU sin paréntesis | Las regex de ABV/IBU/SRM exigen `(método):` → solo coinciden con la ficha principal |

Prueba con 3 recetas reales (después de las correcciones):

| titulo | estilo | og | abv | ibu | srm | levadura |
|---|---|---|---|---|---|---|
| Avg. Perfect Northeast IPA (NEIPA) | Specialty IPA: New England IPA | Original Gravity: 1.062 | ABV (standard): 6.5% | IBU (tinseth): 59.3 | SRM (morey): 5.2 | Wyeast - London Ale III 1318 |
| Sierra Nevada Pale Ale Clone | American Pale Ale | Original Gravity: 1.055 | ABV (standard): 5.6% | IBU (tinseth): 39.8 | SRM (morey): 8.0 | Fermentis - Safale - American Ale Yeast US-05 |
| Vanilla Cream Ale | Cream Ale | Original Gravity: 1.055 | ABV (standard): 5.5% | IBU (tinseth): 19.4 | SRM (morey): 4.8 | Wyeast - Kölsch 2565 |

Observaciones para la Fase 2:
- `temp_fermentacion` viene vacía cuando la receta no la especifica (`Fermentation Temp: -`).
- Los estilos son muy granulares (`Specialty IPA: New England IPA`, `American IPA`…) →
  habrá que normalizarlos a familias (IPA, Stout, Pilsner…).
- Lote en galones, temperatura en °F → convertir a litros / °C.

### 5. Ejecución del scraping completo
```bash
python -m src.scraping          # 13 páginas, 250 recetas → data/cervezas.csv
```
- Pausas de 3.5–6.5 s entre recetas y 15–25 s cada 25 → ≈ 30 min.
- Si se interrumpe, al volver a ejecutarlo **reanuda** (salta las URL ya guardadas).
- **Resultado:** 250/250 recetas, 250 URL únicas, **0 errores 429/403**, 0 recetas omitidas.
  Faltantes en crudo: `temp_fermentacion` 89 (la receta no la especifica), `levadura` 1.
  Formatos encontrados: 2 recetas con OG/FG en °Plato, 6 con color en EBC,
  191 lotes en galones, 111 temperaturas en °F, 68 estilos originales distintos.

### 6. Fase 2 — Limpieza (`src/limpieza.py`)
```bash
python -m src.limpieza     # data/cervezas.csv -> data/cervezas_limpios.csv + docs/reglas_limpieza.md
```
Pipeline (cada paso registra cuántos datos afectó; el registro se exporta automáticamente
a [`docs/reglas_limpieza.md`](docs/reglas_limpieza.md)):

| Paso | Qué hace |
|---|---|
| 1. Numérico y unidades | Último número del texto → `float`. °Plato → SG, EBC → SRM (÷1.97), galones → litros, °F → °C, método a mayúsculas iniciales |
| 2. Excluir no-cerveza | Hidromiel, sidra, root beer (ver novedad abajo) |
| 3. Rangos inválidos → NaN | OG 1.000–1.200, FG 0.990–1.060, ABV 0.5–20, IBU 0–150, SRM 1–80, FG ≥ OG, hervor/lote/eficiencia ≤ 0, eficiencia > 100, temperatura fuera de 0–40 °C |
| 4. Estilos | 65 estilos → 14 familias por palabra clave, en orden de prioridad (IPA antes que Belgian, Wheat antes que Lager). Se conservan `estilo` y `estilo_original` |
| 5. Duplicados | Misma URL; misma combinación nombre + estilo |
| 6. Faltantes | Sin estilo o < 3 de 5 métricas → se elimina la fila. ABV faltante → `(OG − FG) × 131.25`. Resto → mediana de su estilo |
| 7. Outliers | IQR por estilo (estilos con ≥ 5 recetas). Se marcan en `es_outlier`/`outlier_en`, **no se eliminan** |

**Novedades importantes encontradas con los datos reales:**

| # | Hallazgo | Decisión |
|---|---|---|
| 1 | El sitio mezcla **bebidas que no son cerveza**: hidromiel (`Dry Mead`), sidras (`Hard Cider`, `Fruit Cider`), una root beer sin alcohol | Se excluyen (4 filas). La sidra de piña se estaba clasificando como "Specialty" por la palabra *fruit* |
| 2 | "Awesome Mexican Lager" con fermentación a **150 °F (65.6 °C)** | Imposible (la levadura muere > 40 °C): es la temperatura de maceración puesta en el campo equivocado → faltante e imputada |
| 3 | **Pliny the Elder con 232.9 IBU** y Trillium Headroom con 162.6 IBU | Es el IBU *calculado*; el amargor perceptible satura ~100–120. Fuera del rango 0–150 → imputado con la mediana de IPA |
| 4 | `Boil Time: 0 min` en 4 recetas | Eran las sidras/hidromiel/root beer: desaparecen al excluir no-cerveza |
| 5 | 3 recetas de la misma receta publicadas dos veces (mismo nombre + estilo) | Se eliminan los duplicados |
| 6 | 87 recetas (36 %) sin temperatura de fermentación | Se imputa con la mediana del estilo; **no** se usa en las gráficas principales |

**Resultado:** 250 → **241 recetas**, 90 → **0 nulos**, 14 familias, 51 recetas marcadas con
algún outlier (ABV 20, SRM 19, IBU 11, FG 10, OG 9).

| Familia | Recetas | | Familia | Recetas |
|---|---|---|---|---|
| IPA | 70 | | Amber/Red | 18 |
| Lager | 30 | | Blonde/Cream | 11 |
| Belgian/Saison | 21 | | Pilsner | 9 |
| Wheat | 21 | | Specialty | 8 |
| Pale Ale | 20 | | Porter | 7 |
| Stout | 18 | | Brown | 5 |
| | | | Sour / Other | 2 / 1 |

Notas para la Fase 4:
- **IPA está sobrerrepresentada** (29 %) y Sour/Other casi vacías → justo lo que debe mostrar
  la gráfica de barras. En boxplot/scatter conviene mostrar solo familias con ≥ 5 recetas.
- Correlación (Pearson) ya visible: **OG–ABV = 0.96**, OG–FG = 0.75, IBU–SRM = 0.10
  (amargor y color son casi independientes → poca separabilidad en el scatter SRM vs IBU).

---

### 7. Creación del repositorio en GitHub
- Nombre definitivo del repositorio: **`examenU5_Equipo2_flet`** (la carpeta local
  `recetas-cerveza-flet/` se renombró igual; las rutas internas son relativas, nada se rompe).
- Pasos:
```bash
git init -b main
git add .
git commit -m "feat: estructura inicial, scraping (Fase 1) y limpieza (Fase 2)"
gh auth login                                   # una sola vez
gh repo create examenU5_Equipo2_flet --source=. --push
```
- Siguiente: cada integrante clona el repo, crea su rama `feat/<fase>` y entrega por Pull Request.

---

## Sábado 06-dic-2026

### 8. Fase 3 — Almacenamiento y verificación en MongoDB (autor: Jonathan Esquivel, rama: `feat/mongo`, PR: #<n>)

- **Qué se hizo:**
  - Levantamiento del contenedor local de MongoDB 7 (`mongo-cervezas`) mediante `docker compose up -d` en el puerto `27017`.
  - Implementación de `src/mongo_db.py` con las funciones `cargar_y_verificar_mongo()`, `verificar_coleccion()` y `obtener_recetas_df()` (lista para consumo directo en la Fase 4).
  - Implementación de la interfaz gráfica modular en Flet `src/vista_mongo.py` (`construir_vista_mongo()`) para cargar, verificar y visualizar los 3 documentos de ejemplo y sus campos.
  - Carga y verificación exitosa de los **241 documentos limpios** desde `data/cervezas_limpios.csv` hacia la base `proyecto_cervezas`, colección `recetas`.
- **Decisiones / por qué:**
  - Conversión explícita de valores `NaN` de pandas a `None` (`null` en BSON) y tipado numérico (`float`) de las métricas (`og`, `fg`, `abv`, `ibu`, `srm`, etc.) antes de insertar, garantizando compatibilidad directa con las gráficas de la Fase 4.
  - Ejecución de `delete_many({})` previo a `insert_many()` en el flujo de carga para permitir pruebas repetibles desde la interfaz de Flet sin duplicar registros.
- **Problemas y solución:**
  - Error inicial `no configuration file provided` al ejecutar `docker compose` desde la carpeta raíz padre; resuelto posicionándose dentro de `examenU5_Tema2`.
  - Uso de `python3` directamente en el sistema sin entorno virtual, verificando conectividad activa del puerto `27017` expuesto por Docker hacia MongoDB Compass en Debian.
- **Evidencia (comando, salida, captura):**
  - Comando: `python3 -m src.mongo_db` → salida `'status': 'ok', 'insertados': 241, 'total_verificado': 241`.
  - Captura de verificación en MongoDB Compass guardada en `docs/capturas/3_4_mongo_compass.png`.
 
---

## Plantilla para próximas entradas

```markdown
## <Día> <dd>-dic-2026

### <n>. <Título del avance>  (autor: <integrante>, rama: <feat/...>, PR: #<n>)
- Qué se hizo:
- Decisiones / por qué:
- Problemas y solución:
- Evidencia (comando, salida, captura):
```

## 7 de diciembre de 2026 · Correcciones y verificación de entrega

- Se corrigieron la reanudación del scraping, los límites por fichas exitosas y la gestión HTTP. Se ejecutaron simulaciones y se verificó que el CSV crudo de 250 recetas se conserva byte a byte.
- La limpieza conserva 241 recetas en 14 familias. Las cinco métricas quedan completas, 51 recetas tienen atípicos y tres quedan sin evaluación IQR. El reporte documenta las nueve exclusiones y las 88 recetas con imputación numérica.
- La carga usa upserts por URL. La prueba en MongoDB real confirmó 241 documentos, repetición idempotente y métricas BSON double.
- Se comprobaron siete vistas de BrewLab, se guardaron sus capturas y se generaron seis PNG con datos reales. Se ejecutó el notebook y se guardaron sus resultados.
- El informe de correcciones y los entregables documentan las pruebas y los espacios para Compass, videos y GitHub.

## 7 de diciembre de 2026 · Refactor de gráficas (rama: refactor/graficas)

- `src/graficas.py` se convirtió en el paquete `src/graficas/`, con un módulo por gráfica (`boxplot_estilo.py`, `scatter_srm_ibu.py`, `barras_estilo.py`, `heatmap_correlacion.py`). La paleta y las utilidades compartidas pasaron a `_comun.py`.
- `__init__.py` reexporta los mismos nombres, así que `app.py`, las pruebas y `entrega.ipynb` siguen sin cambios.
- Verificación: se renderizaron las seis gráficas antes y después del cambio y las imágenes son idénticas píxel a píxel. `unittest` pasa (18 pruebas, 1 omitida por requerir MongoDB).
- Cada gráfica tiene su ficha en `docs/graficas/` con imagen, pregunta que responde, cómo leerla, cómo generarla y su código.
