## Run order & repository layout

1. `python generate_data.py` (or notebook cell `[1]`): generates raw synthetic inputs in `data/`.
2. `python clean_data.py`: writes `data/clean_daily_sales.csv` and `outputs/quarantine_spikes.csv`.
3. `python run_sql.py sql/01_weekly_demand.sql data/weekly_demand.csv`: builds weekly demand.
4. `python forecast.py`: creates `forecast` module and origin-144 forecast outputs.
5. `python run_sql.py sql/02_rank_forecast.sql outputs/top3_by_category_4w.csv`: ranks top 3 SKUs per category.
6. `python backtest.py`: produces `outputs/backtest.csv` (360 rows) and C2/C3 accuracy bounds.
7. `python run_sql.py sql/03_cold_start.sql outputs/cold_start_skus.csv` and E3 script: writes `outputs/forecast_cold_start.csv` (12 rows).

| Path | Role |
| :--- | :--- |
| `README.md` | A3 log, B3 table, C2/C3 summaries, Model card, run order |
| `AI_LOG.md` | E4 AI usage log and analysis limits |
| `clean_data.py` | Part A cleaning pipeline |
| `run_sql.py` | SQLite runner for `sql/*.sql` |
| `forecast.py` | Part B forecasting module |
| `backtest.py` | Part C rolling-origin backtest |
| `sql/01_weekly_demand.sql` | Weekly demand aggregation |
| `sql/02_rank_forecast.sql` | Category top-3 SKU ranking |
| `sql/03_cold_start.sql` | Cold-start SKU eligibility check |
| `outputs/forecast_next4w.csv` | 120-row 4-week forecast with `lower_units` and `upper_units` |
| `outputs/backtest.csv` | 360-row backtest across origins 94, 113, 134 |
| `outputs/forecast_cold_start.csv` | 12-row cold-start forecast (`SKU031–SKU033`) |
| `outputs/top3_by_category_4w.csv` | Top 3 SKUs per category by 4-week INR |
| `ai/prompt_library.md` | D1 prompt and D3 reusable library entry |
| `ai/draft_audit.md` | D2 draft SQL audit and before/after table |
| `docs/decision_memo.md` | E1 category lead decision memo |

## A3. Data-quality log

| A1 Rule | Rows affected | Check proving the fix |
| :--- | :--- | :--- |
| Rule 1: Drop exact duplicate rows | 50 rows removed (30,374 -> 30,324) | `after_rule_1_dedup`: rows=30324, distinct_sku_id=33 |
| Rule 2: Trim spaces and uppercase `sku_id` | Case/whitespace variants normalized across 30,324 rows (33 distinct SKUs) | `after_rule_2_sku_id`: rows=30324, distinct_sku_id=33 |
| Rule 3: Parse `selling_price` text to integer `price_inr` | 30,324 rows converted to integer `price_inr` | `after_rule_3_price_inr`: rows=30324, distinct_sku_id=33 |
| Rule 4: Set `units_sold > 1000` to blank (`pd.NA`) | 12 spike rows blanked | `after_rule_4_cap_spikes`: rows=30324, distinct_sku_id=33 |
| Rule 5: Keep other blank `units_sold` as blank | 242 pre-existing blanks retained; 254 total blank `units_sold` | `after_rule_5_keep_blanks`: blank_units_sold=254 |

- **Do I need `units_sold`?** Yes; it feeds R1 (`7 * AVG(units_sold)`) in `sql/01_weekly_demand.sql` to produce `data/weekly_demand.csv` (4,332 rows; SKU031–SKU033 have 4 weeks each).
- **What does a blank mean?** Unrecorded daily sales or entry errors (`units_sold > 1000`) removed by Rule 4.
- **Would filling it invent information?** Yes; filling with `0` or estimates would manufacture demand and distort INR baselines.

## C2. Accuracy tables (MAPE)

### Overall
| scope              |   mape_model_pct |   mape_no_uplift_pct |   delta_pct |
|:-------------------|-----------------:|---------------------:|------------:|
| Overall (360 rows) |             8.81 |                16.22 |       -7.41 |

Overall MAPE summarizes error across all 360 backtest rows (3 origins x 4 weeks x 30 SKUs) to show whether festive multipliers improve net accuracy over the baseline.

### Festive vs non-festive
| week_type   |   rows |   mape_model_pct |   mape_no_uplift_pct |   delta_pct |
|:------------|-------:|-----------------:|---------------------:|------------:|
| Festive     |    150 |            10.39 |                28.17 |      -17.78 |
| Non-festive |    210 |             7.69 |                 7.69 |        0    |

Festive versus non-festive MAPE confirms whether the uplift terms specifically reduce error during holiday weeks without hurting normal-week accuracy.

### By category
| category      |   rows |   mape_model_pct |   mape_no_uplift_pct |   delta_pct |
|:--------------|-------:|-----------------:|---------------------:|------------:|
| Beverages     |     60 |             7.93 |                11.05 |       -3.13 |
| Diyas & Decor |     60 |            10.07 |                20.11 |      -10.04 |
| Dry Fruits    |     60 |            10.1  |                18.59 |       -8.5  |
| Snacks        |     60 |             8.7  |                16.27 |       -7.57 |
| Staples       |     60 |             8.17 |                 9.21 |       -1.04 |
| Sweets        |     60 |             7.92 |                22.1  |      -14.18 |

Category-level MAPE highlights which product lines gain the most from festival multipliers and where residual variance remains highest.

## C3. Accuracy band

- **Mean relative error (mu):** 0.0192
- **Std dev of relative error (s):** 0.1115
- **Share within mu +/- 1s:** 66.94% (empirical rule: 68%)
- **Share within mu +/- 2s:** 96.94% (empirical rule: 95%)
- **Backtest actuals inside 1.96s band:** 96.67%
- **Band factors:** [0.8007, 1.2377] x forecast_units

The band is reasonably calibrated and usable for safety-stock bounds, though tail coverage should be monitored on festive spikes.

## Model card

- **Target & horizon:** Weekly demand (`forecast_units` and `value_inr` with 1.96s bounds) for 30 qualifying SKUs across weeks 145–148 (2025-10-06 to 2025-11-02; excluding cold-start SKUs SKU031–SKU033).
- **Data & period:** Synthetic daily sales (`data/raw_daily_sales.csv`, 30,374 rows, 2023-01-02 to 2025-10-05) cleaned to `data/clean_daily_sales.csv` (30,324 rows, 254 blank `units_sold`) and aggregated to `data/weekly_demand.csv` (4,332 rows) with `data/sku_master.csv` and `data/calendar.csv`.
- **Method:**
  1. Aggregate daily sales to weekly demand using `7.0 * AVG(units_sold)` (R1).
  2. Compute each SKU's non-festive baseline over up to 12 prior weeks ending at `origin`, requiring >= 4 non-festive weeks (R2).
  3. Compute SKU-level festive ratios against prior 12-week non-festive means (R3).
  4. Pool ratios into category-festival multipliers (R4).
  5. Multiply baseline by multiplier (1.0 on non-festive weeks) using only data `<= origin` (R5).
- **Accuracy bounds (C2 & C3):** Backtest MAPE (360 rows across origins 94, 113, 134) is 8.81% overall vs. 16.22% no-uplift (festive: 10.39% vs. 28.17%; non-festive: 7.69% vs. 7.69%; category model MAPE: 7.92%–10.10%). Relative error has `mu = 0.0192`, `s = 0.1115`, empirical shares 66.94% (within `mu +/- 1s`, vs. 68%) and 96.94% (within `mu +/- 2s`, vs. 95%), and 96.67% backtest coverage inside the 1.96s band.
- **Drift risks & re-fit triggers:**
  - *Forecast error drift:* Latest 4-week rolling MAPE > 1.5x backtest MAPE (13.22%).
  - *Bias drift:* Rolling 4-week mean relative error `|mu_4w| > 0.10` or outside `[mu - s, mu + s]`.
  - *Calendar/pricing shift:* Category price change > 10% or festival week-start shift > 7 days.
- **Limitations:** Data is synthetic (seed 2608); each festival has only 2–3 past occurrences, making multipliers noisy; cold-start SKUs (SKU031–SKU033) lack history and are excluded.

## Pasted script output

### clean_data.py
```text
before_all: rows=30374, distinct_sku_id=33
after_rule_1_dedup: rows=30324, distinct_sku_id=33
after_rule_2_sku_id: rows=30324, distinct_sku_id=33
after_rule_3_price_inr: rows=30324, distinct_sku_id=33
after_rule_4_cap_spikes: rows=30324, distinct_sku_id=33
after_rule_5_keep_blanks: rows=30324, distinct_sku_id=33
blank_units_sold=254
Wrote data/clean_daily_sales.csv
```

### forecast.py
```text
B1 wrote outputs/forecast_145_148.csv: rows=120, skus=30, weeks=[145, 146, 147, 148]
```

### backtest.py
```text
Saved outputs/backtest.csv: rows=360, origins=[94, 113, 134]
 origin  rows  missing_actuals  mape_uplift  mape_no_uplift
     94   120                0     9.703954       25.551489
    113   120                0     8.606404       12.136311
    134   120                0     8.130121       10.980408
```

### Accuracy band check
```text
mu=0.0192, s=0.1115
within [mu-1s, mu+1s]: 66.94% (empirical rule: 68%)
within [mu-2s, mu+2s]: 96.94% (empirical rule: 95%)
backtest actuals inside 1.96s band: 96.67%
Updated outputs/forecast_next4w.csv with lower_units and upper_units
```
