# Demo Video Storyboard & Script (3–4 Minutes)

Use this script when recording your walkthrough video (OBS Studio / Loom / Xbox Game Bar):

1. **0:00 – 0:30 | Problem Statement & Architecture**
   - Show `README.md` and `docs/02_star_schema_and_er_diagram.md`.
   - Explain the goal: analyzing **5,986 clean food delivery orders** across 35 restaurants to measure delivery SLA (`<= 40 min`), restaurant ratings, Top 10 rankings, and delay causes.

2. **0:30 – 1:15 | Python Cleaning & Data Quality Handling**
   - Show `python/clean_food_delivery.py` and `reports/data_quality_report.md`.
   - Highlight how all 3 test cases were handled:
     - **120 duplicate orders** removed (85 exact + 35 near-duplicates).
     - **40 invalid ratings** nullified + **411 missing ratings** preserved as `NULL` (never `0`).
     - **14 impossible `< 5 min` rows** dropped; **76 extreme `> 120 min` outliers** retained and flagged (`is_extreme_delay = 1`).

3. **1:15 – 2:10 | Oracle SQL Star Schema & Verification**
   - Show `sql/01_ddl_star_schema.sql`, `sql/03_analytics_queries_and_views.sql`, and `sql/04_verification_and_dq_checks.sql`.
   - Run `SELECT * FROM VW_5_RESTAURANT_VERIFICATION;` and `SELECT * FROM VW_TOP_10_RESTAURANTS;` showing exact reconciliation with Python.

4. **2:10 – 3:30 | Power BI Dashboard Walkthrough**
   - Open `Food_Delivery_Analysis.pbix`.
   - Demo the **City**, **Cuisine**, **Month**, and **Time Slot** slicers on Page 1.
   - Show the **Top 10 Restaurants** leaderboard (`Kothrud Filter Cafe` #1 at `77.74` composite score).
   - Switch to **Page 2 (Delay Causes)** and highlight that **Traffic Congestion (49.68%)** and **Severe Weather (36.74%)** explain over `86%` of all SLA breaches.
   - Right-click `Namma Dosa House` -> **Drill through** to Page 3 to show restaurant-level inspection.
