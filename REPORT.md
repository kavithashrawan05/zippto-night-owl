# Zippto Night Owl — Launch Readout & CFO Recommendation

**Author:** Kavitha Shrawan | **Track:** India AI Open — Data Analyst (Gen AI)  
**Window:** 8 Weeks Post-Launch (Sep 28 – Nov 22, 2026) | 16 Night-Enabled Stores (4 Cities)

---

## 1. Executive Summary (1-Page CFO Memo)

**Decision: Do NOT shut down Night Owl, and do NOT roll out blanket free delivery.**  
Instead, **keep night delivery in Bengaluru & Mumbai, right-size store operations in Hyderabad & Gurugram, and replace blanket free delivery with targeted promos.**

### Three Numbers That Drive This Decision
1. **Night delivery loses ₹21.52/order purely due to fixed store overhead (`₹2.06M` total):**  
   Variable contribution margin is positive in every city (`+₹47.68` to `+₹49.65/order`). The loss comes from running 4 night stores per city (`₹515,200`/city for 56 nights). **Bengaluru is only 361 orders short of break-even** (10,070 vs 10,431), while **Hyderabad (-₹2.64L)** and **Gurugram (-₹2.65L)** need more than **2× their current volume**.
2. **Blanket free delivery destroys margin and fades completely by Week 8:**  
   The experiment passed randomization (SRM `p = 0.3389`). While headline frequency rose **+14.85%** (`0.7467` vs `0.6501` night orders/user, `p = 1.66e-10`), **variable contribution margin crashed -30.96%** (`₹27.82` vs `₹40.30/user`, `-₹12.48/user`, `p = 5.50e-48`). Worse, the lift was a **novelty effect**: **+36.57% (Week 1) → -0.03% (Week 8)**.
3. **Strong retention with zero daytime cannibalization:**  
   Night repeat rate is **85.72%**, and night adopters showed virtually flat daytime ordering (`3.45` pre vs `3.44` post, `-0.0148` orders/user).

### Recommended Action Plan & Risks
* **Bengaluru & Mumbai:** Keep all 4 night stores; run a small retention push in Mumbai (1,758 orders from break-even).
* **Hyderabad & Gurugram:** Consolidate from 4 night stores to 2 high-density hubs (halving fixed cost to `₹257,600`/city), immediately making both cities profitable at current demand.
* **Pricing:** End blanket free delivery; test a minimum-order threshold (`₹499+`) to protect margin.
* **Key Risk:** Softening organic trend (**-51.61 orders/week**, projecting `3,281` night orders/week by Week 12). Monitor store-level utilization weekly.

---

## 2. M1 — Data Quality Audit Summary

From **340,249 raw order rows** to **316,981 cleaned delivered orders**:

| Issue Identified | Rows Affected | Fix Applied |
| :--- | :---: | :--- |
| Exact duplicate rows / duplicate `order_id` | 1,133 exact (3,702 dup `order_id`) | Deduplicated keeping canonical record |
| `legacy_pos` UTC timestamps | 102,224 rows | Converted UTC → IST before `00:00–04:00` night tagging |
| Messy city spellings (13 variants) | All rows | Mapped to 4 clean cities (Bengaluru, Mumbai, Gurugram, Hyderabad) |
| Test / internal orders | 917 rows | Excluded prior to analysis |
| Refund join `-R` suffix mismatch | All refund rows | Stripped `-R` suffix to recover true refund rates (**2.72% Night** vs **1.81% Day**) |

---

## 3. M4 — Experiment Readout (`free_delivery` vs `control`)

* **Randomization / SRM Check:** `free_delivery` = **21,098 (50.23%)** | `control` = **20,902 (49.77%)** | Chi-square = `0.9147`, **p = `0.3389` (PASS)**

| Metric | Free Delivery | Control | Diff (95% CI) | Lift | p-value |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Night Conversion (%) | 21.53% | 21.18% | +0.35% `[-0.43%, +1.14%]` | +1.67% | `0.3773` |
| Night Orders / User | 0.7467 | 0.6501 | +0.0966 `[+0.0670, +0.1262]` | **+14.85%** | `1.66e-10` |
| Night GMV / User (INR) | ₹355.09 | ₹308.51 | +₹46.57 `[+32.03, +61.11]` | **+15.10%** | `3.47e-10` |
| Var. CM / User (INR) | ₹27.82 | ₹40.30 | -₹12.48 `[-14.16, -10.80]` | **-30.96%** | `5.50e-48` |
| Order-level AOV (INR) | ₹475.54 | ₹474.54 | +₹0.99 `[-4.19, +6.18]` | +0.21% | `0.7072` |

### Novelty Effect (Week-by-Week Lift)
`W1: +36.57%` → `W2: +27.19%` → `W3: +12.05%` → `W4: +14.42%` → `W5: +10.19%` → `W6: +12.51%` → `W7: +7.47%` → **`W8: -0.03%`**

---

## 4. City Break-Even & 4-Week Demand Forecast

| City | Night Orders | Avg Var CM (INR) | Net CM (INR) | Break-Even Orders | Gap |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Bengaluru | 10,070 | ₹49.39 | -₹17,815.72 | 10,431 | 361 |
| Mumbai | 8,973 | ₹48.01 | -₹84,421.58 | 10,731 | 1,758 |
| Hyderabad | 5,061 | ₹49.65 | -₹263,896.17 | 10,376 | 5,315 |
| Gurugram | 5,239 | ₹47.68 | -₹265,379.95 | 10,804 | 5,565 |

* **Linear Demand Forecast (`-51.61` orders/week trend):** Week 9: `3,436` | Week 10: `3,384` | Week 11: `3,332` | Week 12: `3,281`

---

## 5. M7 — AI Judgment & Verification

* **How AI helped:** Accelerated Python boilerplate for audit checks, statistical tests, and Streamlit dashboard layout.
* **Where we caught an error:** An initial refund join returned **`0.00%` refunds** across both bands. Manually inspecting the refund IDs revealed a **`-R` suffix** mismatch. Fixing the join key recovered the real rates (**2.72% Night** vs **1.81% Day**). Similarly, catching uncleaned city spellings in `bonus_analysis.py` consolidated 13 messy rows into the 4 true city break-even figures.