-- 01_data_quality_audit.sql (SQLite)
-- Profiles the IBM HR Analytics Employee Attrition & Performance sample extract.

DROP VIEW IF EXISTS dq_audit_summary;
CREATE VIEW dq_audit_summary AS
SELECT 1 AS check_order, 'Row count' AS check_name, COUNT(*) AS result, 'Expected 1,470' AS treatment FROM raw_employees
UNION ALL SELECT 2, 'Distinct EmployeeNumber', COUNT(DISTINCT EmployeeNumber), 'Primary key candidate' FROM raw_employees
UNION ALL SELECT 3, 'Duplicate EmployeeNumber', COUNT(*) - COUNT(DISTINCT EmployeeNumber), 'None expected' FROM raw_employees
UNION ALL SELECT 4, 'Rows with any blank field', SUM(CASE WHEN Age IS NULL OR Attrition IS NULL OR Department IS NULL OR JobRole IS NULL OR MonthlyIncome IS NULL OR OverTime IS NULL OR YearsAtCompany IS NULL THEN 1 ELSE 0 END), 'None expected' FROM raw_employees
UNION ALL SELECT 5, 'Attrition outside Yes/No', SUM(CASE WHEN Attrition NOT IN ('Yes','No') THEN 1 ELSE 0 END), 'None expected' FROM raw_employees
UNION ALL SELECT 6, 'Constant column EmployeeCount', COUNT(DISTINCT EmployeeCount), 'Single value; excluded from analysis' FROM raw_employees
UNION ALL SELECT 7, 'Constant column Over18', COUNT(DISTINCT Over18), 'Single value; excluded from analysis' FROM raw_employees
UNION ALL SELECT 8, 'Constant column StandardHours', COUNT(DISTINCT StandardHours), 'Single value; excluded from analysis' FROM raw_employees
UNION ALL SELECT 9, 'YearsAtCompany > TotalWorkingYears', SUM(CASE WHEN YearsAtCompany > TotalWorkingYears THEN 1 ELSE 0 END), 'Consistency check' FROM raw_employees
UNION ALL SELECT 10, 'YearsInCurrentRole > YearsAtCompany', SUM(CASE WHEN YearsInCurrentRole > YearsAtCompany THEN 1 ELSE 0 END), 'Consistency check' FROM raw_employees
UNION ALL SELECT 11, 'YearsSinceLastPromotion > YearsAtCompany', SUM(CASE WHEN YearsSinceLastPromotion > YearsAtCompany THEN 1 ELSE 0 END), 'Consistency check' FROM raw_employees
UNION ALL SELECT 12, 'YearsWithCurrManager > YearsAtCompany', SUM(CASE WHEN YearsWithCurrManager > YearsAtCompany THEN 1 ELSE 0 END), 'Consistency check' FROM raw_employees
UNION ALL SELECT 13, 'Age outside 18-60', SUM(CASE WHEN Age < 18 OR Age > 60 THEN 1 ELSE 0 END), 'Range check' FROM raw_employees
UNION ALL SELECT 14, 'MonthlyIncome <= 0', SUM(CASE WHEN MonthlyIncome <= 0 THEN 1 ELSE 0 END), 'Range check' FROM raw_employees
UNION ALL SELECT 15, 'Satisfaction scores outside 1-4', SUM(CASE WHEN JobSatisfaction NOT BETWEEN 1 AND 4 OR EnvironmentSatisfaction NOT BETWEEN 1 AND 4 OR RelationshipSatisfaction NOT BETWEEN 1 AND 4 OR WorkLifeBalance NOT BETWEEN 1 AND 4 THEN 1 ELSE 0 END), 'Domain check' FROM raw_employees;

-- Analysis table: drops the three constant columns and adds typed flags and bands.
DROP TABLE IF EXISTS employees;
CREATE TABLE employees AS
SELECT
    EmployeeNumber                                   AS employee_id,
    Age                                              AS age,
    Attrition                                        AS attrition,
    CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END    AS left_flag,
    BusinessTravel                                   AS business_travel,
    Department                                       AS department,
    DistanceFromHome                                 AS distance_from_home,
    Education                                        AS education,
    EducationField                                   AS education_field,
    EnvironmentSatisfaction                          AS environment_satisfaction,
    Gender                                           AS gender,
    JobInvolvement                                   AS job_involvement,
    JobLevel                                         AS job_level,
    JobRole                                          AS job_role,
    JobSatisfaction                                  AS job_satisfaction,
    MaritalStatus                                    AS marital_status,
    MonthlyIncome                                    AS monthly_income,
    NumCompaniesWorked                               AS num_companies_worked,
    OverTime                                         AS overtime,
    PercentSalaryHike                                AS percent_salary_hike,
    PerformanceRating                                AS performance_rating,
    RelationshipSatisfaction                         AS relationship_satisfaction,
    StockOptionLevel                                 AS stock_option_level,
    TotalWorkingYears                                AS total_working_years,
    TrainingTimesLastYear                            AS training_times_last_year,
    WorkLifeBalance                                  AS work_life_balance,
    YearsAtCompany                                   AS years_at_company,
    YearsInCurrentRole                               AS years_in_current_role,
    YearsSinceLastPromotion                          AS years_since_last_promotion,
    YearsWithCurrManager                             AS years_with_curr_manager,
    CASE
        WHEN YearsAtCompany <= 1  THEN '0-1'
        WHEN YearsAtCompany <= 3  THEN '2-3'
        WHEN YearsAtCompany <= 5  THEN '4-5'
        WHEN YearsAtCompany <= 10 THEN '6-10'
        ELSE '11+'
    END                                              AS tenure_band,
    CASE
        WHEN YearsAtCompany <= 1  THEN 1
        WHEN YearsAtCompany <= 3  THEN 2
        WHEN YearsAtCompany <= 5  THEN 3
        WHEN YearsAtCompany <= 10 THEN 4
        ELSE 5
    END                                              AS tenure_band_order,
    CASE
        WHEN Age <= 25 THEN '18-25'
        WHEN Age <= 35 THEN '26-35'
        WHEN Age <= 45 THEN '36-45'
        ELSE '46+'
    END                                              AS age_band,
    CASE
        WHEN Age <= 25 THEN 1
        WHEN Age <= 35 THEN 2
        WHEN Age <= 45 THEN 3
        ELSE 4
    END                                              AS age_band_order
FROM raw_employees;

CREATE UNIQUE INDEX IF NOT EXISTS ix_employees_id ON employees (employee_id);
