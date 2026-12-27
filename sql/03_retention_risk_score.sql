-- 03_retention_risk_score.sql (SQLite)
-- Transparent, rules-based retention risk score. Descriptive segmentation of associations
-- in a snapshot; not a validated predictive model and not for individual employment decisions.
--
-- Points:
--   OverTime = Yes                 2
--   YearsAtCompany <= 1            2
--   JobLevel = 1                   1
--   JobSatisfaction <= 2           1
--   BusinessTravel = Travel_Frequently 1
--   MaritalStatus = Single         1
--   StockOptionLevel = 0           1
--   Age <= 25                      1
-- Tiers: Low 0-1, Medium 2-3, High 4+

DROP VIEW IF EXISTS risk_scored_employees;
CREATE VIEW risk_scored_employees AS
SELECT
    e.*,
      2 * (overtime = 'Yes')
    + 2 * (years_at_company <= 1)
    + 1 * (job_level = 1)
    + 1 * (job_satisfaction <= 2)
    + 1 * (business_travel = 'Travel_Frequently')
    + 1 * (marital_status = 'Single')
    + 1 * (stock_option_level = 0)
    + 1 * (age <= 25)                                   AS risk_score
FROM employees e;

DROP VIEW IF EXISTS risk_tiered_employees;
CREATE VIEW risk_tiered_employees AS
SELECT
    r.*,
    CASE WHEN risk_score <= 1 THEN 'Low (0-1)'
         WHEN risk_score <= 3 THEN 'Medium (2-3)'
         ELSE 'High (4+)' END                           AS risk_tier,
    CASE WHEN risk_score <= 1 THEN 1
         WHEN risk_score <= 3 THEN 2
         ELSE 3 END                                     AS risk_tier_order
FROM risk_scored_employees r;

DROP VIEW IF EXISTS kpi_risk_score_distribution;
CREATE VIEW kpi_risk_score_distribution AS
SELECT risk_score,
       COUNT(*)                                   AS employees,
       SUM(left_flag)                             AS leavers,
       ROUND(100.0 * SUM(left_flag) / COUNT(*), 2) AS attrition_rate_pct
FROM risk_tiered_employees
GROUP BY risk_score;

DROP VIEW IF EXISTS kpi_risk_tier_summary;
CREATE VIEW kpi_risk_tier_summary AS
SELECT
    risk_tier,
    risk_tier_order,
    COUNT(*)                                                        AS employees,
    SUM(left_flag)                                                  AS leavers,
    SUM(1 - left_flag)                                              AS active_employees,
    ROUND(100.0 * SUM(left_flag) / COUNT(*), 2)                      AS attrition_rate_pct,
    ROUND(100.0 * SUM(left_flag) / (SELECT SUM(left_flag) FROM employees), 2) AS share_of_leavers_pct,
    SUM(CASE WHEN left_flag = 0 THEN monthly_income ELSE 0 END)      AS active_monthly_income,
    ROUND(1.0 * SUM(CASE WHEN left_flag = 0 THEN monthly_income ELSE 0 END) / SUM(1 - left_flag), 2) AS avg_monthly_income_active
FROM risk_tiered_employees
GROUP BY risk_tier, risk_tier_order;

-- Active (currently employed in the snapshot) High-tier employees by department: the stay-interview queue.
DROP VIEW IF EXISTS kpi_active_high_risk_by_department;
CREATE VIEW kpi_active_high_risk_by_department AS
SELECT department,
       COUNT(*)              AS active_high_risk_employees,
       SUM(monthly_income)   AS active_monthly_income
FROM risk_tiered_employees
WHERE risk_tier = 'High (4+)' AND left_flag = 0
GROUP BY department;

-- Tableau extract: one row per employee with bands, score and tier.
DROP VIEW IF EXISTS tableau_employee_extract;
CREATE VIEW tableau_employee_extract AS
SELECT employee_id, age, age_band, attrition, left_flag, business_travel, department, distance_from_home,
       environment_satisfaction, gender, job_level, job_role, job_satisfaction, marital_status,
       monthly_income, overtime, stock_option_level, work_life_balance, years_at_company,
       tenure_band, tenure_band_order, years_since_last_promotion, risk_score, risk_tier, risk_tier_order
FROM risk_tiered_employees;
