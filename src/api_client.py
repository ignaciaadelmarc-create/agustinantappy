"""
api_client.py
=============
RESPONSABILIDAD DE ESTE ARCHIVO: conectarse a la API pública y traer los datos.
Aquí NO se limpia nada ni se grafica nada: solo se "va a buscar" la información.

>> EXPLICAR: "Separamos la conexión a la API en su propio archivo para que, si
   mañana cambia la API o la URL, solo tengamos que tocar este archivo y nada más."
"""

import json
from pathlib import Path

import requests

# ---------------------------------------------------------------------------
# 1. CONFIGURACIÓN DE LA API
# ---------------------------------------------------------------------------
# >> EXPLICAR: datos.gob.cl es el portal de datos abiertos del Estado de Chile.
#    Funciona con un sistema llamado CKAN, que trae una API lista para usar.
#    El endpoint "datastore_search" nos devuelve las filas de una tabla en JSON.
URL_API = "https://datos.gob.cl/api/3/action/datastore_search"

# >> EXPLICAR: cada tabla (recurso) del portal tiene un identificador único.
#    Este ID corresponde a "APS Vejez-012026": Aporte Previsional Solidario de
#    Vejez, enero 2026, publicado por el Instituto de Previsión Social (IPS).
RESOURCE_ID = "ba1f304c-3547-4627-8e40-1481d88d3749"

# >> EXPLICAR: si la API se cae o no responde, la app no se rompe: usa una copia
#    de respaldo (mismo formato JSON) guardada en la carpeta /data del repositorio.
RUTA_RESPALDO = Path(__file__).resolve().parent.parent / "data" / "respaldo_aps.json"


# ---------------------------------------------------------------------------
# 2. FUNCIÓN QUE LLAMA A LA API
# ---------------------------------------------------------------------------
def obtener_datos_api(limite=1000):
    """Hace la petición GET a la API y devuelve el JSON como diccionario de Python."""

    # >> EXPLICAR: "params" son los filtros que van en la URL (?resource_id=...&limit=...).
    #    Pedimos hasta 1000 filas; la tabla tiene 347, así que llegan todas de una vez.
    parametros = {"resource_id": RESOURCE_ID, "limit": limite}

    # >> EXPLICAR: requests.get es la línea que realmente "llama" a la API.
    #    timeout=20 significa: si en 20 segundos no responde, nos rendimos.
    respuesta = requests.get(URL_API, params=parametros, timeout=20)

    # >> EXPLICAR: raise_for_status() lanza un error si la API respondió con un
    #    código de falla (por ejemplo 404 "no encontrado" o 500 "error del servidor").
    respuesta.raise_for_status()

    # >> EXPLICAR: .json() transforma el texto de la respuesta en un diccionario.
    datos = respuesta.json()

    # CKAN siempre responde con un campo "success". Si viene en False, algo falló.
    if not datos.get("success"):
        raise ValueError("La API respondió, pero indicó que la consulta no fue exitosa.")

    return datos


def cargar_respaldo():
    """Lee el archivo JSON de respaldo que está guardado en /data."""
    with open(RUTA_RESPALDO, encoding="utf-8") as archivo:
        return json.load(archivo)


# ---------------------------------------------------------------------------
# 3. FUNCIÓN PRINCIPAL QUE USA app.py
# ---------------------------------------------------------------------------
def obtener_datos():
    """
    Intenta traer los datos desde la API. Si falla, usa el respaldo.
    Devuelve dos cosas: (datos_json, fuente) donde fuente es "API" o "Respaldo local".

    >> EXPLICAR: esto se llama "manejo de errores" con try/except.
       El bloque try intenta algo; si ocurre CUALQUIER error, salta al except
       y ejecuta el plan B en vez de mostrar una pantalla roja de error.
    """
    try:
        return obtener_datos_api(), "API"
    except (requests.RequestException, ValueError):
        return cargar_respaldo(), "Respaldo local"
