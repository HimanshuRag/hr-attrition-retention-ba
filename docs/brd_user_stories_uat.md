# BRD / FRD, User Stories, UAT and Retention Process Governance

## 1. Business Requirements Document (BRD)

### 1.1 Background
The sample workforce snapshot shows 237 of 1,470 employees (16.12%) recorded as leavers. Leavers are concentrated among employees working overtime (30.53% attrition), in their first year (34.88%), at job level 1 (26.34%), and in the Sales Representative (39.76%) and Laboratory Technician (23.94%) roles. HR currently reviews attrition after the fact and has no consistent, explainable way to prioritise retention conversations.

### 1.2 Business objectives
| ID | Objective | Measure |
|---|---|---|
| BO-01 | Give HR business partners a single, agreed attrition view | KPI dictionary signed off; one attrition rate definition |
| BO-02 | Prioritise retention conversations with an explainable score | High tier captures at least 60% of leavers in the snapshot (achieved: 67.51%) |
| BO-03 | Trigger stay interviews for active high-risk employees | 100% of active High-tier employees (253 in snapshot) assigned within 5 working days of scoring |
| BO-04 | Reduce early-tenure and overtime-related attrition | Track attrition of the 0-1 year and overtime segments quarterly |
| BO-05 | Protect employee fairness and privacy | Gender excluded; access limited to HR; score never used for pay, promotion or exit decisions |

### 1.3 Scope
In scope: snapshot data-quality checks, KPI mart, risk scoring, HRBP stay-interview workflow, Tableau dashboard specification, Power Automate trigger design.
Out of scope: exit-interview text analysis, payroll integration, predictive machine-learning models, automated employment decisions.

### 1.4 Stakeholders
CHRO (sponsor), HR Analytics (owner of scoring), HR Business Partners (stay interviews), Line Managers (actions), People Systems (data feed), Legal / Employee Relations (fairness review), Employees (data subjects).

### 1.5 Assumptions and constraints
- The IBM data is fictional/synthetic sample data; findings demonstrate the method, not a real employer's workforce.
- Snapshot only: no leaving dates, so rates are not annualised and causality cannot be established.
- Business-case values are Illustrative Operational Assumptions.

## 2. Functional Requirements Document (FRD)

| ID | Requirement | Priority | Source objective |
|---|---|---|---|
| FR-01 | Load the employee extract and reject the run if row count or EmployeeNumber uniqueness fails | Must | BO-01 |
| FR-02 | Exclude constant columns (EmployeeCount, Over18, StandardHours) from analysis | Must | BO-01 |
| FR-03 | Calculate attrition rate overall and by department, role, overtime, tenure band, age band, travel, job level, satisfaction and stock option level | Must | BO-01 |
| FR-04 | Calculate the retention risk score from the documented rules and assign Low / Medium / High tiers | Must | BO-02 |
| FR-05 | Produce the active High-tier queue by department for HRBPs | Must | BO-03 |
| FR-06 | Create a stay-interview task for each active High-tier employee and notify the HRBP | Must | BO-03 |
| FR-07 | Escalate tasks not actioned within 10 working days to the HRBP lead | Should | BO-03 |
| FR-08 | Record stay-interview outcome (retained actions, concerns, declined) without free-text sensitive data in notifications | Must | BO-05 |
| FR-09 | Restrict risk tier visibility to HR roles | Must | BO-05 |
| FR-10 | Refresh scoring monthly and log score changes per employee | Should | BO-04 |

## 3. User stories (INVEST) with acceptance criteria

### US-01 Trusted attrition baseline
As an HR analyst, I want the extract checked and loaded consistently so that every report uses the same headcount.
- Given the sample extract, when the pipeline runs, then 1,470 rows and 1,470 distinct EmployeeNumber values are loaded and the run fails otherwise.

### US-02 Segment attrition visibility
As an HRBP, I want attrition by department, role, overtime and tenure so that I can see where leavers concentrate.
- Given the KPI mart, when I open the segment view, then overtime employees show 30.53% and non-overtime employees 10.44%.

### US-03 Explainable risk tier
As an HRBP, I want each employee scored with visible rule points so that I can explain why someone is prioritised.
- Given an employee with overtime and 0-1 years at company, when scored, then at least 4 points are assigned and the tier is High.

### US-04 Stay-interview queue
As an HRBP, I want a queue of active High-tier employees so that I can plan conversations.
- Given the snapshot, when the queue is generated, then it lists 253 active High-tier employees grouped by department (R&D 191, Sales 51, HR 11).

### US-05 Automated task and reminder
As an HRBP, I want a task created automatically for each newly High-tier employee so that no one is missed.
- Given a monthly refresh, when an active employee moves into the High tier, then one task is created, due in 10 working days, and the HRBP is notified once.

### US-06 Fairness and privacy
As an Employee Relations lead, I want the score to exclude gender and to be visible only to HR so that it is not misused.
- Given the scoring rules, then gender is not an input, and a line manager viewing the dashboard cannot see individual risk tiers.

## 4. UAT test matrix

| UAT ID | Story | Test | Expected result | Status (pipeline evidence) |
|---|---|---|---|---|
| UAT-01 | US-01 | Run pipeline on sample extract | 1,470 rows, 0 duplicate EmployeeNumber | Pass |
| UAT-02 | US-01 | Check constant columns | EmployeeCount, Over18, StandardHours each have 1 distinct value and are excluded | Pass |
| UAT-03 | US-02 | Overall attrition | 237 leavers, 16.12% | Pass |
| UAT-04 | US-02 | Overtime split | Yes 30.53%, No 10.44% | Pass |
| UAT-05 | US-03 | Score range and tiers | Score 0-10; Low 439, Medium 618, High 413 | Pass |
| UAT-06 | US-03 | Tier leavers reconcile | 23 + 54 + 160 = 237 | Pass |
| UAT-07 | US-04 | Active High-tier queue | 253 employees; department split 191 / 51 / 11 | Pass |
| UAT-08 | US-05 | Duplicate prevention | Re-running the flow for the same employee and month creates no second task | Design review (flow not deployed) |
| UAT-09 | US-05 | Escalation | Task open after 10 working days escalates once | Design review (flow not deployed) |
| UAT-10 | US-06 | Gender excluded | Scoring SQL contains no gender input | Pass |
| UAT-11 | US-06 | Role access | Non-HR role cannot view individual tiers | Design review (Tableau RLS) |

## 5. Retention process governance

### 5.1 RACI
| Activity | CHRO | HR Analytics | HRBP | Line Manager | Legal / ER |
|---|---|---|---|---|---|
| Approve KPI definitions and score rules | A | R | C | I | C |
| Monthly scoring run | I | R/A | I | I | I |
| Stay interviews | I | C | R/A | C | I |
| Fairness review | A | R | C | I | R |
| Quarterly outcome review | A | R | C | I | C |

### 5.2 Review gates
1. Design gate: KPI dictionary and score rules approved; fairness review completed.
2. Pilot gate: one department for one quarter; compare High-tier attrition with prior period; check task completion.
3. Scale gate: extend to all departments only if pilot completion is at least 80% and no fairness concerns are raised.
