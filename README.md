# Zippto Night Owl — Delivery Economics & Free-Delivery Experiment Analysis

**Live Dashboard:** https://zippto-night-owl-xp6clhllcybhtqt3wpksw6.streamlit.app/  
**Full Report (1-Page CFO Memo + M3/M4/M7):** [REPORT.md](./REPORT.md)

## Key Findings at a Glance
* **Experiment Integrity:** SRM check passed ($p = 0.3389$).
* **Free Delivery Impact:** Lifted night orders by **+14.85%** ($p = 1.66 \times 10^{-10}$) and GMV by **+15.10%**, but reduced variable contribution margin by **-30.96%** (₹-12.48/user) due to fee giveaways. Week 1 lift (+36.57%) decayed completely by Week 8 (-0.03%).
* **Daytime Halo / Cannibalization:** Zero cannibalization (+0.04 day orders for day-only vs -0.01 for night users).
* **4-Week Forecast & City Break-Even:** Projects a linear decline of -51.61 orders/week (Weeks 9–12). Bengaluru is near break-even (361 orders short), Mumbai is 1,758 short, and Hyderabad/Gurugram require 5,300+ more orders.
* **Recommendation:** Keep Night Owl running, **end blanket free delivery**, retain Bengaluru/Mumbai as-is, and right-size fixed store costs in Hyderabad and Gurugram.

## Repository Structure
* `audit_data.py` — Data quality & schema audit
* `solve_all.py` — Core metrics, unit economics & M3 answers
* `experiment_analysis.py` — A/B test, SRM check & weekly lift decay
* `bonus_analysis.py` — Daytime halo, 4-week forecast & city break-even
* `app.py` — Interactive Streamlit Cloud dashboard
* `REPORT.md` — 1-Page CFO Memo, audit table, M3/M4 readout & M7 AI judgment

---

## Original Dataset Description (v1.1)
India AI Open, Round 2, Data Analyst (Build).

* `orders.csv`: about 340,000 raw order rows over 16 weeks (from 3 August 2026), with promo codes, delivery fees, promised and delivered minutes, refunds (negative rows, status REFUNDED) and real-world mess: duplicates, city spellings, UTC and IST timestamps mixed (`source_system`), test orders.
* `customers.csv`, `stores.csv`, `riders.csv`: dimensions.
* `experiment_assignment.csv`: each customer's group (`free_delivery` or `control`) for the night free-delivery experiment.
* `cost_sheet.json`, `cost_rider_by_hour.csv`: margin, packaging, night store and rider costs.
* `questions.md`: the 12 business questions and the definitions to use.