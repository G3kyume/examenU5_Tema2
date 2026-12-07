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
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
import random
import re
import time
from pathlib import Path
from contextlib import ExitStack, contextmanager
from typing import Callable
from urllib.parse import urljoin, urlsplit

import requests
from bs4 import BeautifulSoup

URL_BASE = "https://www.brewersfriend.com"
URL_LISTADO = "https://www.brewersfriend.com/homebrew-recipes/"

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CSV_CRUDO = RAIZ_PROYECTO / "data" / "cervezas.csv"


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
NUMERO = r"[+−-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)(?![\d.,])"
RE_METODO = re.compile(r"\b(?:All Grain|BIAB|Extract|Partial Mash)\b", re.IGNORECASE)
RE_OG = re.compile(rf"Original Gravity:\s*{NUMERO}\s*(?:°\s*P(?:lato)?|SG)?", re.IGNORECASE)
RE_FG = re.compile(rf"Final Gravity:\s*{NUMERO}\s*(?:°\s*P(?:lato)?|SG)?", re.IGNORECASE)
RE_ABV = re.compile(rf"ABV\s*\([^)]+\):\s*{NUMERO}\s*%?", re.IGNORECASE)
RE_IBU = re.compile(rf"IBU\s*\([^)]+\):\s*{NUMERO}", re.IGNORECASE)
RE_SRM = re.compile(rf"(?:SRM|EBC)\s*\([^)]+\):\s*{NUMERO}(?:\s*(?:SRM|EBC)\b)?", re.IGNORECASE)
RE_BOIL = re.compile(rf"Boil Time:\s*{NUMERO}\s*[a-zA-Z]+", re.IGNORECASE)
RE_BATCH = re.compile(
    rf"Batch Size:\s*{NUMERO}\s*(?:gallons?|liters?|litres?)", re.IGNORECASE
)
RE_EFF = re.compile(rf"Efficiency:\s*{NUMERO}\s*%", re.IGNORECASE)
RE_ESTILO = re.compile(r"Style:\s*(.+?)\s+Boil Time:", re.IGNORECASE)
RE_TEMP = re.compile(rf"Fermentation Temp:\s*{NUMERO}\s*°\s*[CF]", re.IGNORECASE)


def crear_sesion() -> requests.Session:
    sesion = requests.Session()
    sesion.headers.update({
        "User-Agent": "BrewLab (proyecto académico)",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9",
        "Referer": URL_LISTADO,
        "Connection": "keep-alive",
    })
    return sesion


class AccesoDenegado(RuntimeError):
    """El sitio rechazó el acceso y debe detenerse la extracción."""


def _espera_429(encabezado: str | None, intento: int) -> float:
    espera = 45 * 2 ** intento
    if encabezado:
        try:
            segundos = int(encabezado)
        except ValueError:
            try:
                fecha = parsedate_to_datetime(encabezado)
                if fecha.tzinfo is None:
                    fecha = fecha.replace(tzinfo=timezone.utc)
                segundos = (fecha - datetime.now(timezone.utc)).total_seconds()
            except (ValueError, TypeError, OverflowError):
                segundos = 0
        espera = max(espera, segundos)
    return espera


def peticion_segura(
    sesion: requests.Session, url: str, max_reintentos: int = 4, log: Callable = print
) -> tuple[requests.Response | None, requests.Session]:
    for intento in range(max_reintentos):
        try:
            resp = sesion.get(url, timeout=30)
            if resp.status_code == 200:
                tipo = resp.headers.get("Content-Type", "text/html").lower()
                if resp.text.strip() and ("html" in tipo or "xhtml" in tipo):
                    return resp, sesion
                resp.close()
                log(f"Respuesta HTML vacía o inesperada: {url}")
                break
            codigo = resp.status_code
            espera = _espera_429(resp.headers.get("Retry-After"), intento) if codigo == 429 else 15 * (intento + 1)
            resp.close()
            if codigo == 403:
                raise AccesoDenegado(
                    f"HTTP 403: el sitio denegó el acceso automático a {url}. Se detuvo la descarga."
                )
            log(f"HTTP {codigo}: {url}")
            if codigo != 429 and not 500 <= codigo < 600:
                break
        except requests.RequestException as error:
            espera = 15 * (intento + 1)
            log(f"Error de conexión o tiempo de espera en {url}: {error}")
        if intento + 1 < max_reintentos:
            log(f"Reintento en {espera:.0f} s.")
            time.sleep(espera)
    return None, sesion


def _url_valida(url: str) -> bool:
    try:
        partes = urlsplit(url)
        return partes.scheme in {"http", "https"} and bool(partes.hostname)
    except ValueError:
        return False


def cargar_urls_procesadas(archivo_csv: str | Path) -> set[str]:
    return _estado_csv(Path(archivo_csv))[0]


def _estado_csv(ruta: Path) -> tuple[set[str], set[str], int, list[str]]:
    validas, vistas = set(), set()
    duplicados = 0
    if not ruta.exists() or not ruta.stat().st_size:
        return validas, vistas, duplicados, COLUMNAS
    with ruta.open(newline="", encoding="utf-8-sig") as archivo:
        lector = csv.DictReader(archivo)
        columnas = lector.fieldnames or []
        if not set(COLUMNAS).issubset(columnas) or len(set(columnas)) != len(columnas):
            raise ValueError("El CSV crudo tiene una cabecera incompatible.")
        for fila in lector:
            url = (fila.get("url") or "").strip()
            if not url:
                continue
            duplicados += url in vistas
            vistas.add(url)
            hay_metrica = any((fila.get(campo) or "").strip() for campo in ("og", "fg", "abv", "ibu", "srm"))
            if _url_valida(url) and (fila.get("titulo") or "").strip() and hay_metrica:
                validas.add(url)
    return validas, vistas, duplicados, columnas

# Recorre la paginación HTML estática y recolecta URLs y estilos del listado.
def obtener_enlaces_y_estilos(
    sesion: requests.Session, paginas: int = 13, log: Callable = print, *, desde: int = 1
) -> tuple[list[dict], requests.Session]:

    recetas_encontradas = []

    for pagina in range(desde, paginas + 1):
        url_pag = URL_LISTADO if pagina == 1 else f"{URL_LISTADO}page/{pagina}/"
        if pagina > 1:
            time.sleep(random.uniform(3.0, 5.0))

        resp, sesion = peticion_segura(sesion, url_pag, log=log)
        if not resp:
            log(f"No se pudo cargar la página {pagina}, deteniendo paginación.")
            break

        with resp:
            soup = BeautifulSoup(resp.text, "lxml")

        for fila in soup.find_all("tr"):
            enlace_receta = fila.find("a", href=re.compile(r"/homebrew/recipe/view/\d+/"))
            if not enlace_receta:
                continue

            url_completa = urljoin(URL_BASE, enlace_receta["href"])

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


@contextmanager
def _abrir_para_anexar(ruta: Path, columnas: list[str]):
    nueva = not ruta.exists() or not ruta.stat().st_size
    necesita_salto = False
    if not nueva:
        with ruta.open("rb") as archivo:
            archivo.seek(-1, 2)
            necesita_salto = archivo.read(1) not in {b"\n", b"\r"}
    with ruta.open("a", newline="", encoding="utf-8") as archivo:
        if necesita_salto:
            archivo.write("\n")
        escritor = csv.DictWriter(archivo, fieldnames=columnas)
        if nueva:
            escritor.writeheader()
        yield escritor, archivo


def ejecutar_scraping_cervezas(
    paginas: int = 13,
    max_recetas: int = 250,
    archivo_salida: str | Path = CSV_CRUDO,
    log: Callable = print,
    *,
    paginas_extra: int = 12,
) -> Path:
    """Anexa recetas exitosas y conserva intactas las filas ya guardadas."""
    if max_recetas < 1 or paginas < 1 or paginas_extra < 0:
        raise ValueError("Se requieren cantidades positivas y páginas extra no negativas.")
    ruta = Path(archivo_salida)
    validas, vistas, duplicados, columnas = _estado_csv(ruta)
    existentes = len(validas)
    nuevos = errores = 0
    motivo = f"Se agotó el límite de {paginas + paginas_extra} páginas."
    if existentes < max_recetas:
        ruta.parent.mkdir(parents=True, exist_ok=True)
        log(f"Recetas existentes: {existentes}. Objetivo: {max_recetas}.")
        try:
            with crear_sesion() as sesion, ExitStack() as recursos:
                salida_csv = None
                for pagina in range(1, paginas + paginas_extra + 1):
                    enlaces, _ = obtener_enlaces_y_estilos(sesion, paginas=pagina, desde=pagina, log=log)
                    if not enlaces:
                        motivo = f"La página {pagina} no proporcionó enlaces de recetas."
                        errores += 1
                        break
                    for meta in enlaces:
                        url = meta["url"]
                        if url in vistas:
                            duplicados += 1
                            continue
                        vistas.add(url)
                        time.sleep(random.uniform(3.5, 6.5))
                        resp, _ = peticion_segura(sesion, url, log=log)
                        fila = None
                        if resp is not None:
                            with resp:
                                fila = extraer_campos_receta(resp.text, meta)
                        if not fila or not fila["titulo"] or not any(
                            fila[campo] for campo in ("og", "fg", "abv", "ibu", "srm")
                        ):
                            errores += 1
                            log(f"Receta omitida: ficha inaccesible o incompleta ({url}).")
                            continue
                        if salida_csv is None:
                            salida_csv = recursos.enter_context(_abrir_para_anexar(ruta, columnas))
                        escritor, archivo = salida_csv
                        escritor.writerow(fila)
                        archivo.flush()
                        nuevos += 1
                        log(f"[{existentes + nuevos}/{max_recetas}] Guardada: {fila['titulo']}")
                        if existentes + nuevos >= max_recetas:
                            break
                    if existentes + nuevos >= max_recetas:
                        break
        except AccesoDenegado as error:
            errores += 1
            motivo = str(error)
    total = existentes + nuevos
    estado = "completo" if total >= max_recetas else f"parcial ({motivo})"
    log(f"Scraping {estado}. Existentes: {existentes}; nuevos: {nuevos}; "
        f"errores: {errores}; duplicados: {duplicados}; total válido: {total}/{max_recetas}.")
    return ruta

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Scraping de recetas de cerveza")
    parser.add_argument("--paginas", type=int, default=13)
    parser.add_argument("--max", type=int, default=250, dest="max_recetas")
    parser.add_argument("--paginas-extra", type=int, default=12)
    parser.add_argument("--salida", default=str(CSV_CRUDO))
    args = parser.parse_args()
    ejecutar_scraping_cervezas(
        paginas=args.paginas, max_recetas=args.max_recetas, archivo_salida=args.salida, paginas_extra=args.paginas_extra
    )
