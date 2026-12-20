"""
Step 12: Power BI Star-Schema Data Exporter
===========================================
Transforms cleaned HR datasets (`ml/data/processed/*.csv`) and 2026 ML
predictions into a clean Star Schema ready for direct import into Power BI
Desktop (`bi/powerbi_exports/`):

  Dimensions:
    - DimDate.csv          (2022-01-01 .. 2026-12-31 with Cambodia holidays & bridge flags)
    - DimTeam.csv          (8 departments with headcount, peak months & strictness)
    - DimEmployee.csv      (120 employees + role level & tenure)
    - DimLeaveType.csv     (4 leave types & entitlements)

  Facts:
    - FactLeaveRequests.csv                   (4,609 cleaned requests + 2026 conflict risk scores)
    - FactLeaveBalances.csv                   (2,208 employee-year balances & utilization %)
    - FactDailyCalendarAndRecommendations.csv (9,864 team x working-day rows + 2026 AI scores & Top-18 flags)

Run:
    python ml/src/export_powerbi_star_schema.py
"""

from __future__ import annotations

from pathlib import Path
import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parents[2]
PROC_DIR = ROOT_DIR / "ml" / "data" / "processed"
OUT_DIR = ROOT_DIR / "bi" / "powerbi_exports"


def export_star_schema() -> dict[str, int]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    teams = pd.read_csv(PROC_DIR / "teams_clean.csv")
    users = pd.read_csv(PROC_DIR / "users_clean.csv")
    leave_types = pd.read_csv(PROC_DIR / "leave_types_clean.csv")
    holidays = pd.read_csv(PROC_DIR / "public_holidays_clean.csv")
    balances = pd.read_csv(PROC_DIR / "leave_balances_clean.csv")
    lr = pd.read_csv(PROC_DIR / "leave_requests_clean.csv")
    panel = pd.read_csv(PROC_DIR / "daily_team_calendar_clean.csv")
    pred_a = pd.read_csv(PROC_DIR / "trackA_2026_predictions.csv")
    pred_b = pd.read_csv(PROC_DIR / "trackB_2026_predictions.csv")

    # 1. DimDate (2022-01-01 to 2026-12-31)
    all_days = pd.date_range("2022-01-01", "2026-12-31", freq="D")
    hol_map = dict(zip(holidays["date"], holidays["name"]))

    dim_date = pd.DataFrame({"date_dt": all_days})
    dim_date["date_key"] = dim_date["date_dt"].dt.strftime("%Y%m%d").astype(int)
    dim_date["date"] = dim_date["date_dt"].dt.strftime("%Y-%m-%d")
    dim_date["year"] = dim_date["date_dt"].dt.year
    dim_date["quarter"] = "Q" + dim_date["date_dt"].dt.quarter.astype(str)
    dim_date["quarter_num"] = dim_date["date_dt"].dt.quarter
    dim_date["month_num"] = dim_date["date_dt"].dt.month
    dim_date["month_name"] = dim_date["date_dt"].dt.strftime("%B")
    dim_date["month_short"] = dim_date["date_dt"].dt.strftime("%b")
    dim_date["year_month"] = dim_date["date_dt"].dt.strftime("%Y-%m")
    dim_date["week_of_year"] = dim_date["date_dt"].dt.isocalendar().week.astype(int)
    dim_date["weekday_num"] = dim_date["date_dt"].dt.day_of_week
    dim_date["weekday_name"] = dim_date["date_dt"].dt.strftime("%A")
    dim_date["weekday_short"] = dim_date["date_dt"].dt.strftime("%a")
    dim_date["is_weekend"] = dim_date["weekday_num"].isin([5, 6])
    dim_date["is_public_holiday"] = dim_date["date"].isin(hol_map)
    dim_date["holiday_name"] = dim_date["date"].map(hol_map).fillna("")
    dim_date["is_working_day"] = ~(dim_date["is_weekend"] | dim_date["is_public_holiday"])

    # Attach bridge-day / near-holiday / long-weekend gain from panel
    day_meta = (
        panel[["date", "is_bridge_day", "is_near_holiday", "long_weekend_gain"]]
        .drop_duplicates(subset=["date"])
    )
    dim_date = dim_date.merge(day_meta, on="date", how="left")
    dim_date["is_bridge_day"] = dim_date["is_bridge_day"].fillna(False).astype(bool)
    dim_date["is_near_holiday"] = dim_date["is_near_holiday"].fillna(False).astype(bool)
    dim_date["long_weekend_gain"] = dim_date["long_weekend_gain"].fillna(0).astype(int)
    dim_date["day_category"] = np.where(
        ~dim_date["is_working_day"],
        np.where(dim_date["is_public_holiday"], "Public Holiday", "Weekend"),
        np.where(
            dim_date["is_bridge_day"],
            "Bridge Day",
            np.where(dim_date["is_near_holiday"], "Near Holiday (+/-2d)", "Regular Working Day"),
        ),
    )
    dim_date = dim_date.drop(columns=["date_dt"])

    # 2. DimTeam
    hc = users[users["team_id"].notna()].groupby("team_id").size().rename("headcount")
    dim_team = teams[["id", "name", "description", "team_owner_id", "coverage_strictness", "peak_months", "is_active"]].copy()
    dim_team = dim_team.rename(columns={"id": "team_id", "name": "team_name"})
    dim_team = dim_team.merge(hc, on="team_id", how="left")
    dim_team["headcount"] = dim_team["headcount"].fillna(0).astype(int)

    # 3. DimEmployee (exclude system admin row without team)
    dim_emp = users[users["team_id"].notna()][
        ["id", "full_name", "email", "team_id", "role_level", "hire_date", "tenure_years", "is_active"]
    ].copy()
    dim_emp = dim_emp.rename(columns={"id": "employee_id", "full_name": "employee_name"})

    # 4. DimLeaveType
    dim_lt = leave_types[["id", "code", "name", "entitlement", "is_allow_plan", "is_active"]].copy()
    dim_lt = dim_lt.rename(columns={"id": "leave_type_id", "code": "leave_type_code", "name": "leave_type_name"})

    # 5. FactLeaveRequests (join 2026 Track B ML conflict risk scores)
    fact_lr = lr[[
        "id", "owner_id", "team_id", "leave_type_id", "year", "start_date", "end_date",
        "amount", "lead_time_days", "has_bridge_day", "is_near_holiday", "is_peak_month",
        "max_long_weekend_gain", "concurrent_team_off_max", "concurrent_team_off_ratio_max",
        "status", "is_approved", "approval_turnaround_hours",
    ]].copy()
    fact_lr = fact_lr.rename(columns={"id": "request_id", "owner_id": "employee_id"})
    fact_lr["start_date_key"] = pd.to_datetime(fact_lr["start_date"]).dt.strftime("%Y%m%d").astype(int)
    fact_lr["workload_bucket"] = pd.cut(
        fact_lr["concurrent_team_off_ratio_max"],
        bins=[-0.01, 0.05, 0.15, 0.25, 0.35, 1.0],
        labels=["0-5%", "5-15%", "15-25%", "25-35%", ">35%"],
    ).astype(str)
    fact_lr["lead_time_bucket"] = pd.cut(
        fact_lr["lead_time_days"],
        bins=[-1, 2, 5, 14, 30, 365],
        labels=["0-2d (Last-Min)", "3-5d", "6-14d", "15-30d", "31+d"],
    ).astype(str)

    b_join = pred_b[["id", "approval_probability", "conflict_risk_probability", "predicted_decision", "risk_tier"]].rename(
        columns={"id": "request_id"}
    )
    fact_lr = fact_lr.merge(b_join, on="request_id", how="left")
    fact_lr["risk_tier"] = fact_lr["risk_tier"].fillna("Historical (2022-2025)")

    # 6. FactLeaveBalances
    fact_bal = balances.merge(
        dim_emp[["employee_id", "team_id"]], left_on="owner_id", right_on="employee_id", how="left"
    )
    fact_bal = fact_bal[[
        "id", "employee_id", "team_id", "leave_type_id", "year",
        "balance", "taken_balance", "available_balance", "utilization_pct",
    ]].rename(columns={"id": "balance_id"})
    fact_bal["year_date_key"] = fact_bal["year"].astype(int) * 10000 + 101
    fact_bal["underutilized_flag"] = fact_bal["utilization_pct"] < 50.0

    # 7. FactDailyCalendarAndRecommendations (join 2026 Track A predictions)
    a_join = pred_a[["date", "team_id", "predicted_score", "rank_in_team", "is_top18_recommended"]]
    fact_cal = panel[[
        "date", "year", "month", "team_id", "team_size", "is_peak_month",
        "is_bridge_day", "is_near_holiday", "long_weekend_gain",
        "approved_off_count", "submitted_count", "rejected_count",
        "team_workload_ratio", "rolling_7d_workload_ratio",
        "observed_approval_rate", "suitability_score",
    ]].merge(a_join, on=["date", "team_id"], how="left")
    fact_cal["date_key"] = pd.to_datetime(fact_cal["date"]).dt.strftime("%Y%m%d").astype(int)
    fact_cal["is_high_conflict_day"] = fact_cal["team_workload_ratio"] > 0.25
    fact_cal["is_top18_recommended"] = fact_cal["is_top18_recommended"].fillna(False).astype(bool)

    tables = {
        "DimDate.csv": dim_date,
        "DimTeam.csv": dim_team,
        "DimEmployee.csv": dim_emp,
        "DimLeaveType.csv": dim_lt,
        "FactLeaveRequests.csv": fact_lr,
        "FactLeaveBalances.csv": fact_bal,
        "FactDailyCalendarAndRecommendations.csv": fact_cal,
    }

    counts: dict[str, int] = {}
    for fname, df in tables.items():
        df.to_csv(OUT_DIR / fname, index=False)
        counts[fname] = len(df)
    return counts


if __name__ == "__main__":
    counts = export_star_schema()
    print("Exported Power BI Star Schema tables to:", OUT_DIR)
    for k, v in counts.items():
        print(f"  {k:<42} {v:>6,} rows")
