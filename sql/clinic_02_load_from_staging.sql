-- =====================================================================
-- 02  Load the star schema from stg_visits
-- stg_visits holds the source sheet with money parsed to numbers and
-- times as text (see python/build_database.py)
-- =====================================================================

INSERT INTO dim_date
SELECT DISTINCT
    CAST(strftime(visit_date, '%Y%m%d') AS INTEGER),
    visit_date,
    dayname(visit_date),
    isodow(visit_date),
    isodow(visit_date) IN (6, 7)
FROM stg_visits;

INSERT INTO dim_hour
SELECT
    h,
    lpad(CAST(h AS VARCHAR), 2, '0') || ':00',
    CASE
        WHEN h BETWEEN 8 AND 11  THEN 'Morning peak'
        WHEN h BETWEEN 12 AND 13 THEN 'Midday'
        WHEN h BETWEEN 14 AND 17 THEN 'Afternoon'
        WHEN h BETWEEN 18 AND 21 THEN 'Evening'
        ELSE 'Night'
    END
FROM range(0, 24) t(h);

INSERT INTO dim_doctor_type
SELECT ROW_NUMBER() OVER (ORDER BY doctor_type), doctor_type,
       CASE doctor_type
            WHEN 'ANCHOR'   THEN 'Permanent clinic doctor'
            WHEN 'LOCUM'    THEN 'Locum (temporary cover) doctor'
            WHEN 'FLOATING' THEN 'Floating doctor across clinics'
            ELSE doctor_type END
FROM (SELECT DISTINCT doctor_type FROM stg_visits) d;

INSERT INTO dim_payer
SELECT ROW_NUMBER() OVER (ORDER BY financial_class), financial_class,
       CASE WHEN financial_class = 'PRIVATE' THEN 'Self pay' ELSE 'Third party' END
FROM (SELECT DISTINCT financial_class FROM stg_visits) p;

INSERT INTO fact_visit
WITH t AS (
    SELECT s.*,
           CAST(entry_time AS TIME)        AS t_entry,
           CAST(post_consult_time AS TIME) AS t_post,
           CAST(completion_time AS TIME)   AS t_done
    FROM stg_visits s
)
SELECT
    t.patient_id,
    CAST(strftime(t.visit_date, '%Y%m%d') AS INTEGER),
    hour(t.t_entry),
    d.doctor_type_key,
    p.payer_key,
    ROUND(date_diff('second', t.t_entry, t.t_post) / 60.0, 2),
    CASE WHEN t.t_done >= t.t_post THEN ROUND(date_diff('second', t.t_post, t.t_done) / 60.0, 2) END,
    t.medication_revenue,
    t.consultation_revenue,
    t.lab_cost,
    t.lab_cost > 0,
    t.t_done < t.t_post
FROM t
JOIN dim_doctor_type d ON d.doctor_type = t.doctor_type
JOIN dim_payer p       ON p.payer = t.financial_class;
