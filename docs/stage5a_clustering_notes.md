# Stage 5(a): Customer Segmentation (Clustering): Notes

**Owner:** Mohamed Hesham
**Notebook:** `notebooks/03_clustering.ipynb`
**Answers:** Business Question #7 (customer segments) and, together with the profit view, #10 (which segments drive profit and which rely on steep discounts).

---

## Who should read what

| Reader | Role | Read these sections | Rules to read (in section 6) | Files to use |
|---|---|---|---|---|
| **Aiten** | Report / insights / QA | 3, 4, 5, 7 and the notebook's section 9 ("Summary for the report") | None | `segment_descriptions.csv`, notebook |
| **Ahmed Hazem** | Streamlit dashboard | 5, 6 | 1, 2, 5 | `customer_segments.csv`, `segment_descriptions.csv` |
| **Clara** | Power BI dashboard | 5, 6 | 1, 2, 5 | `customer_segments.csv`, `segment_descriptions.csv` |
| **Hager** | Churn model (optional) | 6 | 1, 3, 4 | `customer_segments_precutoff.csv` (optional; not in the repo, created on request), only if the segment is used as a feature |
| **Ziad** | Data Warehouse (optional) | 6 | 2 | `customer_segments.csv`, only if the team wants the table in the Warehouse |

---

## 1. What the notebook does
*For: everyone.*

Reads the cleaned Star-Schema tables, builds one row per customer (RFM + discount reliance), clusters customers with K-Means (k = 4), profiles and names the segments, and saves the result as `customer_segments.csv`.

## 2. How to run it
*For: anyone who re-runs the notebook (Mohamed).*

1. Put the notebook in `notebooks/`, next to the `data/cleaned/` folder.
2. Use Python with: `pandas numpy scikit-learn matplotlib seaborn` (add `sqlalchemy pyodbc` only for SQL mode). The results in these notes were produced with **scikit-learn 1.9.1, numpy 2.5.4, pandas 3.1.1**.
3. Run all cells top to bottom (**Restart & Run All**).

Settings (in the data-extraction cell):

| Setting | Default | Meaning |
|---|---|---|
| `DATA_SOURCE` | `"csv"` | `"csv"` reads `data/cleaned/*.csv`. `"sql"` reads `SuperstoreDW` on SQL Server. |
| `EXCLUDE_REPEATED` | `False` | Stage 2 flags repeated lines (`IsRepeatedLine`) and keeps them. 2 of 9,994 lines. Effect on segments is minimal. |
| `CHURN_SAFE` | `False` | `True` builds the pre-cutoff version for the churn model (optional, for Hager; see section 6). |
| `K` | `4` | Number of segments. |

Expected result with defaults: **793 customers, Silhouette 0.197, Davies-Bouldin 1.421, segment sizes 262 / 228 / 162 / 141.**

## 3. Method in short
*For: Aiten (report).*

- **Features used for clustering:** Recency, Frequency, Monetary, Categories (number of categories bought), AvgDiscount (average line discount).
- **AOV** is used for profiling only. It is derived from Monetary and strongly correlated with it (about 0.89), so including both would double-count spending.
- **Preprocessing:** `log1p` on right-skewed features (Recency, Monetary), winsorize at 1% / 99% (no customer is removed), `StandardScaler`.
- **Algorithm:** K-Means with Euclidean distance, `n_init=10`, `random_state=42`.
- **Recency** is measured from 2017-12-31 (the day after the last order).

## 4. Why k = 4
*For: Aiten (report quality metrics).*

| k | Silhouette | Davies-Bouldin |
|---|---|---|
| 2 | 0.336 | 1.368 |
| 3 | 0.215 | 1.530 |
| **4** | **0.197** | **1.421** |
| 5 | 0.193 | 1.386 |

- k = 2 has the highest Silhouette but only splits customers into high and low value, which is too coarse for business actions.
- k = 4 gives interpretable segments and isolates a loss-making, discount-heavy segment.
- Silhouette is moderate (about 0.2): customer behavior is a continuum, not clearly separated groups. Read the segments as practical groupings.

## 5. The four segments
*For: Aiten, Ahmed Hazem, Clara.*

| Segment | Customers | % Revenue | Avg Recency (days) | Avg Orders | Avg Monetary | Profit Margin | Avg Discount | Suggested action |
|---|---|---|---|---|---|---|---|---|
| Champions | 262 | 48.5% | 54 | 8.9 | 4,249 | 11.8% | 16.1% | Loyalty program and cross-sell offers |
| High-Value Dormant | 228 | 31.0% | 166 | 5.5 | 3,126 | 21.0% | 8.5% | Reactivation campaign without deep discounts |
| Loss-Making (Discount-Heavy) | 162 | 15.6% | 191 | 5.4 | 2,209 | -1.1% | 24.1% | Set a discount cap and clear promotion rules |
| Lapsed / Low Value | 141 | 4.9% | 243 | 3.8 | 804 | 7.9% | 17.3% | Low-cost email only |

Profit Margin = SUM(Profit) / SUM(Sales) × 100 (Stage 1 KPI definition). Overall margin is 12.5%.
Full descriptions are in `data/segment_descriptions.csv`.

## 6. Output files and how to use them
*For: Ahmed Hazem, Clara (dashboards); Hager (optional: rules 1, 3, 4); Ziad (rule 2).*

| File | Content | For |
|---|---|---|
| `data/customer_segments.csv` | `customer_id`, `cluster`, `label` (793 rows) | Ahmed Hazem, Clara (dashboards) |
| `data/segment_descriptions.csv` | Description, suggested action and summary numbers per segment (4 rows) | Aiten (report); Ahmed Hazem, Clara (texts in the dashboards) |
| `data/customer_segments_precutoff.csv` (**optional; not in the repo; created on request**) | Same columns, built only from orders before the churn cutoff (2017-10-01). 790 customers. Sizes 267 / 244 / 140 / 139 | Hager (churn model, optional), only if the segment is used as a feature |

**Rules for using the files** (each rule says who it is for):

1. **Use `label`, not `cluster`.** *(For: Ahmed Hazem, Clara; Hager, optional.)* The label names are stable. The numeric `cluster` ids are only guaranteed to be the same when the notebook is run with the same library versions: with scikit-learn 1.9.1 and `random_state=42`, the results are reproducible (same segment sizes and same cluster ids). With a different scikit-learn or numpy version the ids (0, 1, 2, 3) may be assigned to different segments, but each segment still gets its correct `label`, because the names are assigned from the profile (RFM ranking and profit margin), not from the id.
2. **Join key.** *(For: Ahmed Hazem, Clara; Ziad if the table is loaded into the Warehouse.)* `customer_id` equals `CustomerID` in `Dim_Customer` (for example `AA-10315`). It is **not** `CustomerKey`.
   - **Ahmed Hazem (Streamlit):** merge `customer_segments.csv` with `Dim_Customer` (or with a table already joined to it) on `customer_id` = `CustomerID`:
     ```python
     df = segments.merge(dim_customer, left_on="customer_id", right_on="CustomerID", how="left")
     ```
   - **Clara (Power BI):** create the relationship `customer_segments[customer_id]` to `Dim_Customer[CustomerID]` (one-to-one: each customer has exactly one segment).
   - `CustomerKey` is a number (1, 2, 3, ...), while `customer_id` is text like `AA-10315`, so a join on `CustomerKey` will not match.
3. **Churn model (optional).** *(For: Hager, optional.)* The full `customer_segments.csv` uses all orders up to the end of the data, so using it as a churn feature leaks information from after the cutoff (Stage 1 requires features computed strictly before the cutoff). If the segment is used as a feature, use `customer_segments_precutoff.csv` only, and do not mix the two versions. This file is not in the repo: to create it, set `CHURN_SAFE = True` in the notebook, run it, send the generated file to Hager, then set `CHURN_SAFE` back to `False`.
4. **Text label (optional).** *(For: Hager, optional.)* The `label` column is text. Encode it before feeding it to a model.
5. **Dashboard names.** *(For: Ahmed Hazem, Clara.)* In the dashboards, suggested names: the original segment field as "Customer Segment" and this `label` as "Behavioral Segment", to avoid confusion.

### How to use `segment_descriptions.csv`
*For: Ahmed Hazem and Clara (texts in the dashboards) and Aiten (summary numbers for the report).*

A small reference table: 4 rows, one per segment. Join it to `customer_segments.csv` on `label`.

| Column | Use | Who uses it |
|---|---|---|
| `label` | Join key to `customer_segments.csv` | Ahmed Hazem, Clara |
| `description` | Text to show next to a segment (tooltip, card, note under a chart) | Ahmed Hazem, Clara |
| `suggested_action` | Recommended action per segment (useful for the Marketing / CRM view) | Ahmed Hazem, Clara, Aiten |
| `customers`, `pct_customers`, `pct_revenue`, `avg_recency_days`, `avg_orders`, `avg_monetary`, `profit_margin_pct`, `avg_discount_pct` | Summary numbers for the report. `pct` means percent: `33.0` means 33% | Aiten (report only; see the note below for dashboards) |

**The numbers are fixed.** They were computed once on the full data, so they do not change when a dashboard filter (year, region, category) is applied. **For Ahmed Hazem and Clara:** in the dashboards, calculate numbers live from `Fact_Sales` joined to `customer_segments` (use the Stage 1 formulas, for example Profit Margin = SUM(Profit) / SUM(Sales)), and use this file only for the texts (`description`, `suggested_action`).

The file is optional for the dashboards. If Ahmed Hazem and Clara do not need it, they can ignore it.

## 7. Limitations
*For: Aiten (report).*

- Segments describe past behavior (2014 to 2017) and show association, not causation.
- Silhouette is moderate, so segment boundaries are soft.
- Segment names were assigned by the analyst from the profile table. Review them if the data or k changes.
- Profit is taken directly from the source `Profit` column (no cost data).
- If the cleaned data changes, re-run the notebook and notify the team so the files are replaced.
