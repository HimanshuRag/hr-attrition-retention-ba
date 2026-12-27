# KPI Definitions

All KPIs are calculated in SQLite from the IBM HR Analytics Employee Attrition & Performance **fictional/synthetic sample data** (1,470 employee records). The extract is a single snapshot with an attrition flag; it has no leaving dates, so every rate below is a snapshot attrition share, not an annualised turnover rate.

| ID | KPI | Definition | Formula (SQL logic) | Grain | Value |
|---|---|---|---|---|---:|
| K01 | Headcount | Employee records in the snapshot | `COUNT(*)` | Company | 1,470 |
| K02 | Leavers | Records with Attrition = Yes | `SUM(left_flag)` | Company | 237 |
| K03 | Attrition rate | Leavers / headcount | `100 * SUM(left_flag) / COUNT(*)` | Company, segment | 16.12% |
| K04 | Active employees | Records with Attrition = No | `SUM(1 - left_flag)` | Company | 1,233 |
| K05 | Segment attrition rate | K03 within a segment value | as K03, `GROUP BY` segment | Segment | see `kpi_segment_attrition.csv` |
| K06 | Attrition index vs overall | Segment rate / overall rate; > 1 means above average | `(segment rate) / (overall rate)` | Segment | e.g. Sales Representative 2.47 |
| K07 | Share of leavers | Segment leavers / all leavers | `100 * segment leavers / 237` | Segment | e.g. OverTime = Yes 53.59% |
| K08 | Overtime share | Employees working overtime / headcount | `100 * overtime employees / 1,470` | Company | 28.30% |
| K09 | Leaver monthly income | Sum of MonthlyIncome for leavers (income units as recorded; currency not stated in the source) | `SUM(monthly_income) WHERE left_flag = 1` | Company | 1,134,541 |
| K10 | Average monthly income, leavers vs active | Mean MonthlyIncome by attrition status | `AVG(monthly_income)` | Status | 4,787.09 vs 6,832.74 |
| K11 | Retention risk score | Points from eight rules (below), 0-10 | see rules | Employee | 0-10 |
| K12 | Risk tier | Low 0-1, Medium 2-3, High 4+ | `CASE` on K11 | Employee | 3 tiers |
| K13 | High-tier capture | Share of leavers in the High tier | `100 * High-tier leavers / 237` | Tier | 67.51% |
| K14 | Active high-risk queue | Active employees in the High tier | `COUNT(*) WHERE tier = High AND left_flag = 0` | Tier | 253 |
| K15 | Expected high-tier leavers (illustrative) | Active high-risk employees x observed High-tier attrition rate | `253 * 160 / 413` | Tier | 98.01 |
| K16 | Gross avoided cost (illustrative) | Leavers retained x average monthly income of active High-tier employees x replacement-cost months | `expected leavers * effectiveness * avg income * months` | Scenario | Base 904,091.27 |

## Retention risk score rules

| Rule | Condition | Points |
|---|---|---:|
| R1 | OverTime = Yes | 2 |
| R2 | YearsAtCompany <= 1 | 2 |
| R3 | JobLevel = 1 | 1 |
| R4 | JobSatisfaction <= 2 | 1 |
| R5 | BusinessTravel = Travel_Frequently | 1 |
| R6 | MaritalStatus = Single | 1 |
| R7 | StockOptionLevel = 0 | 1 |
| R8 | Age <= 25 | 1 |

Weights were chosen to be simple and explainable to HR business partners: the two strongest and most actionable associations (overtime and first-year tenure) carry 2 points. The score was fitted and evaluated on the same snapshot, so tier rates are in-sample descriptions, not out-of-sample predictions.

**Fairness guardrail.** Gender is deliberately excluded from the score. Marital status and age are sensitive attributes; they are included here only to demonstrate segmentation, and any real deployment should test whether removing them changes tier membership materially and review the score with HR, legal and employee representatives before it informs any individual conversation.

## Bands

- Tenure band (YearsAtCompany): 0-1, 2-3, 4-5, 6-10, 11+.
- Age band: 18-25, 26-35, 36-45, 46+.
- Early tenure: YearsAtCompany <= 1.
