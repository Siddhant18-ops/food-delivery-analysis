# Problem Statement and KPI Definitions: Food Delivery Analysis

## 1. Business Problem Statement
Online food delivery platforms rely on fast, predictable delivery times and consistently high restaurant ratings to retain customers and maximize order frequency. However, operational bottlenecks—such as kitchen preparation delays, peak-hour traffic congestion, adverse weather, long delivery distances, and rider allocation gaps—cause severe delivery delays and lower customer satisfaction.

In addition, raw operational logs often suffer from data quality issues including **duplicate order records**, **missing customer ratings**, and **extreme/erroneous delivery time outliers** (e.g., unclosed tickets or logging errors), which distort restaurant rankings and SLA reporting.

**Objective:**  
Build an end-to-end analytics pipeline using **Python**, **Oracle SQL**, and **Power BI** to:
1. Clean, deduplicate, and validate raw food delivery order records while logging all anomalies in a formal Data Quality Report.
2. Model the cleaned data into an Oracle star schema (`FACT_ORDERS` + dimension tables) and build analytical SQL queries and views for delivery-time and rating performance.
3. Verify average delivery time and rating calculations against raw/cleaned data for **5 sample restaurants**.
4. Rank the **Top 10 restaurants**, quantify primary **delay causes** (traffic, weather, distance, peak hour, multiple deliveries, preparation time), and present an interactive **Power BI** restaurant ranking dashboard with slicers and drill-down views.

---

## 2. Scope & Key Test Cases
The pipeline explicitly tests and handles:
- **Duplicate Orders:** Exact duplicate `order_id` rows and near-duplicate orders (same customer, restaurant, and timestamp) detected and deduplicated with audit counts.
- **Missing Ratings:** Null or invalid (`<= 0` or `> 5`) `delivery_rating` and `restaurant_rating` values preserved cleanly as `NULL` (not imputed with `0`) so average rating calculations are unbiased, while tracking rating coverage %.
- **Very Long Delivery Times:** Extreme delivery times (e.g., `> 120` minutes or negative/zero durations) flagged into severity tiers (`Outlier_Severe`, `Delayed_High`, `Normal`) and handled consistently across Python, Oracle SQL, and Power BI.

---

## 3. KPI Definitions

| KPI Name | Business Definition | Formula / Logic | Target / Threshold |
| :--- | :--- | :--- | :--- |
| **Total Valid Orders** | Count of unique, valid delivery orders after deduplication | `COUNT(DISTINCT order_id)` where `is_valid_order = 1` | Track volume growth |
| **Average Delivery Time (min)** | Mean actual time from order pickup/dispatch to customer delivery | `AVG(delivery_time_min)` (excluding impossible `< 5` min errors; tracked both with & without `> 120` min outliers) | `<= 35.0 min` |
| **Median Delivery Time (min)** | 50th percentile delivery duration (robust to extreme delays) | `MEDIAN(delivery_time_min)` / `PERCENTILE_CONT(0.5)` | `<= 32.0 min` |
| **On-Time Delivery Rate (%)** | Share of orders delivered within the promised SLA (`<= 40 min`) | `(SUM(CASE WHEN delivery_time_min <= 40 THEN 1 ELSE 0 END) / COUNT(*)) * 100` | `>= 85.0%` |
| **Delayed Order Rate (%)** | Share of orders exceeding SLA (`> 40 min`) | `(SUM(CASE WHEN delivery_time_min > 40 THEN 1 ELSE 0 END) / COUNT(*)) * 100` | `<= 15.0%` |
| **Average Restaurant Rating** | Mean rating given by customers (excluding missing ratings) | `AVG(restaurant_rating)` where `restaurant_rating IS NOT NULL` | `>= 4.2 / 5.0` |
| **Average Delivery Rating** | Mean rider/delivery experience rating (excluding missing ratings) | `AVG(delivery_rating)` where `delivery_rating IS NOT NULL` | `>= 4.3 / 5.0` |
| **Rating Coverage Rate (%)** | Percentage of completed orders that received a rating | `(COUNT(restaurant_rating) / COUNT(*)) * 100` | `>= 70.0%` |
| **Restaurant Composite Score** | Weighted performance score for Top 10 ranking (minimum 20 orders) | `0.50 * (AVG(restaurant_rating)/5*100) + 0.30 * On_Time_Rate_% + 0.20 * MAX(0, 100 - AVG(delivery_time_min))` | Top 10 ranked |
| **Duplicate Order Rate (%)** | Percentage of raw rows identified as duplicate orders | `(Duplicate_Rows / Total_Raw_Rows) * 100` | `0%` post-clean |
| **Outlier Delivery Rate (%)** | Percentage of orders with extreme delivery time (`> 120 min`) | `(SUM(CASE WHEN delivery_time_min > 120 THEN 1 ELSE 0 END) / COUNT(*)) * 100` | `< 1.5%` |

---

## 4. Acceptance Criteria Mapping
1. **Average delivery time and rating per restaurant correct:** Cross-verified between Python (`pandas`), Oracle SQL views, and manual spot-check of **5 benchmark restaurants**.
2. **Top 10 restaurants listed:** Ranked using minimum order volume threshold (`>= 20` orders) and composite/rating-speed metrics in SQL & Power BI.
3. **Delay causes summarised:** Breakdown of average delivery time and delay rate across **Weather Conditions**, **Traffic Density**, **Distance Band**, **Time Slot / Peak Hour**, **Vehicle Type**, and **Multiple Deliveries**.
