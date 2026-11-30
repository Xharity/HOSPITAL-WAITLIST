-- =====================================================================
-- 02  Load the waiting list star schema from stg_waiting_list
-- stg_waiting_list holds the inpatient/day case and outpatient files
-- stacked, with text trimmed and column names aligned (python/build_database.py)
-- =====================================================================

INSERT INTO dim_month
SELECT DISTINCT
    year(archive_date) * 100 + month(archive_date),
    archive_date,
    year(archive_date),
    month(archive_date),
    strftime(archive_date, '%b %Y'),
    CASE WHEN archive_date <= DATE '2020-03-31' THEN 'Before COVID' ELSE 'COVID period' END
FROM stg_waiting_list;

INSERT INTO dim_specialty
SELECT ROW_NUMBER() OVER (ORDER BY specialty_name), specialty_name
FROM (SELECT DISTINCT specialty_name FROM stg_waiting_list) s;

INSERT INTO dim_case_type VALUES
    (1, 'Outpatient', 'Outpatient appointment'),
    (2, 'Day Case',   'Hospital treatment'),
    (3, 'Inpatient',  'Hospital treatment');

INSERT INTO dim_age_profile VALUES
    (1, '0-15', 1), (2, '16-64', 2), (3, '65+', 3), (4, 'Not recorded', 4);

INSERT INTO dim_time_band VALUES
    (1, '0-3 Months',   0,  1, FALSE, FALSE),
    (2, '3-6 Months',   3,  2, FALSE, FALSE),
    (3, '6-9 Months',   6,  3, FALSE, FALSE),
    (4, '9-12 Months',  9,  4, FALSE, FALSE),
    (5, '12-15 Months', 12, 5, TRUE,  FALSE),
    (6, '15-18 Months', 15, 6, TRUE,  FALSE),
    (7, '18+ Months',   18, 7, TRUE,  TRUE),
    (8, 'Not recorded', -1, 8, FALSE, FALSE);

INSERT INTO fact_waiting_list
SELECT
    year(s.archive_date) * 100 + month(s.archive_date),
    sp.specialty_key,
    ct.case_type_key,
    ap.age_profile_key,
    tb.time_band_key,
    s.adult_child,
    s.patients
FROM stg_waiting_list s
JOIN dim_specialty   sp ON sp.specialty_name = s.specialty_name
JOIN dim_case_type   ct ON ct.case_type      = s.case_type
JOIN dim_age_profile ap ON ap.age_profile    = s.age_profile
JOIN dim_time_band   tb ON tb.time_band      = s.time_band;
