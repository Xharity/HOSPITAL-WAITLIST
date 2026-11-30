-- =====================================================================
-- 03  Waiting list analysis views
-- Every view works on month-end snapshots. "Latest" is the last month in
-- the data; comparisons use the same month a year earlier.
-- =====================================================================

-- Q1. How big is the list each month, by case type?
CREATE OR REPLACE VIEW vw_wl_monthly_by_case_type AS
SELECT
    m.month_end,
    m.month_label,
    c.case_type,
    SUM(f.patients)                                                            AS patients,
    SUM(CASE WHEN t.is_over_12 THEN f.patients ELSE 0 END)                     AS over_12_months,
    SUM(CASE WHEN t.is_over_18 THEN f.patients ELSE 0 END)                     AS over_18_months,
    ROUND(SUM(CASE WHEN t.is_over_12 THEN f.patients ELSE 0 END) * 1.0 / SUM(f.patients), 4) AS share_over_12
FROM fact_waiting_list f
JOIN dim_month m     ON m.month_key = f.month_key
JOIN dim_case_type c ON c.case_type_key = f.case_type_key
JOIN dim_time_band t ON t.time_band_key = f.time_band_key
GROUP BY m.month_end, m.month_label, c.case_type;

-- Q2. Whole list each month, with change on the same month last year
CREATE OR REPLACE VIEW vw_wl_monthly_total AS
WITH t AS (
    SELECT month_end, month_label,
           SUM(patients) AS patients,
           SUM(over_12_months) AS over_12_months,
           SUM(over_18_months) AS over_18_months
    FROM vw_wl_monthly_by_case_type
    GROUP BY month_end, month_label
)
SELECT
    t.*,
    ROUND(over_12_months * 1.0 / patients, 4)                                  AS share_over_12,
    LAG(patients, 12) OVER (ORDER BY month_end)                                AS patients_same_month_ly,
    ROUND(patients * 1.0 / LAG(patients, 12) OVER (ORDER BY month_end) - 1, 4) AS yoy_change
FROM t;

-- Q3. Age profile each month, with share waiting over a year
CREATE OR REPLACE VIEW vw_wl_monthly_by_age AS
SELECT
    m.month_end,
    a.age_profile,
    a.sort_order,
    SUM(f.patients)                                                            AS patients,
    ROUND(SUM(CASE WHEN t.is_over_12 THEN f.patients ELSE 0 END) * 1.0 / SUM(f.patients), 4) AS share_over_12
FROM fact_waiting_list f
JOIN dim_month m       ON m.month_key = f.month_key
JOIN dim_age_profile a ON a.age_profile_key = f.age_profile_key
JOIN dim_time_band t   ON t.time_band_key = f.time_band_key
GROUP BY m.month_end, a.age_profile, a.sort_order;

-- Q4. Specialties in the latest month, ranked, with long waits
CREATE OR REPLACE VIEW vw_wl_specialty_latest AS
SELECT
    s.specialty_name,
    SUM(f.patients)                                                            AS patients,
    SUM(CASE WHEN t.is_over_12 THEN f.patients ELSE 0 END)                     AS over_12_months,
    ROUND(SUM(CASE WHEN t.is_over_12 THEN f.patients ELSE 0 END) * 1.0 / SUM(f.patients), 4) AS share_over_12,
    ROUND(SUM(f.patients) * 1.0 / SUM(SUM(f.patients)) OVER (), 4)             AS share_of_list,
    RANK() OVER (ORDER BY SUM(f.patients) DESC)                                AS size_rank
FROM fact_waiting_list f
JOIN dim_specialty s ON s.specialty_key = f.specialty_key
JOIN dim_time_band t ON t.time_band_key = f.time_band_key
WHERE f.month_key = (SELECT MAX(month_key) FROM fact_waiting_list)
GROUP BY s.specialty_name;

-- Q5. Time band mix by age profile in the latest month
CREATE OR REPLACE VIEW vw_wl_time_band_by_age_latest AS
SELECT
    a.age_profile,
    a.sort_order AS age_sort,
    t.time_band,
    t.sort_order AS band_sort,
    SUM(f.patients)                                                            AS patients,
    ROUND(SUM(f.patients) * 1.0 / SUM(SUM(f.patients)) OVER (PARTITION BY a.age_profile), 4) AS share_of_age
FROM fact_waiting_list f
JOIN dim_age_profile a ON a.age_profile_key = f.age_profile_key
JOIN dim_time_band t   ON t.time_band_key = f.time_band_key
WHERE f.month_key = (SELECT MAX(month_key) FROM fact_waiting_list)
GROUP BY a.age_profile, a.sort_order, t.time_band, t.sort_order;
