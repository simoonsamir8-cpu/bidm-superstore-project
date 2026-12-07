import html
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

try:
    from charts import (
        plot_discount_profit_scatter,
        plot_region_category_performance,
        plot_revenue_margin_dual_axis,
    )
    from data_loader import load_optional_table, load_superstore_warehouse
    from metrics import build_subcategory_table, compute_kpis
except ImportError:
    from app.charts import (
        plot_discount_profit_scatter,
        plot_region_category_performance,
        plot_revenue_margin_dual_axis,
    )
    from app.data_loader import load_optional_table, load_superstore_warehouse
    from app.metrics import build_subcategory_table, compute_kpis

BASE_DIR = Path(__file__).resolve().parent.parent
PREDICTIONS_DIR = BASE_DIR / "data" / "predictions"


@st.cache_data(show_spinner=False)
def load_prediction_table(filename: str) -> pd.DataFrame | None:
    """Load Stage 5c churn prediction CSVs from data/predictions/ or fallback paths."""
    pred_path = PREDICTIONS_DIR / filename
    if pred_path.exists():
        return pd.read_csv(pred_path)
    return load_optional_table(filename)


st.set_page_config(
    page_title="Superstore BI & Analytics",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- Unified Youthful Glassmorphism Styling ---
st.markdown(
    """
    <style>
    :root, .stApp {
        --primary-color: #38BDF8 !important;
    }

    header[data-testid="stHeader"] {
        background: transparent !important;
    }

    .stApp {
        background: radial-gradient(circle at 15% 12%, rgba(99, 102, 241, 0.14), transparent 42%),
                    radial-gradient(circle at 85% 20%, rgba(6, 182, 212, 0.12), transparent 45%),
                    #0B1120;
    }
    .block-container {
        padding-top: 2.4rem;
        padding-bottom: 2.5rem;
    }

    /* Frosted Glass Sidebar */
    section[data-testid="stSidebar"] {
        background: rgba(15, 23, 42, 0.78) !important;
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border-right: 1px solid rgba(148, 163, 184, 0.15);
    }

    /* All Selectboxes, Date Inputs & Multiselect Tags (Sidebar + Main Tabs) */
    div[data-baseweb="select"] > div,
    div[data-baseweb="input"] > div {
        background-color: rgba(15, 23, 42, 0.72) !important;
        border: 1px solid rgba(148, 163, 184, 0.24) !important;
        border-radius: 10px !important;
        color: #F8FAFC !important;
    }
    span[data-baseweb="tag"],
    div[data-baseweb="tag"] {
        background: rgba(56, 189, 248, 0.16) !important;
        background-color: rgba(56, 189, 248, 0.16) !important;
        border: 1px solid rgba(56, 189, 248, 0.45) !important;
        border-radius: 8px !important;
    }
    span[data-baseweb="tag"] span,
    span[data-baseweb="tag"] svg,
    div[data-baseweb="tag"] span,
    div[data-baseweb="tag"] svg {
        color: #E0F2FE !important;
        fill: #E0F2FE !important;
    }

    /* Sleek Glass Pill Selector for OLAP Operations */
    div[role="radiogroup"] {
        gap: 8px;
        flex-wrap: wrap;
        margin-bottom: 8px;
    }
    div[role="radiogroup"] label[data-baseweb="radio"] {
        background: rgba(15, 23, 42, 0.65) !important;
        border: 1px solid rgba(148, 163, 184, 0.22) !important;
        border-radius: 10px !important;
        padding: 6px 16px !important;
        margin-right: 0 !important;
        transition: all 0.2s ease;
    }
    div[role="radiogroup"] label[data-baseweb="radio"]:hover {
        border-color: rgba(56, 189, 248, 0.45) !important;
        background: rgba(56, 189, 248, 0.08) !important;
    }
    div[role="radiogroup"] label[data-baseweb="radio"]:has(input:checked) {
        background: rgba(56, 189, 248, 0.18) !important;
        border-color: rgba(56, 189, 248, 0.6) !important;
        box-shadow: 0 2px 10px rgba(6, 182, 212, 0.18);
    }
    div[role="radiogroup"] label[data-baseweb="radio"] > div:first-child {
        display: none !important;
    }
    div[role="radiogroup"] label[data-baseweb="radio"] p {
        color: #E2E8F0 !important;
        font-weight: 600 !important;
    }

    /* Translucent Glass KPI Cards */
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, rgba(30, 41, 59, 0.55), rgba(15, 23, 42, 0.45));
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-top: 2px solid rgba(56, 189, 248, 0.65);
        border-radius: 14px;
        padding: 14px 18px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
        transition: transform 0.2s ease, border-color 0.2s ease;
    }
    div[data-testid="stMetric"]:hover {
        transform: translateY(-2px);
        border-color: rgba(99, 102, 241, 0.6);
    }

    /* Soft, Eye-Friendly Glass Pill Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background: rgba(15, 23, 42, 0.65);
        backdrop-filter: blur(12px);
        padding: 6px;
        border-radius: 14px;
        border: 1px solid rgba(148, 163, 184, 0.16);
    }
    .stTabs [data-baseweb="tab"] {
        height: 38px;
        border-radius: 10px;
        padding: 0 16px;
        border: 1px solid transparent !important;
        background: transparent !important;
        transition: all 0.2s ease;
    }
    .stTabs [data-baseweb="tab"] p {
        color: #94A3B8 !important;
        font-weight: 500 !important;
        font-size: 0.92rem !important;
    }
    .stTabs [data-baseweb="tab"]:hover {
        background: rgba(255, 255, 255, 0.05) !important;
    }
    .stTabs [data-baseweb="tab"]:hover p {
        color: #E2E8F0 !important;
    }
    .stTabs [aria-selected="true"] {
        background: rgba(56, 189, 248, 0.15) !important;
        border: 1px solid rgba(56, 189, 248, 0.5) !important;
        box-shadow: 0 2px 10px rgba(6, 182, 212, 0.15);
    }
    .stTabs [aria-selected="true"] p {
        color: #38BDF8 !important;
        font-weight: 700 !important;
    }
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"] {
        display: none !important;
    }

    /* Unified Glass Frame for Charts */
    div[data-testid="stPlotlyChart"] {
        background: rgba(15, 23, 42, 0.48);
        backdrop-filter: blur(12px);
        -webkit-backdrop-filter: blur(12px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 14px;
        padding: 10px;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.2);
    }

    /* Custom Glassmorphism Tables Across ALL Tabs */
    .glass-table-wrap {
        background: linear-gradient(145deg, rgba(30, 41, 59, 0.45), rgba(15, 23, 42, 0.58));
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(148, 163, 184, 0.2);
        border-radius: 16px;
        overflow: auto;
        max-height: 480px;
        box-shadow: 0 8px 28px rgba(0, 0, 0, 0.25);
        margin-bottom: 0.75rem;
    }
    table.glass-matrix {
        width: 100%;
        border-collapse: collapse;
        font-size: 0.88rem;
        color: #E2E8F0;
    }
    table.glass-matrix thead th {
        position: sticky;
        top: 0;
        z-index: 2;
        background: rgba(15, 23, 42, 0.92);
        backdrop-filter: blur(10px);
        color: #94A3B8;
        font-size: 0.75rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        padding: 12px 15px;
        text-align: left;
        border-bottom: 1px solid rgba(148, 163, 184, 0.22);
        white-space: nowrap;
    }
    table.glass-matrix thead th.num,
    table.glass-matrix tbody td.num {
        text-align: right;
        font-variant-numeric: tabular-nums;
    }
    table.glass-matrix tbody tr {
        border-bottom: 1px solid rgba(148, 163, 184, 0.09);
        transition: background 0.16s ease;
    }
    table.glass-matrix tbody tr:hover {
        background: rgba(56, 189, 248, 0.09);
    }
    table.glass-matrix tbody tr.total-row {
        background: rgba(56, 189, 248, 0.12);
        border-top: 1px solid rgba(56, 189, 248, 0.4);
        font-weight: 700;
        color: #F8FAFC;
    }
    table.glass-matrix tbody td {
        padding: 10px 15px;
        vertical-align: middle;
        white-space: nowrap;
    }
    .cat-pill {
        display: inline-block;
        padding: 3px 10px;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 600;
    }
    .margin-cell {
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 8px;
    }
    .margin-track {
        width: 64px;
        height: 6px;
        background: rgba(148, 163, 184, 0.16);
        border-radius: 999px;
        overflow: hidden;
    }
    .margin-fill {
        height: 100%;
        border-radius: 999px;
    }
    .table-caption-note {
        font-size: 0.78rem;
        color: #94A3B8;
        margin-bottom: 0.9rem;
    }

    /* Glass Download Button */
    div.stDownloadButton > button {
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.25), rgba(6, 182, 212, 0.25)) !important;
        border: 1px solid rgba(56, 189, 248, 0.48) !important;
        color: #E0F2FE !important;
        border-radius: 10px !important;
        font-weight: 600 !important;
        padding: 0.5rem 1.2rem !important;
        transition: all 0.2s ease;
    }
    div.stDownloadButton > button:hover {
        border-color: #38BDF8 !important;
        background: linear-gradient(135deg, rgba(99, 102, 241, 0.42), rgba(6, 182, 212, 0.42)) !important;
        box-shadow: 0 4px 14px rgba(6, 182, 212, 0.25);
    }

    /* Glass Callout / Caveat Cards */
    .glass-card {
        background: rgba(30, 41, 59, 0.42);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(148, 163, 184, 0.18);
        border-radius: 16px;
        padding: 16px 20px;
        margin-bottom: 14px;
    }
    .glass-caveat {
        background: rgba(245, 158, 11, 0.08);
        backdrop-filter: blur(14px);
        -webkit-backdrop-filter: blur(14px);
        border: 1px solid rgba(245, 158, 11, 0.35);
        border-left: 4px solid #F59E0B;
        border-radius: 14px;
        padding: 14px 18px;
        margin-bottom: 16px;
        color: #E2E8F0;
        font-size: 0.88rem;
        line-height: 1.55;
    }
    .hero-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
        background: rgba(56, 189, 248, 0.14);
        border: 1px solid rgba(56, 189, 248, 0.38);
        color: #38BDF8;
        margin-bottom: 6px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

CAT_STYLES = {
    "Technology": ("#818CF8", "rgba(99, 102, 241, 0.16)", "rgba(99, 102, 241, 0.35)"),
    "Furniture": ("#C084FC", "rgba(168, 85, 247, 0.16)", "rgba(168, 85, 247, 0.35)"),
    "Office Supplies": ("#38BDF8", "rgba(6, 182, 212, 0.16)", "rgba(6, 182, 212, 0.35)"),
}

RISK_STYLES = {
    "High": ("#FB7185", "rgba(244, 63, 94, 0.16)", "rgba(244, 63, 94, 0.40)"),
    "Medium": ("#FBBF24", "rgba(245, 158, 11, 0.16)", "rgba(245, 158, 11, 0.40)"),
    "Low": ("#34D399", "rgba(16, 185, 129, 0.16)", "rgba(16, 185, 129, 0.40)"),
    "Not scored": ("#94A3B8", "rgba(148, 163, 184, 0.14)", "rgba(148, 163, 184, 0.32)"),
}


def _category_badge(cat: str) -> str:
    safe_cat = html.escape(str(cat))
    c_txt, c_bg, c_bd = CAT_STYLES.get(
        str(cat), ("#CBD5E1", "rgba(148, 163, 184, 0.15)", "rgba(148, 163, 184, 0.3)")
    )
    return f'<span class="cat-pill" style="color:{c_txt}; background:{c_bg}; border:1px solid {c_bd};">{safe_cat}</span>'


def _risk_badge(level: str) -> str:
    safe_lvl = html.escape(str(level))
    c_txt, c_bg, c_bd = RISK_STYLES.get(
        str(level), ("#94A3B8", "rgba(148, 163, 184, 0.14)", "rgba(148, 163, 184, 0.32)")
    )
    return f'<span class="cat-pill" style="color:{c_txt}; background:{c_bg}; border:1px solid {c_bd};">{safe_lvl}</span>'


def _svg_sparkline(values: list) -> str:
    if not values or len(values) < 2:
        return ""
    vmin, vmax = min(values), max(values)
    span = (vmax - vmin) if vmax != vmin else 1.0
    w, h = 110, 26
    pts = []
    for i, v in enumerate(values):
        x = round((i / (len(values) - 1)) * (w - 6) + 3, 1)
        y = round(h - 4 - ((v - vmin) / span) * (h - 8), 1)
        pts.append(f"{x},{y}")
    polyline = " ".join(pts)
    last_x, last_y = pts[-1].split(",")
    return (
        f'<svg width="{w}" height="{h}" viewBox="0 0 {w} {h}" style="display:block; margin-left:auto;">'
        f'<polyline fill="none" stroke="#38BDF8" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" points="{polyline}"/>'
        f'<circle cx="{last_x}" cy="{last_y}" r="2.5" fill="#10B981"/>'
        f"</svg>"
    )


def render_glass_subcategory_table(sub_df: pd.DataFrame) -> None:
    rows_html = []
    for _, row in sub_df.iterrows():
        profit = float(row["Profit"])
        margin = float(row["MarginPct"])
        prof_color = "#34D399" if profit >= 0 else "#FB7185"
        bar_color = "#10B981" if margin >= 0 else "#F43F5E"
        bar_width = min(max(abs(margin), 0.0), 50.0) * 2.0
        spark = _svg_sparkline(row["MonthlyTrend"])

        rows_html.append(
            f"<tr>"
            f'<td>{_category_badge(row["Category"])}</td>'
            f'<td style="font-weight:600; color:#F8FAFC;">{html.escape(str(row["SubCategory"]))}</td>'
            f'<td class="num" style="font-weight:600;">${row["Revenue"]:,.2f}</td>'
            f'<td class="num" style="font-weight:600; color:{prof_color};">${profit:,.2f}</td>'
            f'<td class="num"><div class="margin-cell"><div class="margin-track"><div class="margin-fill" style="width:{bar_width:.0f}%; background:{bar_color};"></div></div><span style="min-width:44px;">{margin:.1f}%</span></div></td>'
            f'<td class="num">{int(row["Orders"]):,}</td>'
            f'<td class="num" style="color:#94A3B8;">{row["AvgDiscountPct"]:.1f}%</td>'
            f'<td class="num">{spark}</td>'
            f"</tr>"
        )

    table_html = (
        '<div class="glass-table-wrap">'
        '<table class="glass-matrix">'
        "<thead><tr>"
        "<th>Category</th>"
        "<th>Sub-Category</th>"
        '<th class="num">Revenue</th>'
        '<th class="num">Profit</th>'
        '<th class="num">Profit Margin</th>'
        '<th class="num">Orders</th>'
        '<th class="num">Avg Discount</th>'
        '<th class="num">Monthly Trend</th>'
        "</tr></thead>"
        f'<tbody>{"".join(rows_html)}</tbody>'
        "</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)


def render_glass_table(
    table_df: pd.DataFrame, max_rows: int = 120, include_index: bool = False
) -> None:
    """Universal Glassmorphism renderer for OLAP, Data Mining, and Raw Data tables."""
    total_rows = len(table_df)
    view_df = table_df.head(max_rows).copy()
    if include_index:
        view_df = view_df.reset_index()

    currency_cols = {"Revenue", "Profit", "Sales", "Monetary"}
    int_cols = {"Orders", "Quantity", "QuarterNumber", "MonthNumber"}
    plain_int_cols = {"YearNumber"}
    pct_cols = {"Discount", "AvgDiscount"}
    four_dec_cols = {"churn_probability"}

    headers_html = []
    for col in view_df.columns:
        col_str = str(col)
        is_num = pd.api.types.is_numeric_dtype(view_df[col]) and col_str not in plain_int_cols
        cls = ' class="num"' if is_num else ""
        headers_html.append(f"<th{cls}>{html.escape(col_str)}</th>")

    rows_html = []
    for _, row in view_df.iterrows():
        first_val = str(row.iloc[0]) if len(row) > 0 else ""
        row_cls = ' class="total-row"' if include_index and first_val == "Total" else ""
        cells_html = []

        for col in view_df.columns:
            col_str = str(col)
            val = row[col]

            if pd.isna(val):
                cells_html.append('<td style="color:#64748B;">—</td>')
            elif col_str == "Category":
                cells_html.append(f"<td>{_category_badge(val)}</td>")
            elif col_str == "risk_level":
                cells_html.append(f"<td>{_risk_badge(val)}</td>")
            elif col_str in four_dec_cols:
                cells_html.append(f'<td class="num" style="font-weight:600;">{float(val):.4f}</td>')
            elif col_str in plain_int_cols:
                cells_html.append(f'<td style="font-weight:600;">{int(val)}</td>')
            elif col_str in int_cols:
                cells_html.append(f'<td class="num">{int(val):,}</td>')
            elif col_str in currency_cols:
                num_val = float(val)
                if col_str == "Profit":
                    p_color = "#34D399" if num_val >= 0 else "#FB7185"
                    cells_html.append(
                        f'<td class="num" style="font-weight:600; color:{p_color};">${num_val:,.2f}</td>'
                    )
                else:
                    cells_html.append(f'<td class="num" style="font-weight:600;">${num_val:,.2f}</td>')
            elif col_str in pct_cols:
                cells_html.append(f'<td class="num" style="color:#94A3B8;">{float(val) * 100:.1f}%</td>')
            elif pd.api.types.is_numeric_dtype(view_df[col]):
                tot_style = ' style="color:#38BDF8; font-weight:700;"' if col_str == "Total" else ""
                cells_html.append(f'<td class="num"{tot_style}>{float(val):,.3f}</td>' if abs(float(val)) < 1 else f'<td class="num"{tot_style}>{float(val):,.2f}</td>')
            elif isinstance(val, pd.Timestamp):
                cells_html.append(f'<td style="color:#CBD5E1;">{val.strftime("%Y-%m-%d")}</td>')
            else:
                bold_style = ' style="font-weight:600; color:#F8FAFC;"' if col == view_df.columns[0] else ""
                cells_html.append(f"<td{bold_style}>{html.escape(str(val))}</td>")

        rows_html.append(f'<tr{row_cls}>{"".join(cells_html)}</tr>')

    table_html = (
        '<div class="glass-table-wrap">'
        '<table class="glass-matrix">'
        f'<thead><tr>{"".join(headers_html)}</tr></thead>'
        f'<tbody>{"".join(rows_html)}</tbody>'
        "</table></div>"
    )
    st.markdown(table_html, unsafe_allow_html=True)

    if total_rows > max_rows:
        st.markdown(
            f'<div class="table-caption-note">Showing top {max_rows:,} of {total_rows:,} records — export CSV below for the complete dataset.</div>',
            unsafe_allow_html=True,
        )


df = load_superstore_warehouse()

# --- Sidebar Filters ---
st.sidebar.markdown("### 🎛️ Filter Controls")

min_date = df["OrderDate"].min().date()
max_date = df["OrderDate"].max().date()
date_range = st.sidebar.date_input(
    "Order Date Range",
    value=(min_date, max_date),
    min_value=min_date,
    max_value=max_date,
)

if isinstance(date_range, tuple) and len(date_range) == 2:
    start_date, end_date = pd.to_datetime(date_range[0]), pd.to_datetime(date_range[1])
else:
    start_date, end_date = pd.to_datetime(min_date), pd.to_datetime(max_date)

regions = sorted(df["Region"].dropna().unique().tolist())
selected_regions = st.sidebar.multiselect("Region", regions, default=regions)

categories = sorted(df["Category"].dropna().unique().tolist())
selected_categories = st.sidebar.multiselect("Category", categories, default=categories)

ship_modes = sorted(df["ShipMode"].dropna().unique().tolist())
selected_ship_modes = st.sidebar.multiselect("Channel / Ship Mode", ship_modes, default=ship_modes)

segments = sorted(df["Segment"].dropna().unique().tolist())
selected_segments = st.sidebar.multiselect("Customer Segment", segments, default=segments)

base_filtered = df[
    df["Region"].isin(selected_regions)
    & df["Category"].isin(selected_categories)
    & df["ShipMode"].isin(selected_ship_modes)
    & df["Segment"].isin(selected_segments)
]

filtered_df = base_filtered[
    (base_filtered["OrderDate"] >= start_date) & (base_filtered["OrderDate"] <= end_date)
]

st.markdown('<span class="hero-badge">⚡ STAR SCHEMA DW • LIVE ANALYTICS</span>', unsafe_allow_html=True)
st.title("Superstore BI & Predictive Analytics")

if filtered_df.empty:
    st.warning("No records match the current filter selection. Adjust one or more sidebar filters.")
    st.stop()

# --- Executive KPI Cards ---
kpis = compute_kpis(filtered_df, base_filtered)

c1, c2, c3, c4, c5 = st.columns(5)
c1.metric(
    "Total Revenue",
    f"${kpis['revenue']:,.0f}",
    f"{kpis['revenue_delta']:+.1f}%" if kpis["revenue_delta"] is not None else "All-Time",
)
c2.metric(
    "Total Profit",
    f"${kpis['profit']:,.0f}",
    f"{kpis['profit_delta']:+.1f}%" if kpis["profit_delta"] is not None else "All-Time",
)
c3.metric(
    "Total Orders",
    f"{kpis['orders']:,}",
    f"{kpis['orders_delta']:+.1f}%" if kpis["orders_delta"] is not None else "All-Time",
)
c4.metric(
    "Avg Order Value",
    f"${kpis['aov']:,.2f}",
    f"{kpis['aov_delta']:+.1f}%" if kpis["aov_delta"] is not None else "All-Time",
)
c5.metric(
    "Profit Margin",
    f"{kpis['margin']:.2f}%",
    f"{kpis['margin_delta']:+.2f} pts" if kpis["margin_delta"] is not None else "All-Time",
)

st.write("")

# --- 6 Complete Analytical Pill Tabs ---
tab_overview, tab_olap, tab_segments, tab_basket, tab_churn, tab_raw = st.tabs(
    [
        "📊 Overview",
        "🧊 OLAP Explorer",
        "👥 Customer Segments",
        "🛒 Basket Rules",
        "⚠️ Churn Predictions",
        "📋 Raw Data Drill",
    ]
)

# 1. Overview Tab
with tab_overview:
    col_left, col_right = st.columns([1.35, 1])
    with col_left:
        st.markdown("#### 📈 Monthly Revenue & Profit Margin Trend")
        st.plotly_chart(plot_revenue_margin_dual_axis(filtered_df), use_container_width=True)
    with col_right:
        st.markdown("#### 🌎 Revenue by Region & Category")
        st.plotly_chart(plot_region_category_performance(filtered_df), use_container_width=True)

    st.markdown("#### 🎯 Sub-Category Performance Matrix")
    sub_table = build_subcategory_table(filtered_df)
    render_glass_subcategory_table(sub_table)

    st.markdown("#### 💸 Discount Impact on Sub-Category Profitability")
    st.plotly_chart(plot_discount_profit_scatter(filtered_df), use_container_width=True)

# 2. OLAP Explorer Tab
with tab_olap:
    st.markdown("#### 🧊 Interactive OLAP Cube Operations")
    op = st.radio(
        "Select OLAP Operation",
        ["Slice", "Dice", "Roll-up", "Drill-down", "Pivot"],
        horizontal=True,
    )

    if op == "Slice":
        slice_reg = st.selectbox("Slice Dimension: Region", sorted(filtered_df["Region"].unique()))
        sliced = (
            filtered_df[filtered_df["Region"] == slice_reg]
            .groupby(["YearNumber", "Category"], as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Quantity=("Quantity", "sum"))
        )
        render_glass_table(sliced)

    elif op == "Dice":
        d_col1, d_col2 = st.columns(2)
        dice_segs = d_col1.multiselect(
            "Segments",
            sorted(filtered_df["Segment"].unique()),
            default=sorted(filtered_df["Segment"].unique())[:2],
        )
        dice_cats = d_col2.multiselect(
            "Categories",
            sorted(filtered_df["Category"].unique()),
            default=sorted(filtered_df["Category"].unique())[:2],
        )
        diced = (
            filtered_df[
                filtered_df["Segment"].isin(dice_segs) & filtered_df["Category"].isin(dice_cats)
            ]
            .groupby(["Region", "Segment", "Category"], as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("OrderID", "nunique"))
        )
        render_glass_table(diced)

    elif op == "Roll-up":
        hierarchy = st.selectbox(
            "Select Roll-up Granularity",
            ["Year", "Year > Quarter", "Year > Quarter > Month"],
        )
        group_cols = {
            "Year": ["YearNumber"],
            "Year > Quarter": ["YearNumber", "QuarterNumber"],
            "Year > Quarter > Month": ["YearNumber", "QuarterNumber", "MonthNumber", "MonthName"],
        }[hierarchy]
        rolled = (
            filtered_df.groupby(group_cols, as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Orders=("OrderID", "nunique"))
            .sort_values(group_cols)
        )
        render_glass_table(rolled)

    elif op == "Drill-down":
        sel_cat = st.selectbox("Drill into Category", sorted(filtered_df["Category"].unique()))
        cat_df = filtered_df[filtered_df["Category"] == sel_cat]
        sel_sub = st.selectbox("Drill into Sub-Category", sorted(cat_df["SubCategory"].unique()))
        drilled = (
            cat_df[cat_df["SubCategory"] == sel_sub]
            .groupby(["ProductID", "ProductName"], as_index=False)
            .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"), Quantity=("Quantity", "sum"))
            .sort_values("Revenue", ascending=False)
        )
        render_glass_table(drilled)

    elif op == "Pivot":
        p_col1, p_col2, p_col3 = st.columns(3)
        row_dim = p_col1.selectbox("Rows", ["Region", "Category", "Segment", "ShipMode"], index=0)
        col_dim = p_col2.selectbox("Columns", ["Category", "Segment", "YearNumber", "ShipMode"], index=1)
        val_metric = p_col3.selectbox("Metric", ["Sales", "Profit", "Quantity"], index=0)

        if row_dim == col_dim:
            st.info("Select two different dimensions for Rows and Columns.")
        else:
            pivoted = pd.pivot_table(
                filtered_df,
                values=val_metric,
                index=row_dim,
                columns=col_dim,
                aggfunc="sum",
                fill_value=0.0,
                margins=True,
                margins_name="Total",
            )
            render_glass_table(pivoted, include_index=True)

# 3. Customer Segments Tab (Stage 5a - Clustering)
with tab_segments:
    st.markdown("#### 👥 Customer Segmentation (RFM & K-Means Clustering)")
    desc_df = load_optional_table("segment_descriptions.csv")
    if desc_df is not None:
        st.markdown("##### 📋 Segment Profiles")
        render_glass_table(desc_df)

    seg_df = load_optional_table("customer_segments.csv")
    if seg_df is not None:
        group_col = "label" if "label" in seg_df.columns else ("cluster" if "cluster" in seg_df.columns else None)
        if group_col is not None:
            counts_df = seg_df[group_col].value_counts().reset_index()
            counts_df.columns = ["Segment", "Customers"]
            fig_seg = px.bar(
                counts_df,
                x="Segment",
                y="Customers",
                title="Customer Distribution Across Clusters (K=4)",
                template="plotly_dark",
                color="Segment",
                color_discrete_sequence=["#38BDF8", "#818CF8", "#34D399", "#C084FC"],
            )
            fig_seg.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                showlegend=False,
            )
            st.plotly_chart(fig_seg, use_container_width=True)

        st.markdown("##### 🧾 Customer Cluster Assignments")
        render_glass_table(seg_df)
    else:
        st.markdown(
            """
            <div class="glass-card">
                <h4 style="margin:0 0 6px 0; color:#38BDF8;">⏳ Ready for Clustering Output</h4>
                <p style="margin:0; color:#CBD5E1;">
                    Drop <code>customer_segments.csv</code> into <code>data/</code> to automatically render customer clusters and segment profiles here.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

# 4. Basket Rules Tab (Stage 5b - Association Rules)
with tab_basket:
    st.markdown("#### 🛒 Market Basket Association Rules (Apriori / FP-Growth)")
    rules_df = load_optional_table("rules.csv")
    if rules_df is not None:
        if {"antecedents", "consequents", "lift"}.issubset(rules_df.columns):
            top_rules = rules_df.sort_values("lift", ascending=False).head(10).copy()
            top_rules["Bundle"] = (
                top_rules["antecedents"].astype(str) + " → " + top_rules["consequents"].astype(str)
            )
            fig_rules = px.bar(
                top_rules.iloc[::-1],
                x="lift",
                y="Bundle",
                orientation="h",
                title="Top 10 Product Bundles by Lift",
                template="plotly_dark",
                color="confidence" if "confidence" in top_rules.columns else None,
                color_continuous_scale="Tealgrn",
            )
            fig_rules.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                yaxis_title="",
                xaxis_title="Lift",
            )
            st.plotly_chart(fig_rules, use_container_width=True)

        st.markdown("##### 📑 Discovered Association Rules")
        render_glass_table(rules_df)

        decisions_df = load_optional_table("top_rules_decisions.csv")
        if decisions_df is not None:
            st.markdown("##### 💡 Business Bundle Recommendations")
            render_glass_table(decisions_df)
    else:
        st.markdown(
            """
            <div class="glass-card">
                <h4 style="margin:0 0 6px 0; color:#818CF8;">⏳ Ready for Association Rules</h4>
                <p style="margin:0; color:#CBD5E1;">
                    Drop <code>rules.csv</code> into <code>notebooks/</code> to display Support, Confidence, and Lift product bundles here.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

# 5. Churn Predictions Tab (Stage 5c - Classification & Evaluation)
with tab_churn:
    st.markdown("#### ⚠️ Customer Churn Risk & Model Evaluation (Stage 5c)")

    # Honest methodological caveat required by Stage 5c documentation
    st.markdown(
        """
        <div class="glass-caveat">
            <strong>📊 Methodological Note (90-Day Churn Window • Cutoff: 2017-10-01):</strong><br>
            Selected model: <strong>Logistic Regression</strong> (5-fold CV ROC-AUC = <code>0.534</code>, Out-of-Fold ROC-AUC = <code>0.513</code>, Test ROC-AUC = <code>0.479</code>, Test Recall = <code>51.7%</code>).
            Because the median customer purchase gap is ~195 days and only transaction features are available, <strong>the model has weak predictive power</strong> (near random baseline <code>0.50</code>).
            <code>risk_level</code> reflects <strong>relative quartile ranking</strong> (Top 25% = High, Middle 50% = Medium, Bottom 25% = Low) rather than a strong standalone forecast.
            Three customers (<code>CD-12280</code>, <code>JR-15700</code>, <code>PH-18790</code>) placed their first order on/after the cutoff and appear as <strong>Not scored</strong> via Left Join.
        </div>
        """,
        unsafe_allow_html=True,
    )

    churn_df = load_prediction_table("customer_churn_risk.csv")
    metrics_df = load_prediction_table("model_metrics.csv")
    thresh_df = load_prediction_table("threshold_table.csv")
    feat_df = load_prediction_table("feature_importance.csv")
    seg_risk_df = load_prediction_table("risk_by_segment.csv")

    if churn_df is not None:
        # Left Join Dim_Customer (all 793 customers) with customer_churn_risk (790 scored)
        cust_cols = [c for c in ["CustomerID", "CustomerName", "Segment"] if c in df.columns]
        dim_cust = df[cust_cols].drop_duplicates(subset=["CustomerID"])
        merged_churn = dim_cust.merge(
            churn_df, left_on="CustomerID", right_on="customer_id", how="left"
        )
        if "customer_id" in merged_churn.columns:
            merged_churn = merged_churn.drop(columns=["customer_id"])
        merged_churn["risk_level"] = merged_churn["risk_level"].fillna("Not scored")
        merged_churn = merged_churn.sort_values(
            by="churn_probability", ascending=False, na_position="last"
        )

        scored_count = int(merged_churn["churn_probability"].notna().sum())
        total_cust = len(merged_churn)
        high_count = int((merged_churn["risk_level"] == "High").sum())

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Scored Customers", f"{scored_count} / {total_cust}", f"{total_cust - scored_count} Not scored")
        m2.metric("High-Risk Quartile (Top 25%)", f"{high_count}", "Relative Ranking")
        m3.metric("Selected Model", "Logistic Regression", "5-Fold CV Winner")
        m4.metric("Out-of-Fold ROC-AUC", "0.513", "Weak Predictive Power")

        st.write("")

        ch_col1, ch_col2 = st.columns(2)
        with ch_col1:
            scored_only = merged_churn.dropna(subset=["churn_probability"])
            fig_hist = px.histogram(
                scored_only,
                x="churn_probability",
                color="risk_level",
                nbins=25,
                title="Distribution of Out-of-Fold Churn Probabilities",
                template="plotly_dark",
                color_discrete_map={
                    "High": "#F43F5E",
                    "Medium": "#F59E0B",
                    "Low": "#10B981",
                },
            )
            fig_hist.update_layout(
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                xaxis_title="Predicted Churn Probability",
                yaxis_title="Number of Customers",
                legend_title="Risk Level",
            )
            st.plotly_chart(fig_hist, use_container_width=True)

        with ch_col2:
            if feat_df is not None and len(feat_df.columns) >= 2:
                f_col_name, f_col_val = feat_df.columns[0], feat_df.columns[1]
                top_feat = feat_df.sort_values(f_col_val, ascending=True).tail(10)
                fig_feat = px.bar(
                    top_feat,
                    x=f_col_val,
                    y=f_col_name,
                    orientation="h",
                    title="Top Feature Weights (Logistic Regression)",
                    template="plotly_dark",
                    color_discrete_sequence=["#38BDF8"],
                )
                fig_feat.update_layout(
                    paper_bgcolor="rgba(0,0,0,0)",
                    plot_bgcolor="rgba(0,0,0,0)",
                    xaxis_title="Importance Share",
                    yaxis_title="",
                )
                st.plotly_chart(fig_feat, use_container_width=True)

        if metrics_df is not None:
            st.markdown("##### 🧪 Model Evaluation Comparison (Test Set)")
            render_glass_table(metrics_df)

        eval_c1, eval_c2 = st.columns(2)
        with eval_c1:
            if thresh_df is not None:
                st.markdown("##### 🎚️ Threshold Precision / Recall Trade-off")
                render_glass_table(thresh_df)
        with eval_c2:
            if seg_risk_df is not None:
                st.markdown("##### 🗺️ Risk & Actual Churn by Segment & Region")
                render_glass_table(seg_risk_df)

        st.markdown("##### 🎯 Customer Churn Risk Ranking (Left Join on Dim_Customer — All 793 Customers)")
        render_glass_table(merged_churn, max_rows=150)
    else:
        st.markdown(
            """
            <div class="glass-card">
                <h4 style="margin:0 0 6px 0; color:#34D399;">⏳ Ready for Churn Predictions</h4>
                <p style="margin:0; color:#CBD5E1;">
                    Drop <code>customer_churn_risk.csv</code> into <code>data/predictions/</code> to surface customer churn risk rankings and model evaluation metrics here.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

# 6. Raw Data Drill Tab
with tab_raw:
    st.markdown("#### 📋 Granular Transaction Explorer")
    default_cols = [
        "OrderID",
        "OrderDate",
        "CustomerName",
        "Segment",
        "Region",
        "State",
        "Category",
        "SubCategory",
        "ProductName",
        "Sales",
        "Quantity",
        "Discount",
        "Profit",
    ]
    available_default = [c for c in default_cols if c in filtered_df.columns]
    chosen_cols = st.multiselect("Visible Columns", filtered_df.columns.tolist(), default=available_default)

    display_df = filtered_df[chosen_cols] if chosen_cols else filtered_df
    render_glass_table(display_df, max_rows=100)

    csv_bytes = display_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="⬇️ Download Filtered Dataset (CSV)",
        data=csv_bytes,
        file_name="superstore_filtered_export.csv",
        mime="text/csv",
    )