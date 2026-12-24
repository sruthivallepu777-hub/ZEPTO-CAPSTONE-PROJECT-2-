# AI Usage Log (E4)

| Task / Deliverable | Tool / Environment | Purpose / Scope | Verification & Human Edits |
| :--- | :--- | :--- | :--- |
| A1–A3 (`clean_data.py`, data-quality log) | Google Colab + AI assistant | Drafted deduplication, `sku_id` normalization, INR parsing, and spike quarantine checks | Ran `clean_data.py` on `data/raw_daily_sales.csv` (30,374 -> 30,324 rows; 254 blank `units_sold`); verified `outputs/quarantine_spikes.csv` |
| B1–B2 (`forecast.py`, `02_rank_forecast.sql`) | Google Colab + AI assistant | Drafted origin-144 baseline, festive multiplier logic, and top-3 category ranking SQL | Verified 120 forecast rows (30 SKUs, weeks 145–148), cold-start exclusion (`SKU031`–`SKU033`), and `outputs/top3_by_category_4w.csv` |
| C1–C3 (`backtest.py`, MAPE & 1.96s band) | Google Colab + AI assistant | Drafted rolling-origin backtest (origins 94, 113, 134) and relative-error band calculation | Verified 360 rows, MAPE (8.81% vs. 16.22%), `mu = 0.0192`, `s = 0.1115`, 96.67% coverage, and `lower_units`/`upper_units` |
| D1–D3 (`ai/prompt_library.md`, `ai/draft_audit.md`) | Google Colab + AI assistant | Structured prompt templates and audited raw-table SQL defects | Re-ran SQLite proof checks against `raw_daily_sales`, `calendar`, `sku_master`, and `weekly_demand` |
| E1–E2 (`docs/decision_memo.md`, model card) | Google Colab + AI assistant | Drafted replenishment memo and model card summary | Cross-checked INR totals, cold-start caveat, and drift triggers against generated CSVs |
| Packaging & repo layout | Google Colab + AI assistant | Rebuilt missing session files, synced `README.md`, and staged GitHub upload | Checked file paths and removed duplicate/malformed entries before pushing |
