# HR Leave Management — Data Science & ML Final Project (`ml/`)

**Domain:** HR — Smart Leave Management & AI Leave Plan Recommendation  
**Roadmap:** End-to-End 14-Step Data Science & ML Pipeline mapped directly onto the `hr-leave-management` application.

---

## Folder Structure

```text
ml/
├── DATA_DICTIONARY.md                  # Full schema & hybrid collection documentation (Steps 3–5)
├── src/
│   ├── generate_dataset.py             # Step 3: Hybrid 2022–2026 Cambodia HR dataset generator
│   └── build_phase1_notebooks.py       # Reproducible generator for Phase 1 notebooks
├── data/
│   ├── raw/                            # Step 3: 9 raw app-schema CSVs + _generation_metadata.json
│   └── processed/                      # Step 5: Cleaned tables + Track A & Track B ML datasets + audit report
├── notebooks/
│   ├── 01_data_understanding.ipynb     # Step 4: Schema profiling, distributions & defect catalog
│   ├── 02_data_cleaning.ipynb          # Step 5: Cleaning pipeline, zero-leakage workload & balance reconciliation
│   └── 03_eda.ipynb                    # Step 6: 8 visual EDA charts & quantitative findings
└── figures/                            # High-resolution (300 DPI) PNG charts for slides & report
```

---

## How to Run Phase 1 End-to-End

From the repository root (`hr-leave-management/`):

```powershell
# Step 3: Generate reproducible raw datasets (2022–2026, Cambodia Public Holidays)
python ml/src/generate_dataset.py

# Step 4: Execute Data Understanding notebook
jupyter nbconvert --to notebook --execute --inplace ml/notebooks/01_data_understanding.ipynb

# Step 5: Execute Data Cleaning notebook (produces ml/data/processed/*.csv)
jupyter nbconvert --to notebook --execute --inplace ml/notebooks/02_data_cleaning.ipynb

# Step 6: Execute EDA notebook (produces ml/figures/*.png)
jupyter nbconvert --to notebook --execute --inplace ml/notebooks/03_eda.ipynb
```

---

## Dual-Track ML Targets Prepared in Phase 1

1. **Track A — Regression (`ml/data/processed/daily_team_calendar_clean.csv`)**: Predicts `suitability_score` (0–100) for every `(team, working_date)` to recommend the top $N$ working days for leave planning (directly upgrading `backend/app/api/routes/recommends.py`).
2. **Track B — Classification (`ml/data/processed/leave_requests_clean.csv`)**: Predicts `is_approved` (`1 = approved`, `0 = rejected`) on decided leave requests using zero-leakage point-in-time concurrent team absence ratios, advance notice, peak months, and leave type.
