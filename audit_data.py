import pandas as pd

print("=== README.md ===")
with open("README.md", "r", encoding="utf-8") as f:
  print(f.read())

print("\n=== cost_rider_by_hour.csv ===")
cost = pd.read_csv("cost_rider_by_hour.csv")
print(cost.to_string(index=False))

print("\n=== stores.csv ===")
stores = pd.read_csv("stores.csv")
print("Total stores:", len(stores))
print(stores.groupby(["city", "night_enabled"]).size())

print("\n=== experiment_assignment.csv ===")
exp = pd.read_csv("experiment_assignment.csv")
print("Shape:", exp.shape)
print(exp["experiment_group"].value_counts(dropna=False))
print("Duplicate customer_ids:", exp["customer_id"].duplicated().sum())

print("\n=== customers.csv ===")
cust = pd.read_csv("customers.csv")
print("Shape:", cust.shape)
print("City counts:\n", cust["city"].value_counts(dropna=False))

print("\n=== orders.csv AUDIT ===")
orders = pd.read_csv("orders.csv")
print("Total raw rows:", len(orders))
print("Unique order_id:", orders["order_id"].nunique())
print("Exact duplicate rows:", orders.duplicated().sum())
print("Duplicate order_id rows:", orders.duplicated(subset=["order_id"]).sum())

print("\nStatus counts:\n", orders["status"].value_counts(dropna=False))
print("\nCity counts:\n", orders["city"].value_counts(dropna=False))
print(
    "\nSource system counts:\n",
    orders["source_system"].value_counts(dropna=False),
)
print("\nis_test counts:\n", orders["is_test"].value_counts(dropna=False))
print("\nNegative GMV rows (refunds):", (orders["gmv"] < 0).sum())
print("Zero GMV rows:", (orders["gmv"] == 0).sum())
print("Positive GMV rows:", (orders["gmv"] > 0).sum())

is_utc = (
    orders["created_at"]
    .astype(str)
    .str.endswith("Z")
    | orders["created_at"]
    .astype(str)
    .str.contains(r"\+00:00|UTC", case=False, na=False)
)
print("\nUTC timestamp rows (ending in Z / +00:00 / UTC):", is_utc.sum())
print(
    "UTC by source_system:\n",
    pd.crosstab(orders["source_system"], is_utc, margins=True),
)