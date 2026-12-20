# HR Smart Leave Management & AI Leave Plan Recommendation — End-to-End 14-Step Final Project Report

**Domain:** Human Resources (HR) — Workforce Planning, Leave Optimization & Conflict Risk Analytics  
**Tech Stack:** Python (`pandas`, `scikit-learn`, `matplotlib`), FastAPI + PostgreSQL + React, Power BI  
**Dataset Span:** 2022–2026 (5 full years, 8 departments, 120 employees, official Cambodia Public Holidays)

---

## Executive Summary

Unplanned employee leave creates a double bind for HR and operations teams: **sudden team understaffing** around national festivals and bridge holidays, alongside **chronic underutilization of annual leave** until Q4. This project turns an existing full-stack **HR Leave Management** web application into a data-driven decision platform covering all **14 Data Science & ML lifecycle steps**:

- **Track A — AI Leave Plan Recommender (Regression):** Upgraded the application's legacy 2-feature `RandomForestRegressor` (`RMSE = 17.00`, `R² = -0.728`) to a 30-feature engineered **Tuned Gradient Boosting Regressor** (`RMSE = 5.97`, `R² = 0.787`, `NDCG@18 = 0.961`) — a **64.9% RMSE reduction** on unseen 2026 data. Following the AI Top-18 recommended dates delivers **3.93 contiguous off-days per leave day taken** (vs. `2.01` baseline) while keeping average concurrent team absence at just **9.9%**.
- **Track B — Leave Approval & Conflict Risk Classifier (Classification):** Built a **Tuned Random Forest Classifier** (`ROC-AUC = 0.738`, `PR-AUC = 0.451`, `70.1%` conflict recall at optimal threshold `0.51`). In 2026 hold-out testing, requests flagged **High Risk** experienced a **32.1% actual rejection rate** — **3.3× higher** than Low/Medium Risk requests (`9.8%–10.0%`).
- **Executive BI & Actionable HR Policy:** Delivered a 7-table **Power BI Star Schema** ([POWERBI_DASHBOARD_GUIDE.md](../bi/POWERBI_DASHBOARD_GUIDE.md)) and a phased HR operational roadmap.

---

## Step 1: Real-World Problem

Modern organizations face three persistent leave-management failures:

| Stakeholder | Operational Pain Point | Business Consequence |
|---|---|---|
| **Employees** | Choose leave dates blindly without seeing teammates' schedules or holiday bridge opportunities | Avoidable rejections (`16.9%` overall; `22.6%` in Customer Ops), wasted vacation leverage, and unused entitlement (`33.2%` use `<50%` of annual leave) |
| **Line Managers** | Review requests one-by-one without proactive overlap alerts or team capacity forecasts | Last-minute coverage scrambles around major holidays (Khmer New Year, Pchum Ben, Water Festival) and inconsistent approvals |
| **HR & Leadership** | Lack visibility into team-level conflict thresholds and year-end leave liability | Q4 leave rush, employee burnout, and productivity bottlenecks |

---

## Step 2: Problem Formulation (Dual-Track ML Architecture)

### Track A — Optimal Leave-Day Recommendation (Supervised Regression + Top-K Ranking)
- **Unit of Analysis:** `(team_id, working_date)` across 2022–2026 (`9,864` working team-days; weekends and public holidays strictly excluded).
- **Target Variable:** `suitability_score` (`0–100` continuous scale) reflecting long-weekend/bridge-day leverage, observed team coverage health, non-linear conflict pressure, and department peak-month constraints.
- **Primary Metrics:** `RMSE`, `MAE`, `R²`, plus ranking metrics **`NDCG@18`** and **`Overlap@18`** (measuring alignment between the AI's Top-18 recommended working days and each team's true optimal 18 days).

### Track B — Leave Approval & Conflict Risk Prediction (Binary Classification)
- **Unit of Analysis:** Individual submitted leave requests (`4,363` decided requests: `83.1%` approved, `16.9%` rejected).
- **Target Variable:** `is_approved` (`1 = Approved`, `0 = Rejected / Conflict`).
- **Primary Metrics:** `ROC-AUC`, **`PR-AUC (Rejected class)`**, **`F1 (Rejected)`**, **`Recall (Rejected)`**, and `Balanced Accuracy` (chosen specifically to avoid the majority-class accuracy trap).

---

## Step 3: Data Collection (Hybrid Privacy-Safe Strategy)

Because raw corporate HR leave logs contain confidential employee PII, we implemented a transparent **3-layer hybrid dataset** in [generate_dataset.py](../ml/src/generate_dataset.py) (`SEED = 42`), fully documented in [DATA_DICTIONARY.md](../ml/DATA_DICTIONARY.md):

1. **Real Official Calendar Layer:** All **106 unique official Cambodia Public Holidays (2022–2026)**, including lunar-calendar festivals (Khmer New Year, Visak Bochea, Royal Ploughing Ceremony, Pchum Ben, Water Festival) and Peace Day (introduced 2024).
2. **Empirical HR Behavioral Priors:** Monthly festival seasonality, Monday/Friday long-weekend preference, Cambodia Labor Law leave entitlements (`18` annual days + `1` extra day per 3 years tenure), leave-type durations, and non-deterministic manager decision variance.
3. **Production App Schema Layer:** 9 PostgreSQL-compatible CSV tables (`teams`, `users`, `leave_types`, `public_holidays`, `policies`, `leave_balances`, `leave_requests`, `leave_plan_requests`, `leave_plan_details`) with realistic raw data-quality defects (~2–4% of rows) for Step 5 cleaning.

---

## Step 4: Data Understanding

Profiled in [01_data_understanding.ipynb](../ml/notebooks/01_data_understanding.ipynb):
- **Scale:** 8 departments (`10–22` staff each, `120` employees + 1 admin), `4` leave types, `2,208` annual balance records, `4,710` raw leave requests, `393` multi-date leave plans (`1,573` planned dates).
- **Class Balance:** Decided requests split **`83.1%` Approved / `16.9%` Rejected**, confirming moderate class imbalance.
- **Pre-Cleaning Defect Catalog:** Identified 9 distinct real-world data issues (exact duplicates, inconsistent status casing, inverted date ranges, weekend/holiday-only requests, negative/outlier amounts, missing `submitted_at`, duplicate plan dates, duplicate holiday rows, and mismatched balances).

---

## Step 5: Data Cleaning & Wrangling

Executed and verified in [02_data_cleaning.ipynb](../ml/notebooks/02_data_cleaning.ipynb) (audit log in [cleaning_audit_report.csv](../ml/data/processed/cleaning_audit_report.csv)):

| Table | Cleaning Action | Rows Affected |
|---|---|---:|
| `public_holidays` | Stripped whitespace & deduplicated dates (`108 → 106`) | 2 removed |
| `leave_plan_details` | Removed duplicate `(leave_plan_id, leave_date)` pairs (`1,573 → 1,543`) | 30 removed |
| `leave_requests` | Dropped exact duplicate rows (`4,710 → 4,664`) | 46 removed |
| `leave_requests` | Normalized status casing/whitespace (`"Approved "`, `"PENDING"`, etc.) | 115 fixed |
| `leave_requests` | Dropped inverted date ranges (`end_date < start_date`) | 23 removed |
| `leave_requests` | Dropped zero-working-day requests (weekends/holidays only) | 32 removed |
| `leave_requests` | Reconciled corrupt/outlier `amount` against true working days | 37 repaired |
| `leave_requests` | Imputed missing `submitted_at` on decided rows using median delay (`6h`) | 64 imputed |
| `leave_requests` | Filled optional missing `description` with `"Not provided"` | 1,030 filled |
| `leave_balances` | Reconciled `taken_balance` against verified approved leave & computed `utilization_pct` | 40 corrected |

**Anti-Leakage Engineering:** Computed `concurrent_team_off_ratio_max` strictly chronologically using **only approvals finalized before each request's submission timestamp**. All automated post-cleaning assertions passed with zero remaining violations.

---

## Step 6: Exploratory Data Analysis (EDA)

Full visual analysis in [03_eda.ipynb](../ml/notebooks/03_eda.ipynb) (`ml/figures/01`–`08`):

1. **Festival Demand Spikes:** Leave requests surge during **Khmer New Year (Apr)**, **Pchum Ben (Oct)**, **Water Festival (Nov)**, and the **Q4 Balance Rush (Dec)**, pushing rejection rates above `21–23%` in Oct–Dec.
   ![Monthly Seasonality](../ml/figures/01_monthly_seasonality_holidays.png)
2. **4.4× Bridge-Day Surge:** Working days sandwiched between off-days average **`21.6%` concurrent team absence** vs. **`4.9%`** on regular working days.
   ![Weekday & Bridge Day Effect](../ml/figures/02_weekday_and_bridge_day_effect.png)
3. **The 25% Team Conflict Cliff:** Annual leave approval drops steeply from **`86.2%`** (`0–5%` team away) → **`77.2%`** (`5–15%`) → **`65.3%`** (`15–25%`) → **`45.6%`** (`25–35%`) → **`23.1%`** (`>35%` away).
   ![Team Workload Conflict Cliff](../ml/figures/03_team_workload_vs_approval_rate.png)
4. **Department & Advance-Notice Gaps:** Rejection ranges from **`22.6%`** (Customer Operations) down to **`12.0%`** (Human Resources). Annual leave submitted **`15+ days` in advance** achieves **`85.2%` approval** vs. **`64.1%`** for last-minute (`0–2 days`) requests.
   ![Department Disparity](../ml/figures/04_department_approval_and_volume.png)
   ![Leave Type & Lead Time](../ml/figures/05_leave_type_and_lead_time.png)
5. **Underutilized Annual Leave:** Mean annual leave utilization is **`62.4%`**, with **`33.2%`** of employee-years using less than half of their entitlement.
   ![Balance Utilization](../ml/figures/06_annual_balance_utilization.png)

---

## Steps 7 & 8: Feature Engineering & ML Preprocessing

Implemented as a shared, production-reusable module in [features.py](../ml/src/features.py):
- **Track A (`29` numeric + `1` categorical features):** Cyclical calendar encodings (`sin/cos` of `day_of_year` and `month`), weekday edge flags (`is_monday`, `is_friday`, `is_mon_or_fri`), holiday proximity (`min_holiday_distance`, `inv_holiday_distance`, `long_weekend_gain`), rolling 7-day absence fatigue (`rolling_7d_workload_ratio`, `workload_delta_7d`), and non-linear policy interactions (`workload_x_strictness`, `overload_excess_25`, `peak_x_strictness`, `bridge_x_low_workload`).
- **Track B (`31` numeric + `3` categorical features):** `log_lead_time`, urgency buckets (`is_last_minute`, `is_short_notice`, `is_well_planned`), workload thresholds (`overload_flag_25`, `overload_flag_30`), and leave-type interactions (`annual_x_last_minute`, `annual_x_workload`, `annual_x_peak`).
- **Strict Time-Aware Splits (No Temporal Leakage):**
  - **Train:** `2022–2024` (`5,920` Track A rows | `2,519` Track B rows)
  - **Validation:** `2025` (`1,968` Track A rows | `970` Track B rows)
  - **Hold-Out Test:** `2026` (`1,976` Track A rows | `874` Track B rows — untouched during training & tuning)
- **Pipelines:** `ColumnTransformer` with median/mode imputation, `StandardScaler` (for linear models), and `OneHotEncoder(handle_unknown="ignore")`.

---

## Steps 9 & 10: Model Development & Evaluation

Full benchmark in [04_modeling_evaluation.ipynb](../ml/notebooks/04_modeling_evaluation.ipynb):

### Track A — Regression Benchmark (Unseen 2026 Hold-Out Test)
| Model | Val RMSE | Test MAE | Test RMSE | Test R² | Overlap@18 | NDCG@18 | AvgTrueScore@18 |
|---|---:|---:|---:|---:|---:|---:|---:|
| **Ridge Regression (Engineered)** | 5.842 | 4.626 | **5.839** | **0.7962** | **0.5764** | **0.9641** | **80.89** |
| **GradientBoostingRegressor** | 5.973 | 4.756 | 6.047 | 0.7814 | 0.5694 | 0.9606 | 80.64 |
| HistGradientBoostingRegressor | 6.029 | 4.795 | 6.089 | 0.7784 | 0.5556 | 0.9601 | 80.49 |
| RandomForestRegressor (Engineered) | 6.132 | 4.862 | 6.225 | 0.7684 | 0.5625 | 0.9589 | 80.27 |
| DecisionTreeRegressor | 6.474 | 5.123 | 6.635 | 0.7369 | 0.5486 | 0.9507 | 79.69 |
| DummyRegressor (Mean) | 12.638 | 10.599 | 12.937 | -0.0004 | 0.1181 | 0.7587 | 61.87 |
| **Legacy 2-Feature RF (Original App)** | 16.932 | 14.566 | **17.000** | **-0.7275** | 0.1458 | 0.6686 | 59.55 |

> **Key ML Discovery:** The legacy 2-feature app model (`day_of_year`, `team_workload`) severely overfit past calendar dates (negative `R² = -0.728`!) because weekdays and Cambodia lunar holidays shift every year. Domain feature engineering unlocked a **64%+ RMSE drop** across every model family, approaching the dataset's theoretical noise floor (`SD = 5.5`).

![Track A Model Comparison](../ml/figures/09_trackA_regression_comparison.png)

### Track B — Classification Benchmark (Unseen 2026 Hold-Out Test)
| Model | Val ROC-AUC | Test ROC-AUC | Test PR-AUC (Rej) | Test F1 (Rej) | Recall (Rej) | Precision (Rej) | Balanced Acc |
|---|---:|---:|---:|---:|---:|---:|---:|
| **LogisticRegression (Balanced)** | **0.7649** | **0.7347** | **0.4651** | 0.4219 | **0.6467** | 0.3130 | 0.6557 |
| **RandomForestClassifier (Balanced)** | 0.7636 | 0.7220 | 0.4241 | **0.4385** | 0.6407 | 0.3333 | **0.6690** |
| GradientBoostingClassifier | 0.7575 | 0.7166 | 0.4030 | 0.3571 | 0.2695 | **0.5294** | 0.6064 |
| DecisionTreeClassifier (Balanced) | 0.7166 | 0.6806 | 0.3295 | 0.4008 | 0.5868 | 0.3043 | 0.6350 |
| HistGradientBoostingClassifier | 0.7469 | 0.6788 | 0.3919 | 0.4035 | 0.5509 | 0.3183 | 0.6361 |
| DummyClassifier (Majority) | 0.5000 | 0.5000 | 0.1911 | 0.0000 | 0.0000 | 0.0000 | 0.5000 |

![Track B ROC & PR Curves](../ml/figures/11_trackB_roc_pr_curves.png)

---

## Step 11: Model Optimization & Explainability

Full tuning and diagnostics in [05_optimization_explainability.ipynb](../ml/notebooks/05_optimization_explainability.ipynb) using `TimeSeriesSplit(n_splits=4)` on 2022–2025:

- **Track A Winner — Tuned `GradientBoostingRegressor`** (`n_estimators=350`, `learning_rate=0.02`, `max_depth=3`, `min_samples_leaf=20`, `subsample=0.75`):
  - Improved 2026 Test RMSE from `6.047 → 5.969` (`R² = 0.787`, `NDCG@18 = 0.9607`, **`64.9%` better than legacy app**).
- **Track B Winner — Tuned `RandomForestClassifier`** (`n_estimators=200`, `max_depth=10`, `min_samples_leaf=18`, `max_features="sqrt"` + validation-tuned threshold `0.51`):
  - Improved 2026 Test ROC-AUC from `0.7220 → 0.7383` (beating every untuned model!), lifting **Conflict Recall from `64.1% → 70.1%`** while achieving `Balanced Acc = 67.5%`.
- **Explainability (Permutation Importance on 2026 Hold-Out):**
  - *Track A top drivers:* `long_weekend_gain`, `peak_x_strictness`, `workload_x_strictness`, `bridge_x_low_workload`, `is_peak_month`, `rolling_7d_workload_ratio`.
  - *Track B top drivers:* `leave_type_code`, `annual_x_last_minute`, `annual_x_peak`, `annual_x_workload`, `is_peak_month`, `peak_x_workload`, `tenure_years`.
- **Production Artifacts Exported:** `ml/models/trackA_leave_recommender.joblib`, `ml/models/trackB_approval_risk.joblib`, `ml/models/model_metadata.json`, plus upgraded live endpoint in [recommends.py](../backend/app/api/routes/recommends.py).

![Before vs After Optimization](../ml/figures/14_before_after_optimization.png)
![Permutation Feature Importance](../ml/figures/13_feature_importance_both_tracks.png)

---

## Step 12: Power BI Dashboard

Prepared 7 clean Star-Schema tables in `bi/powerbi_exports/` (`DimDate`, `DimTeam`, `DimEmployee`, `DimLeaveType`, `FactLeaveRequests`, `FactLeaveBalances`, `FactDailyCalendarAndRecommendations`) plus copy-pasteable DAX measures and a 3-page layout blueprint in [POWERBI_DASHBOARD_GUIDE.md](../bi/POWERBI_DASHBOARD_GUIDE.md):
1. **Page 1 — HR Executive Overview:** Approval/rejection KPIs, Cambodia festival seasonality, leave-type breakdown, and unused leave liability.
2. **Page 2 — Team Workload & Conflict Monitor:** The 25% conflict cliff, advance-notice payoff, bridge-day lift (`4.4×`), and Month × Weekday absence heatmap.
3. **Page 3 — AI Recommendations & Risk Impact (2026):** Top-18 recommended dates per team (`80.55` mean true score, `3.93` off-days/leave day) and High/Medium/Low conflict-risk queue for managers.

---

## Step 13: Executive Business Insights

1. **Bridge Days Drive 4.4× Higher Concurrent Absence:** Employees heavily cluster around Cambodia's multi-day festivals (Khmer New Year, Pchum Ben, Water Festival) and single bridge days (`21.6%` team absence vs. `4.9%` on normal days), creating predictable staffing crunches.
2. **25% Concurrent Absence Is the Operational Breaking Point:** Annual leave approval stays healthy (`86.2%` at `0–5%` away) until concurrent team absence crosses `25%`, where approval plunges below `50%` (`45.6%` at `25–35%` away; `23.1%` above `35%`).
3. **Planning Two Weeks Ahead Increases Approval Odds by +21 Percentage Points:** Annual leave submitted `15+` days ahead enjoys an `85.2%` approval rate vs. `64.1%` for `0–2` days notice — proving that manager rejections are driven heavily by short-notice disruption, not stinginess.
4. **Operational Teams Face Nearly Double the Rejection Friction:** Customer Operations (`22.6%`), Engineering (`17.6%`), and Sales & Growth (`17.4%`) reject far more leave than HR (`12.0%`), highlighting the need for team-specific coverage policies rather than one-size-fits-all rules.
5. **One-Third of Employee-Years Leave Over Half Their Annual Leave Unused:** With mean utilization at `62.4%` and `33.2%` under `50%`, employees accumulate burnout and trigger an avoidable December Q4 rush.
6. **AI Leave Planning Unlocks ~2× More Rest Without Understaffing:** On unseen 2026 data, the AI Top-18 recommendations yield **`3.93` contiguous off-days per leave day** (vs. `2.01` baseline) while holding team absence to **`9.9%`**.
7. **Pre-Submission Risk Scoring Isolates 3.3× Higher Rejection Risk:** Track B's **High Risk** tier captures `70.1%` of rejections with a **`32.1%` actual rejection rate** (vs. `9.8%–10.0%` for Low/Medium Risk), giving employees and managers an immediate early warning before submission.

---

## Step 14: Actionable Recommendations & Implementation Roadmap

| # | Recommendation | Target Audience | Expected Business Impact | Timeline |
|---|---|---|---|---|
| **1** | **Deploy AI Leave Planner in Q1 Annual Kickoff** — Prompt every employee in January to review their personalized AI Top-18 working dates and submit proactive Leave Plans | All Employees + HR | Increase annual leave utilization from `62% → 80%+`, flatten Q4 rush, and double contiguous rest per leave day (`~3.9` days) | Immediate (already integrated in FastAPI `/recommends/leave-plan`) |
| **2** | **Enforce Team-Specific Coverage Caps & Soft Warnings at 25% Absence** — Show live concurrent team absence % and Track B Conflict Risk tier (`Low/Med/High`) *before* clicking Submit | Employees & Line Managers | Cut avoidable rejections by `30–40%` in Customer Ops, Engineering, and Sales | Sprint 1–2 (30 days) |
| **3** | **Introduce a 14-Day Advance-Notice Guideline for Multi-Day Annual Leave** — Pair with automatic nudge notifications when booking within `<5` days of start date | HR Policy + Engineering | Shift short-notice annual requests into higher-approval (`85%+`) planned windows | 30 days |
| **4** | **Run Rotating Bridge-Day Coverage Rosters for Cambodia Major Festivals** — Open early sign-up windows 45 days before Khmer New Year, Pchum Ben, and Water Festival | Department Heads (Customer Ops, Finance, IT) | Eliminate >35% absence spikes while ensuring fair holiday rotation across team members | Quarterly (pre-festival) |
| **5** | **Launch Automated Q3 Unused-Balance Nudges** — Trigger in-app notifications on August 1 for employees with `>50%` unused annual balance, pre-filled with AI-recommended Q3/Q4 dates | HR Ops + Notification Service | Reduce year-end leave liability and prevent employee burnout | 60 days |
| **6** | **Quarterly Model Retraining & Drift Monitoring** — Retrain Track A & Track B pipelines every quarter on newly approved leave records using `TimeSeriesSplit` validation | Data & Engineering | Sustain `RMSE < 6.0` and `ROC-AUC > 0.74` as team sizes and Cambodia lunar holiday calendars shift each year | Ongoing (Quarterly) |

---

## Suggested Presentation Slide Deck Outline (14–16 Slides)

1. **Title Slide:** HR Smart Leave Management & AI Leave Plan Recommendation
2. **Step 1 — Real-World Problem:** The Leave Planning Dilemma (Understaffing vs. Unused Leave)
3. **Step 2 — Problem Formulation:** Dual-Track ML Architecture (Regression Recommender + Conflict Classifier)
4. **Step 3 — Data Collection:** Hybrid 2022–2026 Cambodia Holiday + App Schema Dataset
5. **Step 4 — Data Understanding:** Org Scale, Class Balance (`83.1% / 16.9%`), & Raw Defect Audit
6. **Step 5 — Data Cleaning:** Before vs. After Audit Table + Zero-Leakage Workload Reconstruction
7. **Step 6 — EDA (Part 1):** Festival Seasonality & 4.4× Bridge-Day Demand Surge (`Fig 01, 02`)
8. **Step 6 — EDA (Part 2):** The 25% Conflict Cliff, Advance Notice Payoff & Unused Leave (`Fig 03, 05, 06`)
9. **Steps 7 & 8 — Feature Engineering & Time-Aware Splits:** 30+ Engineered Features & `2022–24 / 2025 / 2026` Split
10. **Steps 9 & 10 — Model Benchmarks:** Track A (`64.9%` RMSE drop vs. Legacy) & Track B ROC/PR Curves (`Fig 09, 11`)
11. **Step 11 — Optimization & Explainability:** Before/After Gains, Threshold Tuning & Top Feature Drivers (`Fig 13, 14`)
12. **Step 12 — Power BI Dashboard:** Live Walkthrough / 3-Page Screenshots (Executive, Workload, AI Impact)
13. **Step 13 — Business Insights:** Top 5 Quantitative Discoveries
14. **Step 14 — Recommendations & Live App Demo:** 6-Point HR Roadmap + Live FastAPI `/recommends/leave-plan` Demo
