-- =====================================================================
-- 04  Data quality checks
-- "Blocking" checks must return 0. "Flag" checks report known source
-- issues that are kept visible in the report instead of hidden.
-- =====================================================================
SELECT 'Blocking' AS level, 'Row count matches staging' AS check_name,
       ABS((SELECT COUNT(*) FROM fact_visit) - (SELECT COUNT(*) FROM stg_visits)) AS failures
UNION ALL
SELECT 'Blocking', 'Duplicate visit IDs', COUNT(*) - COUNT(DISTINCT visit_id) FROM fact_visit
UNION ALL
SELECT 'Blocking', 'Negative wait to consultation', COUNT(*) FROM fact_visit WHERE wait_to_consult_min < 0
UNION ALL
SELECT 'Blocking', 'Negative money values', COUNT(*) FROM fact_visit
       WHERE medication_revenue < 0 OR consultation_revenue < 0 OR lab_cost < 0
UNION ALL
SELECT 'Flag', 'Completion recorded before end of consultation', COUNT(*) FROM fact_visit WHERE time_sequence_error;
