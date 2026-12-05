"""Stage 2 ETL: raw Superstore CSV -> star schema (CSV files + SQL Server load script).

Usage (from the repo root):  python etl/etl.py
Input : data/raw/Sample - Superstore.csv
Output: data/cleaned/*.csv , sql/02_load_data.sql
"""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "Sample - Superstore.csv"
CLEAN = ROOT / "data" / "cleaned"
LOAD_SQL = ROOT / "sql" / "02_load_data.sql"

# ---------- Extract ----------
raw = pd.read_csv(RAW, encoding="cp1252", dtype={"Postal Code": str})
df = raw.copy()
print(f"Extracted {len(df)} rows, {df.shape[1]} columns")

# ---------- Transform ----------
assert df.isna().sum().sum() == 0, "unexpected missing values"
assert df["Row ID"].is_unique

text_cols = [c for c in df.columns if c not in
             ("Row ID", "Sales", "Quantity", "Discount", "Profit", "Order Date", "Ship Date")]
fixed = 0
for c in text_cols:
    new = df[c].str.replace(r"\s+", " ", regex=True).str.strip()  # also removes non-breaking spaces
    fixed += int((new != df[c]).sum())
    df[c] = new
print(f"Text values with whitespace fixed: {fixed}")

short = int((df["Postal Code"].str.len() < 5).sum())
df["Postal Code"] = df["Postal Code"].str.zfill(5)
print(f"Postal codes padded to 5 digits: {short} rows")

for c in ("Order Date", "Ship Date"):
    df[c] = pd.to_datetime(df[c], format="%m/%d/%Y")
assert (df["Ship Date"] >= df["Order Date"]).all()
assert (df["Sales"] > 0).all() and (df["Quantity"] > 0).all()
assert df["Discount"].between(0, 1).all()

# Rows identical in every column except Row ID: flagged, NOT removed (could be a real repeated line)
df["Is Repeated Line"] = df.drop(columns="Row ID").duplicated(keep=False).astype(int)
print(f"Rows flagged as repeated lines: {df['Is Repeated Line'].sum()}")

names = df.groupby("Product ID")["Product Name"].nunique()
print(f"Product IDs used for more than one product name: {(names > 1).sum()}")


# ---------- Dimensions ----------
def dimension(cols, key):
    d = df[list(cols)].drop_duplicates().sort_values(list(cols)).reset_index(drop=True)
    d.columns = list(cols.values())
    d.insert(0, key, d.index + 1)
    return d


customer = dimension({"Customer ID": "CustomerID", "Customer Name": "CustomerName",
                      "Segment": "Segment"}, "CustomerKey")
# Product ID alone is not unique, so the business key is (Product ID, Product Name)
product = dimension({"Product ID": "ProductID", "Product Name": "ProductName",
                     "Sub-Category": "SubCategory", "Category": "Category"}, "ProductKey")
location = dimension({"Postal Code": "PostalCode", "City": "City", "State": "State",
                      "Region": "Region", "Country": "Country"}, "LocationKey")
shipmode = dimension({"Ship Mode": "ShipMode"}, "ShipModeKey")

assert customer["CustomerID"].is_unique
assert not product.duplicated(["ProductID", "ProductName"]).any()
assert not location.duplicated(["PostalCode", "City", "State"]).any()

# Full calendar years, no gaps
days = pd.date_range(f"{df['Order Date'].min().year}-01-01", f"{df['Ship Date'].max().year}-12-31")
date = pd.DataFrame({
    "DateKey": days.strftime("%Y%m%d").astype(int),
    "FullDate": days.strftime("%Y-%m-%d"),
    "DayOfMonth": days.day,
    "DayName": days.day_name(),
    "MonthNumber": days.month,
    "MonthName": days.month_name(),
    "QuarterNumber": days.quarter,
    "YearNumber": days.year,
})


# ---------- Fact (grain: one order line) ----------
def lookup(frame, dim, source, target, key):
    out = frame.merge(dim[target + [key]], how="left", left_on=source, right_on=target,
                      validate="many_to_one")
    assert out[key].notna().all(), f"unmatched {key}"
    return out.drop(columns=target)


f = lookup(df, customer, ["Customer ID"], ["CustomerID"], "CustomerKey")
f = lookup(f, product, ["Product ID", "Product Name"], ["ProductID", "ProductName"], "ProductKey")
f = lookup(f, location.rename(columns={"PostalCode": "_pc", "City": "_city", "State": "_state"}),
           ["Postal Code", "City", "State"], ["_pc", "_city", "_state"], "LocationKey")
f = lookup(f, shipmode.rename(columns={"ShipMode": "_sm"}), ["Ship Mode"], ["_sm"], "ShipModeKey")

fact = pd.DataFrame({
    "SalesKey": f["Row ID"],
    "OrderID": f["Order ID"],
    "OrderDateKey": f["Order Date"].dt.strftime("%Y%m%d").astype(int),
    "ShipDateKey": f["Ship Date"].dt.strftime("%Y%m%d").astype(int),
    "CustomerKey": f["CustomerKey"],
    "ProductKey": f["ProductKey"],
    "LocationKey": f["LocationKey"],
    "ShipModeKey": f["ShipModeKey"],
    "Sales": f["Sales"].round(4),
    "Quantity": f["Quantity"],
    "Discount": f["Discount"].round(2),
    "Profit": f["Profit"].round(4),
    "IsRepeatedLine": f["Is Repeated Line"],
}).sort_values("SalesKey")

# ---------- Validate ----------
assert len(fact) == len(raw)
for m in ("Sales", "Quantity", "Profit"):
    assert abs(fact[m].sum() - raw[m].sum()) < 0.01, f"{m} total changed"

# ---------- Load ----------
tables = {"Dim_Date": date, "Dim_Customer": customer, "Dim_Product": product,
          "Dim_Location": location, "Dim_ShipMode": shipmode, "Fact_Sales": fact}
CLEAN.mkdir(parents=True, exist_ok=True)


def literal(v):
    if isinstance(v, str):
        return "N'" + v.replace("'", "''") + "'"
    if isinstance(v, float):
        return f"{v:.4f}"
    return str(v)


with open(LOAD_SQL, "w", encoding="utf-8-sig", newline="\n") as out:
    out.write("-- Generated by etl/etl.py. Run after 01_create_schema.sql\n")
    out.write("USE SuperstoreDW;\nGO\nSET NOCOUNT ON;\nGO\n")
    for name, t in tables.items():
        t.to_csv(CLEAN / f"{name}.csv", index=False, encoding="utf-8-sig")
        cols = ", ".join(t.columns)
        rows = list(zip(*(t[c].tolist() for c in t.columns)))
        for i in range(0, len(rows), 500):
            values = ",\n".join("(" + ", ".join(map(literal, r)) + ")" for r in rows[i:i + 500])
            out.write(f"INSERT INTO {name} ({cols}) VALUES\n{values};\nGO\n")
        print(f"{name}: {len(t)} rows")
print("Done")
