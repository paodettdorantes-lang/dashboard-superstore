import os
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(page_title="Dashboard Superstore Sales", page_icon="📊", layout="wide")

URL = "https://raw.githubusercontent.com/curran/data/gh-pages/superstoreSales/superstoreSales.csv"


@st.cache_data
def cargar_datos():
    # Usa el CSV local si existe; si no, lo descarga del repositorio original
    if os.path.exists("superstore_sales.csv"):
        df = pd.read_csv("superstore_sales.csv")
    else:
        df = pd.read_csv(URL, encoding="latin-1")
    df["Order Date"] = pd.to_datetime(df["Order Date"], format="%m/%d/%Y")
    df["Ship Date"] = pd.to_datetime(df["Ship Date"], format="%m/%d/%Y")
    df["Product Base Margin"] = df["Product Base Margin"].fillna(df["Product Base Margin"].median())
    df["Order Year"] = df["Order Date"].dt.year
    df["Order Month"] = df["Order Date"].dt.to_period("M").dt.to_timestamp()
    df["Ship Days"] = (df["Ship Date"] - df["Order Date"]).dt.days
    return df


df = cargar_datos()

st.title("📊 Dashboard de ventas y rentabilidad — Superstore (Canadá, 2009-2012)")
st.caption("Práctica U4 · Introducción a la Ingeniería en Ciencia de Datos")

# ---------------- Filtros dinámicos ----------------
st.sidebar.header("Filtros")
f_min, f_max = df["Order Date"].min().date(), df["Order Date"].max().date()
rango = st.sidebar.date_input("Rango de fechas", (f_min, f_max), min_value=f_min, max_value=f_max)
regiones = st.sidebar.multiselect("Región", sorted(df["Region"].unique()), default=sorted(df["Region"].unique()))
categorias = st.sidebar.multiselect("Categoría de producto", sorted(df["Product Category"].unique()),
                                    default=sorted(df["Product Category"].unique()))
segmentos = st.sidebar.multiselect("Segmento de cliente", sorted(df["Customer Segment"].unique()),
                                   default=sorted(df["Customer Segment"].unique()))
d_max = st.sidebar.slider("Descuento máximo", 0.0, float(df["Discount"].max()), float(df["Discount"].max()), 0.01)

if len(rango) != 2:
    st.info("Selecciona fecha inicial y final en el filtro de fechas.")
    st.stop()

f = df[
    (df["Order Date"].dt.date >= rango[0]) & (df["Order Date"].dt.date <= rango[1])
    & df["Region"].isin(regiones) & df["Product Category"].isin(categorias)
    & df["Customer Segment"].isin(segmentos) & (df["Discount"] <= d_max)
]
if f.empty:
    st.warning("No hay datos con los filtros seleccionados.")
    st.stop()

# ---------------- Panel de métricas clave ----------------
ventas, utilidad = f["Sales"].sum(), f["Profit"].sum()
c1, c2, c3, c4, c5 = st.columns(5)
c1.metric("Ventas totales", f"${ventas:,.0f}")
c2.metric("Utilidad total", f"${utilidad:,.0f}")
c3.metric("Margen de utilidad", f"{utilidad / ventas:.1%}")
c4.metric("% de pedidos con pérdida", f"{(f['Profit'] < 0).mean():.1%}")
c5.metric("Descuento promedio", f"{f['Discount'].mean():.1%}")

# ---------------- Vistas ----------------
t1, t2, t3, t4 = st.tabs(["📈 Tendencia", "🏷️ Rentabilidad por producto", "🗺️ Regiones", "💸 Descuentos"])

with t1:
    m = f.groupby("Order Month")[["Sales", "Profit"]].sum().reset_index()
    fig = px.line(m, x="Order Month", y=["Sales", "Profit"], markers=True,
                  labels={"value": "Monto ($)", "Order Month": "Mes", "variable": "Métrica"},
                  title="Ventas y utilidad mensual")
    st.plotly_chart(fig, width='stretch')

with t2:
    s = f.groupby(["Product Category", "Product Sub-Category"])[["Sales", "Profit"]].sum().reset_index()
    s = s.sort_values("Profit")
    fig = px.bar(s, x="Profit", y="Product Sub-Category", color="Product Category", orientation="h",
                 labels={"Profit": "Utilidad ($)", "Product Sub-Category": "Subcategoría"},
                 title="Utilidad por subcategoría (barras negativas = pérdidas)")
    st.plotly_chart(fig, width='stretch')
    st.dataframe(s.assign(Margen=(s["Profit"] / s["Sales"]).round(3)), width='stretch')

with t3:
    r = f.groupby("Region")[["Sales", "Profit"]].sum().reset_index()
    r["Margen"] = r["Profit"] / r["Sales"]
    a, b = st.columns(2)
    a.plotly_chart(px.bar(r.sort_values("Sales"), x="Sales", y="Region", orientation="h",
                          title="Ventas por región"), width='stretch')
    b.plotly_chart(px.bar(r.sort_values("Margen"), x="Margen", y="Region", orientation="h",
                          title="Margen de utilidad por región"), width='stretch')

with t4:
    muestra = f.sample(min(len(f), 3000), random_state=1)
    fig = px.scatter(muestra, x="Discount", y="Profit", color="Product Category", opacity=0.5,
                     title="Descuento vs. utilidad (muestra de hasta 3,000 pedidos)")
    st.plotly_chart(fig, width='stretch')
    f2 = f.assign(Banda=pd.cut(f["Discount"], [-0.01, 0.02, 0.05, 0.08, 0.30],
                               labels=["0-2%", "3-5%", "6-8%", "9% o más"]))
    g = f2.groupby("Banda", observed=True)["Profit"].agg(["count", "mean", "median"]).reset_index()
    st.plotly_chart(px.bar(g, x="Banda", y="mean", title="Utilidad promedio por banda de descuento",
                           labels={"mean": "Utilidad promedio ($)", "Banda": "Descuento"}),
                    width='stretch')

with st.expander("Ver datos filtrados"):
    st.dataframe(f.head(500))
