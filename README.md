# Cart2Insights: Decoding E-Commerce Performance

End-to-end analytics on the Olist Brazilian e-commerce dataset (9 related tables, ~100k orders, 2016-2018):
Python/Pandas cleaning → SQL database → feature engineering → EDA → hypothesis tests → interactive Streamlit dashboard → business insights.

## Objective
Turn raw order, product, seller, payment, delivery and review data into actionable insight on sales, customers,
sellers, delivery performance and customer satisfaction.

## Project structure
```
src/config.py        settings; DB credentials from env vars / .env (nothing hardcoded)
src/clean.py         load, data-quality report, cleaning (Steps 3-5)
src/features.py      feature engineering (Step 7)
src/er_diagram.py     draws docs/er_diagram.png (Step 2)
src/db.py            create schema + load into SQL via SQLAlchemy (Step 6)
src/pipeline.py      runs clean -> features -> database in one command
src/eda.py           EDA from SQL, saves figures to reports/figures (Step 8)
src/stats_tests.py   t-test, ANOVA, chi-square (Step 9)
sql/schema.sql       tables, primary and foreign keys, indexes (MySQL 8 / SQLite)
sql/queries.sql      10 business queries: joins, CTEs, subqueries, window functions (Step 10)
app/streamlit_app.py interactive dashboard on top of the SQL database (Step 10)
docs/                data dictionary, ER diagram (er_diagram.png), business insights
reports/             data-quality, dtype and outlier reports, statistical results, EDA figures
```

## Setup
```bash
pip install -r requirements.txt
# put the 9 CSVs in data/raw/ (see data/raw/README.md)
cp .env.example .env        # MySQL: set DB_ENGINE=mysql plus credentials, and create the DB:  CREATE DATABASE cart2insights;
                            # SQLite: leave DB_ENGINE unset (or =sqlite), no server needed
python src/pipeline.py      # clean, engineer features, load SQL (about 1 minute)
python src/eda.py           # figures -> reports/figures
python src/stats_tests.py   # hypothesis tests -> reports/statistical_results.json
streamlit run app/streamlit_app.py
```

## Method summary
**Quality checks (Step 4):** shape, dtypes, missing values, duplicates, primary-key uniqueness and IQR outliers (reported in `reports/`; outliers such as high prices or heavy products are genuine, so they are kept).
**Cleaning:** parsed all timestamps; removed 8 logically invalid orders (delivered without a date, or delivered before purchase),
3 `not_defined` zero-value payments, 1,129 duplicate reviews (kept the latest per order so order-level joins don't fan out);
translated categories to English and fixed misspelt columns; imputed missing product attributes (610 products without a category → "Unknown";
missing dimensions → median); collapsed 1M geolocation rows to one centroid per zip prefix (also drops out-of-Brazil coordinates);
enforced referential integrity before load.
**Features:** total order value, delivery days, delivery delay vs estimate, late flag, customer order count / spending / AOV / repeat flag
(using `customer_unique_id`, since `customer_id` is per order), seller revenue / order count / average review.
**Revenue definition:** item price, excluding freight; cancelled and unavailable orders excluded from sales metrics.

## Statistical results (alpha = 0.05)
| Test | Hypotheses | Result | Insight |
|---|---|---|---|
| Welch t-test: delayed vs on-time review score | H0: delayed mean ≥ on-time mean; H1: delayed < on-time | 2.56 vs 4.30, p < 0.001, d = -1.45 (Mann-Whitney agrees) | Delays strongly hurt satisfaction |
| One-way ANOVA: order value across 43 categories | H0: all category means equal; H1: at least one differs | F = 116, p < 0.001, η² = 0.05 (Kruskal-Wallis and log-ANOVA agree) | Significant, but category explains only about 5% of spend variance |
| Chi-square: payment method × order status | H0: independent; H1: associated | χ² = 393, p < 0.001, Cramér's V = 0.04 | Significant but weak; driven by higher cancellations on vouchers (4% vs about 0.5%) |

Assumption checks are in `src/stats_tests.py`: Levene's test showed unequal variances (so Welch's t-test was used), Shapiro-Wilk showed review scores are not normal (ordinal 1-5; with n of about 95k the t-test is still robust, and a Mann-Whitney test confirms it), order values are right-skewed
(so non-parametric and log-scale confirmations were added), and all chi-square expected counts are at least 5 after grouping rare statuses.
With ~100k rows, p-values are always tiny, so effect sizes are reported alongside them.

## Key findings
See `docs/business_insights.md` (also shown in the dashboard's *Insights* tab). Headlines: late delivery is the main satisfaction driver;
63% of revenue comes from SP/RJ/MG while the north-east has the worst delivery times; revenue plateaued after Nov 2017; only 3% of customers
repeat-purchase; the top 10% of sellers earn about two thirds of revenue.

## Notes and limitations
- Observational data: associations, not causal effects.
- Olist data covers 2016-2018; Sep-Dec 2016 and Sep-Oct 2018 are sparse, so trend charts use Jan 2017 - Aug 2018.
- Never commit `.env`, the raw CSVs or the database file (see `.gitignore`).
