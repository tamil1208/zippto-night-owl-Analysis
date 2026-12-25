-- ============================================================================
-- Zippto Night Owl - Official SQL Queries for the 12 Business Questions (M3)
-- Database: outputs/zippto.db (SQLite)
-- Definitions:
--   Night        = orders placed 00:00 to 03:59:59 IST (is_night = 1)
--   Day          = everything else, 04:00 to 23:59:59 IST (is_night = 0)
--   Since launch = orders on or after 2026-09-28 00:00:00 IST (since_launch = 1)
--   Cleaned data = delivered orders only, deduplicated by order_id,
--                  test orders removed, city spellings standardized, IST timestamps.
-- ============================================================================

-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
SELECT COUNT(*) AS delivered_orders_all_16_weeks
FROM clean_orders;

-- Q2: What is the net GMV (GMV minus refunds) by city since launch? Rank the cities.
SELECT
    city,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(SUM(gmv - refund_amount), 2) AS net_gmv,
    RANK() OVER (ORDER BY SUM(gmv - refund_amount) DESC) AS city_rank
FROM clean_orders
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv DESC;

-- Q3: What share of orders since launch are night orders (%)?
SELECT
    SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(CASE WHEN is_night = 1 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_order_share_pct
FROM clean_orders
WHERE since_launch = 1;

-- Q4: What is the average order value (GMV) of night orders and of day orders since launch?
SELECT
    period,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(AVG(gmv), 4) AS aov_gmv
FROM clean_orders
WHERE since_launch = 1
GROUP BY period
ORDER BY period;

-- Q5: What is the on-time % (delivered within promised minutes) for night and day orders since launch?
SELECT
    period,
    COUNT(*) AS orders,
    SUM(on_time) AS on_time_orders,
    ROUND(100.0 * AVG(on_time), 4) AS on_time_pct
FROM clean_orders
WHERE since_launch = 1
GROUP BY period
ORDER BY period;

-- Q6: Contribution margin per order for night and day orders since launch
-- (Net revenue after discounts minus rider cost, packaging cost, and night store cost
--  including all store-nights with zero orders).
WITH date_bounds AS (
    SELECT '2026-09-28' AS start_date, MAX(order_date) AS end_date
    FROM clean_orders
    WHERE since_launch = 1
),
calendar AS (
    SELECT start_date AS night_date, end_date FROM date_bounds
    UNION ALL
    SELECT DATE(night_date, '+1 day'), end_date
    FROM calendar
    WHERE night_date < end_date
),
store_nights AS (
    SELECT
        s.store_id,
        s.city,
        c.night_date,
        2300.0 AS night_store_cost
    FROM stores s
    CROSS JOIN calendar c
    WHERE s.night_enabled = 1
),
total_night_store_cost AS (
    SELECT
        COUNT(*) AS total_store_nights,
        SUM(night_store_cost) AS total_fixed_night_cost
    FROM store_nights
),
period_agg AS (
    SELECT
        period,
        COUNT(*) AS orders,
        SUM(0.22 * (gmv - discount) + delivery_fee) AS net_revenue,
        SUM(rider_cost_per_order) AS rider_cost,
        SUM(7.0) AS packaging_cost
    FROM clean_orders
    WHERE since_launch = 1
    GROUP BY period
)
SELECT
    p.period,
    p.orders,
    ROUND(p.net_revenue, 2) AS net_revenue,
    ROUND(p.rider_cost, 2) AS rider_cost,
    ROUND(p.packaging_cost, 2) AS packaging_cost,
    ROUND(CASE WHEN p.period = 'Night' THEN t.total_fixed_night_cost ELSE 0.0 END, 2) AS night_store_cost,
    ROUND(
        p.net_revenue - p.rider_cost - p.packaging_cost
        - CASE WHEN p.period = 'Night' THEN t.total_fixed_night_cost ELSE 0.0 END,
        2
    ) AS total_contribution_margin,
    ROUND(
        (p.net_revenue - p.rider_cost - p.packaging_cost
         - CASE WHEN p.period = 'Night' THEN t.total_fixed_night_cost ELSE 0.0 END) / p.orders,
        4
    ) AS cm_per_order
FROM period_agg p
CROSS JOIN total_night_store_cost t
ORDER BY p.period;

-- Q7: Which city has the most negative contribution margin per night order?
WITH date_bounds AS (
    SELECT '2026-09-28' AS start_date, MAX(order_date) AS end_date
    FROM clean_orders
    WHERE since_launch = 1
),
calendar AS (
    SELECT start_date AS night_date, end_date FROM date_bounds
    UNION ALL
    SELECT DATE(night_date, '+1 day'), end_date
    FROM calendar
    WHERE night_date < end_date
),
city_store_cost AS (
    SELECT
        s.city,
        COUNT(*) AS store_nights,
        COUNT(*) * 2300.0 AS night_store_cost
    FROM stores s
    CROSS JOIN calendar c
    WHERE s.night_enabled = 1
    GROUP BY s.city
),
city_night_orders AS (
    SELECT
        city,
        COUNT(*) AS orders,
        SUM(0.22 * (gmv - discount) + delivery_fee) AS net_revenue,
        SUM(rider_cost_per_order) AS rider_cost,
        SUM(7.0) AS packaging_cost
    FROM clean_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY city
)
SELECT
    o.city,
    o.orders,
    c.store_nights,
    ROUND(o.net_revenue - o.rider_cost - o.packaging_cost - c.night_store_cost, 2) AS total_cm,
    ROUND((o.net_revenue - o.rider_cost - o.packaging_cost - c.night_store_cost) / o.orders, 4) AS cm_per_night_order
FROM city_night_orders o
JOIN city_store_cost c ON o.city = c.city
ORDER BY cm_per_night_order ASC;

-- Q8: Night repeat rate: of customers with >=1 night order since launch, what % placed 2 or more?
WITH night_customers AS (
    SELECT
        customer_id,
        COUNT(*) AS night_order_count
    FROM clean_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) AS repeat_night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_order_count >= 2 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_repeat_rate_pct
FROM night_customers;

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
SELECT
    period,
    ROUND(SUM(gmv), 2) AS total_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_rate_pct
FROM clean_orders
WHERE since_launch = 1
GROUP BY period
ORDER BY period;

-- Q10: How many duplicate order rows did you remove?
SELECT
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS total_duplicate_order_id_rows,
    (SELECT COUNT(*) FROM (
        SELECT order_id FROM raw_orders WHERE is_test = 0
    )) - (SELECT COUNT(DISTINCT order_id) FROM raw_orders WHERE is_test = 0) AS non_test_duplicate_order_id_rows
FROM raw_orders;

-- Q11: How many raw rows have timestamps stamped in UTC?
SELECT
    COUNT(*) AS raw_utc_rows,
    SUM(CASE WHEN created_at LIKE '%Z' THEN 1 ELSE 0 END) AS ends_with_z_rows
FROM raw_orders
WHERE source_system = 'legacy_pos';

-- Q12: Experiment: night orders per assigned user in free_delivery and control since launch, and % lift.
WITH assigned_users AS (
    SELECT
        experiment_group,
        COUNT(*) AS assigned_count
    FROM experiment_assignment
    GROUP BY experiment_group
),
night_ord_by_group AS (
    SELECT
        experiment_group,
        COUNT(*) AS night_orders
    FROM clean_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY experiment_group
),
rates AS (
    SELECT
        a.experiment_group,
        a.assigned_count,
        COALESCE(n.night_orders, 0) AS night_orders,
        1.0 * COALESCE(n.night_orders, 0) / a.assigned_count AS night_orders_per_user
    FROM assigned_users a
    LEFT JOIN night_ord_by_group n ON a.experiment_group = n.experiment_group
)
SELECT
    experiment_group,
    assigned_count,
    night_orders,
    ROUND(night_orders_per_user, 6) AS night_orders_per_user,
    ROUND(100.0 * (
        (SELECT night_orders_per_user FROM rates WHERE experiment_group = 'free_delivery')
        / (SELECT night_orders_per_user FROM rates WHERE experiment_group = 'control') - 1.0
    ), 4) AS pct_lift_free_delivery_vs_control
FROM rates
ORDER BY experiment_group;
