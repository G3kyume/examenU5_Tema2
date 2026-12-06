# Registro de reglas de limpieza (Fase 2)

_Archivo generado automáticamente por `src/limpieza.py`. No editar a mano._

## Resumen

| filas_crudas | filas_limpias | nulos_antes | nulos_despues | familias_estilo | recetas_con_outlier |
|---|---|---|---|---|---|
| 250 | 241 | 103 | 0 | 14 | 51 |

## Reglas aplicadas (en orden)

| fase | regla | filas/valores afectados |
|---|---|---|
| Formato | Método de cocción normalizado a mayúsculas iniciales (ALL GRAIN -> All Grain) | 2 |
| Unidades | OG en °Plato convertida a SG: 1 + P/(258.6 - 0.88·P) | 2 |
| Unidades | FG en °Plato convertida a SG: 1 + P/(258.6 - 0.88·P) | 2 |
| Unidades | SRM reportado en escala EBC convertido: SRM = EBC / 1.97 | 6 |
| Unidades | Tamaño de lote en galones convertido a litros (× 3.785) | 190 |
| Unidades | Temperatura de fermentación en °F convertida a °C: (F − 32)·5/9 | 110 |
| Numérico | Campos OG, FG, ABV, IBU, SRM, hervor, lote, eficiencia y temperatura convertidos de texto a número (regex del último número) | 250 |
| Estilos | Bebidas que no son cerveza eliminadas (hidromiel, sidra, root beer…): No Profile Selected, Dry Mead, Fruit Cider, Common Cider | 4 |
| Rangos | OG fuera de [1.0, 1.2] -> faltante | 0 |
| Rangos | FG fuera de [0.99, 1.06] -> faltante | 0 |
| Rangos | ABV fuera de [0.5, 20.0] -> faltante | 0 |
| Rangos | IBU fuera de [0.0, 150.0] -> faltante | 2 |
| Rangos | SRM fuera de [1.0, 80.0] -> faltante | 0 |
| Rangos | FG ≥ OG (imposible: la levadura no agrega azúcar) -> FG faltante | 0 |
| Rangos | tiempo_hervor_min ≤ 0 -> faltante | 0 |
| Rangos | tamano_lote_l ≤ 0 -> faltante | 0 |
| Rangos | eficiencia_pct ≤ 0 -> faltante | 0 |
| Rangos | Eficiencia > 100 % -> faltante | 0 |
| Rangos | Temperatura de fermentación fuera de [0, 40] °C -> faltante (probable temperatura de maceración) | 1 |
| Estilos | 65 estilos originales agrupados en 14 familias por palabra clave | 246 |
| Estilos | Estilo 'No Profile Selected' o vacío -> sin estilo | 3 |
| Duplicados | Misma URL | 0 |
| Duplicados | Misma combinación nombre de receta + estilo | 2 |
| Faltantes | Filas sin estilo eliminadas (no se pueden agrupar) | 3 |
| Faltantes | Filas con menos de 3 de las 5 métricas eliminadas | 0 |
| Faltantes | ABV faltante recalculado: (OG − FG) × 131.25 | 0 |
| Faltantes | ibu imputado con la mediana de su estilo | 2 |
| Faltantes | temp_fermentacion_c imputado con la mediana de su estilo | 87 |
| Outliers | Regla IQR por estilo (Q1 − 1.5·IQR, Q3 + 1.5·IQR), estilos con ≥ 5 recetas; se marcan en `es_outlier` y NO se eliminan | 51 |

## Rangos válidos usados

| métrica | mínimo | máximo |
|---|---|---|
| OG | 1.0 | 1.2 |
| FG | 0.99 | 1.06 |
| ABV | 0.5 | 20.0 |
| IBU | 0.0 | 150.0 |
| SRM | 1.0 | 80.0 |

## Normalización de estilos (original → familia)

| estilo_original | estilo | recetas |
|---|---|---|
| Irish Red Ale | Amber/Red | 10 |
| American Amber Ale | Amber/Red | 6 |
| Strong Scotch Ale | Amber/Red | 2 |
| Saison | Belgian/Saison | 7 |
| Belgian Golden Strong Ale | Belgian/Saison | 5 |
| Belgian Tripel | Belgian/Saison | 4 |
| Belgian Blond Ale | Belgian/Saison | 3 |
| Belgian Dark Strong Ale | Belgian/Saison | 1 |
| Belgian Pale Ale | Belgian/Saison | 1 |
| Trappist Single | Belgian/Saison | 1 |
| Blonde Ale | Blonde/Cream | 4 |
| Cream Ale | Blonde/Cream | 4 |
| Kölsch | Blonde/Cream | 3 |
| American Brown Ale | Brown | 3 |
| Northern English Brown | Brown | 2 |
| American IPA | IPA | 44 |
| Specialty IPA: New England IPA | IPA | 10 |
| Imperial IPA | IPA | 7 |
| Double IPA | IPA | 6 |
| English IPA | IPA | 2 |
| Specialty IPA: Black IPA | IPA | 1 |
| Specialty IPA: White IPA | IPA | 1 |
| American Light Lager | Lager | 6 |
| Light American Lager | Lager | 5 |
| American Lager | Lager | 3 |
| International Pale Lager | Lager | 3 |
| Czech Dark Lager | Lager | 2 |
| Czech Premium Pale Lager | Lager | 2 |
| Munich Helles | Lager | 2 |
| Oktoberfest/Märzen | Lager | 2 |
| Premium American Lager | Lager | 2 |
| Dark American Lager | Lager | 1 |
| Märzen | Lager | 1 |
| Traditional Bock | Lager | 1 |
| Clone Beer | Other | 1 |
| American Pale Ale | Pale Ale | 17 |
| Best Bitter | Pale Ale | 1 |
| Extra Special/Strong Bitter (ESB) | Pale Ale | 1 |
| Special/Best/Premium Bitter | Pale Ale | 1 |
| Bohemian Pilsener | Pilsner | 3 |
| German Pilsner (Pils) | Pilsner | 3 |
| German Pils | Pilsner | 2 |
| Classic American Pilsner | Pilsner | 1 |
| Robust Porter | Porter | 6 |
| English Porter | Porter | 1 |
| Flanders Red Ale | Sour | 1 |
| Mixed-Fermentation Sour Beer | Sour | 1 |
| Fruit Beer | Specialty | 2 |
| Holiday/Winter Special Spiced Beer | Specialty | 2 |
| Specialty Beer | Specialty | 2 |
| Winter Seasonal Beer | Specialty | 1 |
| Wood-Aged Beer | Specialty | 1 |
| Russian Imperial Stout | Stout | 5 |
| American Stout | Stout | 3 |
| Imperial Stout | Stout | 3 |
| Oatmeal Stout | Stout | 3 |
| Sweet Stout | Stout | 3 |
| Dry Stout | Stout | 1 |
| Witbier | Wheat | 8 |
| Weizen/Weissbier | Wheat | 6 |
| Weissbier | Wheat | 3 |
| American Wheat Beer | Wheat | 2 |
| American Wheat or Rye Beer | Wheat | 1 |
| Dunkelweizen | Wheat | 1 |
| No Profile Selected | <NA> | 2 |
| <NA> | <NA> | 1 |

## Outliers detectados por estilo

Se conservan en el dataset (son recetas reales, p. ej. una IPA muy amarga); la columna `es_outlier` permite filtrarlos en el análisis.


| estilo | metrica | titulo | valor | limite_inf | limite_sup |
|---|---|---|---|---|---|
| Amber/Red | OG | Nugget Nectar Clone | 1.075 | 1.04 | 1.075 |
| Amber/Red | OG | Backwoods Bastard Clone | 1.107 | 1.04 | 1.075 |
| Amber/Red | OG | Founders Brewing Co. - Dirty Bastard Clone | 1.087 | 1.04 | 1.075 |
| Amber/Red | FG | Backwoods Bastard Clone | 1.033 | 1.005 | 1.022 |
| Amber/Red | ABV | Jeremiah Red Clone | 7.1 | 4.362 | 6.662 |
| Amber/Red | ABV | Nugget Nectar Clone | 7.5 | 4.362 | 6.662 |
| Amber/Red | ABV | IRISH RED ALE | 4.3 | 4.362 | 6.662 |
| Amber/Red | ABV | Backwoods Bastard Clone | 10.9 | 4.362 | 6.662 |
| Amber/Red | ABV | Founders Brewing Co. - Dirty Bastard Clone | 8.6 | 4.362 | 6.662 |
| Amber/Red | IBU | Nugget Nectar Clone | 93.0 | 4.937 | 53.638 |
| Amber/Red | SRM | Kilkenny Irish Cream Ale Clone | 27.6 | 2.125 | 26.325 |
| Amber/Red | SRM | Backwoods Bastard Clone | 31.0 | 2.125 | 26.325 |
| Belgian/Saison | FG | The Devil is in the Details (Duvel Clone) | 1.005 | 1.006 | 1.019 |
| Belgian/Saison | FG | Leffe Clone - 20L | 1.022 | 1.006 | 1.019 |
| Belgian/Saison | FG | Leffe Blonde Clone v2 | 1.02 | 1.006 | 1.019 |
| Belgian/Saison | FG | Pauwel Kwak Clone | 1.023 | 1.006 | 1.019 |
| Belgian/Saison | SRM | Rochefort 10 clone | 20.9 | -0.5 | 12.3 |
| Belgian/Saison | SRM | Seizoen Pompoen  (Pumpkin Saison) | 13.0 | -0.5 | 12.3 |
| Blonde/Cream | IBU | German Kolsch | 30.8 | 17.15 | 29.15 |
| Blonde/Cream | SRM | Vanilla Caramel Cream Ale | 10.1 | 2.125 | 6.325 |
| IPA | OG | Pliny the Younger Clone | 1.102 | 1.041 | 1.096 |
| IPA | OG | Hazed and Confused (New England Double IPA) | 1.097 | 1.041 | 1.096 |
| IPA | FG | Mango Maya Milkshake IPA | 1.031 | 1.004 | 1.028 |
| IPA | ABV | Mango Habanero IPA | 8.9 | 4.95 | 8.55 |
| IPA | ABV | Pliny the Younger Clone | 10.3 | 4.95 | 8.55 |
| IPA | ABV | Hazed and Confused (New England Double IPA) | 9.1 | 4.95 | 8.55 |
| IPA | ABV | Bell's Hopslam Clone | 9.8 | 4.95 | 8.55 |
| IPA | ABV | Bonnie and Clyde Mango Milkshake NEIPA. We used to be good but then we got bored | 4.8 | 4.95 | 8.55 |
| IPA | IBU | Easy Imperial IPA (Double IPA) | 126.1 | 13.613 | 115.912 |
| IPA | IBU | Heady Topper Clone | 123.5 | 13.613 | 115.912 |
| IPA | IBU | Bell's Hopslam Clone | 141.7 | 13.613 | 115.912 |
| IPA | IBU | Hazy Jane Clone | 0.0 | 13.613 | 115.912 |
| IPA | SRM | Hop Notch Clone | 14.3 | 1.263 | 13.362 |
| IPA | SRM | Clone - Firestone Wookey Jack - Black Rye IPA | 40.0 | 1.263 | 13.362 |
| Lager | OG | Sam Adams Octoberfest Clone | 1.072 | 1.03 | 1.063 |
| Lager | OG | Bakke Brygg Julelager 25 L | 1.067 | 1.03 | 1.063 |
| Lager | FG | Sam Adams Octoberfest Clone | 1.021 | 1.001 | 1.02 |
| Lager | ABV | Michelob Ultra | 3.3 | 3.475 | 6.075 |
| Lager | ABV | Sam Adams Octoberfest Clone | 6.7 | 3.475 | 6.075 |
| Lager | ABV | Bakke Brygg Julelager 25 L | 6.5 | 3.475 | 6.075 |
| Lager | ABV | Modelo Especial | 6.1 | 3.475 | 6.075 |
| Lager | SRM | Sam Adams Octoberfest Clone | 41.0 | -5.475 | 15.925 |
| Lager | SRM | Kozel Dark Clone | 21.9 | -5.475 | 15.925 |
| Lager | SRM | Bakke Brygg Julelager 25 L | 19.0 | -5.475 | 15.925 |
| Lager | SRM | Aecht Schlenkerla Rauchbier Clone | 23.0 | -5.475 | 15.925 |
| Lager | SRM | Czech Dark Lager | 25.3 | -5.475 | 15.925 |
| Lager | SRM | Shiner Bock | 17.7 | -5.475 | 15.925 |
| Lager | SRM | Shiner Bock Clone | 18.2 | -5.475 | 15.925 |
| Pale Ale | ABV | Dale's Pale Ale Clone | 6.6 | 4.5 | 6.3 |
| Pale Ale | ABV | Fullers London Pride | 4.3 | 4.5 | 6.3 |
| Pale Ale | ABV | Mosaic SMASH Pale Ale | 6.5 | 4.5 | 6.3 |
| Pale Ale | ABV | Yorkshire Bitter | 4.3 | 4.5 | 6.3 |
| Pale Ale | ABV | Hoppy Pale Ale | 6.4 | 4.5 | 6.3 |
| Pale Ale | IBU | Dale's Pale Ale Clone | 83.7 | 24.688 | 49.188 |
| Pale Ale | IBU | Stone & Wood Pacific Ale | 15.6 | 24.688 | 49.188 |
| Pale Ale | IBU | Hill Farmstead Edward Clone | 49.5 | 24.688 | 49.188 |
| Pale Ale | IBU | Hoppy Pale Ale | 63.6 | 24.688 | 49.188 |
| Pilsner | SRM | Samuel Adams - Boston Lager Clone | 9.9 | 2.2 | 4.6 |
| Porter | OG | Breck Vanilla Porter Clone | 1.053 | 1.056 | 1.066 |
| Porter | OG | Sweet Baby Jesus Clone | 1.08 | 1.056 | 1.066 |
| Porter | ABV | Sweet Baby Jesus Clone | 7.8 | 4.7 | 7.1 |
| Porter | IBU | Breck Vanilla Porter Clone | 16.6 | 22.9 | 43.7 |
| Specialty | FG | Kentucky Bourbon Barrel Ale | 1.033 | 1.007 | 1.031 |
| Stout | SRM | White Stout | 10.6 | 18.7 | 66.5 |
| Wheat | FG | Kronenbourg Blanc clone (Été dans une verre) | 1.007 | 1.011 | 1.014 |
| Wheat | FG | Blue Moon Clone | 1.01 | 1.011 | 1.014 |
| Wheat | SRM | VGB Paulaner Hefe-Weissbier clone | 7.7 | 2.8 | 5.2 |
| Wheat | SRM | Traditional Dunkelweizen | 15.4 | 2.8 | 5.2 |
| Wheat | SRM | Erdinger Hefeweize Clone | 6.9 | 2.8 | 5.2 |
