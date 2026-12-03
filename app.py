"""
app.py
======
RESPONSABILIDAD DE ESTE ARCHIVO: SOLO la interfaz (lo que el usuario ve en Streamlit).
No llama directamente a la API, no limpia datos y no construye gráficos:
para eso "importa" las funciones de la carpeta /src.

>> EXPLICAR: "Este archivo es como el director de orquesta: le pide los datos a
   api_client, se los pasa a data_processor para limpiarlos y luego le pide los
   gráficos a visualizations. Él solo se encarga de ordenarlos en pantalla."

Para ejecutar en el computador:   streamlit run app.py
"""

import streamlit as st

# >> EXPLICAR: así importamos nuestras propias funciones desde la carpeta src/.
from src.api_client import RESOURCE_ID, obtener_datos
from src.data_processor import (
    ORDEN_REGIONES,
    calcular_metricas,
    procesar,
    resumen_por_region,
)
from src.visualizations import (
    grafico_barras_regiones,
    grafico_boxplot,
    grafico_dispersion,
    grafico_top_comunas,
)

# ---------------------------------------------------------------------------
# 1. CONFIGURACIÓN DE LA PÁGINA
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title="DataImpact · Observatorio APS",
    page_icon="📊",
    layout="wide",  # usa todo el ancho de la pantalla
)

st.title("📊 DataImpact: Observatorio del Aporte Previsional Solidario")
st.caption(
    "Beneficiarios y montos del Aporte Previsional Solidario (APS) de Vejez por comuna "
    "· Enero 2026 · Fuente: Instituto de Previsión Social, vía datos.gob.cl"
)


# ---------------------------------------------------------------------------
# 2. CARGA DE DATOS (con caché)
# ---------------------------------------------------------------------------
# >> EXPLICAR: @st.cache_data guarda el resultado en memoria. Streamlit vuelve a
#    ejecutar TODO el archivo cada vez que el usuario mueve un filtro; sin caché
#    llamaríamos a la API en cada clic. ttl=3600 = la caché dura 1 hora.
@st.cache_data(ttl=3600, show_spinner="Consultando la API de datos.gob.cl...")
def cargar_datos():
    datos_json, fuente = obtener_datos()  # Paso 1: traer (api_client.py)
    df = procesar(datos_json)             # Paso 2: limpiar (data_processor.py)
    return df, fuente


df, fuente = cargar_datos()

# Avisamos de dónde vienen los datos (transparencia con el usuario).
if fuente == "API":
    st.success(f"Datos cargados en vivo desde la API de datos.gob.cl ({len(df)} comunas).", icon="✅")
else:
    st.warning(
        "La API no respondió, así que se muestran los datos del respaldo local "
        "(misma tabla, descargada previamente).",
        icon="⚠️",
    )


# ---------------------------------------------------------------------------
# 3. FILTROS EN LA BARRA LATERAL
# ---------------------------------------------------------------------------
# >> EXPLICAR: todo lo que va con "st.sidebar." aparece en el panel izquierdo.
st.sidebar.header("🔎 Filtros")

zonas_disponibles = ["Norte", "Centro", "Sur", "Austral"]
zonas_elegidas = st.sidebar.multiselect("Zona del país", zonas_disponibles, default=zonas_disponibles)

# Las regiones que se ofrecen dependen de las zonas elegidas (filtro en cascada).
regiones_posibles = [r for r in ORDEN_REGIONES if r in df[df["zona"].isin(zonas_elegidas)]["region"].unique()]
regiones_elegidas = st.sidebar.multiselect("Región", regiones_posibles, default=regiones_posibles)

minimo, maximo = int(df["total_beneficiarios"].min()), int(df["total_beneficiarios"].max())
rango_beneficiarios = st.sidebar.slider(
    "Cantidad de beneficiarios por comuna",
    min_value=minimo,
    max_value=maximo,
    value=(minimo, maximo),
)

demandas_elegidas = st.sidebar.multiselect(
    "Nivel de demanda de la comuna",
    ["Alta (1.000 o más)", "Media (200 a 999)", "Baja (menos de 200)"],
    default=["Alta (1.000 o más)", "Media (200 a 999)", "Baja (menos de 200)"],
)

# >> EXPLICAR: aquí se aplican TODOS los filtros a la vez. El símbolo & significa "Y":
#    una comuna se queda solo si cumple todas las condiciones.
df_filtrado = df[
    df["region"].isin(regiones_elegidas)
    & df["total_beneficiarios"].between(*rango_beneficiarios)
    & df["demanda"].isin(demandas_elegidas)
]

st.sidebar.markdown(f"**Comunas seleccionadas:** {len(df_filtrado)} de {len(df)}")

# Si los filtros dejan la tabla vacía, avisamos y detenemos la app (evita errores).
if df_filtrado.empty:
    st.info("No hay comunas que cumplan con los filtros elegidos. Prueba ampliando la selección.")
    st.stop()


# ---------------------------------------------------------------------------
# 4. METODOLOGÍA (oculta en un expander)
# ---------------------------------------------------------------------------
# >> EXPLICAR: st.expander crea una sección que se abre y se cierra con un clic.
with st.expander("📘 Metodología: ¿de dónde vienen estos datos y qué se hizo con ellos?"):
    st.markdown(
        f"""
**¿Qué es el APS de Vejez?** Es un beneficio mensual financiado por el Estado para personas
que tienen una pensión, pero baja (inferior a la Pensión Máxima con Aporte Solidario), y que
cumplen requisitos de focalización y residencia (Ley 20.255).

**Fuente:** conjunto de datos *"Aporte Previsional Solidario"* del Instituto de Previsión Social
(IPS), publicado en el portal de datos abiertos **datos.gob.cl**. Recurso *APS Vejez-012026*
(enero 2026). Se consume con la API CKAN `datastore_search` (resource_id `{RESOURCE_ID}`).

**Limpieza aplicada (Pandas / NumPy):**
1. Se aplanó el JSON anidado de la API con `json_normalize`.
2. Se eliminó la fila "Total" que trae la API (no es una comuna).
3. Los números venían como texto y en formato chileno (`1.202` o `502,938`):
   se convirtieron a números con `pd.to_numeric`.
4. Se eliminaron filas con valores nulos y las comunas con 0 beneficiarios.
5. Se agregaron nombre de región y zona del país.

**Columnas calculadas (no vienen en la API):**
- *Monto promedio por beneficiario* = monto total ÷ beneficiarios (en pesos).
- *% mujeres* = beneficiarias ÷ total de beneficiarios.
- *Variación vs. nacional* = diferencia % del promedio de la comuna con el promedio del país.
- *Nivel de demanda*: Alta (≥ 1.000), Media (200 a 999) o Baja (< 200 beneficiarios).

**Validación:** la suma de las comunas coincide con la fila "Total" oficial de la API
(150.311 beneficiarios y $39.518 millones mensuales).
"""
    )


# ---------------------------------------------------------------------------
# 5. PESTAÑAS
# ---------------------------------------------------------------------------
# >> EXPLICAR: st.tabs crea las 3 pestañas que pide el enunciado.
tab_resumen, tab_analisis, tab_datos = st.tabs(
    ["📈 Resumen Ejecutivo", "🔬 Análisis Detallado", "🗂️ Datos Crudos"]
)

# Calculamos las métricas una sola vez (las usan varias pestañas).
m = calcular_metricas(df_filtrado, df)


def formato_pesos(valor):
    """Convierte 262908.6 en '$262.909' (formato chileno con punto de miles)."""
    return "$" + f"{valor:,.0f}".replace(",", ".")


# ----- PESTAÑA 1: RESUMEN EJECUTIVO ---------------------------------------
with tab_resumen:
    st.subheader("Indicadores clave de la selección")

    # >> EXPLICAR: st.metric muestra un número grande y, abajo, una "delta" (flecha)
    #    que compara con el promedio nacional. Verde = sube, rojo = baja.
    col1, col2, col3, col4 = st.columns(4)
    col1.metric(
        "Beneficiarios",
        f"{m['beneficiarios']:,}".replace(",", "."),
        help="Personas que reciben el APS de Vejez en las comunas seleccionadas.",
    )
    col2.metric(
        "Pago mensual (millones de $)",
        f"${m['monto_mensual_millones']:,.0f}".replace(",", "."),
        help="Suma de lo que el Estado paga cada mes por este beneficio en la selección.",
    )
    # >> EXPLICAR: esta "delta" compara la selección con el promedio de todo Chile.
    col3.metric(
        "Monto promedio por persona",
        formato_pesos(m["promedio_seleccion"]),
        f"{m['variacion_pct']:+.2f}% vs. promedio nacional",
    )
    col4.metric(
        "Mujeres beneficiarias",
        f"{m['pct_mujeres']:.1f}%",
        help=f"En todo Chile son el {m['pct_mujeres'] - m['diferencia_mujeres_pp']:.1f}%.",
    )

    col5, col6, col7 = st.columns(3)
    col5.metric("Monto promedio: hombres", formato_pesos(m["promedio_hombres"]))
    # >> EXPLICAR: aquí la delta es la BRECHA DE GÉNERO: cuánto % recibe una mujer
    #    respecto de un hombre. Si es negativa aparece en rojo con flecha hacia abajo.
    col6.metric(
        "Monto promedio: mujeres",
        formato_pesos(m["promedio_mujeres"]),
        f"{m['brecha_genero_pct']:+.2f}% vs. hombres (brecha de género)",
    )
    col7.metric(
        "Participación en el total nacional",
        f"{m['participacion_pct']:.1f}%",
        help=f"{m['comunas']} comunas seleccionadas.",
    )

    # Gráfico 1 (Plotly interactivo)
    st.plotly_chart(grafico_barras_regiones(resumen_por_region(df_filtrado)), width="stretch")

    st.info(
        f"**Lectura rápida:** de cada 100 personas que reciben el APS de Vejez en la selección, "
        f"{m['pct_mujeres']:.0f} son mujeres, pero en promedio reciben "
        f"{formato_pesos(abs(m['promedio_hombres'] - m['promedio_mujeres']))} "
        f"{'menos' if m['promedio_mujeres'] < m['promedio_hombres'] else 'más'} al mes que los hombres.",
        icon="💡",
    )


# ----- PESTAÑA 2: ANÁLISIS DETALLADO --------------------------------------
with tab_analisis:
    st.subheader("¿Cómo se distribuye el beneficio entre comunas?")

    izquierda, derecha = st.columns([1, 1])

    with izquierda:
        # Gráfico 2 (Seaborn): recibe df_filtrado, por eso reacciona a los filtros.
        fig_seaborn = grafico_boxplot(df_filtrado)
        # >> EXPLICAR: los gráficos de Seaborn/Matplotlib se muestran con st.pyplot.
        #    clear_figure=True libera la memoria después de dibujarlo.
        st.pyplot(fig_seaborn, clear_figure=True)
        st.caption(
            "Cada caja resume las comunas de una zona. Una caja más alta indica más "
            "diferencia entre comunas; los puntos sueltos son comunas atípicas."
        )

    with derecha:
        cantidad_top = st.slider("¿Cuántas comunas mostrar en el ranking?", 5, 20, 10)
        st.plotly_chart(grafico_top_comunas(df_filtrado, cantidad_top), width="stretch")

    # Gráfico 3 (Plotly interactivo)
    st.plotly_chart(grafico_dispersion(df_filtrado), width="stretch")

    # Tablas de apoyo para la toma de decisiones.
    st.markdown("#### Comunas que más se alejan del promedio nacional")
    col_a, col_b = st.columns(2)
    columnas_tabla = ["comuna", "region", "total_beneficiarios", "monto_promedio_pesos", "variacion_vs_nacional_pct"]
    col_a.markdown("**Monto promedio más bajo**")
    col_a.dataframe(
        df_filtrado.nsmallest(5, "variacion_vs_nacional_pct")[columnas_tabla],
        hide_index=True,
        width="stretch",
    )
    col_b.markdown("**Monto promedio más alto**")
    col_b.dataframe(
        df_filtrado.nlargest(5, "variacion_vs_nacional_pct")[columnas_tabla],
        hide_index=True,
        width="stretch",
    )


# ----- PESTAÑA 3: DATOS CRUDOS --------------------------------------------
with tab_datos:
    st.subheader("Tabla de datos limpios (según los filtros)")

    texto_busqueda = st.text_input("Buscar comuna", placeholder="Ej: Puente Alto")
    tabla = df_filtrado
    if texto_busqueda:
        # case=False ignora mayúsculas/minúsculas en la búsqueda.
        tabla = tabla[tabla["comuna"].str.contains(texto_busqueda, case=False, na=False)]

    st.dataframe(tabla, hide_index=True, width="stretch", height=450)

    # >> EXPLICAR: st.download_button permite bajar la tabla filtrada como CSV.
    #    encoding "utf-8-sig" hace que Excel muestre bien las tildes y la ñ.
    st.download_button(
        label="⬇️ Descargar datos filtrados (CSV)",
        data=tabla.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name="aps_vejez_enero2026_filtrado.csv",
        mime="text/csv",
    )
    st.caption(f"{len(tabla)} filas · {tabla.shape[1]} columnas")
