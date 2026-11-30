-- =====================================================================
-- 04  Waiting list data quality checks
-- "Blocking" checks must return 0. "Flag" checks report known source
-- issues that are kept visible instead of hidden.
-- =====================================================================
SELECT 'Blocking' AS level, 'Row count matches staging' AS check_name,
       ABS((SELECT COUNT(*) FROM fact_waiting_list) - (SELECT COUNT(*) FROM stg_waiting_list)) AS failures
UNION ALL
SELECT 'Blocking', 'Patients total matches staging',
       ABS((SELECT SUM(patients) FROM fact_waiting_list) - (SELECT SUM(patients) FROM stg_waiting_list))
UNION ALL
SELECT 'Blocking', 'Negative or zero patient counts', COUNT(*) FROM fact_waiting_list WHERE patients <= 0
UNION ALL
SELECT 'Blocking', 'Months missing from the series',
       (SELECT 39 - COUNT(*) FROM dim_month)
UNION ALL
SELECT 'Flag', 'Rows with age profile not recorded',
       COUNT(*) FROM fact_waiting_list f JOIN dim_age_profile a USING (age_profile_key) WHERE a.age_profile = 'Not recorded'
UNION ALL
SELECT 'Flag', 'Rows where the time band was missing in the source',
       (SELECT COUNT(*) FROM stg_waiting_list WHERE time_band_was_missing);
