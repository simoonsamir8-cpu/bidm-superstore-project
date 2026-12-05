import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

INDIGO = "#6366F1"
CYAN = "#06B6D4"
EMERALD = "#10B981"
ROSE = "#F43F5E"
VIOLET = "#8B5CF6"
GRID_COLOR = "rgba(148, 163, 184, 0.15)"


def plot_revenue_margin_dual_axis(df: pd.DataFrame) -> go.Figure:
    """Dual-axis monthly Revenue (bars) vs Profit Margin % (line)."""
    monthly = (
        df.groupby("YearMonth", as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"))
        .sort_values("YearMonth")
    )
    monthly["MarginPct"] = (
        monthly["Profit"] / monthly["Revenue"].replace(0, float("nan")) * 100.0
    ).fillna(0.0)

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Bar(
            x=monthly["YearMonth"],
            y=monthly["Revenue"],
            name="Revenue ($)",
            marker=dict(
                color=INDIGO,
                line=dict(color=CYAN, width=0.6),
            ),
            opacity=0.85,
        ),
        secondary_y=False,
    )

    fig.add_trace(
        go.Scatter(
            x=monthly["YearMonth"],
            y=monthly["MarginPct"],
            name="Profit Margin (%)",
            mode="lines+markers",
            line=dict(color=CYAN, width=3, shape="spline"),
            marker=dict(size=6, color=EMERALD, line=dict(color="#0B1120", width=1)),
        ),
        secondary_y=True,
    )

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        height=390,
        margin=dict(l=15, r=15, t=35, b=15),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        hovermode="x unified",
    )
    fig.update_xaxes(showgrid=False)
    fig.update_yaxes(title_text="Revenue ($)", secondary_y=False, gridcolor=GRID_COLOR)
    fig.update_yaxes(title_text="Profit Margin (%)", secondary_y=True, showgrid=False)
    return fig


def plot_region_category_performance(df: pd.DataFrame) -> go.Figure:
    """Grouped bar chart of Revenue by Region and Category."""
    grouped = (
        df.groupby(["Region", "Category"], as_index=False)
        .agg(Revenue=("Sales", "sum"), Profit=("Profit", "sum"))
    )
    fig = px.bar(
        grouped,
        x="Region",
        y="Revenue",
        color="Category",
        barmode="group",
        color_discrete_sequence=[INDIGO, CYAN, EMERALD],
        template="plotly_dark",
        height=390,
    )
    fig.update_traces(marker_line_width=0, opacity=0.9)
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=15, r=15, t=35, b=15),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        yaxis_title="Revenue ($)",
        xaxis_title="",
        yaxis=dict(gridcolor=GRID_COLOR),
        xaxis=dict(showgrid=False),
    )
    return fig


def plot_discount_profit_scatter(df: pd.DataFrame) -> go.Figure:
    """Sub-category profitability vs average discount rate with trend & quadrant lines."""
    sub = (
        df.groupby(["Category", "SubCategory"], as_index=False)
        .agg(
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            AvgDiscount=("Discount", "mean"),
        )
    )
    sub["AvgDiscountPct"] = sub["AvgDiscount"] * 100.0

    fig = px.scatter(
        sub,
        x="AvgDiscountPct",
        y="Profit",
        size="Revenue",
        color="Category",
        text="SubCategory",
        color_discrete_sequence=[CYAN, VIOLET, ROSE],
        template="plotly_dark",
        height=400,
    )

    # Trendline (Linear Regression)
    x_vals = sub["AvgDiscountPct"]
    y_vals = sub["Profit"]
    if len(sub) > 1 and x_vals.std() > 0:
        slope = ((x_vals - x_vals.mean()) * (y_vals - y_vals.mean())).sum() / (
            (x_vals - x_vals.mean()) ** 2
        ).sum()
        intercept = y_vals.mean() - slope * x_vals.mean()
        x_line = [float(x_vals.min()), float(x_vals.max())]
        y_line = [intercept + slope * x for x in x_line]
        fig.add_trace(
            go.Scatter(
                x=x_line,
                y=y_line,
                mode="lines",
                name="Profit Trendline",
                line=dict(color=ROSE, width=2.2, dash="dash"),
                hoverinfo="skip",
            )
        )

    # Zero-profit & average-discount quadrant lines
    fig.add_hline(
        y=0,
        line_dash="solid",
        line_color="rgba(248, 250, 252, 0.35)",
        annotation_text="Break-even ($0)",
        annotation_position="bottom right",
    )
    fig.add_vline(
        x=float(x_vals.mean()),
        line_dash="dot",
        line_color="rgba(6, 182, 212, 0.45)",
        annotation_text="Avg Discount",
        annotation_position="top right",
    )

    fig.update_traces(
        textposition="top center",
        textfont=dict(size=10, color="#E2E8F0"),
        selector=dict(mode="markers+text"),
    )
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=15, r=15, t=30, b=15),
        xaxis_title="Average Discount (%)",
        yaxis_title="Total Profit ($)",
        xaxis=dict(gridcolor=GRID_COLOR, zeroline=False),
        yaxis=dict(gridcolor=GRID_COLOR, zeroline=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
    )
    return fig