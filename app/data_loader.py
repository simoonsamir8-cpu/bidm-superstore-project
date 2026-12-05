from pathlib import Path
import pandas as pd
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
CLEANED_DATA_DIR = BASE_DIR / "data" / "cleaned"
NOTEBOOKS_DIR = BASE_DIR / "notebooks"


@st.cache_data(show_spinner=False)
def load_superstore_warehouse() -> pd.DataFrame:
    """Load and join the cleaned Star Schema tables into a unified analytical view."""
    fact_sales = pd.read_csv(CLEANED_DATA_DIR / "Fact_Sales.csv")
    dim_date = pd.read_csv(CLEANED_DATA_DIR / "Dim_Date.csv")
    dim_customer = pd.read_csv(CLEANED_DATA_DIR / "Dim_Customer.csv")
    dim_product = pd.read_csv(CLEANED_DATA_DIR / "Dim_Product.csv")
    dim_location = pd.read_csv(CLEANED_DATA_DIR / "Dim_Location.csv")
    dim_shipmode = pd.read_csv(CLEANED_DATA_DIR / "Dim_ShipMode.csv")

    # Join Order Date (Role-playing Date Dimension)
    order_dates = dim_date.rename(columns={"FullDate": "OrderDate"})
    df = fact_sales.merge(
        order_dates,
        left_on="OrderDateKey",
        right_on="DateKey",
        how="left",
    ).drop(columns=["DateKey"])

    # Join Ship Date to compute fulfillment lead time
    ship_dates = dim_date[["DateKey", "FullDate"]].rename(columns={"FullDate": "ShipDate"})
    df = df.merge(
        ship_dates,
        left_on="ShipDateKey",
        right_on="DateKey",
        how="left",
    ).drop(columns=["DateKey"])

    # Join remaining Dimensions
    df = (
        df.merge(dim_customer, on="CustomerKey", how="left")
        .merge(dim_product, on="ProductKey", how="left")
        .merge(dim_location, on="LocationKey", how="left")
        .merge(dim_shipmode, on="ShipModeKey", how="left")
    )

    df["OrderDate"] = pd.to_datetime(df["OrderDate"])
    df["ShipDate"] = pd.to_datetime(df["ShipDate"])
    df["ShippingDays"] = (df["ShipDate"] - df["OrderDate"]).dt.days
    df["YearMonth"] = df["OrderDate"].dt.to_period("M").astype(str)

    return df


@st.cache_data(show_spinner=False)
def load_optional_table(filename: str) -> pd.DataFrame | None:
    """Safely load Data Mining output CSVs from notebooks/ or notebooks/."""
    candidate_paths = [
        NOTEBOOKS_DIR / filename,
        CLEANED_DATA_DIR / filename,
        BASE_DIR / "data" / "mining" / filename,
        BASE_DIR / "data" / filename,
    ]
    for path in candidate_paths:
        if path.exists():
            return pd.read_csv(path)

    # Search any subfolder inside notebooks/ automatically
    if NOTEBOOKS_DIR.exists():
        matches = list(NOTEBOOKS_DIR.rglob(filename))
        if matches:
            return pd.read_csv(matches[0])

    return None