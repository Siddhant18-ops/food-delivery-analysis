# Data Quality Report: Food Delivery Analysis

**Raw Source:** `data/raw/food_delivery_raw.csv`  
**Cleaned Output:** `data/processed/food_delivery_clean.csv`  
**Audit Metrics:** `reports/dq_metrics.json`

---

## 1. Reconciliation Summary

| Pipeline Stage | Record Count | Delta | Notes |
| :--- | ---: | ---: | :--- |
| Raw Input Records | **6,120** | — | Synthetic multi-city food delivery log |
| Exact `order_id` Duplicates Removed | -85 | 6,035 | Kept first occurrence sorted by `order_id` |
| Near-Duplicate Orders Removed | -35 | 6,000 | Same `(customer_id, restaurant_id, order_timestamp)` |
| Impossible Delivery Times Removed (`< 5 min`) | -14 | **5,986** | Negative, zero, or physically impossible `< 5 min` logs |
| **Final Clean Valid Orders** | **5,986** | **97.81% retained** | Loaded into Oracle `STG_FOOD_DELIVERY_CLEAN` & `FACT_ORDERS` |

---

## 2. Key Test Case Verification

### Test Case A: Duplicate Orders
- **Detection Logic:** Two-stage deduplication in Python (`clean_food_delivery.py`) and enforced by `PRIMARY KEY (order_id)` in Oracle `FACT_ORDERS` plus SQL reconciliation in `04_verification_and_dq_checks.sql`.
- **Result:** **85 exact duplicates** and **35 near-duplicates** (total **120 duplicate rows**, `1.96%` of raw rows) were removed cleanly. Post-clean duplicate check = `0`.

### Test Case B: Missing and Invalid Ratings
- **Detection Logic:** Valid ratings must be in `[1.0, 5.0]`. Values `< 1.0` or `> 5.0` (e.g., `0`, `-1`, `6.2`) are converted to `NULL` rather than imputed with `0`, preventing downward bias in restaurant averages.
- **Result:**
  - **40** out-of-range `restaurant_rating` values were nullified (`0` invalid `delivery_rating` values found).
  - Final missing `restaurant_rating`: **411 orders** (`6.87%` missing; **93.13% rating coverage**).
  - Final missing `delivery_rating`: **325 orders** (`5.43%` missing; **94.57% rating coverage**).
  - Flagged via `was_rating_missing = 1` for auditability in Oracle and Power BI.

### Test Case C: Very Long & Impossible Delivery Times
- **Detection Logic:**
  - Records with `delivery_time_min < 5.0` (including negative/zero logging errors) are dropped (**14 rows**).
  - Extreme long delivery times (`> 120.0 min`) are **retained** (not silently deleted) and flagged with `is_extreme_delay = 1` and `delay_category = 'Extreme Outlier'` so SLA compliance and root-cause analysis accurately reflect tail delays.
- **Result:**
  - **76 orders** (`1.27%` of clean orders) exceed `120 min`.
  - Overall mean delivery time = **43.00 min**; median = **40.70 min**.

### Test Case D: Text Standardization
- Trimmed leading/trailing whitespace and applied Title Case normalization to `weather_condition`, `traffic_density`, and `is_festival` (eliminating `" rainy "` vs `"Rainy"` and `"HIGH "` vs `"High"` fragmentation).

---

## 3. Oracle SQL Post-Load Audit Checks
Implemented in `sql/04_verification_and_dq_checks.sql` and recorded in `DQ_AUDIT_LOG`:
1. `Staging-to-Fact Row Count Reconciliation` — verifies `COUNT(STG_FOOD_DELIVERY_CLEAN) = COUNT(FACT_ORDERS)`.
2. `Duplicate Order ID Check in FACT_ORDERS` — asserts `0` duplicate `order_id` values.
3. `Zero-Imputed Rating Check` — asserts `0` rows have `restaurant_rating = 0` or `delivery_rating = 0`.
4. `Extreme Delivery Time Outliers (> 120 min)` — logs count of `is_extreme_delay = 1` rows for analyst visibility.
