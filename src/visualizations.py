"""
visualizations.py
=================
RESPONSABILIDAD DE ESTE ARCHIVO: crear los gráficos.
Cada función recibe un DataFrame (ya filtrado) y devuelve una figura.
Este archivo NO muestra nada en pantalla: eso lo hace app.py.

>> EXPLICAR: "Usamos dos librerías de gráficos:
   - Plotly: gráficos INTERACTIVOS (puedes pasar el mouse, hacer zoom, ocultar series).
   - Seaborn: gráficos ESTADÍSTICOS (boxplot), construido sobre Matplotlib."
"""

import matplotlib

# >> EXPLICAR: "Agg" le dice a Matplotlib que dibuje en memoria y no abra ventanas.
#    Es necesario en servidores como Streamlit Cloud, que no tienen pantalla.
matplotlib.use("Agg")

import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker as mticker  # noqa: E402
import plotly.express as px  # noqa: E402
import seaborn as sns  # noqa: E402

# Colores consistentes en toda la app: un color para hombres y otro para mujeres.
COLOR_HOMBRES = "#3B7DD8"
COLOR_MUJERES = "#E0607E"


# ---------------------------------------------------------------------------
# GRÁFICO 1 (PLOTLY) - Beneficiarios por región y sexo  -> pestaña Resumen
# ---------------------------------------------------------------------------
def grafico_barras_regiones(resumen_regiones):
    """
    Barras apiladas: cuántos hombres y mujeres reciben el beneficio en cada región.
    Recibe la tabla agrupada por región (data_processor.resumen_por_region).

    >> EXPLICAR: "melt" transforma la tabla de formato ancho a formato largo.
       Antes:  region | hombres | mujeres
       Después: region | sexo | cantidad
       Plotly necesita el formato largo para pintar cada sexo con un color distinto.
    """
    datos_largos = resumen_regiones.melt(
        id_vars="region",
        value_vars=["beneficiarios_hombres", "beneficiarias_mujeres"],
        var_name="sexo",
        value_name="beneficiarios",
    )
    datos_largos["sexo"] = datos_largos["sexo"].map(
        {"beneficiarios_hombres": "Hombres", "beneficiarias_mujeres": "Mujeres"}
    )

    fig = px.bar(
        datos_largos,
        x="region",
        y="beneficiarios",
        color="sexo",
        barmode="stack",  # apiladas: la altura total = total de beneficiarios
        color_discrete_map={"Hombres": COLOR_HOMBRES, "Mujeres": COLOR_MUJERES},
        labels={"region": "Región (norte a sur)", "beneficiarios": "Beneficiarios", "sexo": "Sexo"},
        title="Beneficiarios del APS de Vejez por región y sexo",
    )
    fig.update_layout(xaxis_tickangle=-40, legend_title_text="", height=480)
    return fig


# ---------------------------------------------------------------------------
# GRÁFICO 2 (SEABORN) - Boxplot del monto promedio por zona  -> pestaña Análisis
# ---------------------------------------------------------------------------
def grafico_boxplot(df):
    """
    Boxplot (diagrama de caja) del monto promedio por beneficiario en cada comuna,
    separado por zona del país.

    >> EXPLICAR: ¿cómo leer un boxplot?
       - La línea del medio de la caja es la MEDIANA (el valor del centro).
       - La caja contiene el 50% central de las comunas.
       - Los "bigotes" muestran el rango normal.
       - Los puntos sueltos son comunas atípicas (outliers): pagan mucho más o
         mucho menos que el resto.

    >> EXPLICAR: este gráfico REACCIONA A LOS FILTROS porque app.py le entrega
       el DataFrame YA FILTRADO (df_filtrado). Si cambias la región en la barra
       lateral, este df cambia y el gráfico se vuelve a dibujar.
    """
    orden_zonas = [z for z in ["Norte", "Centro", "Sur", "Austral"] if z in df["zona"].unique()]

    # plt.subplots() crea la "hoja en blanco" (fig) y los ejes donde se dibuja (ax).
    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.boxplot(
        data=df,
        x="zona",
        y="monto_promedio_pesos",
        hue="zona",
        order=orden_zonas,
        palette="Set2",
        legend=False,
        ax=ax,
    )
    ax.set_title("Distribución del monto promedio por comuna, según zona")
    ax.set_xlabel("Zona del país")
    ax.set_ylabel("Monto promedio mensual por beneficiario ($)")
    # Formato de miles con punto, al estilo chileno: 262.000
    ax.yaxis.set_major_formatter(
        mticker.FuncFormatter(lambda valor, _: f"{valor:,.0f}".replace(",", "."))
    )
    sns.despine()
    fig.tight_layout()

    return fig  # Devolvemos la figura; app.py la muestra con st.pyplot(fig)


# ---------------------------------------------------------------------------
# GRÁFICO 3 (PLOTLY) - Dispersión comunas  -> pestaña Análisis
# ---------------------------------------------------------------------------
def grafico_dispersion(df):
    """
    Cada punto es una comuna:
      eje X = cuántos beneficiarios tiene
      eje Y = monto promedio que recibe cada beneficiario
      color = zona del país (Norte, Centro, Sur, Austral)

    >> EXPLICAR: el eje X está en escala logarítmica (log_x=True) porque hay comunas
       con 1 beneficiario y otras con más de 4.000. En escala normal, casi todos los
       puntos quedarían amontonados a la izquierda. Al pasar el mouse sobre un punto
       se ve el nombre de la comuna.
    """
    fig = px.scatter(
        df,
        x="total_beneficiarios",
        y="monto_promedio_pesos",
        color="zona",
        size="total_beneficiarios",
        hover_name="comuna",
        hover_data={"region": True, "porcentaje_mujeres": True, "variacion_vs_nacional_pct": True},
        log_x=True,
        category_orders={"zona": ["Norte", "Centro", "Sur", "Austral"]},
        color_discrete_sequence=px.colors.qualitative.Set2,
        labels={
            "total_beneficiarios": "Beneficiarios (escala logarítmica)",
            "monto_promedio_pesos": "Monto promedio mensual ($)",
            "zona": "Zona",
            "region": "Región",
            "porcentaje_mujeres": "% mujeres",
            "variacion_vs_nacional_pct": "Variación vs. nacional (%)",
        },
        title="Comunas: cantidad de beneficiarios vs. monto promedio",
    )
    # sizemin evita que las comunas pequeñas queden como puntos invisibles.
    fig.update_traces(marker=dict(sizemin=4, line=dict(width=0.5, color="white")))
    fig.update_layout(height=520)
    return fig


# ---------------------------------------------------------------------------
# GRÁFICO 4 (PLOTLY) - Ranking de comunas  -> pestaña Análisis
# ---------------------------------------------------------------------------
def grafico_top_comunas(df, cantidad=10):
    """Barras horizontales con las comunas que tienen más beneficiarios."""
    # nlargest toma las N filas con el valor más alto en la columna indicada.
    top = df.nlargest(cantidad, "total_beneficiarios").sort_values("total_beneficiarios")
    fig = px.bar(
        top,
        x="total_beneficiarios",
        y="comuna",
        orientation="h",
        color="porcentaje_mujeres",
        color_continuous_scale="RdPu",
        text="total_beneficiarios",
        labels={
            "total_beneficiarios": "Beneficiarios",
            "comuna": "",
            "porcentaje_mujeres": "% mujeres",
        },
        title=f"Top {cantidad} comunas con más beneficiarios",
    )
    fig.update_traces(textposition="outside", cliponaxis=False)
    # Dejamos 30% de espacio extra a la derecha para que se lean los números.
    fig.update_xaxes(range=[0, top["total_beneficiarios"].max() * 1.3])
    fig.update_layout(height=120 + 32 * len(top))
    return fig
