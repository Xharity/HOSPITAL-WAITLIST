"""
Part 2 (clinic flow): reconcile every headline figure two ways:
    A. from the SQL views in the DuckDB model
    B. recomputed independently from the source spreadsheet with pandas
Exits 1 if any pair differs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
con = duckdb.connect(str(ROOT / "data" / "hospital.duckdb"), read_only=True)
q = lambda sql: float(con.execute(sql).fetchone()[0])

src = pd.read_excel(ROOT / "data" / "raw" / "outpatient_visits.xlsx")
src.columns = [c.strip() for c in src.columns]
money = lambda s: pd.to_numeric(s.astype(str).str.replace(r"[\$,\s]", "", regex=True).replace({"-": "0", "": "0"}))
src["med"] = money(src["Medication Revenue"])
src["con"] = money(src["Consultation Revenue"])
t = lambda c: pd.to_datetime(src[c].astype(str), format="%H:%M:%S")
src["wait"] = (t("Post-Consultation Time") - t("Entry Time")).dt.total_seconds() / 60
src["hour"] = t("Entry Time").dt.hour
src["morning"] = src.hour.between(8, 11)
src["dow"] = pd.to_datetime(src.Date).dt.day_name()

rows = []


def check(name, a, b, fmt="{:,.1f}"):
    rows.append((name, fmt.format(a), fmt.format(b), "OK" if abs(a - b) < 0.051 else "MISMATCH"))


check("Visits", q("SELECT visits FROM vw_wait_summary"), len(src), "{:,.0f}")
check("Median wait (min)", q("SELECT median_wait_min FROM vw_wait_summary"), round(src.wait.median(), 1))
check("Visits waiting over 60 min", q("SELECT COUNT(*) FROM fact_visit WHERE wait_to_consult_min > 60"),
      (src.wait > 60).sum(), "{:,.0f}")
check("% waiting over 60 min", 100 * q("SELECT share_over_60 FROM vw_wait_summary"), 100 * (src.wait > 60).mean())
check("% arrivals 08:00 to 11:59", 100 * q("SELECT SUM(share_of_visits) FROM vw_wait_by_hour WHERE session='Morning peak'"),
      100 * src.morning.mean())
check("% over 60 min, 09:00 arrivals", 100 * q("SELECT share_over_60 FROM vw_wait_by_hour WHERE hour_key=9"),
      100 * (src[src.hour == 9].wait > 60).mean())
check("% visits with permanent doctors", 100 * q("SELECT share_of_visits FROM vw_wait_by_doctor_type WHERE doctor_type='ANCHOR'"),
      100 * (src["Doctor Type"] == "ANCHOR").mean())
mp = src[src.morning]
for dt, label in (("ANCHOR", "permanent"), ("LOCUM", "locum")):
    check(f"Morning median wait, {label} (min)",
          q(f"""SELECT MEDIAN(wait_to_consult_min) FROM fact_visit f JOIN dim_hour h ON h.hour_key=f.arrival_hour_key
               JOIN dim_doctor_type d USING (doctor_type_key) WHERE h.session='Morning peak' AND d.doctor_type='{dt}'"""),
          round(mp[mp["Doctor Type"] == dt].wait.median(), 2), "{:.1f}")
for s, lo, hi in (("Morning peak", 8, 11), ("Evening", 18, 21)):
    sub = src[src.hour.between(lo, hi)]
    check(f"Locum and floating share, {s} %",
          100 * q(f"SELECT SUM(share_of_session) FROM vw_doctor_mix_by_session WHERE session='{s}' AND doctor_type<>'ANCHOR'"),
          100 * (sub["Doctor Type"] != "ANCHOR").mean())
pv = src[src["Financial Class"] == "PRIVATE"]
check("Self pay share of visits %", 100 * q("SELECT share_of_visits FROM vw_revenue_by_payer WHERE payer='PRIVATE'"),
      100 * len(pv) / len(src))
check("Self pay medication revenue", q("SELECT medication_per_visit*visits FROM vw_revenue_by_payer WHERE payer='PRIVATE'"),
      pv.med.sum(), "{:,.0f}")
for p in ("PRIVATE", "INSURANCE", "HMO"):
    sub = src[src["Financial Class"] == p]
    check(f"Revenue per visit, {p}", q(f"SELECT revenue_per_visit FROM vw_revenue_by_payer WHERE payer='{p}'"),
          (sub.med + sub.con).mean(), "{:.2f}")
check("Total revenue", q("SELECT SUM(revenue) FROM vw_revenue_by_payer"), (src.med + src.con).sum(), "{:,.0f}")
for d in ("Monday", "Sunday"):
    check(f"Visits per {d}", q(f"SELECT SUM(visits)*1.0/COUNT(*) FROM vw_daily WHERE day_name='{d}'"),
          (src.dow == d).sum() / src[src.dow == d].Date.nunique(), "{:,.0f}")

# Time after the doctor and lab tests (added in the six visual version)
src["post"] = (t("Completion Time") - t("Post-Consultation Time")).dt.total_seconds() / 60
ok_seq = src[src.post >= 0]
check("% of visit time before the doctor",
      100 * q("SELECT SUM(wait_to_consult_min)/SUM(wait_to_consult_min+post_consult_min) FROM fact_visit WHERE NOT time_sequence_error"),
      100 * ok_seq.wait.sum() / (ok_seq.wait + ok_seq.post).sum())
check("% taking over 30 min after the doctor",
      100 * q("SELECT AVG(CASE WHEN post_consult_min>30 THEN 1.0 ELSE 0 END) FROM fact_visit WHERE NOT time_sequence_error"),
      100 * (ok_seq.post > 30).mean())
src["lab"] = money(src["Lab Cost"])
for dt in ("ANCHOR", "LOCUM"):
    sub = src[src["Doctor Type"] == dt]
    check(f"Lab test rate {dt} %", 100 * q(f"SELECT lab_test_rate FROM vw_lab_by_doctor_type WHERE doctor_type='{dt}'"),
          100 * (sub.lab > 0).mean())
    check(f"Cost per test {dt}", q(f"SELECT cost_per_test FROM vw_lab_by_doctor_type WHERE doctor_type='{dt}'"),
          sub.lab.sum() / (sub.lab > 0).sum(), "{:.2f}")
check("Permanent doctors share of lab cost %",
      100 * q("SELECT SUM(CASE WHEN doctor_type='ANCHOR' THEN lab_cost END)/SUM(lab_cost) FROM vw_lab_by_doctor_type"),
      100 * src[src["Doctor Type"] == "ANCHOR"].lab.sum() / src.lab.sum())
check("Lab cost total", q("SELECT lab_cost FROM vw_revenue_summary"), src.lab.sum(), "{:,.0f}")
check("Net revenue after lab", q("SELECT net_revenue_after_lab FROM vw_revenue_summary"),
      (src.med + src.con - src.lab).sum(), "{:,.0f}")
for p_ in ("PRIVATE", "INSURANCE", "HMO"):
    sub = src[src["Financial Class"] == p_]
    check(f"Net revenue per visit, {p_}", q(f"SELECT net_revenue_per_visit FROM vw_revenue_by_payer WHERE payer='{p_}'"),
          (sub.med + sub.con - sub.lab).mean(), "{:.2f}")

out = pd.DataFrame(rows, columns=["figure", "sql_view", "pandas_source", "status"])
print(out.to_string(index=False))
sys.exit(0 if (out.status == "OK").all() else 1)
