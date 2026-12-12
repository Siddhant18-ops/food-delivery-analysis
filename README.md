# Food Delivery Analysis (Project 19)

End-to-end **Python + Oracle SQL + Power BI** analytics project evaluating food delivery times, restaurant ratings, Top 10 restaurant rankings, and operational delay causes across **5,986 clean orders** (`35` restaurants, `150` delivery partners, `5` cities).

---

## Project Structure

```text
food-delivery-analysis/
├── data/
│   ├── raw/
│   │   └── food_delivery_raw.csv            # 6,120 raw rows with duplicates, missing ratings & outliers
│   └── processed/
│       ├── food_delivery_clean.csv          # 5,986 cleaned & enriched orders (Oracle-ready)
│       └── restaurant_summary.csv           # Restaurant-level KPIs & composite scores
├── docs/
│   ├── 01_problem_statement_and_kpis.md     # Business problem, test cases & KPI formulas
│   ├── 02_star_schema_and_er_diagram.md     # Mermaid ER diagram & star-schema design
│   └── demo_video_script.md                 # 3–4 min walkthrough storyboard
├── python/
│   ├── generate_dataset.py                  # Reproducible raw dataset generator
│   ├── clean_food_delivery.py               # Deduplication, rating validation & delay-cause tagging
│   ├── verify_and_analyze.py                # 5-restaurant verification, Top 10 & delay summary
│   ├── food_delivery_eda.ipynb              # Interactive EDA & verification notebook
│   └── requirements.txt
├── sql/
│   ├── 01_ddl_star_schema.sql               # Oracle staging, DIM_*, FACT_ORDERS & DQ_AUDIT_LOG
│   ├── 02_load_star_schema.sql              # SQL*Loader snippet + MERGE star-schema load
│   ├── 03_analytics_queries_and_views.sql   # Performance, Top 10 & delay-cause views/queries
│   └── 04_verification_and_dq_checks.sql    # 5-restaurant verification & post-load DQ audits
├── powerbi/
│   ├── dax_measures.dax                     # Full DAX measure library
│   ├── theme_food_delivery.json             # Custom Power BI JSON theme
│   └── powerbi_implementation_guide.md      # Step-by-step .pbix build, slicers & drill-through guide
├── reports/
│   ├── data_quality_report.md               # Raw-to-clean reconciliation & edge-case audit
│   ├── insights_summary.md                  # Verified metrics, Top 10 list & recommendations
│   ├── dq_metrics.json                      # Machine-readable DQ metrics
│   └── verification_results.json            # Machine-readable KPI & verification outputs
├── .gitignore
└── README.md
```

---

## Key Verified Results

- **Data Quality Reconciliation:** `6,120` raw rows -> `85` exact duplicates removed, `35` near-duplicates removed, `14` impossible delivery times (`< 5 min`) removed -> **`5,986` clean orders**. `40` invalid ratings nullified; `411` missing ratings preserved as `NULL`; `76` extreme delays (`> 120 min`) flagged.
- **Overall KPIs:** Average delivery time **43.00 min** (median **40.70 min**), On-Time Rate (`<= 40 min`) **48.08%**, Avg Restaurant Rating **4.23 / 5.00**, Avg Delivery Rating **4.18 / 5.00**.
- **Top Ranked Restaurant:** **Kothrud Filter Cafe (Pune)** — `37.26 min` avg delivery, `4.62` rating, `63.31%` on-time rate (`77.74` composite score).
- **Top Delay Causes:** **Traffic Congestion (`49.68%`)** and **Severe Weather (`36.74%`)** drive **86.42%** of all delayed orders.

---

## Quick Start

### 1. Python Pipeline
```bash
pip install -r python/requirements.txt
python python/generate_dataset.py
python python/clean_food_delivery.py
python python/verify_and_analyze.py
```

### 2. Oracle SQL Star Schema
Run the scripts in order in **Oracle SQL Developer** or **SQL*Plus**:
1. `sql/01_ddl_star_schema.sql`
2. Load `data/processed/food_delivery_clean.csv` into `STG_FOOD_DELIVERY_CLEAN` (using SQL*Loader or SQL Developer Import Wizard)
3. `sql/02_load_star_schema.sql`
4. `sql/03_analytics_queries_and_views.sql`
5. `sql/04_verification_and_dq_checks.sql`

### 3. Power BI Dashboard
Follow [`powerbi/powerbi_implementation_guide.md`](powerbi/powerbi_implementation_guide.md) to connect to your Oracle views (or `food_delivery_clean.csv`), import [`powerbi/theme_food_delivery.json`](powerbi/theme_food_delivery.json), add the measures from [`powerbi/dax_measures.dax`](powerbi/dax_measures.dax), and save `Food_Delivery_Analysis.pbix`.

## Power BI Dashboard

The interactive Power BI dashboard provides
insights into food delivery operations.

### Dashboard Features

- Executive Overview
- Restaurant Performance
- Delivery Performance
- Customer Analysis
- Business Insights

### Live Dashboard

[View Power BI Dashboard](https://app.powerbi.com/links/CNWRz1fTtm?ctid=3ad87f0e-1f93-41bd-94f4-82c37d971c88&pbi_source=linkShare)

## 📊 Power BI Dashboard – Output

This project includes three interactive Power BI dashboard pages.

### 1. Executive Overview

The first page presents an overall summary of food delivery business performance.

![Executive Overview](docs/screenshots/overview.png)

### 2. Restaurant Rating Analysis

The second page provides insights into restaurant ratings and performance.

![Restaurant Rating Analysis](docs/screenshots/restaurant_rating.png)

### 3. Delivery Delay Analysis

The third page analyzes delivery delays and their contributing factors.

![Delivery Delay Analysis](docs/screenshots/delay_causes.png)
  

  thats all ................

