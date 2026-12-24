WITH params AS (
    SELECT 144 AS origin_week, 4 AS min_non_festive_weeks
),
non_fest_counts AS (
    SELECT
        w.sku_id,
        COUNT(DISTINCT w.week_no) AS non_festive_weeks,
        AVG(w.weekly_units) AS avg_non_festive_units,
        MAX(w.week_no) AS last_week_no
    FROM weekly_demand w
    CROSS JOIN params p
    WHERE w.week_no <= p.origin_week
      AND w.week_no >= p.origin_week - 11
      AND w.is_festive_week = 0
      AND w.weekly_units IS NOT NULL
    GROUP BY w.sku_id
),
latest_price AS (
    SELECT
        w.sku_id,
        w.price_inr
    FROM weekly_demand w
    CROSS JOIN params p
    JOIN (
        SELECT sku_id, MAX(week_no) AS max_w
        FROM weekly_demand
        WHERE week_no <= 144
        GROUP BY sku_id
    ) lw
      ON w.sku_id = lw.sku_id AND w.week_no = lw.max_w
)
SELECT
    m.sku_id,
    m.sku_name,
    m.category,
    m.launch_date,
    COALESCE(nfc.non_festive_weeks, 0) AS non_festive_weeks,
    ROUND(COALESCE(nfc.avg_non_festive_units, 0), 2) AS avg_non_festive_units,
    COALESCE(lp.price_inr, 0) AS price_inr,
    'Excluded from 4w forecast (<4 non-festive weeks)' AS status
FROM sku_master m
LEFT JOIN non_fest_counts nfc ON m.sku_id = nfc.sku_id
LEFT JOIN latest_price lp ON m.sku_id = lp.sku_id
CROSS JOIN params p
WHERE COALESCE(nfc.non_festive_weeks, 0) < p.min_non_festive_weeks
ORDER BY m.sku_id;
