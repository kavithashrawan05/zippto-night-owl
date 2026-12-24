import numpy as np
import pandas as pd
import streamlit as st

st.set_page_config(page_title="Zippto Night Owl Dashboard", layout="wide")

CITY_MAP = {
    "blr": "Bengaluru", "bangalore": "Bengaluru", "bengaluru": "Bengaluru",
    "bombay": "Mumbai", "mumbai": "Mumbai",
    "gurgaon": "Gurugram", "gurugram": "Gurugram",
    "hyd": "Hyderabad", "hyderabad": "Hyderabad",
}
LAUNCH_START = pd.Timestamp("2026-09-28 00:00:00")

@st.cache_data
def load_data():
    df = pd.read_csv("cleaned_delivered_orders.csv")
    df["created_ist"] = pd.to_datetime(df["created_ist"])
    df["city_clean"] = df["city"].astype(str).str.strip().str.lower().map(CITY_MAP)
    df["hour_band"] = np.where(df["is_night"], "Night (00:00–04:00)", "Day")
    df["launch_week"] = ((df["created_ist"] - LAUNCH_START).dt.days // 7) + 1
    df["var_cm"] = df["net_revenue"] - df["rider_cost_per_order"] - df["packaging_cost"]

    exp = pd.read_csv("experiment_assignment.csv")
    df = df.merge(exp, on="customer_id", how="left")
    return df[df["created_ist"] >= LAUNCH_START].copy()

df = load_data()

st.title("Zippto Night Owl — Launch & Experiment Dashboard")
st.caption("Post-launch window: Sep 28, 2026 – Nov 22, 2026 (8 weeks, 16 night-enabled stores)")

# Sidebar filters
st.sidebar.header("Filters")
cities = sorted(df["city_clean"].dropna().unique())
sel_cities = st.sidebar.multiselect("City", cities, default=cities)
sel_bands = st.sidebar.multiselect("Hour Band", ["Night (00:00–04:00)", "Day"], default=["Night (00:00–04:00)", "Day"])
sel_groups = st.sidebar.multiselect("Experiment Group", ["free_delivery", "control"], default=["free_delivery", "control"])
wk_min, wk_max = st.sidebar.slider("Launch Week", 1, 8, (1, 8))

f = df[
    df["city_clean"].isin(sel_cities)
    & df["hour_band"].isin(sel_bands)
    & df["experiment_group"].isin(sel_groups)
    & df["launch_week"].between(wk_min, wk_max)
]

# KPI Row
c1, c2, c3, c4, c5 = st.columns(5)
orders = f["order_id"].nunique()
gmv = f["gmv"].sum()
aov = f["gmv"].mean() if orders > 0 else 0
if orders > 0 and "is_on_time" in f.columns:
    ontime = f["is_on_time"].mean() * 100
elif orders > 0 and "on_time" in f.columns:
    ontime = f["on_time"].mean() * 100
elif orders > 0 and {"delivery_time_mins", "promised_time_mins"}.issubset(f.columns):
    ontime = (f["delivery_time_mins"] <= f["promised_time_mins"]).mean() * 100
else:
    ontime = None
var_cm_ord = f["var_cm"].mean() if orders > 0 else 0

c1.metric("Delivered Orders", f"{orders:,}")
c2.metric("Gross GMV (INR)", f"₹{gmv/1e6:.2f}M")
c3.metric("AOV (INR)", f"₹{aov:.2f}")
c4.metric("On-Time %", f"{ontime:.1f}%" if ontime is not None else "N/A")
c5.metric("Var. CM / Order", f"₹{var_cm_ord:.2f}")

import matplotlib.pyplot as plt

st.divider()

# Charts Row 1
left, right = st.columns(2)
with left:
    st.subheader("Weekly Order Volume")
    wk_chart = f.groupby(["launch_week", "hour_band"])["order_id"].nunique().unstack(fill_value=0)
    fig1, ax1 = plt.subplots(figsize=(6, 3.5))
    wk_chart.plot(ax=ax1, marker="o")
    ax1.set_xlabel("Launch Week")
    ax1.set_ylabel("Delivered Orders")
    ax1.grid(True, alpha=0.3)
    st.pyplot(fig1)

with right:
    st.subheader("Night Net Contribution Margin by City (INR)")
    night_f = f[f["is_night"]]
    if len(night_f) > 0:
        city_cm = night_f.groupby("city_clean")["var_cm"].sum() - 515200.0
        fig2, ax2 = plt.subplots(figsize=(6, 3.5))
        colors = ["#d9534f" if v < 0 else "#2ca02c" for v in city_cm.values]
        city_cm.plot(kind="bar", ax=ax2, color=colors)
        ax2.axhline(0, color="black", linewidth=0.8)
        ax2.set_xlabel("City")
        ax2.set_ylabel("Net CM (INR)")
        ax2.tick_params(axis="x", rotation=0)
        st.pyplot(fig2)
    else:
        st.info("Select Night (00:00–04:00) to view night city margin.")

# Charts Row 2: Experiment Novelty Effect
st.subheader("Free Delivery Experiment: Weekly Night Orders per User")
night_all = df[df["is_night"] & df["city_clean"].isin(sel_cities)]
exp_wk = night_all.groupby(["launch_week", "experiment_group"])["order_id"].nunique().unstack(fill_value=0)
user_counts = df.drop_duplicates("customer_id")["experiment_group"].value_counts()
for grp in ["free_delivery", "control"]:
    if grp in exp_wk.columns and grp in user_counts.index:
        exp_wk[grp] = exp_wk[grp] / user_counts[grp]

fig3, ax3 = plt.subplots(figsize=(10, 3.5))
exp_wk.plot(ax=ax3, marker="o")
ax3.set_xlabel("Launch Week")
ax3.set_ylabel("Night Orders / Assigned User")
ax3.grid(True, alpha=0.3)
st.pyplot(fig3)