# Stage 5 (c): Classification - Churn Prediction

Owner: Hagar (person 7) | Branch: `person-7-classification`
Notebook: `notebooks/05_classification.ipynb`

## 1. Summary

- **Goal:** predict which customers will not buy in the final 90 days of the data, so retention offers can be targeted.
- **Definition (Stage 1):** `churn = 1` if the customer placed no order in the final 90-day window before the dataset end date. Cutoff = last order date minus 90 days = **2017-10-01**. Active customers (at least one order in the window) get `churn = 0`. The 90-day window is a working assumption defined in Stage 1.
- **No data leakage:** every feature is computed from orders **strictly before** the cutoff; the target uses orders on or after it. Last order date used in features: 2017-09-30.
- **Population:** 790 customers who have at least one order before the cutoff (790 of 793). Churn rate **45.2%** (357 churned, 433 stayed). Classes are roughly balanced, so `class_weight='balanced'` is enough (SMOTE not needed).
- **Selected model:** Logistic Regression, because it has the highest ROC-AUC in 5-fold cross-validation on the training set. The test set was used only for the final evaluation.
- **Main result:** all models score a test ROC-AUC of about **0.5**, the same as the Dummy baseline. With the current transaction-based features the model **cannot separate customers who leave from customers who stay**. See section 5 for the interpretation and what we recommend.

## 2. Files delivered

| File | What it is |
|---|---|
| `notebooks/05_classification.ipynb` | Full pipeline (merge, cutoff, features, checks, models, evaluation, importance, thresholds, output tables) |
| `data/predictions/customer_churn_risk.csv` | **Main output.** One row per customer: `customer_id`, `churn_probability`, `risk_level` |
| `sql/05_customer_churn_risk.sql` | SQL Server script (database `SuperstoreDW`): creates and loads `customer_churn_risk` |
| `data/predictions/model_metrics.csv` | Test-set metrics for every model |
| `data/predictions/threshold_table.csv` | Precision / recall / F1 at thresholds 0.3 to 0.7 (selected model) |
| `data/predictions/feature_importance.csv` | Logistic Regression feature importance (share of absolute standardized coefficients) |
| `data/predictions/risk_by_segment.csv` | Average predicted risk and actual churn rate by Segment and Region |
| `docs/stage5_classification_notes.md` | This file |

### Output table: `customer_churn_risk`

| Column | Type | Meaning |
|---|---|---|
| `customer_id` | VARCHAR(20), PK | **`Dim_Customer.CustomerID`** (for example `AA-10315`), not `CustomerKey`. Join to `Dim_Customer` on `CustomerID`. |
| `churn_probability` | DECIMAL(6,4) | Predicted probability of churn (0 to 1). Out-of-fold, so every customer is scored by a model that never saw that customer. |
| `risk_level` | VARCHAR(10) | **Relative ranking** of `churn_probability`: bottom 25% = `Low`, middle 50% = `Medium`, top 25% = `High`. It is not a calibrated probability. |

Current distribution: Medium 394, Low 198, High 198 (790 rows, no duplicates, probabilities from 0.1214 to 0.8708).

**Customers without a score:** the table has 790 of the 793 customers. Three customers (`CD-12280`, `JR-15700`, `PH-18790`) have no score because their first order was on or after the cutoff, so there is no past behavior to predict from.

## 3. How to run

1. Python 3.10+ and: `pip install pandas scikit-learn matplotlib notebook`
2. Open the notebook from the `notebooks/` folder (it reads `../data/cleaned/` and writes to `../data/predictions/` and `../sql/`).
3. Run all cells (about 1 to 2 minutes). Results are reproducible (`random_state=42`).

If the cleaned tables change after delivery, re-run the notebook and tell the owners of the downstream pages (Streamlit and Power BI).

## 4. Method

- **Tables used:** `Fact_Sales`, `Dim_Date`, `Dim_Customer`, `Dim_Location`, `Dim_Product` (merged on the surrogate keys). Frequency counts **distinct `OrderID`**, not rows.
- **Features (customer level, past data only):** frequency, monetary, recency, tenure, AOV, number of order lines, total quantity, number of categories and sub-categories, average discount, share of discounted lines, total profit, profit margin, average gap in days between a customer's orders (customers with a single order get the median gap), customer segment (from `Dim_Customer`), and region (one-hot encoded; city/state has too many values, so region is used).
- **Split:** 75% train (592) / 25% test (198), stratified, `random_state=42`.
- **Models:** Dummy baseline, Logistic Regression (scaled, log-transformed skewed columns, `monetary` dropped because it equals frequency x AOV), Decision Tree (depth 3), Random Forest (300 trees; also tuned with `GridSearchCV`, best `max_depth=5`, `min_samples_leaf=20`).
- **Selection:** the model with the highest ROC-AUC in 5-fold stratified cross-validation on the training set (Logistic Regression). The test set is used once for final scoring and is not used to choose the model.
- **Metric choice:** recall and ROC-AUC matter more than accuracy. Missing a customer who leaves costs more than sending an offer to someone who would have stayed, and accuracy is misleading (the Dummy baseline gets about 55% accuracy while catching nobody).
- **Output table:** out-of-fold probabilities from the selected model (5-fold) for all 790 customers.

## 5. Results

Cross-validation on the training set (mean of 5 folds):

| Model | Accuracy | Recall | F1 | ROC-AUC |
|---|---|---|---|---|
| Dummy | 0.547 | 0.000 | 0.000 | 0.500 |
| **Logistic Regression (selected)** | 0.519 | 0.485 | 0.477 | **0.534** |
| Decision Tree | 0.471 | 0.448 | 0.395 | 0.464 |
| Random Forest | 0.482 | 0.426 | 0.426 | 0.468 |

The tuned Random Forest (`GridSearchCV`) reached a cross-validation ROC-AUC of 0.472.

Test set (198 customers, scored once):

| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|---|---|---|---|---|---|
| Dummy | 0.551 | 0.000 | 0.000 | 0.000 | 0.500 |
| Logistic Regression | 0.480 | 0.434 | 0.517 | 0.472 | 0.479 |
| Decision Tree | 0.515 | 0.472 | 0.674 | 0.556 | 0.545 |
| Random Forest | 0.510 | 0.453 | 0.438 | 0.446 | 0.501 |
| Random Forest (tuned) | 0.495 | 0.438 | 0.438 | 0.438 | 0.467 |

`customer_churn_risk` uses Logistic Regression, selected by cross-validation. The Decision Tree has the highest test ROC-AUC (0.545), but it scored only 0.464 in cross-validation, so this is noise and not a reason to switch: with 198 test customers, the ROC-AUC of a model with no skill can easily land anywhere between about 0.41 and 0.57. The out-of-fold ROC-AUC of the delivered probabilities on all 790 customers is **0.513**.

Threshold table (Logistic Regression, test set):

| Threshold | Precision | Recall | F1 |
|---|---|---|---|
| 0.3 | 0.446 | 0.978 | 0.613 |
| 0.4 | 0.436 | 0.843 | 0.575 |
| 0.5 | 0.434 | 0.517 | 0.472 |
| 0.6 | 0.474 | 0.101 | 0.167 |
| 0.7 | 0.286 | 0.022 | 0.042 |

**Interpretation**

- ROC-AUC is about 0.5 for every model: ranking customers by predicted probability is no better than random.
- Feature importance (Logistic Regression, share of absolute standardized coefficients) is spread thinly: `total_qty` (log) 0.134, `total_profit` 0.130, `profit_margin` 0.130, `n_subcategories` 0.109, `n_categories` 0.089, `aov` (log) 0.070. No single driver stands out. These are model weights, not causes.
- Customers who churned and who stayed look alike: median recency 110 vs 120 days, median frequency 5 vs 5, median spend 1,762 vs 2,053, median tenure 1,118 vs 1,115 days. The absolute correlation of any feature with churn is below 0.06.
- Risk levels do not separate churners: the actual churn rate is 50.0% in `High`, 42.9% in `Medium` and 44.9% in `Low`.
-We also tested churn windows of 60, 120, 180 and 270 days (notebook section 13). The out-of-fold ROC-AUC stayed between 0.44 and 0.51 in all cases, so changing the window alone does not fix it.

**Likely reasons (hypotheses, not proven)**

1. Small sample: 790 customers, 198 in the test set.
2. The typical gap between a customer's orders is about 6 to 7 months (median of each customer's average gap = 195 days), so a 90-day window is short and "no purchase in 90 days" is normal behavior for these customers.
3. Superstore is a sample dataset with weak behavioral patterns.
4. Features come from transactions only (no campaign contact, returns, or satisfaction data).

## 6. Notes by recipient

### Streamlit and Power BI owners (Predictions page/tab)

- Read `customer_churn_risk` (SQL Server table, or `data/predictions/customer_churn_risk.csv`). Join to `Dim_Customer` on `CustomerID`.
- The table has **790 of 793 customers**. Three customers (`CD-12280`, `JR-15700`, `PH-18790`) have no score because their first order was after the cutoff. Use a **Left Join** and show them as "Not scored".
- Show the model metrics next to the probabilities, especially **ROC-AUC** and **recall** (`model_metrics.csv`), and add a caption that the model has weak predictive power. Please do not present the risk levels as a strong forecast.
- `risk_level` is a relative ranking (top 25% = High), so the three levels are always about 25% / 50% / 25% of customers. A histogram of `churn_probability` or a ranking of the top customers by probability can also be shown.
- `threshold_table.csv` shows the precision/recall trade-off for choosing a cutoff.

### Insights and report owner

- **Model comparison:** section 5 above (same numbers as the notebook).
- **Top churn factors:** `feature_importance.csv`. No dominant driver; see interpretation above. This is a finding in itself and should be reported as a limitation.
- **Retention recommendations (honest version):**
  1. Do not base a retention campaign on this model alone.
  2. Focus on turning first-time buyers into repeat buyers; the data shows most customers buy only a few times a year.
  3. A stronger model needs more data: more customers, campaign engagement, returns, satisfaction.
  4. Agree on whether a longer churn window (for example 180 days) fits the business better.

### Segment and region notes

- The notebook uses the `Segment` column from `Dim_Customer` (Consumer, Corporate, Home Office) as a feature. It does not use the clustering labels.
- `risk_by_segment.csv`: average predicted probability and actual churn rate by segment and region. Differences are small (actual churn rate: Home Office 47.6%, Consumer 45.0%, Corporate 44.1%; by region 42.1% to 46.7%) and not reliable with this sample size.

### For whoever works on this next

- Change the churn window by editing `pd.Timedelta(days=90)` in the cutoff cell (section 2) and re-running everything.
- To add features, extend section 3 using the `past` DataFrame only (never use `future`).
- Keep the test set untouched until final scoring; compare and select models with cross-validation on the training set.
- The SQL script targets SQL Server (`USE SuperstoreDW;`). If the team moves to PostgreSQL or MySQL, adjust `USE`, `GO` and the `IF OBJECT_ID ... DROP TABLE` line accordingly.