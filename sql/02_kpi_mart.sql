-- 02_kpi_mart.sql (SQLite)
-- KPI mart: overall attrition, segment rates, overtime x tenure interaction.

DROP VIEW IF EXISTS kpi_overall;
CREATE VIEW kpi_overall AS
SELECT
    COUNT(*)                                                        AS employees,
    SUM(left_flag)                                                  AS leavers,
    SUM(1 - left_flag)                                              AS active_employees,
    ROUND(100.0 * SUM(left_flag) / COUNT(*), 2)                      AS attrition_rate_pct,
    SUM(CASE WHEN left_flag = 1 THEN monthly_income ELSE 0 END)      AS leaver_monthly_income,
    ROUND(AVG(CASE WHEN left_flag = 1 THEN monthly_income END), 2)   AS avg_monthly_income_leavers,
    ROUND(AVG(CASE WHEN left_flag = 0 THEN monthly_income END), 2)   AS avg_monthly_income_active,
    SUM(CASE WHEN overtime = 'Yes' THEN 1 ELSE 0 END)                AS overtime_employees,
    ROUND(100.0 * SUM(CASE WHEN overtime = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 2) AS overtime_share_pct
FROM employees;

-- Segment attrition. One row per segment value; index vs overall = segment rate / overall rate.
DROP VIEW IF EXISTS kpi_segment_attrition;
CREATE VIEW kpi_segment_attrition AS
WITH seg AS (
    SELECT 'OverTime' AS dimension, overtime AS segment, 1 AS segment_order, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'Department', department, 1, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'JobRole', job_role, 1, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'BusinessTravel', business_travel, 1, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'MaritalStatus', marital_status, 1, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'JobLevel', 'Level ' || job_level, job_level, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'TenureBand', tenure_band, tenure_band_order, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'AgeBand', age_band, age_band_order, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'StockOptionLevel', 'Level ' || stock_option_level, stock_option_level, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'JobSatisfaction', 'Score ' || job_satisfaction, job_satisfaction, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'EnvironmentSatisfaction', 'Score ' || environment_satisfaction, environment_satisfaction, left_flag, monthly_income FROM employees
    UNION ALL SELECT 'WorkLifeBalance', 'Score ' || work_life_balance, work_life_balance, left_flag, monthly_income FROM employees
),
overall AS (SELECT 1.0 * SUM(left_flag) / COUNT(*) AS r FROM employees)
SELECT
    s.dimension,
    s.segment,
    MIN(s.segment_order)                                          AS segment_order,
    COUNT(*)                                                      AS employees,
    SUM(s.left_flag)                                              AS leavers,
    ROUND(100.0 * SUM(s.left_flag) / COUNT(*), 2)                  AS attrition_rate_pct,
    ROUND((1.0 * SUM(s.left_flag) / COUNT(*)) / (SELECT r FROM overall), 2) AS attrition_index_vs_overall,
    ROUND(100.0 * SUM(s.left_flag) / (SELECT SUM(left_flag) FROM employees), 2) AS share_of_leavers_pct,
    SUM(CASE WHEN s.left_flag = 1 THEN s.monthly_income ELSE 0 END) AS leaver_monthly_income
FROM seg s
GROUP BY s.dimension, s.segment;

DROP VIEW IF EXISTS kpi_overtime_tenure;
CREATE VIEW kpi_overtime_tenure AS
SELECT
    overtime,
    CASE WHEN years_at_company <= 1 THEN 'Early tenure (0-1 yrs)' ELSE 'Tenure 2+ yrs' END AS tenure_group,
    COUNT(*)                                          AS employees,
    SUM(left_flag)                                    AS leavers,
    ROUND(100.0 * SUM(left_flag) / COUNT(*), 2)        AS attrition_rate_pct
FROM employees
GROUP BY overtime, tenure_group;

DROP VIEW IF EXISTS kpi_overtime_job_satisfaction;
CREATE VIEW kpi_overtime_job_satisfaction AS
SELECT
    overtime,
    job_satisfaction,
    COUNT(*)                                          AS employees,
    SUM(left_flag)                                    AS leavers,
    ROUND(100.0 * SUM(left_flag) / COUNT(*), 2)        AS attrition_rate_pct
FROM employees
GROUP BY overtime, job_satisfaction;
