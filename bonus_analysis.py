import numpy as np
import pandas as pd

# 1. Load cleaned delivered orders & experiment assignments
delivered = pd.read_csv("cleaned_delivered_orders.csv")
delivered["created_ist"] = pd.to_datetime(delivered["created_ist"])
exp = pd.read_csv("experiment_assignment.csv")

LAUNCH_START = pd.Timestamp("2026-09-28 00:00:00")
PRE_START = pd.Timestamp("2026-08-03 00:00:00")

# --- PART A: DAYTIME HALO EFFECT (Do night users order more/less in the day?) ---
sl = delivered[delivered["created_ist"] >= LAUNCH_START].copy()
night_users = set(sl.loc[sl["is_night"], "customer_id"])

# Compare daytime orders per user: Night-adopters vs Day-only users (post-launch)
day_sl = sl[~sl["is_night"]]
pre_day = delivered[(delivered["created_ist"] >= PRE_START) & (delivered["created_ist"] < LAUNCH_START) & (~delivered["is_night"])]

day_post_counts = day_sl.groupby("customer_id")["order_id"].nunique()
day_pre_counts = pre_day.groupby("customer_id")["order_id"].nunique()

all_users = pd.DataFrame({"customer_id": delivered["customer_id"].unique()})
all_users["is_night_user"] = all_users["customer_id"].isin(night_users)
all_users["day_pre"] = all_users["customer_id"].map(day_pre_counts).fillna(0)
all_users["day_post"] = all_users["customer_id"].map(day_post_counts).fillna(0)
all_users["day_diff"] = all_users["day_post"] - all_users["day_pre"]

halo = all_users.groupby("is_night_user")[["day_pre", "day_post", "day_diff"]].mean()
print("=== 1. DAYTIME HALO EFFECT (AVG DAY ORDERS PER USER, 8 WK PRE vs 8 WK POST) ===")
print(halo.round(4).to_string())

# --- PART B: 4-WEEK NIGHT DEMAND FORECAST (WEEK 9 TO 12) ---
sl_night = sl[sl["is_night"]].copy()
sl_night["launch_week"] = ((sl_night["created_ist"] - LAUNCH_START).dt.days // 7) + 1

wk_night = sl_night.groupby("launch_week")["order_id"].nunique().reset_index()
wk_night.columns = ["launch_week", "night_orders"]

# Simple linear trend forecast (Weeks 1-8 -> Weeks 9-12)
slope, intercept = np.polyfit(wk_night["launch_week"], wk_night["night_orders"], 1)
forecast_weeks = np.arange(9, 13)
forecast_orders = np.round(slope * forecast_weeks + intercept).astype(int)

print("\n=== 2. WEEKLY NIGHT ORDERS (ACTUAL WEEKS 1-8) ===")
print(wk_night.to_string(index=False))

print("\n=== 3. 4-WEEK NIGHT DEMAND FORECAST (LINEAR TREND, WEEKS 9-12) ===")
print(f"Weekly trend slope: {slope:+.2f} orders/week")
for w, o in zip(forecast_weeks, forecast_orders):
    print(f"  Week {w}: {o:,} projected night orders")

# --- PART C: CITY BREAK-EVEN VOLUME CHECK ---
print("\n=== 4. CITY NIGHT UNIT ECONOMICS (WHAT'S NEEDED TO BREAK EVEN) ===")
city_map = {
    "blr": "Bengaluru", "bangalore": "Bengaluru", "bengaluru": "Bengaluru",
    "bombay": "Mumbai", "mumbai": "Mumbai",
    "gurgaon": "Gurugram", "gurugram": "Gurugram",
    "hyd": "Hyderabad", "hyderabad": "Hyderabad",
}
city_df = sl_night.copy()
city_df["city_clean"] = city_df["city"].astype(str).str.strip().str.lower().map(city_map)
city_df["var_cm"] = city_df["net_revenue"] - city_df["rider_cost_per_order"] - city_df["packaging_cost"]

city_summary = city_df.groupby("city_clean").agg(
    night_orders=("order_id", "nunique"),
    avg_var_cm=("var_cm", "mean"),
    total_var_cm=("var_cm", "sum"),
).reset_index().rename(columns={"city_clean": "city"})

city_summary["fixed_store_cost"] = 515200.0  # 4 stores * 56 nights * 2,300
city_summary["net_cm"] = city_summary["total_var_cm"] - city_summary["fixed_store_cost"]
city_summary["breakeven_orders"] = (city_summary["fixed_store_cost"] / city_summary["avg_var_cm"]).round(0)
city_summary["gap_to_breakeven"] = city_summary["breakeven_orders"] - city_summary["night_orders"]
print(city_summary[["city", "night_orders", "avg_var_cm", "net_cm", "breakeven_orders", "gap_to_breakeven"]].round(2).to_string(index=False))