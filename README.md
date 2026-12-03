# DataImpact · Observatorio del Aporte Previsional Solidario (APS)

Aplicación web en **Streamlit** que consume datos abiertos del Estado de Chile para analizar
**quiénes reciben el Aporte Previsional Solidario de Vejez, dónde viven y cuánto reciben**,
comuna por comuna.

> **URL de la app:** _pegar aquí el enlace de Streamlit Cloud_

---

## ¿Para qué sirve? (utilidad cívica)

El APS de Vejez es un beneficio mensual que el Estado paga a personas con pensiones bajas.
Esta app permite a **municipios, oficinas de adulto mayor, periodistas y ciudadanía** responder:

- ¿En qué comunas y regiones se concentra la mayor cantidad de beneficiarios?
  (sirve para decidir dónde reforzar la atención del IPS o los operativos municipales)
- ¿Hay diferencias de género en quién recibe el beneficio y cuánto recibe?
- ¿Qué comunas se alejan del monto promedio nacional?

## Fuente de datos

| | |
|---|---|
| Portal | [datos.gob.cl](https://datos.gob.cl) |
| Conjunto de datos | Aporte Previsional Solidario |
| Institución | Instituto de Previsión Social (IPS) |
| Recurso | APS Vejez-012026 (enero 2026) |
| API | CKAN `datastore_search` |
| resource_id | `ba1f304c-3547-4627-8e40-1481d88d3749` |

Ejemplo de consulta:
`https://datos.gob.cl/api/3/action/datastore_search?resource_id=ba1f304c-3547-4627-8e40-1481d88d3749&limit=5`

## Estructura del proyecto

```
data_impact/
├── app.py                 # Solo la interfaz (Streamlit)
├── requirements.txt       # Librerías que necesita la app
├── README.md              # Este archivo
├── LEEME.md               # Guía paso a paso para subir a GitHub y Streamlit Cloud
├── .gitignore             # Archivos que Git debe ignorar
├── data/
│   └── respaldo_aps.json  # Copia de la respuesta de la API (por si la API se cae)
└── src/
    ├── __init__.py
    ├── api_client.py      # requests.get a la API de datos.gob.cl
    ├── data_processor.py  # Limpieza con Pandas/NumPy y columnas calculadas
    └── visualizations.py  # Funciones de los gráficos (Plotly y Seaborn)
```

## Flujo de los datos

```
API datos.gob.cl ──► api_client.py ──► data_processor.py ──► visualizations.py ──► app.py
   (JSON)            (requests.get)    (limpieza y cálculos)    (gráficos)         (pantalla)
```

## Limpieza realizada

1. Aplanar el JSON anidado con `json_normalize`.
2. Eliminar la fila "Total" que entrega la API.
3. Convertir los números, que vienen como texto en formato chileno (`1.202`, `502,938`), con `pd.to_numeric`.
4. Eliminar nulos y comunas con 0 beneficiarios.
5. Traducir el código de región a nombre y asignar zona (Norte, Centro, Sur, Austral).

**Columnas calculadas:** monto promedio por beneficiario, % de mujeres, variación % respecto
al promedio nacional y nivel de demanda (Alta / Media / Baja).

## Librerías

| Librería | Uso |
|---|---|
| `requests` | Llamar a la API |
| `pandas` | Aplanar el JSON, limpiar y agrupar |
| `numpy` | Clasificación de comunas (`np.select`) |
| `streamlit` | Interfaz web |
| `plotly` | Gráficos interactivos |
| `seaborn` / `matplotlib` | Boxplot estadístico |

## Cómo ejecutar en tu computador

```bash
python -m venv venv
venv\Scripts\activate          # En Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Integrantes

- _Nombre 1_
- _Nombre 2_
- _Nombre 3_
- _Nombre 4_
