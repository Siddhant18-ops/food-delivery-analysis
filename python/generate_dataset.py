"""
Generate a realistic synthetic Food Delivery dataset with intentional
data-quality test cases for Project 19:
  1. Duplicate orders (exact order_id duplicates + near-duplicates)
  2. Missing and invalid ratings (NaN, 0, -1, 6.5)
  3. Very long delivery times (> 120 min outliers) and impossible durations (<= 0)
  4. Formatting inconsistencies (extra whitespace, mixed case)

Output: data/raw/food_delivery_raw.csv
"""

from __future__ import annotations

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
NUM_UNIQUE_ORDERS = 6000
NUM_EXACT_DUPLICATES = 85
NUM_NEAR_DUPLICATES = 35

RESTAURANTS = [
    ("REST_001", "Spice Route Kitchen", "Bengaluru", "Indiranagar", "North Indian", "Mid-Range", 11.0, 4.6),
    ("REST_002", "Namma Dosa House", "Bengaluru", "Koramangala", "South Indian", "Budget", 7.5, 4.7),
    ("REST_003", "Wok & Roll Express", "Bengaluru", "Whitefield", "Chinese", "Mid-Range", 12.5, 4.2),
    ("REST_004", "Pizza Craft Studio", "Bengaluru", "HSR Layout", "Italian", "Premium", 14.0, 4.5),
    ("REST_005", "Coastal Curry Co.", "Bengaluru", "Jayanagar", "Seafood", "Premium", 15.0, 4.4),
    ("REST_006", "Bombay Burger Club", "Mumbai", "Bandra", "Fast Food", "Mid-Range", 9.0, 4.6),
    ("REST_007", "Marine Drive Biryani", "Mumbai", "Colaba", "North Indian", "Mid-Range", 13.0, 4.3),
    ("REST_008", "Powai Pasta Bar", "Mumbai", "Powai", "Italian", "Premium", 13.5, 4.5),
    ("REST_009", "Juhu Street Chaat", "Mumbai", "Juhu", "Street Food", "Budget", 6.5, 4.4),
    ("REST_010", "Malabar Coast Grill", "Mumbai", "Andheri", "Seafood", "Premium", 14.5, 4.1),
    ("REST_011", "Saffron Tandoor", "Mumbai", "Lower Parel", "North Indian", "Premium", 12.0, 4.8),
    ("REST_012", "Dragon Bowl", "Mumbai", "Malad", "Chinese", "Budget", 10.0, 3.9),
    ("REST_013", "Capital Kebab House", "Delhi", "Connaught Place", "North Indian", "Mid-Range", 11.5, 4.6),
    ("REST_014", "Saket Sushi & Ramen", "Delhi", "Saket", "Asian", "Premium", 16.0, 4.7),
    ("REST_015", "Hauz Khas Bistro", "Delhi", "Hauz Khas", "Italian", "Mid-Range", 12.0, 4.3),
    ("REST_016", "Old Delhi Parathas", "Delhi", "Chandni Chowk", "North Indian", "Budget", 8.0, 4.5),
    ("REST_017", "Gurgaon Grill Works", "Delhi", "Cyber Hub", "Fast Food", "Mid-Range", 10.5, 4.0),
    ("REST_018", "Nizam's Royal Biryani", "Hyderabad", "Banjara Hills", "North Indian", "Mid-Range", 12.0, 4.8),
    ("REST_019", "Jubilee Dosa Corner", "Hyderabad", "Jubilee Hills", "South Indian", "Budget", 7.0, 4.6),
    ("REST_020", "Gachibowli Noodle Hub", "Hyderabad", "Gachibowli", "Chinese", "Mid-Range", 11.0, 4.1),
    ("REST_021", "Charminar Kebabs", "Hyderabad", "Madhapur", "North Indian", "Budget", 9.5, 4.4),
    ("REST_022", "Deccan Spice Lounge", "Hyderabad", "Kondapur", "South Indian", "Premium", 13.5, 4.2),
    ("REST_023", "Koregaon Crust", "Pune", "Koregaon Park", "Italian", "Premium", 13.0, 4.6),
    ("REST_024", "FC Road Fast Bites", "Pune", "Shivajinagar", "Fast Food", "Budget", 7.5, 4.3),
    ("REST_025", "Baner Bowl Co.", "Pune", "Baner", "Asian", "Mid-Range", 11.5, 4.5),
    ("REST_026", "Viman Nagar Thali", "Pune", "Viman Nagar", "North Indian", "Budget", 9.0, 4.2),
    ("REST_027", "Kothrud Filter Cafe", "Pune", "Kothrud", "South Indian", "Budget", 6.5, 4.7),
    ("REST_028", "Aundh Smokehouse", "Pune", "Aundh", "Fast Food", "Premium", 14.0, 4.0),
    ("REST_029", "MG Road Momo Spot", "Bengaluru", "MG Road", "Chinese", "Budget", 8.5, 4.4),
    ("REST_030", "Bellandur Bakehouse", "Bengaluru", "Bellandur", "Italian", "Mid-Range", 12.5, 3.8),
    ("REST_031", "Thane Tiffin Express", "Mumbai", "Thane", "South Indian", "Budget", 8.0, 4.1),
    ("REST_032", "Dwarka Spice Box", "Delhi", "Dwarka", "North Indian", "Budget", 10.0, 3.9),
    ("REST_033", "Rohini Roll Factory", "Delhi", "Rohini", "Fast Food", "Budget", 9.0, 4.2),
    ("REST_034", "Secunderabad Meals", "Hyderabad", "Secunderabad", "South Indian", "Budget", 8.5, 4.5),
    ("REST_035", "Hinjewadi Healthy Bowls", "Pune", "Hinjewadi", "Asian", "Mid-Range", 11.0, 4.3),
]

WEATHERS = ["Sunny", "Cloudy", "Rainy", "Stormy", "Fog"]
WEATHER_WEIGHTS = [0.42, 0.25, 0.18, 0.08, 0.07]
WEATHER_PENALTY = {"Sunny": 0.0, "Cloudy": 2.0, "Rainy": 8.5, "Stormy": 15.0, "Fog": 7.0}

TRAFFICS = ["Low", "Medium", "High", "Jam"]
TRAFFIC_PENALTY = {"Low": 0.0, "Medium": 4.5, "High": 10.5, "Jam": 17.5}

VEHICLES = ["Motorcycle", "Scooter", "Electric Scooter", "Bicycle"]
VEHICLE_WEIGHTS = [0.45, 0.32, 0.15, 0.08]
VEHICLE_SPEED_KM_PER_MIN = {
    "Motorcycle": 0.45,
    "Scooter": 0.40,
    "Electric Scooter": 0.38,
    "Bicycle": 0.24,
}


def clamp(val: float, low: float, high: float) -> float:
    return max(low, min(high, val))


def get_time_slot(hour: int) -> str:
    if 7 <= hour < 11:
        return "Morning"
    if 11 <= hour < 15:
        return "Lunch Peak"
    if 15 <= hour < 19:
        return "Evening"
    if 19 <= hour < 23:
        return "Dinner Peak"
    return "Late Night"


def main() -> None:
    rng = random.Random(SEED)
    root = Path(__file__).resolve().parent.parent
    out_path = root / "data" / "raw" / "food_delivery_raw.csv"
    out_path.parent.mkdir(parents=True, exist_ok=True)

    partners = []
    for i in range(1, 151):
        pid = f"DP_{i:03d}"
        age = rng.randint(20, 46)
        base_rating = round(clamp(rng.gauss(4.45, 0.32), 3.4, 5.0), 2)
        vehicle = rng.choices(VEHICLES, weights=VEHICLE_WEIGHTS, k=1)[0]
        partners.append((pid, age, base_rating, vehicle))

    start_date = datetime(2026, 7, 1, 0, 0, 0)
    rows: list[dict[str, object]] = []

    hour_choices = list(range(8, 24))
    hour_weights = [2, 3, 4, 8, 12, 13, 9, 5, 4, 5, 8, 13, 15, 14, 9, 4]

    for idx in range(1, NUM_UNIQUE_ORDERS + 1):
        order_id = f"ORD_{idx:05d}"
        customer_id = f"CUST_{rng.randint(1, 2200):04d}"
        rest = rng.choice(RESTAURANTS)
        rest_id, rest_name, city, zone, cuisine, price_tier, base_prep, base_rest_rating = rest

        partner_id, partner_age, partner_base_rating, vehicle = rng.choice(partners)

        day_offset = rng.randint(0, 89)
        hour = rng.choices(hour_choices, weights=hour_weights, k=1)[0]
        minute = rng.randint(0, 59)
        second = rng.randint(0, 59)
        order_dt = start_date + timedelta(days=day_offset, hours=hour, minutes=minute, seconds=second)
        time_slot = get_time_slot(hour)

        weather = rng.choices(WEATHERS, weights=WEATHER_WEIGHTS, k=1)[0]
        if time_slot in ("Lunch Peak", "Dinner Peak"):
            traffic = rng.choices(TRAFFICS, weights=[0.10, 0.30, 0.40, 0.20], k=1)[0]
        else:
            traffic = rng.choices(TRAFFICS, weights=[0.40, 0.35, 0.18, 0.07], k=1)[0]

        is_festival = "Yes" if (day_offset in (14, 15, 45, 46, 75, 76) or rng.random() < 0.04) else "No"
        multiple_deliveries = rng.choices([0, 1, 2, 3], weights=[0.52, 0.32, 0.12, 0.04], k=1)[0]

        distance_km = round(clamp(rng.lognormvariate(1.45, 0.52), 0.8, 18.5), 2)
        if vehicle == "Bicycle":
            distance_km = round(min(distance_km, 6.5), 2)

        peak_prep_add = 4.0 if time_slot in ("Lunch Peak", "Dinner Peak") else 0.0
        fest_prep_add = 5.0 if is_festival == "Yes" else 0.0
        prep_time = round(clamp(rng.gauss(base_prep + peak_prep_add + fest_prep_add, 2.5), 4.0, 35.0), 1)

        travel_speed = VEHICLE_SPEED_KM_PER_MIN[vehicle]
        base_travel = distance_km / travel_speed
        transit_time = (
            base_travel
            + WEATHER_PENALTY[weather]
            + TRAFFIC_PENALTY[traffic]
            + multiple_deliveries * 4.5
            + (4.0 if is_festival == "Yes" else 0.0)
            + rng.gauss(0.0, 2.8)
        )
        transit_time = max(3.0, transit_time)
        delivery_time = round(prep_time + transit_time, 1)

        # Inject extreme/outlier delivery times (~1.2%) and impossible values (~0.3%)
        r_outlier = rng.random()
        if r_outlier < 0.003:
            delivery_time = round(rng.choice([-5.0, 0.0, 1.5, 2.0]), 1)
        elif r_outlier < 0.015:
            delivery_time = round(rng.uniform(125.0, 225.0), 1)

        pickup_dt = order_dt + timedelta(minutes=prep_time)
        delivery_dt = order_dt + timedelta(minutes=max(1.0, delivery_time))

        base_amt = {"Budget": 240, "Mid-Range": 460, "Premium": 780}[price_tier]
        order_amount = round(clamp(rng.gauss(base_amt, base_amt * 0.30), 90.0, 3500.0), 2)

        delay_penalty = max(0.0, (delivery_time - 35.0) * 0.022)
        rest_rating = round(clamp(rng.gauss(base_rest_rating - delay_penalty * 0.55, 0.35), 1.0, 5.0), 1)
        deliv_rating = round(clamp(rng.gauss(partner_base_rating - delay_penalty, 0.35), 1.0, 5.0), 1)

        # Inject missing and invalid ratings (~6% missing, ~0.5% invalid)
        r_rate = rng.random()
        rest_rating_out: object = rest_rating
        deliv_rating_out: object = deliv_rating
        if r_rate < 0.045:
            rest_rating_out = ""
            deliv_rating_out = ""
        elif r_rate < 0.065:
            rest_rating_out = ""
        elif r_rate < 0.075:
            deliv_rating_out = ""
        elif r_rate < 0.080:
            rest_rating_out = rng.choice([0, -1, 6.2])

        # Inject minor formatting noise (~4% whitespace/casing)
        weather_out = f" {weather.lower()} " if rng.random() < 0.03 else weather
        traffic_out = f"{traffic.upper()} " if rng.random() < 0.03 else traffic

        rows.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "restaurant_id": rest_id,
                "restaurant_name": rest_name,
                "city": city,
                "zone_area": zone,
                "cuisine_type": cuisine,
                "price_tier": price_tier,
                "partner_id": partner_id,
                "partner_age": partner_age,
                "partner_base_rating": partner_base_rating,
                "vehicle_type": vehicle,
                "order_timestamp": order_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "pickup_timestamp": pickup_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "delivery_timestamp": delivery_dt.strftime("%Y-%m-%d %H:%M:%S"),
                "time_slot": time_slot,
                "weather_condition": weather_out,
                "traffic_density": traffic_out,
                "is_festival": is_festival,
                "multiple_deliveries": multiple_deliveries,
                "distance_km": distance_km,
                "prep_time_min": prep_time,
                "delivery_time_min": delivery_time,
                "order_amount": order_amount,
                "restaurant_rating": rest_rating_out,
                "delivery_rating": deliv_rating_out,
            }
        )

    # Inject exact duplicate order_id rows
    for dup_row in rng.sample(rows, NUM_EXACT_DUPLICATES):
        rows.append(dict(dup_row))

    # Inject near-duplicate rows (different order_id, same customer + restaurant + order_timestamp)
    for idx_nd, base_row in enumerate(rng.sample(rows[:NUM_UNIQUE_ORDERS], NUM_NEAR_DUPLICATES), start=1):
        nd = dict(base_row)
        nd["order_id"] = f"ORD_DUP_{idx_nd:03d}"
        rows.append(nd)

    rng.shuffle(rows)

    fieldnames = list(rows[0].keys())
    with out_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} raw rows at {out_path}")


if __name__ == "__main__":
    main()
