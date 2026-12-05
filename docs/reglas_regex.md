# Reglas aplicadas en las expresiones regulares (Fase 1)

Archivo: `src/scraping.py`. Todas las regex se compilan con `re.IGNORECASE` y se
aplican con `re.search` (primera coincidencia). El valor guardado en el CSV es
**el texto completo de la coincidencia** (etiqueta + número + unidad); la conversión
a número se hace en la Fase 2.

Antes de aplicar las regex, el texto de la página se obtiene con
`soup.get_text(" ", strip=True)` y se colapsan los espacios en blanco repetidos
(`re.sub(r"\s+", " ", ...)`), porque el sitio mete tabuladores dentro de algunas
etiquetas (`SRM\t\t\t(morey)`).

## Notación usada

| Símbolo | Significado |
|---|---|
| `\s*` | cero o más espacios en blanco |
| `[\d.]+` | uno o más dígitos o puntos (ej. `1.050`, `12.5`) |
| `(?: … )` | grupo sin captura |
| `?` | lo anterior es opcional |
| `a\|b` | alternativa: `a` o `b` |
| `[^)]+` | uno o más caracteres que **no** sean `)` |
| `\b` | límite de palabra (palabra completa) |

## Tabla de patrones

| Campo CSV | Variable | Patrón | Ejemplo capturado |
|---|---|---|---|
| `metodo_coccion` | `match_metodo` | `\b(?:All Grain\|BIAB\|Extract\|Partial Mash)\b` (solo en los **primeros 1500 caracteres**) | `All Grain` |
| `og` | `match_og` | `Original Gravity:\s*[\d.]+\s*(?:°P\|SG)?` | `Original Gravity: 1.062` |
| `fg` | `match_fg` | `Final Gravity:\s*[\d.]+\s*(?:°P\|SG)?` | `Final Gravity: 1.013` |
| `abv` | `match_abv` | `ABV\s*\([^)]+\):\s*[\d.]+%?` | `ABV (standard): 6.5%` |
| `ibu` | `match_ibu` | `IBU\s*\([^)]+\):\s*[\d.]+` | `IBU (tinseth): 59.3` |
| `srm` | `match_srm` | `SRM\s*\([^)]+\):\s*[\d.]+` | `SRM (morey): 5.2` |
| `tiempo_hervor` | `match_boil` | `Boil Time:\s*[\d.]+\s*[a-zA-Z]+` | `Boil Time: 60 min` |
| `tamano_lote` | `match_batch` | `Batch Size:\s*[\d.]+\s*(?:gallons?\|liters?\|litres?)` | `Batch Size: 5.75 gallons` |
| `eficiencia` | `match_eff` | `Efficiency:\s*[\d.]+%` | `Efficiency: 70%` |
| `temp_fermentacion` | `match_temp` | `Fermentation Temp:\s*[\d.]+\s*°[CF]` | `Fermentation Temp: 64 °F` |
| `estilo` (respaldo) | `match_estilo` | `Style:\s*(.+?)\s+Boil Time:` | `Specialty IPA: New England IPA` |

## Justificación de cada regla

1. **Método de cocción — solo los primeros 1500 caracteres.** El método aparece en el
   título de la página ("… Beer Recipe | All Grain …"). Más abajo hay comentarios y
   recetas sugeridas que mencionan "extract" u otras palabras y darían falsos positivos.
   `\b` asegura palabras completas (no coincide con "Extraction").
2. **OG / FG — unidad opcional `°P|SG`.** Algunas recetas expresan la densidad en grados
   Plato (`12.5 °P`) y otras en gravedad específica (`1.050`, a veces seguida de `SG`).
   La unidad se conserva para poder convertir °P → SG en la limpieza.
3. **ABV / IBU / SRM — paréntesis obligatorio `\([^)]+\)`.** En la ficha, estos valores
   siempre indican el método de cálculo: `ABV (standard)`, `IBU (tinseth)`,
   `SRM (morey)`. La barra lateral de "recetas similares" muestra `ABV: 6.8%` **sin**
   paréntesis; exigirlo evita capturar datos de otra receta. `[^)]+` acepta cualquier
   método (tinseth, rager, morey, daniels…).
4. **Boil Time — unidad alfabética libre `[a-zA-Z]+`.** Acepta `min`, `minutes`, `minutos`.
5. **Batch Size — unidad obligatoria con alternativas.** Solo se aceptan volúmenes
   (`gallon(s)`, `liter(s)`, `litre(s)`); `s?` cubre singular y plural.
6. **Efficiency — `%` literal obligatorio.** Evita coincidir con otros usos de la palabra.
7. **Fermentation Temp — `°` + `C|F` obligatorios.** Si la receta no especifica temperatura
   el sitio muestra `Fermentation Temp: -`, que no coincide → queda vacío (dato faltante
   que se trata en la Fase 2).
8. **Estilo (respaldo, añadido por el equipo).** El estilo se toma del listado (enlace
   `/styles/...` de la fila). Si no viniera, se toma de la ficha: texto entre `Style:` y
   `Boil Time:`, con `.+?` no codicioso para detenerse en el primer `Boil Time:`.

## Cambios respecto al script original del profesor

| Cambio | Motivo |
|---|---|
| Imports `csv`, `os`, `random`, `re`, `argparse`, `pathlib` | Faltaban; el script no corría. |
| Eliminado un `"""` suelto después de `fg = …` | Error de sintaxis. |
| Estilo leído del enlace `/styles/…` de la fila | El sitio movió el estilo a otra celda: con la lógica original el estilo salía vacío en el 100 % de las recetas. |
| Encabezado "Yeast" también buscado en `div`/`span` | El sitio usa `<div class="ui large label">Yeast</div>`; la levadura salía vacía. |
| Colapsar espacios en blanco del texto | `SRM\t\t\t\t(morey)` ensuciaba el CSV. |
| Parámetro `log` en las funciones | Permite que la app Flet muestre el progreso en pantalla. |
| Salida `data/cervezas.csv` y argumentos `--max`, `--paginas`, `--salida` | Nombre de entregable pedido y pruebas rápidas. |
