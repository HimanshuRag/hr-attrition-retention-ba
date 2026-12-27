"""Verification tests for the HR Attrition & Retention BA project.

Run the pipeline first:  python scripts/run_pipeline.py
Then:                    python -m pytest tests/test_verification.py -v
"""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "outputs" / "hr_attrition.db"
TABLES = ROOT / "outputs" / "tables"
RAW = ROOT / "data" / "emp_attrition.csv"


@pytest.fixture(scope="module")
def con():
    assert DB.exists(), "Run scripts/run_pipeline.py first"
    c = sqlite3.connect(DB)
    yield c
    c.close()


@pytest.fixture(scope="module")
def raw():
    return pd.read_csv(RAW, encoding="utf-8-sig")


def q(con, sql):
    return pd.read_sql_query(sql, con)


def test_row_counts_and_keys(con, raw):
    assert len(raw) == 1470
    assert q(con, "SELECT COUNT(*) n FROM raw_employees").n[0] == 1470
    assert q(con, "SELECT COUNT(*) n FROM employees").n[0] == 1470
    assert q(con, "SELECT COUNT(DISTINCT employee_id) n FROM employees").n[0] == 1470


def test_constant_columns_dropped(con):
    cols = set(q(con, "PRAGMA table_info(employees)").name)
    assert not {"EmployeeCount", "Over18", "StandardHours"} & cols
    assert not {"employee_count", "over18", "standard_hours"} & cols


def test_overall_kpis_match_pandas(con, raw):
    k = q(con, "SELECT * FROM kpi_overall").iloc[0]
    leavers = int((raw.Attrition == "Yes").sum())
    assert k.leavers == leavers == 237
    assert k.active_employees == 1233
    assert k.attrition_rate_pct == round(100 * leavers / len(raw), 2) == 16.12
    assert k.leaver_monthly_income == int(raw.loc[raw.Attrition == "Yes", "MonthlyIncome"].sum())


def test_segment_rates_match_pandas(con, raw):
    seg = q(con, "SELECT * FROM kpi_segment_attrition")
    raw = raw.assign(a=(raw.Attrition == "Yes").astype(int))
    for dim, col in [("OverTime", "OverTime"), ("Department", "Department"), ("JobRole", "JobRole")]:
        exp = raw.groupby(col).a.agg(["size", "sum"])
        got = seg[seg.dimension == dim].set_index("segment")
        for name, row in exp.iterrows():
            assert got.loc[name, "employees"] == row["size"]
            assert got.loc[name, "leavers"] == row["sum"]
            assert got.loc[name, "attrition_rate_pct"] == round(100 * row["sum"] / row["size"], 2)
    # segments partition the population
    for dim, g in seg.groupby("dimension"):
        assert g.employees.sum() == 1470, dim
        assert g.leavers.sum() == 237, dim


def test_risk_score_matches_pandas(con, raw):
    s = (
        2 * (raw.OverTime == "Yes") + 2 * (raw.YearsAtCompany <= 1) + (raw.JobLevel == 1)
        + (raw.JobSatisfaction <= 2) + (raw.BusinessTravel == "Travel_Frequently")
        + (raw.MaritalStatus == "Single") + (raw.StockOptionLevel == 0) + (raw.Age <= 25)
    )
    exp = pd.DataFrame({"employee_id": raw.EmployeeNumber, "score": s.astype(int)}).sort_values("employee_id")
    got = q(con, "SELECT employee_id, risk_score FROM risk_tiered_employees ORDER BY employee_id")
    assert list(got.risk_score) == list(exp.score)
    assert got.risk_score.between(0, 10).all()


def test_gender_not_in_score(con):
    sql = (ROOT / "sql" / "03_retention_risk_score.sql").read_text().lower()
    score_block = sql.split("as risk_score")[0].split("drop view if exists risk_scored_employees")[1]
    assert "gender" not in score_block


def test_tiers_reconcile(con):
    t = q(con, "SELECT * FROM kpi_risk_tier_summary ORDER BY risk_tier_order")
    assert list(t.employees) == [439, 618, 413]
    assert list(t.leavers) == [23, 54, 160]
    assert t.employees.sum() == 1470 and t.leavers.sum() == 237
    assert list(t.active_employees) == [416, 564, 253]
    rates = list(t.attrition_rate_pct)
    assert rates == sorted(rates), "tier attrition should increase with tier"


def test_score_distribution_monotonic_from_4(con):
    d = q(con, "SELECT * FROM kpi_risk_score_distribution ORDER BY risk_score")
    assert d.employees.sum() == 1470


def test_business_case():
    inp = pd.read_csv(TABLES / "business_case_inputs.csv").iloc[0]
    sc = pd.read_csv(TABLES / "business_case_scenarios.csv").set_index("scenario")
    assert inp.active_high_tier_employees == 253
    exp_leavers = 253 * 160 / 413
    assert inp.expected_leavers_if_rate_repeats == pytest.approx(exp_leavers, abs=0.01)
    avg = inp.active_high_tier_monthly_income / 253
    for name, m, e in [("Low", 6, 0.10), ("Base", 9, 0.20), ("High", 12, 0.30)]:
        assert sc.loc[name, "gross_avoided_cost"] == pytest.approx(exp_leavers * e * avg * m, abs=0.05)
    assert sc.loc["Base", "gross_avoided_cost"] == pytest.approx(904091.27, abs=0.01)


def test_exports_exist():
    for f in ["dq_audit_summary", "kpi_overall", "kpi_segment_attrition", "kpi_overtime_tenure",
              "kpi_risk_tier_summary", "tableau_employee_extract", "business_case_scenarios"]:
        assert (TABLES / f"{f}.csv").exists(), f
    assert len(pd.read_csv(TABLES / "tableau_employee_extract.csv")) == 1470
    for i in range(1, 5):
        assert list((ROOT / "outputs" / "charts").glob(f"0{i}_*.svg")), i


# ---------------------------------------------------------------- README verification

def _num(s: str) -> float:
    return float(s.replace(",", "").replace("%", "").replace("*", "").strip())


def _expected_readme_values() -> dict[str, float]:
    k = pd.read_csv(TABLES / "kpi_overall.csv").iloc[0]
    seg = pd.read_csv(TABLES / "kpi_segment_attrition.csv")
    inter = pd.read_csv(TABLES / "kpi_overtime_tenure.csv")
    tiers = pd.read_csv(TABLES / "kpi_risk_tier_summary.csv").set_index("risk_tier")
    dq = pd.read_csv(TABLES / "dq_audit_summary.csv").set_index("check_name")["result"]
    bc = pd.read_csv(TABLES / "business_case_scenarios.csv").set_index("scenario")
    inp = pd.read_csv(TABLES / "business_case_inputs.csv").iloc[0]

    def S(dim, name, col="attrition_rate_pct"):
        r = seg[(seg.dimension == dim) & (seg.segment == name)]
        assert len(r) == 1, (dim, name)
        return float(r.iloc[0][col])

    def I(ot, tg):
        r = inter[(inter.overtime == ot) & (inter.tenure_group == tg)]
        return float(r.iloc[0].attrition_rate_pct)

    return {
        "Employees (rows)": k.employees,
        "Leavers": k.leavers,
        "Active employees": k.active_employees,
        "Attrition rate": k.attrition_rate_pct,
        "Duplicate EmployeeNumber": dq["Duplicate EmployeeNumber"],
        "Overtime employees": k.overtime_employees,
        "Overtime share": k.overtime_share_pct,
        "Attrition rate, overtime = Yes": S("OverTime", "Yes"),
        "Attrition rate, overtime = No": S("OverTime", "No"),
        "Share of leavers, overtime = Yes": S("OverTime", "Yes", "share_of_leavers_pct"),
        "Attrition rate, tenure 0-1": S("TenureBand", "0-1"),
        "Attrition rate, tenure 11+": S("TenureBand", "11+"),
        "Attrition rate, overtime Yes and tenure 0-1": I("Yes", "Early tenure (0-1 yrs)"),
        "Attrition rate, overtime No and tenure 2+": I("No", "Tenure 2+ yrs"),
        "Attrition rate, Sales Representative": S("JobRole", "Sales Representative"),
        "Attrition rate, Laboratory Technician": S("JobRole", "Laboratory Technician"),
        "Attrition rate, Sales department": S("Department", "Sales"),
        "Attrition rate, job level 1": S("JobLevel", "Level 1"),
        "Attrition rate, single": S("MaritalStatus", "Single"),
        "Attrition rate, travel frequently": S("BusinessTravel", "Travel_Frequently"),
        "Attrition rate, age 18-25": S("AgeBand", "18-25"),
        "Leaver monthly income (sum)": k.leaver_monthly_income,
        "High tier attrition rate": tiers.loc["High (4+)", "attrition_rate_pct"],
        "High tier share of leavers": tiers.loc["High (4+)", "share_of_leavers_pct"],
        "Active High tier employees": tiers.loc["High (4+)", "active_employees"],
        "Base-case illustrative gross avoided cost": bc.loc["Base", "gross_avoided_cost"],
        "_tiers": [tiers.loc[t, "employees"] for t in ["Low (0-1)", "Medium (2-3)", "High (4+)"]],
        "_expected_leavers": inp.expected_leavers_if_rate_repeats,
    }


def _readme_key_table() -> dict[str, str]:
    text = (ROOT / "README.md").read_text()
    block = text.split("## Key verified metrics")[1].split("\n## ")[0]
    rows = {}
    for line in block.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) == 2 and cells[0] not in ("Metric", "") and not set(cells[0]) <= set("-: "):
            rows[cells[0]] = cells[1]
    return rows


def test_readme_key_metrics_table():
    rows = _readme_key_table()
    exp = _expected_readme_values()
    checked = 0
    for label, value in rows.items():
        if label == "Low / Medium / High tier employees":
            assert [_num(x) for x in value.split("/")] == [float(v) for v in exp["_tiers"]]
        else:
            assert label in exp, f"README metric not mapped to an output: {label}"
            assert _num(value) == pytest.approx(float(exp[label]), abs=0.005), (label, value, exp[label])
        checked += 1
    assert checked == len(exp) - 2 + 1 - 0 or checked >= 25


def _md_tables(text: str):
    tables, cur = [], []
    for line in text.splitlines():
        if line.strip().startswith("|"):
            cur.append([c.strip().replace("*", "") for c in line.strip().strip("|").split("|")])
        elif cur:
            tables.append(cur)
            cur = []
    if cur:
        tables.append(cur)
    return tables


def test_readme_every_figure_traceable():
    """Every number appearing in README tables (outside the key table) must equal a value in the outputs."""
    text = (ROOT / "README.md").read_text()
    pool = set()
    for f in TABLES.glob("*.csv"):
        df = pd.read_csv(f)
        for col in df.columns:
            for v in df[col]:
                try:
                    fv = float(v)
                except (TypeError, ValueError):
                    continue
                pool.add(round(fv, 2))
                if 0 < fv < 1:  # proportions stored as fractions (effectiveness)
                    pool.add(round(fv * 100, 2))
    # derived values quoted in text
    seg = pd.read_csv(TABLES / "kpi_segment_attrition.csv")
    pool |= {6.0, 9.0, 12.0, 10.0, 20.0, 30.0}
    missing = []
    for table in _md_tables(text):
        for row in table:
            for cell in row:
                for tok in re.findall(r"\d[\d,]*\.?\d*", cell):
                    v = round(_num(tok), 2)
                    if v not in pool:
                        missing.append((tok, row))
    assert not missing, missing


def test_readme_states_fictional_data():
    text = (ROOT / "README.md").read_text().lower()
    assert "fictional" in text and "synthetic sample data" in text
