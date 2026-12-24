SELECT
    s.sku_id,
    c.week_no,
    MIN(c.week_start) AS week_start,
    MAX(c.is_festive_week) AS is_festive_week,
    MAX(c.festival_label) AS festival_label,
    7.0 * AVG(s.units_sold) AS weekly_units,
    CAST(ROUND(AVG(s.price_inr)) AS INTEGER) AS price_inr
FROM clean_daily_sales s
JOIN calendar c
  ON s.sale_date = c.date
GROUP BY
    s.sku_id,
    c.week_no
ORDER BY
    s.sku_id,
    c.week_no;
