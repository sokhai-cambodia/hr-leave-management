"""
Step 3: Hybrid HR Leave Management Dataset Generator (2022–2026)
================================================================
Generates a reproducible, privacy-safe 5-year HR dataset anchored to:
  1. Official Cambodia Public Holiday Calendars (2022–2026), including
     fixed national holidays and lunar-calendar festivals (Khmer New Year,
     Visak Bochea, Royal Ploughing, Pchum Ben, Water Festival).
  2. Empirical HR behavioral priors (monthly seasonality, weekday clustering,
     bridge-day spikes, Q4 leave-utilization rush, team coverage dynamics,
     and realistic manager approval variance).
  3. Exact PostgreSQL application schema from `backend/app/leave_models/`
     so outputs integrate seamlessly with FastAPI, ML notebooks, and Power BI.
  4. Realistic raw data-quality defects (~2–4% of rows) intentionally
     injected and logged for Step 5 (Data Cleaning / Wrangling).

Run:
    python ml/src/generate_dataset.py
"""

from __future__ import annotations

import json
import math
import uuid
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
YEARS = [2022, 2023, 2024, 2025, 2026]
NAMESPACE = uuid.UUID("7f3b5c10-9a2d-4e8a-b2d1-6f12c9a04e11")

ROOT_DIR = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT_DIR / "data" / "raw"


def det_uuid(key: str) -> str:
    return str(uuid.uuid5(NAMESPACE, key))


# ---------------------------------------------------------------------------
# 1. Official Cambodia Public Holidays (2022–2026)
# ---------------------------------------------------------------------------
def build_cambodia_holidays() -> list[tuple[str, str, str]]:
    """Return list of (YYYY-MM-DD, name, description) for 2022–2026."""
    holidays: list[tuple[str, str, str]] = []

    fixed = [
        ("01-01", "International New Year's Day", "Fixed national holiday"),
        ("01-07", "Victory over Genocide Day", "Fixed national holiday"),
        ("03-08", "International Women's Day", "Fixed national holiday"),
        ("05-01", "International Labor Day", "Fixed national holiday"),
        ("05-14", "King Norodom Sihamoni's Birthday", "Royal fixed holiday"),
        ("06-18", "Queen Mother's Birthday", "Royal fixed holiday"),
        ("09-24", "Constitutional Day", "Fixed national holiday"),
        ("10-15", "Commemoration Day of King's Father", "Royal remembrance holiday"),
        ("10-29", "King's Coronation Day", "Royal fixed holiday"),
        ("11-09", "Independence Day", "Fixed national holiday"),
    ]

    # Official lunar-adjusted / multi-day festivals per year
    variable_by_year: dict[int, list[tuple[str, str, str]]] = {
        2022: [
            ("2022-04-14", "Khmer New Year (Day 1)", "Chaul Chnam Thmey"),
            ("2022-04-15", "Khmer New Year (Day 2)", "Chaul Chnam Thmey"),
            ("2022-04-16", "Khmer New Year (Day 3)", "Chaul Chnam Thmey"),
            ("2022-05-15", "Visak Bochea Day", "Buddhist lunar holiday"),
            ("2022-05-19", "Royal Ploughing Ceremony", "Traditional lunar holiday"),
            ("2022-09-24", "Pchum Ben Festival (Day 1)", "Ancestors' Day"),
            ("2022-09-25", "Pchum Ben Festival (Day 2)", "Ancestors' Day"),
            ("2022-09-26", "Pchum Ben Festival (Day 3)", "Ancestors' Day"),
            ("2022-11-07", "Water Festival (Day 1)", "Bon Om Touk"),
            ("2022-11-08", "Water Festival (Day 2)", "Bon Om Touk"),
            ("2022-11-09", "Water Festival (Day 3)", "Bon Om Touk"),
        ],
        2023: [
            ("2023-04-14", "Khmer New Year (Day 1)", "Chaul Chnam Thmey"),
            ("2023-04-15", "Khmer New Year (Day 2)", "Chaul Chnam Thmey"),
            ("2023-04-16", "Khmer New Year (Day 3)", "Chaul Chnam Thmey"),
            ("2023-05-04", "Visak Bochea Day", "Buddhist lunar holiday"),
            ("2023-05-08", "Royal Ploughing Ceremony", "Traditional lunar holiday"),
            ("2023-10-13", "Pchum Ben Festival (Day 1)", "Ancestors' Day"),
            ("2023-10-14", "Pchum Ben Festival (Day 2)", "Ancestors' Day"),
            ("2023-10-15", "Pchum Ben Festival (Day 3)", "Ancestors' Day"),
            ("2023-11-26", "Water Festival (Day 1)", "Bon Om Touk"),
            ("2023-11-27", "Water Festival (Day 2)", "Bon Om Touk"),
            ("2023-11-28", "Water Festival (Day 3)", "Bon Om Touk"),
        ],
        2024: [
            ("2024-04-13", "Khmer New Year (Day 1)", "Chaul Chnam Thmey (Leap Year)"),
            ("2024-04-14", "Khmer New Year (Day 2)", "Chaul Chnam Thmey"),
            ("2024-04-15", "Khmer New Year (Day 3)", "Chaul Chnam Thmey"),
            ("2024-04-16", "Khmer New Year (Day 4)", "Chaul Chnam Thmey"),
            ("2024-05-22", "Visak Bochea Day", "Buddhist lunar holiday"),
            ("2024-05-26", "Royal Ploughing Ceremony", "Traditional lunar holiday"),
            ("2024-10-01", "Pchum Ben Festival (Day 1)", "Ancestors' Day"),
            ("2024-10-02", "Pchum Ben Festival (Day 2)", "Ancestors' Day"),
            ("2024-10-03", "Pchum Ben Festival (Day 3)", "Ancestors' Day"),
            ("2024-11-14", "Water Festival (Day 1)", "Bon Om Touk"),
            ("2024-11-15", "Water Festival (Day 2)", "Bon Om Touk"),
            ("2024-11-16", "Water Festival (Day 3)", "Bon Om Touk"),
            ("2024-12-29", "Peace Day in Cambodia", "National Peace Day (introduced 2024)"),
        ],
        2025: [
            ("2025-04-14", "Khmer New Year (Day 1)", "Chaul Chnam Thmey"),
            ("2025-04-15", "Khmer New Year (Day 2)", "Chaul Chnam Thmey"),
            ("2025-04-16", "Khmer New Year (Day 3)", "Chaul Chnam Thmey"),
            ("2025-05-11", "Visak Bochea Day", "Buddhist lunar holiday"),
            ("2025-05-15", "Royal Ploughing Ceremony", "Traditional lunar holiday"),
            ("2025-09-21", "Pchum Ben Festival (Day 1)", "Ancestors' Day"),
            ("2025-09-22", "Pchum Ben Festival (Day 2)", "Ancestors' Day"),
            ("2025-09-23", "Pchum Ben Festival (Day 3)", "Ancestors' Day"),
            ("2025-11-04", "Water Festival (Day 1)", "Bon Om Touk"),
            ("2025-11-05", "Water Festival (Day 2)", "Bon Om Touk"),
            ("2025-11-06", "Water Festival (Day 3)", "Bon Om Touk"),
            ("2025-12-29", "Peace Day in Cambodia", "National Peace Day"),
        ],
        2026: [
            ("2026-04-14", "Khmer New Year (Day 1)", "Chaul Chnam Thmey"),
            ("2026-04-15", "Khmer New Year (Day 2)", "Chaul Chnam Thmey"),
            ("2026-04-16", "Khmer New Year (Day 3)", "Chaul Chnam Thmey"),
            ("2026-04-30", "Visak Bochea Day", "Buddhist lunar holiday"),
            ("2026-05-04", "Royal Ploughing Ceremony", "Traditional lunar holiday"),
            ("2026-10-09", "Pchum Ben Festival (Day 1)", "Ancestors' Day"),
            ("2026-10-10", "Pchum Ben Festival (Day 2)", "Ancestors' Day"),
            ("2026-10-11", "Pchum Ben Festival (Day 3)", "Ancestors' Day"),
            ("2026-11-23", "Water Festival (Day 1)", "Bon Om Touk"),
            ("2026-11-24", "Water Festival (Day 2)", "Bon Om Touk"),
            ("2026-11-25", "Water Festival (Day 3)", "Bon Om Touk"),
            ("2026-12-29", "Peace Day in Cambodia", "National Peace Day"),
        ],
    }

    for y in YEARS:
        seen_dates: set[str] = set()
        for md, name, desc in fixed:
            ds = f"{y}-{md}"
            holidays.append((ds, name, desc))
            seen_dates.add(ds)
        for ds, name, desc in variable_by_year[y]:
            if ds not in seen_dates:
                holidays.append((ds, name, desc))
                seen_dates.add(ds)
            else:
                # Merge combined holiday name if lunar festival overlaps fixed date
                holidays = [
                    (d, f"{n} & {name}", f"{dc}; {desc}") if d == ds else (d, n, dc)
                    for d, n, dc in holidays
                ]

    holidays.sort(key=lambda x: x[0])
    return holidays


# ---------------------------------------------------------------------------
# 2. Organization Blueprint (8 Realistic Departments, 120 Employees)
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class TeamSpec:
    name: str
    description: str
    size: int
    peak_months: tuple[int, ...]
    coverage_strictness: float  # Higher = stricter manager on concurrent absence


TEAM_SPECS = [
    TeamSpec("Engineering", "Core backend, frontend & mobile engineering", 22, (3, 6, 9, 11), 0.72),
    TeamSpec("Product & Design", "Product management and UX/UI design", 12, (2, 5, 8, 11), 0.58),
    TeamSpec("Data & Analytics", "Data science, BI, and ML engineering", 12, (1, 6, 12), 0.65),
    TeamSpec("Sales & Growth", "B2B sales, partnerships, and marketing", 18, (3, 6, 9, 12), 0.85),
    TeamSpec("Customer Operations", "24/7 customer support & onboarding", 20, (4, 10, 11, 12), 0.92),
    TeamSpec("Finance & Accounting", "Payroll, tax, audit, and FP&A", 12, (1, 4, 12), 0.90),
    TeamSpec("Human Resources", "Talent acquisition, HR ops & L&D", 10, (1, 7, 12), 0.55),
    TeamSpec("IT Infrastructure", "Cloud DevOps, security, and internal IT", 14, (5, 8, 11), 0.80),
]

FIRST_NAMES = [
    "Sokha", "Dara", "Vanna", "Sophea", "Rithy", "Chanthy", "Borey", "Sreymom",
    "Kosal", "Nita", "Veasna", "Maly", "Pheakdey", "Channary", "Sovann", "Leakhena",
    "Ratanak", "Kanya", "Bunna", "Sreyneang", "Visal", "Thida", "Pich", "Sreypov",
    "Naroth", "Chenda", "Mony", "Kimseng", "Phalla", "Chakriya", "Vichea", "Bopha",
    "Sarith", "Kunthea", "Sopheak", "Kanha", "Darith", "Champa", "Piseth", "Sina",
]

LAST_NAMES = [
    "Sok", "Chan", "Kim", "Heng", "Ly", "Chea", "Nouv", "Chhim", "Meas", "Keo",
    "Touch", "Ouk", "Phan", "Seng", "Chou", "Tep", "Ros", "Chhay", "Pech", "Nhem",
    "Yim", "Kheng", "Khun", "Mao", "Vong", "Lim", "Hok", "Som", "Phorn", "Khorn",
]

LEAVE_DESCRIPTIONS = {
    "annual": [
        "Family trip to Siem Reap",
        "Long weekend rest with family",
        "Visiting hometown province",
        "Personal rest and recharge",
        "Extended holiday around Khmer New Year",
        "Pchum Ben family gathering",
        "Water Festival travel",
        "Year-end vacation",
        "Short personal getaway",
        "Attending relative wedding in province",
    ],
    "sick": [
        "Fever and flu recovery",
        "Medical clinic appointment",
        "Dental surgery recovery",
        "Food poisoning / rest at home",
        "Migraine and rest advised by doctor",
        "Follow-up health checkup",
    ],
    "special": [
        "Immediate family wedding ceremony",
        "Family bereavement leave",
        "Newborn family support",
        "Official civil registration / passport renewal",
    ],
    "unpaid": [
        "Extended overseas travel",
        "Personal study / exam preparation",
        "Extended family care",
    ],
}


def sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, x))))


def build_calendar_lookup(
    holidays_list: list[tuple[str, str, str]],
) -> pd.DataFrame:
    """Build daily calendar metadata (2022-01-01 to 2026-12-31) with bridge-day flags."""
    holiday_dates = {pd.Timestamp(d).date() for d, _, _ in holidays_list}
    all_days = pd.date_range(f"{YEARS[0]}-01-01", f"{YEARS[-1]}-12-31", freq="D")

    df = pd.DataFrame({"date": all_days})
    df["date_only"] = df["date"].dt.date
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    df["weekday"] = df["date"].dt.day_of_week  # 0=Mon .. 6=Sun
    df["is_weekend"] = df["weekday"].isin([5, 6])
    df["is_public_holiday"] = df["date_only"].isin(holiday_dates)
    df["is_off_day"] = df["is_weekend"] | df["is_public_holiday"]

    # Bridge day: working day sandwiched between two off-days
    off = df["is_off_day"].to_numpy()
    bridge = np.zeros(len(df), dtype=bool)
    for i in range(1, len(df) - 1):
        if (not off[i]) and off[i - 1] and off[i + 1]:
            bridge[i] = True
    df["is_bridge_day"] = bridge

    # Adjacent to public holiday (within +/- 2 days of an official holiday)
    hol_arr = df["is_public_holiday"].to_numpy()
    near_hol = np.zeros(len(df), dtype=bool)
    for i in range(len(df)):
        lo = max(0, i - 2)
        hi = min(len(df), i + 3)
        if (not off[i]) and hol_arr[lo:hi].any():
            near_hol[i] = True
    df["is_near_holiday"] = near_hol
    return df


def generate_all() -> dict[str, int]:
    rng = np.random.default_rng(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Admin + Teams + Users
    admin_id = det_uuid("user:admin")
    users_rows: list[dict] = [
        {
            "id": admin_id,
            "email": "admin@hrleave.example.com",
            "username": "hr_admin",
            "full_name": "System HR Admin",
            "phone_number": "+85512000001",
            "is_active": True,
            "is_superuser": True,
            "team_id": None,
            "role_level": "Admin",
            "hire_date": "2019-01-01",
            "tenure_years": 7.0,
        }
    ]

    teams_rows: list[dict] = []
    team_meta: dict[str, TeamSpec] = {}
    team_members_map: dict[str, list[dict]] = {}
    used_usernames: set[str] = {"hr_admin"}

    emp_counter = 1
    for t_idx, spec in enumerate(TEAM_SPECS):
        team_id = det_uuid(f"team:{spec.name}")
        team_meta[team_id] = spec
        members: list[dict] = []

        # Create manager (team_owner) first, then team members
        manager_id = det_uuid(f"user:mgr:{spec.name}")
        for m_idx in range(spec.size):
            is_mgr = m_idx == 0
            uid = manager_id if is_mgr else det_uuid(f"user:{spec.name}:{m_idx}")
            fn = FIRST_NAMES[(emp_counter * 7 + m_idx * 3) % len(FIRST_NAMES)]
            ln = LAST_NAMES[(emp_counter * 5 + t_idx * 4 + m_idx) % len(LAST_NAMES)]
            full_name = f"{ln} {fn}"
            base_uname = f"{fn.lower()}.{ln.lower()}"
            uname = base_uname
            suffix = 1
            while uname in used_usernames:
                suffix += 1
                uname = f"{base_uname}{suffix}"
            used_usernames.add(uname)

            if is_mgr:
                role = "Manager"
                hire_year = int(rng.choice([2018, 2019, 2020, 2021]))
            else:
                role = str(rng.choice(["Junior", "Mid", "Senior"], p=[0.32, 0.43, 0.25]))
                if role == "Senior":
                    hire_year = int(rng.choice([2019, 2020, 2021, 2022]))
                elif role == "Mid":
                    hire_year = int(rng.choice([2020, 2021, 2022, 2023]))
                else:
                    hire_year = int(rng.choice([2021, 2022, 2023, 2024]))

            hire_month = int(rng.integers(1, 13))
            hire_day = int(rng.integers(1, 28))
            hire_dt = date(hire_year, hire_month, hire_day)
            tenure = round((date(2026, 12, 31) - hire_dt).days / 365.25, 2)

            user_row = {
                "id": uid,
                "email": f"{uname}@hrleave.example.com",
                "username": uname,
                "full_name": full_name,
                "phone_number": f"+855{rng.choice([12, 17, 77, 89, 92])}{emp_counter:06d}",
                "is_active": True if rng.random() > 0.03 else False,
                "is_superuser": False,
                "team_id": team_id,
                "role_level": role,
                "hire_date": hire_dt.isoformat(),
                "tenure_years": tenure,
            }
            users_rows.append(user_row)
            members.append(user_row)
            emp_counter += 1

        teams_rows.append(
            {
                "id": team_id,
                "name": spec.name,
                "description": spec.description,
                "team_owner_id": manager_id,
                "owner_id": admin_id,
                "is_active": True,
                "peak_months": ",".join(map(str, spec.peak_months)),
                "coverage_strictness": spec.coverage_strictness,
            }
        )
        team_members_map[team_id] = members

    # 2. Leave Types
    leave_types_rows = [
        {
            "id": det_uuid("leavetype:annual"),
            "code": "annual",
            "name": "Annual Leave",
            "entitlement": 18,
            "description": "Cambodia Labor Law standard annual paid leave (18 days/year)",
            "is_allow_plan": True,
            "is_active": True,
            "owner_id": admin_id,
        },
        {
            "id": det_uuid("leavetype:sick"),
            "code": "sick",
            "name": "Sick Leave",
            "entitlement": 10,
            "description": "Paid medical/sick leave (not eligible for AI leave planning)",
            "is_allow_plan": False,
            "is_active": True,
            "owner_id": admin_id,
        },
        {
            "id": det_uuid("leavetype:special"),
            "code": "special",
            "name": "Special Leave",
            "entitlement": 7,
            "description": "Marriage, bereavement, and family events (Cambodia Labor Law)",
            "is_allow_plan": False,
            "is_active": True,
            "owner_id": admin_id,
        },
        {
            "id": det_uuid("leavetype:unpaid"),
            "code": "unpaid",
            "name": "Unpaid Leave",
            "entitlement": 15,
            "description": "Approved unpaid personal leave",
            "is_allow_plan": False,
            "is_active": True,
            "owner_id": admin_id,
        },
    ]
    lt_by_code = {r["code"]: r for r in leave_types_rows}

    # 3. Public Holidays (Cambodia 2022–2026)
    raw_holidays = build_cambodia_holidays()
    public_holidays_rows = [
        {
            "id": det_uuid(f"holiday:{d}:{name}"),
            "date": d,
            "name": name,
            "description": desc,
            "owner_id": admin_id,
        }
        for d, name, desc in raw_holidays
    ]

    # 4. Scoring Policies (matching backend Policy model)
    policies_rows = [
        {
            "id": det_uuid("policy:weekday_mon_fri"),
            "code": "weekday",
            "name": "Long-Weekend Edge Preference",
            "operation": "in",
            "value": "[0,4]",
            "score": 1.0,
            "description": "Prefer Monday or Friday adjacent to the weekend",
            "is_active": True,
            "owner_id": admin_id,
        },
        {
            "id": det_uuid("policy:bridge_holiday"),
            "code": "bridge_holiday",
            "name": "Bridge Holiday Bonus",
            "operation": "==",
            "value": "True",
            "score": 2.0,
            "description": "Boost single working days sandwiched between off-days",
            "is_active": True,
            "owner_id": admin_id,
        },
        {
            "id": det_uuid("policy:team_workload_high"),
            "code": "team_workload",
            "name": "High Team Workload Penalty",
            "operation": ">",
            "value": "35%",
            "score": -2.0,
            "description": "Penalize days where over 35% of the team is already on leave",
            "is_active": True,
            "owner_id": admin_id,
        },
    ]

    # Build calendar lookup
    cal_df = build_calendar_lookup(raw_holidays)
    cal_by_date = cal_df.set_index("date_only").to_dict(orient="index")

    # 5. Simulate 2022–2026 Leave Plans & Leave Requests chronologically
    # Track concurrent approved leave counts per (team_id, date) so workload is genuine!
    approved_team_day_count: dict[tuple[str, date], int] = {}
    leave_requests_rows: list[dict] = []
    leave_plan_requests_rows: list[dict] = []
    leave_plan_details_rows: list[dict] = []
    leave_balances_rows: list[dict] = []

    # Empirical monthly weights (Cambodia festival peaks: Apr Khmer New Year,
    # Sep/Oct Pchum Ben, Nov Water Festival, Dec Q4 balance rush)
    monthly_weights = {
        1: 0.75, 2: 0.65, 3: 0.80, 4: 1.85, 5: 1.10, 6: 0.85,
        7: 0.80, 8: 0.85, 9: 1.15, 10: 1.55, 11: 1.50, 12: 1.65,
    }

    # Pre-build per-year working-day sampling tables
    year_workdays: dict[int, list[date]] = {}
    year_day_probs: dict[int, np.ndarray] = {}
    for y in YEARS:
        sub = cal_df[(cal_df["year"] == y) & (~cal_df["is_off_day"])].copy()
        w = np.array([monthly_weights[m] for m in sub["month"]], dtype=float)
        # Monday/Friday preference (empirical HR prior: ~1.5x Fri, ~1.3x Mon)
        w *= np.where(sub["weekday"] == 4, 1.55, np.where(sub["weekday"] == 0, 1.30, 1.0))
        # Bridge holiday strong demand spike (~3.2x)
        w *= np.where(sub["is_bridge_day"], 3.20, 1.0)
        # Adjacent to major public holiday (~1.9x)
        w *= np.where(sub["is_near_holiday"], 1.90, 1.0)
        w /= w.sum()
        year_workdays[y] = sub["date_only"].tolist()
        year_day_probs[y] = w

    req_seq = 0
    plan_seq = 0

    for y in YEARS:
        workdays = year_workdays[y]
        probs = year_day_probs[y]
        workday_set = set(workdays)

        # Initialize employee annual/sick/special/unpaid balances for year y
        emp_taken: dict[tuple[str, str], float] = {}
        emp_entitlement: dict[tuple[str, str], float] = {}

        eligible_employees: list[tuple[str, dict, str]] = []  # (team_id, user, mgr_id)
        for team_row in teams_rows:
            tid = team_row["id"]
            mgr_id = team_row["team_owner_id"]
            for u in team_members_map[tid]:
                hire_y = int(u["hire_date"][:4])
                if hire_y > y:
                    continue  # Not yet hired in year y
                eligible_employees.append((tid, u, mgr_id))
                # Cambodia Labor Law adds +1 annual leave day per 3 years of tenure
                tenure_in_y = max(0, y - hire_y)
                extra_annual = min(6, tenure_in_y // 3)
                for lt in leave_types_rows:
                    ent = float(lt["entitlement"] + (extra_annual if lt["code"] == "annual" else 0))
                    emp_entitlement[(u["id"], lt["code"])] = ent
                    emp_taken[(u["id"], lt["code"])] = 0.0

        # Shuffle employee order per year so approvals naturally create team overlap
        order = rng.permutation(len(eligible_employees))

        # --- A. Annual Leave Plan Requests (multi-date proactive plans) ---
        for idx in order:
            tid, u, mgr_id = eligible_employees[idx]
            if u["id"] == mgr_id:
                continue  # Managers plan less frequently via team_owner self-approval
            # ~60% of employees submit 1-2 multi-date annual leave plans per year
            if rng.random() > 0.62:
                continue

            spec = team_meta[tid]
            n_plans = 1 if rng.random() < 0.72 else 2
            for _ in range(n_plans):
                rem = emp_entitlement[(u["id"], "annual")] - emp_taken[(u["id"], "annual")]
                if rem < 2:
                    break
                n_days = int(min(rem, rng.integers(2, 7)))
                chosen_idx = rng.choice(len(workdays), size=n_days, replace=False, p=probs)
                chosen_dates = sorted([workdays[i] for i in chosen_idx])

                # Compute average concurrent workload on chosen dates
                avg_ratio = float(
                    np.mean([approved_team_day_count.get((tid, d), 0) / spec.size for d in chosen_dates])
                )
                max_ratio = float(
                    np.max([approved_team_day_count.get((tid, d), 0) / spec.size for d in chosen_dates])
                )
                peak_overlap = float(np.mean([1.0 if d.month in spec.peak_months else 0.0 for d in chosen_dates]))

                # Submission lead time (plans submitted 14–60 days before first date)
                lead_days = int(rng.integers(14, 65))
                first_dt = chosen_dates[0]
                req_dt = datetime.combine(first_dt - timedelta(days=lead_days), datetime.min.time()) + timedelta(
                    hours=int(rng.integers(8, 18)), minutes=int(rng.integers(0, 60))
                )

                # Status distribution: 6% draft, 4% pending (in 2026 only), rest approved/rejected
                r_stat = rng.random()
                if r_stat < 0.06:
                    status = "draft"
                    sub_dt, app_dt, approver = None, None, None
                elif y == 2026 and r_stat < 0.12:
                    status = "pending"
                    sub_dt = req_dt + timedelta(hours=int(rng.integers(1, 24)))
                    app_dt, approver = None, mgr_id
                else:
                    sub_dt = req_dt + timedelta(hours=int(rng.integers(1, 24)))
                    approver = mgr_id
                    app_dt = sub_dt + timedelta(hours=int(rng.integers(4, 72)))
                    # Approval logit based on workload, peak season, lead time, noise
                    logit = (
                        2.6
                        - 6.2 * max_ratio * spec.coverage_strictness
                        - 2.2 * avg_ratio
                        - 0.9 * peak_overlap
                        + 0.015 * min(lead_days, 45)
                        + float(rng.normal(0, 0.75))
                    )
                    status = "approved" if rng.random() < sigmoid(logit) else "rejected"

                plan_seq += 1
                plan_id = det_uuid(f"plan:{y}:{plan_seq}")
                desc = str(rng.choice(LEAVE_DESCRIPTIONS["annual"]))
                leave_plan_requests_rows.append(
                    {
                        "id": plan_id,
                        "owner_id": u["id"],
                        "team_id": tid,
                        "year": str(y),
                        "leave_type_id": lt_by_code["annual"]["id"],
                        "amount": float(len(chosen_dates)),
                        "description": desc,
                        "status": status,
                        "requested_at": req_dt.isoformat(sep=" "),
                        "submitted_at": sub_dt.isoformat(sep=" ") if sub_dt else None,
                        "approver_id": approver,
                        "approval_at": app_dt.isoformat(sep=" ") if app_dt else None,
                    }
                )
                for d_i, d in enumerate(chosen_dates):
                    leave_plan_details_rows.append(
                        {
                            "id": det_uuid(f"plan_detail:{plan_id}:{d_i}"),
                            "leave_plan_id": plan_id,
                            "leave_date": d.isoformat(),
                        }
                    )
                    if status == "approved":
                        approved_team_day_count[(tid, d)] = approved_team_day_count.get((tid, d), 0) + 1
                if status == "approved":
                    emp_taken[(u["id"], "annual")] += float(len(chosen_dates))

        # --- B. Single-Range Leave Requests (Annual, Sick, Special, Unpaid) ---
        # Generate ~8-11 requests per employee/year across leave types -> ~5,000+ rows total
        all_req_events: list[tuple[date, str, dict, str]] = []
        for tid, u, mgr_id in eligible_employees:
            # Approver for manager is admin; for staff is manager
            approver_target = admin_id if u["id"] == mgr_id else mgr_id
            n_reqs = int(rng.integers(6, 12))
            chosen_starts = rng.choice(len(workdays), size=n_reqs, replace=False, p=probs)
            for s_idx in chosen_starts:
                all_req_events.append((workdays[s_idx], tid, u, approver_target))

        # Process in chronological order so team_workload reflects realistic booking order!
        all_req_events.sort(key=lambda x: x[0])

        for start_d, tid, u, approver_target in all_req_events:
            spec = team_meta[tid]
            cal_info = cal_by_date[start_d]

            # Leave type choice depends slightly on context (bridge/holiday -> annual)
            if cal_info["is_bridge_day"] or cal_info["is_near_holiday"]:
                lt_code = str(rng.choice(["annual", "sick", "special", "unpaid"], p=[0.84, 0.10, 0.04, 0.02]))
            else:
                lt_code = str(rng.choice(["annual", "sick", "special", "unpaid"], p=[0.63, 0.25, 0.07, 0.05]))

            rem_bal = emp_entitlement[(u["id"], lt_code)] - emp_taken[(u["id"], lt_code)]
            if rem_bal < 1:
                continue

            # Duration distribution (empirical HR prior: mostly 1-3 days, occasionally 4-5)
            if lt_code == "sick":
                dur = int(rng.choice([1, 2, 3, 4], p=[0.55, 0.28, 0.12, 0.05]))
            elif lt_code == "special":
                dur = int(rng.choice([1, 2, 3], p=[0.40, 0.35, 0.25]))
            else:
                dur = int(rng.choice([1, 2, 3, 4, 5], p=[0.36, 0.28, 0.19, 0.10, 0.07]))
            dur = int(min(dur, rem_bal))

            # Build span of working days starting from start_d
            span_dates = [start_d]
            cur = start_d
            while len(span_dates) < dur:
                cur = cur + timedelta(days=1)
                if cur.year != y:
                    break
                if cur in workday_set:
                    span_dates.append(cur)
            end_d = span_dates[-1]
            amount = float(len(span_dates))

            # Lead time varies strongly by leave type & employee habits
            if lt_code == "sick":
                lead_days = int(rng.choice([0, 0, 1, 2], p=[0.60, 0.20, 0.15, 0.05]))
            elif lt_code == "special":
                lead_days = int(rng.integers(2, 15))
            else:
                # Annual/unpaid: mix of last-minute (0-3d) and well-planned (7-45d)
                if rng.random() < 0.28:
                    lead_days = int(rng.integers(0, 4))
                else:
                    lead_days = int(rng.integers(5, 42))

            req_dt = datetime.combine(start_d - timedelta(days=lead_days), datetime.min.time()) + timedelta(
                hours=int(rng.integers(8, 19)), minutes=int(rng.integers(0, 60))
            )

            # Calculate real-time concurrent team absence ratio at submission time
            max_concurrent = max(approved_team_day_count.get((tid, d), 0) for d in span_dates)
            avg_concurrent = float(np.mean([approved_team_day_count.get((tid, d), 0) for d in span_dates]))
            max_ratio = max_concurrent / spec.size
            avg_ratio = avg_concurrent / spec.size
            is_peak = 1.0 if start_d.month in spec.peak_months else 0.0
            has_bridge = 1.0 if any(cal_by_date[d]["is_bridge_day"] for d in span_dates) else 0.0
            bal_ratio = rem_bal / max(1.0, emp_entitlement[(u["id"], lt_code)])

            r_stat = rng.random()
            if r_stat < 0.04:
                status = "draft"
                sub_dt, app_dt, approver = None, None, None
            elif y == 2026 and r_stat < 0.09:
                status = "pending"
                sub_dt = req_dt + timedelta(hours=int(rng.integers(0, 12)))
                app_dt, approver = None, approver_target
            else:
                sub_dt = req_dt + timedelta(hours=int(rng.integers(0, 12)))
                approver = approver_target
                app_dt = sub_dt + timedelta(hours=int(rng.integers(1, 96)))

                # Non-deterministic approval probability (genuine HR approval dynamics + noise)
                if lt_code == "sick":
                    # Sick leave almost always approved unless extreme anomaly
                    logit = 3.2 - 1.2 * max_ratio + float(rng.normal(0, 0.85))
                elif lt_code == "special":
                    logit = 2.6 - 2.0 * max_ratio - 0.4 * is_peak + float(rng.normal(0, 0.80))
                else:
                    # Annual / Unpaid: strong interaction of team workload, strictness,
                    # peak month, advance notice, duration, and balance ratio
                    short_notice_penalty = 1.65 if lead_days <= 2 else (0.75 if lead_days <= 5 else 0.0)
                    long_duration_penalty = 0.35 * max(0.0, amount - 2.0)
                    unpaid_penalty = 0.85 if lt_code == "unpaid" else 0.0
                    # Non-linear threshold jump when concurrent team absence > 30%
                    overload_jump = 2.4 if max_ratio >= 0.30 else 0.0
                    logit = (
                        2.75
                        - 7.5 * max_ratio * spec.coverage_strictness
                        - 2.0 * avg_ratio
                        - overload_jump * spec.coverage_strictness
                        - 1.05 * is_peak
                        - short_notice_penalty
                        - long_duration_penalty
                        - unpaid_penalty
                        + 0.40 * min(u["tenure_years"], 5.0) / 5.0
                        + 0.35 * bal_ratio
                        + 0.20 * has_bridge
                        + float(rng.normal(0, 0.90))
                    )
                status = "approved" if rng.random() < sigmoid(logit) else "rejected"

            req_seq += 1
            req_id = det_uuid(f"req:{y}:{req_seq}")
            desc = (
                None
                if rng.random() < 0.22
                else str(rng.choice(LEAVE_DESCRIPTIONS[lt_code]))
            )
            leave_requests_rows.append(
                {
                    "id": req_id,
                    "owner_id": u["id"],
                    "team_id": tid,
                    "year": str(y),
                    "leave_type_id": lt_by_code[lt_code]["id"],
                    "start_date": start_d.isoformat(),
                    "end_date": end_d.isoformat(),
                    "amount": amount,
                    "description": desc,
                    "status": status,
                    "requested_at": req_dt.isoformat(sep=" "),
                    "submitted_at": sub_dt.isoformat(sep=" ") if sub_dt else None,
                    "approver_id": approver,
                    "approval_at": app_dt.isoformat(sep=" ") if app_dt else None,
                }
            )

            if status == "approved":
                emp_taken[(u["id"], lt_code)] += amount
                for d in span_dates:
                    approved_team_day_count[(tid, d)] = approved_team_day_count.get((tid, d), 0) + 1

        # Record end-of-year leave balances for year y
        for tid, u, _ in eligible_employees:
            for lt in leave_types_rows:
                code = lt["code"]
                leave_balances_rows.append(
                    {
                        "id": det_uuid(f"bal:{y}:{u['id']}:{code}"),
                        "year": str(y),
                        "balance": emp_entitlement[(u["id"], code)],
                        "taken_balance": emp_taken[(u["id"], code)],
                        "leave_type_id": lt["id"],
                        "owner_id": u["id"],
                    }
                )

    # -----------------------------------------------------------------------
    # 6. Inject Authentic Raw Data-Quality Issues (Logged for Step 5 Audit)
    # -----------------------------------------------------------------------
    defect_log: dict[str, int] = {}

    lr_df = pd.DataFrame(leave_requests_rows)
    lpr_df = pd.DataFrame(leave_plan_requests_rows)
    lpd_df = pd.DataFrame(leave_plan_details_rows)
    bal_df = pd.DataFrame(leave_balances_rows)
    hol_df = pd.DataFrame(public_holidays_rows)

    # Defect 1: Inconsistent status casing / trailing spaces (~2.5% of leave_requests)
    n_casing = int(len(lr_df) * 0.025)
    casing_idx = rng.choice(lr_df.index, size=n_casing, replace=False)
    for idx in casing_idx:
        st = lr_df.at[idx, "status"]
        lr_df.at[idx, "status"] = str(rng.choice([st.upper(), st.capitalize() + " ", f" {st}"]))
    defect_log["leave_requests_inconsistent_status_casing"] = n_casing

    # Defect 2: Missing submitted_at on legacy approved/rejected records (~1.5%)
    decided_idx = lr_df[lr_df["status"].str.strip().str.lower().isin(["approved", "rejected"])].index
    n_miss_sub = int(len(decided_idx) * 0.015)
    miss_sub_idx = rng.choice(decided_idx, size=n_miss_sub, replace=False)
    lr_df.loc[miss_sub_idx, "submitted_at"] = None
    defect_log["leave_requests_missing_submitted_at_on_decided"] = n_miss_sub

    # Defect 3: Inverted date range (end_date < start_date) (~0.5%)
    n_inv = max(10, int(len(lr_df) * 0.005))
    inv_idx = rng.choice(lr_df.index, size=n_inv, replace=False)
    for idx in inv_idx:
        s = date.fromisoformat(lr_df.at[idx, "start_date"])
        lr_df.at[idx, "end_date"] = (s - timedelta(days=int(rng.integers(1, 5)))).isoformat()
    defect_log["leave_requests_inverted_date_range"] = n_inv

    # Defect 4: Invalid/corrupt amount (negative or extreme outlier mismatching dates) (~0.8%)
    n_bad_amt = max(15, int(len(lr_df) * 0.008))
    bad_amt_idx = rng.choice(lr_df.index.difference(inv_idx), size=n_bad_amt, replace=False)
    for i, idx in enumerate(bad_amt_idx):
        lr_df.at[idx, "amount"] = float(-int(rng.integers(1, 4))) if i % 2 == 0 else float(rng.integers(35, 60))
    defect_log["leave_requests_corrupt_amount_outliers"] = n_bad_amt

    # Defect 5: Weekend-only / public-holiday-only requests (~0.7%)
    off_dates = cal_df[cal_df["is_off_day"]]["date_only"].tolist()
    n_off_req = max(15, int(len(lr_df) * 0.007))
    off_rows = []
    for k in range(n_off_req):
        template = lr_df.iloc[int(rng.integers(0, len(lr_df)))].to_dict()
        d = off_dates[int(rng.integers(0, len(off_dates)))]
        template["id"] = det_uuid(f"defect:offday:{k}")
        template["start_date"] = d.isoformat()
        template["end_date"] = d.isoformat()
        template["year"] = str(d.year)
        template["amount"] = 1.0
        off_rows.append(template)
    lr_df = pd.concat([lr_df, pd.DataFrame(off_rows)], ignore_index=True)
    defect_log["leave_requests_on_weekend_or_holiday_only"] = n_off_req

    # Defect 6: Exact duplicate rows in leave_requests (~1%) and duplicate leave_dates in leave_plan_details (~1.5%)
    n_dup_lr = max(20, int(len(lr_df) * 0.01))
    dup_lr = lr_df.sample(n=n_dup_lr, random_state=SEED)
    lr_df = pd.concat([lr_df, dup_lr], ignore_index=True)
    defect_log["leave_requests_exact_duplicates"] = n_dup_lr

    n_dup_lpd = max(30, int(len(lpd_df) * 0.015))
    dup_lpd = lpd_df.sample(n=n_dup_lpd, random_state=SEED).copy()
    dup_lpd["id"] = [det_uuid(f"defect:dup_lpd:{i}") for i in range(n_dup_lpd)]
    lpd_df = pd.concat([lpd_df, dup_lpd], ignore_index=True)
    defect_log["leave_plan_details_duplicate_plan_dates"] = n_dup_lpd

    # Defect 7: Negative or over-taken balances (~1% of leave_balances)
    n_bad_bal = max(10, int(len(bal_df) * 0.01))
    bad_bal_idx = rng.choice(bal_df.index, size=n_bad_bal, replace=False)
    for i, idx in enumerate(bad_bal_idx):
        if i % 2 == 0:
            bal_df.at[idx, "taken_balance"] = -2.0
        else:
            bal_df.at[idx, "taken_balance"] = float(bal_df.at[idx, "balance"]) + 5.0
    defect_log["leave_balances_invalid_taken_balance"] = n_bad_bal

    # Defect 8: 2 duplicate public holiday rows with extra whitespace
    dup_hol = hol_df.iloc[[0, 10]].copy()
    dup_hol["id"] = [det_uuid("defect:dup_hol:0"), det_uuid("defect:dup_hol:1")]
    dup_hol["name"] = dup_hol["name"].apply(lambda s: f" {s}  ")
    hol_df = pd.concat([hol_df, dup_hol], ignore_index=True)
    defect_log["public_holidays_duplicate_dates"] = 2

    # -----------------------------------------------------------------------
    # 7. Save All Raw CSV Tables + Generation Metadata
    # -----------------------------------------------------------------------
    outputs = {
        "teams.csv": pd.DataFrame(teams_rows),
        "users.csv": pd.DataFrame(users_rows),
        "leave_types.csv": pd.DataFrame(leave_types_rows),
        "public_holidays.csv": hol_df,
        "policies.csv": pd.DataFrame(policies_rows),
        "leave_balances.csv": bal_df,
        "leave_requests.csv": lr_df,
        "leave_plan_requests.csv": lpr_df,
        "leave_plan_details.csv": lpd_df,
    }

    summary_counts: dict[str, int] = {}
    for fname, df in outputs.items():
        df.to_csv(RAW_DIR / fname, index=False)
        summary_counts[fname] = len(df)

    metadata = {
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "seed": SEED,
        "years": YEARS,
        "holiday_calendar": "Official Cambodia Public Holidays (2022–2026)",
        "table_row_counts": summary_counts,
        "injected_raw_defects_for_step5_cleaning": defect_log,
    }
    (RAW_DIR / "_generation_metadata.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    return summary_counts


if __name__ == "__main__":
    counts = generate_all()
    print("Generated raw HR datasets in:", RAW_DIR)
    for k, v in counts.items():
        print(f"  {k:<28} {v:>6,} rows")
