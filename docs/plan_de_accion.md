# Plan de acción — Recetas de Cerveza (U5)

**Entrega:** lunes 8 de diciembre · **Inicio:** viernes 5 de diciembre · **Equipo:** 4 alumnos

App en **Flet** para el análisis descriptivo multivariable de recetas de cerveza:
scraping → CSV crudo → limpieza → MongoDB → 4 gráficas, todo accesible desde un menú.

---

## 0. Estado actual (diagnóstico)

| Elemento | Estado |
|---|---|
| `scrap incompleto para recets_cervezsatxt.txt` | Paginación, reintentos 429/403, reanudación y escritura CSV **ya hechos**. Faltan: imports (`random`, `re`, `os`, `csv`) y **10 regex** (método, OG, FG, ABV, IBU, SRM, hervor, lote, eficiencia, temperatura). También hay un `"""` suelto después de `fg = ...` que rompe la sintaxis. |
| Sitio `brewersfriend.com/homebrew-recipes/` | Responde 200 hoy (5-dic) → el scraping es viable. |
| Python 3.14 + flet 1.0.5, pandas, matplotlib, bs4, lxml, requests | Instalados. |
| `pymongo`, `seaborn` | **Faltan** → `pip install pymongo` (seaborn opcional, se puede todo con matplotlib). |
| MongoDB | No instalado; hay **docker/podman** → `docker run -d -p 27017:27017 --name mongo mongo:7`. |
| GitHub | `gh` instalado pero **sin sesión** → `gh auth login`. |

**Detalles a corregir del enunciado/código:**
- El script guarda en `recetas_cerveza.csv`, pero el entregable se llama **`cervezas.csv`** → cambiar `archivo_salida`.
- El enunciado dice "subastas de autos clásicos" en la Fase 1 (copy-paste); se ignora.
- Las regex devuelven el texto completo (`"Original Gravity: 1.055 SG"`); la conversión a número va en la **Fase 2**, no en el scraping (así lo pide la rúbrica).

---

## 1. Repositorio en GitHub

**Nombre:** `examenU5_Equipo2_flet` (público, o privado + invitar al profesor como colaborador).

```
examenU5_Equipo2_flet/
├── README.md                 # descripción, integrantes, cómo instalar y ejecutar, capturas
├── requirements.txt          # flet, requests, beautifulsoup4, lxml, pandas, matplotlib, pymongo
├── .gitignore                # __pycache__/, .venv/, *.pyc, .env
├── app.py                    # punto de entrada Flet (menú de 7 opciones)
├── src/
│   ├── scraping.py           # Fase 1 (script del profesor completado)
│   ├── limpieza.py           # Fase 2
│   ├── mongo_db.py           # Fase 3
│   └── graficas.py           # Fase 4 (funciones que devuelven figuras matplotlib)
├── data/
│   ├── cervezas.csv          # crudo (se versiona: evita re-scrapear)
│   └── cervezas_limpios.csv
├── docs/
│   ├── reglas_regex.md       # explicación de cada expresión regular
│   ├── reglas_limpieza.md    # registro de reglas aplicadas + outliers por estilo
│   └── capturas/             # screenshots de la app para el README
└── docker-compose.yml        # (opcional) MongoDB local
```

**Flujo de trabajo (lo que suele evaluarse):**
- Rama `main` protegida; cada integrante trabaja en su rama `feat/<fase>` y abre **Pull Request**.
- Al menos un commit significativo **por integrante** (el historial es evidencia de participación).
- Un **Issue por fase** asignado a su responsable; cerrar los issues con el PR (`Closes #n`).
- Mensajes de commit claros: `feat(scraping): regex OG/FG`, `fix(limpieza): rango ABV`.
- Tag final `v1.0` el 8-dic.

**Comandos de arranque (líder del repo):**
```bash
gh auth login
mkdir examenU5_Equipo2_flet && cd examenU5_Equipo2_flet
git init -b main
# copiar estructura base, README, requirements, .gitignore
git add . && git commit -m "chore: estructura inicial del proyecto"
gh repo create examenU5_Equipo2_flet --public --source=. --push
# invitar compañeros: gh api repos/<usuario>/examenU5_Equipo2_flet/collaborators/<companero> -X PUT
```

---

## 2. Reparto de roles

| Integrante | Fase | Entregables |
|---|---|---|
| **A** (líder) | Repo + Fase 1 Scraping | estructura del repo, `src/scraping.py`, `data/cervezas.csv`, `docs/reglas_regex.md` |
| **B** | Fase 2 Limpieza | `src/limpieza.py`, `data/cervezas_limpios.csv`, `docs/reglas_limpieza.md` |
| **C** | Fase 3 MongoDB + Fase 4 Gráficas | `src/mongo_db.py`, `src/graficas.py` |
| **D** | App Flet + integración + README | `app.py`, capturas, README final |

> B, C y D pueden empezar en paralelo usando un CSV de muestra (las primeras ~30 recetas) mientras termina el scraping completo.

---

## 3. Detalle técnico por fase

### Fase 1 — Scraping (`src/scraping.py`)
1. Agregar imports: `import csv, os, random, re`.
2. Eliminar el `"""` suelto tras `fg = ...`.
3. Escribir las 10 regex (todas con `re.IGNORECASE`, `re.search`):

| Variable | Patrón |
|---|---|
| `match_metodo` | `re.search(r"\b(All Grain\|BIAB\|Extract\|Partial Mash)\b", texto_pagina[:1500], re.I)` |
| `match_og` | `r"Original Gravity:\s*[\d.]+\s*(?:°P\|SG)?"` |
| `match_fg` | `r"Final Gravity:\s*[\d.]+\s*(?:°P\|SG)?"` |
| `match_abv` | `r"ABV\s*\([^)]+\):\s*[\d.]+%?"` |
| `match_ibu` | `r"IBU\s*\([^)]+\):\s*[\d.]+"` |
| `match_srm` | `r"SRM\s*\([^)]+\):\s*[\d.]+"` |
| `match_boil` | `r"Boil Time:\s*[\d.]+\s*[a-zA-Z]+"` |
| `match_batch` | `r"Batch Size:\s*[\d.]+\s*(?:gallons?\|liters?\|litres?)"` |
| `match_eff` | `r"Efficiency:\s*[\d.]+%"` |
| `match_temp` | `r"Fermentation Temp:\s*[\d.]+\s*°[CF]"` |

4. `archivo_salida="data/cervezas.csv"`.
5. Verificar que 13 páginas den ≥ 250 URLs; si no, subir `paginas`.
6. Refactorizar `ejecutar_scraping_cervezas(..., callback=print)` para que la app Flet pueda mostrar el progreso.
7. **Tiempo estimado de ejecución:** 250 × ~5 s + pausas ≈ **25–35 min**. Ejecutarlo **una sola vez** y subir el CSV al repo; si se corta, el script reanuda solo.
8. Documentar cada regex en `docs/reglas_regex.md` (requisito explícito del enunciado).

### Fase 2 — Limpieza (`src/limpieza.py`, pandas)
Cada regla se agrega a una lista `registro` que se exporta a `docs/reglas_limpieza.md` (y se muestra en la app).
1. **A numérico:** extraer el número con `str.extract(r"([\d.]+)")` → `float`.
2. **Unidades:** OG/FG en °Plato → SG: `SG = 1 + P / (258.6 − 0.88·P)`; lote galones → litros (×3.785); temperatura °F → °C.
3. **Rangos inválidos** → `NaN`: negativos; ABV > 20 % o 0; SRM > 80 (escala) o < 1; OG fuera de 1.000–1.200; FG > OG; IBU > 150.
4. **Normalizar estilos** con un diccionario de palabras clave → familias: IPA, Pale Ale, Stout, Porter, Pilsner, Lager, Wheat, Saison, Sour, Belgian, Amber/Red, Brown, Otro.
5. **Duplicados:** `drop_duplicates(subset=["titulo","estilo"])`.
6. **Faltantes:** eliminar filas sin estilo o sin ≥ 3 de las 5 métricas; imputar el resto con la **mediana por estilo**; recalcular ABV si falta: `ABV = (OG − FG) × 131.25`.
7. **Outliers por estilo:** regla IQR (Q1 − 1.5·IQR, Q3 + 1.5·IQR) por métrica y estilo → columna `es_outlier` + tabla en el registro (se documentan, **no** se borran).
8. Salida: `data/cervezas_limpios.csv`.

### Fase 3 — MongoDB (`src/mongo_db.py`)
```bash
docker run -d -p 27017:27017 --name mongo mongo:7
pip install pymongo
```
- `MongoClient("mongodb://localhost:27017")` → base `proyecto_cervezas`, colección `recetas`.
- `cargar()`: `delete_many({})` + `insert_many(df.to_dict("records"))` (convertir `NaN` → `None`).
- `verificar()`: `count_documents({})`, lista de campos, `find().limit(3)`.
- Las gráficas leen **desde Mongo** (demuestra que la colección es funcional).

### Fase 4 — Gráficas (`src/graficas.py`, matplotlib)
Cada función recibe el DataFrame y devuelve una figura:
1. `boxplot_por_estilo(df, metrica)` — IBU / ABV / SRM (selector en la app).
2. `scatter_srm_ibu(df)` — color por estilo, leyenda.
3. `barras_por_estilo(df)` — conteo ordenado.
4. `heatmap_correlacion(df)` — `df[["og","fg","abv","ibu","srm"]].corr()` con `imshow` + valores anotados.

Debajo de cada gráfica, un texto breve con la **interpretación** (ej. "OG y ABV tienen r≈0.9: colinealidad esperada").

### App Flet (`app.py`, flet 1.0)
- `NavigationRail` (o `NavigationDrawer`) con las 7 opciones del enunciado, en este orden:
  1. Scraping / Generar CSV — botón "Iniciar", `ProgressBar` + log; muestra `DataTable` con las primeras filas.
  2. Limpieza de datos — botón "Limpiar", antes/después (filas, nulos) + registro de reglas.
  3. MongoDB — "Cargar" / "Verificar": conteo, campos y 3 documentos de ejemplo.
  4. Boxplot (comparación de rangos y medianas entre estilos)
  5. Separabilidad de clases: Color (SRM) vs. Amargor (IBU)
  6. Cantidad de recetas por estilo
  7. Mapa de correlación
- Gráficas: renderizar la figura matplotlib a PNG en memoria → `ft.Image(src=<bytes/base64>)`. Es lo más estable en flet 1.0.
- El scraping es largo: ejecutarlo en un hilo (`page.run_thread`) para no congelar la UI.

---

## 4. Cronograma

| Día | Hito | Quién |
|---|---|---|
| **Vie 5-dic** (hoy) | Crear repo + estructura + invitar al equipo + issues por fase. Completar imports y regex; probar con 5 recetas. **Lanzar scraping completo** (≈30 min). Subir CSV de muestra. | A (todos revisan) |
| **Sáb 6-dic** | `cervezas.csv` final en repo. Limpieza completa + registro de reglas. Mongo en Docker + script de carga. Esqueleto Flet con menú navegable. | A, B, C, D |
| **Dom 7-dic** | Las 4 gráficas. Integrar todo en la app. Merge de PRs. Prueba de punta a punta en una máquina limpia (`pip install -r requirements.txt`). | C, D (todos prueban) |
| **Lun 8-dic** | README con capturas e instrucciones, revisión final, tag `v1.0`, entrega del enlace. | D + A |

**Colchón:** si el sitio bloquea (403/429 persistentes), el script ya pausa y reanuda; en el peor caso, entregar con las recetas obtenidas y documentarlo.

---

## 5. Checklist de entrega
- [ ] `src/scraping.py` corre y genera `data/cervezas.csv` con ~250 recetas
- [ ] `docs/reglas_regex.md` explica cada regex
- [ ] `data/cervezas_limpios.csv` + `docs/reglas_limpieza.md` (incluye outliers por estilo)
- [ ] Base `proyecto_cervezas` / colección `recetas` con conteo, campos y ejemplos verificados
- [ ] 4 gráficas funcionando dentro de la app
- [ ] App Flet con las 7 opciones del menú
- [ ] README: integrantes, instalación, ejecución, capturas
- [ ] Commits/PRs de los 4 integrantes, issues cerrados, tag `v1.0`
