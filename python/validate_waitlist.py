"""
Part 1 (waiting list): reconcile every headline figure two ways
    A. from the SQL views in the DuckDB model
    B. recomputed independently from the raw CSV files with pandas
Exits 1 if any pair differs.
"""
from __future__ import annotations

import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
con = duckdb.connect(str(ROOT / "data" / "hospital.duckdb"), read_only=True)
q = lambda sql: float(con.execute(sql).fetchone()[0])

ip = pd.concat(pd.read_csv(f) for f in sorted((RAW / "Inpatient").glob("*.csv")))
op = pd.concat(pd.read_csv(f) for f in sorted((RAW / "Outpatient").glob("*.csv")))
op = op.rename(columns={"Speciality": "Specialty_Name"})
op["Case_Type"] = "Outpatient"
d = pd.concat([ip[["Archive_Date", "Specialty_Name", "Case_Type", "Age_Profile", "Time_Bands", "Total"]],
               op[["Archive_Date", "Specialty_Name", "Case_Type", "Age_Profile", "Time_Bands", "Total"]]])
d["month"] = pd.to_datetime(d.Archive_Date, format="%d-%m-%Y")
band = d.Time_Bands.astype(str).str.strip()
d["over12"] = band.isin(["12-15 Months", "15-18 Months", "18+ Months", "18 Months +"])
d["over18"] = band.isin(["18+ Months", "18 Months +"])
d["age"] = d.Age_Profile.astype(str).str.strip()
d["case"] = d.Case_Type.astype(str).str.strip()
d["spec"] = d.Specialty_Name.astype(str).str.strip()
M = lambda s: d[d.month == pd.Timestamp(s)]
rows = []


def check(name, a, b, fmt="{:,.0f}"):
    rows.append((name, fmt.format(a), fmt.format(b), "OK" if abs(a - b) < 0.051 else "MISMATCH"))


V = "vw_wl_monthly_total"
for m in ("2018-03-31", "2020-03-31", "2021-03-31"):
    check(f"List size {m}", q(f"SELECT patients FROM {V} WHERE month_end='{m}'"), M(m).Total.sum())
check("YoY change Mar 2021 %", 100 * q(f"SELECT yoy_change FROM {V} WHERE month_end='2021-03-31'"),
      100 * (M("2021-03-31").Total.sum() / M("2020-03-31").Total.sum() - 1), "{:.1f}")
for m in ("2020-03-31", "2021-03-31"):
    x = M(m)
    check(f"Over 12 months {m}", q(f"SELECT over_12_months FROM {V} WHERE month_end='{m}'"), x[x.over12].Total.sum())
    check(f"% over 12 months {m}", 100 * q(f"SELECT share_over_12 FROM {V} WHERE month_end='{m}'"),
          100 * x[x.over12].Total.sum() / x.Total.sum(), "{:.1f}")
    check(f"Over 18 months {m}", q(f"SELECT over_18_months FROM {V} WHERE month_end='{m}'"), x[x.over18].Total.sum())
x = M("2018-01-31")
check("Over 18 months Jan 2018", q(f"SELECT over_18_months FROM {V} WHERE month_end='2018-01-31'"), x[x.over18].Total.sum())

for ct in ("Day Case", "Inpatient", "Outpatient"):
    for m in ("2020-03-31", "2021-03-31"):
        x = M(m)
        x = x[x.case == ct]
        check(f"{ct} % over 12 months {m}",
              100 * q(f"SELECT share_over_12 FROM vw_wl_monthly_by_case_type WHERE case_type='{ct}' AND month_end='{m}'"),
              100 * x[x.over12].Total.sum() / x.Total.sum(), "{:.1f}")
    x = M("2021-03-31")
    check(f"{ct} list Mar 2021",
          q(f"SELECT patients FROM vw_wl_monthly_by_case_type WHERE case_type='{ct}' AND month_end='2021-03-31'"),
          x[x.case == ct].Total.sum())
dc = d[d.case == "Day Case"].groupby("month").Total.sum()
check("Day case peak", q("SELECT MAX(patients) FROM vw_wl_monthly_by_case_type WHERE case_type='Day Case'"), dc.max())

for ag in ("0-15", "16-64", "65+"):
    a = M("2021-03-31")
    a = a[a.age == ag]
    j = M("2018-01-31")
    j = j[j.age == ag]
    check(f"Age {ag} growth since Jan 2018 %",
          100 * (q(f"SELECT patients FROM vw_wl_monthly_by_age WHERE age_profile='{ag}' AND month_end='2021-03-31'") /
                 q(f"SELECT patients FROM vw_wl_monthly_by_age WHERE age_profile='{ag}' AND month_end='2018-01-31'") - 1),
          100 * (a.Total.sum() / j.Total.sum() - 1), "{:.1f}")
    check(f"Age {ag} % over 12 months Mar 2021",
          100 * q(f"SELECT share_over_12 FROM vw_wl_monthly_by_age WHERE age_profile='{ag}' AND month_end='2021-03-31'"),
          100 * a[a.over12].Total.sum() / a.Total.sum(), "{:.1f}")

L = M("2021-03-31")
sp = L.groupby("spec").Total.sum().sort_values(ascending=False)
check("Top 5 specialties share %", 100 * q("SELECT SUM(share_of_list) FROM vw_wl_specialty_latest WHERE size_rank<=5"),
      100 * sp.head(5).sum() / sp.sum(), "{:.1f}")
ent = L[L.spec == "Otolaryngology (ENT)"]
check("ENT % over 12 months", 100 * q("SELECT share_over_12 FROM vw_wl_specialty_latest WHERE specialty_name='Otolaryngology (ENT)'"),
      100 * ent[ent.over12].Total.sum() / ent.Total.sum(), "{:.1f}")
check("Orthopaedics list", q("SELECT patients FROM vw_wl_specialty_latest WHERE specialty_name='Orthopaedics'"),
      sp["Orthopaedics"])

out = pd.DataFrame(rows, columns=["figure", "sql_view", "pandas_raw", "status"])
print(out.to_string(index=False))
sys.exit(0 if (out.status == "OK").all() else 1)
