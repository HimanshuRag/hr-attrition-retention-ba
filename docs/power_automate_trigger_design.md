# Retention Process and Power Automate Trigger Design

## 1. As-Is
1. HR extracts attrition figures quarterly after exits have happened.
2. HRBPs hear about flight risk informally from managers.
3. Stay conversations are ad hoc, not tracked, and not prioritised by evidence.
4. No record links a retention action to an outcome.

Pain points: late visibility, inconsistent prioritisation, no audit trail.

## 2. To-Be (BPMN-style flow)
```
(Start: monthly HRIS snapshot)
  -> [HR Analytics: run scoring pipeline]
  -> <Data-quality checks pass?> --No--> [HR Analytics: fix feed] -> back to scoring
  -> Yes -> [Identify active employees newly in High tier]
  -> [Power Automate: create stay-interview task per employee]
  -> [HRBP: hold stay interview within 10 working days]
  -> <Task completed in time?> --No--> [Escalate to HRBP lead]
  -> Yes -> [Record outcome and agreed actions]
  -> [Quarterly: review tier attrition and fairness metrics]
(End)
```

## 3. Power Automate cloud flow specification

### 3.1 Trigger
- Type: Scheduled cloud flow, monthly, first working day, 07:00 local time.
- Alternative: "When a file is created" on the SharePoint folder receiving the monthly scored extract (`active_high_risk_queue.csv`).
- Concurrency control: 1, so two refreshes cannot create duplicate tasks.

### 3.2 Data sources
| Source | Purpose |
|---|---|
| SharePoint list `RetentionScoringRuns` | Run ID, run month, row counts, DQ status |
| SharePoint list `StayInterviewTasks` | One item per employee per scoring cycle |
| Scored extract `tableau_employee_extract.csv` filtered to active High tier | Input queue (253 employees in the sample snapshot) |
| HRBP mapping list (department -> HRBP) | Assignment |

### 3.3 Trigger conditions for a task
Create a task only when all are true:
1. `left_flag = 0` (employee active in the snapshot).
2. `risk_tier = "High (4+)"`.
3. No open `StayInterviewTasks` item for the same `employee_id` in the last 90 days.
4. The scoring run's DQ status is Pass.

### 3.4 Flow steps
1. Get the latest scoring run; terminate with notification to HR Analytics if DQ status is not Pass.
2. List active High-tier rows from the scored extract.
3. Apply to each (concurrency 5):
   - Get items from `StayInterviewTasks` where employee_id matches and Created >= addDays(utcNow(), -90).
   - Condition: if none found, create item with employee_id, department, risk_score, assigned HRBP, DueDate = addDays(utcNow(), 14) (about 10 working days), Status = Open.
   - Post adaptive card to the HRBP in Teams: employee ID, department, tier, due date. No satisfaction comments or sensitive attributes in the card.
4. Summary email to HR Analytics: tasks created, skipped as duplicates, failures.

### 3.5 Reminder and escalation flow (second scheduled flow, daily)
1. List `StayInterviewTasks` with Status = Open.
2. If today = DueDate - 3 days, send reminder to HRBP.
3. If today > DueDate and Escalated = No, notify HRBP lead, set Escalated = Yes.

### 3.6 Controls and monitoring
- Idempotency: duplicate check on employee_id within 90 days.
- Least privilege: flow service account reads the scored extract; only HR roles can read `StayInterviewTasks`.
- Audit: run history retained; monthly count of tasks created vs active High-tier employees.
- Failure handling: configure run-after on failure to alert HR Analytics.
- Fairness: quarterly report of task distribution by gender and age band, reviewed by Employee Relations.

## 4. Pilot
Pilot in Research & Development (191 of 253 active High-tier employees in the sample snapshot) for one quarter before extending to Sales and HR.
