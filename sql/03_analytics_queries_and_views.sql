-- ============================================================================
-- Project 19: Food Delivery Analysis
-- Script: 03_analytics_queries_and_views.sql
-- Purpose: Analytical views and queries for restaurant performance, ratings,
--          Top 10 ranking, delay causes, and Power BI reporting.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- 1. View: Restaurant Performance Summary (Power BI Direct Table/View)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_RESTAURANT_PERFORMANCE AS
SELECT
    r.restaurant_key,
    r.restaurant_id,
    r.restaurant_name,
    r.city,
    r.zone_area,
    r.cuisine_type,
    r.price_tier,
    COUNT(f.order_id)                                                     AS total_orders,
    ROUND(AVG(f.delivery_time_min), 2)                                    AS avg_delivery_time_min,
    ROUND(MEDIAN(f.delivery_time_min), 2)                                 AS median_delivery_time_min,
    ROUND(AVG(CASE WHEN f.is_extreme_delay = 0 THEN f.delivery_time_min END), 2)
                                                                          AS avg_delivery_excl_outliers_min,
    ROUND(AVG(f.prep_time_min), 2)                                        AS avg_prep_time_min,
    ROUND(AVG(f.restaurant_rating), 2)                                    AS avg_restaurant_rating,
    ROUND(AVG(f.delivery_rating), 2)                                      AS avg_delivery_rating,
    COUNT(f.restaurant_rating)                                            AS rated_orders,
    ROUND((COUNT(f.restaurant_rating) / NULLIF(COUNT(f.order_id), 0)) * 100, 2)
                                                                          AS rating_coverage_pct,
    SUM(f.is_delayed_sla)                                                 AS delayed_orders,
    SUM(f.is_extreme_delay)                                               AS extreme_delay_orders,
    ROUND((1 - (SUM(f.is_delayed_sla) / NULLIF(COUNT(f.order_id), 0))) * 100, 2)
                                                                          AS on_time_rate_pct,
    ROUND((SUM(f.is_delayed_sla) / NULLIF(COUNT(f.order_id), 0)) * 100, 2)
                                                                          AS delayed_rate_pct,
    ROUND(SUM(f.order_amount), 2)                                         AS total_revenue,
    ROUND(
        0.50 * (NVL(AVG(f.restaurant_rating), 0) / 5.0 * 100.0)
      + 0.30 * ((1 - (SUM(f.is_delayed_sla) / NULLIF(COUNT(f.order_id), 0))) * 100)
      + 0.20 * GREATEST(0, 100 - AVG(f.delivery_time_min)),
        2
    )                                                                     AS composite_score
FROM FACT_ORDERS f
JOIN DIM_RESTAURANT r
  ON f.restaurant_key = r.restaurant_key
GROUP BY
    r.restaurant_key,
    r.restaurant_id,
    r.restaurant_name,
    r.city,
    r.zone_area,
    r.cuisine_type,
    r.price_tier;

-- ----------------------------------------------------------------------------
-- 2. View: Top 10 Restaurants (Minimum 20 Orders)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_TOP_10_RESTAURANTS AS
SELECT *
FROM (
    SELECT
        DENSE_RANK() OVER (ORDER BY composite_score DESC, avg_restaurant_rating DESC, avg_delivery_time_min ASC) AS performance_rank,
        restaurant_id,
        restaurant_name,
        city,
        cuisine_type,
        price_tier,
        total_orders,
        avg_delivery_time_min,
        avg_restaurant_rating,
        on_time_rate_pct,
        composite_score
    FROM VW_RESTAURANT_PERFORMANCE
    WHERE total_orders >= 20
)
WHERE performance_rank <= 10;

-- ----------------------------------------------------------------------------
-- 3. View: Delay Causes Summary
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_DELAY_CAUSES_SUMMARY AS
SELECT
    f.primary_delay_cause,
    COUNT(f.order_id)                                                     AS delayed_orders,
    ROUND(
        COUNT(f.order_id) * 100.0 / SUM(COUNT(f.order_id)) OVER (),
        2
    )                                                                     AS share_of_delays_pct,
    ROUND(AVG(f.delivery_time_min), 2)                                    AS avg_delivery_time_min,
    ROUND(AVG(f.prep_time_min), 2)                                        AS avg_prep_time_min,
    ROUND(AVG(f.distance_km), 2)                                          AS avg_distance_km,
    ROUND(AVG(f.restaurant_rating), 2)                                    AS avg_restaurant_rating
FROM FACT_ORDERS f
WHERE f.is_delayed_sla = 1
GROUP BY f.primary_delay_cause;

-- ----------------------------------------------------------------------------
-- 4. View: Environmental & Operational Impact (Weather x Traffic x Time Slot)
-- ----------------------------------------------------------------------------
CREATE OR REPLACE VIEW VW_CONDITIONS_IMPACT AS
SELECT
    c.weather_condition,
    c.traffic_density,
    c.time_slot,
    c.is_festival,
    COUNT(f.order_id)                                                     AS total_orders,
    ROUND(AVG(f.delivery_time_min), 2)                                    AS avg_delivery_time_min,
    ROUND(AVG(f.prep_time_min), 2)                                        AS avg_prep_time_min,
    SUM(f.is_delayed_sla)                                                 AS delayed_orders,
    ROUND((SUM(f.is_delayed_sla) / NULLIF(COUNT(f.order_id), 0)) * 100, 2) AS delayed_rate_pct,
    ROUND(AVG(f.delivery_rating), 2)                                      AS avg_delivery_rating
FROM FACT_ORDERS f
JOIN DIM_CONDITIONS c
  ON f.condition_key = c.condition_key
GROUP BY
    c.weather_condition,
    c.traffic_density,
    c.time_slot,
    c.is_festival;

-- ----------------------------------------------------------------------------
-- 5. Standalone Analytical Queries
-- ----------------------------------------------------------------------------

-- Q1: Top 10 Restaurants Report
SELECT * FROM VW_TOP_10_RESTAURANTS ORDER BY performance_rank;

-- Q2: Delay Cause Breakdown
SELECT * FROM VW_DELAY_CAUSES_SUMMARY ORDER BY delayed_orders DESC;

-- Q3: City-Level Delivery & Rating Benchmark
SELECT
    r.city,
    COUNT(f.order_id)                                                     AS total_orders,
    ROUND(AVG(f.delivery_time_min), 2)                                    AS avg_delivery_time_min,
    ROUND(AVG(f.restaurant_rating), 2)                                    AS avg_restaurant_rating,
    ROUND((1 - SUM(f.is_delayed_sla) / COUNT(f.order_id)) * 100, 2)       AS on_time_rate_pct
FROM FACT_ORDERS f
JOIN DIM_RESTAURANT r ON f.restaurant_key = r.restaurant_key
GROUP BY r.city
ORDER BY avg_delivery_time_min ASC;

-- Q4: Impact of Multiple (Batched) Deliveries on Time & Rating
SELECT
    f.multiple_deliveries,
    COUNT(f.order_id)                                                     AS total_orders,
    ROUND(AVG(f.delivery_time_min), 2)                                    AS avg_delivery_time_min,
    ROUND(AVG(f.delivery_rating), 2)                                      AS avg_delivery_rating,
    ROUND((SUM(f.is_delayed_sla) / COUNT(f.order_id)) * 100, 2)           AS delayed_rate_pct
FROM FACT_ORDERS f
GROUP BY f.multiple_deliveries
ORDER BY f.multiple_deliveries;

-- Q5: Monthly Delivery Trend
SELECT
    d.year_num,
    d.month_num,
    d.month_name,
    COUNT(f.order_id)                                                     AS total_orders,
    ROUND(AVG(f.delivery_time_min), 2)                                    AS avg_delivery_time_min,
    ROUND(AVG(f.restaurant_rating), 2)                                    AS avg_restaurant_rating,
    ROUND((1 - SUM(f.is_delayed_sla) / COUNT(f.order_id)) * 100, 2)       AS on_time_rate_pct
FROM FACT_ORDERS f
JOIN DIM_DATE d ON f.date_key = d.date_key
GROUP BY d.year_num, d.month_num, d.month_name
ORDER BY d.year_num, d.month_num;
