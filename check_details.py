import pandas as pd

print("=== cost_sheet.json ===")
with open("cost_sheet.json", "r", encoding="utf-8") as f:
    print(f.read())

print("\n=== questions.md ===")
with open("questions.md", "r", encoding="utf-8") as f:
    print(f.read())

orders = pd.read_csv("orders.csv")
print("\n=== SAMPLE DUPLICATE order_id (non-exact) ===")
dup_ids = orders[orders.duplicated(subset=["order_id"], keep=False)]
print("Total rows with duplicated order_id:", len(dup_ids))
print("Exact duplicates:", orders.duplicated().sum())
print(
    dup_ids.sort_values("order_id")
    .head(12)[["order_id", "status", "gmv", "created_at", "city", "source_system", "is_test"]]
    .to_string()
)