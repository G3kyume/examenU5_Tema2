"""Fase 1 — Scraping de recetas de cerveza (Brewer's Friend) y generación del CSV crudo.

Base: script proporcionado por el profesor. Se completaron los imports faltantes,
las expresiones regulares de cada campo (ver docs/reglas_regex.md) y se añadió un
parámetro `log` para que la app Flet pueda mostrar el progreso.

Uso:
    python -m src.scraping            # 250 recetas -> data/cervezas.csv
    python -m src.scraping --max 5    # prueba rápida
"""

import argparse
import csv
import os
import random
import re
import time
from pathlib import Path
from typing import Callable
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

URL_BASE = "https://www.brewersfriend.com"
URL_LISTADO = "https://www.brewersfriend.com/homebrew-recipes/"

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CSV_CRUDO = RAIZ_PROYECTO / "data" / "cervezas.csv"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) Gecko/20100101 Firefox/131.0",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
]

COLUMNAS = [
    "url",
    "titulo",
    "estilo",
    "metodo_coccion",
    "og",
    "fg",
    "abv",
    "ibu",
    "srm",
    "tiempo_hervor",
    "tamano_lote",
    "eficiencia",
    "temp_fermentacion",
    "levadura",
]

# ---------------------------------------------------------------------------
# Expresiones regulares (compiladas una vez). Explicación en docs/reglas_regex.md
# ---------------------------------------------------------------------------
RE_METODO = re.compile(r"\b(?:All Grain|BIAB|Extract|Partial Mash)\b", re.IGNORECASE)
RE_OG = re.compile(r"Original Gravity:\s*[\d.]+\s*(?:°P|SG)?", re.IGNORECASE)
RE_FG = re.compile(r"Final Gravity:\s*[\d.]+\s*(?:°P|SG)?", re.IGNORECASE)
RE_ABV = re.compile(r"ABV\s*\([^)]+\):\s*[\d.]+%?", re.IGNORECASE)
RE_IBU = re.compile(r"IBU\s*\([^)]+\):\s*[\d.]+", re.IGNORECASE)
RE_SRM = re.compile(r"SRM\s*\([^)]+\):\s*[\d.]+", re.IGNORECASE)
RE_BOIL = re.compile(r"Boil Time:\s*[\d.]+\s*[a-zA-Z]+", re.IGNORECASE)
RE_BATCH = re.compile(
    r"Batch Size:\s*[\d.]+\s*(?:gallons?|liters?|litres?)", re.IGNORECASE
)
RE_EFF = re.compile(r"Efficiency:\s*[\d.]+%", re.IGNORECASE)
RE_ESTILO = re.compile(r"Style:\s*(.+?)\s+Boil Time:", re.IGNORECASE)
RE_TEMP = re.compile(r"Fermentation Temp:\s*[\d.]+\s*°[CF]", re.IGNORECASE)


def crear_sesion() -> requests.Session:
    sesion = requests.Session()
    sesion.headers.update({
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": URL_LISTADO,
        "Connection": "keep-alive",
    })
    return sesion


# Realiza una petición GET manejando automáticamente errores HTTP 429
def peticion_segura(
    sesion: requests.Session, url: str, max_reintentos: int = 4, log: Callable = print
) -> tuple[requests.Response | None, requests.Session]:

    for intento in range(max_reintentos):
        try:
            resp = sesion.get(url, timeout=30)

            if resp.status_code == 200:
                return resp, sesion

            if resp.status_code == 429:
                retry_after = resp.headers.get("Retry-After")
                if retry_after and retry_after.isdigit():
                    espera = int(retry_after) + random.uniform(3.0, 8.0)
                else:
                    espera = (45 * (2 ** intento)) + random.uniform(5.0, 15.0)

                log(
                    f"   [429] Límite de velocidad alcanzado. Pausando {espera:.0f}s "
                    f"antes de reintentar ({intento + 1}/{max_reintentos})..."
                )
                time.sleep(espera)
                sesion.close()
                sesion = crear_sesion()
                continue

            if resp.status_code == 403:
                log(f"   [403] Acceso denegado temporalmente en {url}. Pausando 90s...")
                time.sleep(90)
                sesion.close()
                sesion = crear_sesion()
                continue

            log(f"   [HTTP {resp.status_code}] Respuesta inesperada en {url}")
            return None, sesion

        except requests.RequestException as e:
            espera_red = 15 * (intento + 1)
            log(f"   [Error de red] {e}. Reintentando en {espera_red}s...")
            time.sleep(espera_red)

    return None, sesion


def cargar_urls_procesadas(archivo_csv: str | Path) -> set[str]:
    urls_existentes = set()
    if os.path.exists(archivo_csv) and os.path.getsize(archivo_csv) > 0:
        with open(archivo_csv, mode="r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for fila in reader:
                if fila.get("url"):
                    urls_existentes.add(fila["url"].strip())
    return urls_existentes


# Recorre la paginación HTML estática y recolecta URLs y estilos del listado.
def obtener_enlaces_y_estilos(
    sesion: requests.Session, paginas: int = 13, log: Callable = print
) -> tuple[list[dict], requests.Session]:

    recetas_encontradas = []
    urls_vistas = set()

    for pagina in range(1, paginas + 1):
        url_pag = URL_LISTADO if pagina == 1 else f"{URL_LISTADO}page/{pagina}/"
        if pagina > 1:
            time.sleep(random.uniform(3.0, 5.0))

        resp, sesion = peticion_segura(sesion, url_pag, log=log)
        if not resp:
            log(f"No se pudo cargar la página {pagina}, deteniendo paginación.")
            break

        soup = BeautifulSoup(resp.text, "lxml")

        for fila in soup.find_all("tr"):
            enlace_receta = fila.find("a", href=re.compile(r"/homebrew/recipe/view/\d+/"))
            if not enlace_receta:
                continue

            url_completa = urljoin(URL_BASE, enlace_receta["href"])
            if url_completa in urls_vistas:
                continue
            urls_vistas.add(url_completa)

            # El sitio actual pone el estilo en otra celda de la misma fila,
            # como enlace a /styles/...; se busca primero ahí.
            enlace_estilo = fila.find("a", href=re.compile(r"^/styles/"))
            celda_info = enlace_receta.find_parent("td")
            estilo_listado = enlace_estilo.get_text(strip=True) if enlace_estilo else None
            if estilo_listado is None and celda_info:
                enlaces_celda = celda_info.find_all("a")
                if len(enlaces_celda) >= 2:
                    estilo_listado = enlaces_celda[1].get_text(strip=True)
                else:
                    lineas = [
                        linea.strip()
                        for linea in celda_info.get_text("\n", strip=True).split("\n")
                        if linea.strip()
                    ]
                    if len(lineas) >= 2:
                        estilo_listado = lineas[1]

            recetas_encontradas.append({
                "url": url_completa,
                "estilo_listado": estilo_listado,
            })

        log(f"Página {pagina}/{paginas}: {len(recetas_encontradas)} enlaces acumulados")

    return recetas_encontradas, sesion


def extraer_levadura(soup: BeautifulSoup) -> str | None:
    encabezado_yeast = soup.find(
        lambda tag: tag.name in ["h2", "h3", "h4", "th", "strong", "div", "span"]
        and tag.get_text(strip=True).lower() == "yeast"
    )
    if encabezado_yeast:
        contenedor = encabezado_yeast.find_parent(["div", "table", "section"])
        if contenedor:
            filas = contenedor.find_all("tr")
            for tr in filas:
                texto_tr = tr.get_text(" ", strip=True)
                if texto_tr and not texto_tr.lower().startswith("yeast"):
                    return texto_tr
            texto_bloque = contenedor.get_text(" ", strip=True)
            return re.sub(r"^Yeast\s*", "", texto_bloque, flags=re.IGNORECASE).strip()
    return None


def _primera(patron: re.Pattern, texto: str) -> str | None:
    """Devuelve el texto completo de la primera coincidencia o None."""
    match = patron.search(texto)
    return match.group(0).strip() if match else None


def extraer_campos_receta(html: str, meta_listado: dict) -> dict:
    soup = BeautifulSoup(html, "lxml")
    # Se colapsan tabuladores/saltos internos ("SRM\t\t(morey)") a un solo espacio.
    texto_pagina = re.sub(r"\s+", " ", soup.get_text(" ", strip=True))

    h1 = soup.find("h1")
    titulo = h1.get_text(strip=True) if h1 else None

    estilo = meta_listado.get("estilo_listado")
    if not estilo:
        # Respaldo: "Style: <estilo> Boil Time:" en la ficha de la receta.
        match_estilo = RE_ESTILO.search(texto_pagina)
        estilo = match_estilo.group(1).strip() if match_estilo else None

    # Método de cocción: solo en los primeros 1500 caracteres (encabezado de la
    # receta) para no capturar menciones en comentarios o barras laterales.
    match_metodo = RE_METODO.search(texto_pagina[:1500])
    metodo_coccion = match_metodo.group(0) if match_metodo else None

    # Los campos numéricos se guardan con su etiqueta y unidad (dato crudo);
    # la conversión a número se hace en la Fase 2 (src/limpieza.py).
    og = _primera(RE_OG, texto_pagina)
    fg = _primera(RE_FG, texto_pagina)
    # ABV/IBU/SRM exigen "(método):" -> evita tomar "ABV: 6.8%" de recetas
    # sugeridas en la barra lateral, que no llevan paréntesis.
    abv = _primera(RE_ABV, texto_pagina)
    ibu = _primera(RE_IBU, texto_pagina)
    srm = _primera(RE_SRM, texto_pagina)
    tiempo_hervor = _primera(RE_BOIL, texto_pagina)
    tamano_lote = _primera(RE_BATCH, texto_pagina)
    eficiencia = _primera(RE_EFF, texto_pagina)
    temp_fermentacion = _primera(RE_TEMP, texto_pagina)

    levadura = extraer_levadura(soup)

    return {
        "url": meta_listado["url"],
        "titulo": titulo,
        "estilo": estilo,
        "metodo_coccion": metodo_coccion,
        "og": og,
        "fg": fg,
        "abv": abv,
        "ibu": ibu,
        "srm": srm,
        "tiempo_hervor": tiempo_hervor,
        "tamano_lote": tamano_lote,
        "eficiencia": eficiencia,
        "temp_fermentacion": temp_fermentacion,
        "levadura": levadura,
    }


# Descarga recetas de Brewer's Friend con pausa para código 429.
def ejecutar_scraping_cervezas(
    paginas: int = 13,
    max_recetas: int = 250,
    archivo_salida: str | Path = CSV_CRUDO,
    log: Callable = print,
) -> Path:
    """Genera (o reanuda) el CSV crudo. `log` permite redirigir mensajes a la UI."""
    if max_recetas < 1:
        raise ValueError("max_recetas debe ser mayor que cero.")

    archivo_salida = Path(archivo_salida)
    archivo_salida.parent.mkdir(parents=True, exist_ok=True)

    registros_existentes = []
    urls_ya_guardadas = set()
    if archivo_salida.exists() and archivo_salida.stat().st_size > 0:
        with open(archivo_salida, mode="r", newline="", encoding="utf-8-sig") as f_csv:
            for fila in csv.DictReader(f_csv):
                url = (fila.get("url") or "").strip()
                if url and url not in urls_ya_guardadas:
                    fila["url"] = url
                    urls_ya_guardadas.add(url)
                    registros_existentes.append(fila)

    registros_existentes = registros_existentes[:max_recetas]

    def escribir_registros_existentes() -> None:
        with open(archivo_salida, mode="w", newline="", encoding="utf-8") as f_csv:
            writer = csv.DictWriter(f_csv, fieldnames=COLUMNAS, extrasaction="ignore")
            writer.writeheader()
            writer.writerows(registros_existentes)

    if len(registros_existentes) >= max_recetas:
        escribir_registros_existentes()
        log(
            f"Objetivo alcanzado: se conservaron exactamente {max_recetas} recetas "
            f"en '{archivo_salida.name}'. No se hicieron nuevas solicitudes."
        )
        return archivo_salida

    if registros_existentes:
        log(
            f"Reanudando extracción: {len(registros_existentes)} recetas existentes; "
            f"faltan {max_recetas - len(registros_existentes)} para llegar a {max_recetas}."
        )

    sesion = crear_sesion()
    log("Recolectando enlaces del catálogo de recetas...")
    lista_meta, sesion = obtener_enlaces_y_estilos(sesion, paginas=paginas, log=log)
    lista_meta = lista_meta[:max_recetas]

    cupos_disponibles = max_recetas - len(registros_existentes)
    pendientes = [
        m for m in lista_meta if m["url"] not in urls_ya_guardadas
    ][:cupos_disponibles]
    log(
        f"Objetivo: {max_recetas} recetas. "
        f"{len(registros_existentes)} existentes y {len(pendientes)} pendientes."
    )

    escribir_registros_existentes()
    with open(archivo_salida, mode="a", newline="", encoding="utf-8") as f_csv:
        writer = csv.DictWriter(f_csv, fieldnames=COLUMNAS)

        for idx, meta in enumerate(pendientes, start=1):
            time.sleep(random.uniform(3.5, 6.5))

            if idx > 1 and (idx - 1) % 25 == 0:
                pausa_lote = random.uniform(15.0, 25.0)
                log(f"--- Pausa preventiva de {pausa_lote:.0f}s tras 25 peticiones ---")
                time.sleep(pausa_lote)

            resp, sesion = peticion_segura(sesion, meta["url"], log=log)
            if not resp:
                log(f"[{idx}/{len(pendientes)}] Omitida tras agotar reintentos: {meta['url']}")
                continue

            fila = extraer_campos_receta(resp.text, meta)
            writer.writerow(fila)
            f_csv.flush()
            log(f"[{idx}/{len(pendientes)}] Guardada -> {fila['titulo']} ({fila['estilo']})")

    sesion.close()
    log(f"Scraping terminado. Archivo: {archivo_salida}")
    return archivo_salida


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scraping de recetas de cerveza")
    parser.add_argument("--paginas", type=int, default=13)
    parser.add_argument("--max", type=int, default=250, dest="max_recetas")
    parser.add_argument("--salida", default=str(CSV_CRUDO))
    args = parser.parse_args()
    ejecutar_scraping_cervezas(
        paginas=args.paginas, max_recetas=args.max_recetas, archivo_salida=args.salida
    )
