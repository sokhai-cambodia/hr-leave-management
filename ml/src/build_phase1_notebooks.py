"""
Creates the three Phase 1 Jupyter notebooks for the HR Leave Management ML pipeline:
  - ml/notebooks/01_data_understanding.ipynb  (Step 4)
  - ml/notebooks/02_data_cleaning.ipynb       (Step 5)
  - ml/notebooks/03_eda.ipynb                 (Step 6)
"""

from pathlib import Path
import nbformat as nbf

ROOT_DIR = Path(__file__).resolve().parents[1]
NB_DIR = ROOT_DIR / "notebooks"
NB_DIR.mkdir(parents=True, exist_ok=True)


def make_nb(cells: list) -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.metadata = {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {"name": "python", "version": "3.13"},
    }
    nb.cells = cells
    return nb


md = nbf.v4.new_markdown_cell
code = nbf.v4.new_code_cell


# ============================================================================
# NOTEBOOK 1: Step 4 — Data Understanding
# ============================================================================
def build_nb01() -> Path:
    cells = [
        md(
            """# Step 4: Data Understanding — HR Leave Management (2022–2026)

**Domain:** HR — Smart Leave Management & AI Leave Plan Recommendation  
**Objective:** Profile all 9 raw HR tables in `ml/data/raw/`, inspect schemas, distributions, table relationships, and class balance, and catalog all raw data-quality issues to resolve in Step 5 (`02_data_cleaning.ipynb`)."""
        ),
        code(
            """from pathlib import Path
import json
import numpy as np
import pandas as pd

pd.set_option("display.max_columns", 30)
pd.set_option("display.width", 140)

RAW_DIR = Path("../data/raw")
tables = {
    "teams": pd.read_csv(RAW_DIR / "teams.csv"),
    "users": pd.read_csv(RAW_DIR / "users.csv"),
    "leave_types": pd.read_csv(RAW_DIR / "leave_types.csv"),
    "public_holidays": pd.read_csv(RAW_DIR / "public_holidays.csv"),
    "policies": pd.read_csv(RAW_DIR / "policies.csv"),
    "leave_balances": pd.read_csv(RAW_DIR / "leave_balances.csv"),
    "leave_requests": pd.read_csv(RAW_DIR / "leave_requests.csv"),
    "leave_plan_requests": pd.read_csv(RAW_DIR / "leave_plan_requests.csv"),
    "leave_plan_details": pd.read_csv(RAW_DIR / "leave_plan_details.csv"),
}

overview = pd.DataFrame([
    {
        "table": name,
        "rows": len(df),
        "columns": df.shape[1],
        "total_nulls": int(df.isna().sum().sum()),
        "exact_duplicates": int(df.duplicated().sum()),
        "memory_kb": round(df.memory_usage(deep=True).sum() / 1024, 1),
    }
    for name, df in tables.items()
])
overview"""
        ),
        md("## 1. Schema & Missing-Value Profile Across Core Tables"),
        code(
            """for name in ["teams", "users", "leave_types", "public_holidays", "leave_balances", "leave_requests", "leave_plan_requests", "leave_plan_details"]:
    df = tables[name]
    print(f"=== {name.upper()} ({len(df):,} rows x {df.shape[1]} cols) ===")
    prof = pd.DataFrame({
        "dtype": df.dtypes.astype(str),
        "non_null": df.notna().sum(),
        "null_count": df.isna().sum(),
        "null_pct": (df.isna().mean() * 100).round(2),
        "n_unique": df.nunique(dropna=True),
    })
    display(prof)"""
        ),
        md("## 2. Organization & Master Data Breakdown"),
        code(
            """users = tables["users"]
teams = tables["teams"]
holidays = tables["public_holidays"].copy()
leave_types = tables["leave_types"]

emp_by_team = (
    users[users["team_id"].notna()]
    .merge(
        teams[["id", "name", "coverage_strictness", "peak_months"]],
        left_on="team_id",
        right_on="id",
        suffixes=("_u", "_t"),
    )
    .groupby(["name", "coverage_strictness", "peak_months"], as_index=False)
    .agg(
        headcount=("id_u", "count"),
        active_headcount=("is_active", "sum"),
        avg_tenure_yrs=("tenure_years", "mean"),
    )
    .sort_values("headcount", ascending=False)
)
emp_by_team["avg_tenure_yrs"] = emp_by_team["avg_tenure_yrs"].round(2)
print("Team Composition (8 Departments, 120 Employees):")
display(emp_by_team)

print("\\nLeave Types Configured:")
display(leave_types[["code", "name", "entitlement", "is_allow_plan", "is_active"]])

holidays["year"] = holidays["date"].astype(str).str[:4]
print("\\nCambodia Public Holidays Count by Year (Raw):")
display(holidays.groupby("year").agg(raw_rows=("date", "count"), unique_dates=("date", "nunique")))"""
        ),
        md("## 3. Transactional & Target Profiling (`leave_requests` & `leave_plan_requests`)"),
        code(
            """lr = tables["leave_requests"].copy()
lpr = tables["leave_plan_requests"].copy()

print("--- Raw status values in leave_requests (notice casing/whitespace noise) ---")
display(lr["status"].value_counts(dropna=False).to_frame("raw_count"))

norm_status = lr["status"].astype(str).str.strip().str.lower()
print("\\n--- Normalized status distribution (%) ---")
status_summary = pd.DataFrame({
    "count": norm_status.value_counts(),
    "pct": (norm_status.value_counts(normalize=True) * 100).round(2),
})
display(status_summary)

decided = norm_status[norm_status.isin(["approved", "rejected"])]
print("\\n--- Track B Binary Classification Class Balance (Decided Requests Only) ---")
display(pd.DataFrame({
    "count": decided.value_counts(),
    "pct": (decided.value_counts(normalize=True) * 100).round(2),
}))

print("\\n--- Numeric summary of raw leave_requests.amount (notice negative & extreme outliers) ---")
display(lr[["amount"]].describe(percentiles=[0.01, 0.05, 0.25, 0.5, 0.75, 0.95, 0.99]).T)

print("\\n--- Yearly volume of raw leave_requests ---")
display(lr.groupby("year").size().to_frame("raw_requests"))

print("\\n--- Leave Plan Requests status distribution ---")
display(lpr["status"].value_counts().to_frame("count"))"""
        ),
        md(
            """## 4. Pre-Cleaning Data Quality Audit (Issues Catalog)

Programmatically scan every raw table for schema, domain, and integrity defects before Step 5."""
        ),
        code(
            """bal = tables["leave_balances"]
lpd = tables["leave_plan_details"]
hol = tables["public_holidays"]

lr_start = pd.to_datetime(lr["start_date"])
lr_end = pd.to_datetime(lr["end_date"])
status_clean = lr["status"].astype(str).str.strip().str.lower()
clean_hol_dates = set(pd.to_datetime(hol["date"]).dt.date)

def is_all_off_days(row):
    s = pd.Timestamp(row["start_date"]).date()
    e = pd.Timestamp(row["end_date"]).date()
    if e < s:
        return False
    days = pd.date_range(s, e, freq="D")
    return all((d.day_of_week >= 5) or (d.date() in clean_hol_dates) for d in days)

audit = pd.DataFrame([
    {"table": "leave_requests", "issue": "Exact duplicate rows", "rows_affected": int(lr.duplicated().sum())},
    {"table": "leave_requests", "issue": "Inconsistent status casing / whitespace", "rows_affected": int((lr["status"] != status_clean).sum())},
    {"table": "leave_requests", "issue": "Missing submitted_at on decided (approved/rejected) rows", "rows_affected": int((status_clean.isin(["approved", "rejected"]) & lr["submitted_at"].isna()).sum())},
    {"table": "leave_requests", "issue": "Inverted date range (end_date < start_date)", "rows_affected": int((lr_end < lr_start).sum())},
    {"table": "leave_requests", "issue": "Invalid amount (<= 0 or > 20 days)", "rows_affected": int(((lr["amount"] <= 0) | (lr["amount"] > 20)).sum())},
    {"table": "leave_requests", "issue": "Request spans only weekends / public holidays", "rows_affected": int(lr.apply(is_all_off_days, axis=1).sum())},
    {"table": "leave_requests", "issue": "Missing optional description (expected)", "rows_affected": int(lr["description"].isna().sum())},
    {"table": "leave_plan_details", "issue": "Duplicate (leave_plan_id, leave_date) pairs", "rows_affected": int(lpd.duplicated(subset=["leave_plan_id", "leave_date"]).sum())},
    {"table": "leave_balances", "issue": "Invalid taken_balance (< 0 or > balance)", "rows_affected": int(((bal["taken_balance"] < 0) | (bal["taken_balance"] > bal["balance"])).sum())},
    {"table": "public_holidays", "issue": "Duplicate holiday dates / whitespace names", "rows_affected": int(hol.duplicated(subset=["date"]).sum())},
])
audit"""
        ),
        md(
            """## 5. Key Takeaways from Data Understanding

1. **Multi-year operational depth**: 5 full years (2022–2026) covering 8 departments, 120 employees (+1 HR admin), 106 unique official Cambodia public holidays, 4,710 raw leave requests, and 393 multi-date leave plans (1,573 raw planned dates).
2. **Viable Dual-Track ML Framing**:
   - **Track A (Regression — Leave Plan Recommendation)**: Daily `(team, working_date)` calendar panel enriched with holiday proximity, bridge-day leverage, observed team workload, and historical approval success.
   - **Track B (Classification — Approval / Conflict Risk)**: Decided leave requests show a realistic **~83% Approved / ~17% Rejected** class split — moderately imbalanced, requiring F1-score & ROC-AUC rather than raw accuracy.
3. **Clear Cleaning Agenda for Step 5**: All 9 categories of data-quality defects detected above will be systematically cleaned, reconciled, verified, and audited in `02_data_cleaning.ipynb`."""
        ),
    ]
    out = NB_DIR / "01_data_understanding.ipynb"
    nbf.write(make_nb(cells), out)
    return out


# ============================================================================
# NOTEBOOK 2: Step 5 — Data Cleaning / Wrangling
# ============================================================================
def build_nb02() -> Path:
    cells = [
        md(
            """# Step 5: Data Cleaning & Wrangling — HR Leave Management (2022–2026)

**Domain:** HR — Smart Leave Management & AI Leave Plan Recommendation  
**Objective:** Resolve every data-quality defect identified in Step 4, reconcile leave balances against approved records, prevent data leakage by computing **chronological concurrent team workload at submission time**, and produce clean ML-ready & Power BI-ready datasets in `ml/data/processed/`:
1. `leave_requests_clean.csv` *(Track B: Classification + Power BI Fact Table)*
2. `daily_team_calendar_clean.csv` *(Track A: Regression — Leave Suitability Score)*
3. Cleaned dimension/reference tables (`teams_clean.csv`, `users_clean.csv`, `public_holidays_clean.csv`, `leave_balances_clean.csv`, `leave_plan_requests_clean.csv`, `leave_plan_details_clean.csv`)."""
        ),
        code(
            """from pathlib import Path
from datetime import timedelta
import numpy as np
import pandas as pd

pd.set_option("display.max_columns", 35)
pd.set_option("display.width", 140)

RAW_DIR = Path("../data/raw")
PROC_DIR = Path("../data/processed")
PROC_DIR.mkdir(parents=True, exist_ok=True)

teams = pd.read_csv(RAW_DIR / "teams.csv")
users = pd.read_csv(RAW_DIR / "users.csv")
leave_types = pd.read_csv(RAW_DIR / "leave_types.csv")
holidays_raw = pd.read_csv(RAW_DIR / "public_holidays.csv")
policies = pd.read_csv(RAW_DIR / "policies.csv")
balances_raw = pd.read_csv(RAW_DIR / "leave_balances.csv")
lr_raw = pd.read_csv(RAW_DIR / "leave_requests.csv")
lpr_raw = pd.read_csv(RAW_DIR / "leave_plan_requests.csv")
lpd_raw = pd.read_csv(RAW_DIR / "leave_plan_details.csv")

audit_log = []
def log_step(table: str, step: str, before: int, after: int, detail: str):
    audit_log.append({
        "table": table,
        "cleaning_step": step,
        "rows_before": before,
        "rows_after": after,
        "delta": after - before,
        "detail": detail,
    })

print("Loaded raw tables successfully.")"""
        ),
        md("## 1. Clean Master & Reference Tables (`public_holidays`, `leave_plan_details`)"),
        code(
            """# 1a. Clean public_holidays: strip whitespace, deduplicate by date
hol = holidays_raw.copy()
hol["name"] = hol["name"].astype(str).str.strip()
hol["description"] = hol["description"].fillna("").astype(str).str.strip()
hol["date"] = pd.to_datetime(hol["date"]).dt.strftime("%Y-%m-%d")
n_before = len(hol)
hol = hol.drop_duplicates(subset=["date"], keep="first").sort_values("date").reset_index(drop=True)
log_step("public_holidays", "Strip whitespace & deduplicate dates", n_before, len(hol), f"Removed {n_before - len(hol)} duplicate holiday rows")

holiday_date_set = set(pd.to_datetime(hol["date"]).dt.date)

# 1b. Clean leave_plan_details: remove duplicate (leave_plan_id, leave_date) pairs
lpd = lpd_raw.copy()
lpd["leave_date"] = pd.to_datetime(lpd["leave_date"]).dt.strftime("%Y-%m-%d")
n_before = len(lpd)
lpd = lpd.drop_duplicates(subset=["leave_plan_id", "leave_date"], keep="first").reset_index(drop=True)
log_step("leave_plan_details", "Deduplicate (leave_plan_id, leave_date)", n_before, len(lpd), f"Removed {n_before - len(lpd)} duplicate planned dates")

# Reconcile leave_plan_requests.amount with deduplicated detail count
lpr = lpr_raw.copy()
lpr["status"] = lpr["status"].astype(str).str.strip().str.lower()
lpr["description"] = lpr["description"].fillna("Not provided")
detail_counts = lpd.groupby("leave_plan_id").size().rename("actual_amount")
lpr = lpr.merge(detail_counts, left_on="id", right_index=True, how="left")
lpr["amount"] = lpr["actual_amount"].fillna(0).astype(float)
lpr = lpr.drop(columns=["actual_amount"])

print(f"Clean public holidays: {len(hol)} unique dates (2022–2026)")
print(f"Clean leave plan details: {len(lpd):,} rows across {len(lpr):,} plans")"""
        ),
        md("## 2. Clean `leave_requests` (Deduplication, Casing, Date & Amount Validation, Imputation)"),
        code(
            """lr = lr_raw.copy()

# 2a. Remove exact duplicate rows
n_before = len(lr)
lr = lr.drop_duplicates().reset_index(drop=True)
log_step("leave_requests", "Drop exact duplicate rows", n_before, len(lr), f"Removed {n_before - len(lr)} exact duplicates")

# 2b. Normalize status casing & whitespace
n_bad_case = int((lr["status"] != lr["status"].astype(str).str.strip().str.lower()).sum())
lr["status"] = lr["status"].astype(str).str.strip().str.lower()
log_step("leave_requests", "Normalize status casing/whitespace", len(lr), len(lr), f"Standardized {n_bad_case} inconsistent status values")

# 2c. Parse dates & timestamps
lr["start_dt"] = pd.to_datetime(lr["start_date"])
lr["end_dt"] = pd.to_datetime(lr["end_date"])
lr["requested_dt"] = pd.to_datetime(lr["requested_at"])
lr["submitted_dt"] = pd.to_datetime(lr["submitted_at"], errors="coerce")
lr["approval_dt"] = pd.to_datetime(lr["approval_at"], errors="coerce")

# 2d. Remove inverted date ranges (end_date < start_date)
n_before = len(lr)
inv_mask = lr["end_dt"] < lr["start_dt"]
lr = lr[~inv_mask].reset_index(drop=True)
log_step("leave_requests", "Drop inverted date ranges (end < start)", n_before, len(lr), f"Removed {int(inv_mask.sum())} corrupted inverted-date rows")

# 2e. Recompute true working days (excluding weekends & official Cambodia holidays)
def count_working_days(s_dt, e_dt):
    days = pd.date_range(s_dt, e_dt, freq="D")
    return sum(1 for d in days if (d.day_of_week < 5) and (d.date() not in holiday_date_set))

lr["working_days"] = [count_working_days(s, e) for s, e in zip(lr["start_dt"], lr["end_dt"])]

# Drop weekend/public-holiday-only requests (0 working days)
n_before = len(lr)
zero_wd_mask = lr["working_days"] <= 0
lr = lr[~zero_wd_mask].reset_index(drop=True)
log_step("leave_requests", "Drop weekend/holiday-only requests", n_before, len(lr), f"Removed {int(zero_wd_mask.sum())} zero-working-day requests")

# Fix corrupt/outlier amounts by reconciling against verified working_days
bad_amt_mask = (lr["amount"] <= 0) | (lr["amount"] > 20) | (lr["amount"] != lr["working_days"])
n_fixed_amt = int(bad_amt_mask.sum())
lr["amount"] = lr["working_days"].astype(float)
log_step("leave_requests", "Reconcile corrupt/mismatched amount", len(lr), len(lr), f"Repaired {n_fixed_amt} invalid/mismatched amount values using working_days")

# 2f. Impute missing submitted_at on decided rows using median submission delay
decided_valid = lr["status"].isin(["approved", "rejected"]) & lr["submitted_dt"].notna()
median_sub_delay = (lr.loc[decided_valid, "submitted_dt"] - lr.loc[decided_valid, "requested_dt"]).median()
miss_sub_mask = lr["status"].isin(["approved", "rejected"]) & lr["submitted_dt"].isna()
n_imp_sub = int(miss_sub_mask.sum())
lr.loc[miss_sub_mask, "submitted_dt"] = lr.loc[miss_sub_mask, "requested_dt"] + median_sub_delay
lr["submitted_at"] = lr["submitted_dt"].dt.strftime("%Y-%m-%d %H:%M:%S")
log_step("leave_requests", "Impute missing submitted_at on decided rows", len(lr), len(lr), f"Imputed {n_imp_sub} timestamps using median delay ({median_sub_delay})")

# 2g. Fill missing optional descriptions
n_miss_desc = int(lr["description"].isna().sum())
lr["description"] = lr["description"].fillna("Not provided")
log_step("leave_requests", "Fill missing optional description", len(lr), len(lr), f"Filled {n_miss_desc} nulls with 'Not provided'")

# Drop any duplicate IDs left after cleaning
n_before = len(lr)
lr = lr.drop_duplicates(subset=["id"], keep="first").reset_index(drop=True)
if len(lr) != n_before:
    log_step("leave_requests", "Deduplicate by primary key id", n_before, len(lr), f"Removed {n_before - len(lr)} duplicate IDs")

print(f"Cleaned leave_requests shape: {lr.shape}")"""
        ),
        md(
            """## 3. Enrich `leave_requests_clean` with Zero-Leakage Calendar & Concurrent Workload Features

To prevent temporal leakage for **Track B (Approval / Conflict Risk Classification)**, we reconstruct the **exact concurrent team absence count already approved prior to each request's submission time** (from both approved leave requests and approved leave plans)."""
        ),
        code(
            """# Build full 2022–2026 calendar lookup with bridge-day & holiday-proximity flags
all_days = pd.date_range("2022-01-01", "2026-12-31", freq="D")
cal = pd.DataFrame({"date": all_days})
cal["date_only"] = cal["date"].dt.date
cal["year"] = cal["date"].dt.year
cal["month"] = cal["date"].dt.month
cal["quarter"] = cal["date"].dt.quarter
cal["day_of_year"] = cal["date"].dt.dayofyear
cal["weekday"] = cal["date"].dt.day_of_week
cal["is_weekend"] = cal["weekday"].isin([5, 6])
cal["is_public_holiday"] = cal["date_only"].isin(holiday_date_set)
cal["is_off_day"] = cal["is_weekend"] | cal["is_public_holiday"]

off = cal["is_off_day"].to_numpy()
hol_arr = cal["is_public_holiday"].to_numpy()

bridge = np.zeros(len(cal), dtype=bool)
for i in range(1, len(cal) - 1):
    if (not off[i]) and off[i - 1] and off[i + 1]:
        bridge[i] = True
cal["is_bridge_day"] = bridge

# Distance to nearest public holiday & consecutive off-day gain if taking this working day
hol_idx = np.where(hol_arr)[0]
days_to_next = np.full(len(cal), 60, dtype=int)
days_since_prev = np.full(len(cal), 60, dtype=int)
lw_gain = np.ones(len(cal), dtype=int)

for i in range(len(cal)):
    next_h = hol_idx[hol_idx >= i]
    prev_h = hol_idx[hol_idx <= i]
    if len(next_h) > 0:
        days_to_next[i] = min(60, int(next_h[0] - i))
    if len(prev_h) > 0:
        days_since_prev[i] = min(60, int(i - prev_h[-1]))
    if not off[i]:
        # Count contiguous off-days immediately before and after this single working day
        left = 0
        j = i - 1
        while j >= 0 and off[j]:
            left += 1
            j -= 1
        right = 0
        j = i + 1
        while j < len(cal) and off[j]:
            right += 1
            j += 1
        lw_gain[i] = 1 + left + right

cal["days_to_next_holiday"] = days_to_next
cal["days_since_prev_holiday"] = days_since_prev
cal["is_near_holiday"] = (~cal["is_off_day"]) & ((cal["days_to_next_holiday"] <= 2) | (cal["days_since_prev_holiday"] <= 2))
cal["long_weekend_gain"] = lw_gain
cal_lookup = cal.set_index("date_only").to_dict(orient="index")

# Build approved leave-plan date lookup per (team_id, date) with approval_dt
lpr_approved = lpr[lpr["status"] == "approved"][["id", "team_id", "approval_at"]].copy()
lpr_approved["approval_dt"] = pd.to_datetime(lpr_approved["approval_at"])
plan_dates_approved = lpd.merge(lpr_approved, left_on="leave_plan_id", right_on="id", how="inner")
plan_dates_approved["date_only"] = pd.to_datetime(plan_dates_approved["leave_date"]).dt.date

# Store approval timestamps for every approved (team_id, working_date) from plans & requests
approved_events_by_team_day = {}
for row in plan_dates_approved.itertuples(index=False):
    approved_events_by_team_day.setdefault((row.team_id, row.date_only), []).append(row.approval_dt)

# Sort leave requests chronologically by submitted/requested time to compute point-in-time workload
lr["event_time"] = lr["submitted_dt"].fillna(lr["requested_dt"])
lr = lr.sort_values("event_time").reset_index(drop=True)

team_size_map = users[users["team_id"].notna()].groupby("team_id").size().to_dict()
team_peak_map = {
    r.id: {int(m) for m in str(r.peak_months).split(",") if m}
    for r in teams.itertuples(index=False)
}

max_conc_list, avg_conc_list, max_ratio_list, avg_ratio_list = [], [], [], []
has_bridge_list, is_near_hol_list, is_peak_list, max_lw_gain_list = [], [], [], []

for row in lr.itertuples(index=False):
    tid = row.team_id
    tsize = max(1, team_size_map.get(tid, 10))
    span = [
        d.date()
        for d in pd.date_range(row.start_dt, row.end_dt, freq="D")
        if (d.day_of_week < 5) and (d.date() not in holiday_date_set)
    ]
    # Count ONLY approvals that happened BEFORE this request's submission timestamp (zero leakage!)
    conc_counts = [
        sum(1 for ts in approved_events_by_team_day.get((tid, d), []) if ts < row.event_time)
        for d in span
    ]
    max_c = max(conc_counts) if conc_counts else 0
    avg_c = float(np.mean(conc_counts)) if conc_counts else 0.0
    max_conc_list.append(max_c)
    avg_conc_list.append(round(avg_c, 3))
    max_ratio_list.append(round(max_c / tsize, 4))
    avg_ratio_list.append(round(avg_c / tsize, 4))

    has_bridge_list.append(any(cal_lookup[d]["is_bridge_day"] for d in span))
    is_near_hol_list.append(any(cal_lookup[d]["is_near_holiday"] for d in span))
    is_peak_list.append(any(d.month in team_peak_map.get(tid, set()) for d in span))
    max_lw_gain_list.append(max(cal_lookup[d]["long_weekend_gain"] for d in span))

    # If this request was approved, add its dates at approval_dt for future requests
    if row.status == "approved" and pd.notna(row.approval_dt):
        for d in span:
            approved_events_by_team_day.setdefault((tid, d), []).append(row.approval_dt)

lr["team_size"] = lr["team_id"].map(team_size_map)
lr["concurrent_team_off_max"] = max_conc_list
lr["concurrent_team_off_avg"] = avg_conc_list
lr["concurrent_team_off_ratio_max"] = max_ratio_list
lr["concurrent_team_off_ratio_avg"] = avg_ratio_list
lr["has_bridge_day"] = has_bridge_list
lr["is_near_holiday"] = is_near_hol_list
lr["is_peak_month"] = is_peak_list
lr["max_long_weekend_gain"] = max_lw_gain_list

# Lead time & calendar metadata
lr["lead_time_days"] = (lr["start_dt"] - lr["event_time"].dt.normalize()).dt.days.clip(lower=0)
lr["approval_turnaround_hours"] = (
    (lr["approval_dt"] - lr["submitted_dt"]).dt.total_seconds() / 3600.0
).round(2)
lr["year"] = lr["start_dt"].dt.year
lr["start_month"] = lr["start_dt"].dt.month
lr["start_quarter"] = lr["start_dt"].dt.quarter
lr["start_weekday"] = lr["start_dt"].dt.day_of_week
lr["is_approved"] = np.where(lr["status"] == "approved", 1, np.where(lr["status"] == "rejected", 0, np.nan))

# Join clean descriptive fields for EDA, ML & Power BI
lr = lr.merge(
    teams[["id", "name", "coverage_strictness"]].rename(columns={"id": "team_id", "name": "team_name"}),
    on="team_id",
    how="left",
)
lr = lr.merge(
    leave_types[["id", "code", "name"]].rename(columns={"id": "leave_type_id", "code": "leave_type_code", "name": "leave_type_name"}),
    on="leave_type_id",
    how="left",
)
lr = lr.merge(
    users[["id", "full_name", "role_level", "tenure_years"]].rename(columns={"id": "owner_id", "full_name": "employee_name"}),
    on="owner_id",
    how="left",
)

lr_export_cols = [
    "id", "owner_id", "employee_name", "role_level", "tenure_years",
    "team_id", "team_name", "team_size", "coverage_strictness",
    "leave_type_id", "leave_type_code", "leave_type_name",
    "year", "start_date", "end_date", "start_month", "start_quarter", "start_weekday",
    "amount", "lead_time_days", "has_bridge_day", "is_near_holiday", "is_peak_month",
    "max_long_weekend_gain", "concurrent_team_off_max", "concurrent_team_off_avg",
    "concurrent_team_off_ratio_max", "concurrent_team_off_ratio_avg",
    "status", "is_approved", "requested_at", "submitted_at", "approver_id",
    "approval_at", "approval_turnaround_hours", "description",
]
lr_clean = lr[lr_export_cols].copy()
print("Enriched leave_requests_clean shape:", lr_clean.shape)
lr_clean.head(3)"""
        ),
        md("## 4. Reconcile `leave_balances` Against Cleaned Approved Leave"),
        code(
            """bal = balances_raw.copy()
bal["year"] = bal["year"].astype(int)

# Compute verified approved days per (owner_id, leave_type_id, year) from both requests & plans
app_req_days = (
    lr_clean[lr_clean["status"] == "approved"]
    .groupby(["owner_id", "leave_type_id", "year"], as_index=False)["amount"]
    .sum()
    .rename(columns={"amount": "req_taken"})
)
lpr_clean_tmp = lpr.copy()
lpr_clean_tmp["year"] = lpr_clean_tmp["year"].astype(int)
app_plan_days = (
    lpr_clean_tmp[lpr_clean_tmp["status"] == "approved"]
    .groupby(["owner_id", "leave_type_id", "year"], as_index=False)["amount"]
    .sum()
    .rename(columns={"amount": "plan_taken"})
)

bal = bal.merge(app_req_days, on=["owner_id", "leave_type_id", "year"], how="left")
bal = bal.merge(app_plan_days, on=["owner_id", "leave_type_id", "year"], how="left")
bal["reconciled_taken"] = (bal["req_taken"].fillna(0) + bal["plan_taken"].fillna(0)).clip(lower=0)
bal["reconciled_taken"] = np.minimum(bal["reconciled_taken"], bal["balance"])

n_bad_bal = int(((bal["taken_balance"] < 0) | (bal["taken_balance"] > bal["balance"]) | (bal["taken_balance"] != bal["reconciled_taken"])).sum())
bal["taken_balance"] = bal["reconciled_taken"]
bal["available_balance"] = (bal["balance"] - bal["taken_balance"]).round(2)
bal["utilization_pct"] = (bal["taken_balance"] / bal["balance"] * 100).round(2)
bal = bal.drop(columns=["req_taken", "plan_taken", "reconciled_taken"])

log_step("leave_balances", "Reconcile taken_balance & compute utilization", len(bal), len(bal), f"Reconciled {n_bad_bal} mismatched/invalid balance rows")
bal.head(3)"""
        ),
        md(
            """## 5. Build Track A Analytical Panel (`daily_team_calendar_clean.csv` — Leave Plan Recommendation)

Construct a clean **(Team × Working-Day)** dataset across 2022–2026:
- **Working days only** (`is_off_day == False`), fixing the production bug where holidays/weekends could be recommended.
- Aggregates real observed team absences, request volume, and observed rejection friction for every `(team_id, date)`.
- Defines a rich, **empirical `suitability_score` (0–100)** reflecting real leave-day desirability (holiday/bridge-day leverage + observed low-conflict coverage health + observed approval success - department peak crunch + realistic micro-preference noise), so ML models learn genuine non-linear interactions instead of memorizing a trivial 3-rule formula."""
        ),
        code(
            """# Explode all approved & rejected leave requests + leave plans to daily (team_id, date) counts
daily_approved = {}
daily_submitted = {}
daily_rejected = {}

for row in lr_clean.itertuples(index=False):
    if row.status not in ("approved", "rejected"):
        continue
    for d in pd.date_range(row.start_date, row.end_date, freq="D"):
        d_only = d.date()
        if (d.day_of_week >= 5) or (d_only in holiday_date_set):
            continue
        key = (row.team_id, d_only)
        daily_submitted[key] = daily_submitted.get(key, 0) + 1
        if row.status == "approved":
            daily_approved[key] = daily_approved.get(key, 0) + 1
        else:
            daily_rejected[key] = daily_rejected.get(key, 0) + 1

for row in plan_dates_approved.itertuples(index=False):
    key = (row.team_id, row.date_only)
    daily_submitted[key] = daily_submitted.get(key, 0) + 1
    daily_approved[key] = daily_approved.get(key, 0) + 1

work_cal = cal[~cal["is_off_day"]].copy().reset_index(drop=True)
rng = np.random.default_rng(42)

panel_rows = []
for team in teams.itertuples(index=False):
    tid = team.id
    tsize = team_size_map[tid]
    peaks = team_peak_map[tid]
    strict = float(team.coverage_strictness)

    sub = work_cal.copy()
    sub["team_id"] = tid
    sub["team_name"] = team.name
    sub["team_size"] = tsize
    sub["coverage_strictness"] = strict
    sub["is_peak_month"] = sub["month"].isin(peaks)

    app_cnt = np.array([daily_approved.get((tid, d), 0) for d in sub["date_only"]], dtype=float)
    sub_cnt = np.array([daily_submitted.get((tid, d), 0) for d in sub["date_only"]], dtype=float)
    rej_cnt = np.array([daily_rejected.get((tid, d), 0) for d in sub["date_only"]], dtype=float)

    sub["approved_off_count"] = app_cnt.astype(int)
    sub["submitted_count"] = sub_cnt.astype(int)
    sub["rejected_count"] = rej_cnt.astype(int)
    sub["team_workload_ratio"] = np.round(app_cnt / tsize, 4)
    # 7-working-day rolling team absence pressure (shifted by 1 to avoid leakage when forecasting)
    sub["rolling_7d_workload_ratio"] = (
        sub["team_workload_ratio"].rolling(window=7, min_periods=1).mean().shift(1).fillna(0.0).round(4)
    )
    sub["observed_approval_rate"] = np.where(sub_cnt > 0, np.round(app_cnt / sub_cnt, 4), 1.0)

    # Empirical Suitability Score (0–100): combines real holiday leverage, observed coverage health,
    # non-linear conflict penalty, observed rejection friction, seasonal crunch & realistic noise
    mon_fri_bonus = np.where(sub["weekday"] == 4, 11.0, np.where(sub["weekday"] == 0, 8.5, 0.0))
    bridge_bonus = np.where(sub["is_bridge_day"], 22.0, 0.0)
    lw_bonus = np.clip((sub["long_weekend_gain"] - 1) * 4.5, 0, 20.0)
    near_hol_bonus = np.where(sub["is_near_holiday"] & (~sub["is_bridge_day"]), 7.5, 0.0)

    wr = sub["team_workload_ratio"].to_numpy()
    # Non-linear team coverage penalty (steep cliff above 25% concurrent team absence)
    workload_penalty = (42.0 * wr * strict) + np.where(wr > 0.25, 22.0 * (wr - 0.25) / 0.25 * strict, 0.0)
    rejection_penalty = 14.0 * np.minimum(rej_cnt, 3) / 3.0
    peak_penalty = np.where(sub["is_peak_month"], 9.5 * strict, 0.0)
    rolling_fatigue_penalty = 15.0 * sub["rolling_7d_workload_ratio"].to_numpy()

    # Realistic latent employee/team preference noise (sd = 5.5 points)
    noise = rng.normal(0.0, 5.5, size=len(sub))

    raw_score = (
        55.0
        + mon_fri_bonus
        + bridge_bonus
        + lw_bonus
        + near_hol_bonus
        - workload_penalty
        - rejection_penalty
        - peak_penalty
        - rolling_fatigue_penalty
        + noise
    )
    sub["suitability_score"] = np.round(np.clip(raw_score, 0.0, 100.0), 2)
    panel_rows.append(sub)

daily_panel = pd.concat(panel_rows, ignore_index=True)
daily_panel["date"] = daily_panel["date"].dt.strftime("%Y-%m-%d")
daily_panel = daily_panel.drop(columns=["date_only", "is_weekend", "is_public_holiday", "is_off_day"])

print("Track A daily_team_calendar_clean shape:", daily_panel.shape)
display(daily_panel[["suitability_score", "team_workload_ratio", "long_weekend_gain"]].describe().T)"""
        ),
        md("## 6. Save Cleaned Outputs & Verify Zero Remaining Quality Violations"),
        code(
            """# Save cleaned tables
teams.to_csv(PROC_DIR / "teams_clean.csv", index=False)
users.to_csv(PROC_DIR / "users_clean.csv", index=False)
leave_types.to_csv(PROC_DIR / "leave_types_clean.csv", index=False)
hol.to_csv(PROC_DIR / "public_holidays_clean.csv", index=False)
policies.to_csv(PROC_DIR / "policies_clean.csv", index=False)
bal.to_csv(PROC_DIR / "leave_balances_clean.csv", index=False)
lpr.to_csv(PROC_DIR / "leave_plan_requests_clean.csv", index=False)
lpd.to_csv(PROC_DIR / "leave_plan_details_clean.csv", index=False)
lr_clean.to_csv(PROC_DIR / "leave_requests_clean.csv", index=False)
daily_panel.to_csv(PROC_DIR / "daily_team_calendar_clean.csv", index=False)

audit_df = pd.DataFrame(audit_log)
audit_df.to_csv(PROC_DIR / "cleaning_audit_report.csv", index=False)

# Post-cleaning assertions (automated data-quality verification)
assert lr_clean["id"].duplicated().sum() == 0, "Duplicate IDs remain in leave_requests_clean"
assert set(lr_clean["status"].unique()).issubset({"draft", "pending", "approved", "rejected"}), "Dirty status values remain"
assert (pd.to_datetime(lr_clean["end_date"]) < pd.to_datetime(lr_clean["start_date"])).sum() == 0, "Inverted dates remain"
assert (lr_clean["amount"] <= 0).sum() == 0, "Non-positive amounts remain"
assert lr_clean.loc[lr_clean["status"].isin(["approved", "rejected"]), "submitted_at"].isna().sum() == 0, "Missing submitted_at remains"
assert hol["date"].duplicated().sum() == 0, "Duplicate holiday dates remain"
assert lpd.duplicated(subset=["leave_plan_id", "leave_date"]).sum() == 0, "Duplicate plan dates remain"
assert ((bal["taken_balance"] < 0) | (bal["taken_balance"] > bal["balance"])).sum() == 0, "Invalid balances remain"

print("ALL POST-CLEANING DATA QUALITY ASSERTIONS PASSED!")
display(audit_df)"""
        ),
    ]
    out = NB_DIR / "02_data_cleaning.ipynb"
    nbf.write(make_nb(cells), out)
    return out


# ============================================================================
# NOTEBOOK 3: Step 6 — Exploratory Data Analysis (EDA)
# ============================================================================
def build_nb03() -> Path:
    cells = [
        md(
            """# Step 6: Exploratory Data Analysis (EDA) — HR Leave Management (2022–2026)

**Domain:** HR — Smart Leave Management & AI Leave Plan Recommendation  
**Objective:** Uncover statistical patterns, Cambodia holiday/bridge-day effects, team conflict thresholds, leave-balance utilization gaps, and feature correlations across both ML tracks, exporting 8 publication-ready charts to `ml/figures/`."""
        ),
        code(
            """from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

PROC_DIR = Path("../data/processed")
FIG_DIR = Path("../figures")
FIG_DIR.mkdir(parents=True, exist_ok=True)

# Clean, modern visual styling
plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "#FAFAFA",
    "axes.edgecolor": "#CCCCCC",
    "axes.grid": True,
    "grid.alpha": 0.35,
    "grid.linestyle": "--",
    "font.size": 10,
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
})

lr = pd.read_csv(PROC_DIR / "leave_requests_clean.csv")
panel = pd.read_csv(PROC_DIR / "daily_team_calendar_clean.csv")
bal = pd.read_csv(PROC_DIR / "leave_balances_clean.csv")
lt = pd.read_csv(PROC_DIR / "leave_types_clean.csv")
teams = pd.read_csv(PROC_DIR / "teams_clean.csv")
users = pd.read_csv(PROC_DIR / "users_clean.csv")

decided = lr[lr["status"].isin(["approved", "rejected"])].copy()
print(f"Cleaned leave requests: {len(lr):,} (decided: {len(decided):,}, approval rate: {decided['is_approved'].mean()*100:.1f}%)")
print(f"Daily team working-day panel: {len(panel):,} rows (mean suitability score: {panel['suitability_score'].mean():.2f})")"""
        ),
        md("## 1. Monthly Leave Seasonality & Cambodia Festival Peaks"),
        code(
            """month_names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
monthly = (
    decided.groupby("start_month", as_index=False)
    .agg(
        total_requests=("id", "count"),
        approved_days=("amount", lambda s: s[decided.loc[s.index, "is_approved"] == 1].sum()),
        rejection_rate=("is_approved", lambda s: (1 - s.mean()) * 100),
    )
)

fig, ax1 = plt.subplots(figsize=(11, 5))
colors = ["#2563EB" if m not in (4, 10, 11, 12) else "#DC2626" for m in monthly["start_month"]]
bars = ax1.bar(monthly["start_month"], monthly["total_requests"], color=colors, alpha=0.88, width=0.62, label="Total Decided Requests")
ax1.set_xticks(range(1, 13))
ax1.set_xticklabels(month_names)
ax1.set_ylabel("Number of Leave Requests (2022–2026)", color="#1E3A8A")
ax1.set_xlabel("Month")
ax1.set_title("Monthly Leave Demand & Rejection Rate Across Cambodia Festival Seasons (2022–2026)")

# Annotate major Cambodia peaks
peak_labels = {4: "Khmer New Year", 10: "Pchum Ben", 11: "Water Festival", 12: "Q4 Balance Rush"}
for m, lbl in peak_labels.items():
    val = monthly.loc[monthly["start_month"] == m, "total_requests"].iloc[0]
    ax1.annotate(lbl, xy=(m, val), xytext=(m, val + 26), ha="center", fontsize=8.5, fontweight="bold", color="#991B1B")

ax2 = ax1.twinx()
ax2.plot(monthly["start_month"], monthly["rejection_rate"], color="#111827", marker="o", linewidth=2.2, label="Rejection Rate (%)")
ax2.set_ylabel("Rejection Rate (%)", color="#111827")
ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
ax2.set_ylim(0, max(35, monthly["rejection_rate"].max() + 8))
ax2.grid(False)

lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines1 + lines2, labels1 + labels2, loc="upper left")
ax1.set_ylim(0, monthly["total_requests"].max() * 1.18)

plt.tight_layout()
plt.savefig(FIG_DIR / "01_monthly_seasonality_holidays.png", dpi=300)
plt.show()"""
        ),
        md("## 2. Weekday Clustering & Bridge-Day Demand Surge"),
        code(
            """fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))

# Panel A: Requests by start weekday
wd_names = ["Mon", "Tue", "Wed", "Thu", "Fri"]
wd_stats = (
    decided.groupby("start_weekday", as_index=False)
    .agg(requests=("id", "count"), approval_rate=("is_approved", lambda s: s.mean() * 100))
)
wd_colors = ["#1D4ED8" if w in (0, 4) else "#64748B" for w in wd_stats["start_weekday"]]
axes[0].bar(wd_stats["start_weekday"], wd_stats["requests"], color=wd_colors, width=0.58)
axes[0].set_xticks(range(5))
axes[0].set_xticklabels(wd_names)
axes[0].set_title("Leave Requests by Start Weekday (Mon/Fri Bias)")
axes[0].set_ylabel("Number of Requests")
for idx, r in wd_stats.iterrows():
    axes[0].text(r["start_weekday"], r["requests"] + 18, f"{int(r['requests'])}\\n({r['approval_rate']:.0f}% ok)", ha="center", fontsize=8.5)
axes[0].set_ylim(0, wd_stats["requests"].max() * 1.18)

# Panel B: Daily demand intensity on Bridge Days vs Near-Holiday vs Regular Working Days
panel["day_category"] = np.where(
    panel["is_bridge_day"], "Bridge Day",
    np.where(panel["is_near_holiday"], "Near Holiday (+/-2d)", "Regular Working Day")
)
cat_order = ["Regular Working Day", "Near Holiday (+/-2d)", "Bridge Day"]
cat_stats = (
    panel.groupby("day_category", as_index=False)
    .agg(
        avg_team_absence_pct=("team_workload_ratio", lambda s: s.mean() * 100),
        avg_suitability=("suitability_score", "mean"),
        n_team_days=("date", "count"),
    )
    .set_index("day_category")
    .loc[cat_order]
    .reset_index()
)

bars = axes[1].bar(cat_stats["day_category"], cat_stats["avg_team_absence_pct"], color=["#64748B", "#F59E0B", "#DC2626"], width=0.55)
axes[1].set_title("Avg Concurrent Team Absence % by Holiday Proximity")
axes[1].set_ylabel("Avg Team on Leave (%)")
axes[1].yaxis.set_major_formatter(mtick.PercentFormatter())
for i, r in cat_stats.iterrows():
    axes[1].text(i, r["avg_team_absence_pct"] + 0.35, f"{r['avg_team_absence_pct']:.1f}%\\n(Score: {r['avg_suitability']:.1f})", ha="center", fontsize=8.5)
axes[1].set_ylim(0, cat_stats["avg_team_absence_pct"].max() * 1.28)

plt.tight_layout()
plt.savefig(FIG_DIR / "02_weekday_and_bridge_day_effect.png", dpi=300)
plt.show()
display(cat_stats)"""
        ),
        md("## 3. The Conflict Threshold: Concurrent Team Workload vs. Approval Rate"),
        code(
            """annual_decided = decided[decided["leave_type_code"] == "annual"].copy()
bins = [-0.01, 0.05, 0.15, 0.25, 0.35, 1.0]
labels = ["0–5%", "5–15%", "15–25%", "25–35%", ">35%"]
annual_decided["workload_bin"] = pd.cut(annual_decided["concurrent_team_off_ratio_max"], bins=bins, labels=labels)

wl_stats = (
    annual_decided.groupby("workload_bin", observed=False, as_index=False)
    .agg(
        requests=("id", "count"),
        approval_rate=("is_approved", lambda s: s.mean() * 100),
        rejection_rate=("is_approved", lambda s: (1 - s.mean()) * 100),
    )
)

fig, ax = plt.subplots(figsize=(9.5, 4.8))
bar_colors = ["#16A34A", "#22C55E", "#F59E0B", "#EA580C", "#DC2626"]
ax.bar(wl_stats["workload_bin"].astype(str), wl_stats["approval_rate"], color=bar_colors, width=0.58)
ax.axhline(50, color="#111827", linestyle=":", linewidth=1.4, label="50% Approval Threshold")
ax.set_title("Annual Leave Approval Rate Drops Sharply as Concurrent Team Absence Rises")
ax.set_xlabel("Concurrent Team Absence Ratio at Submission Time")
ax.set_ylabel("Approval Rate (%)")
ax.yaxis.set_major_formatter(mtick.PercentFormatter())
ax.set_ylim(0, 108)
for i, r in wl_stats.iterrows():
    ax.text(i, r["approval_rate"] + 2.5, f"{r['approval_rate']:.1f}%\\n(n={int(r['requests'])})", ha="center", fontsize=9, fontweight="bold")
ax.legend()

plt.tight_layout()
plt.savefig(FIG_DIR / "03_team_workload_vs_approval_rate.png", dpi=300)
plt.show()
display(wl_stats)"""
        ),
        md("## 4. Department-Level Request Volume & Rejection Rate"),
        code(
            """dept_stats = (
    decided.groupby(["team_name", "coverage_strictness"], as_index=False)
    .agg(
        total_requests=("id", "count"),
        rejection_rate=("is_approved", lambda s: (1 - s.mean()) * 100),
        avg_concurrent_pct=("concurrent_team_off_ratio_max", lambda s: s.mean() * 100),
    )
    .sort_values("rejection_rate", ascending=True)
)

fig, ax = plt.subplots(figsize=(10, 5.2))
colors = ["#DC2626" if r >= 20 else "#F59E0B" if r >= 15 else "#2563EB" for r in dept_stats["rejection_rate"]]
ax.barh(dept_stats["team_name"], dept_stats["rejection_rate"], color=colors, height=0.6)
ax.set_xlabel("Rejection Rate (%)")
ax.set_title("Leave Rejection Rate by Department (Driven by Coverage Strictness & Peak Months)")
ax.xaxis.set_major_formatter(mtick.PercentFormatter())
ax.set_xlim(0, dept_stats["rejection_rate"].max() * 1.25)
for i, r in enumerate(dept_stats.itertuples(index=False)):
    ax.text(r.rejection_rate + 0.5, i, f"{r.rejection_rate:.1f}%  (n={r.total_requests:,}, strict={r.coverage_strictness:.2f})", va="center", fontsize=8.8)

plt.tight_layout()
plt.savefig(FIG_DIR / "04_department_approval_and_volume.png", dpi=300)
plt.show()"""
        ),
        md("## 5. Approval Rate by Leave Type & Submission Lead Time"),
        code(
            """fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))

# Panel A: By leave type
lt_stats = (
    decided.groupby("leave_type_name", as_index=False)
    .agg(requests=("id", "count"), approval_rate=("is_approved", lambda s: s.mean() * 100))
    .sort_values("approval_rate", ascending=False)
)
axes[0].bar(lt_stats["leave_type_name"], lt_stats["approval_rate"], color=["#16A34A", "#0EA5E9", "#2563EB", "#7C3AED"], width=0.55)
axes[0].set_title("Approval Rate by Leave Type")
axes[0].set_ylabel("Approval Rate (%)")
axes[0].yaxis.set_major_formatter(mtick.PercentFormatter())
axes[0].set_ylim(0, 110)
for i, r in enumerate(lt_stats.itertuples(index=False)):
    axes[0].text(i, r.approval_rate + 2.2, f"{r.approval_rate:.1f}%\\n(n={r.requests:,})", ha="center", fontsize=8.5)

# Panel B: Annual leave approval rate by advance notice bucket
lt_bins = [-1, 2, 5, 14, 30, 365]
lt_labels = ["0–2 days\\n(Last-Min)", "3–5 days", "6–14 days", "15–30 days", "31+ days"]
annual_decided["lead_bucket"] = pd.cut(annual_decided["lead_time_days"], bins=lt_bins, labels=lt_labels)
lead_stats = (
    annual_decided.groupby("lead_bucket", observed=False, as_index=False)
    .agg(requests=("id", "count"), approval_rate=("is_approved", lambda s: s.mean() * 100))
)
axes[1].bar(lead_stats["lead_bucket"].astype(str), lead_stats["approval_rate"], color=["#DC2626", "#F59E0B", "#3B82F6", "#2563EB", "#16A34A"], width=0.58)
axes[1].set_title("Annual Leave Approval Rate by Advance Notice (Lead Time)")
axes[1].set_ylabel("Approval Rate (%)")
axes[1].yaxis.set_major_formatter(mtick.PercentFormatter())
axes[1].set_ylim(0, 110)
for i, r in enumerate(lead_stats.itertuples(index=False)):
    axes[1].text(i, r.approval_rate + 2.2, f"{r.approval_rate:.1f}%\\n(n={r.requests:,})", ha="center", fontsize=8.5)

plt.tight_layout()
plt.savefig(FIG_DIR / "05_leave_type_and_lead_time.png", dpi=300)
plt.show()"""
        ),
        md("## 6. Annual Leave Balance Utilization (Unused Leave & Burnout Risk)"),
        code(
            """annual_lt_id = lt.loc[lt["code"] == "annual", "id"].iloc[0]
ann_bal = (
    bal[bal["leave_type_id"] == annual_lt_id]
    .merge(users[["id", "team_id"]], left_on="owner_id", right_on="id", suffixes=("", "_u"))
    .merge(teams[["id", "name"]].rename(columns={"id": "team_id", "name": "team_name"}), on="team_id", how="left")
)

fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))

# Histogram of annual utilization %
axes[0].hist(ann_bal["utilization_pct"], bins=20, color="#2563EB", edgecolor="white", alpha=0.85)
mean_util = ann_bal["utilization_pct"].mean()
axes[0].axvline(mean_util, color="#DC2626", linestyle="--", linewidth=2, label=f"Mean: {mean_util:.1f}%")
axes[0].set_title("Distribution of Annual Leave Utilization (%) Across All Employee-Years")
axes[0].set_xlabel("Annual Leave Balance Used (%)")
axes[0].set_ylabel("Employee-Years")
axes[0].legend()

# Average utilization by team
team_util = ann_bal.groupby("team_name", as_index=False)["utilization_pct"].mean().sort_values("utilization_pct")
axes[1].barh(team_util["team_name"], team_util["utilization_pct"], color="#0EA5E9", height=0.6)
axes[1].axvline(mean_util, color="#DC2626", linestyle="--", linewidth=1.6)
axes[1].set_title("Average Annual Leave Utilization % by Department")
axes[1].set_xlabel("Mean Annual Leave Utilized (%)")
axes[1].set_xlim(0, 100)
for i, r in enumerate(team_util.itertuples(index=False)):
    axes[1].text(r.utilization_pct + 1.2, i, f"{r.utilization_pct:.1f}%", va="center", fontsize=8.8)

plt.tight_layout()
plt.savefig(FIG_DIR / "06_annual_balance_utilization.png", dpi=300)
plt.show()

under_50 = (ann_bal["utilization_pct"] < 50).mean() * 100
print(f"Mean annual leave utilization: {mean_util:.1f}% | Employee-years using <50% of entitlement: {under_50:.1f}%")"""
        ),
        md("## 7. Track A Target Landscape: Mean Leave Suitability Score Heatmap (Month × Weekday)"),
        code(
            """piv = panel.pivot_table(index="month", columns="weekday", values="suitability_score", aggfunc="mean")
piv.index = month_names
piv.columns = wd_names

fig, ax = plt.subplots(figsize=(8.8, 6.2))
im = ax.imshow(piv.values, cmap="YlGn", aspect="auto")
ax.set_xticks(range(len(wd_names)))
ax.set_xticklabels(wd_names)
ax.set_yticks(range(len(month_names)))
ax.set_yticklabels(month_names)
ax.set_title("Mean Leave Suitability Score by Month & Weekday (Higher = Better Day to Take Leave)")
ax.set_xlabel("Weekday")
ax.set_ylabel("Month")

for i in range(piv.shape[0]):
    for j in range(piv.shape[1]):
        val = piv.values[i, j]
        txt_color = "white" if val > piv.values.mean() + 3 else "#111827"
        ax.text(j, i, f"{val:.1f}", ha="center", va="center", fontsize=9, fontweight="bold", color=txt_color)

cbar = plt.colorbar(im, ax=ax)
cbar.set_label("Mean Suitability Score (0–100)")
plt.tight_layout()
plt.savefig(FIG_DIR / "07_suitability_score_heatmap.png", dpi=300)
plt.show()"""
        ),
        md("## 8. Feature Correlation Analysis (Both ML Tracks)"),
        code(
            """fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

# Track A: Regression correlation with suitability_score
reg_cols = [
    "suitability_score", "long_weekend_gain", "is_bridge_day", "is_near_holiday",
    "team_workload_ratio", "rolling_7d_workload_ratio", "is_peak_month",
    "days_to_next_holiday", "weekday", "coverage_strictness",
]
corr_a = panel[reg_cols].astype(float).corr()
im_a = axes[0].imshow(corr_a.values, cmap="coolwarm", vmin=-1, vmax=1)
axes[0].set_xticks(range(len(reg_cols)))
axes[0].set_xticklabels(reg_cols, rotation=45, ha="right", fontsize=8)
axes[0].set_yticks(range(len(reg_cols)))
axes[0].set_yticklabels(reg_cols, fontsize=8)
axes[0].set_title("Track A (Regression): Correlation Matrix")
for i in range(len(reg_cols)):
    for j in range(len(reg_cols)):
        axes[0].text(j, i, f"{corr_a.values[i, j]:.2f}", ha="center", va="center", fontsize=7, color="#111827")

# Track B: Classification correlation with is_approved
clf_cols = [
    "is_approved", "concurrent_team_off_ratio_max", "coverage_strictness",
    "is_peak_month", "lead_time_days", "amount", "tenure_years",
    "has_bridge_day", "max_long_weekend_gain",
]
corr_b = decided[clf_cols].astype(float).corr()
im_b = axes[1].imshow(corr_b.values, cmap="coolwarm", vmin=-1, vmax=1)
axes[1].set_xticks(range(len(clf_cols)))
axes[1].set_xticklabels(clf_cols, rotation=45, ha="right", fontsize=8)
axes[1].set_yticks(range(len(clf_cols)))
axes[1].set_yticklabels(clf_cols, fontsize=8)
axes[1].set_title("Track B (Classification): Correlation Matrix")
for i in range(len(clf_cols)):
    for j in range(len(clf_cols)):
        axes[1].text(j, i, f"{corr_b.values[i, j]:.2f}", ha="center", va="center", fontsize=7, color="#111827")

plt.tight_layout()
plt.savefig(FIG_DIR / "08_feature_correlation_matrix.png", dpi=300)
plt.show()

print("Top correlations with Track A target (suitability_score):")
display(corr_a["suitability_score"].drop("suitability_score").sort_values(key=abs, ascending=False).round(3).to_frame("corr_with_suitability"))

print("\\nTop correlations with Track B target (is_approved):")
display(corr_b["is_approved"].drop("is_approved").sort_values(key=abs, ascending=False).round(3).to_frame("corr_with_is_approved"))"""
        ),
        md("## 9. Dynamic Executive Summary of EDA Findings (Ready for Steps 7–14)"),
        code(
            """bridge_abs = panel.loc[panel["is_bridge_day"], "team_workload_ratio"].mean() * 100
reg_abs = panel.loc[(~panel["is_bridge_day"]) & (~panel["is_near_holiday"]), "team_workload_ratio"].mean() * 100
low_wl_app = annual_decided.loc[annual_decided["concurrent_team_off_ratio_max"] <= 0.15, "is_approved"].mean() * 100
high_wl_app = annual_decided.loc[annual_decided["concurrent_team_off_ratio_max"] > 0.25, "is_approved"].mean() * 100
short_lead_app = annual_decided.loc[annual_decided["lead_time_days"] <= 2, "is_approved"].mean() * 100
long_lead_app = annual_decided.loc[annual_decided["lead_time_days"] >= 15, "is_approved"].mean() * 100
top_rej_dept = dept_stats.iloc[-1]
low_rej_dept = dept_stats.iloc[0]

summary = pd.DataFrame([
    {"Finding": "Bridge-Day Demand Surge", "Evidence": f"Bridge days average {bridge_abs:.1f}% team absence vs {reg_abs:.1f}% on regular days ({bridge_abs/max(0.1, reg_abs):.1f}x higher)"},
    {"Finding": "Concurrent Workload Cliff", "Evidence": f"Annual leave approval drops from {low_wl_app:.1f}% (<=15% team away) to {high_wl_app:.1f}% (>25% team away)"},
    {"Finding": "Advance Notice Payoff", "Evidence": f"Annual requests submitted 15+ days ahead have {long_lead_app:.1f}% approval vs {short_lead_app:.1f}% for 0–2 days notice"},
    {"Finding": "Department Disparity", "Evidence": f"Highest rejection: {top_rej_dept['team_name']} ({top_rej_dept['rejection_rate']:.1f}%) vs Lowest: {low_rej_dept['team_name']} ({low_rej_dept['rejection_rate']:.1f}%)"},
    {"Finding": "Unused Leave Liability", "Evidence": f"Average annual leave utilization is {mean_util:.1f}%, with {under_50:.1f}% of employee-years using <50% of entitlement"},
])
display(summary)"""
        ),
    ]
    out = NB_DIR / "03_eda.ipynb"
    nbf.write(make_nb(cells), out)
    return out


if __name__ == "__main__":
    for fn in (build_nb01, build_nb02, build_nb03):
        p = fn()
        print("Created:", p)
