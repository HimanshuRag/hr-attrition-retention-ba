# HR Attrition & Retention Business Analysis

Business analyst case study on employee attrition: where leavers concentrate, how overtime and early tenure combine, an explainable retention risk score for prioritising stay interviews, and an illustrative retention business case.

**Author:** Himanshu Raghav ([GitHub: HimanshuRag](https://github.com/HimanshuRag)) · Business Analyst & Operations

## Data disclosure

The data is the **IBM HR Analytics Employee Attrition & Performance** dataset, which is **fictional data created by IBM data scientists** — synthetic sample data, not records of real employees. Every count, rate, segment and tier in this repository is calculated from this sample with SQLite. The extract is a single snapshot with an attrition flag and no leaving dates, so attrition rates are snapshot shares, not annualised turnover, and all relationships are associations, not proven causes. Business-case values are Illustrative Operational Assumptions.

## Executive summary

- The snapshot holds **1,470** employees, of whom **237** are leavers: an attrition rate of **16.12%**.
- **Overtime is the strongest single split.** Employees working overtime leave at **30.53%**, against **10.44%** for those who do not. Overtime employees are 28.30% of headcount but **53.59%** of leavers.
- **Early tenure matters.** Employees with 0-1 years at the company leave at **34.88%**, falling to **8.13%** for 11+ years.
- **The two combine.** Overtime with 0-1 years of tenure: **55.07%** attrition (69 employees). No overtime with 2+ years: **8.04%** (908 employees).
- **Roles.** Sales Representatives leave at **39.76%**, Laboratory Technicians at **23.94%**, and the HR role at **23.08%**. By department: Sales **20.63%**, Human Resources **19.05%**, Research & Development **13.84%**.
- **Other elevated segments.** Job level 1: **26.34%**; single employees: **25.53%**; frequent travellers: **24.91%**; no stock options: **24.41%**; age 18-25: **35.77%**.
- **Risk tiers.** A transparent 8-rule score places **413** employees in the High tier (4+ points), with **38.74%** attrition and **67.51%** of all leavers. **253** of them are still active and form the stay-interview queue.
- **Illustrative business case.** If the High-tier rate repeated, about **98.01** of the 253 active High-tier employees would leave. Retaining 20% of them at a replacement cost of 9 months of income avoids about **904,091.27** income units (base case).

## Key verified metrics

| Metric | Value |
|---|---:|
| Employees (rows) | 1,470 |
| Leavers | 237 |
| Active employees | 1,233 |
| Attrition rate | 16.12% |
| Duplicate EmployeeNumber | 0 |
| Overtime employees | 416 |
| Overtime share | 28.30% |
| Attrition rate, overtime = Yes | 30.53% |
| Attrition rate, overtime = No | 10.44% |
| Share of leavers, overtime = Yes | 53.59% |
| Attrition rate, tenure 0-1 | 34.88% |
| Attrition rate, tenure 11+ | 8.13% |
| Attrition rate, overtime Yes and tenure 0-1 | 55.07% |
| Attrition rate, overtime No and tenure 2+ | 8.04% |
| Attrition rate, Sales Representative | 39.76% |
| Attrition rate, Laboratory Technician | 23.94% |
| Attrition rate, Sales department | 20.63% |
| Attrition rate, job level 1 | 26.34% |
| Attrition rate, single | 25.53% |
| Attrition rate, travel frequently | 24.91% |
| Attrition rate, age 18-25 | 35.77% |
| Leaver monthly income (sum) | 1,134,541 |
| Low / Medium / High tier employees | 439 / 618 / 413 |
| High tier attrition rate | 38.74% |
| High tier share of leavers | 67.51% |
| Active High tier employees | 253 |
| Base-case illustrative gross avoided cost | 904,091.27 |

All values are produced by `scripts/run_pipeline.py` and stored in `outputs/tables/`. `tests/test_verification.py` checks every figure in this README against those outputs.

## Data-quality audit

| Check | Result | Treatment |
|---|---|---|
| Row count | 1,470 | As expected |
| Duplicate EmployeeNumber | 0 | None needed |
| Rows with blank key fields | 0 | None needed |
| EmployeeCount, Over18, StandardHours | 1 distinct value each | Constant columns excluded from analysis |
| YearsAtCompany above TotalWorkingYears | 0 | Consistent |
| YearsInCurrentRole, YearsSinceLastPromotion, YearsWithCurrManager above YearsAtCompany | 0 each | Consistent |
| Age outside 18-60, MonthlyIncome <= 0, satisfaction outside 1-4 | 0 each | Valid |

## Segment attrition

| Dimension | Segment | Employees | Leavers | Attrition rate | Index vs overall |
|---|---|---:|---:|---:|---:|
| OverTime | Yes | 416 | 127 | 30.53% | 1.89 |
| OverTime | No | 1,054 | 110 | 10.44% | 0.65 |
| Tenure | 0-1 | 215 | 75 | 34.88% | 2.16 |
| Tenure | 2-3 | 255 | 47 | 18.43% | 1.14 |
| Tenure | 4-5 | 306 | 40 | 13.07% | 0.81 |
| Tenure | 6-10 | 448 | 55 | 12.28% | 0.76 |
| Tenure | 11+ | 246 | 20 | 8.13% | 0.50 |
| JobRole | Sales Representative | 83 | 33 | 39.76% | 2.47 |
| JobRole | Laboratory Technician | 259 | 62 | 23.94% | 1.48 |
| JobRole | Human Resources | 52 | 12 | 23.08% | 1.43 |
| JobRole | Research Director | 80 | 2 | 2.50% | 0.16 |
| Department | Sales | 446 | 92 | 20.63% | 1.28 |
| Department | Human Resources | 63 | 12 | 19.05% | 1.18 |
| Department | Research & Development | 961 | 133 | 13.84% | 0.86 |
| JobLevel | Level 1 | 543 | 143 | 26.34% | 1.63 |
| MaritalStatus | Single | 470 | 120 | 25.53% | 1.58 |
| BusinessTravel | Travel_Frequently | 277 | 69 | 24.91% | 1.55 |
| AgeBand | 18-25 | 123 | 44 | 35.77% | 2.22 |

## Overtime and tenure interaction

| Overtime | Tenure group | Employees | Leavers | Attrition rate |
|---|---|---:|---:|---:|
| No | Early tenure (0-1 yrs) | 146 | 37 | 25.34% |
| No | Tenure 2+ yrs | 908 | 73 | 8.04% |
| Yes | Early tenure (0-1 yrs) | 69 | 38 | 55.07% |
| Yes | Tenure 2+ yrs | 347 | 89 | 25.65% |

## Retention risk tiers

Score (0-10): OverTime = Yes +2; YearsAtCompany <= 1 +2; JobLevel = 1, JobSatisfaction <= 2, Travel_Frequently, Single, StockOptionLevel = 0 and Age <= 25 +1 each. Tiers: Low 0-1, Medium 2-3, High 4+. Gender is not an input. Definitions: [docs/kpi_definitions.md](docs/kpi_definitions.md).

| Tier | Employees | Leavers | Attrition rate | Share of leavers | Active employees |
|---|---:|---:|---:|---:|---:|
| Low (0-1) | 439 | 23 | 5.24% | 9.70% | 416 |
| Medium (2-3) | 618 | 54 | 8.74% | 22.78% | 564 |
| High (4+) | 413 | 160 | 38.74% | 67.51% | 253 |

The score is descriptive and evaluated on the same snapshot it was built from. It is a prioritisation aid for HR conversations, not a validated prediction, and must not drive pay, promotion or exit decisions.

## Charts

![Attrition by overtime](outputs/charts/01_attrition_by_overtime.svg)

![Attrition by tenure band](outputs/charts/02_attrition_by_tenure_band.svg)

![Overtime and early tenure interaction](outputs/charts/03_overtime_tenure_interaction.svg)

![Risk tier summary](outputs/charts/04_risk_tier_summary.svg)

## Illustrative retention business case

Population: **253** active High-tier employees. Observed High-tier attrition rate: 160 / 413. Expected leavers if that rate repeats: **98.01**. Cost per leaver = average monthly income of active High-tier employees (5,124.47) x replacement-cost months.

| Scenario | Replacement cost (months of income) | Retention effectiveness | Leavers retained | Gross avoided cost |
|---|---:|---:|---:|---:|
| Low | 6 | 10% | 9.80 | 301,363.76 |
| Base | 9 | 20% | 19.60 | 904,091.27 |
| High | 12 | 30% | 29.40 | 1,808,182.55 |

Sensitivity matrix, gross avoided cost:

| Replacement months \ Effectiveness | 10% | 20% | 30% |
|---|---:|---:|---:|
| 6 | 301,363.76 | 602,727.52 | 904,091.27 |
| 9 | 452,045.64 | 904,091.27 | 1,356,136.91 |
| 12 | 602,727.52 | 1,205,455.03 | 1,808,182.55 |

All figures in this section are Illustrative Operational Assumptions in the income units recorded in the sample (currency not stated). Programme costs are not included.

## Recommendations

1. Review overtime allocation, starting with employees in their first year (55.07% attrition in the sample).
2. Add structured check-ins during the first year, when attrition is 34.88%.
3. Use the High tier to prioritise HRBP stay interviews: 253 active employees, 191 of them in Research & Development.
4. Investigate Sales Representative and Laboratory Technician roles (39.76% and 23.94%).
5. Automate monthly scoring, task creation and escalation (see Power Automate design), with fairness review before any rollout.

## BA artefacts

- [KPI definitions](docs/kpi_definitions.md)
- [BRD / FRD, user stories, UAT and governance](docs/brd_user_stories_uat.md)
- [Tableau specification](docs/tableau_spec.md)
- [Power Automate trigger design](docs/power_automate_trigger_design.md)

## Repository structure

```text
hr-attrition-retention-ba/
  data/emp_attrition.csv        IBM fictional/synthetic sample data
  sql/
    01_data_quality_audit.sql
    02_kpi_mart.sql
    03_retention_risk_score.sql
  scripts/run_pipeline.py
  docs/
  outputs/
    tables/                     CSV summaries, Tableau extract, pipeline_summary.json
    charts/                     four SVG charts
  tests/test_verification.py
  requirements.txt
  LICENSE
```

## Reproduce

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_pipeline.py
python -m pytest tests/test_verification.py -v
```

SQL runs on SQLite (standard library). The generated database `outputs/hr_attrition.db` is gitignored and rebuilt by the pipeline.

## BA skills demonstrated

SQL data-quality auditing and KPI marts · segmentation and driver analysis · explainable risk scoring and tiering · scenario business case with sensitivity · BRD/FRD, INVEST user stories, UAT · Tableau calculated fields, LOD and row-level security · Power Automate trigger and escalation design · RACI and governance gates.
