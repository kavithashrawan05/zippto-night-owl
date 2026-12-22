import numpy as np
import pandas as pd
from scipy import stats

# 1. Load cleaned delivered orders and experiment assignments
delivered = pd.read_csv("cleaned_delivered_orders.csv")
delivered["created_ist"] = pd.to_datetime(delivered["created_ist"])
exp = pd.read_csv("experiment_assignment.csv")

LAUNCH_START = pd.Timestamp("2026-09-28 00:00:00")
sl_night = delivered[
    (delivered["created_ist"] >= LAUNCH_START) & (delivered["is_night"])
].copy()

# Week index since launch (1 to 8)
sl_night["launch_week"] = ((sl_night["created_ist"] - LAUNCH_START).dt.days // 7) + 1

# 2. SRM / Randomization Check (Expected 50/50 split)
counts = exp["experiment_group"].value_counts()
n_fd = int(counts["free_delivery"])
n_ctrl = int(counts["control"])
n_total = n_fd + n_ctrl
chi2_stat, srm_p = stats.chisquare([n_fd, n_ctrl], f_exp=[n_total / 2, n_total / 2])

print("=== 1. RANDOMIZATION / SRM CHECK ===")
print(f"free_delivery: {n_fd:,} ({n_fd/n_total*100:.2f}%)")
print(f"control:       {n_ctrl:,} ({n_ctrl/n_total*100:.2f}%)")
print(f"Chi-square:    {chi2_stat:.4f}, p-value: {srm_p:.4f}")
print("Status:       ", "PASS (no SRM detected)" if srm_p >= 0.05 else "WARNING (possible SRM)")

# 3. User-level metrics (Night orders since launch)
sl_night["var_cm"] = (
    sl_night["net_revenue"]
    - sl_night["rider_cost_per_order"]
    - sl_night["packaging_cost"]
)

user_night = sl_night.groupby("customer_id").agg(
    night_orders=("order_id", "nunique"),
    night_gmv=("gmv", "sum"),
    night_var_cm=("var_cm", "sum"),
).reset_index()

df_u = exp.merge(user_night, on="customer_id", how="left").fillna(
    {"night_orders": 0, "night_gmv": 0.0, "night_var_cm": 0.0}
)
df_u["converted"] = (df_u["night_orders"] >= 1).astype(int)

def compare_means(col, label, is_pct=False):
    a = df_u.loc[df_u["experiment_group"] == "free_delivery", col]
    b = df_u.loc[df_u["experiment_group"] == "control", col]
    diff = a.mean() - b.mean()
    se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    ci_low, ci_high = diff - 1.96 * se, diff + 1.96 * se
    t_stat, p_val = stats.ttest_ind(a, b, equal_var=False)
    lift = (diff / b.mean()) * 100 if b.mean() != 0 else np.nan
    scale = 100 if is_pct else 1
    unit = "%" if is_pct else ""
    print(f"\n[{label}]")
    print(f"  free_delivery: {a.mean()*scale:.4f}{unit} | control: {b.mean()*scale:.4f}{unit}")
    print(f"  Diff: {diff*scale:+.4f}{unit} (95% CI: [{ci_low*scale:+.4f}{unit}, {ci_high*scale:+.4f}{unit}])")
    print(f"  Lift: {lift:+.2f}% | t={t_stat:.3f}, p={p_val:.4e}")

print("\n=== 2. EXPERIMENT READOUT (USER-LEVEL, NIGHT ORDERS) ===")
compare_means("converted", "Night Conversion Rate (% users with >=1 night order)", is_pct=True)
compare_means("night_orders", "Frequency (Night orders per assigned user)")
compare_means("night_gmv", "Night GMV per assigned user (INR)")
compare_means("night_var_cm", "Variable Contribution Margin per assigned user (INR)")

# Order-level AOV comparison
ord_exp = sl_night.merge(exp, on="customer_id", how="left")
aov_fd = ord_exp.loc[ord_exp["experiment_group"] == "free_delivery", "gmv"]
aov_ctrl = ord_exp.loc[ord_exp["experiment_group"] == "control", "gmv"]
diff_aov = aov_fd.mean() - aov_ctrl.mean()
se_aov = np.sqrt(aov_fd.var(ddof=1) / len(aov_fd) + aov_ctrl.var(ddof=1) / len(aov_ctrl))
t_aov, p_aov = stats.ttest_ind(aov_fd, aov_ctrl, equal_var=False)

print("\n[Order-level AOV (INR)]")
print(f"  free_delivery: {aov_fd.mean():.2f} | control: {aov_ctrl.mean():.2f}")
print(f"  Diff: {diff_aov:+.2f} (95% CI: [{diff_aov-1.96*se_aov:+.2f}, {diff_aov+1.96*se_aov:+.2f}])")
print(f"  t={t_aov:.3f}, p={p_aov:.4e}")

# 4. Novelty Effect Check (Week-by-week lift)
print("\n=== 3. NOVELTY EFFECT CHECK (WEEK 1 TO 8) ===")
wk_orders = (
    ord_exp.groupby(["launch_week", "experiment_group"])["order_id"]
    .nunique()
    .unstack(fill_value=0)
)
wk_orders["fd_per_user"] = wk_orders["free_delivery"] / n_fd
wk_orders["ctrl_per_user"] = wk_orders["control"] / n_ctrl
wk_orders["lift_pct"] = (
    (wk_orders["fd_per_user"] - wk_orders["ctrl_per_user"]) / wk_orders["ctrl_per_user"]
) * 100
print(wk_orders[["free_delivery", "control", "fd_per_user", "ctrl_per_user", "lift_pct"]].round(4).to_string())