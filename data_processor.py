"""
data_processor.py
=================
RESPONSABILIDAD DE ESTE ARCHIVO: limpiar y transformar los datos con Pandas y NumPy.
Recibe el JSON "crudo" que trajo api_client.py y devuelve una tabla ordenada y lista
para graficar.

>> EXPLICAR: "Los datos reales casi nunca vienen limpios. Este archivo es donde los
   dejamos listos para analizarlos."

PROBLEMAS QUE TRAÍAN LOS DATOS (y que resolvemos aquí):
  1. Todos los números venían como TEXTO (tipo "text" en la API).
  2. Los números venían en formato chileno: "1.202" (punto de miles) y
     "502,938" (coma decimal). Python no entiende ese formato directamente.
  3. La última fila era una fila de "Total" que NO es una comuna.
  4. Algunas comunas tenían 0 beneficiarios, lo que produce divisiones por cero.
  5. La región venía como número ("13") en vez de nombre ("Metropolitana").
"""

import numpy as np
import pandas as pd
from pandas import json_normalize

# ---------------------------------------------------------------------------
# 1. DICCIONARIOS DE APOYO
# ---------------------------------------------------------------------------
# >> EXPLICAR: la API trae el código de región (1 a 16). Con este diccionario
#    traducimos el código a un nombre que cualquier persona entienda.
NOMBRES_REGIONES = {
    15: "Arica y Parinacota",
    1: "Tarapacá",
    2: "Antofagasta",
    3: "Atacama",
    4: "Coquimbo",
    5: "Valparaíso",
    13: "Metropolitana",
    6: "O'Higgins",
    7: "Maule",
    16: "Ñuble",
    8: "Biobío",
    9: "La Araucanía",
    14: "Los Ríos",
    10: "Los Lagos",
    11: "Aysén",
    12: "Magallanes",
}

# >> EXPLICAR: agrupamos las regiones en zonas para poder comparar el norte,
#    el centro, el sur y el extremo austral del país.
ZONAS = {
    15: "Norte", 1: "Norte", 2: "Norte", 3: "Norte", 4: "Norte",
    5: "Centro", 13: "Centro", 6: "Centro", 7: "Centro",
    16: "Sur", 8: "Sur", 9: "Sur", 14: "Sur", 10: "Sur",
    11: "Austral", 12: "Austral",
}

# Orden de norte a sur (sirve para que los gráficos se vean ordenados geográficamente).
ORDEN_REGIONES = list(NOMBRES_REGIONES.values())

# >> EXPLICAR: renombramos las columnas a nombres cortos, en minúscula y sin
#    espacios ni símbolos. Así el código es más fácil de leer y escribir.
COLUMNAS_NUEVAS = {
    "Region": "codigo_region",
    "Codigo": "codigo_comuna",
    "Comuna": "comuna",
    "No Hombre": "beneficiarios_hombres",
    "Monto m$ Hombre": "monto_hombres_miles",
    "No Mujer": "beneficiarias_mujeres",
    "Monto m$ Mujer": "monto_mujeres_miles",
    "Total No": "total_beneficiarios",
    "Total Mto. m$": "monto_total_miles",
}

COLUMNAS_NUMERICAS = [
    "beneficiarios_hombres",
    "monto_hombres_miles",
    "beneficiarias_mujeres",
    "monto_mujeres_miles",
    "total_beneficiarios",
    "monto_total_miles",
]


# ---------------------------------------------------------------------------
# 2. FUNCIÓN AUXILIAR: CONVERTIR NÚMEROS EN FORMATO CHILENO
# ---------------------------------------------------------------------------
def convertir_numero_chileno(serie):
    """
    Convierte una columna de texto con números chilenos a números reales.
    Ejemplos:  "1.202" -> 1202      "502,938" -> 502.938

    >> EXPLICAR (paso a paso):
       1) .str.replace(".", "")  -> quita el punto de miles:   "1.202" -> "1202"
       2) .str.replace(",", ".") -> cambia la coma decimal:    "502,938" -> "502.938"
       3) pd.to_numeric(...)     -> transforma el texto en número.
          errors="coerce" significa: si algo no se puede convertir, déjalo como
          nulo (NaN) en vez de detener todo el programa.
    """
    texto = serie.astype(str).str.strip()
    texto = texto.str.replace(".", "", regex=False)
    texto = texto.str.replace(",", ".", regex=False)
    return pd.to_numeric(texto, errors="coerce")


# ---------------------------------------------------------------------------
# 3. FUNCIÓN PRINCIPAL DE LIMPIEZA
# ---------------------------------------------------------------------------
def procesar(data_json):
    """Recibe el JSON de la API y devuelve un DataFrame limpio."""

    # PASO 1 - Aplanar el JSON -------------------------------------------------
    # >> EXPLICAR: la API devuelve un JSON "anidado": las filas están dentro de
    #    data_json["result"]["records"]. json_normalize lo "aplana" y lo convierte
    #    en una tabla normal (DataFrame) con filas y columnas.
    df = json_normalize(data_json["result"]["records"])

    # PASO 2 - Ordenar columnas ------------------------------------------------
    # Quitamos "_id" (es un número interno de la API, no nos sirve) y renombramos.
    df = df.drop(columns=["_id"], errors="ignore")
    df = df.rename(columns=COLUMNAS_NUEVAS)

    # PASO 3 - Eliminar la fila "Total" ----------------------------------------
    # >> EXPLICAR: la última fila de la API dice "Total" en la columna región.
    #    Si la dejáramos, la sumaríamos dos veces y los resultados quedarían al doble.
    #    Convertimos la región a número: "Total" no es número, queda como NaN...
    df["codigo_region"] = pd.to_numeric(df["codigo_region"], errors="coerce")
    # ...y luego eliminamos las filas con región nula (o sea, la fila Total).
    df = df.dropna(subset=["codigo_region"])
    df["codigo_region"] = df["codigo_region"].astype(int)

    # PASO 4 - Convertir texto a números ---------------------------------------
    for columna in COLUMNAS_NUMERICAS:
        df[columna] = convertir_numero_chileno(df[columna])

    # PASO 5 - Eliminar nulos --------------------------------------------------
    # >> EXPLICAR: si alguna fila quedó con números vacíos o sin nombre de comuna,
    #    la eliminamos porque no se puede analizar.
    df = df.dropna(subset=COLUMNAS_NUMERICAS + ["comuna"])

    # PASO 6 - Quitar comunas sin beneficiarios --------------------------------
    # >> EXPLICAR: hay comunas (ej. Antártica y Río Verde) con 0
    #    beneficiarios. Las sacamos porque no aportan información y además
    #    provocarían una división por cero al calcular el promedio.
    df = df[df["total_beneficiarios"] > 0].copy()

    # PASO 7 - Textos legibles -------------------------------------------------
    # "PUENTE ALTO" -> "Puente Alto"
    df["comuna"] = df["comuna"].str.strip().str.title()
    df["region"] = df["codigo_region"].map(NOMBRES_REGIONES)
    df["zona"] = df["codigo_region"].map(ZONAS)

    # PASO 8 - COLUMNAS CALCULADAS (requisito de la rúbrica) -------------------
    # >> EXPLICAR: estas columnas NO venían en la API, las creamos nosotros.

    # a) Monto promedio mensual por beneficiario, en pesos.
    #    Los montos vienen en MILES de pesos (m$), por eso multiplicamos por 1000.
    df["monto_promedio_pesos"] = (
        df["monto_total_miles"] * 1000 / df["total_beneficiarios"]
    ).round(0)

    # b) Porcentaje de mujeres entre los beneficiarios de la comuna.
    df["porcentaje_mujeres"] = (
        df["beneficiarias_mujeres"] / df["total_beneficiarios"] * 100
    ).round(1)

    # c) Variación % del monto promedio de la comuna respecto al promedio nacional.
    #    >> EXPLICAR: el promedio nacional se calcula como monto total / beneficiarios
    #       totales (promedio ponderado), no como el promedio de los promedios.
    promedio_nacional = df["monto_total_miles"].sum() * 1000 / df["total_beneficiarios"].sum()
    df["variacion_vs_nacional_pct"] = (
        (df["monto_promedio_pesos"] - promedio_nacional) / promedio_nacional * 100
    ).round(2)

    # d) Clasificación de la comuna según su cantidad de beneficiarios.
    #    >> EXPLICAR: np.select (NumPy) funciona como varios "if" en una sola línea:
    #       revisa las condiciones en orden y asigna la etiqueta que corresponda.
    condiciones = [
        df["total_beneficiarios"] >= 1000,
        df["total_beneficiarios"] >= 200,
    ]
    etiquetas = ["Alta (1.000 o más)", "Media (200 a 999)"]
    df["demanda"] = np.select(condiciones, etiquetas, default="Baja (menos de 200)")

    # PASO 9 - Orden final -----------------------------------------------------
    df["codigo_comuna"] = df["codigo_comuna"].astype(str)
    columnas_finales = [
        "zona", "region", "codigo_comuna", "comuna",
        "beneficiarios_hombres", "beneficiarias_mujeres", "total_beneficiarios",
        "porcentaje_mujeres", "monto_hombres_miles", "monto_mujeres_miles",
        "monto_total_miles", "monto_promedio_pesos", "variacion_vs_nacional_pct",
        "demanda",
    ]
    df = df[columnas_finales].reset_index(drop=True)

    # Convertimos los conteos de personas a enteros (no existen 2,5 personas).
    for columna in ["beneficiarios_hombres", "beneficiarias_mujeres", "total_beneficiarios"]:
        df[columna] = df[columna].astype(int)

    return df


# ---------------------------------------------------------------------------
# 4. MÉTRICAS DE IMPACTO (las usa app.py en los st.metric)
# ---------------------------------------------------------------------------
def calcular_metricas(df_filtrado, df_completo):
    """
    Calcula los indicadores de la selección actual y los compara con el país.

    >> EXPLICAR: la rúbrica pide métricas que no sean solo sumas. Por eso además
       del total calculamos promedios ponderados y la variación % respecto al
       promedio nacional, que es lo que realmente sirve para comparar.
    """
    beneficiarios = int(df_filtrado["total_beneficiarios"].sum())
    monto_mensual_pesos = df_filtrado["monto_total_miles"].sum() * 1000

    # Promedio ponderado de la selección y del país.
    promedio_seleccion = monto_mensual_pesos / beneficiarios if beneficiarios else 0
    promedio_pais = (
        df_completo["monto_total_miles"].sum() * 1000 / df_completo["total_beneficiarios"].sum()
    )
    variacion = (promedio_seleccion - promedio_pais) / promedio_pais * 100 if beneficiarios else 0

    pct_mujeres = (
        df_filtrado["beneficiarias_mujeres"].sum() / beneficiarios * 100 if beneficiarios else 0
    )
    pct_mujeres_pais = (
        df_completo["beneficiarias_mujeres"].sum() / df_completo["total_beneficiarios"].sum() * 100
    )

    participacion = beneficiarios / df_completo["total_beneficiarios"].sum() * 100

    # Brecha de género: cuánto menos (o más) recibe en promedio una mujer que un hombre.
    # >> EXPLICAR: si la brecha es negativa, las mujeres reciben en promedio un monto
    #    menor que los hombres. Esto es un hallazgo con valor social.
    hombres = df_filtrado["beneficiarios_hombres"].sum()
    mujeres = df_filtrado["beneficiarias_mujeres"].sum()
    promedio_hombres = df_filtrado["monto_hombres_miles"].sum() * 1000 / hombres if hombres else 0
    promedio_mujeres = df_filtrado["monto_mujeres_miles"].sum() * 1000 / mujeres if mujeres else 0
    brecha = (
        (promedio_mujeres - promedio_hombres) / promedio_hombres * 100 if promedio_hombres else 0
    )

    return {
        "beneficiarios": beneficiarios,
        "participacion_pct": participacion,
        "monto_mensual_millones": monto_mensual_pesos / 1_000_000,
        "promedio_seleccion": promedio_seleccion,
        "promedio_pais": promedio_pais,
        "variacion_pct": variacion,
        "pct_mujeres": pct_mujeres,
        "diferencia_mujeres_pp": pct_mujeres - pct_mujeres_pais,
        "promedio_hombres": promedio_hombres,
        "promedio_mujeres": promedio_mujeres,
        "brecha_genero_pct": brecha,
        "comunas": len(df_filtrado),
    }


def resumen_por_region(df):
    """Agrupa los datos por región (lo usan los gráficos de barras)."""
    # >> EXPLICAR: groupby junta todas las comunas de una misma región y suma sus valores.
    resumen = (
        df.groupby("region", as_index=False)[
            ["beneficiarios_hombres", "beneficiarias_mujeres", "total_beneficiarios", "monto_total_miles"]
        ].sum()
    )
    resumen["monto_promedio_pesos"] = (
        resumen["monto_total_miles"] * 1000 / resumen["total_beneficiarios"]
    ).round(0)
    # Ordenamos de norte a sur usando la lista ORDEN_REGIONES.
    resumen["region"] = pd.Categorical(resumen["region"], categories=ORDEN_REGIONES, ordered=True)
    return resumen.sort_values("region").reset_index(drop=True)
