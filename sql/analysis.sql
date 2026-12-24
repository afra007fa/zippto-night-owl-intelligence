-- ============================================================
-- ZIPTTO NIGHT OWL INTELLIGENCE
-- Challenge Questions Q1-Q12
-- SQL Engine: DuckDB 2.x
-- Run from the project root directory.
-- ============================================================


-- Q1. Total delivered orders after cleaning (all 16 weeks)

SELECT
    COUNT(*) AS delivered_orders
FROM read_csv_auto('data/processed/cleaned_delivered_orders.csv');


-- Q2. Net GMV by city since launch, ranked highest to lowest

SELECT
    city,
    ROUND(gross_gmv, 2) AS gross_gmv,
    ROUND(refund_gmv, 2) AS refund_gmv,
    ROUND(net_gmv, 2) AS net_gmv
FROM read_csv_auto('data/processed/net_gmv_by_city.csv')
ORDER BY net_gmv DESC;


-- Q3. Night order share since launch (%)
-- Night is defined as 00:00-03:59 IST.

SELECT
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE daypart = 'Night')
        / NULLIF(COUNT(*), 0),
        2
    ) AS night_order_share_pct
FROM read_csv_auto('data/processed/cleaned_delivered_orders.csv')
WHERE since_launch = TRUE;


-- Q4. Average order value: Night vs Day since launch

SELECT
    daypart,
    orders,
    ROUND(gross_gmv, 2) AS gross_gmv,
    ROUND(aov, 2) AS aov
FROM read_csv_auto('data/processed/aov_by_daypart.csv')
ORDER BY CASE WHEN daypart = 'Night' THEN 1 ELSE 2 END;


-- Q5. On-time delivery percentage: Night vs Day since launch

SELECT
    daypart,
    total_orders,
    valid_orders,
    missing_orders,
    on_time_orders,
    ROUND(on_time_pct, 2) AS on_time_pct
FROM read_csv_auto('data/processed/on_time_by_daypart.csv')
ORDER BY CASE WHEN daypart = 'Night' THEN 1 ELSE 2 END;


-- Q6. Contribution margin: Night vs Day since launch
-- Night contribution includes the full fixed store-night cost,
-- including store-nights with zero orders.

SELECT
    daypart,
    orders,
    ROUND(gross_gmv, 2) AS gross_gmv,
    ROUND(discounts, 2) AS discounts,
    ROUND(delivery_fees, 2) AS delivery_fees,
    ROUND(refund_gmv, 2) AS refund_gmv,
    ROUND(rider_cost, 2) AS rider_cost,
    ROUND(packaging_cost, 2) AS packaging_cost,
    ROUND(fixed_store_cost, 2) AS fixed_store_cost,
    ROUND(contribution_margin, 2) AS contribution_margin,
    ROUND(cm_per_order, 2) AS cm_per_order
FROM read_csv_auto('data/processed/contribution_margin_by_daypart.csv')
ORDER BY CASE WHEN daypart = 'Night' THEN 1 ELSE 2 END;


-- Q7. City with the most negative contribution margin per night order

SELECT
    city,
    orders,
    ROUND(contribution_margin, 2) AS contribution_margin,
    ROUND(cm_per_night_order, 2) AS cm_per_night_order
FROM read_csv_auto('data/processed/night_cm_by_city.csv')
ORDER BY cm_per_night_order ASC
LIMIT 1;


-- Q8. Night repeat rate since launch (%)
-- Repeat customers are customers with at least two night orders.

WITH customer_night_orders AS (
    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM read_csv_auto('data/processed/cleaned_delivered_orders.csv')
    WHERE since_launch = TRUE
      AND daypart = 'Night'
    GROUP BY customer_id
)

SELECT
    COUNT(*) AS customers_with_night_orders,
    COUNT(*) FILTER (WHERE night_orders >= 2) AS repeat_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE night_orders >= 2)
        / NULLIF(COUNT(*), 0),
        2
    ) AS night_repeat_rate_pct
FROM customer_night_orders;


-- Q9. Refund rate: Night vs Day since launch (% of gross GMV)

SELECT
    daypart,
    ROUND(gross_gmv, 2) AS gross_gmv,
    ROUND(refunded_gmv, 2) AS refunded_gmv,
    ROUND(refund_rate_pct, 2) AS refund_rate_pct
FROM read_csv_auto('data/processed/refund_rate_by_daypart.csv')
ORDER BY CASE WHEN daypart = 'Night' THEN 1 ELSE 2 END;


-- Q10. Number of duplicate order rows removed during cleaning
-- Counts excess rows sharing an order_id in the raw orders dataset.

SELECT
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed
FROM read_csv_auto('data/raw/orders.csv');


-- Q11. Number of raw rows with UTC timestamps
-- Read all columns as text to preserve the original timestamp suffix.
-- This avoids DuckDB automatically converting timestamps.

SELECT
    COUNT(*) AS utc_timestamp_rows
FROM read_csv('data/raw/orders.csv', all_varchar = TRUE)
WHERE regexp_matches(created_at, '(Z|[+]00:00)$');


-- Q12. Night orders per assigned user: Free Delivery vs Control
-- Also calculates the percentage lift of the treatment group
-- compared with the control group.

WITH group_metrics AS (
    SELECT
        experiment_group,
        SUM(assigned_users) AS assigned_users,
        SUM(total_night_orders) AS total_night_orders,
        SUM(total_night_orders) * 1.0
            / NULLIF(SUM(assigned_users), 0)
            AS night_orders_per_assigned_user
    FROM read_csv_auto('data/processed/experiment_group_results.csv')
    GROUP BY experiment_group
),

comparison AS (
    SELECT
        MAX(
            CASE
                WHEN experiment_group = 'control'
                THEN night_orders_per_assigned_user
            END
        ) AS control_rate,

        MAX(
            CASE
                WHEN experiment_group = 'free_delivery'
                THEN night_orders_per_assigned_user
            END
        ) AS treatment_rate
    FROM group_metrics
)

SELECT
    g.experiment_group,
    g.assigned_users,
    g.total_night_orders,
    ROUND(g.night_orders_per_assigned_user, 4)
        AS night_orders_per_assigned_user,

    ROUND(
        100.0 * (c.treatment_rate - c.control_rate)
        / NULLIF(c.control_rate, 0),
        2
    ) AS treatment_lift_pct

FROM group_metrics g
CROSS JOIN comparison c
ORDER BY
    CASE
        WHEN g.experiment_group = 'control' THEN 1
        WHEN g.experiment_group = 'free_delivery' THEN 2
        ELSE 3
    END;