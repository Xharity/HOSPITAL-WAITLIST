-- =====================================================================
-- 03  Analysis views: one view per business question
-- A "long wait" is more than 60 minutes from arrival to end of consultation
-- =====================================================================

-- Q1. How long do patients wait overall?
CREATE OR REPLACE VIEW vw_wait_summary AS
SELECT
    COUNT(*)                                                            AS visits,
    ROUND(MEDIAN(wait_to_consult_min), 1)                               AS median_wait_min,
    ROUND(quantile_cont(wait_to_consult_min, 0.9), 1)                   AS p90_wait_min,
    ROUND(AVG(CASE WHEN wait_to_consult_min > 60  THEN 1.0 ELSE 0 END), 4) AS share_over_60,
    ROUND(AVG(CASE WHEN wait_to_consult_min > 120 THEN 1.0 ELSE 0 END), 4) AS share_over_120
FROM fact_visit;

-- Q2. When do patients arrive, and when are the waits worst?
CREATE OR REPLACE VIEW vw_wait_by_hour AS
SELECT
    h.hour_key,
    h.hour_label,
    h.session,
    COUNT(*)                                                            AS visits,
    ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)                    AS share_of_visits,
    ROUND(MEDIAN(f.wait_to_consult_min), 1)                             AS median_wait_min,
    ROUND(quantile_cont(f.wait_to_consult_min, 0.9), 1)                 AS p90_wait_min,
    ROUND(AVG(CASE WHEN f.wait_to_consult_min > 60 THEN 1.0 ELSE 0 END), 4) AS share_over_60
FROM fact_visit f
JOIN dim_hour h ON h.hour_key = f.arrival_hour_key
GROUP BY h.hour_key, h.hour_label, h.session;

-- Q3. Does the type of doctor change the wait?
CREATE OR REPLACE VIEW vw_wait_by_doctor_type AS
SELECT
    d.doctor_type,
    d.doctor_type_desc,
    COUNT(*)                                                            AS visits,
    ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)                    AS share_of_visits,
    ROUND(MEDIAN(f.wait_to_consult_min), 1)                             AS median_wait_min,
    ROUND(AVG(CASE WHEN f.wait_to_consult_min > 60 THEN 1.0 ELSE 0 END), 4) AS share_over_60
FROM fact_visit f
JOIN dim_doctor_type d ON d.doctor_type_key = f.doctor_type_key
GROUP BY d.doctor_type, d.doctor_type_desc;

-- Q4. Doctor mix in the morning peak versus the rest of the day
CREATE OR REPLACE VIEW vw_doctor_mix_by_session AS
SELECT
    h.session,
    d.doctor_type,
    COUNT(*)                                                            AS visits,
    ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (PARTITION BY h.session), 4) AS share_of_session
FROM fact_visit f
JOIN dim_hour h        ON h.hour_key = f.arrival_hour_key
JOIN dim_doctor_type d ON d.doctor_type_key = f.doctor_type_key
GROUP BY h.session, d.doctor_type;

-- Q5. What does each payer group bring in per visit?
CREATE OR REPLACE VIEW vw_revenue_by_payer AS
SELECT
    p.payer,
    p.payer_group,
    COUNT(*)                                                            AS visits,
    ROUND(COUNT(*) * 1.0 / SUM(COUNT(*)) OVER (), 4)                    AS share_of_visits,
    ROUND(SUM(f.medication_revenue + f.consultation_revenue), 2)        AS revenue,
    ROUND(AVG(f.medication_revenue + f.consultation_revenue), 2)        AS revenue_per_visit,
    ROUND(AVG(f.medication_revenue), 2)                                 AS medication_per_visit,
    ROUND(AVG(f.consultation_revenue), 2)                               AS consultation_per_visit,
    ROUND(AVG(f.lab_cost), 2)                                           AS lab_cost_per_visit,
    ROUND(AVG(f.medication_revenue + f.consultation_revenue - f.lab_cost), 2) AS net_revenue_per_visit,
    ROUND(AVG(CASE WHEN f.medication_revenue > 0 THEN 1.0 ELSE 0 END), 4) AS share_with_medication
FROM fact_visit f
JOIN dim_payer p ON p.payer_key = f.payer_key
GROUP BY p.payer, p.payer_group;

-- Q6. Daily load and wait (busiest days ranked)
CREATE OR REPLACE VIEW vw_daily AS
SELECT
    d.full_date,
    d.day_name,
    COUNT(*)                                                            AS visits,
    ROUND(MEDIAN(f.wait_to_consult_min), 1)                             AS median_wait_min,
    RANK() OVER (ORDER BY COUNT(*) DESC)                                AS busiest_rank
FROM fact_visit f
JOIN dim_date d ON d.date_key = f.date_key
GROUP BY d.full_date, d.day_name;

-- Q7. Where does the visit time go: before or after the doctor?
CREATE OR REPLACE VIEW vw_visit_time_by_session AS
SELECT
    h.session,
    COUNT(*)                                                            AS visits,
    ROUND(MEDIAN(f.wait_to_consult_min), 1)                             AS median_wait_min,
    ROUND(MEDIAN(f.post_consult_min), 1)                                AS median_post_min,
    ROUND(SUM(f.wait_to_consult_min) / SUM(f.wait_to_consult_min + f.post_consult_min), 4) AS share_of_time_before_doctor
FROM fact_visit f
JOIN dim_hour h ON h.hour_key = f.arrival_hour_key
WHERE NOT f.time_sequence_error
GROUP BY h.session;

-- Q8. Lab tests and lab cost by doctor type
CREATE OR REPLACE VIEW vw_lab_by_doctor_type AS
SELECT
    d.doctor_type,
    COUNT(*)                                                            AS visits,
    SUM(CASE WHEN f.has_lab_test THEN 1 ELSE 0 END)                     AS lab_tests,
    ROUND(AVG(CASE WHEN f.has_lab_test THEN 1.0 ELSE 0 END), 4)         AS lab_test_rate,
    ROUND(SUM(f.lab_cost), 2)                                           AS lab_cost,
    ROUND(SUM(f.lab_cost) / NULLIF(SUM(CASE WHEN f.has_lab_test THEN 1 ELSE 0 END), 0), 2) AS cost_per_test
FROM fact_visit f
JOIN dim_doctor_type d ON d.doctor_type_key = f.doctor_type_key
GROUP BY d.doctor_type;

-- Q9. Revenue, lab cost and net revenue in total
CREATE OR REPLACE VIEW vw_revenue_summary AS
SELECT
    ROUND(SUM(medication_revenue), 2)                                   AS medication_revenue,
    ROUND(SUM(consultation_revenue), 2)                                 AS consultation_revenue,
    ROUND(SUM(medication_revenue + consultation_revenue), 2)            AS revenue,
    ROUND(SUM(lab_cost), 2)                                             AS lab_cost,
    ROUND(SUM(medication_revenue + consultation_revenue - lab_cost), 2) AS net_revenue_after_lab
FROM fact_visit;
