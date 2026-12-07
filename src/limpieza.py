"""Fase 2 — Limpieza y preprocesamiento del CSV crudo.

Entrada : data/cervezas.csv          (generado por src/scraping.py)
Salida  : data/cervezas_limpios.csv
          docs/reglas_limpieza.md    (registro de reglas aplicadas + outliers)

Uso:
    python -m src.limpieza
"""

from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
CSV_CRUDO = RAIZ_PROYECTO / "data" / "cervezas.csv"
CSV_LIMPIO = RAIZ_PROYECTO / "data" / "cervezas_limpios.csv"
MD_REGLAS = RAIZ_PROYECTO / "docs" / "reglas_limpieza.md"

METRICAS = ["og", "fg", "abv", "ibu", "srm"]

# Rangos válidos (fuera de ellos el valor se considera imposible -> NaN)
RANGOS_VALIDOS = {
    "og": (1.000, 1.200),   # densidad original en SG
    "fg": (0.990, 1.060),   # densidad final en SG
    "abv": (0.5, 20.0),     # % alcohol; < 0.5 sería "sin alcohol", > 20 imposible por fermentación normal
    "ibu": (0.0, 150.0),    # IBU calculado; > 150 no es perceptible ni realista
    "srm": (1.0, 80.0),     # escala SRM; > 80 es negro opaco fuera de escala útil
}

# Familias de estilo. El orden importa: se asigna la PRIMERA familia cuya
# palabra clave aparezca en el estilo (p. ej. "Belgian IPA" -> IPA,
# "Dunkelweizen" -> Wheat antes que Lager).
FAMILIAS_ESTILO = [
    ("IPA", ["ipa", "india pale"]),
    ("Stout", ["stout"]),
    ("Porter", ["porter"]),
    ("Sour", ["sour", "gose", "berliner", "lambic", "gueuze", "flanders", "wild"]),
    ("Wheat", ["weizen", "weiss", "wheat", "wit", "hefe"]),
    ("Pilsner", ["pils"]),
    ("Belgian/Saison", ["belgian", "saison", "dubbel", "tripel", "quad", "farmhouse", "biere de garde", "trappist"]),
    ("Lager", ["lager", "bock", "märzen", "marzen", "oktoberfest", "helles", "dunkel",
               "vienna", "schwarz", "festbier", "rauchbier"]),
    ("Pale Ale", ["pale ale", "bitter", "esb"]),
    ("Blonde/Cream", ["blonde", "blond", "cream ale", "kölsch", "kolsch", "golden"]),
    ("Amber/Red", ["amber", "red", "scottish", "scotch"]),
    ("Brown", ["brown", "mild"]),
    ("Specialty", ["spice", "fruit", "winter", "holiday", "pumpkin", "herb", "smoke",
                   "specialty", "experimental", "seasonal", "honey", "coffee", "chocolate", "wood", "barrel"]),
]

ESTILOS_SIN_DATO = {"no profile selected", "", "none", "nan"}

# Bebidas que el sitio publica junto a las cervezas pero NO son cerveza
# (sin lúpulo/malta o sin hervor): se excluyen del análisis.
NO_CERVEZA = ["mead", "cider", "perry", "root beer", "kombucha", "seltzer", "wine"]


class Registro:
    """Acumula las reglas aplicadas y cuántas filas/valores afectó cada una."""

    def __init__(self, log: Callable = print):
        self.reglas: list[dict] = []
        self.log = log

    def agregar(self, fase: str, regla: str, afectados: int) -> None:
        self.reglas.append({"fase": fase, "regla": regla, "afectados": int(afectados)})
        self.log(f"[{fase}] {regla} -> {afectados}")


# ---------------------------------------------------------------------------
# Paso 1: texto crudo -> número
# ---------------------------------------------------------------------------
def _numero(serie: pd.Series) -> pd.Series:
    """Toma el último número del texto: 'ABV (standard): 6.5%' -> 6.5."""
    return pd.to_numeric(
        serie.astype("string").str.extract(r"([\d]+(?:\.\d+)?)\s*\D*$")[0], errors="coerce"
    ).astype("float64")


def plato_a_sg(plato: pd.Series) -> pd.Series:
    """Conversión estándar grados Plato -> gravedad específica."""
    return 1 + plato / (258.6 - 0.88 * plato)


def convertir_a_numerico(crudo: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    df = pd.DataFrame({
        "titulo": crudo["titulo"].astype("string").str.strip(),
        "estilo_original": crudo["estilo"].astype("string").str.strip(),
        "metodo_coccion": crudo["metodo_coccion"].astype("string").str.strip().str.title()
                          .replace({"Biab": "BIAB"}),
        "levadura": crudo["levadura"].astype("string").str.strip(),
        "url": crudo["url"],
    })
    reg.agregar("Formato", "Método de cocción normalizado a mayúsculas iniciales (ALL GRAIN -> All Grain)",
                (crudo["metodo_coccion"].astype("string").str.strip() != df["metodo_coccion"]).sum())

    # OG / FG: SG o °Plato
    for col in ["og", "fg"]:
        valor = _numero(crudo[col])
        es_plato = crudo[col].astype("string").str.contains("°P", na=False) | (valor > 2)
        valor = valor.where(~es_plato, plato_a_sg(valor))
        df[col] = valor.round(3)
        reg.agregar("Unidades", f"{col.upper()} en °Plato convertida a SG: 1 + P/(258.6 - 0.88·P)",
                    es_plato.sum())

    df["abv"] = _numero(crudo["abv"])
    df["ibu"] = _numero(crudo["ibu"])

    # SRM: algunos métodos reportan EBC (europeo). SRM = EBC / 1.97
    srm = _numero(crudo["srm"])
    es_ebc = crudo["srm"].astype("string").str.contains("ebc", case=False, na=False)
    df["srm"] = srm.where(~es_ebc, srm / 1.97).round(1)
    reg.agregar("Unidades", "SRM reportado en escala EBC convertido: SRM = EBC / 1.97", es_ebc.sum())

    df["tiempo_hervor_min"] = _numero(crudo["tiempo_hervor"])

    # Lote: galones -> litros
    lote = _numero(crudo["tamano_lote"])
    en_galones = crudo["tamano_lote"].astype("string").str.contains("gallon", case=False, na=False)
    df["tamano_lote_l"] = lote.where(~en_galones, lote * 3.785).round(2)
    reg.agregar("Unidades", "Tamaño de lote en galones convertido a litros (× 3.785)", en_galones.sum())

    df["eficiencia_pct"] = _numero(crudo["eficiencia"])

    # Temperatura: °F -> °C
    temp = _numero(crudo["temp_fermentacion"])
    en_f = crudo["temp_fermentacion"].astype("string").str.contains("°F", na=False)
    df["temp_fermentacion_c"] = temp.where(~en_f, (temp - 32) * 5 / 9).round(1)
    reg.agregar("Unidades", "Temperatura de fermentación en °F convertida a °C: (F − 32)·5/9", en_f.sum())

    reg.agregar("Numérico", "Campos OG, FG, ABV, IBU, SRM, hervor, lote, eficiencia y temperatura "
                "convertidos de texto a número (regex del último número)", len(df))
    return df


# ---------------------------------------------------------------------------
# Paso 2: rangos inválidos
# ---------------------------------------------------------------------------
def invalidar_rangos(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    for col, (minimo, maximo) in RANGOS_VALIDOS.items():
        fuera = df[col].notna() & ((df[col] < minimo) | (df[col] > maximo))
        df.loc[fuera, col] = np.nan
        reg.agregar("Rangos", f"{col.upper()} fuera de [{minimo}, {maximo}] -> faltante", fuera.sum())

    fg_mayor = df["fg"].notna() & df["og"].notna() & (df["fg"] >= df["og"])
    df.loc[fg_mayor, "fg"] = np.nan
    reg.agregar("Rangos", "FG ≥ OG (imposible: la levadura no agrega azúcar) -> FG faltante", fg_mayor.sum())

    for col in ["tiempo_hervor_min", "tamano_lote_l", "eficiencia_pct"]:
        negativos = df[col].notna() & (df[col] <= 0)
        df.loc[negativos, col] = np.nan
        reg.agregar("Rangos", f"{col} ≤ 0 -> faltante", negativos.sum())
    eff = df["eficiencia_pct"] > 100
    df.loc[eff, "eficiencia_pct"] = np.nan
    reg.agregar("Rangos", "Eficiencia > 100 % -> faltante", eff.sum())

    # La levadura muere por encima de ~40 °C: valores así suelen ser la
    # temperatura de maceración capturada por error (p. ej. 150 °F = 65.6 °C).
    temp = df["temp_fermentacion_c"].notna() & ~df["temp_fermentacion_c"].between(0, 40)
    df.loc[temp, "temp_fermentacion_c"] = np.nan
    reg.agregar("Rangos", "Temperatura de fermentación fuera de [0, 40] °C -> faltante "
                "(probable temperatura de maceración)", temp.sum())
    return df


# ---------------------------------------------------------------------------
# Paso 3: normalización de estilos
# ---------------------------------------------------------------------------
def familia_estilo(estilo: str | None) -> str | None:
    if estilo is None or pd.isna(estilo) or estilo.strip().lower() in ESTILOS_SIN_DATO:
        return None
    texto = estilo.lower()
    for familia, claves in FAMILIAS_ESTILO:
        if any(clave in texto for clave in claves):
            return familia
    return "Other"


def excluir_no_cerveza(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    texto = (df["estilo_original"].fillna("") + " " + df["titulo"].fillna("")).str.lower()
    no_cerveza = texto.str.contains("|".join(NO_CERVEZA), regex=True)
    reg.agregar("Estilos", "Bebidas que no son cerveza eliminadas (hidromiel, sidra, root beer…): "
                + ", ".join(df.loc[no_cerveza, "estilo_original"].dropna().unique()), no_cerveza.sum())
    return df[~no_cerveza].reset_index(drop=True)


def normalizar_estilos(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    df["estilo"] = df["estilo_original"].map(familia_estilo)
    reg.agregar("Estilos", f"{df['estilo_original'].nunique()} estilos originales agrupados en "
                f"{df['estilo'].nunique()} familias por palabra clave", len(df))
    sin_estilo = df["estilo"].isna()
    reg.agregar("Estilos", "Estilo 'No Profile Selected' o vacío -> sin estilo", sin_estilo.sum())
    return df


# ---------------------------------------------------------------------------
# Paso 4: duplicados
# ---------------------------------------------------------------------------
def eliminar_duplicados(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    antes = len(df)
    df = df.drop_duplicates(subset="url")
    reg.agregar("Duplicados", "Misma URL", antes - len(df))

    antes = len(df)
    clave = df["titulo"].str.lower().str.strip() + "|" + df["estilo_original"].str.lower().fillna("")
    df = df[~clave.duplicated()]
    reg.agregar("Duplicados", "Misma combinación nombre de receta + estilo", antes - len(df))
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Paso 5: faltantes
# ---------------------------------------------------------------------------
def tratar_faltantes(df: pd.DataFrame, reg: Registro) -> pd.DataFrame:
    antes = len(df)
    df = df[df["estilo"].notna()]
    reg.agregar("Faltantes", "Filas sin estilo eliminadas (no se pueden agrupar)", antes - len(df))

    antes = len(df)
    df = df[df[METRICAS].notna().sum(axis=1) >= 3]
    reg.agregar("Faltantes", "Filas con menos de 3 de las 5 métricas eliminadas", antes - len(df))

    # ABV recalculado a partir de OG y FG (fórmula estándar)
    recalc = df["abv"].isna() & df["og"].notna() & df["fg"].notna()
    df.loc[recalc, "abv"] = ((df.loc[recalc, "og"] - df.loc[recalc, "fg"]) * 131.25).round(1)
    reg.agregar("Faltantes", "ABV faltante recalculado: (OG − FG) × 131.25", recalc.sum())

    # Resto de métricas: mediana del estilo; si el estilo no tiene datos, mediana global
    for col in METRICAS + ["tiempo_hervor_min", "tamano_lote_l", "eficiencia_pct", "temp_fermentacion_c"]:
        faltan = df[col].isna()
        if not faltan.any():
            continue
        mediana_estilo = df.groupby("estilo")[col].transform("median")
        df[col] = df[col].fillna(mediana_estilo).fillna(df[col].median())
        reg.agregar("Faltantes", f"{col} imputado con la mediana de su estilo", faltan.sum())

    df["levadura"] = df["levadura"].fillna("Desconocida")
    return df.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Paso 6: outliers por estilo (se documentan, no se eliminan)
# ---------------------------------------------------------------------------
def detectar_outliers(df: pd.DataFrame, reg: Registro, min_por_estilo: int = 5) -> tuple[pd.DataFrame, pd.DataFrame]:
    marcas = pd.DataFrame(False, index=df.index, columns=METRICAS)
    detalle = []
    for estilo, grupo in df.groupby("estilo"):
        if len(grupo) < min_por_estilo:
            continue
        for col in METRICAS:
            q1, q3 = grupo[col].quantile([0.25, 0.75])
            iqr = q3 - q1
            lim_inf, lim_sup = q1 - 1.5 * iqr, q3 + 1.5 * iqr
            fuera = grupo[(grupo[col] < lim_inf) | (grupo[col] > lim_sup)]
            marcas.loc[fuera.index, col] = True
            for idx, fila in fuera.iterrows():
                detalle.append({
                    "estilo": estilo, "metrica": col.upper(), "titulo": fila["titulo"],
                    "valor": fila[col], "limite_inf": round(lim_inf, 3), "limite_sup": round(lim_sup, 3),
                })
    df["es_outlier"] = marcas.any(axis=1)
    df["outlier_en"] = marcas.apply(lambda f: ",".join(c.upper() for c in METRICAS if f[c]), axis=1)
    reg.agregar("Outliers", f"Regla IQR por estilo (Q1 − 1.5·IQR, Q3 + 1.5·IQR), estilos con ≥ {min_por_estilo} "
                "recetas; se marcan en `es_outlier` y NO se eliminan", int(df["es_outlier"].sum()))
    return df, pd.DataFrame(detalle)


# ---------------------------------------------------------------------------
# Reporte
# ---------------------------------------------------------------------------
def _tabla_md(df: pd.DataFrame) -> str:
    if df.empty:
        return "_(ninguno)_\n"
    cols = list(df.columns)
    lineas = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, fila in df.iterrows():
        lineas.append("| " + " | ".join(str(fila[c]).replace("|", "/") for c in cols) + " |")
    return "\n".join(lineas) + "\n"


def escribir_reporte(reg: Registro, resumen: dict, outliers: pd.DataFrame,
                     estilos: pd.DataFrame, ruta: Path) -> None:
    ruta.parent.mkdir(parents=True, exist_ok=True)
    reglas = pd.DataFrame(reg.reglas).rename(columns={"afectados": "filas/valores afectados"})
    texto = [
        "# Registro de reglas de limpieza (Fase 2)\n",
        "_Archivo generado automáticamente por `src/limpieza.py`. No editar a mano._\n",
        "## Resumen\n",
        _tabla_md(pd.DataFrame([resumen])),
        "## Reglas aplicadas (en orden)\n",
        _tabla_md(reglas),
        "## Rangos válidos usados\n",
        _tabla_md(pd.DataFrame(
            [{"métrica": k.upper(), "mínimo": v[0], "máximo": v[1]} for k, v in RANGOS_VALIDOS.items()])),
        "## Normalización de estilos (original → familia)\n",
        _tabla_md(estilos),
        "## Outliers detectados por estilo\n",
        "Se conservan en el dataset (son recetas reales, p. ej. una IPA muy amarga); "
        "la columna `es_outlier` permite filtrarlos en el análisis.\n\n",
        _tabla_md(outliers),
    ]
    ruta.write_text("\n".join(texto), encoding="utf-8")


def limpiar(
    entrada: Path = CSV_CRUDO,
    salida: Path = CSV_LIMPIO,
    reporte: Path = MD_REGLAS,
    log: Callable = print,
) -> tuple[pd.DataFrame, dict]:
    """Ejecuta toda la Fase 2. Devuelve el DataFrame limpio y un resumen."""
    reg = Registro(log)
    crudo = pd.read_csv(entrada, encoding="utf-8")
    nulos_antes = int(crudo.isna().sum().sum())

    df = convertir_a_numerico(crudo, reg)
    df = excluir_no_cerveza(df, reg)
    df = invalidar_rangos(df, reg)
    df = normalizar_estilos(df, reg)
    estilos = (df.groupby(["estilo_original", "estilo"], dropna=False).size()
               .reset_index(name="recetas").sort_values(["estilo", "recetas"], ascending=[True, False]))
    df = eliminar_duplicados(df, reg)
    df = tratar_faltantes(df, reg)
    df, outliers = detectar_outliers(df, reg)

    columnas = ["titulo", "estilo", "estilo_original", "metodo_coccion", *METRICAS,
                "tiempo_hervor_min", "tamano_lote_l", "eficiencia_pct", "temp_fermentacion_c",
                "levadura", "es_outlier", "outlier_en", "url"]
    df = df[columnas]
    Path(salida).parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(salida, index=False, encoding="utf-8")

    resumen = {
        "filas_crudas": len(crudo),
        "filas_limpias": len(df),
        "nulos_antes": nulos_antes,
        "nulos_despues": int(df[columnas[:-3]].isna().sum().sum()),
        "familias_estilo": df["estilo"].nunique(),
        "recetas_con_outlier": int(df["es_outlier"].sum()),
    }
    escribir_reporte(reg, resumen, outliers, estilos, Path(reporte))
    log(f"Limpieza terminada: {resumen}")
    return df, resumen


if __name__ == "__main__":
    import sys
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    limpiar()
