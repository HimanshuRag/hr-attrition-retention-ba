# Tableau Specification: HR Attrition & Retention Dashboard

Data source: `outputs/tables/tableau_employee_extract.csv` (one row per employee, 1,470 rows), produced by the view `tableau_employee_extract` in `sql/03_retention_risk_score.sql`. IBM fictional/synthetic sample data.

## 1. Fields

| Field | Type | Role | Notes |
|---|---|---|---|
| employee_id | Number (whole) | Dimension | Distinct count = headcount |
| attrition | String | Dimension | Yes / No |
| left_flag | Number | Measure | 1 = leaver |
| department, job_role, business_travel, marital_status, overtime | String | Dimension | Filters |
| job_level, job_satisfaction, environment_satisfaction, stock_option_level, work_life_balance | Number | Dimension | Ordinal |
| tenure_band, tenure_band_order | String / Number | Dimension | Sort tenure_band by tenure_band_order |
| age_band | String | Dimension | 18-25, 26-35, 36-45, 46+ |
| monthly_income | Number | Measure | Income units as recorded |
| risk_score, risk_tier, risk_tier_order | Number / String / Number | Dimension | Sort risk_tier by risk_tier_order |
| gender | String | Dimension | Fairness monitoring only; not a scoring input |

## 2. Calculated fields

```
// Headcount
COUNTD([employee_id])

// Leavers
SUM([left_flag])

// Attrition Rate
SUM([left_flag]) / COUNTD([employee_id])

// Overall Attrition Rate (LOD, unaffected by dimension filters except data-source filters)
{ FIXED : SUM([left_flag]) / COUNTD([employee_id]) }

// Attrition Index vs Overall
[Attrition Rate] / [Overall Attrition Rate]

// Share of Leavers
SUM([left_flag]) / { FIXED : SUM([left_flag]) }

// Active High-Risk Employees
COUNTD(IF [risk_tier] = "High (4+)" AND [left_flag] = 0 THEN [employee_id] END)

// Above Overall Flag (for colour)
IF [Attrition Rate] > [Overall Attrition Rate] THEN "Above overall" ELSE "At or below overall" END
```

Format Attrition Rate and Share of Leavers as percentage with 2 decimals; Attrition Index as number with 2 decimals.

## 3. Dashboard pages

### Page 1 - Attrition overview
- KPI tiles: Headcount (1,470), Leavers (237), Attrition Rate (16.12%), Overtime share (28.30%).
- Bar: Attrition Rate by Department; reference line at Overall Attrition Rate.
- Bar: Attrition Rate by Job Role, sorted descending.
- Filters: Department, Job Role, Overtime.

### Page 2 - Drivers
- Bar: Attrition Rate by tenure_band (sorted by tenure_band_order).
- Heat map: Overtime (rows) x tenure_band (columns), colour = Attrition Rate, label = headcount.
- Bar: Attrition Rate by JobSatisfaction and EnvironmentSatisfaction.

### Page 3 - Retention risk tiers
- Stacked or grouped bar: employees and leavers by risk_tier.
- Table: risk_tier, employees, leavers, Attrition Rate, Share of Leavers.
- Line: Attrition Rate by risk_score (0-10).
- Active High-tier list by department for HRBPs (HR role only).

### Page 4 - Illustrative retention business case
- Parameter: Replacement cost months (6 / 9 / 12) and Retention effectiveness (10% / 20% / 30%).
- Text table of scenario outputs from `business_case_scenarios.csv`, labelled "Illustrative Operational Assumptions".

## 4. Row-level security
Create a user-entitlement table mapping Tableau username to role and department.
```
// HR Access
[Role] = "HR Analytics" OR [Role] = "CHRO"
OR ([Role] = "HRBP" AND [Department] = [department])
```
Apply as a data-source filter. Line managers see aggregated department views only, with no individual risk_tier or risk_score. Gender is available only to HR Analytics for fairness monitoring.

## 5. Refresh and validation
- Refresh monthly after `scripts/run_pipeline.py`.
- Validation checks after refresh: row count 1,470; SUM(left_flag) = 237; tier counts 439 / 618 / 413.
