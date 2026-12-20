# HR Leave Management — Data Science & ML Final Project (`ml/`)

**Domain:** HR — Smart Leave Management & AI Leave Plan Recommendation  
**Roadmap:** End-to-End 14-Step Data Science & ML Pipeline mapped directly onto the `hr-leave-management` application.

---

## Folder Structure

```text
ml/
├── DATA_DICTIONARY.md                         # Full schema & hybrid collection documentation (Steps 3–5)
├── src/
│   ├── generate_dataset.py                    # Step 3: Hybrid 2022–2026 Cambodia HR dataset generator
│   ├── features.py                            # Steps 7–8: Shared zero-leakage feature engineering & preprocessors
│   ├── build_phase1_notebooks.py              # Reproducible generator for Phase 1 notebooks
│   └── build_phase2_notebooks.py              # Reproducible generator for Phase 2 notebooks
├── data/
│   ├── raw/                                   # Step 3: 9 raw app-schema CSVs + _generation_metadata.json
│   └── processed/                             # Steps 5 & 11: Cleaned tables, ML datasets, audit report & 2026 predictions
├── notebooks/
│   ├── 01_data_understanding.ipynb            # Step 4: Schema profiling, distributions & defect catalog
│   ├── 02_data_cleaning.ipynb                 # Step 5: Cleaning pipeline, zero-leakage workload & balance reconciliation
│   ├── 03_eda.ipynb                           # Step 6: 8 visual EDA charts & quantitative findings
│   ├── 04_modeling_evaluation.ipynb           # Steps 7–10: Time-aware preprocessing, multi-model benchmarks & evaluation
│   └── 05_optimization_explainability.ipynb   # Step 11: TimeSeriesSplit tuning, threshold opt, permutation importance & exports
├── models/                                    # Serialized .joblib pipelines, benchmarks & model_metadata.json
└── figures/                                   # 14 high-resolution (300 DPI) PNG charts for slides & report
```

---

## How to Run End-to-End (Steps 3–11)

From the repository root (`hr-leave-management/`):

```powershell
# Step 3: Generate reproducible raw datasets (2022–2026, Cambodia Public Holidays)
python ml/src/generate_dataset.py

# Step 4: Execute Data Understanding notebook
jupyter nbconvert --to notebook --execute --inplace ml/notebooks/01_data_understanding.ipynb

# Step 5: Execute Data Cleaning notebook (produces ml/data/processed/*.csv)
jupyter nbconvert --to notebook --execute --inplace ml/notebooks/02_data_cleaning.ipynb

# Step 6: Execute EDA notebook (produces ml/figures/01..08.png)
jupyter nbconvert --to notebook --execute --inplace ml/notebooks/03_eda.ipynb

# Steps 7–10: Execute Feature Engineering, Modeling & Evaluation notebook
jupyter nbconvert --to notebook --execute --inplace ml/notebooks/04_modeling_evaluation.ipynb

# Step 11: Execute Hyperparameter Tuning, Explainability & Model Export notebook
jupyter nbconvert --to notebook --execute --inplace ml/notebooks/05_optimization_explainability.ipynb
```

---

## Dual-Track ML Targets Prepared in Phase 1

1. **Track A — Regression (`ml/data/processed/daily_team_calendar_clean.csv`)**: Predicts `suitability_score` (0–100) for every `(team, working_date)` to recommend the top $N$ working days for leave planning (directly upgrading `backend/app/api/routes/recommends.py`).
2. **Track B — Classification (`ml/data/processed/leave_requests_clean.csv`)**: Predicts `is_approved` (`1 = approved`, `0 = rejected`) on decided leave requests using zero-leakage point-in-time concurrent team absence ratios, advance notice, peak months, and leave type.
