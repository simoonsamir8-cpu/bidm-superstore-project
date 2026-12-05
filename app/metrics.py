import pandas as pd


def compute_kpis(filtered_df: pd.DataFrame, base_df: pd.DataFrame) -> dict:
    """Compute core executive KPIs and period-over-period deltas."""
    revenue = float(filtered_df["Sales"].sum())
    profit = float(filtered_df["Profit"].sum())
    orders = int(filtered_df["OrderID"].nunique())
    aov = revenue / orders if orders > 0 else 0.0
    margin = (profit / revenue * 100.0) if revenue > 0 else 0.0

    min_date = filtered_df["OrderDate"].min()
    max_date = filtered_df["OrderDate"].max()
    period_days = max((max_date - min_date).days, 1)
    prev_end = min_date - pd.Timedelta(days=1)
    prev_start = prev_end - pd.Timedelta(days=period_days)

    prev_df = base_df[
        (base_df["OrderDate"] >= prev_start) & (base_df["OrderDate"] <= prev_end)
    ]

    prev_rev = float(prev_df["Sales"].sum())
    prev_prof = float(prev_df["Profit"].sum())
    prev_ord = int(prev_df["OrderID"].nunique())
    prev_aov = prev_rev / prev_ord if prev_ord > 0 else 0.0
    prev_margin = (prev_prof / prev_rev * 100.0) if prev_rev > 0 else 0.0

    def pct_delta(curr: float, prev: float) -> float | None:
        if prev == 0:
            return None
        return ((curr - prev) / abs(prev)) * 100.0

    return {
        "revenue": revenue,
        "revenue_delta": pct_delta(revenue, prev_rev),
        "profit": profit,
        "profit_delta": pct_delta(profit, prev_prof),
        "orders": orders,
        "orders_delta": pct_delta(orders, prev_ord),
        "aov": aov,
        "aov_delta": pct_delta(aov, prev_aov),
        "margin": margin,
        "margin_delta": (margin - prev_margin) if prev_rev > 0 else None,
    }


def build_subcategory_table(df: pd.DataFrame) -> pd.DataFrame:
    """Build performance summary table with monthly sparkline series."""
    summary = (
        df.groupby(["Category", "SubCategory"], as_index=False)
        .agg(
            Revenue=("Sales", "sum"),
            Profit=("Profit", "sum"),
            Orders=("OrderID", "nunique"),
            AvgDiscount=("Discount", "mean"),
        )
        .sort_values("Revenue", ascending=False)
    )
    summary["MarginPct"] = (
        summary["Profit"] / summary["Revenue"].replace(0, pd.NA) * 100.0
    ).fillna(0.0)
    summary["AvgDiscountPct"] = summary["AvgDiscount"] * 100.0

    monthly = (
        df.groupby(["SubCategory", "YearMonth"], as_index=False)["Sales"]
        .sum()
        .sort_values("YearMonth")
    )
    trends = (
        monthly.groupby("SubCategory")["Sales"]
        .apply(list)
        .to_dict()
    )
    summary["MonthlyTrend"] = summary["SubCategory"].map(trends)
    return summary[
        ["Category", "SubCategory", "Revenue", "Profit", "MarginPct", "Orders", "AvgDiscountPct", "MonthlyTrend"]
    ]