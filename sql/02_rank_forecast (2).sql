WITH sku_4w AS (
    SELECT
        f.sku_id,
        COALESCE(m.sku_name, f.sku_id) AS sku_name,
        COALESCE(m.category, 'Unknown') AS category,
        COUNT(*) AS weeks_forecasted,
        SUM(f.forecast_units) AS units_4w,
        SUM(f.value_inr) AS value_inr_4w
    FROM forecast_next4w f
    LEFT JOIN sku_master m ON f.sku_id = m.sku_id
    GROUP BY f.sku_id, COALESCE(m.sku_name, f.sku_id), COALESCE(m.category, 'Unknown')
),
cat_ranked AS (
    SELECT
        category, sku_id, sku_name, weeks_forecasted, units_4w, value_inr_4w,
        SUM(value_inr_4w) OVER (PARTITION BY category) AS category_value_inr_4w,
        RANK() OVER (PARTITION BY category ORDER BY value_inr_4w DESC, sku_id ASC) AS rank_in_category
    FROM sku_4w
)
SELECT
    category, rank_in_category, sku_id, sku_name, weeks_forecasted,
    ROUND(units_4w, 2) AS units_4w,
    ROUND(value_inr_4w, 2) AS value_inr_4w,
    ROUND(category_value_inr_4w, 2) AS category_value_inr_4w,
    ROUND(100.0 * value_inr_4w / NULLIF(category_value_inr_4w, 0), 2) AS share_pct
FROM cat_ranked
WHERE rank_in_category <= 3
ORDER BY category, rank_in_category, sku_id;
