"""Dashboard interactivo: YPF frente al mercado, inflacion, modelos y escenarios 2027.

Ejecutar:  streamlit run dashboard_ypf.py
Lee las tablas de la carpeta powerbi/ (generadas por generar_datasets_modelos.py).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

AQUI = Path(__file__).resolve().parent
DATOS = AQUI / "powerbi"
# Paleta tomada del diseno de referencia (azul marino, azul YPF, naranja para "Resto", verde de control)
FONDO, TARJETA, BORDE = "#051E41", "#0B2A55", "#1F5AA6"
AZUL, NARANJA, VERDE, GRIS = "#2F8BFF", "#F5922F", "#2FBF7F", "#97A9B5"
CIAN, MORADO = "#4FD1E8", "#9B7BFF"
TEXTO, TEXTO_SUAVE = "#FFFFFF", "#97A9B5"
NOMBRES = {
    "Nafta (premium) de más de 95 Ron": "Nafta premium",
    "Nafta (súper) entre 92 y 95 Ron": "Nafta súper",
}
pio.templates["ypf_dark"] = go.layout.Template(layout=dict(
    font=dict(color="#E6EEF9", family="Segoe UI, Inter, sans-serif", size=13),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    colorway=[AZUL, NARANJA, VERDE, CIAN, MORADO, GRIS, "#F2C14E", "#FF6B6B"],
    xaxis=dict(gridcolor="rgba(151,169,181,0.14)", zerolinecolor="rgba(151,169,181,0.35)", linecolor="rgba(151,169,181,0.35)"),
    yaxis=dict(gridcolor="rgba(151,169,181,0.14)", zerolinecolor="rgba(151,169,181,0.35)", linecolor="rgba(151,169,181,0.35)"),
    legend=dict(bgcolor="rgba(0,0,0,0)"), title=dict(font=dict(size=15, color="#FFFFFF")),
    hoverlabel=dict(bgcolor=TARJETA, font_color="#FFFFFF", bordercolor=BORDE),
))
PLANTILLA = "ypf_dark"
ESCALA_YPF = [[0, AZUL], [0.5, "#16294A"], [1, NARANJA]]      # azul = YPF mas barata, naranja = YPF mas cara
ESCALA_CONFUSION = [[0, "#0B2447"], [1, AZUL]]

st.set_page_config(page_title="YPF frente al mercado | Combustibles 2024-2027", page_icon="⛽", layout="wide")


import base64


def img_b64(ruta: Path) -> str:
    return base64.b64encode(ruta.read_bytes()).decode() if ruta.exists() else ""


st.markdown(f"""
<style>
.stApp {{ background: linear-gradient(160deg, {FONDO} 0%, #08295A 55%, #0A3170 100%); }}
header[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stSidebar"] {{ background: linear-gradient(180deg, #041A38 0%, #062A5B 100%); border-right: 1px solid #123F7A; }}
[data-testid="stSidebar"] * {{ color: #DCE7F7; }}
h1, h2, h3 {{ color: #FFFFFF; letter-spacing: .2px; }}
[data-testid="stMetric"] {{ background: linear-gradient(145deg, #0C2D5B, #0A2145); border: 1px solid {BORDE};
    border-radius: 14px; padding: 14px 16px; box-shadow: 0 0 16px rgba(15,100,220,.22); }}
[data-testid="stMetricLabel"] p {{ color: {TEXTO_SUAVE}; font-size: .85rem; }}
[data-testid="stMetricValue"] {{ color: #FFFFFF; font-weight: 700; }}
[data-testid="stPlotlyChart"] {{ background: rgba(8,35,74,.62); border: 1px solid #1B4C8C; border-radius: 14px; padding: 6px; }}
[data-testid="stDataFrame"] {{ border: 1px solid #1B4C8C; border-radius: 10px; overflow: hidden; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 8px; border-bottom: none; flex-wrap: wrap; }}
.stTabs [data-baseweb="tab"] {{ background: {TARJETA}; border: 1px solid {BORDE}; border-radius: 10px; padding: 8px 16px; color: #C7D6EA; height: auto; }}
.stTabs [aria-selected="true"] {{ background: #0469D8; color: #FFFFFF; border-color: #4DA3FF; }}
.stTabs [data-baseweb="tab-highlight"], .stTabs [data-baseweb="tab-border"] {{ display: none; }}
div[role="radiogroup"] label {{ background: {TARJETA}; border: 1px solid {BORDE}; border-radius: 10px; padding: 4px 12px; }}
[data-testid="stAlert"] {{ border-radius: 12px; border: 1px solid #1F5AA6; }}
.hero {{ display: flex; align-items: center; gap: 22px; padding: 18px 26px; margin-bottom: 14px; border-radius: 18px;
    border: 1px solid {BORDE}; background: radial-gradient(circle at 85% 20%, rgba(47,139,255,.45), rgba(5,30,65,0) 55%),
    linear-gradient(120deg, #06244F 0%, #0B3C80 100%); box-shadow: 0 0 24px rgba(15,100,220,.3); }}
.hero img {{ height: 54px; }}
.hero h1 {{ margin: 0; font-size: 1.9rem; font-weight: 800; color: #fff; padding: 0; }}
.hero p {{ margin: 2px 0 0 0; font-style: italic; color: #A9C4EA; font-size: 1.0rem; }}
.logo-card {{ background: #FFFFFF; border-radius: 12px; padding: 8px 10px; margin-bottom: 10px; }}
.logo-card img {{ width: 100%; }}
.pie {{ color: {TEXTO_SUAVE}; font-size: .8rem; text-align: center; padding-top: 6px; }}
</style>
""", unsafe_allow_html=True)

# ----------------------------------------------------------------------------
# Datos
# ----------------------------------------------------------------------------


@st.cache_data(show_spinner="Cargando datos...")
def leer(nombre: str) -> pd.DataFrame:
    df = pd.read_csv(DATOS / nombre)
    if "producto" in df.columns:
        df["producto"] = df["producto"].replace(NOMBRES)
    if "grupo" in df.columns and (df.get("nivel") == "Producto").any():
        df["grupo"] = df["grupo"].replace(NOMBRES)
    return df


hechos = leer("fact_precios.csv")
pred = leer("predicciones.csv")
proy = leer("proyeccion_2027.csv")
celdas = leer("ypf_vs_resto_celdas.csv")
resumen_ypf = leer("ypf_vs_resto_resumen.csv")
region_anio = leer("ypf_vs_resto_region_anio.csv")
muestra = leer("ypf_muestra_estaciones_region_mes.csv")
clas_region = leer("ypf_clasificacion_region_2026.csv")
reales = leer("precios_reales_mensual.csv")
variacion = leer("variacion_real_producto.csv")
ipc = leer("ipc_mensual.csv")
metricas = leer("metricas.csv")
confusion = leer("matriz_confusion.csv")
importancia = leer("importancia_variables.csv")
cobertura = leer("cobertura_mensual.csv")
bitacora = leer("bitacora_limpieza.csv")
controles = leer("auditoria_controles.csv")
aud_cob = leer("auditoria_cobertura.csv")
aud_ind = leer("auditoria_indicadores.csv")


def pesos(x: float, dec: int = 0) -> str:
    return "$" + f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def num(x: float, dec: int = 0) -> str:
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


# ----------------------------------------------------------------------------
# Encabezado y filtros
# ----------------------------------------------------------------------------
logo_ypf, logo_isfdyt = AQUI / "logo_ypf_blanco.png", AQUI / "logo_instituto57.png"
with st.sidebar:
    if logo_ypf.exists():
        st.markdown(f'<img src="data:image/png;base64,{img_b64(logo_ypf)}" style="width:120px;margin:6px 0 14px 4px">', unsafe_allow_html=True)
    if logo_isfdyt.exists():
        st.markdown(f'<div class="logo-card"><img src="data:image/png;base64,{img_b64(logo_isfdyt)}"></div>', unsafe_allow_html=True)
    st.header("Filtros")
    productos = sorted(hechos["producto"].unique())
    regiones = sorted(hechos["region"].unique())
    sel_prod = st.multiselect("Producto", productos, default=[], placeholder="Todos los productos")
    sel_reg = st.multiselect("Región", regiones, default=[], placeholder="Todas las regiones")
    st.caption("Los filtros se aplican a todas las pestañas donde corresponde. Sin selección se muestra todo.")
    st.divider()
    st.caption(
        "Fuente: precios en surtidor (Res. 314/2016, Secretaría de Energía) e IPC del INDEC. "
        "2026 llega hasta septiembre; 2027 es un escenario."
    )


def f_prod(df: pd.DataFrame, col: str = "producto") -> pd.DataFrame:
    return df[df[col].isin(sel_prod)] if sel_prod and col in df.columns else df


def f_reg(df: pd.DataFrame, col: str = "region") -> pd.DataFrame:
    return df[df[col].isin(sel_reg)] if sel_reg and col in df.columns else df


def filtrar(df: pd.DataFrame) -> pd.DataFrame:
    return f_reg(f_prod(df))


st.markdown(
    f'''<div class="hero"><img src="data:image/png;base64,{img_b64(AQUI / "logo_ypf_blanco.png")}">
    <div><h1>YPF frente al mercado y por regiones</h1>
    <p>Análisis de precios, inflación, regresión y clasificación · ISFDyT N.º 57 · Metodología CRISP-DM</p></div></div>''',
    unsafe_allow_html=True)

tabs = st.tabs([
    "Resumen", "YPF vs. mercado", "Inflación y precios reales", "Regresión",
    "Clasificación", "Escenarios 2027", "Calidad de datos", "Explorador",
])

# ----------------------------------------------------------------------------
# 1. Resumen
# ----------------------------------------------------------------------------
with tabs[0]:
    tot = resumen_ypf[(resumen_ypf.nivel == "Total") & (resumen_ypf.grupo == "Mes x producto x region")].iloc[0]
    y25 = resumen_ypf[(resumen_ypf.nivel == "Anio") & (resumen_ypf.grupo == "2025")].iloc[0]
    y26 = resumen_ypf[(resumen_ypf.nivel == "Anio") & (resumen_ypf.grupo == "2026")].iloc[0]
    m26 = metricas[(metricas.ensayo == "Evaluacion 2026")]

    def met(tarea, modelo, metrica):
        return float(m26[(m26.tarea == tarea) & (m26.modelo == modelo) & (m26.metrica == metrica)].valor.iloc[0])

    c = st.columns(4)
    c[0].metric("YPF vs. resto (total)", f"{num(tot.dif_pct, 1)} %", help="Diferencia de la mediana de precios, dentro de cada mes, producto y región.")
    c[1].metric("YPF vs. resto en 2025", f"{num(y25.dif_pct, 1)} %")
    c[2].metric("YPF vs. resto en 2026", f"{num(y26.dif_pct, 1)} %", help="Su intervalo de confianza incluye el cero.")
    c[3].metric("Surtidores analizados", num(hechos.idempresa.nunique()))
    c = st.columns(4)
    c[0].metric("MAE regresión 2026", pesos(met("Regresion", "rf_real_constante_ipc_conocido", "mae")),
                help="Random Forest con precio real constante + IPC observado.")
    c[1].metric("Exactitud clasificación 2026", f"{met('Clasificacion', 'random_forest', 'exactitud') * 100:.1f} %".replace(".", ","))
    c[2].metric("AUC clasificación 2026", num(met("Clasificacion", "random_forest", "auc"), 2))
    c[3].metric("Registros limpios", num(len(hechos)))

    st.subheader("Qué muestra este tablero")
    st.markdown(
        "- **YPF vs. mercado:** comparación controlada por mes, producto y región, con intervalo de confianza.\n"
        "- **Inflación y precios reales:** cuánto subió cada combustible por encima o por debajo del IPC.\n"
        "- **Regresión y clasificación:** modelos Random Forest evaluados con 2026 (datos no vistos).\n"
        "- **Escenarios 2027:** precio real constante por una inflación supuesta (20 %, 30 % y 40 %)."
    )
    st.warning(
        "**Cómo leer los resultados.** 2026 es parcial (enero-septiembre) y con pocos registros de YPF; la ventaja de precio de YPF "
        "está respaldada en 2025 pero en 2026 no se distingue de cero. El tablero no calcula participación de mercado porque el "
        "peso de YPF en la muestra varía de 3 % a 79 % según el mes. 2027 es un escenario, no un dato oficial."
    )

# ----------------------------------------------------------------------------
# 2. YPF vs mercado
# ----------------------------------------------------------------------------
with tabs[1]:
    st.subheader("YPF frente al resto del mercado")
    st.caption("Diferencia entre la mediana de precios de YPF y la del resto, calculada dentro de cada mes, producto y región "
               "(mínimo 3 registros de cada grupo). Negativo = YPF más barata.")
    col1, col2 = st.columns(2)

    def barras_ic(nivel: str, titulo: str):
        d = resumen_ypf[resumen_ypf.nivel == nivel].sort_values("dif_pct", ascending=False).copy()
        if nivel == "Region" and sel_reg:
            d = d[d.grupo.isin(sel_reg)]
        if nivel == "Producto" and sel_prod:
            d = d[d.grupo.isin(sel_prod)]
        if d.empty:
            st.info("Sin datos para los filtros elegidos.")
            return
        fig = go.Figure(go.Bar(
            x=d.dif_pct, y=d.grupo, orientation="h", marker_color=AZUL,
            error_x=dict(type="data", symmetric=False, array=(d.ic95_sup - d.dif_pct).fillna(0),
                         arrayminus=(d.dif_pct - d.ic95_inf).fillna(0), color="#C7D6EA"),
            customdata=np.c_[d.celdas, d.pct_celdas_ypf_mas_barata],
            hovertemplate="%{y}<br>Diferencia: %{x:.1f} %<br>Celdas comparables: %{customdata[0]}<br>"
                          "YPF más barata en %{customdata[1]:.0f} % de las celdas<extra></extra>"))
        fig.add_vline(x=0, line_color="#C7D6EA", line_width=1)
        fig.update_layout(template=PLANTILLA, title=titulo, xaxis_title="Diferencia de precio YPF vs. resto (%)",
                          height=360, margin=dict(l=10, r=10, t=50, b=40))
        st.plotly_chart(fig, width="stretch")

    with col1:
        barras_ic("Region", "Por región (IC 95 %)")
    with col2:
        barras_ic("Producto", "Por producto (IC 95 %)")

    col1, col2 = st.columns([1, 1])
    with col1:
        ra = region_anio.copy()
        if sel_reg:
            ra = ra[ra.region.isin(sel_reg)]
        piv = ra.pivot(index="region", columns="anio", values="dif_pct")
        nn = ra.pivot(index="region", columns="anio", values="celdas")
        texto = piv.round(1).astype(str) + " %<br>n=" + nn.fillna(0).astype(int).astype(str)
        texto = texto.where(piv.notna(), "sin datos")
        fig = go.Figure(go.Heatmap(z=piv.values, x=[str(c) for c in piv.columns], y=piv.index, zmid=0, zmin=-10, zmax=10,
                                   colorscale=ESCALA_YPF, text=texto.values, texttemplate="%{text}",
                                   hovertemplate="%{y} %{x}: %{z:.1f} %<extra></extra>", colorbar=dict(title="%")))
        fig.update_layout(template=PLANTILLA, title="Diferencia por región y año", height=360, margin=dict(l=10, r=10, t=50, b=30))
        st.plotly_chart(fig, width="stretch")
    with col2:
        c_f = f_reg(f_prod(celdas))
        if c_f.empty:
            st.info("Sin datos para los filtros elegidos.")
        else:
            mensual = (c_f.groupby("fecha_mes")
                       .apply(lambda d: pd.Series({"dif": np.average(d.dif_pct, weights=d.n_YPF), "registros_ypf": d.n_YPF.sum()}),
                              include_groups=False).reset_index())
            fig = go.Figure(go.Bar(x=mensual.fecha_mes.str[:7], y=mensual["dif"], marker_color=np.where(mensual["dif"] < 0, AZUL, NARANJA),
                                   customdata=mensual.registros_ypf, hovertemplate="%{x}<br>Diferencia: %{y:.1f} %<br>Registros YPF: %{customdata}<extra></extra>"))
            fig.add_hline(y=0, line_color="#C7D6EA", line_width=1)
            fig.update_layout(template=PLANTILLA, title="Diferencia mensual YPF vs. resto", yaxis_title="%", height=360,
                              margin=dict(l=10, r=10, t=50, b=30))
            st.plotly_chart(fig, width="stretch")

    st.subheader("Robustez y peso de YPF en la muestra")
    col1, col2 = st.columns(2)
    with col1:
        rob = resumen_ypf[resumen_ypf.nivel == "Total"].copy()
        rob["IC 95 % (puntos)"] = rob.ic95_inf.round(1).astype(str) + " a " + rob.ic95_sup.round(1).astype(str)
        st.dataframe(rob[["grupo", "celdas", "dif_pct", "IC 95 % (puntos)", "pct_celdas_ypf_mas_barata"]].rename(columns={
            "grupo": "Comparación", "celdas": "Celdas", "dif_pct": "Diferencia %", "pct_celdas_ypf_mas_barata": "% celdas YPF más barata"}),
            hide_index=True, width="stretch")
        st.caption("Sin junio de 2025 (volcado masivo) la diferencia baja; comparando por localidad el resultado es parecido.")
    with col2:
        m = f_reg(muestra)
        m = m[m.fecha_mes >= "2025-01-01"].groupby("fecha_mes").agg(y=("estaciones_ypf", "sum"), t=("estaciones_total", "sum")).reset_index()
        m["pct"] = m.y / m.t * 100
        fig = px.line(m, x="fecha_mes", y="pct", markers=True, template=PLANTILLA, color_discrete_sequence=[NARANJA])
        fig.update_layout(title="Peso de YPF en las estaciones informadas por mes (%)", height=300, yaxis_title="%", xaxis_title=None,
                          margin=dict(l=10, r=10, t=50, b=30))
        st.plotly_chart(fig, width="stretch")
        st.caption("La muestra cambia de mes a mes: por eso no se calcula participación de mercado.")

    st.subheader("Clasificación Cara / Barata por región en 2026")
    cr = f_reg(clas_region)
    fig = px.bar(cr, x="region", y="pct_cara_real", color="grupo_bandera", barmode="group", template=PLANTILLA,
                 color_discrete_map={"YPF": AZUL, "Resto del mercado": GRIS}, text="registros",
                 labels={"pct_cara_real": "% de registros Cara (real)", "region": "Región", "grupo_bandera": ""})
    fig.update_traces(texttemplate="n=%{text}", textposition="outside")
    fig.update_layout(height=360, margin=dict(l=10, r=10, t=30, b=30))
    st.plotly_chart(fig, width="stretch")
    st.caption("Hay solo 536 registros de YPF en la evaluación 2026: las regiones con n bajo no son concluyentes.")

# ----------------------------------------------------------------------------
# 3. Inflacion y precios reales
# ----------------------------------------------------------------------------
with tabs[2]:
    st.subheader("Precio nominal vs. precio real (IPC descontado)")
    st.caption("Precio real en pesos de septiembre de 2026. Mediana mensual por producto.")
    r_f = f_prod(reales)
    col1, col2 = st.columns(2)
    with col1:
        modo = st.radio("Serie", ["Precio mediano", "Índice real (ene-mar 2025 = 100)"], horizontal=True)
        if modo == "Precio mediano":
            largo = r_f.melt(id_vars=["fecha_mes", "producto"], value_vars=["precio_mediano_nominal", "precio_mediano_real"],
                             var_name="serie", value_name="precio")
            largo["serie"] = largo["serie"].map({"precio_mediano_nominal": "Nominal", "precio_mediano_real": "Real (pesos de sep-2026)"})
            fig = px.line(largo, x="fecha_mes", y="precio", color="producto", line_dash="serie", template=PLANTILLA)
            fig.update_layout(yaxis_title="$ por unidad")
        else:
            idx = r_f.copy()
            base = idx[idx.fecha_mes <= "2025-03-01"].groupby("producto").precio_mediano_real.mean()
            idx["indice"] = idx.precio_mediano_real / idx.producto.map(base) * 100
            fig = px.line(idx, x="fecha_mes", y="indice", color="producto", template=PLANTILLA)
            fig.add_hline(y=100, line_dash="dot", line_color="#97A9B5")
            fig.update_layout(yaxis_title="Índice")
        fig.update_layout(height=420, xaxis_title=None, margin=dict(l=10, r=10, t=30, b=30), legend_title=None)
        st.plotly_chart(fig, width="stretch")
    with col2:
        v = f_prod(variacion)
        largo = v.melt(id_vars="producto", value_vars=["var_real_2025_pct", "var_real_2026_pct", "var_real_total_pct"],
                       var_name="periodo", value_name="var")
        largo["periodo"] = largo["periodo"].map({"var_real_2025_pct": "2025 (ene-mar a oct-dic)",
                                                 "var_real_2026_pct": "2026 (oct-dic 2025 a jul-sep 2026)",
                                                 "var_real_total_pct": "Total"})
        fig = px.bar(largo, x="producto", y="var", color="periodo", barmode="group", template=PLANTILLA,
                     color_discrete_sequence=[AZUL, NARANJA, VERDE], text_auto=".1f")
        fig.add_hline(y=0, line_color="#C7D6EA", line_width=1)
        fig.update_layout(height=420, yaxis_title="Variación real (%)", xaxis_title=None, legend_title=None,
                          margin=dict(l=10, r=10, t=30, b=30), legend=dict(orientation="h", y=-0.2))
        st.plotly_chart(fig, width="stretch")

    tabla_v = f_prod(variacion)[["producto", "nominal_ene-mar 2025", "nominal_jul-sep 2026", "var_nominal_total_pct", "ipc_total_pct",
                                 "var_real_2025_pct", "var_real_2026_pct", "var_real_total_pct"]]
    st.dataframe(tabla_v.rename(columns={
        "producto": "Producto", "nominal_ene-mar 2025": "Nominal ene-mar 2025", "nominal_jul-sep 2026": "Nominal jul-sep 2026",
        "var_nominal_total_pct": "Variación nominal %", "ipc_total_pct": "IPC del período %", "var_real_2025_pct": "Real 2025 %",
        "var_real_2026_pct": "Real 2026 %", "var_real_total_pct": "Real total %"}), hide_index=True, width="stretch")
    st.info(
        "Los combustibles líquidos subieron por encima de la inflación en el total del período y el GNC perdió valor real. "
        "El precio real cayó hasta mediados de 2025, saltó en marzo-abril de 2026 y se erosiona desde entonces. "
        "El dataset no permite saber cuánto se debe a impuestos, costo internacional, tipo de cambio o subsidios."
    )
    with st.expander("IPC mensual utilizado (INDEC)"):
        st.dataframe(ipc.rename(columns={"fecha_mes": "Mes", "ipc_mensual_pct": "IPC mensual %", "ipc_indice_dic2024_100": "Índice (dic-2024 = 100)",
                                         "factor_a_pesos_sep2026": "Factor a pesos de sep-2026"}), hide_index=True, width="stretch")
        st.caption("Julio y agosto de 2025 (1,9 % cada uno) se derivaron de los acumulados oficiales. Desde enero de 2026 el INDEC usa una canasta actualizada.")

# ----------------------------------------------------------------------------
# 4. Regresion
# ----------------------------------------------------------------------------
with tabs[3]:
    st.subheader("Regresión: predicción del precio (evaluación con 2026)")
    p26 = filtrar(pred[pred.conjunto == "Evaluacion 2026"])
    metodos = {
        "Real constante + IPC observado": "precio_predicho_real_constante_ipc",
        "Tendencia nominal (sin datos externos)": "precio_predicho",
        "Con nivel de mercado conocido (cota superior)": "precio_predicho_indice_conocido",
    }
    elegido = st.radio("Estimación del nivel general de precios", list(metodos), horizontal=True)
    col_pred = metodos[elegido]
    if p26.empty:
        st.info("Sin datos para los filtros elegidos.")
    else:
        err = p26[col_pred] - p26.precio
        r2 = 1 - (err ** 2).sum() / ((p26.precio - p26.precio.mean()) ** 2).sum()
        c = st.columns(4)
        c[0].metric("MAE", pesos(err.abs().mean(), 2))
        c[1].metric("RMSE", pesos(np.sqrt((err ** 2).mean()), 2))
        c[2].metric("R²", num(r2, 3))
        c[3].metric("Registros evaluados", num(len(p26)))
        col1, col2 = st.columns(2)
        with col1:
            s = p26.sample(min(4000, len(p26)), random_state=1)
            fig = px.scatter(s, x="precio", y=col_pred, color="producto", opacity=0.5, template=PLANTILLA,
                             labels={"precio": "Precio real", col_pred: "Precio predicho"},
                             hover_data=["empresabandera", "provincia", "fecha_mes"])
            lim = [s.precio.min(), s.precio.max()]
            fig.add_trace(go.Scatter(x=lim, y=lim, mode="lines", line=dict(color=NARANJA, dash="dash"), name="Predicción perfecta"))
            fig.update_layout(height=420, title="Precio real vs. predicho (muestra de 4.000)", margin=dict(l=10, r=10, t=50, b=30))
            st.plotly_chart(fig, width="stretch")
        with col2:
            tmp = p26.assign(abs_err=err.abs())
            por_mes = tmp.groupby(["fecha_mes", "producto"]).abs_err.mean().reset_index()
            fig = px.line(por_mes, x="fecha_mes", y="abs_err", color="producto", markers=True, template=PLANTILLA,
                          labels={"abs_err": "MAE ($)", "fecha_mes": ""})
            fig.update_layout(height=420, title="Error absoluto medio por mes", margin=dict(l=10, r=10, t=50, b=30))
            st.plotly_chart(fig, width="stretch")
        col1, col2 = st.columns(2)
        with col1:
            fig = px.histogram(err, nbins=60, template=PLANTILLA, color_discrete_sequence=[AZUL],
                               labels={"value": "Error (predicho - real)"})
            fig.update_layout(height=320, title="Distribución del error", showlegend=False, margin=dict(l=10, r=10, t=50, b=30))
            st.plotly_chart(fig, width="stretch")
        with col2:
            por_g = tmp.groupby("region").abs_err.mean().sort_values().reset_index()
            fig = px.bar(por_g, x="abs_err", y="region", orientation="h", template=PLANTILLA, color_discrete_sequence=[AZUL],
                         labels={"abs_err": "MAE ($)", "region": ""})
            fig.update_layout(height=320, title="MAE por región", margin=dict(l=10, r=10, t=50, b=30))
            st.plotly_chart(fig, width="stretch")
    st.markdown("**Comparación de modelos y baselines**")
    reg = metricas[(metricas.tarea == "Regresion") & (metricas.metrica.isin(["mae", "rmse", "r2"]))]
    tabla = reg.pivot_table(index=["modelo"], columns=["ensayo", "metrica"], values="valor")
    tabla.columns = [f"{a} · {b.upper()}" for a, b in tabla.columns]
    st.dataframe(tabla.round(2), width="stretch")
    st.caption("El precio relativo entre estaciones casi no mejora al baseline: el aporte del modelo está en el nivel general de precios.")

# ----------------------------------------------------------------------------
# 5. Clasificacion
# ----------------------------------------------------------------------------
with tabs[4]:
    st.subheader("Clasificación: ¿Cara o Barata respecto del mercado de su mes?")
    st.caption("Cara = precio mayor a la mediana de su producto en el mismo mes. Evaluación con 2026.")
    ens = st.radio("Ensayo", ["Evaluacion 2026", "Validacion sep-dic 2025"], horizontal=True)
    mm = metricas[(metricas.ensayo == ens) & (metricas.tarea == "Clasificacion")]
    rf = mm[mm.modelo == "random_forest"].set_index("metrica").valor
    base = mm[mm.modelo == "baseline_clase_frecuente"].set_index("metrica").valor
    c = st.columns(6)
    c[0].metric("Exactitud", f"{rf['exactitud'] * 100:.1f} %".replace(".", ","), delta=f"{(rf['exactitud'] - base['exactitud']) * 100:+.1f} pts vs. baseline".replace(".", ","))
    c[1].metric("Precisión (Cara)", f"{rf['precision_cara'] * 100:.1f} %".replace(".", ","))
    c[2].metric("Recall (Cara)", f"{rf['recall_cara'] * 100:.1f} %".replace(".", ","))
    c[3].metric("F1 (Cara)", num(rf["f1_cara"], 3))
    c[4].metric("AUC", num(rf["auc"], 3))
    c[5].metric("Baseline", f"{base['exactitud'] * 100:.1f} %".replace(".", ","))
    col1, col2 = st.columns(2)
    with col1:
        cm = confusion[confusion.ensayo == ens].pivot(index="clase_real", columns="clase_predicha", values="cantidad")
        fig = go.Figure(go.Heatmap(z=cm.values, x=cm.columns, y=cm.index, colorscale=ESCALA_CONFUSION, text=cm.values, texttemplate="%{text:,}",
                                   showscale=False))
        fig.update_layout(template=PLANTILLA, title="Matriz de confusión", xaxis_title="Predicha", yaxis_title="Real", height=380,
                          margin=dict(l=10, r=10, t=50, b=30))
        st.plotly_chart(fig, width="stretch")
    with col2:
        pc = filtrar(pred[pred.conjunto == ens])
        if pc.empty:
            st.info("Sin datos para los filtros elegidos.")
        else:
            fig = px.histogram(pc, x="probabilidad_cara", color="clase_texto", nbins=40, barmode="overlay", opacity=0.65,
                               template=PLANTILLA, color_discrete_map={"Barata": AZUL, "Cara": NARANJA},
                               labels={"probabilidad_cara": "Probabilidad estimada de Cara", "clase_texto": "Clase real"})
            fig.update_layout(title="Probabilidad estimada según clase real", height=380, margin=dict(l=10, r=10, t=50, b=30))
            st.plotly_chart(fig, width="stretch")
    col1, col2 = st.columns(2)
    with col1:
        imp = importancia.groupby("variable").importancia_clasificacion.sum().sort_values().reset_index()
        fig = px.bar(imp, x="importancia_clasificacion", y="variable", orientation="h", template=PLANTILLA, color_discrete_sequence=[AZUL],
                     labels={"importancia_clasificacion": "Importancia", "variable": ""})
        fig.update_layout(title="Importancia de las variables", height=320, margin=dict(l=10, r=10, t=50, b=30))
        st.plotly_chart(fig, width="stretch")
    with col2:
        pc2 = filtrar(pred[pred.conjunto == "Evaluacion 2026"])
        if not pc2.empty:
            g = pc2.groupby("empresabandera").agg(n=("clase", "size"), real=("clase", "mean"), predicho=("clase_predicha", "mean")).reset_index()
            g = g[g.n >= 100].sort_values("real")
            largo = g.melt(id_vars=["empresabandera", "n"], value_vars=["real", "predicho"], var_name="tipo", value_name="pct")
            largo["pct"] *= 100
            fig = px.bar(largo, x="pct", y="empresabandera", color="tipo", barmode="group", orientation="h", template=PLANTILLA,
                         color_discrete_map={"real": AZUL, "predicho": NARANJA}, labels={"pct": "% Cara", "empresabandera": ""})
            fig.update_layout(title="% Cara real vs. predicho por bandera (n ≥ 100)", height=320, margin=dict(l=10, r=10, t=50, b=30), legend_title=None)
            st.plotly_chart(fig, width="stretch")
    st.caption("El modelo supera al baseline pero con poder de separación moderado, y tiende a clasificar de más como Cara.")

# ----------------------------------------------------------------------------
# 6. Escenarios 2027
# ----------------------------------------------------------------------------
with tabs[5]:
    st.subheader("Escenarios 2027: precio real constante × inflación supuesta")
    st.warning("Escenario estadístico. No es dato real ni predicción oficial: no incluye impuestos, subsidios, tipo de cambio, costo "
               "internacional ni decisiones regulatorias.")
    c1, c2 = st.columns([1, 2])
    with c1:
        esc = st.radio("Escenario de inflación anual", ["Bajo", "Base", "Alto"], index=1, horizontal=True,
                       format_func=lambda e: f"{e} ({int(proy[proy.escenario == e].inflacion_anual_supuesta_pct.iloc[0])} %)")
        prod_e = st.selectbox("Producto", productos if not sel_prod else sel_prod, index=0)
    with c2:
        st.markdown(
            "El nivel de mercado se fija en el precio real de julio a septiembre de 2026 y se lleva a pesos corrientes con la inflación "
            "supuesta. El precio relativo de cada bandera, provincia y región proviene del modelo de regresión."
        )
    pe = f_reg(proy[(proy.producto == prod_e)])
    nivel = proy[(proy.producto == prod_e)].groupby(["escenario", "fecha_mes"]).precio_referencia_proyectado.first().reset_index()
    hist = hechos[(hechos.producto == prod_e) & (hechos.fecha_mes >= "2025-01-01")].groupby("fecha_mes").precio.median().reset_index()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist.fecha_mes, y=hist.precio, name="Mediana real observada", line=dict(color=AZUL, width=3)))
    alto, bajo = nivel[nivel.escenario == "Alto"], nivel[nivel.escenario == "Bajo"]
    fig.add_trace(go.Scatter(x=alto.fecha_mes, y=alto.precio_referencia_proyectado, line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=bajo.fecha_mes, y=bajo.precio_referencia_proyectado, fill="tonexty", fillcolor="rgba(245,146,47,0.22)",
                             line=dict(width=0), name="Rango bajo-alto", hoverinfo="skip"))
    sel = nivel[nivel.escenario == esc]
    fig.add_trace(go.Scatter(x=sel.fecha_mes, y=sel.precio_referencia_proyectado, name=f"Escenario {esc.lower()}",
                             line=dict(color=NARANJA, width=3, dash="dash")))
    fig.add_vline(x="2026-10-01", line_dash="dot", line_color="#97A9B5")
    fig.update_layout(template=PLANTILLA, height=420, title=f"{prod_e}: nivel de mercado (mediana nominal)", yaxis_title="$ por unidad",
                      xaxis_title=None, margin=dict(l=10, r=10, t=50, b=30), legend=dict(orientation="h", y=-0.15))
    st.plotly_chart(fig, width="stretch")

    col1, col2 = st.columns(2)
    with col1:
        sub = pe[(pe.escenario == esc) & (pe.fecha_mes == "2027-12-01")]
        if sub.empty:
            st.info("Sin datos para los filtros elegidos.")
        else:
            g = sub.groupby("empresabandera").precio_predicho.median().sort_values().reset_index()
            fig = px.bar(g, x="precio_predicho", y="empresabandera", orientation="h", template=PLANTILLA, color_discrete_sequence=[NARANJA],
                         labels={"precio_predicho": "Precio proyectado dic-2027 ($)", "empresabandera": ""})
            fig.update_layout(height=420, title="Precio proyectado a diciembre de 2027 por bandera", margin=dict(l=10, r=10, t=50, b=30))
            st.plotly_chart(fig, width="stretch")
    with col2:
        resumen = []
        for e in ["Bajo", "Base", "Alto"]:
            a = nivel[(nivel.escenario == e)].set_index("fecha_mes").precio_referencia_proyectado
            resumen.append({"Escenario": e, "Inflación anual supuesta": f"{int(proy[proy.escenario == e].inflacion_anual_supuesta_pct.iloc[0])} %",
                            "Ene 2027": pesos(a["2027-01-01"]), "Dic 2027": pesos(a["2027-12-01"])})
        st.markdown("**Nivel de mercado proyectado**")
        st.dataframe(pd.DataFrame(resumen), hide_index=True, width="stretch")
        st.caption("El supuesto de precio real constante es exigente: entre 2025 y 2026 el precio real varió entre -23 % y +18 % según el producto, "
                   "y viene erosionándose desde abril de 2026.")

# ----------------------------------------------------------------------------
# 7. Calidad de datos
# ----------------------------------------------------------------------------
with tabs[6]:
    st.subheader("Calidad de datos y cobertura")
    col1, col2 = st.columns(2)
    with col1:
        cv = cobertura[cobertura.fecha_mes >= "2025-01-01"]
        fig = px.bar(cv, x="fecha_mes", y="registros", color="etapa", template=PLANTILLA,
                     color_discrete_map={"2025": AZUL, "2026 parcial": NARANJA}, labels={"registros": "Registros", "fecha_mes": ""})
        fig.update_layout(title="Registros por mes (cobertura despareja)", height=360, legend_title=None, margin=dict(l=10, r=10, t=50, b=30))
        st.plotly_chart(fig, width="stretch")
    with col2:
        fig = px.line(cv, x="fecha_mes", y="estaciones", markers=True, template=PLANTILLA, color_discrete_sequence=[VERDE],
                      labels={"estaciones": "Surtidores", "fecha_mes": ""})
        fig.update_layout(title="Surtidores informados por mes", height=360, margin=dict(l=10, r=10, t=50, b=30))
        st.plotly_chart(fig, width="stretch")
    st.markdown("**Controles de calidad**")
    st.dataframe(controles.rename(columns={"control": "Control", "resultado": "Resultado", "detalle": "Detalle"}),
                 hide_index=True, width="stretch")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Cobertura de surtidores por conjunto**")
        st.dataframe(aud_cob.rename(columns={"conjunto": "Conjunto", "filas": "Filas", "surtidores": "Surtidores"}), hide_index=True,
                     width="stretch")
        st.dataframe(aud_ind.rename(columns={"indicador": "Indicador", "valor": "Valor"}), hide_index=True, width="stretch")
    with col2:
        st.markdown("**Bitácora de limpieza**")
        st.dataframe(bitacora[["paso", "filas_restantes", "filas_eliminadas", "surtidores_restantes", "decision"]].rename(columns={
            "paso": "Paso", "filas_restantes": "Filas restantes", "filas_eliminadas": "Eliminadas", "surtidores_restantes": "Surtidores",
            "decision": "Decisión"}), hide_index=True, width="stretch")
    st.info("398 precios del archivo original venían mal formateados (por ejemplo 13.700.000 = $1.370, casi todos Shell) y se recuperaron "
            "dividiendo por 10.000, validando contra la mediana de su producto y mes.")

# ----------------------------------------------------------------------------
# 8. Explorador
# ----------------------------------------------------------------------------
with tabs[7]:
    st.subheader("Explorador de precios")
    c1, c2, c3, c4 = st.columns(4)
    banderas = sorted(hechos.empresabandera.unique())
    sel_b = c1.multiselect("Bandera", banderas, default=["YPF"] if "YPF" in banderas else [])
    provs = sorted(f_reg(hechos).provincia.unique())
    sel_p = c2.multiselect("Provincia", provs, placeholder="Todas")
    medida = c3.selectbox("Medida", ["Precio nominal", "Precio real (pesos de sep-2026)", "Precio relativo al mercado"])
    agreg = c4.selectbox("Agrupar por", ["Bandera", "Región", "Provincia", "Producto"])
    d = filtrar(hechos)
    if sel_b:
        d = d[d.empresabandera.isin(sel_b)]
    if sel_p:
        d = d[d.provincia.isin(sel_p)]
    colm = {"Precio nominal": "precio", "Precio real (pesos de sep-2026)": "precio_real", "Precio relativo al mercado": "precio_relativo"}[medida]
    colg = {"Bandera": "empresabandera", "Región": "region", "Provincia": "provincia", "Producto": "producto"}[agreg]
    d = d.dropna(subset=[colm])
    if d.empty:
        st.info("Sin datos para la combinación elegida.")
    else:
        ser = d.groupby(["fecha_mes", colg])[colm].median().reset_index()
        top = d.groupby(colg).size().nlargest(10).index
        ser = ser[ser[colg].isin(top)]
        fig = px.line(ser, x="fecha_mes", y=colm, color=colg, markers=True, template=PLANTILLA, labels={colm: medida, "fecha_mes": ""})
        fig.update_layout(height=420, title=f"{medida}: mediana mensual por {agreg.lower()} (hasta 10 grupos con más registros)",
                          margin=dict(l=10, r=10, t=50, b=30), legend_title=None)
        st.plotly_chart(fig, width="stretch")
        res = d.groupby(colg).agg(registros=("precio", "size"), surtidores=("idempresa", "nunique"),
                                  mediana=(colm, "median")).sort_values("registros", ascending=False).reset_index()
        st.dataframe(res.rename(columns={colg: agreg, "registros": "Registros", "surtidores": "Surtidores", "mediana": f"Mediana ({medida.lower()})"}).round(2),
                     hide_index=True, width="stretch")
        st.download_button("Descargar selección (CSV)", d.to_csv(index=False).encode("utf-8-sig"), "seleccion_precios.csv", "text/csv")
