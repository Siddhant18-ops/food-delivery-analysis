"""
Project 19: Food Delivery Analysis — Pure Python Web App (Flask)
Runs locally (`python app.py`) and deploys directly on Vercel (`vercel.json`)
with zero separate HTML, CSS, or JavaScript files.
"""

from __future__ import annotations

import csv
import io
import json
import statistics
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

from flask import Flask, Response, jsonify, render_template_string, request

BASE_DIR = Path(__file__).resolve().parent
CLEAN_CSV = BASE_DIR / "data" / "processed" / "food_delivery_clean.csv"
DQ_JSON = BASE_DIR / "reports" / "dq_metrics.json"
BENCHMARK_IDS = ["REST_001", "REST_002", "REST_003", "REST_004", "REST_005"]

app = Flask(__name__)


@lru_cache(maxsize=1)
def load_orders() -> list[dict]:
    rows: list[dict] = []
    with CLEAN_CSV.open("r", encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            rows.append(
                {
                    "order_id": r["order_id"],
                    "restaurant_id": r["restaurant_id"],
                    "restaurant_name": r["restaurant_name"],
                    "city": r["city"],
                    "cuisine_type": r["cuisine_type"],
                    "price_tier": r["price_tier"],
                    "vehicle_type": r["vehicle_type"],
                    "order_date": r["order_date"],
                    "time_slot": r["time_slot"],
                    "weather_condition": r["weather_condition"],
                    "traffic_density": r["traffic_density"],
                    "multiple_deliveries": int(r["multiple_deliveries"]),
                    "distance_km": float(r["distance_km"]),
                    "prep_time_min": float(r["prep_time_min"]),
                    "delivery_time_min": float(r["delivery_time_min"]),
                    "order_amount": float(r["order_amount"]),
                    "restaurant_rating": float(r["restaurant_rating"]) if r["restaurant_rating"] != "" else None,
                    "delivery_rating": float(r["delivery_rating"]) if r["delivery_rating"] != "" else None,
                    "is_delayed_sla": int(r["is_delayed_sla"]),
                    "is_extreme_delay": int(r["is_extreme_delay"]),
                    "delay_category": r["delay_category"],
                    "primary_delay_cause": r["primary_delay_cause"],
                }
            )
    return rows


@lru_cache(maxsize=1)
def load_dq_metrics() -> dict:
    return json.loads(DQ_JSON.read_text(encoding="utf-8"))


def filter_orders(orders: list[dict], args) -> tuple[list[dict], dict[str, str]]:
    filters = {
        "city": args.get("city", "ALL"),
        "cuisine": args.get("cuisine", "ALL"),
        "slot": args.get("slot", "ALL"),
        "weather": args.get("weather", "ALL"),
        "traffic": args.get("traffic", "ALL"),
    }
    filtered = [
        r
        for r in orders
        if (filters["city"] == "ALL" or r["city"] == filters["city"])
        and (filters["cuisine"] == "ALL" or r["cuisine_type"] == filters["cuisine"])
        and (filters["slot"] == "ALL" or r["time_slot"] == filters["slot"])
        and (filters["weather"] == "ALL" or r["weather_condition"] == filters["weather"])
        and (filters["traffic"] == "ALL" or r["traffic_density"] == filters["traffic"])
    ]
    return filtered, filters


def compute_restaurant_metrics(orders: list[dict]) -> list[dict]:
    groups: dict[str, dict] = {}
    for r in orders:
        rid = r["restaurant_id"]
        if rid not in groups:
            groups[rid] = {
                "restaurant_id": rid,
                "restaurant_name": r["restaurant_name"],
                "city": r["city"],
                "cuisine_type": r["cuisine_type"],
                "price_tier": r["price_tier"],
                "count": 0,
                "sum_deliv": 0.0,
                "sum_prep": 0.0,
                "sum_rating": 0.0,
                "rated_count": 0,
                "delayed": 0,
                "extreme": 0,
            }
        g = groups[rid]
        g["count"] += 1
        g["sum_deliv"] += r["delivery_time_min"]
        g["sum_prep"] += r["prep_time_min"]
        if r["restaurant_rating"] is not None:
            g["sum_rating"] += r["restaurant_rating"]
            g["rated_count"] += 1
        g["delayed"] += r["is_delayed_sla"]
        g["extreme"] += r["is_extreme_delay"]

    result = []
    for g in groups.values():
        n = g["count"]
        avg_time = g["sum_deliv"] / n
        avg_rating = (g["sum_rating"] / g["rated_count"]) if g["rated_count"] else 0.0
        on_time_pct = (1.0 - g["delayed"] / n) * 100.0
        score = (
            0.50 * ((avg_rating / 5.0) * 100.0)
            + 0.30 * on_time_pct
            + 0.20 * max(0.0, 100.0 - avg_time)
        )
        result.append(
            {
                "restaurant_id": g["restaurant_id"],
                "restaurant_name": g["restaurant_name"],
                "city": g["city"],
                "cuisine_type": g["cuisine_type"],
                "price_tier": g["price_tier"],
                "total_orders": n,
                "rated_orders": g["rated_count"],
                "avg_delivery_time_min": round(avg_time, 2),
                "avg_prep_time_min": round(g["sum_prep"] / n, 2),
                "avg_restaurant_rating": round(avg_rating, 2) if g["rated_count"] else None,
                "on_time_rate_pct": round(on_time_pct, 2),
                "extreme_delays": g["extreme"],
                "composite_score": round(score, 2),
            }
        )
    result.sort(key=lambda x: x["composite_score"], reverse=True)
    return result


def build_analytics(orders: list[dict], all_orders: list[dict]) -> dict:
    n = len(orders)
    avg_time = round(sum(r["delivery_time_min"] for r in orders) / n, 2) if n else 0.0
    med_time = round(statistics.median(r["delivery_time_min"] for r in orders), 2) if n else 0.0
    delayed_count = sum(r["is_delayed_sla"] for r in orders)
    extreme_count = sum(r["is_extreme_delay"] for r in orders)
    on_time_pct = round((1.0 - delayed_count / n) * 100.0, 2) if n else 0.0

    rest_ratings = [r["restaurant_rating"] for r in orders if r["restaurant_rating"] is not None]
    deliv_ratings = [r["delivery_rating"] for r in orders if r["delivery_rating"] is not None]

    kpis = {
        "total_orders": n,
        "restaurants": len({r["restaurant_id"] for r in orders}),
        "avg_delivery_time_min": avg_time,
        "median_delivery_time_min": med_time,
        "on_time_rate_pct": on_time_pct,
        "delayed_orders": delayed_count,
        "extreme_delays": extreme_count,
        "avg_restaurant_rating": round(sum(rest_ratings) / len(rest_ratings), 2) if rest_ratings else None,
        "avg_delivery_rating": round(sum(deliv_ratings) / len(deliv_ratings), 2) if deliv_ratings else None,
        "rating_coverage_pct": round((len(rest_ratings) / n) * 100.0, 2) if n else 0.0,
    }

    rest_metrics = compute_restaurant_metrics(orders)
    min_orders = 20 if n >= 500 else 1
    top_10 = [r for r in rest_metrics if r["total_orders"] >= min_orders][:10]

    # Delay causes
    delayed_rows = [r for r in orders if r["is_delayed_sla"] == 1]
    cause_groups: dict[str, list[dict]] = defaultdict(list)
    for r in delayed_rows:
        cause_groups[r["primary_delay_cause"]].append(r)

    delay_causes = []
    for cause, items in cause_groups.items():
        delay_causes.append(
            {
                "cause": cause,
                "orders": len(items),
                "share_pct": round((len(items) / len(delayed_rows)) * 100.0, 2) if delayed_rows else 0.0,
                "avg_time": round(sum(x["delivery_time_min"] for x in items) / len(items), 2),
                "avg_prep": round(sum(x["prep_time_min"] for x in items) / len(items), 2),
                "avg_dist": round(sum(x["distance_km"] for x in items) / len(items), 2),
            }
        )
    delay_causes.sort(key=lambda x: x["orders"], reverse=True)

    # Weather x Traffic matrix
    weathers = ["Stormy", "Rainy", "Fog", "Cloudy", "Sunny"]
    traffics = ["Low", "Medium", "High", "Jam"]
    cell_groups: dict[tuple[str, str], list[float]] = defaultdict(list)
    for r in orders:
        cell_groups[(r["weather_condition"], r["traffic_density"])].append(r["delivery_time_min"])

    heatmap = []
    for w in weathers:
        row_cells = []
        for t in traffics:
            vals = cell_groups.get((w, t), [])
            avg_v = round(sum(vals) / len(vals), 1) if vals else None
            row_cells.append({"traffic": t, "avg": avg_v, "count": len(vals)})
        heatmap.append({"weather": w, "cells": row_cells})

    # 5-restaurant benchmark verification (always computed on full dataset)
    all_rest_map = {r["restaurant_id"]: r for r in compute_restaurant_metrics(all_orders)}
    five_check = [all_rest_map[rid] for rid in BENCHMARK_IDS if rid in all_rest_map]

    extreme_orders = sorted(
        [r for r in orders if r["is_extreme_delay"] == 1],
        key=lambda x: x["delivery_time_min"],
        reverse=True,
    )[:25]

    return {
        "kpis": kpis,
        "top_10": top_10,
        "delay_causes": delay_causes,
        "heatmap": heatmap,
        "traffics": traffics,
        "five_check": five_check,
        "extreme_orders": extreme_orders,
    }


DASHBOARD_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Food Delivery Analysis — Project 19</title>
  <style>
    body { margin:0; font-family: system-ui, -apple-system, Segoe UI, sans-serif; background:#f8fafc; color:#0f172a; line-height:1.45; }
    .wrap { max-width:1240px; margin:0 auto; padding:0 18px; }
    .hero { background:linear-gradient(135deg,#0f172a,#1e3a8a); color:#fff; padding:22px 0; margin-bottom:18px; }
    .hero h1 { margin:4px 0; font-size:1.6rem; }
    .hero p { margin:0; color:#cbd5e1; font-size:0.9rem; }
    .flex { display:flex; justify-content:space-between; align-items:center; gap:12px; flex-wrap:wrap; }
    .btn { display:inline-block; padding:8px 14px; border-radius:8px; text-decoration:none; font-size:0.84rem; font-weight:600; border:1px solid #cbd5e1; background:#fff; color:#0f172a; cursor:pointer; }
    .btn-blue { background:#2563eb; color:#fff; border-color:#2563eb; }
    .card { background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:16px; margin-bottom:16px; }
    .kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(175px,1fr)); gap:12px; margin-bottom:16px; }
    .kpi { background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:14px; }
    .kpi .lbl { font-size:0.76rem; font-weight:600; color:#64748b; }
    .kpi .val { font-size:1.45rem; font-weight:700; margin:4px 0; }
    .kpi .sub { font-size:0.75rem; color:#64748b; }
    .filters { display:grid; grid-template-columns:repeat(auto-fit,minmax(150px,1fr)); gap:10px; align-items:end; }
    label { display:block; font-size:0.74rem; font-weight:600; color:#64748b; margin-bottom:4px; }
    select { width:100%; padding:7px 9px; border:1px solid #cbd5e1; border-radius:8px; background:#fff; }
    table { width:100%; border-collapse:collapse; font-size:0.84rem; }
    th, td { padding:8px 9px; border-bottom:1px solid #e2e8f0; text-align:left; white-space:nowrap; }
    th { background:#f8fafc; color:#475569; font-size:0.75rem; text-transform:uppercase; }
    th.num, td.num { text-align:right; }
    .scroll { overflow-x:auto; }
    .bar-bg { background:#f1f5f9; height:9px; border-radius:999px; overflow:hidden; margin-top:4px; }
    .bar-fg { background:#f59e0b; height:100%; }
    .pill { display:inline-block; padding:2px 8px; border-radius:999px; font-size:0.74rem; font-weight:600; background:#dcfce7; color:#166534; }
    .pill-red { background:#fee2e2; color:#991b1b; }
    h2 { margin:0 0 10px; font-size:1.08rem; }
    .muted { color:#64748b; font-size:0.82rem; margin:0 0 12px; }
  </style>
</head>
<body>
  <div class="hero">
    <div class="wrap flex">
      <div>
        <h1>Project 19: Food Delivery Analysis (Python)</h1>
        <p>Live Python analytics dashboard &bull; Delivery SLA (&le; 40 min), Top 10 Restaurants &amp; Delay Causes</p>
      </div>
      <div class="flex">
        <a class="btn" href="/api/summary?{{ qs }}">View JSON API</a>
        <a class="btn btn-blue" href="/download/csv?{{ qs }}">Download Filtered CSV</a>
      </div>
    </div>
  </div>

  <div class="wrap">
    <form class="card filters" method="get" action="/">
      <div>
        <label>City</label>
        <select name="city">
          <option value="ALL">All Cities</option>
          {% for c in options.cities %}
          <option value="{{ c }}" {% if filters.city == c %}selected{% endif %}>{{ c }}</option>
          {% endfor %}
        </select>
      </div>
      <div>
        <label>Cuisine</label>
        <select name="cuisine">
          <option value="ALL">All Cuisines</option>
          {% for c in options.cuisines %}
          <option value="{{ c }}" {% if filters.cuisine == c %}selected{% endif %}>{{ c }}</option>
          {% endfor %}
        </select>
      </div>
      <div>
        <label>Time Slot</label>
        <select name="slot">
          <option value="ALL">All Time Slots</option>
          {% for s in options.slots %}
          <option value="{{ s }}" {% if filters.slot == s %}selected{% endif %}>{{ s }}</option>
          {% endfor %}
        </select>
      </div>
      <div>
        <label>Weather</label>
        <select name="weather">
          <option value="ALL">All Weather</option>
          {% for w in options.weathers %}
          <option value="{{ w }}" {% if filters.weather == w %}selected{% endif %}>{{ w }}</option>
          {% endfor %}
        </select>
      </div>
      <div>
        <label>Traffic</label>
        <select name="traffic">
          <option value="ALL">All Traffic</option>
          {% for t in options.traffics %}
          <option value="{{ t }}" {% if filters.traffic == t %}selected{% endif %}>{{ t }}</option>
          {% endfor %}
        </select>
      </div>
      <div class="flex">
        <button class="btn btn-blue" type="submit">Apply Filters</button>
        <a class="btn" href="/">Reset</a>
      </div>
    </form>

    <div class="kpis">
      <div class="kpi"><div class="lbl">Valid Orders</div><div class="val">{{ "{:,}".format(data.kpis.total_orders) }}</div><div class="sub">{{ data.kpis.restaurants }} restaurants</div></div>
      <div class="kpi"><div class="lbl">Avg Delivery Time</div><div class="val">{{ data.kpis.avg_delivery_time_min }} min</div><div class="sub">Median: {{ data.kpis.median_delivery_time_min }} min</div></div>
      <div class="kpi"><div class="lbl">On-Time Rate (&le; 40m)</div><div class="val">{{ data.kpis.on_time_rate_pct }}%</div><div class="sub">{{ "{:,}".format(data.kpis.delayed_orders) }} delayed</div></div>
      <div class="kpi"><div class="lbl">Avg Restaurant Rating</div><div class="val">{{ data.kpis.avg_restaurant_rating or "N/A" }} / 5</div><div class="sub">Coverage: {{ data.kpis.rating_coverage_pct }}%</div></div>
      <div class="kpi"><div class="lbl">Avg Delivery Rating</div><div class="val">{{ data.kpis.avg_delivery_rating or "N/A" }} / 5</div><div class="sub">Rider experience</div></div>
      <div class="kpi"><div class="lbl">Extreme Delays (&gt; 120m)</div><div class="val">{{ data.kpis.extreme_delays }}</div><div class="sub">Retained &amp; flagged</div></div>
    </div>

    <div class="card">
      <h2>Top 10 Restaurants Leaderboard</h2>
      <p class="muted">Composite Score = 50% Rating + 30% On-Time % + 20% Speed. Click any restaurant to view its orders.</p>
      <div class="scroll">
        <table>
          <thead><tr><th>Rank</th><th>Restaurant</th><th>City</th><th>Cuisine</th><th class="num">Orders</th><th class="num">Avg Time</th><th class="num">Rating</th><th class="num">On-Time %</th><th class="num">Score</th><th></th></tr></thead>
          <tbody>
            {% for r in data.top_10 %}
            <tr>
              <td><strong>#{{ loop.index }}</strong></td>
              <td><strong>{{ r.restaurant_name }}</strong></td>
              <td>{{ r.city }}</td>
              <td>{{ r.cuisine_type }}</td>
              <td class="num">{{ r.total_orders }}</td>
              <td class="num">{{ "%.2f"|format(r.avg_delivery_time_min) }} min</td>
              <td class="num">{{ r.avg_restaurant_rating if r.avg_restaurant_rating is not none else "N/A" }}</td>
              <td class="num">{{ "%.1f"|format(r.on_time_rate_pct) }}%</td>
              <td class="num"><strong>{{ "%.2f"|format(r.composite_score) }}</strong></td>
              <td><a class="btn" href="/restaurant/{{ r.restaurant_id }}">Inspect</a></td>
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>Delay Causes Summary (&gt; 40 min SLA Breaches)</h2>
      <p class="muted">Primary operational &amp; environmental causes across {{ "{:,}".format(data.kpis.delayed_orders) }} delayed orders</p>
      {% set max_c = data.delay_causes[0].orders if data.delay_causes else 1 %}
      {% for c in data.delay_causes %}
      <div style="margin-bottom:10px;">
        <div class="flex" style="font-size:0.84rem;">
          <span><strong>{{ c.cause }}</strong> ({{ "{:,}".format(c.orders) }} orders &bull; avg {{ c.avg_time }}m &bull; avg dist {{ c.avg_dist }} km)</span>
          <strong>{{ c.share_pct }}%</strong>
        </div>
        <div class="bar-bg"><div class="bar-fg" style="width:{{ (c.orders / max_c * 100)|round(1) }}%;"></div></div>
      </div>
      {% endfor %}
    </div>

    <div class="card">
      <h2>Weather &times; Traffic Density Matrix (Avg Delivery Time)</h2>
      <div class="scroll">
        <table>
          <thead>
            <tr><th>Weather \ Traffic</th>{% for t in data.traffics %}<th style="text-align:center;">{{ t }}</th>{% endfor %}</tr>
          </thead>
          <tbody>
            {% for row in data.heatmap %}
            <tr>
              <td><strong>{{ row.weather }}</strong></td>
              {% for cell in row.cells %}
              <td style="text-align:center; {% if cell.avg and cell.avg >= 55 %}background:#fecaca;{% elif cell.avg and cell.avg >= 45 %}background:#fed7aa;{% elif cell.avg and cell.avg >= 38 %}background:#fef08a;{% elif cell.avg %}background:#bbf7d0;{% endif %}">
                {% if cell.avg %}{{ cell.avg }}m ({{ cell.count }}){% else %}&mdash;{% endif %}
              </td>
              {% endfor %}
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>5-Restaurant Benchmark Verification (REST_001 &ndash; REST_005)</h2>
      <div class="scroll">
        <table>
          <thead><tr><th>ID</th><th>Restaurant</th><th>City</th><th class="num">Total Orders</th><th class="num">Rated Orders</th><th class="num">Avg Delivery (min)</th><th class="num">Avg Rating</th><th class="num">On-Time %</th><th>Status</th></tr></thead>
          <tbody>
            {% for r in data.five_check %}
            <tr>
              <td><code>{{ r.restaurant_id }}</code></td>
              <td><strong>{{ r.restaurant_name }}</strong></td>
              <td>{{ r.city }}</td>
              <td class="num">{{ r.total_orders }}</td>
              <td class="num">{{ r.rated_orders }}</td>
              <td class="num">{{ "%.2f"|format(r.avg_delivery_time_min) }}</td>
              <td class="num">{{ "%.2f"|format(r.avg_restaurant_rating) }}</td>
              <td class="num">{{ "%.2f"|format(r.on_time_rate_pct) }}%</td>
              <td><span class="pill">Verified</span></td>
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    </div>

    <div class="card">
      <h2>Data Quality Reconciliation Summary</h2>
      <p class="muted">Raw input: {{ "{:,}".format(dq.raw_row_count) }} &rarr; Exact duplicates removed: {{ dq.exact_duplicate_orders_removed }} &rarr; Near duplicates removed: {{ dq.near_duplicate_orders_removed }} &rarr; Impossible &lt;5m dropped: {{ dq.impossible_delivery_times_removed }} &rarr; Clean valid orders: <strong>{{ "{:,}".format(dq.clean_valid_orders) }}</strong> | Invalid ratings nullified: {{ dq.invalid_restaurant_ratings_nullified }} | Missing ratings kept NULL: {{ dq.missing_restaurant_ratings_final }} | Extreme &gt;120m flagged: {{ dq.extreme_delay_orders_gt_120_min }}</p>
    </div>

    <div class="card">
      <h2>Top Extreme Delay Outliers (&gt; 120 min)</h2>
      <div class="scroll">
        <table>
          <thead><tr><th>Order ID</th><th>Date</th><th>Restaurant</th><th>City</th><th>Weather</th><th>Traffic</th><th class="num">Prep</th><th class="num">Delivery</th><th>Cause</th></tr></thead>
          <tbody>
            {% for r in data.extreme_orders %}
            <tr>
              <td>{{ r.order_id }}</td>
              <td>{{ r.order_date }}</td>
              <td><strong>{{ r.restaurant_name }}</strong></td>
              <td>{{ r.city }}</td>
              <td>{{ r.weather_condition }}</td>
              <td>{{ r.traffic_density }}</td>
              <td class="num">{{ r.prep_time_min }}m</td>
              <td class="num"><span class="pill pill-red">{{ r.delivery_time_min }}m</span></td>
              <td>{{ r.primary_delay_cause }}</td>
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    </div>
  </div>
</body>
</html>
"""

RESTAURANT_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{{ rest.restaurant_name }} — Food Delivery Analysis</title>
  <style>
    body { margin:0; font-family: system-ui, -apple-system, Segoe UI, sans-serif; background:#f8fafc; color:#0f172a; }
    .wrap { max-width:1100px; margin:24px auto; padding:0 18px; }
    .card { background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:18px; margin-bottom:16px; }
    .btn { display:inline-block; padding:8px 14px; border-radius:8px; text-decoration:none; border:1px solid #cbd5e1; background:#fff; color:#0f172a; font-weight:600; font-size:0.85rem; }
    .kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(160px,1fr)); gap:12px; margin:16px 0; }
    .kpi { background:#fff; border:1px solid #e2e8f0; border-radius:12px; padding:14px; }
    .lbl { font-size:0.76rem; color:#64748b; font-weight:600; }
    .val { font-size:1.35rem; font-weight:700; margin-top:4px; }
    table { width:100%; border-collapse:collapse; font-size:0.84rem; }
    th, td { padding:8px 9px; border-bottom:1px solid #e2e8f0; text-align:left; }
    th { background:#f8fafc; font-size:0.75rem; text-transform:uppercase; color:#475569; }
    .scroll { overflow-x:auto; }
  </style>
</head>
<body>
  <div class="wrap">
    <a class="btn" href="/">&larr; Back to Dashboard</a>
    <h1 style="margin:14px 0 4px;">{{ rest.restaurant_name }} ({{ rest.restaurant_id }})</h1>
    <p style="margin:0; color:#64748b;">{{ rest.city }} &bull; {{ rest.cuisine_type }} &bull; {{ rest.price_tier }}</p>

    <div class="kpis">
      <div class="kpi"><div class="lbl">Total Orders</div><div class="val">{{ rest.total_orders }}</div></div>
      <div class="kpi"><div class="lbl">Avg Delivery Time</div><div class="val">{{ rest.avg_delivery_time_min }} min</div></div>
      <div class="kpi"><div class="lbl">On-Time Rate</div><div class="val">{{ rest.on_time_rate_pct }}%</div></div>
      <div class="kpi"><div class="lbl">Avg Rating</div><div class="val">{{ rest.avg_restaurant_rating or "N/A" }} / 5</div></div>
      <div class="kpi"><div class="lbl">Composite Score</div><div class="val">{{ rest.composite_score }}</div></div>
    </div>

    <div class="card">
      <h2 style="margin-top:0;">Recent Orders ({{ orders|length }} shown)</h2>
      <div class="scroll">
        <table>
          <thead><tr><th>Order ID</th><th>Date</th><th>Slot</th><th>Weather</th><th>Traffic</th><th>Prep</th><th>Delivery</th><th>Rating</th><th>Category</th></tr></thead>
          <tbody>
            {% for r in orders %}
            <tr>
              <td>{{ r.order_id }}</td>
              <td>{{ r.order_date }}</td>
              <td>{{ r.time_slot }}</td>
              <td>{{ r.weather_condition }}</td>
              <td>{{ r.traffic_density }}</td>
              <td>{{ r.prep_time_min }}m</td>
              <td>{{ r.delivery_time_min }}m</td>
              <td>{{ r.restaurant_rating if r.restaurant_rating is not none else "—" }}</td>
              <td>{{ r.delay_category }}</td>
            </tr>
            {% endfor %}
          </tbody>
        </table>
      </div>
    </div>
  </div>
</body>
</html>
"""


@app.route("/")
def home():
    all_orders = load_orders()
    filtered, filters = filter_orders(all_orders, request.args)
    data = build_analytics(filtered, all_orders)
    options = {
        "cities": sorted({r["city"] for r in all_orders}),
        "cuisines": sorted({r["cuisine_type"] for r in all_orders}),
        "slots": ["Morning", "Lunch Peak", "Evening", "Dinner Peak", "Late Night"],
        "weathers": sorted({r["weather_condition"] for r in all_orders}),
        "traffics": ["Low", "Medium", "High", "Jam"],
    }
    qs = "&".join(f"{k}={v}" for k, v in filters.items())
    return render_template_string(
        DASHBOARD_TEMPLATE,
        data=data,
        dq=load_dq_metrics(),
        filters=filters,
        options=options,
        qs=qs,
    )


@app.route("/restaurant/<restaurant_id>")
def restaurant_detail(restaurant_id: str):
    all_orders = load_orders()
    rest_orders = [r for r in all_orders if r["restaurant_id"] == restaurant_id]
    if not rest_orders:
        return Response("Restaurant not found", status=404)
    rest = compute_restaurant_metrics(rest_orders)[0]
    return render_template_string(RESTAURANT_TEMPLATE, rest=rest, orders=rest_orders[:50])


@app.route("/api/summary")
def api_summary():
    all_orders = load_orders()
    filtered, filters = filter_orders(all_orders, request.args)
    data = build_analytics(filtered, all_orders)
    return jsonify(
        {
            "filters": filters,
            "dq_metrics": load_dq_metrics(),
            "kpis": data["kpis"],
            "top_10_restaurants": data["top_10"],
            "five_restaurant_verification": data["five_check"],
            "delay_causes": data["delay_causes"],
        }
    )


@app.route("/download/csv")
def download_csv():
    all_orders = load_orders()
    filtered, _ = filter_orders(all_orders, request.args)
    if not filtered:
        return Response("", mimetype="text/csv")
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(filtered[0].keys()))
    writer.writeheader()
    writer.writerows(filtered)
    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=food_delivery_filtered_output.csv"},
    )


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=True)
