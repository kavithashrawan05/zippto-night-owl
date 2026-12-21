import json
import numpy as np
import pandas as pd

# ---------------------------------------------------------
# 1. LOAD DATA
# ---------------------------------------------------------
orders_raw = pd.read_csv("orders.csv")
customers = pd.read_csv("customers.csv")
stores = pd.read_csv("stores.csv")
riders = pd.read_csv("riders.csv")
exp = pd.read_csv("experiment_assignment.csv")
cost_rider = pd.read_csv("cost_rider_by_hour.csv")
with open("cost_sheet.json", "r", encoding="utf-8") as f:
    cost_sheet = json.load(f)

raw_rows = len(orders_raw)

# ---------------------------------------------------------
# 2. M1 DATA CLEANING & AUDIT
# ---------------------------------------------------------
df = orders_raw.copy()

# Q11: Count raw rows stamped in UTC
is_utc = (
    df["created_at"].astype(str).str.endswith("Z")
    | df["created_at"].astype(str).str.contains(r"\+00:00|UTC", case=False, na=False)
)
q11_utc_rows = int(is_utc.sum())

# Standardize timestamps to IST (naive datetime in IST)
created_ist = pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]")
utc_parsed = pd.to_datetime(df.loc[is_utc, "created_at"], utc=True)
created_ist.loc[is_utc] = utc_parsed.dt.tz_convert("Asia/Kolkata").dt.tz_localize(None)
ist_parsed = pd.to_datetime(df.loc[~is_utc, "created_at"])
created_ist.loc[~is_utc] = ist_parsed
df["created_ist"] = created_ist

# Standardize city spellings
city_map = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
df["city_clean"] = df["city"].astype(str).str.strip().str.lower().map(city_map)

# Remove test orders
n_test = int(df["is_test"].sum())
df = df[~df["is_test"]].copy()

# Remove duplicate rows: deduplicate on (order_id, status)
# This catches both exact duplicates AND cross-system UTC/IST + city-spelling duplicates
# while keeping separate REFUNDED rows linked by the same order_id!
rows_before_dedup = len(df)
df = df.sort_values(by=["order_id", "status", "source_system"])  # keeps 'app' before 'legacy_pos'
df = df.drop_duplicates(subset=["order_id", "status"], keep="first").copy()
q10_dups_removed = rows_before_dedup - len(df)

# Separate DELIVERED orders vs REFUNDED rows
delivered = df[df["status"] == "DELIVERED"].copy()
refunds = df[df["status"] == "REFUNDED"].copy()
cancelled = df[df["status"] == "CANCELLED"].copy()

# Derive time columns on delivered orders
delivered["hour_ist"] = delivered["created_ist"].dt.hour
delivered["date_ist"] = delivered["created_ist"].dt.date
delivered["is_night"] = delivered["hour_ist"].between(0, 3)  # 00:00 to 03:59:59 IST
delivered["period"] = np.where(delivered["is_night"], "Night", "Day")

LAUNCH_START = pd.Timestamp("2026-09-28 00:00:00")
delivered["since_launch"] = delivered["created_ist"] >= LAUNCH_START

# Attach refunded GMV (positive magnitude) by stripping '-R' from refund order_id
refunds["base_order_id"] = refunds["order_id"].astype(str).str.replace(r"-R$", "", regex=True)
ref_by_order = refunds.groupby("base_order_id")["gmv"].sum().abs().rename("refund_gmv")
delivered = delivered.merge(ref_by_order, left_on="order_id", right_index=True, how="left")
delivered["refund_gmv"] = delivered["refund_gmv"].fillna(0.0)
delivered["net_gmv"] = delivered["gmv"] - delivered["refund_gmv"]

# Attach rider cost & calculate unit economics
delivered = delivered.merge(cost_rider, left_on="hour_ist", right_on="hour", how="left")
gm_rate = cost_sheet["gross_margin_on_goods"]
pkg_cost = cost_sheet["packaging_cost_per_order"]
night_store_cost = cost_sheet["night_store_cost_per_store_per_night_inr"]

delivered["net_revenue"] = gm_rate * (delivered["gmv"] - delivered["discount"]) + delivered["delivery_fee"]
delivered["packaging_cost"] = pkg_cost
delivered["on_time"] = delivered["delivered_minutes"] <= delivered["promised_minutes"]

# Save cleaned tables for dashboard & notebooks
delivered.to_csv("cleaned_delivered_orders.csv", index=False)
refunds.to_csv("cleaned_refunds.csv", index=False)

# ---------------------------------------------------------
# 3. FILTER: SINCE LAUNCH (for Q2–Q9, Q12)
# ---------------------------------------------------------
sl = delivered[delivered["since_launch"]].copy()
sl_night = sl[sl["is_night"]].copy()
sl_day = sl[~sl["is_night"]].copy()

# Total night-enabled stores & nights since launch
min_launch_date = sl["date_ist"].min()
max_launch_date = sl["date_ist"].max()
num_nights = (max_launch_date - min_launch_date).days + 1
night_stores = stores[stores["night_enabled"]].copy()
total_store_nights = len(night_stores) * num_nights
total_night_store_cost = total_store_nights * night_store_cost

# ---------------------------------------------------------
# 4. PRINT ALL 12 ANSWERS
# ---------------------------------------------------------
print("================ M1 CLEANING AUDIT ================")
print(f"Raw rows:                  {raw_rows:,}")
print(f"Test orders removed:       {n_test:,}")
print(f"Duplicate rows removed:    {q10_dups_removed:,}")
print(f"Clean rows remaining:      {len(df):,}")
print(f"  - DELIVERED:             {len(delivered):,}")
print(f"  - REFUNDED:              {len(refunds):,}")
print(f"  - CANCELLED:             {len(cancelled):,}")
print(f"Unmapped cities:           {delivered['city_clean'].isna().sum()}")
print(f"Launch window dates:       {min_launch_date} to {max_launch_date} ({num_nights} nights)")
print(f"Night-enabled stores:      {len(night_stores)} ({total_store_nights} store-nights)")

print("\n================ THE 12 BUSINESS QUESTIONS ================")
print(f"Q1. Delivered orders (all 16 weeks, cleaned): {len(delivered):,}")

q2 = sl.groupby("city_clean")["net_gmv"].sum().sort_values(ascending=False)
print("\nQ2. Net GMV by city since launch (ranked):")
for i, (city, val) in enumerate(q2.items(), 1):
    print(f"    {i}. {city}: INR {val:,.2f}")

q3 = (len(sl_night) / len(sl)) * 100
print(f"\nQ3. Share of orders since launch that are night: {q3:.2f}% ({len(sl_night):,} / {len(sl):,})")

print(f"\nQ4. AOV (GMV) since launch:")
print(f"    Night: INR {sl_night['gmv'].mean():,.2f}")
print(f"    Day:   INR {sl_day['gmv'].mean():,.2f}")

print(f"\nQ5. On-time % since launch:")
print(f"    Night: {sl_night['on_time'].mean() * 100:.2f}%")
print(f"    Day:   {sl_day['on_time'].mean() * 100:.2f}%")

# Q6: Contribution margin per order (Night includes total night store cost incl. 0-order store-nights)
night_cm_total = (
    sl_night["net_revenue"].sum()
    - sl_night["rider_cost_per_order"].sum()
    - sl_night["packaging_cost"].sum()
    - total_night_store_cost
)
night_cm_per_order = night_cm_total / len(sl_night)

day_cm_total = (
    sl_day["net_revenue"].sum()
    - sl_day["rider_cost_per_order"].sum()
    - sl_day["packaging_cost"].sum()
)
day_cm_per_order = day_cm_total / len(sl_day)

print(f"\nQ6. Contribution Margin per order since launch:")
print(f"    Night: INR {night_cm_per_order:,.2f} (includes INR {total_night_store_cost:,.0f} night store cost)")
print(f"    Day:   INR {day_cm_per_order:,.2f}")

# Q7: CM per night order by city
city_rows = []
for city in sorted(night_stores["city"].unique()):
    c_ord = sl_night[sl_night["city_clean"] == city]
    c_stores = (night_stores["city"] == city).sum()
    c_store_cost = c_stores * num_nights * night_store_cost
    c_cm = (
        c_ord["net_revenue"].sum()
        - c_ord["rider_cost_per_order"].sum()
        - c_ord["packaging_cost"].sum()
        - c_store_cost
    )
    city_rows.append((city, len(c_ord), c_store_cost, c_cm / len(c_ord)))
city_cm_df = pd.DataFrame(city_rows, columns=["city", "night_orders", "store_cost", "cm_per_order"]).sort_values("cm_per_order")
print("\nQ7. Contribution Margin per night order by city:")
print(city_cm_df.to_string(index=False))
print(f"    --> Most negative city: {city_cm_df.iloc[0]['city']} (INR {city_cm_df.iloc[0]['cm_per_order']:,.2f})")

# Q8: Night repeat rate
night_cust_counts = sl_night.groupby("customer_id")["order_id"].nunique()
q8_repeat = (night_cust_counts >= 2).mean() * 100
print(f"\nQ8. Night repeat rate: {q8_repeat:.2f}% ({(night_cust_counts >= 2).sum():,} / {len(night_cust_counts):,} customers)")

# Q9: Refund rate (refunded GMV as % of GMV)
q9_night = (sl_night["refund_gmv"].sum() / sl_night["gmv"].sum()) * 100
q9_day = (sl_day["refund_gmv"].sum() / sl_day["gmv"].sum()) * 100
print(f"\nQ9. Refund rate since launch:")
print(f"    Night: {q9_night:.2f}%")
print(f"    Day:   {q9_day:.2f}%")

print(f"\nQ10. Duplicate order rows removed (after dropping test orders): {q10_dups_removed:,}")
print(f"Q11. Raw rows stamped in UTC: {q11_utc_rows:,}")

# Q12: Experiment (night orders per assigned user)
exp_orders = sl_night.groupby("customer_id")["order_id"].nunique().rename("night_orders")
exp_merged = exp.merge(exp_orders, on="customer_id", how="left")
exp_merged["night_orders"] = exp_merged["night_orders"].fillna(0)
exp_summary = exp_merged.groupby("experiment_group").agg(
    users=("customer_id", "count"),
    total_night_orders=("night_orders", "sum"),
    orders_per_user=("night_orders", "mean"),
)
fd = exp_summary.loc["free_delivery", "orders_per_user"]
ctrl = exp_summary.loc["control", "orders_per_user"]
lift_pct = ((fd - ctrl) / ctrl) * 100
print("\nQ12. Experiment (free_delivery vs control):")
print(exp_summary.to_string())
print(f"    --> % Lift: {lift_pct:.2f}%")