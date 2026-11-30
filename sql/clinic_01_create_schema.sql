-- =====================================================================
-- Outpatient Clinic Operations Analytics
-- 01  Star schema
-- Engine: DuckDB (ANSI SQL; ports to SQL Server with minor type changes)
-- =====================================================================

DROP TABLE IF EXISTS fact_visit;
DROP TABLE IF EXISTS dim_date;
DROP TABLE IF EXISTS dim_hour;
DROP TABLE IF EXISTS dim_doctor_type;
DROP TABLE IF EXISTS dim_payer;

CREATE TABLE dim_date (
    date_key      INTEGER PRIMARY KEY,          -- yyyymmdd
    full_date     DATE NOT NULL,
    day_name      VARCHAR(9) NOT NULL,
    day_of_week   SMALLINT NOT NULL,            -- 1 = Monday
    is_weekend    BOOLEAN NOT NULL
);

CREATE TABLE dim_hour (
    hour_key      SMALLINT PRIMARY KEY,         -- 0..23, hour of arrival
    hour_label    VARCHAR(5) NOT NULL,          -- 09:00
    session       VARCHAR(16) NOT NULL          -- Morning peak / Midday / Afternoon / Evening / Night
);

CREATE TABLE dim_doctor_type (
    doctor_type_key  INTEGER PRIMARY KEY,
    doctor_type      VARCHAR(10) NOT NULL,      -- as recorded
    doctor_type_desc VARCHAR(40) NOT NULL
);

CREATE TABLE dim_payer (
    payer_key     INTEGER PRIMARY KEY,
    payer         VARCHAR(12) NOT NULL,         -- financial class as recorded
    payer_group   VARCHAR(12) NOT NULL          -- Self pay / Third party
);

CREATE TABLE fact_visit (
    visit_id                 VARCHAR(10) PRIMARY KEY,
    date_key                 INTEGER  NOT NULL REFERENCES dim_date(date_key),
    arrival_hour_key         SMALLINT NOT NULL REFERENCES dim_hour(hour_key),
    doctor_type_key          INTEGER  NOT NULL REFERENCES dim_doctor_type(doctor_type_key),
    payer_key                INTEGER  NOT NULL REFERENCES dim_payer(payer_key),
    wait_to_consult_min      DECIMAL(8,2) NOT NULL,   -- entry to end of consultation
    post_consult_min         DECIMAL(8,2),            -- end of consultation to completion; NULL when times are out of order
    medication_revenue       DECIMAL(12,2) NOT NULL,
    consultation_revenue     DECIMAL(12,2) NOT NULL,
    lab_cost                 DECIMAL(12,2) NOT NULL,
    has_lab_test             BOOLEAN NOT NULL,
    time_sequence_error      BOOLEAN NOT NULL         -- completion recorded before end of consultation
);
