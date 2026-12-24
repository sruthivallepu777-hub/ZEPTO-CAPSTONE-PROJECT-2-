# Prompt Library

## D1. Part B Multiplier Step (R2 Baseline, R3 Ratios, R4 Multipliers)

### Task
Write a SQLite-compatible SQL query (using CTEs) that computes:
1. ***R2 (Baseline):*** Non-festive weekly baseline demand per SKU over the prior 12-week window ending at `origin` (`week_no BETWEEN origin - 11 AND origin`, `is_festive_week = 0`), requiring at least 4 qualifying non-festive weeks.
2. ***R3 (Festive Ratios):*** For each festive week `w <= origin` (`is_festive_week = 1` and non-empty `festival_label`), each SKU's `weekly_units` divided by the mean of that SKU's prior non-festive `weekly_units` in `[w - 12, w - 1]`, requiring at least 4 non-festive prior weeks.
3. ***R4 (Multipliers):*** Category-festival uplift multipliers as the mean of R3 ratios grouped by `(category, festival_label)`, plus observation counts (`n_obs`).

### Context
We are forecasting weekly demand for Indian quick-commerce SKUs at a given forecast origin (e.g., `origin = 144`) with zero post-origin leakage.
Tables and columns (with types):
- `weekly_demand`: `sku_id` (TEXT), `week_no` (INTEGER), `week_start` (TEXT), `is_festive_week` (INTEGER), `festival_label` (TEXT), `weekly_units` (REAL), `price_inr` (INTEGER)
- `sku_master`: `sku_id` (TEXT), `sku_name` (TEXT), `category` (TEXT), `launch_date` (TEXT)
- `calendar`: `date` (TEXT), `week_start` (TEXT), `week_no` (INTEGER), `is_festive_week` (INTEGER), `festival_label` (TEXT)

### Constraints
- Use only the columns listed.
- List assumptions instead of guessing.
- Do not query `raw_daily_sales` or `clean_daily_sales`.
- Enforce strict origin cutoff: exclude any rows with `week_no > origin` from baselines, ratios, and multipliers.
- Exclude blank/NULL `festival_label` rows and NULL/zero-denominator ratios (`NULLIF(..., 0)` and `1.0 *` / `CAST(... AS REAL)` to avoid integer division).
- Require at least 4 non-festive weeks for both R2 baselines and R3 prior-window denominators; keep cold-start exclusions explicit.
- SQLite notes: avoid correlated `HAVING` subqueries (pre-aggregate in CTEs/joins), filter `festival_label IS NOT NULL AND TRIM(festival_label) != ''`, and pass `origin` via a `params` CTE or bound parameter.

### Format
- Start with a brief **Assumptions** bullet list.
- Provide a single SQLite SQL query using CTEs (`base_hist`, `baseline_sku`, `festive_ratios`, `category_multipliers`).
- Output columns: `category`, `festival_label`, `multiplier`, `n_obs`, ordered by `category`, `festival_label`.

---

## D3. Reusable Library Entry — Category Festival Uplift Query

- **Name:** `category_festival_uplift_sql`
- **Use When:** Requesting an AI-generated SQL query to compute festival-week demand uplift by category from cleaned weekly data without raw-table leakage or baseline contamination.
- **Inputs:** `{origin_week}`, `{target_week}`, `{lookback_weeks}`, `{min_non_festive_weeks}`, `{weekly_table}`, `{sku_master_table}`, `{calendar_table}`
- **Prompt:**
  > Use only the columns listed. List assumptions instead of guessing. Write a SQLite CTE query against `{weekly_table}`, `{sku_master_table}`, and `{calendar_table}` to compute the uplift at `{target_week}` using only history up to `{origin_week}`. Exclude festive weeks (`is_festive_week = 1` or non-empty `festival_label`) from the baseline, take up to `{lookback_weeks}` prior non-festive weeks per SKU requiring at least `{min_non_festive_weeks}` qualifying weeks, compute per-SKU ratios with `NULLIF` and floating-point division, and aggregate by category.
- **Check Before Sending:**
  - Duplicate rows check: confirm `{weekly_table}` is deduplicated (D2 proof: `50` exact duplicate rows in `raw_daily_sales`, `30,374 -> 30,324`).
  - `sku_id` normalization check: confirm `sku_id` is trimmed and uppercased before joining (D2 proof: `33` canonical SKUs, `63` raw-vs-normalized metric difference in D2 cell `[39]`).
  - Spike quarantine check: confirm entry-error spikes are blanked/quarantined before aggregation (D2 proof: `12` spike rows with `units_sold > 1000` in `raw_daily_sales`).
  - Baseline festive-exclusion check: confirm festive weeks are filtered out of the baseline window (D2 proof: weeks `[86, 88, 92, 93]`—Raksha Bandhan, Ganesh Chaturthi, Navratri—sat inside `83..94`).
  - Aggregation & calendar-label check: confirm `7.0 * AVG(units_sold)` / SKU-level ratios are used instead of raw `SUM`, and verify `{target_week}`'s label (D2 proof: week `95` is `Diwali run-up`, while week `96` is `Diwali`).
- **Last Updated:** `2026-12-23`
