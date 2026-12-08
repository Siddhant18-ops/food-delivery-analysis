# Power BI Dashboard Implementation Guide (`.pbix`)

> **Note:** `.pbix` files are proprietary binary archives created by **Power BI Desktop** on Windows. Use this guide, the DAX measures in [`dax_measures.dax`](dax_measures.dax), and [`theme_food_delivery.json`](theme_food_delivery.json) to assemble and save `Food_Delivery_Analysis.pbix`.

---

## 1. Data Connection Options
### Option A — Connect to Oracle Database (Recommended for Production)
1. Open **Power BI Desktop** -> **Get Data** -> **Oracle database**.
2. Enter your Oracle Server / TNS alias (e.g., `localhost:1521/XEPDB1`).
3. Import the Star Schema tables:
   - `FACT_ORDERS`
   - `DIM_RESTAURANT`
   - `DIM_DATE`
   - `DIM_DELIVERY_PARTNER`
   - `DIM_CONDITIONS`
4. Optionally import `VW_TOP_10_RESTAURANTS` and `VW_5_RESTAURANT_VERIFICATION` for reconciliation checks.

### Option B — Connect Directly to Cleaned CSV (Offline / Quick Start)
1. **Get Data** -> **Text/CSV** -> select `data/processed/food_delivery_clean.csv`.
2. In **Power Query Editor**, duplicate or reference the table to create `DIM_RESTAURANT`, `DIM_DATE`, `DIM_DELIVERY_PARTNER`, `DIM_CONDITIONS`, and `FACT_ORDERS`, or load `food_delivery_clean.csv` directly as `FACT_ORDERS` and add a calculated `DIM_DATE` table.

---

## 2. Star-Schema Relationships (Model View)
Configure **1-to-Many (`1:*`) Single-Direction** relationships into `FACT_ORDERS`:
- `DIM_RESTAURANT[restaurant_key]` (1) -> `FACT_ORDERS[restaurant_key]` (*)
- `DIM_DATE[date_key]` (1) -> `FACT_ORDERS[date_key]` (*)
- `DIM_DELIVERY_PARTNER[partner_key]` (1) -> `FACT_ORDERS[partner_key]` (*)
- `DIM_CONDITIONS[condition_key]` (1) -> `FACT_ORDERS[condition_key]` (*)

Mark `DIM_DATE` as a **Date Table** using `DIM_DATE[full_date]`.

---

## 3. Import Theme & Create DAX Measures
1. Go to **View** -> **Themes** -> **Browse for themes** -> select `powerbi/theme_food_delivery.json`.
2. Create a dedicated measure table (e.g., `_Measures`) or add all measures from `powerbi/dax_measures.dax`.

---

## 4. Recommended 3-Page Dashboard Layout

### Page 1: Executive Overview & Restaurant Ranking
- **Top KPI Cards (6):**
  1. `Total Orders`
  2. `Avg Delivery Time (min)`
  3. `On-Time Delivery Rate %`
  4. `Avg Restaurant Rating`
  5. `Avg Delivery Rating`
  6. `Extreme Delay Orders (>120 min)`
- **Slicers (4):**
  - `DIM_RESTAURANT[city]` (Tile / Dropdown)
  - `DIM_RESTAURANT[cuisine_type]`
  - `DIM_DATE[month_name]`
  - `DIM_CONDITIONS[time_slot]`
- **Visuals:**
  - **Top 10 Restaurants Table / Bar Chart:** Columns `Restaurant Rank`, `restaurant_name`, `city`, `cuisine_type`, `Total Orders`, `Avg Delivery Time (min)`, `Avg Restaurant Rating`, `On-Time Delivery Rate %`, `Restaurant Composite Score`. Filter `Restaurant Rank <= 10`.
  - **Scatter Plot (Speed vs. Rating):** X-axis = `Avg Delivery Time (min)`, Y-axis = `Avg Restaurant Rating`, Size = `Total Orders`, Legend = `city`, Detail = `restaurant_name`.
  - **Daily / Monthly Trend Line & Clustered Column:** Axis = `DIM_DATE[full_date]` -> Drill-down hierarchy: `Year -> Month -> Day`.

### Page 2: Delay Causes & Operational Bottlenecks
- **Slicers:** `city`, `weather_condition`, `traffic_density`, `vehicle_type`.
- **Visuals:**
  - **Horizontal Bar Chart — Delayed Orders by Primary Delay Cause:** Axis = `FACT_ORDERS[primary_delay_cause]` (exclude `"On Time"`), Values = `Delayed Orders`, Tooltips = `Share of Total Delays %`, `Avg Delivery Time (min)`.
  - **Matrix Heatmap — Weather x Traffic Density:** Rows = `weather_condition`, Columns = `traffic_density`, Values = `Avg Delivery Time (min)` with conditional background color formatting.
  - **Bar Chart — Time Slot & Multiple Deliveries Impact:** Compare `Avg Delivery Time (min)` across `time_slot` and `multiple_deliveries` (`0, 1, 2, 3`).
  - **Outlier Table (`> 120 min`):** Filter `is_extreme_delay = 1` to inspect individual extreme cases.

### Page 3: Restaurant Drill-Through & 5-Restaurant Verification
- Configure **Drill-through** on `DIM_RESTAURANT[restaurant_name]` so right-clicking any restaurant on Page 1 opens its full profile:
  - Order volume, prep time vs. transit time split, rating distribution, delay category donut chart (`On Time`, `Moderate Delay`, `High Delay`, `Extreme Outlier`), and order-level log table.
- Include a **5-Restaurant Verification Card/Matrix** filtered to `REST_001`–`REST_005` to match Oracle SQL (`VW_5_RESTAURANT_VERIFICATION`) and Python (`verification_results.json`) numbers side by side.
