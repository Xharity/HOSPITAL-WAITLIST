"""
Build the Hospital Waiting List Analytics database in DuckDB.

Part 1  National waiting list: monthly snapshots, Jan 2018 to Mar 2021
        (inpatient and day case files + outpatient files)
Part 2  Outpatient clinic flow: 29,998 visits, 1 to 13 Nov 2019

Steps
    1. Stage both sources with light cleaning
         waiting list: stack the two file sets, align column names, trim text,
                       unify '18 Months +' and '18+ Months', label blanks 'Not recorded'
         clinic:       parse money stored as "$-" and "1,234", keep times as text
    2. Run each part's SQL: schema, load, analysis views
    3. Run each part's data quality checks; stop if a blocking check fails
    4. Export every model table to data/model/*.csv for Power BI

Usage
    python build_database.py
"""
from __future__ import annotations

import logging
import sys
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
SQL = ROOT / "sql"
DB = ROOT / "data" / "hospital.duckdb"
EXPORT = ROOT / "data" / "model"
MODEL_TABLES = [
    "fact_waiting_list", "dim_month", "dim_specialty", "dim_case_type", "dim_age_profile", "dim_time_band",
    "fact_visit", "dim_date", "dim_hour", "dim_doctor_type", "dim_payer",
]
log = logging.getLogger("build")


def stage_waiting_list() -> pd.DataFrame:
    ip = pd.concat(pd.read_csv(f) for f in sorted((RAW / "Inpatient").glob("*.csv")))
    ip = ip.loc[:, ~ip.columns.str.startswith("Unnamed")]
    op = pd.concat(pd.read_csv(f) for f in sorted((RAW / "Outpatient").glob("*.csv")))
    op = op.rename(columns={"Speciality": "Specialty_Name"}).drop(columns=["Case Type"])
    op["Case_Type"] = "Outpatient"
    df = pd.concat([ip, op], ignore_index=True)
    out = pd.DataFrame({
        "archive_date": pd.to_datetime(df["Archive_Date"], format="%d-%m-%Y").dt.date,
        "specialty_name": df["Specialty_Name"].astype(str).str.strip(),
        "case_type": df["Case_Type"].astype(str).str.strip(),
        "adult_child": df["Adult_Child"].fillna("").astype(str).str.strip().replace("", "Not recorded"),
        "age_profile": df["Age_Profile"].fillna("Not recorded").astype(str).str.strip(),
        "time_band": df["Time_Bands"].fillna("Not recorded").astype(str).str.strip()
                                      .replace({"18 Months +": "18+ Months"}),
        "patients": df["Total"].astype(int),
    })
    out["time_band_was_missing"] = df["Time_Bands"].isna().to_numpy()
    return out


def stage_clinic() -> pd.DataFrame:
    raw = pd.read_excel(RAW / "outpatient_visits.xlsx")
    raw.columns = [c.strip() for c in raw.columns]
    raw = raw.rename(columns={
        "Date": "visit_date", "Medication Revenue": "medication_revenue", "Lab Cost": "lab_cost",
        "Consultation Revenue": "consultation_revenue", "Doctor Type": "doctor_type",
        "Financial Class": "financial_class", "Patient Type": "patient_type", "Entry Time": "entry_time",
        "Post-Consultation Time": "post_consult_time", "Completion Time": "completion_time",
        "Patient ID": "patient_id"})
    for c in ("medication_revenue", "lab_cost", "consultation_revenue"):
        raw[c] = pd.to_numeric(raw[c].astype(str).str.replace(r"[\$,\s]", "", regex=True)
                               .replace({"-": "0", "": "0"})).round(2)
    for c in ("entry_time", "post_consult_time", "completion_time"):
        raw[c] = raw[c].astype(str)
    raw["visit_date"] = pd.to_datetime(raw["visit_date"]).dt.date
    for c in ("doctor_type", "financial_class", "patient_type", "patient_id"):
        raw[c] = raw[c].astype(str).str.strip()
    return raw


def run_part(con, prefix: str) -> bool:
    for step in ("01_create_schema", "02_load_from_staging", "03_analysis_views"):
        log.info("Running %s_%s.sql", prefix, step)
        con.execute((SQL / f"{prefix}_{step}.sql").read_text())
    checks = con.execute((SQL / f"{prefix}_04_data_quality_checks.sql").read_text()).df()
    for r in checks.itertuples():
        log.info("DQ %-8s %-52s %s", r.level, r.check_name, r.failures)
    return checks.query("level == 'Blocking'").failures.sum() == 0


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    stg_waiting_list = stage_waiting_list()
    stg_visits = stage_clinic()
    log.info("Staged %s waiting list rows and %s clinic visits", f"{len(stg_waiting_list):,}", f"{len(stg_visits):,}")

    DB.unlink(missing_ok=True)
    con = duckdb.connect(str(DB))
    con.execute("CREATE TABLE stg_waiting_list AS SELECT * FROM stg_waiting_list")
    con.execute("CREATE TABLE stg_visits AS SELECT * FROM stg_visits")

    ok = run_part(con, "waitlist") and run_part(con, "clinic")
    if not ok:
        log.error("Blocking data quality check failed. Model not exported.")
        return 1

    EXPORT.mkdir(parents=True, exist_ok=True)
    for t in MODEL_TABLES:
        con.execute(f"COPY {t} TO '{EXPORT / (t + '.csv')}' (HEADER, DELIMITER ',')")
        log.info("Exported %-18s %s rows", t, f"{con.execute(f'SELECT COUNT(*) FROM {t}').fetchone()[0]:,}")
    con.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
