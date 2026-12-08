# Data Model: Star Schema & ER Diagram

## 1. Architecture Overview
The cleaned food delivery dataset is modeled as a **Star Schema** in Oracle Database to support fast analytical aggregations, restaurant rankings, delay-cause breakdowns, and Power BI slice-and-dice reporting.

- **Grain of `FACT_ORDERS`:** One unique, validated food delivery order (`order_id`).
- **Dimensions:**
  - `DIM_RESTAURANT`: Restaurant metadata, city, zone, cuisine type, price tier.
  - `DIM_DATE`: Calendar attributes, weekday/weekend flag, month/quarter for time-series drill-down.
  - `DIM_DELIVERY_PARTNER`: Delivery rider profile (age band, rating tier, vehicle type).
  - `DIM_CONDITIONS`: Environmental & operational context (weather, traffic density, time-of-day slot, festival flag).

---

## 2. Star Schema / ER Diagram

```mermaid
erDiagram
    FACT_ORDERS {
        VARCHAR2(20) order_id PK
        NUMBER(10) restaurant_key FK
        NUMBER(10) partner_key FK
        NUMBER(10) condition_key FK
        NUMBER(8) date_key FK
        VARCHAR2(20) customer_id
        TIMESTAMP order_timestamp
        TIMESTAMP pickup_timestamp
        TIMESTAMP delivery_timestamp
        NUMBER(5,2) distance_km
        NUMBER(5,2) prep_time_min
        NUMBER(6,2) delivery_time_min
        NUMBER(1) multiple_deliveries
        NUMBER(10,2) order_amount
        NUMBER(3,2) restaurant_rating
        NUMBER(3,2) delivery_rating
        NUMBER(1) is_delayed_sla
        NUMBER(1) is_extreme_delay
        VARCHAR2(25) delay_category
        VARCHAR2(30) primary_delay_cause
        NUMBER(1) was_rating_missing
    }

    DIM_RESTAURANT {
        NUMBER(10) restaurant_key PK
        VARCHAR2(20) restaurant_id UK
        VARCHAR2(120) restaurant_name
        VARCHAR2(60) city
        VARCHAR2(60) zone_area
        VARCHAR2(60) cuisine_type
        VARCHAR2(20) price_tier
    }

    DIM_DATE {
        NUMBER(8) date_key PK
        DATE full_date UK
        NUMBER(4) year_num
        NUMBER(2) month_num
        VARCHAR2(15) month_name
        NUMBER(1) quarter_num
        NUMBER(2) day_of_month
        VARCHAR2(12) day_name
        NUMBER(1) is_weekend
    }

    DIM_DELIVERY_PARTNER {
        NUMBER(10) partner_key PK
        VARCHAR2(20) partner_id UK
        NUMBER(3) partner_age
        NUMBER(3,2) partner_base_rating
        VARCHAR2(30) vehicle_type
        VARCHAR2(20) experience_tier
    }

    DIM_CONDITIONS {
        NUMBER(10) condition_key PK
        VARCHAR2(30) weather_condition
        VARCHAR2(30) traffic_density
        VARCHAR2(30) time_slot
        VARCHAR2(10) is_festival
    }

    DIM_RESTAURANT ||--o{ FACT_ORDERS : "receives"
    DIM_DATE ||--o{ FACT_ORDERS : "placed_on"
    DIM_DELIVERY_PARTNER ||--o{ FACT_ORDERS : "fulfilled_by"
    DIM_CONDITIONS ||--o{ FACT_ORDERS : "delivered_under"
```

---

## 3. Staging vs. Curated Layer
To keep data lineage auditable in Oracle:
1. **`STG_FOOD_DELIVERY_RAW`**: Landing table receiving raw records (before Python cleaning or via SQL*Loader) so raw counts and anomalies can be compared against curated tables.
2. **`STG_FOOD_DELIVERY_CLEAN`**: Cleaned flat table exported by `python/clean_food_delivery.py` (`data/processed/food_delivery_clean.csv`).
3. **`DIM_*` and `FACT_ORDERS`**: Star-schema tables populated via `sql/02_load_star_schema.sql` using deterministic `MERGE` / `INSERT` statements.
4. **Analytical Views (`VW_*`)**: Pre-aggregated views (`VW_RESTAURANT_PERFORMANCE`, `VW_TOP_10_RESTAURANTS`, `VW_DELAY_CAUSES_SUMMARY`, `VW_5_RESTAURANT_VERIFICATION`) consumed directly by Power BI.
