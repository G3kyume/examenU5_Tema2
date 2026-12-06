# Recetas de Cerveza — Análisis descriptivo multivariable con Flet

Aplicación gráfica en **Flet** que recolecta recetas de cerveza de
[Brewer's Friend](https://www.brewersfriend.com/homebrew-recipes/), las limpia, las
almacena en **MongoDB** y presenta un análisis descriptivo de estilos de cerveza
(IBU, ABV, SRM, OG, FG).


## Variables

| Variable | Significado |
|---|---|
| **IBU** | mg de iso-alfa-ácidos por litro → amargor |
| **ABV** | % de alcohol por volumen en la cerveza terminada |
| **SRM** | intensidad del color |
| **OG** | densidad original: azúcares fermentables antes de añadir la levadura |
| **FG** | densidad final: azúcares residuales no consumidos por la levadura |

## Fases

| Fase | Módulo | Entregable | Estado |
|---|---|---|---|
| 1. Scraping y CSV crudo | `src/scraping.py` | `data/cervezas.csv`, [`docs/reglas_regex.md`](docs/reglas_regex.md) | ✅ |
| 2. Limpieza y preprocesamiento | `src/limpieza.py` | `data/cervezas_limpios.csv`, [`docs/reglas_limpieza.md`](docs/reglas_limpieza.md) | ✅ |
| 3. MongoDB (`proyecto_cervezas.recetas`) | `src/mongo_db.py` | colección funcional (`241` documentos), [`docs/capturas/3_4_mongo_compass.png`](docs/capturas/3_4_mongo_compass.png) | ✅ |
| 4. Gráficas descriptivas | `src/graficas.py` | 4 gráficas | ⏳ |
| App Flet (menú) | `app.py` | aplicación | ⏳ |

## Estructura

```
examenU5_Equipo2_flet/
├── README.md
├── BITACORA.md              # bitácora de desarrollo: pasos, decisiones y novedades
├── requirements.txt
├── docker-compose.yml       # MongoDB local
├── app.py                   # (pendiente) punto de entrada Flet
├── src/
│   ├── scraping.py          # Fase 1
│   ├── limpieza.py          # Fase 2
│   ├── mongo_db.py          # Fase 3 (pendiente)
│   └── graficas.py          # Fase 4 (pendiente)
├── data/
│   ├── cervezas.csv         # CSV crudo
│   └── cervezas_limpios.csv # CSV limpio
└── docs/
    ├── plan_de_accion.md
    ├── reglas_regex.md
    ├── reglas_limpieza.md   # generado por src/limpieza.py
    ├── scrap_original_profesor.txt
    └── capturas/
```

## Instalación

```bash
git clone https://github.com/<usuario>/examenU5_Equipo2_flet.git
cd examenU5_Equipo2_flet
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
docker compose up -d               # MongoDB en localhost:27017
```

## Uso

```bash
# Fase 1: scraping (hasta 250 recetas; si se interrumpe, reanuda solo sin exceder el límite)
python -m src.scraping
python -m src.scraping --max 5 --salida /tmp/prueba.csv   # prueba rápida

# Fase 2: limpieza (genera data/cervezas_limpios.csv y docs/reglas_limpieza.md)
python -m src.limpieza

# App completa
python app.py
```

El límite de `--max` cuenta también las recetas ya guardadas. Si el CSV tiene
más filas que el límite solicitado, el scraper conserva solo las primeras filas
dentro del máximo y no vuelve a descargar recetas.

## Menú de la aplicación

1. Scraping / Generar CSV
2. Limpieza de datos
3. MongoDB
4. Gráfica de comparación de rangos y medianas entre estilos (Boxplot)
5. Separabilidad de clases en el espacio de características: Color (SRM) vs. Amargor (IBU)
6. Cantidad de recetas por estilo
7. Mapa de correlación

## Flujo de trabajo en Git

- `main` solo recibe cambios por **Pull Request**.
- Ramas: `feat/scraping`, `feat/limpieza`, `feat/mongo`, `feat/graficas`, `feat/app-flet`.
- Commits con prefijo: `feat:`, `fix:`, `docs:`, `chore:`.
- Cada avance importante se registra en [`BITACORA.md`](BITACORA.md).
