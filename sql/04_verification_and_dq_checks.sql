-- ============================================================================
-- Project 19: Food Delivery Analysis
-- Script: 04_verification_and_dq_checks.sql
-- Purpose: Reconcile counts, verify 5 benchmark restaurants, and log DQ checks
--          into DQ_AUDIT_LOG.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. Verify Average Delivery Time & Rating for 5 Benchmark Restaurants
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_5_RESTAURANT_VERIFICATION AS
SELECT
    r.restaurant_id,
    r.restaurant_name,
    r.city,
    COUNT(f.order_id)                                                     AS total_orders,
    COUNT(f.restaurant_rating)                                            AS rated_orders,
    ROUND(SUM(f.delivery_time_min) / COUNT(f.order_id), 2)                AS manual_avg_delivery_time,
    ROUND(AVG(f.delivery_time_min), 2)                                    AS sql_avg_delivery_time,
    ROUND(SUM(f.restaurant_rating) / NULLIF(COUNT(f.restaurant_rating), 0), 2)
                                                                          AS manual_avg_rating,
    ROUND(AVG(f.restaurant_rating), 2)                                    AS sql_avg_rating,
    ROUND((1 - SUM(f.is_delayed_sla) / COUNT(f.order_id)) * 100, 2)       AS on_time_rate_pct
FROM FACT_ORDERS f
JOIN DIM_RESTAURANT r
  ON f.restaurant_key = r.restaurant_key
WHERE r.restaurant_id IN ('REST_001', 'REST_002', 'REST_003', 'REST_004', 'REST_005')
GROUP BY r.restaurant_id, r.restaurant_name, r.city;

SELECT * FROM VW_5_RESTAURANT_VERIFICATION ORDER BY restaurant_id;

-- ----------------------------------------------------------------------------
-- 2. Reconcile Staging vs. Fact Table Row Counts & Edge Cases
-- ----------------------------------------------------------------------------
SELECT
    (SELECT COUNT(*) FROM STG_FOOD_DELIVERY_CLEAN) AS staging_rows,
    (SELECT COUNT(*) FROM FACT_ORDERS)             AS fact_rows,
    (SELECT COUNT(DISTINCT order_id) FROM FACT_ORDERS) AS unique_fact_orders
FROM DUAL;

-- Check for zero duplicate order_ids in FACT_ORDERS
SELECT order_id, COUNT(*) AS cnt
FROM FACT_ORDERS
GROUP BY order_id
HAVING COUNT(*) > 1;

-- Check missing ratings (must be NULL, never 0)
SELECT
    SUM(CASE WHEN restaurant_rating IS NULL THEN 1 ELSE 0 END) AS null_restaurant_ratings,
    SUM(CASE WHEN restaurant_rating = 0 THEN 1 ELSE 0 END)     AS zero_restaurant_ratings,
    SUM(CASE WHEN delivery_rating IS NULL THEN 1 ELSE 0 END)   AS null_delivery_ratings
FROM FACT_ORDERS;

-- Check extreme delivery time outliers (> 120 min)
SELECT
    delay_category,
    COUNT(*)                           AS order_count,
    ROUND(MIN(delivery_time_min), 2)   AS min_min,
    ROUND(MAX(delivery_time_min), 2)   AS max_min,
    ROUND(AVG(delivery_time_min), 2)   AS avg_min
FROM FACT_ORDERS
GROUP BY delay_category
ORDER BY avg_min;

-- ----------------------------------------------------------------------------
-- 3. Populate DQ_AUDIT_LOG Automatically
-- ----------------------------------------------------------------------------
INSERT INTO DQ_AUDIT_LOG (check_name, issue_count, status, notes)
SELECT
    'Staging-to-Fact Row Count Reconciliation',
    ABS((SELECT COUNT(*) FROM STG_FOOD_DELIVERY_CLEAN) - (SELECT COUNT(*) FROM FACT_ORDERS)),
    CASE
        WHEN (SELECT COUNT(*) FROM STG_FOOD_DELIVERY_CLEAN) = (SELECT COUNT(*) FROM FACT_ORDERS) THEN 'PASS'
        ELSE 'FAIL'
    END,
    'Verifies 100% of cleaned staging rows loaded into FACT_ORDERS'
FROM DUAL;

INSERT INTO DQ_AUDIT_LOG (check_name, issue_count, status, notes)
SELECT
    'Duplicate Order ID Check in FACT_ORDERS',
    COUNT(*),
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END,
    'Ensures primary key / deduplication integrity'
FROM (
    SELECT order_id FROM FACT_ORDERS GROUP BY order_id HAVING COUNT(*) > 1
);

INSERT INTO DQ_AUDIT_LOG (check_name, issue_count, status, notes)
SELECT
    'Zero-Imputed Rating Check',
    COUNT(*),
    CASE WHEN COUNT(*) = 0 THEN 'PASS' ELSE 'FAIL' END,
    'Ensures missing ratings remain NULL rather than 0'
FROM FACT_ORDERS
WHERE restaurant_rating = 0 OR delivery_rating = 0;

INSERT INTO DQ_AUDIT_LOG (check_name, issue_count, status, notes)
SELECT
    'Extreme Delivery Time Outliers (> 120 min)',
    COUNT(*),
    'INFO',
    'Flagged via is_extreme_delay = 1 for delay-cause analysis'
FROM FACT_ORDERS
WHERE is_extreme_delay = 1;

COMMIT;

SELECT * FROM DQ_AUDIT_LOG ORDER BY audit_id;
