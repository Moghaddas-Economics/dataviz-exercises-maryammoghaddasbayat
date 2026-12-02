import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

st.set_page_config(page_title="CO₂ Emissions Explorer", layout="wide")

# ── Data ──────────────────────────────────────────────────────────────────────
# Streamlit reruns the whole script on every widget interaction, so we cache the
# CSV load. The path is resolved relative to this file, so it works both locally
# and on Streamlit Community Cloud (repo/week10/app.py -> repo/data/...).
@st.cache_data
def load_data():
   # path = Path(__file__).resolve().parent.parent / "data" / "co2_emissions.csv"
    path = Path(__file__).resolve().parent / "Data" / "co2_emissions.csv"
    return pd.read_csv(path)


df = load_data()
all_countries = sorted(df["Country"].unique())

# ── Header: audience + purpose (single-purpose rule) ──────────────────────────
st.title("CO₂ Emissions Explorer")
st.markdown(
    "This dashboard helps a **climate policy analyst** compare how CO₂ emissions "
    "have changed across countries and regions between 2000 and 2022, and see "
    "which countries emit the most."
)

# ── Sidebar: all filters in one place ─────────────────────────────────────────
with st.sidebar:
    st.header("Filters")

    # Chained filter: Region narrows the Country list
    regions = ["All"] + sorted(df["Region"].unique())
    selected_region = st.selectbox("Region", regions)

    if selected_region == "All":
        region_df = df
    else:
        region_df = df[df["Region"] == selected_region]
    country_options = sorted(region_df["Country"].unique())

    # Default to the 5 largest emitters in the chosen region (most common use case)
    latest_year_all = int(df["Year"].max())
    top_default = (
        region_df[region_df["Year"] == latest_year_all]
        .sort_values("CO2_Mt", ascending=False)["Country"]
        .head(5)
        .tolist()
    )
    selected_countries = st.multiselect(
        "Countries", country_options, default=top_default
    )

    # Tuple default -> two-handle range slider
    year_range = st.slider(
        "Year range",
        int(df["Year"].min()),
        int(df["Year"].max()),
        (int(df["Year"].min()), int(df["Year"].max())),
    )

    st.divider()
    metric = st.radio("Metric for charts", ["Total CO2 (Mt)", "CO2 per capita"])

# ── Empty-state guard ─────────────────────────────────────────────────────────
if not selected_countries:
    st.warning("👈 Select at least one country in the sidebar.")
    st.stop()

start_year, end_year = year_range
filtered = df[
    df["Country"].isin(selected_countries) & df["Year"].between(start_year, end_year)
]

if filtered.empty:
    st.warning("No data for this selection.")
    st.stop()

st.caption(
    f"Showing {len(selected_countries)} of {len(all_countries)} countries | "
    f"{selected_region} | {start_year}–{end_year} | {len(filtered)} data points"
)

# ── KPI row (always based on total CO2 in Mt) ─────────────────────────────────
first_total = filtered.loc[filtered["Year"] == start_year, "CO2_Mt"].sum()
last_year_df = filtered[filtered["Year"] == end_year]
last_total = last_year_df["CO2_Mt"].sum()

if start_year == end_year or first_total == 0:
    pct_text = "n/a"
else:
    pct_text = f"{(last_total - first_total) / first_total * 100:+.1f}%"

top_row = last_year_df.sort_values("CO2_Mt", ascending=False).iloc[0]

k1, k2, k3 = st.columns(3)
k1.metric(f"Total CO₂ in {end_year}", f"{last_total:,.0f} Mt")
k2.metric(f"Change {start_year} → {end_year}", pct_text)
k3.metric(
    f"Highest emitter in {end_year}",
    top_row["Country"],
    f"{top_row['CO2_Mt']:,.0f} Mt",
    delta_color="off",
)
st.caption("KPIs sum total CO₂ (Mt) across the selected countries.")

# ── Charts ────────────────────────────────────────────────────────────────────
y_col = "CO2_Mt" if metric == "Total CO2 (Mt)" else "CO2_per_capita"
y_label = "CO2 Emissions (Mt)" if y_col == "CO2_Mt" else "CO2 per Capita"

col1, col2 = st.columns(2)

with col1:
    fig1 = px.line(
        filtered,
        x="Year",
        y=y_col,
        color="Country",
        labels={y_col: y_label},
        title=f"{metric} over time",
    )
    fig1.update_layout(
        plot_bgcolor="white", paper_bgcolor="white", font=dict(family="Arial")
    )
    st.plotly_chart(fig1)

with col2:
    latest = last_year_df.sort_values(y_col)
    fig2 = px.bar(
        latest,
        x=y_col,
        y="Country",
        orientation="h",
        color_discrete_sequence=["#2E75B6"],
        labels={y_col: y_label},
        title=f"Ranking in {end_year}",
    )
    fig2.update_layout(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="Arial"),
        xaxis=dict(range=[0, latest[y_col].max() * 1.15]),
    )
    fig2.update_traces(marker_line_width=0)
    st.plotly_chart(fig2)
