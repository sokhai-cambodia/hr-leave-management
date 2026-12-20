# HR Leave Management — Data Dictionary (Steps 3–5)

**Project:** HR Smart Leave Management & AI Leave Plan Recommendation  
**Period Covered:** January 1, 2022 – December 31, 2026 (5 full years)  
**Holiday Calendar:** Official Cambodia Public Holidays (2022–2026), including fixed national/royal holidays and lunar-adjusted festivals (Khmer New Year, Visak Bochea, Royal Ploughing, Pchum Ben, Water Festival)  
**Generator Script:** [generate_dataset.py](file:///D:/MIT%20Class/Development/hr-leave-management/ml/src/generate_dataset.py) (`SEED = 42`)

---

## 1. Data Collection Methodology (Hybrid Privacy-Safe Strategy)

Because real employee leave histories contain sensitive PII/HR records, this dataset uses a transparent **3-layer hybrid design**:

1. **Real Public Calendar Layer**: Official Cambodia Public Holidays (2022–2026) — producing authentic working calendars, multi-day cultural festivals, and bridge-day patterns.
2. **Empirical HR Behavioral Priors**: Calibrated against published HR absence/leave benchmarks (monthly festival seasonality, Monday/Friday long-weekend bias, Q4 unused-balance rush, leave-type duration shapes, and tenure-based entitlements under Cambodia Labor Law: 18 base annual days + 1 day per 3 years of service).
3. **Production App Schema Layer**: Matches the exact PostgreSQL tables in `backend/app/leave_models/` (`user`, `team`, `leave_type`, `public_holiday`, `policy`, `leave_balance`, `leave_request`, `leave_plan_request`, `leave_plan_detail`), plus realistic raw data defects (~2–4% of rows) cleaned and audited in Step 5.

---

## 2. Raw Tables (`ml/data/raw/`)

### 2.1 `teams.csv` (8 rows)
| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Unique team identifier |
| `name` | string | Department/team name (Engineering, Product & Design, Data & Analytics, Sales & Growth, Customer Operations, Finance & Accounting, Human Resources, IT Infrastructure) |
| `description` | string | Team scope summary |
| `team_owner_id` | UUID (FK → `users.id`) | Line manager responsible for leave approvals |
| `owner_id` | UUID (FK → `users.id`) | Admin who created the team record |
| `is_active` | bool | Active flag |
| `peak_months` | string | Comma-separated peak business months for the team (HR domain attribute) |
| `coverage_strictness` | float | Operational coverage strictness index (0–1; higher = stricter concurrent absence tolerance) |

### 2.2 `users.csv` (121 rows: 120 employees + 1 HR admin)
| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Unique user identifier |
| `email` | string | Unique employee email |
| `username` | string | Unique login handle |
| `full_name` | string | Employee full name |
| `phone_number` | string | Cambodia E.164 phone (`+855...`) |
| `is_active` | bool | Active employment flag |
| `is_superuser` | bool | HR system admin flag |
| `team_id` | UUID / null (FK → `teams.id`) | Assigned team (`null` for system admin) |
| `role_level` | string | `Admin`, `Manager`, `Senior`, `Mid`, `Junior` |
| `hire_date` | date (`YYYY-MM-DD`) | Employment start date |
| `tenure_years` | float | Years of tenure as of end of 2026 |

### 2.3 `leave_types.csv` (4 rows)
| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Leave type identifier |
| `code` | string | `annual`, `sick`, `special`, `unpaid` |
| `name` | string | Display name |
| `entitlement` | int | Base yearly entitlement in days (`18`, `10`, `7`, `15`) |
| `description` | string | Policy notes |
| `is_allow_plan` | bool | Whether eligible for AI leave planning (`True` for Annual Leave) |
| `is_active` | bool | Active flag |
| `owner_id` | UUID (FK → `users.id`) | Creator admin ID |

### 2.4 `public_holidays.csv` (108 raw rows → 106 unique dates after cleaning)
| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Holiday record identifier |
| `date` | date (`YYYY-MM-DD`) | Official Cambodia holiday date |
| `name` | string | Holiday name (contains 2 whitespace-padded duplicates in raw file) |
| `description` | string | Category / festival details |
| `owner_id` | UUID (FK → `users.id`) | Creator admin ID |

### 2.5 `policies.csv` (3 rows)
| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Policy identifier |
| `code` | string | Rule target (`weekday`, `bridge_holiday`, `team_workload`) |
| `name` | string | Rule name |
| `operation` | string | Comparison operator (`in`, `==`, `>`) |
| `value` | string | Rule threshold (`[0,4]`, `True`, `35%`) |
| `score` | float | Score delta (`+1.0`, `+2.0`, `-2.0`) |
| `description` | string | Rule rationale |
| `is_active` | bool | Active flag |
| `owner_id` | UUID (FK → `users.id`) | Creator admin ID |

### 2.6 `leave_balances.csv` (2,208 rows)
| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Balance record ID |
| `year` | string (`YYYY`) | Calendar year (2022–2026) |
| `balance` | float | Total entitled days (includes Cambodia tenure bonus for annual leave) |
| `taken_balance` | float | Days used during the year (raw file includes ~1% corrupted negative/overflow rows reconciled in Step 5) |
| `leave_type_id` | UUID (FK → `leave_types.id`) | Leave category |
| `owner_id` | UUID (FK → `users.id`) | Employee ID |

### 2.7 `leave_requests.csv` (4,710 raw rows)
| Column | Type | Description |
|---|---|---|
| `id` | UUID (PK) | Request identifier |
| `owner_id` | UUID (FK → `users.id`) | Requesting employee |
| `team_id` | UUID (FK → `teams.id`) | Employee's team |
| `year` | string (`YYYY`) | Calendar year |
| `leave_type_id` | UUID (FK → `leave_types.id`) | Leave type |
| `start_date` | date (`YYYY-MM-DD`) | Requested start date |
| `end_date` | date (`YYYY-MM-DD`) | Requested end date |
| `amount` | float | Number of working days requested |
| `description` | string / null | Optional reason (~22% missing, expected) |
| `status` | string | `draft`, `pending`, `approved`, `rejected` (raw contains casing/whitespace noise) |
| `requested_at` | datetime | Draft creation timestamp |
| `submitted_at` | datetime / null | Submission timestamp (`null` for drafts + ~1.5% legacy missing) |
| `approver_id` | UUID / null (FK → `users.id`) | Line approver |
| `approval_at` | datetime / null | Approval/rejection timestamp |

### 2.8 `leave_plan_requests.csv` (393 rows) & `leave_plan_details.csv` (1,573 raw rows)
- **`leave_plan_requests.csv`**: Multi-date proactive annual leave plans (`id`, `owner_id`, `team_id`, `year`, `leave_type_id`, `amount`, `description`, `status`, `requested_at`, `submitted_at`, `approver_id`, `approval_at`).
- **`leave_plan_details.csv`**: Individual planned dates (`id`, `leave_plan_id`, `leave_date`), containing 30 injected duplicate `(leave_plan_id, leave_date)` pairs removed in Step 5.

---

## 3. Processed Analytical Datasets (`ml/data/processed/` — Produced in Step 5)

1. **`leave_requests_clean.csv`** *(Track B: Classification + Power BI Fact Table)* — Cleaned, deduplicated, date-validated leave requests enriched with employee profile, team metadata, holiday/bridge flags, lead time, and real-time concurrent team absence ratio at submission time.
2. **`daily_team_calendar_clean.csv`** *(Track A: Regression — Leave Plan Recommendation)* — One row per `(team_id, working_date)` across 2022–2026 (~10,000 rows) with calendar features, Cambodia holiday proximity, bridge-day indicator, observed team absence count/ratio, observed approval rate, and empirical **`suitability_score`** (continuous target for leave recommendation).
3. **Cleaned Reference Tables**: `teams_clean.csv`, `users_clean.csv`, `public_holidays_clean.csv`, `leave_balances_clean.csv`, `leave_plan_requests_clean.csv`, `leave_plan_details_clean.csv`.
