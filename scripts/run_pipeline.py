#!/usr/bin/env python3
"""Reproducible pipeline for the HR Attrition & Retention BA project.

Steps
  1. Locate the IBM HR Analytics sample CSV (data/emp_attrition.csv or ../_raw/hr-attrition/).
  2. Load all rows into outputs/hr_attrition.db (SQLite).
  3. Execute sql/01_data_quality_audit.sql, sql/02_kpi_mart.sql, sql/03_retention_risk_score.sql.
  4. Export summary tables to outputs/tables/.
  5. Compute the illustrative retention business case (scenario assumptions).
  6. Render four SVG charts to outputs/charts/.

Usage:  python scripts/run_pipeline.py
"""
from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RAW_CANDIDATES = [ROOT / "data" / "emp_attrition.csv", ROOT.parent / "_raw" / "hr-attrition" / "emp_attrition.csv"]
EXPECTED_ROWS = 1470
DB_PATH = ROOT / "outputs" / "hr_attrition.db"
TABLE_DIR = ROOT / "outputs" / "tables"
CHART_DIR = ROOT / "outputs" / "charts"
SQL_SCRIPTS = [
    "sql/01_data_quality_audit.sql",
    "sql/02_kpi_mart.sql",
    "sql/03_retention_risk_score.sql",
]

EXPORTS = {
    "dq_audit_summary": "SELECT * FROM dq_audit_summary ORDER BY check_order",
    "kpi_overall": "SELECT * FROM kpi_overall",
    "kpi_segment_attrition": "SELECT * FROM kpi_segment_attrition ORDER BY dimension, segment_order, segment",
    "kpi_overtime_tenure": "SELECT * FROM kpi_overtime_tenure ORDER BY overtime, tenure_group",
    "kpi_overtime_job_satisfaction": "SELECT * FROM kpi_overtime_job_satisfaction ORDER BY overtime, job_satisfaction",
    "kpi_risk_score_distribution": "SELECT * FROM kpi_risk_score_distribution ORDER BY risk_score",
    "kpi_risk_tier_summary": "SELECT * FROM kpi_risk_tier_summary ORDER BY risk_tier_order",
    "kpi_active_high_risk_by_department": "SELECT * FROM kpi_active_high_risk_by_department ORDER BY active_high_risk_employees DESC, department",
    "tableau_employee_extract": "SELECT * FROM tableau_employee_extract ORDER BY employee_id",
}

# Illustrative Operational Assumptions (not observed savings).
SCENARIOS = [
    # name, replacement cost as months of monthly income, share of expected high-tier leavers retained
    ("Low", 6, 0.10),
    ("Base", 9, 0.20),
    ("High", 12, 0.30),
]
COST_MONTHS = [6, 9, 12]
EFFECTIVENESS = [0.10, 0.20, 0.30]


def locate_raw() -> Path:
    for p in RAW_CANDIDATES:
        if p.exists():
            return p
    sys.exit("Raw file emp_attrition.csv not found in data/ or ../_raw/hr-attrition/")


def business_case(tiers: pd.DataFrame) -> dict[str, pd.DataFrame]:
    high = tiers.loc[tiers["risk_tier"] == "High (4+)"].iloc[0]
    tier_rate = high["leavers"] / high["employees"]
    active = int(high["active_employees"])
    avg_income = high["active_monthly_income"] / active
    expected_leavers = active * tier_rate

    inputs = pd.DataFrame([{
        "active_high_tier_employees": active,
        "high_tier_employees": int(high["employees"]),
        "high_tier_leavers": int(high["leavers"]),
        "high_tier_attrition_rate": round(tier_rate, 6),
        "expected_leavers_if_rate_repeats": round(expected_leavers, 2),
        "active_high_tier_monthly_income": int(high["active_monthly_income"]),
        "avg_monthly_income_active_high_tier": round(avg_income, 2),
    }])
    assumptions = pd.DataFrame(
        [{"scenario": n, "replacement_cost_months_of_income": m, "retention_effectiveness": e} for n, m, e in SCENARIOS]
    )
    rows = []
    for n, m, e in SCENARIOS:
        retained = expected_leavers * e
        gross = retained * avg_income * m
        rows.append({
            "scenario": n,
            "replacement_cost_months_of_income": m,
            "retention_effectiveness": e,
            "expected_leavers": round(expected_leavers, 2),
            "leavers_retained": round(retained, 2),
            "replacement_cost_per_leaver": round(avg_income * m, 2),
            "gross_avoided_cost": round(gross, 2),
        })
    matrix = []
    for m in COST_MONTHS:
        row = {"replacement_cost_months": m}
        for e in EFFECTIVENESS:
            row[f"effectiveness_{int(e * 100)}pct"] = round(expected_leavers * e * avg_income * m, 2)
        matrix.append(row)
    return {
        "business_case_inputs": inputs,
        "business_case_assumptions": assumptions,
        "business_case_scenarios": pd.DataFrame(rows),
        "business_case_sensitivity_matrix": pd.DataFrame(matrix),
    }


def charts(seg: pd.DataFrame, inter: pd.DataFrame, tiers: pd.DataFrame, dist: pd.DataFrame) -> None:
    CHART_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    def seg_bar(dim, fname, title, order_col="segment_order"):
        d = seg[seg["dimension"] == dim].sort_values(order_col)
        fig, ax = plt.subplots(figsize=(8, 4.5))
        colors = ["#c0392b" if v >= 16.12 else "#2c6fbb" for v in d["attrition_rate_pct"]]
        bars = ax.bar(d["segment"].astype(str), d["attrition_rate_pct"], color=colors)
        for b, v, n in zip(bars, d["attrition_rate_pct"], d["employees"]):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.6, f"{v:.2f}%\nn={n}", ha="center", va="bottom", fontsize=8)
        ax.axhline(16.12, color="#555", linestyle="--", linewidth=1, label="Overall 16.12%")
        ax.set_ylim(0, max(d["attrition_rate_pct"]) * 1.3)
        ax.set_ylabel("Attrition rate (%)")
        ax.set_title(title)
        ax.legend(frameon=False)
        fig.tight_layout()
        fig.savefig(CHART_DIR / fname)
        plt.close(fig)

    seg_bar("OverTime", "01_attrition_by_overtime.svg", "Attrition rate by overtime (IBM sample data)")
    seg_bar("TenureBand", "02_attrition_by_tenure_band.svg", "Attrition rate by years at company (IBM sample data)")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    labels = [f"OT {r.overtime}\n{r.tenure_group}" for r in inter.itertuples()]
    order = sorted(range(len(inter)), key=lambda i: (inter.iloc[i]["overtime"] == "Yes", inter.iloc[i]["tenure_group"] != "Early tenure (0-1 yrs)"))
    inter2 = inter.iloc[order]
    labels = [f"Overtime: {r.overtime}\n{r.tenure_group}" for r in inter2.itertuples()]
    bars = ax.bar(labels, inter2["attrition_rate_pct"], color=["#2c6fbb", "#5b8fd1", "#e08a3c", "#c0392b"])
    for b, v, n in zip(bars, inter2["attrition_rate_pct"], inter2["employees"]):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.8, f"{v:.2f}%\nn={n}", ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 70)
    ax.set_ylabel("Attrition rate (%)")
    ax.set_title("Overtime x early tenure interaction (IBM sample data)")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "03_overtime_tenure_interaction.svg")
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    bars = ax.bar(tiers["risk_tier"], tiers["attrition_rate_pct"], color=["#2c6fbb", "#e08a3c", "#c0392b"])
    for b, r in zip(bars, tiers.itertuples()):
        ax.text(b.get_x() + b.get_width() / 2, r.attrition_rate_pct + 0.6,
                f"{r.attrition_rate_pct:.2f}%\nn={r.employees}\n{r.share_of_leavers_pct:.2f}% of leavers",
                ha="center", va="bottom", fontsize=8)
    ax.set_ylim(0, 55)
    ax.set_ylabel("Attrition rate (%)")
    ax.set_title("Rules-based retention risk tiers (IBM sample data)")
    fig.tight_layout()
    fig.savefig(CHART_DIR / "04_risk_tier_summary.svg")
    plt.close(fig)


def main() -> None:
    raw = locate_raw()
    df = pd.read_csv(raw, encoding="utf-8-sig")
    if len(df) != EXPECTED_ROWS:
        sys.exit(f"Unexpected row count {len(df)}")
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    TABLE_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()
    con = sqlite3.connect(DB_PATH)
    df.to_sql("raw_employees", con, index=False)
    for s in SQL_SCRIPTS:
        con.executescript((ROOT / s).read_text())
    out = {}
    for name, q in EXPORTS.items():
        t = pd.read_sql_query(q, con)
        t.to_csv(TABLE_DIR / f"{name}.csv", index=False)
        out[name] = t
    bc = business_case(out["kpi_risk_tier_summary"])
    for name, t in bc.items():
        t.to_csv(TABLE_DIR / f"{name}.csv", index=False)
    charts(out["kpi_segment_attrition"], out["kpi_overtime_tenure"], out["kpi_risk_tier_summary"], out["kpi_risk_score_distribution"])

    summary = {
        "raw_file": raw.name,
        "kpi_overall": out["kpi_overall"].iloc[0].to_dict(),
        "dq": out["dq_audit_summary"].set_index("check_name")["result"].to_dict(),
        "risk_tiers": out["kpi_risk_tier_summary"].to_dict(orient="records"),
        "business_case_inputs": bc["business_case_inputs"].iloc[0].to_dict(),
        "business_case_scenarios": bc["business_case_scenarios"].to_dict(orient="records"),
    }
    (TABLE_DIR / "pipeline_summary.json").write_text(json.dumps(summary, indent=2, default=float) + "\n")
    con.close()
    print(json.dumps(summary["kpi_overall"], indent=2, default=float))
    print("Pipeline complete.")


if __name__ == "__main__":
    main()
