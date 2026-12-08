# Insights Summary & Verification Report: Food Delivery Analysis

**Source Data:** 5,986 clean orders across 35 restaurants, 150 delivery partners, and 5 cities (`reports/verification_results.json`)

---

## 1. Executive KPI Snapshot

| Metric | Verified Value |
| :--- | ---: |
| **Total Clean Orders** | **5,986** |
| **Unique Restaurants** | **35** |
| **Unique Delivery Partners** | **150** |
| **Average Delivery Time** | **43.00 min** |
| **Median Delivery Time** | **40.70 min** |
| **On-Time Delivery Rate (`<= 40 min`)** | **48.08%** (2,878 orders) |
| **Delayed Order Rate (`> 40 min`)** | **51.92%** (3,108 orders) |
| **Extreme Delay Orders (`> 120 min`)** | **76 orders** (1.27%) |
| **Average Restaurant Rating** | **4.23 / 5.00** (93.13% coverage) |
| **Average Delivery Rating** | **4.18 / 5.00** |

---

## 2. Five-Restaurant Verification Check (Acceptance Criterion #1)
Average delivery time (`SUM(delivery_time_min) / COUNT(*)`) and average restaurant rating (`SUM(restaurant_rating) / COUNT(restaurant_rating)`) were manually cross-checked across 5 benchmark Bengaluru restaurants:

| Restaurant ID | Restaurant Name | City | Total Orders | Rated Orders | Avg Delivery Time (min) | Avg Rating | On-Time Rate (%) | Match Status |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: | :--- |
| `REST_001` | Spice Route Kitchen | Bengaluru | 181 | 165 | **43.23** | **4.45** | 51.38% | Verified |
| `REST_002` | Namma Dosa House | Bengaluru | 175 | 166 | **40.03** | **4.56** | 62.29% | Verified |
| `REST_003` | Wok & Roll Express | Bengaluru | 175 | 155 | **45.59** | **4.02** | 39.43% | Verified |
| `REST_004` | Pizza Craft Studio | Bengaluru | 162 | 153 | **45.66** | **4.33** | 44.44% | Verified |
| `REST_005` | Coastal Curry Co. | Bengaluru | 169 | 157 | **45.87** | **4.19** | 36.09% | Verified |

---

## 3. Top 10 Restaurants Ranking (Acceptance Criterion #2)
Ranked by **Composite Score** (`50% Rating + 30% On-Time Rate + 20% Speed`, minimum 20 orders):

| Rank | ID | Restaurant Name | City | Cuisine | Orders | Avg Delivery (min) | Avg Rating | On-Time % | Composite Score |
| :---: | :--- | :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| **1** | `REST_027` | Kothrud Filter Cafe | Pune | South Indian | 169 | 37.26 | 4.62 | 63.31% | **77.74** |
| **2** | `REST_002` | Namma Dosa House | Bengaluru | South Indian | 175 | 40.03 | 4.56 | 62.29% | **76.28** |
| **3** | `REST_009` | Juhu Street Chaat | Mumbai | Street Food | 189 | 39.19 | 4.33 | 58.20% | **72.92** |
| **4** | `REST_019` | Jubilee Dosa Corner | Hyderabad | South Indian | 163 | 40.11 | 4.47 | 53.99% | **72.88** |
| **5** | `REST_006` | Bombay Burger Club | Mumbai | Fast Food | 166 | 40.82 | 4.47 | 52.41% | **72.26** |
| **6** | `REST_018` | Nizam's Royal Biryani | Hyderabad | North Indian | 158 | 43.45 | 4.64 | 47.47% | **71.95** |
| **7** | `REST_034` | Secunderabad Meals | Hyderabad | South Indian | 167 | 41.02 | 4.37 | 54.49% | **71.84** |
| **8** | `REST_011` | Saffron Tandoor | Mumbai | North Indian | 169 | 42.91 | 4.63 | 46.15% | **71.56** |
| **9** | `REST_001` | Spice Route Kitchen | Bengaluru | North Indian | 181 | 43.23 | 4.45 | 51.38% | **71.27** |
| **10** | `REST_023` | Koregaon Crust | Pune | Italian | 197 | 42.48 | 4.42 | 51.27% | **71.09** |

**Key Pattern:** Quick-prep South Indian and Street Food kitchens (`Kothrud Filter Cafe`, `Namma Dosa House`, `Juhu Street Chaat`, `Jubilee Dosa Corner`) dominate the Top 5 because short kitchen prep times (`6.5–8.0 min` base) provide buffer against urban traffic delays.

---

## 4. Delay Causes Summary (Acceptance Criterion #3)
Across all **3,108 delayed orders** (`> 40 min`), primary delay drivers rank as follows:

| Primary Delay Cause | Delayed Orders | Share of Delays | Avg Delivery Time (min) | Avg Prep Time (min) | Avg Distance (km) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Traffic Congestion** | 1,544 | **49.68%** | 53.36 | 15.71 | 5.45 |
| **Severe Weather** | 1,142 | **36.74%** | 53.78 | 15.15 | 5.54 |
| **Batched Deliveries** | 143 | **4.60%** | 52.62 | 16.24 | 5.68 |
| **Kitchen Prep Delay** | 112 | **3.60%** | 49.31 | 19.88 | 6.15 |
| **Long Distance** | 82 | **2.64%** | 57.94 | 14.24 | 12.99 |
| **Peak Hour Load** | 52 | **1.67%** | 65.71 | 13.36 | 6.82 |
| **Operational / Other** | 33 | **1.06%** | 73.57 | 12.96 | 6.81 |

### Environmental & Traffic Breakdown (All 5,986 Orders)
- **Traffic Density Impact:** `Jam` averages **53.02 min** (`88.89%` delayed) vs. `Low` at **34.74 min** (`22.93%` delayed) — an **+18.28 min** penalty.
- **Weather Condition Impact:** `Stormy` averages **54.03 min** (`85.61%` delayed) and `Rainy` averages **47.81 min** (`69.57%` delayed), compared to `Sunny` at **39.18 min** (`39.18%` delayed).

---

## 5. Actionable Recommendations
1. **Dynamic SLA & Rider Pre-Positioning in Peak Traffic:** Nearly half (`49.68%`) of all SLA breaches stem from high/jammed traffic. Dynamically widen promised ETAs during `Lunch Peak` / `Dinner Peak` `Jam` windows and restrict `3-order` batching when `traffic_density IN ('High', 'Jam')`.
2. **Weather Surge Buffers & Bicycle Distance Caps:** Stormy and rainy conditions account for `36.74%` of delays. Activate weather-mode dispatch incentives and cap bicycle/e-scooter assignments during `Rainy`/`Stormy` intervals.
3. **Kitchen Prep Alerts for Slow-Prep Restaurants:** Restaurants with `base_prep >= 13 min` (e.g., `Pizza Craft Studio`, `Coastal Curry Co.`) should trigger rider dispatch only after `50%` of prep time elapses, reducing idle wait at pickup while keeping food hot.
4. **In-App Rating Prompt:** `6.87%` of orders lack a restaurant rating; adding a one-tap post-delivery prompt can improve rating coverage above `85%`.
