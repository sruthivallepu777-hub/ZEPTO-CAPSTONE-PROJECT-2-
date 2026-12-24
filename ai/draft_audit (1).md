# D2. Draft SQL Audit

## Draft Output (on Raw Tables)
| category      |   diwali_week_units |   base_units |   uplift |
|:--------------|--------------------:|-------------:|---------:|
| Beverages     |                3587 |         3351 |     1.07 |
| Diyas & Decor |                2133 |         1328 |     1.61 |
| Dry Fruits    |                1953 |         1284 |     1.52 |
| Snacks        |                5285 |         3897 |     1.36 |
| Staples       |                4272 |         4315 |     0.99 |
| Sweets        |                2450 |         1719 |     1.42 |

## Defects Found & Fixes (5 identified, 5 fixed)
1. **Duplicate raw rows (`raw_daily_sales`):** Exact duplicates inflate sums. *Proof:* `50` duplicate rows in `raw_daily_sales`. *Fix:* Deduplicate in Part A (`clean_data.py`) and read `weekly_demand`.
2. **Unsanitized `sku_id` casing/whitespace:** Raw `sku_id` contains trailing spaces and lowercase variants that can break exact joins. *Proof:* `63` fewer distinct `sku_id` values after `.str.strip().str.upper()`. *Fix:* Normalize `sku_id` before joining.
3. **Entry-error spikes (`units_sold > 1000`):** Unquarantined spikes distort `SUM(units_sold)`. *Proof:* `12` rows with `units_sold > 1000` in `raw_daily_sales`. *Fix:* Blank/quarantine spikes in `clean_data.py` before weekly aggregation.
4. **Festive weeks included in baseline (`83..94`):** Averaging all weeks in `83..94` includes festive weeks instead of excluding them. *Proof:* Festive weeks in `83..94`: `[86, 88, 92, 93]` (['Raksha Bandhan', 'Ganesh Chaturthi', 'Navratri', 'Navratri']). *Fix:* Filter `is_festive_week = 0` and take the last 12 non-festive weeks per SKU.
5. **Raw `SUM` & category-level ratio instead of SKU-level `7 * AVG` ratios (plus week-95 label check):** `SUM` penalizes missing days, and `calendar` shows week 95 (`2024-10-21`) is `Diwali run-up` while week 96 (`2024-10-28`) is `Diwali`. *Proof:* `[{'week_no': 94, 'week_start': '2024-10-14', 'is_festive_week': 0, 'festival_label': None}, {'week_no': 95, 'week_start': '2024-10-21', 'is_festive_week': 1, 'festival_label': 'Diwali run-up'}, {'week_no': 96, 'week_start': '2024-10-28', 'is_festive_week': 1, 'festival_label': 'Diwali'}]`. *Fix:* Use `weekly_demand` (`7.0 * AVG(units_sold)`), compute per-SKU ratios against non-festive baselines (`>= 4` weeks), and average by category.

## Before-and-After Uplift by Category
| category      |   diwali_week_units |   base_units |   uplift |   diwali_week_units_clean |   base_units_clean |   uplift_clean |   uplift_diff |
|:--------------|--------------------:|-------------:|---------:|--------------------------:|-------------------:|---------------:|--------------:|
| Beverages     |                3587 |         3351 |     1.07 |                   3756.33 |               3346 |           1.11 |          0.04 |
| Diyas & Decor |                2133 |         1328 |     1.61 |                   2133    |                920 |           2.32 |          0.71 |
| Dry Fruits    |                1953 |         1284 |     1.52 |                   1953    |               1160 |           1.7  |          0.18 |
| Snacks        |                5285 |         3897 |     1.36 |                   5285    |               3624 |           1.47 |          0.11 |
| Staples       |                4272 |         4315 |     0.99 |                   4272    |               4002 |           1.08 |          0.09 |
| Sweets        |                2450 |         1719 |     1.42 |                   2450    |               1483 |           1.65 |          0.23 |

The corrected uplifts differ from the draft because removing spikes, duplicates, and missing-day `SUM` distortion changes the week-95 numerator, while excluding festive weeks from the baseline and averaging SKU-level ratios shifts the denominator.
