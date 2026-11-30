-- =====================================================================
-- Hospital Waiting List Analytics
-- Part 1: National waiting list (monthly snapshots, Jan 2018 to Mar 2021)
-- 01  Star schema
-- Engine: DuckDB (ANSI SQL; ports to SQL Server with minor type changes)
--
-- Grain: one row per month end x specialty x case type x age profile x
-- adult/child x time band. Each month is a SNAPSHOT of everyone waiting on
-- that day, so totals must never be summed across months.
-- =====================================================================

DROP TABLE IF EXISTS fact_waiting_list;
DROP TABLE IF EXISTS dim_month;
DROP TABLE IF EXISTS dim_specialty;
DROP TABLE IF EXISTS dim_case_type;
DROP TABLE IF EXISTS dim_age_profile;
DROP TABLE IF EXISTS dim_time_band;

CREATE TABLE dim_month (
    month_key     INTEGER PRIMARY KEY,        -- yyyymm
    month_end     DATE NOT NULL,
    year          SMALLINT NOT NULL,
    month_no      SMALLINT NOT NULL,
    month_label   VARCHAR(8) NOT NULL,        -- Mar 2021
    period        VARCHAR(12) NOT NULL        -- Before COVID (to Mar 2020) / COVID period
);

CREATE TABLE dim_specialty (
    specialty_key   INTEGER PRIMARY KEY,
    specialty_name  VARCHAR(60) NOT NULL
);

CREATE TABLE dim_case_type (
    case_type_key   INTEGER PRIMARY KEY,
    case_type       VARCHAR(12) NOT NULL,     -- Outpatient / Day Case / Inpatient
    care_setting    VARCHAR(30) NOT NULL      -- Outpatient appointment / Hospital treatment
);

CREATE TABLE dim_age_profile (
    age_profile_key INTEGER PRIMARY KEY,
    age_profile     VARCHAR(14) NOT NULL,     -- 0-15 / 16-64 / 65+ / Not recorded
    sort_order      SMALLINT NOT NULL
);

CREATE TABLE dim_time_band (
    time_band_key   INTEGER PRIMARY KEY,
    time_band       VARCHAR(14) NOT NULL,     -- 0-3 Months ... 18+ Months, Not recorded
    months_from     SMALLINT NOT NULL,
    sort_order      SMALLINT NOT NULL,
    is_over_12      BOOLEAN NOT NULL,         -- waiting 12 months or more
    is_over_18      BOOLEAN NOT NULL          -- waiting 18 months or more
);

CREATE TABLE fact_waiting_list (
    month_key        INTEGER NOT NULL REFERENCES dim_month(month_key),
    specialty_key    INTEGER NOT NULL REFERENCES dim_specialty(specialty_key),
    case_type_key    INTEGER NOT NULL REFERENCES dim_case_type(case_type_key),
    age_profile_key  INTEGER NOT NULL REFERENCES dim_age_profile(age_profile_key),
    time_band_key    INTEGER NOT NULL REFERENCES dim_time_band(time_band_key),
    adult_child      VARCHAR(12) NOT NULL,
    patients         INTEGER NOT NULL
);
