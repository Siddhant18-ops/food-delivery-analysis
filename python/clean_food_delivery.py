"""
Clean and validate the raw Food Delivery dataset for Project 19.

Handles key test cases:
  1. Exact duplicate order_id rows and near-duplicate orders
  2. Missing and out-of-range ratings (< 1.0 or > 5.0)
  3. Impossible delivery times (< 5 min) and extreme long delivery times (> 120 min)
  4. Whitespace and casing standardization

Outputs:
  - data/processed/food_delivery_clean.csv (ready for Oracle STG_FOOD_DELIVERY_CLEAN)
  - reports/dq_metrics.json
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

SLA_THRESHOLD_MIN = 40.0
EXTREME_DELAY_MIN = 120.0
MIN_VALID_DELIVERY_MIN = 5.0


def classify_delay(delivery_min: float) -> str:
    if delivery_min <= SLA_THRESHOLD_MIN:
        return "On Time"
    if delivery_min <= 60.0:
        return "Moderate Delay"
    if delivery_min <= EXTREME_DELAY_MIN:
        return "High Delay"
    return "Extreme Outlier"


def infer_primary_delay_cause(row: pd.Series) -> str:
    if row["delivery_time_min"] <= SLA_THRESHOLD_MIN:
        return "On Time"
    if row["weather_condition"] in {"Stormy", "Rainy", "Fog"} and row["traffic_density"] != "Jam":
        return "Severe Weather"
    if row["traffic_density"] in {"Jam", "High"}:
        return "Traffic Congestion"
    if row["distance_km"] >= 10.0:
        return "Long Distance"
    if row["multiple_deliveries"] >= 2:
        return "Batched Deliveries"
    if row["prep_time_min"] >= 16.0:
        return "Kitchen Prep Delay"
    if row["time_slot"] in {"Lunch Peak", "Dinner Peak"}:
        return "Peak Hour Load"
    return "Operational / Other"


def clean_dataset(raw_path: Path, out_path: Path, metrics_path: Path) -> pd.DataFrame:
    df = pd.read_csv(raw_path)
    raw_count = len(df)

    # 1. Standardize text columns
    text_cols = [
        "restaurant_name",
        "city",
        "zone_area",
        "cuisine_type",
        "price_tier",
        "vehicle_type",
        "time_slot",
        "weather_condition",
        "traffic_density",
        "is_festival",
    ]
    for col in text_cols:
        df[col] = df[col].astype(str).str.strip()

    for col in ["weather_condition", "traffic_density", "is_festival"]:
        df[col] = df[col].str.title()

    # 2. Deduplication: exact order_id, then near-duplicates
    df = df.sort_values("order_id").reset_index(drop=True)
    exact_dups = int(df.duplicated(subset=["order_id"], keep="first").sum())
    df = df.drop_duplicates(subset=["order_id"], keep="first").copy()

    near_dups = int(df.duplicated(subset=["customer_id", "restaurant_id", "order_timestamp"], keep="first").sum())
    df = df.drop_duplicates(subset=["customer_id", "restaurant_id", "order_timestamp"], keep="first").copy()

    # 3. Delivery time validation
    df["delivery_time_min"] = pd.to_numeric(df["delivery_time_min"], errors="coerce")
    invalid_delivery_mask = df["delivery_time_min"].isna() | (df["delivery_time_min"] < MIN_VALID_DELIVERY_MIN)
    impossible_delivery_count = int(invalid_delivery_mask.sum())
    df = df[~invalid_delivery_mask].copy()

    # 4. Rating validation (coerce invalid values to NaN; do not impute with 0)
    for rcol in ["restaurant_rating", "delivery_rating"]:
        df[rcol] = pd.to_numeric(df[rcol], errors="coerce")

    invalid_rest_ratings = int(((df["restaurant_rating"] < 1.0) | (df["restaurant_rating"] > 5.0)).sum())
    invalid_deliv_ratings = int(((df["delivery_rating"] < 1.0) | (df["delivery_rating"] > 5.0)).sum())

    df.loc[(df["restaurant_rating"] < 1.0) | (df["restaurant_rating"] > 5.0), "restaurant_rating"] = np.nan
    df.loc[(df["delivery_rating"] < 1.0) | (df["delivery_rating"] > 5.0), "delivery_rating"] = np.nan

    missing_rest_ratings = int(df["restaurant_rating"].isna().sum())
    missing_deliv_ratings = int(df["delivery_rating"].isna().sum())

    # 5. Derived columns matching Oracle STG_FOOD_DELIVERY_CLEAN
    df["order_date"] = pd.to_datetime(df["order_timestamp"]).dt.strftime("%Y-%m-%d")
    df["is_delayed_sla"] = (df["delivery_time_min"] > SLA_THRESHOLD_MIN).astype(int)
    df["is_extreme_delay"] = (df["delivery_time_min"] > EXTREME_DELAY_MIN).astype(int)
    df["delay_category"] = df["delivery_time_min"].apply(classify_delay)
    df["primary_delay_cause"] = df.apply(infer_primary_delay_cause, axis=1)
    df["was_rating_missing"] = df["restaurant_rating"].isna().astype(int)

    extreme_delay_count = int(df["is_extreme_delay"].sum())

    ordered_cols = [
        "order_id",
        "customer_id",
        "restaurant_id",
        "restaurant_name",
        "city",
        "zone_area",
        "cuisine_type",
        "price_tier",
        "partner_id",
        "partner_age",
        "partner_base_rating",
        "vehicle_type",
        "order_timestamp",
        "pickup_timestamp",
        "delivery_timestamp",
        "order_date",
        "time_slot",
        "weather_condition",
        "traffic_density",
        "is_festival",
        "multiple_deliveries",
        "distance_km",
        "prep_time_min",
        "delivery_time_min",
        "order_amount",
        "restaurant_rating",
        "delivery_rating",
        "is_delayed_sla",
        "is_extreme_delay",
        "delay_category",
        "primary_delay_cause",
        "was_rating_missing",
    ]
    df = df[ordered_cols].sort_values(["order_timestamp", "order_id"]).reset_index(drop=True)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)

    metrics = {
        "raw_row_count": raw_count,
        "exact_duplicate_orders_removed": exact_dups,
        "near_duplicate_orders_removed": near_dups,
        "impossible_delivery_times_removed": impossible_delivery_count,
        "clean_valid_orders": len(df),
        "invalid_restaurant_ratings_nullified": invalid_rest_ratings,
        "invalid_delivery_ratings_nullified": invalid_deliv_ratings,
        "missing_restaurant_ratings_final": missing_rest_ratings,
        "missing_delivery_ratings_final": missing_deliv_ratings,
        "extreme_delay_orders_gt_120_min": extreme_delay_count,
        "delayed_sla_orders_gt_40_min": int(df["is_delayed_sla"].sum()),
    }
    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    print("Cleaning complete:")
    for k, v in metrics.items():
        print(f"  {k}: {v}")

    return df


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    clean_dataset(
        raw_path=root / "data" / "raw" / "food_delivery_raw.csv",
        out_path=root / "data" / "processed" / "food_delivery_clean.csv",
        metrics_path=root / "reports" / "dq_metrics.json",
    )
