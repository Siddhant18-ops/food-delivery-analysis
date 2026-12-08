-- ============================================================================
-- Project 19: Food Delivery Analysis
-- Script: 02_load_star_schema.sql
-- Purpose: Populate DIM_* and FACT_ORDERS from STG_FOOD_DELIVERY_CLEAN,
--          plus SQL*Loader control file instructions.
-- ============================================================================

-- ----------------------------------------------------------------------------
-- NOTE: Load data/processed/food_delivery_clean.csv into STG_FOOD_DELIVERY_CLEAN
-- using SQL*Loader (sqlldr) or Oracle SQL Developer Import Data Wizard.
-- Example SQL*Loader control file snippet (save as load_stg.ctl):
--
--   OPTIONS (SKIP=1, DIRECT=TRUE)
--   LOAD DATA
--   INFILE 'data/processed/food_delivery_clean.csv'
--   BADFILE 'load_stg.bad'
--   TRUNCATE INTO TABLE STG_FOOD_DELIVERY_CLEAN
--   FIELDS TERMINATED BY ',' OPTIONALLY ENCLOSED BY '"'
--   TRAILING NULLCOLS
--   (
--     order_id, customer_id, restaurant_id, restaurant_name, city, zone_area,
--     cuisine_type, price_tier, partner_id, partner_age, partner_base_rating,
--     vehicle_type, order_timestamp, pickup_timestamp, delivery_timestamp,
--     order_date, time_slot, weather_condition, traffic_density, is_festival,
--     multiple_deliveries, distance_km, prep_time_min, delivery_time_min,
--     order_amount, restaurant_rating, delivery_rating, is_delayed_sla,
--     is_extreme_delay, delay_category, primary_delay_cause, was_rating_missing
--   )
-- ----------------------------------------------------------------------------

-- 1. Load DIM_RESTAURANT
MERGE INTO DIM_RESTAURANT tgt
USING (
    SELECT DISTINCT
        restaurant_id,
        restaurant_name,
        city,
        zone_area,
        cuisine_type,
        price_tier
    FROM STG_FOOD_DELIVERY_CLEAN
) src
ON (tgt.restaurant_id = src.restaurant_id)
WHEN MATCHED THEN
    UPDATE SET
        tgt.restaurant_name = src.restaurant_name,
        tgt.city            = src.city,
        tgt.zone_area       = src.zone_area,
        tgt.cuisine_type    = src.cuisine_type,
        tgt.price_tier      = src.price_tier
WHEN NOT MATCHED THEN
    INSERT (restaurant_id, restaurant_name, city, zone_area, cuisine_type, price_tier)
    VALUES (src.restaurant_id, src.restaurant_name, src.city, src.zone_area, src.cuisine_type, src.price_tier);

-- 2. Load DIM_DATE
MERGE INTO DIM_DATE tgt
USING (
    SELECT DISTINCT
        TO_NUMBER(TO_CHAR(TO_DATE(order_date, 'YYYY-MM-DD'), 'YYYYMMDD')) AS date_key,
        TO_DATE(order_date, 'YYYY-MM-DD')                                 AS full_date,
        TO_NUMBER(TO_CHAR(TO_DATE(order_date, 'YYYY-MM-DD'), 'YYYY'))     AS year_num,
        TO_NUMBER(TO_CHAR(TO_DATE(order_date, 'YYYY-MM-DD'), 'MM'))       AS month_num,
        TRIM(TO_CHAR(TO_DATE(order_date, 'YYYY-MM-DD'), 'Month', 'NLS_DATE_LANGUAGE=ENGLISH')) AS month_name,
        TO_NUMBER(TO_CHAR(TO_DATE(order_date, 'YYYY-MM-DD'), 'Q'))        AS quarter_num,
        TO_NUMBER(TO_CHAR(TO_DATE(order_date, 'YYYY-MM-DD'), 'DD'))       AS day_of_month,
        TRIM(TO_CHAR(TO_DATE(order_date, 'YYYY-MM-DD'), 'Day', 'NLS_DATE_LANGUAGE=ENGLISH'))   AS day_name,
        CASE
            WHEN TO_CHAR(TO_DATE(order_date, 'YYYY-MM-DD'), 'DY', 'NLS_DATE_LANGUAGE=ENGLISH') IN ('SAT', 'SUN') THEN 1
            ELSE 0
        END AS is_weekend
    FROM STG_FOOD_DELIVERY_CLEAN
) src
ON (tgt.date_key = src.date_key)
WHEN NOT MATCHED THEN
    INSERT (date_key, full_date, year_num, month_num, month_name, quarter_num, day_of_month, day_name, is_weekend)
    VALUES (src.date_key, src.full_date, src.year_num, src.month_num, src.month_name, src.quarter_num, src.day_of_month, src.day_name, src.is_weekend);

-- 3. Load DIM_DELIVERY_PARTNER
MERGE INTO DIM_DELIVERY_PARTNER tgt
USING (
    SELECT
        partner_id,
        MAX(partner_age)         AS partner_age,
        MAX(partner_base_rating) AS partner_base_rating,
        MAX(vehicle_type)        AS vehicle_type,
        CASE
            WHEN MAX(partner_base_rating) >= 4.7 THEN 'Veteran'
            WHEN MAX(partner_base_rating) >= 4.2 THEN 'Experienced'
            ELSE 'New'
        END AS experience_tier
    FROM STG_FOOD_DELIVERY_CLEAN
    GROUP BY partner_id
) src
ON (tgt.partner_id = src.partner_id)
WHEN MATCHED THEN
    UPDATE SET
        tgt.partner_age         = src.partner_age,
        tgt.partner_base_rating = src.partner_base_rating,
        tgt.vehicle_type        = src.vehicle_type,
        tgt.experience_tier     = src.experience_tier
WHEN NOT MATCHED THEN
    INSERT (partner_id, partner_age, partner_base_rating, vehicle_type, experience_tier)
    VALUES (src.partner_id, src.partner_age, src.partner_base_rating, src.vehicle_type, src.experience_tier);

-- 4. Load DIM_CONDITIONS
MERGE INTO DIM_CONDITIONS tgt
USING (
    SELECT DISTINCT
        weather_condition,
        traffic_density,
        time_slot,
        is_festival
    FROM STG_FOOD_DELIVERY_CLEAN
) src
ON (
    tgt.weather_condition = src.weather_condition
    AND tgt.traffic_density = src.traffic_density
    AND tgt.time_slot       = src.time_slot
    AND tgt.is_festival     = src.is_festival
)
WHEN NOT MATCHED THEN
    INSERT (weather_condition, traffic_density, time_slot, is_festival)
    VALUES (src.weather_condition, src.traffic_density, src.time_slot, src.is_festival);

-- 5. Load FACT_ORDERS
MERGE INTO FACT_ORDERS tgt
USING (
    SELECT
        s.order_id,
        r.restaurant_key,
        p.partner_key,
        c.condition_key,
        TO_NUMBER(TO_CHAR(TO_DATE(s.order_date, 'YYYY-MM-DD'), 'YYYYMMDD')) AS date_key,
        s.customer_id,
        TO_TIMESTAMP(s.order_timestamp, 'YYYY-MM-DD HH24:MI:SS')    AS order_timestamp,
        TO_TIMESTAMP(s.pickup_timestamp, 'YYYY-MM-DD HH24:MI:SS')   AS pickup_timestamp,
        TO_TIMESTAMP(s.delivery_timestamp, 'YYYY-MM-DD HH24:MI:SS') AS delivery_timestamp,
        s.distance_km,
        s.prep_time_min,
        s.delivery_time_min,
        s.multiple_deliveries,
        s.order_amount,
        s.restaurant_rating,
        s.delivery_rating,
        s.is_delayed_sla,
        s.is_extreme_delay,
        s.delay_category,
        s.primary_delay_cause,
        s.was_rating_missing
    FROM STG_FOOD_DELIVERY_CLEAN s
    JOIN DIM_RESTAURANT r
      ON s.restaurant_id = r.restaurant_id
    JOIN DIM_DELIVERY_PARTNER p
      ON s.partner_id = p.partner_id
    JOIN DIM_CONDITIONS c
      ON s.weather_condition = c.weather_condition
     AND s.traffic_density   = c.traffic_density
     AND s.time_slot         = c.time_slot
     AND s.is_festival       = c.is_festival
) src
ON (tgt.order_id = src.order_id)
WHEN NOT MATCHED THEN
    INSERT (
        order_id, restaurant_key, partner_key, condition_key, date_key,
        customer_id, order_timestamp, pickup_timestamp, delivery_timestamp,
        distance_km, prep_time_min, delivery_time_min, multiple_deliveries,
        order_amount, restaurant_rating, delivery_rating,
        is_delayed_sla, is_extreme_delay, delay_category,
        primary_delay_cause, was_rating_missing
    )
    VALUES (
        src.order_id, src.restaurant_key, src.partner_key, src.condition_key, src.date_key,
        src.customer_id, src.order_timestamp, src.pickup_timestamp, src.delivery_timestamp,
        src.distance_km, src.prep_time_min, src.delivery_time_min, src.multiple_deliveries,
        src.order_amount, src.restaurant_rating, src.delivery_rating,
        src.is_delayed_sla, src.is_extreme_delay, src.delay_category,
        src.primary_delay_cause, src.was_rating_missing
    );

COMMIT;
