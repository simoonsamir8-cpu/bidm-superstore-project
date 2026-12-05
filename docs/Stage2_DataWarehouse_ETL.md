# Stage 2: Data Warehouse & ETL

## 1. Design
Star schema in Microsoft SQL Server (`SuperstoreDW`). Grain: **one row per product line within an order** (as set in the Stage 1 charter).

![Star schema](star_schema.png)

A star schema was chosen over a snowflake: fewer joins, simpler OLAP queries and a direct fit for Power BI.

| Table | Rows |
|---|---|
| Fact_Sales | 9,994 |
| Dim_Date | 1,826 (2014-2018, no gaps) |
| Dim_Customer | 793 |
| Dim_Product | 1,894 |
| Dim_Location | 632 |
| Dim_ShipMode | 4 |

**Hierarchies**
- Time: Year > Quarter > Month > Day
- Product: Category > Sub-Category > Product
- Geography: Country > Region > State > City > Postal Code

`Dim_Date` is used twice (order date and ship date). `OrderID` stays in the fact table as a degenerate dimension.

## 2. ETL (`etl/etl.py`)
**Extract:** read the raw CSV (Windows-1252 encoding, postal code as text).

**Transform**
| Step | Result |
|---|---|
| Missing values check | none |
| Extra / non-breaking whitespace in text | 273 values fixed |
| 4-digit postal codes padded to 5 | 438 rows |
| Dates parsed from M/D/YYYY; ship date >= order date | all valid |
| Sales > 0, Quantity > 0, Discount between 0 and 1 | all valid |
| Repeated lines (identical except Row ID) | 2 rows, flagged in `IsRepeatedLine`, kept |
| Product IDs shared by different product names | 32; surrogate `ProductKey` per (ID, name) |
| Surrogate keys | all dimensions |

**Load:** the script writes `data/cleaned/*.csv` and `sql/02_load_data.sql`.

## 3. How to run
1. (Optional, to regenerate) put the raw file in `data/raw/`, then `pip install pandas` and `python etl/etl.py`.
2. In SSMS run, in order: `sql/01_create_schema.sql`, `sql/02_load_data.sql`, `sql/03_validation.sql`.

`01_create_schema.sql` drops and recreates the warehouse tables, so it can be re-run.

## 4. Validation
| Check | Value |
|---|---|
| Order lines | 9,994 |
| Orders | 5,009 |
| Customers | 793 |
| Total sales | 2,297,200.86 |
| Total profit | 286,397.02 |
| Units sold | 37,873 |
| Loss-making lines | 1,871 |
| Margin: Furniture / Office Supplies / Technology | 2.49% / 17.04% / 17.40% |

These match the Stage 1 baseline figures.

## 5. Notes for later stages
- Use the view `vw_SalesAnalysis` for a flat table, or the star tables directly in Power BI.
- Count orders with `COUNT(DISTINCT OrderID)`.
- Profit margin = `SUM(Profit) / SUM(Sales)`; do not average per-line margins.
- Count products by `ProductKey`: 1,894 (ID + name pairs), versus 1,862 distinct Product IDs.
