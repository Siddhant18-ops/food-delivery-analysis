"""
Verify acceptance criteria and generate analytical summaries for Project 19:
  1. Verify average delivery time & rating for 5 benchmark restaurants (REST_001..REST_005)
     and cross-check aggregate AVG vs manual row-by-row sum/count.
  2. Compute Top 10 Restaurants by Composite Performance Score (min 20 orders).
  3. Summarize primary delay causes and environmental/operational drivers.

Outputs:
  - data/processed/restaurant_summary.csv
  - reports/verification_results.json
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

BENCHMARK_RESTAURANT_IDS = ["REST_001", "REST_002", "REST_003", "REST_004", "REST_005"]
MIN_ORDERS_FOR_RANKING = 20


def run_verification(clean_path: Path, summary_out: Path, report_out: Path) -> None:
    df = pd.read_csv(clean_path)

    # 1. Restaurant-level metrics
    rest_agg = (
        df.groupby(["restaurant_id", "restaurant_name", "city", "cuisine_type", "price_tier"], as_index=False)
        .agg(
            total_orders=("order_id", "count"),
            avg_delivery_time_min=("delivery_time_min", "mean"),
            median_delivery_time_min=("delivery_time_min", "median"),
            avg_prep_time_min=("prep_time_min", "mean"),
            avg_restaurant_rating=("restaurant_rating", "mean"),
            avg_delivery_rating=("delivery_rating", "mean"),
            rated_orders=("restaurant_rating", "count"),
            delayed_orders=("is_delayed_sla", "sum"),
            extreme_delay_orders=("is_extreme_delay", "sum"),
            total_revenue=("order_amount", "sum"),
        )
    )

    rest_agg["on_time_rate_pct"] = ((1 - rest_agg["delayed_orders"] / rest_agg["total_orders"]) * 100).round(2)
    rest_agg["delayed_rate_pct"] = ((rest_agg["delayed_orders"] / rest_agg["total_orders"]) * 100).round(2)
    rest_agg["rating_coverage_pct"] = ((rest_agg["rated_orders"] / rest_agg["total_orders"]) * 100).round(2)

    rest_agg["composite_score"] = (
        0.50 * (rest_agg["avg_restaurant_rating"].fillna(0) / 5.0 * 100.0)
        + 0.30 * rest_agg["on_time_rate_pct"]
        + 0.20 * (100.0 - rest_agg["avg_delivery_time_min"]).clip(lower=0.0)
    ).round(2)

    for col in [
        "avg_delivery_time_min",
        "median_delivery_time_min",
        "avg_prep_time_min",
        "avg_restaurant_rating",
        "avg_delivery_rating",
        "total_revenue",
    ]:
        rest_agg[col] = rest_agg[col].round(2)

    rest_agg = rest_agg.sort_values("composite_score", ascending=False).reset_index(drop=True)
    summary_out.parent.mkdir(parents=True, exist_ok=True)
    rest_agg.to_csv(summary_out, index=False)

    # 2. Verify 5 benchmark restaurants explicitly (sum / count check)
    five_checks = []
    for rid in BENCHMARK_RESTAURANT_IDS:
        sub = df[df["restaurant_id"] == rid]
        manual_avg_deliv = round(float(sub["delivery_time_min"].sum() / len(sub)), 2)
        valid_ratings = sub["restaurant_rating"].dropna()
        manual_avg_rating = round(float(valid_ratings.sum() / len(valid_ratings)), 2)

        agg_row = rest_agg[rest_agg["restaurant_id"] == rid].iloc[0]
        assert abs(manual_avg_deliv - float(agg_row["avg_delivery_time_min"])) < 1e-9
        assert abs(manual_avg_rating - float(agg_row["avg_restaurant_rating"])) < 1e-9

        five_checks.append(
            {
                "restaurant_id": rid,
                "restaurant_name": str(agg_row["restaurant_name"]),
                "city": str(agg_row["city"]),
                "total_orders": int(len(sub)),
                "rated_orders": int(len(valid_ratings)),
                "avg_delivery_time_min": manual_avg_deliv,
                "avg_restaurant_rating": manual_avg_rating,
                "on_time_rate_pct": float(agg_row["on_time_rate_pct"]),
                "verified_match": True,
            }
        )

    # 3. Top 10 restaurants
    eligible = rest_agg[rest_agg["total_orders"] >= MIN_ORDERS_FOR_RANKING].copy()
    eligible["rank"] = range(1, len(eligible) + 1)
    top_10 = eligible.head(10)[
        [
            "rank",
            "restaurant_id",
            "restaurant_name",
            "city",
            "cuisine_type",
            "total_orders",
            "avg_delivery_time_min",
            "avg_restaurant_rating",
            "on_time_rate_pct",
            "composite_score",
        ]
    ].to_dict(orient="records")

    # 4. Delay causes summary
    delayed_df = df[df["is_delayed_sla"] == 1]
    delay_causes = (
        delayed_df.groupby("primary_delay_cause", as_index=False)
        .agg(
            delayed_orders=("order_id", "count"),
            avg_delivery_time_min=("delivery_time_min", "mean"),
            avg_prep_time_min=("prep_time_min", "mean"),
            avg_distance_km=("distance_km", "mean"),
        )
        .sort_values("delayed_orders", ascending=False)
    )
    delay_causes["share_of_delays_pct"] = (delay_causes["delayed_orders"] / len(delayed_df) * 100).round(2)
    for col in ["avg_delivery_time_min", "avg_prep_time_min", "avg_distance_km"]:
        delay_causes[col] = delay_causes[col].round(2)

    # Weather & traffic breakdowns
    weather_summary = (
        df.groupby("weather_condition", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_delivery_time_min=("delivery_time_min", "mean"),
            delayed_rate_pct=("is_delayed_sla", lambda s: round(float(s.mean() * 100), 2)),
        )
        .sort_values("avg_delivery_time_min", ascending=False)
    )
    weather_summary["avg_delivery_time_min"] = weather_summary["avg_delivery_time_min"].round(2)

    traffic_summary = (
        df.groupby("traffic_density", as_index=False)
        .agg(
            orders=("order_id", "count"),
            avg_delivery_time_min=("delivery_time_min", "mean"),
            delayed_rate_pct=("is_delayed_sla", lambda s: round(float(s.mean() * 100), 2)),
        )
        .sort_values("avg_delivery_time_min", ascending=False)
    )
    traffic_summary["avg_delivery_time_min"] = traffic_summary["avg_delivery_time_min"].round(2)

    payload = {
        "overall_kpis": {
            "total_clean_orders": int(len(df)),
            "unique_restaurants": int(df["restaurant_id"].nunique()),
            "unique_partners": int(df["partner_id"].nunique()),
            "avg_delivery_time_min": round(float(df["delivery_time_min"].mean()), 2),
            "median_delivery_time_min": round(float(df["delivery_time_min"].median()), 2),
            "on_time_rate_pct": round(float((1 - df["is_delayed_sla"].mean()) * 100), 2),
            "delayed_rate_pct": round(float(df["is_delayed_sla"].mean() * 100), 2),
            "avg_restaurant_rating": round(float(df["restaurant_rating"].mean()), 2),
            "avg_delivery_rating": round(float(df["delivery_rating"].mean()), 2),
            "rating_coverage_pct": round(float(df["restaurant_rating"].notna().mean() * 100), 2),
            "extreme_delay_count": int(df["is_extreme_delay"].sum()),
        },
        "five_restaurant_verification": five_checks,
        "top_10_restaurants": top_10,
        "delay_causes_summary": delay_causes.to_dict(orient="records"),
        "weather_impact": weather_summary.to_dict(orient="records"),
        "traffic_impact": traffic_summary.to_dict(orient="records"),
    }

    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Verification complete. Report saved to {report_out}")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    run_verification(
        clean_path=root / "data" / "processed" / "food_delivery_clean.csv",
        summary_out=root / "data" / "processed" / "restaurant_summary.csv",
        report_out=root / "reports" / "verification_results.json",
    )
