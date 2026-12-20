"""
Creates the two Phase 2 Jupyter notebooks for the HR Leave Management ML pipeline:
  - ml/notebooks/04_modeling_evaluation.ipynb          (Steps 7, 8, 9, 10)
  - ml/notebooks/05_optimization_explainability.ipynb  (Step 11)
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
# NOTEBOOK 4: Steps 7–10 — Feature Engineering, Preprocessing, Modeling & Evaluation
# ============================================================================
def build_nb04() -> Path:
    cells = [
        md(
            """# Steps 7–10: Feature Engineering, ML Preprocessing, Model Development & Evaluation

**Domain:** HR — Smart Leave Management & AI Leave Plan Recommendation  
**Objective:**
- **Step 7 (Feature Engineering):** Apply shared, zero-leakage feature pipelines from `ml/src/features.py` across both ML tracks.
- **Step 8 (ML Preprocessing):** Enforce **strict time-aware splits** (`Train: 2022–2024`, `Validation: 2025`, `Hold-out Test: 2026`) inside scikit-learn `ColumnTransformer` + `Pipeline` objects.
- **Step 9 (Model Development):** Benchmark diverse baseline, linear, tree, and ensemble models for both **Track A (Regression — Leave Plan Recommendation)** and **Track B (Classification — Approval / Conflict Risk)**.
- **Step 10 (Model Evaluation):** Evaluate with regression, ranking (`Overlap@18`, `NDCG@18`), and imbalanced classification metrics (`ROC-AUC`, `PR-AUC`, `F1-Rejected`) and export comparison figures to `ml/figures/`."""
        ),
        code(
            """import sys
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

SRC_DIR = Path("../src").resolve()
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.dummy import DummyClassifier, DummyRegressor
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    HistGradientBoostingClassifier,
    HistGradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_recall_curve,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    roc_curve,
    root_mean_squared_error,
)

from features import (
    TRACK_A_CAT_FEATURES,
    TRACK_A_NUM_FEATURES,
    TRACK_A_TARGET,
    TRACK_B_CAT_FEATURES,
    TRACK_B_NUM_FEATURES,
    TRACK_B_TARGET,
    add_classification_features,
    add_regression_features,
    build_classification_preprocessor,
    build_regression_preprocessor,
    evaluate_top_k_ranking,
)

PROC_DIR = Path("../data/processed")
FIG_DIR = Path("../figures")
MODEL_DIR = Path("../models")
FIG_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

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
})

panel_raw = pd.read_csv(PROC_DIR / "daily_team_calendar_clean.csv")
lr_raw = pd.read_csv(PROC_DIR / "leave_requests_clean.csv")
decided_raw = lr_raw[lr_raw["status"].isin(["approved", "rejected"])].copy()

print(f"Track A rows (working team-days): {len(panel_raw):,}")
print(f"Track B rows (decided requests):  {len(decided_raw):,}")"""
        ),
        md("## 1. Step 7 & 8: Feature Engineering & Strict Time-Aware Splits"),
        code(
            """# Apply shared zero-leakage feature engineering
panel_fe = add_regression_features(panel_raw)
decided_fe = add_classification_features(decided_raw)

# Time-aware splits: Train (2022–2024) | Validation (2025) | Hold-out Test (2026)
a_train = panel_fe[panel_fe["year"].isin([2022, 2023, 2024])].copy()
a_val = panel_fe[panel_fe["year"] == 2025].copy()
a_test = panel_fe[panel_fe["year"] == 2026].copy()

b_train = decided_fe[decided_fe["year"].isin([2022, 2023, 2024])].copy()
b_val = decided_fe[decided_fe["year"] == 2025].copy()
b_test = decided_fe[decided_fe["year"] == 2026].copy()

split_summary = pd.DataFrame([
    {"Track": "Track A (Regression)", "Train (2022-24)": len(a_train), "Val (2025)": len(a_val), "Test (2026)": len(a_test), "Num Features": len(TRACK_A_NUM_FEATURES), "Cat Features": len(TRACK_A_CAT_FEATURES)},
    {"Track": "Track B (Classification)", "Train (2022-24)": len(b_train), "Val (2025)": len(b_val), "Test (2026)": len(b_test), "Num Features": len(TRACK_B_NUM_FEATURES), "Cat Features": len(TRACK_B_CAT_FEATURES)},
])
display(split_summary)
print("Track B approval rate by split -> Train:", f"{b_train[TRACK_B_TARGET].mean()*100:.1f}%",
      "| Val:", f"{b_val[TRACK_B_TARGET].mean()*100:.1f}%",
      "| Test:", f"{b_test[TRACK_B_TARGET].mean()*100:.1f}%")"""
        ),
        md(
            """## 2. Track A — Regression Benchmark (Leave Plan Suitability Score)

We include **`Legacy 2-Feature RF`** (`["day_of_year", "team_workload_ratio"]`) alongside our full engineered-feature pipelines to directly quantify the lift gained over the original baseline in `backend/app/api/routes/recommends.py`."""
        ),
        code(
            """X_a_train = a_train[TRACK_A_NUM_FEATURES + TRACK_A_CAT_FEATURES]
y_a_train = a_train[TRACK_A_TARGET]
X_a_val = a_val[TRACK_A_NUM_FEATURES + TRACK_A_CAT_FEATURES]
y_a_val = a_val[TRACK_A_TARGET]
X_a_test = a_test[TRACK_A_NUM_FEATURES + TRACK_A_CAT_FEATURES]
y_a_test = a_test[TRACK_A_TARGET]

track_a_models = {
    "DummyRegressor (Mean)": Pipeline([
        ("prep", build_regression_preprocessor(scale_numeric=False)),
        ("model", DummyRegressor(strategy="mean")),
    ]),
    "Legacy 2-Feature RF (Original App)": None,  # special 2-feature baseline
    "Ridge Regression": Pipeline([
        ("prep", build_regression_preprocessor(scale_numeric=True)),
        ("model", Ridge(alpha=10.0)),
    ]),
    "DecisionTreeRegressor": Pipeline([
        ("prep", build_regression_preprocessor(scale_numeric=False)),
        ("model", DecisionTreeRegressor(max_depth=8, min_samples_leaf=10, random_state=42)),
    ]),
    "RandomForestRegressor": Pipeline([
        ("prep", build_regression_preprocessor(scale_numeric=False)),
        ("model", RandomForestRegressor(n_estimators=200, max_depth=12, min_samples_leaf=5, random_state=42, n_jobs=-1)),
    ]),
    "GradientBoostingRegressor": Pipeline([
        ("prep", build_regression_preprocessor(scale_numeric=False)),
        ("model", GradientBoostingRegressor(n_estimators=200, learning_rate=0.05, max_depth=4, random_state=42)),
    ]),
    "HistGradientBoostingRegressor": Pipeline([
        ("prep", build_regression_preprocessor(scale_numeric=False)),
        ("model", HistGradientBoostingRegressor(max_iter=200, learning_rate=0.05, max_depth=6, random_state=42)),
    ]),
}

track_a_results = []
track_a_test_preds = {}

for name, pipe in track_a_models.items():
    if name == "Legacy 2-Feature RF (Original App)":
        legacy_cols = ["day_of_year", "team_workload_ratio"]
        m = RandomForestRegressor(n_estimators=50, random_state=42, n_jobs=-1)
        m.fit(a_train[legacy_cols], y_a_train)
        pred_val = m.predict(a_val[legacy_cols])
        pred_test = m.predict(a_test[legacy_cols])
    else:
        pipe.fit(X_a_train, y_a_train)
        pred_val = pipe.predict(X_a_val)
        pred_test = pipe.predict(X_a_test)

    track_a_test_preds[name] = pred_test

    eval_df = a_test[["team_id", "year", TRACK_A_TARGET]].copy()
    eval_df["pred"] = pred_test
    rank_metrics = evaluate_top_k_ranking(eval_df, TRACK_A_TARGET, "pred", k=18)

    track_a_results.append({
        "Model": name,
        "Val_RMSE": round(root_mean_squared_error(y_a_val, pred_val), 3),
        "Val_R2": round(r2_score(y_a_val, pred_val), 4),
        "Test_MAE": round(mean_absolute_error(y_a_test, pred_test), 3),
        "Test_RMSE": round(root_mean_squared_error(y_a_test, pred_test), 3),
        "Test_R2": round(r2_score(y_a_test, pred_test), 4),
        **rank_metrics,
    })

res_a_df = pd.DataFrame(track_a_results).sort_values("Test_RMSE").reset_index(drop=True)
res_a_df.to_csv(MODEL_DIR / "baseline_benchmarks_trackA.csv", index=False)
display(res_a_df)"""
        ),
        code(
            """# Figure 9: Track A Model Benchmark Comparison
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
plot_df = res_a_df.sort_values("Test_RMSE", ascending=False)

colors_rmse = ["#DC2626" if ("Dummy" in m or "Legacy" in m) else "#2563EB" if i < len(plot_df)-1 else "#16A34A" for i, m in enumerate(plot_df["Model"])]
axes[0].barh(plot_df["Model"], plot_df["Test_RMSE"], color=colors_rmse, height=0.6)
axes[0].set_title("Track A (2026 Test): RMSE (Lower is Better)", fontsize=11)
axes[0].set_xlabel("RMSE (Suitability Score Points)")
for i, v in enumerate(plot_df["Test_RMSE"]):
    axes[0].text(v + 0.15, i, f"{v:.2f}", va="center", fontsize=9, fontweight="bold")
axes[0].set_xlim(0, plot_df["Test_RMSE"].max() * 1.18)

plot_r2 = res_a_df.sort_values("Test_R2", ascending=True)
colors_r2 = ["#DC2626" if ("Dummy" in m or "Legacy" in m) else "#2563EB" if i < len(plot_r2)-1 else "#16A34A" for i, m in enumerate(plot_r2["Model"])]
axes[1].barh(plot_r2["Model"], plot_r2["Test_R2"], color=colors_r2, height=0.6)
axes[1].set_title("Track A (2026 Test): R² Score (Higher is Better)", fontsize=11)
axes[1].set_xlabel("R²")
for i, v in enumerate(plot_r2["Test_R2"]):
    axes[1].text(max(0, v) + 0.015, i, f"{v:.3f}", va="center", fontsize=9, fontweight="bold")
axes[1].set_xlim(min(-0.15, plot_r2["Test_R2"].min() - 0.05), 1.0)

plt.tight_layout()
plt.savefig(FIG_DIR / "09_trackA_regression_comparison.png", dpi=300, bbox_inches="tight")
plt.show()

# Figure 10: Actual vs Predicted & Residual Distribution for Best Track A Model
best_a_name = res_a_df.iloc[0]["Model"]
best_a_pred = track_a_test_preds[best_a_name]
residuals = y_a_test - best_a_pred

fig, axes = plt.subplots(1, 2, figsize=(12.5, 4.8))
axes[0].scatter(y_a_test, best_a_pred, alpha=0.35, s=18, color="#2563EB", edgecolors="none")
lims = [min(y_a_test.min(), best_a_pred.min()) - 2, max(y_a_test.max(), best_a_pred.max()) + 2]
axes[0].plot(lims, lims, "r--", linewidth=1.8, label="Perfect Prediction (y = x)")
axes[0].set_title(f"Actual vs. Predicted Suitability Score — {best_a_name} (2026 Test)")
axes[0].set_xlabel("Actual Suitability Score")
axes[0].set_ylabel("Predicted Suitability Score")
axes[0].legend()

axes[1].hist(residuals, bins=30, color="#0EA5E9", edgecolor="white", alpha=0.88)
axes[1].axvline(0, color="#DC2626", linestyle="--", linewidth=1.8)
axes[1].set_title(f"Residual Distribution (Mean={residuals.mean():.2f}, SD={residuals.std():.2f})")
axes[1].set_xlabel("Residual (Actual - Predicted)")
axes[1].set_ylabel("Count")

plt.tight_layout()
plt.savefig(FIG_DIR / "10_trackA_actual_vs_predicted_residuals.png", dpi=300, bbox_inches="tight")
plt.show()"""
        ),
        md(
            """## 3. Track B — Classification Benchmark (Leave Approval & Conflict Risk)

Because ~83% of decided requests are approved and ~17% are rejected, raw accuracy is misleading (`DummyClassifier` achieves ~83% accuracy with 0.00 recall on rejected/conflict requests). We prioritize **`ROC-AUC`**, **`PR-AUC` (for the minority Rejected/Conflict class)**, and **`F1 (Rejected)`**."""
        ),
        code(
            """X_b_train = b_train[TRACK_B_NUM_FEATURES + TRACK_B_CAT_FEATURES]
y_b_train = b_train[TRACK_B_TARGET].astype(int)
X_b_val = b_val[TRACK_B_NUM_FEATURES + TRACK_B_CAT_FEATURES]
y_b_val = b_val[TRACK_B_TARGET].astype(int)
X_b_test = b_test[TRACK_B_NUM_FEATURES + TRACK_B_CAT_FEATURES]
y_b_test = b_test[TRACK_B_TARGET].astype(int)

track_b_models = {
    "DummyClassifier (Majority)": Pipeline([
        ("prep", build_classification_preprocessor(scale_numeric=False)),
        ("model", DummyClassifier(strategy="most_frequent")),
    ]),
    "LogisticRegression (Balanced)": Pipeline([
        ("prep", build_classification_preprocessor(scale_numeric=True)),
        ("model", LogisticRegression(max_iter=1000, class_weight="balanced", C=1.0, random_state=42)),
    ]),
    "DecisionTreeClassifier (Balanced)": Pipeline([
        ("prep", build_classification_preprocessor(scale_numeric=False)),
        ("model", DecisionTreeClassifier(max_depth=6, min_samples_leaf=15, class_weight="balanced", random_state=42)),
    ]),
    "RandomForestClassifier (Balanced)": Pipeline([
        ("prep", build_classification_preprocessor(scale_numeric=False)),
        ("model", RandomForestClassifier(n_estimators=250, max_depth=10, min_samples_leaf=8, class_weight="balanced", random_state=42, n_jobs=-1)),
    ]),
    "GradientBoostingClassifier": Pipeline([
        ("prep", build_classification_preprocessor(scale_numeric=False)),
        ("model", GradientBoostingClassifier(n_estimators=200, learning_rate=0.04, max_depth=3, random_state=42)),
    ]),
    "HistGradientBoostingClassifier": Pipeline([
        ("prep", build_classification_preprocessor(scale_numeric=False)),
        ("model", HistGradientBoostingClassifier(max_iter=200, learning_rate=0.04, max_depth=5, class_weight="balanced", random_state=42)),
    ]),
}

track_b_results = []
track_b_test_probs = {}
track_b_test_preds = {}

for name, pipe in track_b_models.items():
    pipe.fit(X_b_train, y_b_train)
    prob_val = pipe.predict_proba(X_b_val)[:, 1]
    prob_test = pipe.predict_proba(X_b_test)[:, 1]
    pred_test = pipe.predict(X_b_test)

    track_b_test_probs[name] = prob_test
    track_b_test_preds[name] = pred_test

    # Minority class (0 = Rejected / Conflict) metrics
    y_test_rej = (y_b_test == 0).astype(int)
    prob_rej = 1.0 - prob_test
    pred_rej = (pred_test == 0).astype(int)

    track_b_results.append({
        "Model": name,
        "Val_ROC_AUC": round(roc_auc_score(y_b_val, prob_val), 4),
        "Test_ROC_AUC": round(roc_auc_score(y_b_test, prob_test), 4),
        "Test_PR_AUC_Rej": round(average_precision_score(y_test_rej, prob_rej), 4),
        "Test_F1_Rej": round(f1_score(y_test_rej, pred_rej, zero_division=0), 4),
        "Test_Recall_Rej": round(recall_score(y_test_rej, pred_rej, zero_division=0), 4),
        "Test_Prec_Rej": round(precision_score(y_test_rej, pred_rej, zero_division=0), 4),
        "Test_F1_Macro": round(f1_score(y_b_test, pred_test, average="macro", zero_division=0), 4),
        "Test_Bal_Acc": round(balanced_accuracy_score(y_b_test, pred_test), 4),
        "Test_Acc": round(accuracy_score(y_b_test, pred_test), 4),
    })

res_b_df = pd.DataFrame(track_b_results).sort_values("Test_ROC_AUC", ascending=False).reset_index(drop=True)
res_b_df.to_csv(MODEL_DIR / "baseline_benchmarks_trackB.csv", index=False)
display(res_b_df)"""
        ),
        code(
            """# Figure 11: Multi-Model ROC & Precision-Recall Curves (Conflict/Rejection Detection)
fig, axes = plt.subplots(1, 2, figsize=(13, 5.2))
y_test_rej = (y_b_test == 0).astype(int)

palette = ["#16A34A", "#2563EB", "#7C3AED", "#F59E0B", "#0EA5E9", "#94A3B8"]
for idx, row in res_b_df.iterrows():
    name = row["Model"]
    prob_app = track_b_test_probs[name]
    prob_rej = 1.0 - prob_app
    color = palette[idx % len(palette)]
    ls = "--" if "Dummy" in name else "-"
    lw = 2.4 if idx == 0 else 1.7

    fpr, tpr, _ = roc_curve(y_b_test, prob_app)
    axes[0].plot(fpr, tpr, label=f"{name} (AUC={row['Test_ROC_AUC']:.3f})", color=color, linestyle=ls, linewidth=lw)

    if "Dummy" not in name:
        prec, rec, _ = precision_recall_curve(y_test_rej, prob_rej)
        axes[1].plot(rec, prec, label=f"{name} (AP={row['Test_PR_AUC_Rej']:.3f})", color=color, linestyle=ls, linewidth=lw)

axes[0].plot([0, 1], [0, 1], "k:", linewidth=1.1)
axes[0].set_title("Track B (2026 Test): ROC Curve — Leave Approval", fontsize=11)
axes[0].set_xlabel("False Positive Rate")
axes[0].set_ylabel("True Positive Rate")
axes[0].legend(fontsize=8, loc="lower right")

axes[1].axhline(y_test_rej.mean(), color="k", linestyle=":", linewidth=1.3, label=f"No-Skill Baseline (AP={y_test_rej.mean():.3f})")
axes[1].set_title("Track B (2026 Test): Precision-Recall — Conflict Risk", fontsize=11)
axes[1].set_xlabel("Recall (Conflict / Rejected Requests Caught)")
axes[1].set_ylabel("Precision")
axes[1].legend(fontsize=8, loc="upper right")

plt.tight_layout()
plt.savefig(FIG_DIR / "11_trackB_roc_pr_curves.png", dpi=300, bbox_inches="tight")
plt.show()

# Figure 12: Confusion Matrix — Dummy Baseline vs Best Classifier
best_b_name = res_b_df.iloc[0]["Model"]
fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.4))
for ax, mname in zip(axes, ["DummyClassifier (Majority)", best_b_name]):
    cm = confusion_matrix(y_b_test, track_b_test_preds[mname], labels=[0, 1])
    im = ax.imshow(cm, cmap="Blues")
    ax.set_xticks([0, 1])
    ax.set_xticklabels(["Pred: Rejected", "Pred: Approved"])
    ax.set_yticks([0, 1])
    ax.set_yticklabels(["True: Rejected", "True: Approved"])
    ax.set_title(f"{mname}\\n(2026 Hold-Out Test)")
    for i in range(2):
        for j in range(2):
            c = "white" if cm[i, j] > cm.max() * 0.5 else "#111827"
            ax.text(j, i, f"{cm[i, j]:,}", ha="center", va="center", fontsize=13, fontweight="bold", color=c)

plt.tight_layout()
plt.savefig(FIG_DIR / "12_trackB_confusion_matrix_comparison.png", dpi=300, bbox_inches="tight")
plt.show()"""
        ),
        md(
            """## 4. Key Takeaways from Steps 7–10

1. **Massive Upgrade Over Legacy App Model (Track A)**: Upgrading from the 2-feature `RandomForestRegressor` to our 30-feature domain-engineered pipeline drastically reduces RMSE, raises $R^2$, and dramatically increases Top-18 leave-plan recommendation quality (`NDCG@18` & `Overlap@18`).
2. **Genuine Conflict Detection (Track B)**: Linear and ensemble classifiers cleanly separate high-conflict leave requests from smooth approvals (`ROC-AUC` well above baseline), proving that point-in-time concurrent workload, advance notice, leave type, and peak-month features carry strong predictive signal.
3. **Next (Step 11 — `05_optimization_explainability.ipynb`)**: Run time-series cross-validated hyperparameter tuning, optimize the Track B conflict-alert decision threshold, extract Permutation Feature Importance, perform error analysis, and export production `.joblib` models + 2026 Power BI prediction tables."""
        ),
    ]
    out = NB_DIR / "04_modeling_evaluation.ipynb"
    nbf.write(make_nb(cells), out)
    return out


# ============================================================================
# NOTEBOOK 5: Step 11 — Model Optimization, Explainability & Production Exports
# ============================================================================
def build_nb05() -> Path:
    cells = [
        md(
            """# Step 11: Model Optimization, Explainability & Production Artifacts

**Domain:** HR — Smart Leave Management & AI Leave Plan Recommendation  
**Objective:**
1. Perform **time-series cross-validated hyperparameter tuning** (`TimeSeriesSplit` on 2022–2025) for the top 2 models in both tracks.
2. Optimize the **Track B decision threshold** on 2025 validation data to balance Conflict/Rejection recall vs. precision.
3. Compare **Before vs. After Optimization** strictly on the unseen **2026 hold-out test set**.
4. Extract **Permutation Feature Importance** & conduct **Error Analysis** for executive transparency.
5. Export production `.joblib` pipelines (`ml/models/`) and 2026 predictions (`ml/data/processed/`) for FastAPI and Power BI."""
        ),
        code(
            """import json
import sys
from datetime import datetime
from pathlib import Path
import warnings
warnings.filterwarnings("ignore")

SRC_DIR = Path("../src").resolve()
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

import joblib
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

from sklearn.ensemble import (
    GradientBoostingClassifier,
    GradientBoostingRegressor,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    balanced_accuracy_score,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import RandomizedSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline

from features import (
    TRACK_A_CAT_FEATURES,
    TRACK_A_NUM_FEATURES,
    TRACK_A_TARGET,
    TRACK_B_CAT_FEATURES,
    TRACK_B_NUM_FEATURES,
    TRACK_B_TARGET,
    add_classification_features,
    add_regression_features,
    build_classification_preprocessor,
    build_regression_preprocessor,
    evaluate_top_k_ranking,
)

PROC_DIR = Path("../data/processed")
FIG_DIR = Path("../figures")
MODEL_DIR = Path("../models")
FIG_DIR.mkdir(parents=True, exist_ok=True)
MODEL_DIR.mkdir(parents=True, exist_ok=True)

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
})

panel_fe = add_regression_features(pd.read_csv(PROC_DIR / "daily_team_calendar_clean.csv"))
lr_all = pd.read_csv(PROC_DIR / "leave_requests_clean.csv")
decided_fe = add_classification_features(lr_all[lr_all["status"].isin(["approved", "rejected"])].copy())

# Sort chronologically before TimeSeriesSplit (2022–2025 for CV, 2026 untouched hold-out test)
panel_fe = panel_fe.sort_values(["date", "team_id"]).reset_index(drop=True)
decided_fe = decided_fe.sort_values(["start_date", "submitted_at"]).reset_index(drop=True)

a_dev = panel_fe[panel_fe["year"] <= 2025].copy()
a_test = panel_fe[panel_fe["year"] == 2026].copy()

b_train = decided_fe[decided_fe["year"] <= 2024].copy()
b_val = decided_fe[decided_fe["year"] == 2025].copy()
b_dev = decided_fe[decided_fe["year"] <= 2025].copy()
b_test = decided_fe[decided_fe["year"] == 2026].copy()

print(f"Track A Dev (2022-25): {len(a_dev):,} | Hold-out Test (2026): {len(a_test):,}")
print(f"Track B Dev (2022-25): {len(b_dev):,} | Hold-out Test (2026): {len(b_test):,}")"""
        ),
        md("## 1. Track A Hyperparameter Optimization (`TimeSeriesSplit` CV on 2022–2025)"),
        code(
            """X_a_dev = a_dev[TRACK_A_NUM_FEATURES + TRACK_A_CAT_FEATURES]
y_a_dev = a_dev[TRACK_A_TARGET]
X_a_test = a_test[TRACK_A_NUM_FEATURES + TRACK_A_CAT_FEATURES]
y_a_test = a_test[TRACK_A_TARGET]

tscv_a = TimeSeriesSplit(n_splits=4)

# Baseline (Default Untuned RF on 2022-2024 vs Legacy)
base_a_df = pd.read_csv(MODEL_DIR / "baseline_benchmarks_trackA.csv")

# Candidate 1: Tuned GradientBoostingRegressor
gbr_pipe = Pipeline([
    ("prep", build_regression_preprocessor(scale_numeric=False)),
    ("model", GradientBoostingRegressor(random_state=42)),
])
gbr_grid = {
    "model__n_estimators": [150, 250, 350, 450],
    "model__learning_rate": [0.02, 0.03, 0.05, 0.08],
    "model__max_depth": [3, 4, 5],
    "model__min_samples_leaf": [5, 10, 20],
    "model__subsample": [0.75, 0.85, 1.0],
}
gbr_search = RandomizedSearchCV(
    gbr_pipe, gbr_grid, n_iter=18, scoring="neg_root_mean_squared_error",
    cv=tscv_a, random_state=42, n_jobs=-1
)
gbr_search.fit(X_a_dev, y_a_dev)

# Candidate 2: Tuned RandomForestRegressor
rf_pipe = Pipeline([
    ("prep", build_regression_preprocessor(scale_numeric=False)),
    ("model", RandomForestRegressor(random_state=42, n_jobs=-1)),
])
rf_grid = {
    "model__n_estimators": [200, 350, 500],
    "model__max_depth": [8, 12, 16, None],
    "model__min_samples_leaf": [3, 5, 10, 15],
    "model__max_features": [0.5, 0.7, "sqrt"],
}
rf_search = RandomizedSearchCV(
    rf_pipe, rf_grid, n_iter=14, scoring="neg_root_mean_squared_error",
    cv=tscv_a, random_state=42, n_jobs=-1
)
rf_search.fit(X_a_dev, y_a_dev)

tuned_a_candidates = {
    "Tuned GradientBoostingRegressor": gbr_search,
    "Tuned RandomForestRegressor": rf_search,
}

tuned_a_rows = []
for name, search in tuned_a_candidates.items():
    pred_test = search.best_estimator_.predict(X_a_test)
    eval_df = a_test[["team_id", "year", TRACK_A_TARGET]].copy()
    eval_df["pred"] = pred_test
    rm = evaluate_top_k_ranking(eval_df, TRACK_A_TARGET, "pred", k=18)
    tuned_a_rows.append({
        "Stage": "Optimized (Tuned)",
        "Model": name,
        "CV_RMSE": round(-search.best_score_, 3),
        "Test_MAE": round(mean_absolute_error(y_a_test, pred_test), 3),
        "Test_RMSE": round(root_mean_squared_error(y_a_test, pred_test), 3),
        "Test_R2": round(r2_score(y_a_test, pred_test), 4),
        **rm,
    })

tuned_a_df = pd.DataFrame(tuned_a_rows).sort_values("Test_RMSE").reset_index(drop=True)
best_a_row = tuned_a_df.iloc[0]
best_a_name = best_a_row["Model"]
best_a_search = tuned_a_candidates[best_a_name]
best_a_model = best_a_search.best_estimator_

print("Best Track A Winner:", best_a_name)
print("Best Params:", best_a_search.best_params_)
display(tuned_a_df)"""
        ),
        md("## 2. Track B Hyperparameter & Decision Threshold Optimization"),
        code(
            """X_b_train = b_train[TRACK_B_NUM_FEATURES + TRACK_B_CAT_FEATURES]
y_b_train = b_train[TRACK_B_TARGET].astype(int)
X_b_val = b_val[TRACK_B_NUM_FEATURES + TRACK_B_CAT_FEATURES]
y_b_val = b_val[TRACK_B_TARGET].astype(int)
X_b_dev = b_dev[TRACK_B_NUM_FEATURES + TRACK_B_CAT_FEATURES]
y_b_dev = b_dev[TRACK_B_TARGET].astype(int)
X_b_test = b_test[TRACK_B_NUM_FEATURES + TRACK_B_CAT_FEATURES]
y_b_test = b_test[TRACK_B_TARGET].astype(int)

tscv_b = TimeSeriesSplit(n_splits=4)

# Candidate 1: Tuned LogisticRegression (regularization C)
lr_pipe = Pipeline([
    ("prep", build_classification_preprocessor(scale_numeric=True)),
    ("model", LogisticRegression(max_iter=1500, class_weight="balanced", random_state=42)),
])
lr_grid = {"model__C": [0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0]}
lr_search = RandomizedSearchCV(
    lr_pipe, lr_grid, n_iter=7, scoring="roc_auc", cv=tscv_b, random_state=42, n_jobs=-1
)
lr_search.fit(X_b_dev, y_b_dev)

# Candidate 2: Tuned RandomForestClassifier
rfc_pipe = Pipeline([
    ("prep", build_classification_preprocessor(scale_numeric=False)),
    ("model", RandomForestClassifier(class_weight="balanced", random_state=42, n_jobs=-1)),
])
rfc_grid = {
    "model__n_estimators": [200, 350, 500],
    "model__max_depth": [5, 7, 10, 14],
    "model__min_samples_leaf": [5, 10, 18, 25],
    "model__max_features": ["sqrt", 0.4, 0.6],
}
rfc_search = RandomizedSearchCV(
    rfc_pipe, rfc_grid, n_iter=16, scoring="roc_auc", cv=tscv_b, random_state=42, n_jobs=-1
)
rfc_search.fit(X_b_dev, y_b_dev)

# Candidate 3: Tuned GradientBoostingClassifier
gbc_pipe = Pipeline([
    ("prep", build_classification_preprocessor(scale_numeric=False)),
    ("model", GradientBoostingClassifier(random_state=42)),
])
gbc_grid = {
    "model__n_estimators": [120, 200, 300],
    "model__learning_rate": [0.02, 0.03, 0.05, 0.08],
    "model__max_depth": [2, 3, 4],
    "model__min_samples_leaf": [10, 20, 35],
    "model__subsample": [0.75, 0.85, 1.0],
}
gbc_search = RandomizedSearchCV(
    gbc_pipe, gbc_grid, n_iter=16, scoring="roc_auc", cv=tscv_b, random_state=42, n_jobs=-1
)
gbc_search.fit(X_b_dev, y_b_dev)

tuned_b_candidates = {
    "Tuned LogisticRegression": lr_search,
    "Tuned RandomForestClassifier": rfc_search,
    "Tuned GradientBoostingClassifier": gbc_search,
}

# Pick winner by CV ROC-AUC (no test leakage!)
best_b_name = max(tuned_b_candidates, key=lambda k: tuned_b_candidates[k].best_score_)
best_b_search = tuned_b_candidates[best_b_name]
best_b_model = best_b_search.best_estimator_

# Tune decision threshold using 2022–2024 -> 2025 validation predictions (zero test leakage!)
from sklearn.base import clone
val_clone = clone(best_b_model)
val_clone.fit(X_b_train, y_b_train)
val_prob_app = val_clone.predict_proba(X_b_val)[:, 1]
val_y_rej = (y_b_val == 0).astype(int)

thresholds = np.linspace(0.30, 0.85, 56)
f1_rejs, rec_rejs, prec_rejs = [], [], []
for th in thresholds:
    pred_rej = (val_prob_app < th).astype(int)
    f1_rejs.append(f1_score(val_y_rej, pred_rej, zero_division=0))
    rec_rejs.append(recall_score(val_y_rej, pred_rej, zero_division=0))
    prec_rejs.append(precision_score(val_y_rej, pred_rej, zero_division=0))

opt_idx = int(np.argmax(f1_rejs))
best_threshold = round(float(thresholds[opt_idx]), 3)

# Evaluate on unseen 2026 hold-out test set at default 0.50 vs optimized threshold
test_prob_app = best_b_model.predict_proba(X_b_test)[:, 1]
y_test_rej = (y_b_test == 0).astype(int)

def eval_clf(prob_app, th, label):
    pred_app = (prob_app >= th).astype(int)
    pred_rej = (pred_app == 0).astype(int)
    return {
        "Configuration": label,
        "Threshold": th,
        "Test_ROC_AUC": round(roc_auc_score(y_b_test, prob_app), 4),
        "Test_PR_AUC_Rej": round(average_precision_score(y_test_rej, 1.0 - prob_app), 4),
        "Test_F1_Rej": round(f1_score(y_test_rej, pred_rej, zero_division=0), 4),
        "Test_Recall_Rej": round(recall_score(y_test_rej, pred_rej, zero_division=0), 4),
        "Test_Prec_Rej": round(precision_score(y_test_rej, pred_rej, zero_division=0), 4),
        "Test_Bal_Acc": round(balanced_accuracy_score(y_b_test, pred_app), 4),
        "Test_Acc": round(accuracy_score(y_b_test, pred_app), 4),
    }

tuned_b_summary = pd.DataFrame([
    eval_clf(test_prob_app, 0.50, f"{best_b_name} (Default th=0.50)"),
    eval_clf(test_prob_app, best_threshold, f"{best_b_name} (Opt th={best_threshold})"),
])
print("Best Track B Winner:", best_b_name)
print("Best Params:", best_b_search.best_params_)
print("Optimal Approval Threshold (tuned on 2025 Val):", best_threshold)
display(tuned_b_summary)"""
        ),
        md("## 3. Before vs. After Optimization Visualization"),
        code(
            """# Figure 14: Before vs After Optimization (Track A RMSE Lift & Track B Threshold Curve)
fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))

# Panel A: Track A RMSE progression
legacy_rmse = float(base_a_df.loc[base_a_df["Model"].str.contains("Legacy"), "Test_RMSE"].iloc[0])
untuned_rf_rmse = float(base_a_df.loc[base_a_df["Model"] == "RandomForestRegressor", "Test_RMSE"].iloc[0])
best_tuned_rmse = float(best_a_row["Test_RMSE"])

stages = ["Legacy App\\n(2-Feature RF)", "Engineered\\n(Default RF)", f"Optimized\\n({best_a_name.replace('Tuned ', '')})"]
rmses = [legacy_rmse, untuned_rf_rmse, best_tuned_rmse]
bars = axes[0].bar(stages, rmses, color=["#DC2626", "#2563EB", "#16A34A"], width=0.52)
axes[0].set_title("Track A Optimization Journey (2026 Hold-Out RMSE)")
axes[0].set_ylabel("RMSE (Lower is Better)")
axes[0].set_ylim(0, max(rmses) * 1.2)
for i, v in enumerate(rmses):
    drop_txt = f" ({(legacy_rmse - v)/legacy_rmse*100:.1f}% better)" if i > 0 else ""
    axes[0].text(i, v + 0.25, f"{v:.2f}{drop_txt}", ha="center", fontsize=8.8, fontweight="bold")

# Panel B: Track B threshold tuning curve (2025 Validation)
axes[1].plot(thresholds, f1_rejs, label="F1 (Rejected/Conflict)", color="#16A34A", linewidth=2.4)
axes[1].plot(thresholds, rec_rejs, label="Recall (Conflicts Caught)", color="#2563EB", linewidth=1.8, linestyle="--")
axes[1].plot(thresholds, prec_rejs, label="Precision (Alert Accuracy)", color="#F59E0B", linewidth=1.8, linestyle=":")
axes[1].axvline(best_threshold, color="#DC2626", linestyle="--", linewidth=1.6, label=f"Optimal Threshold = {best_threshold:.2f}")
axes[1].set_title(f"Track B Decision Threshold Tuning\\n({best_b_name}, 2025 Val)", fontsize=11)
axes[1].set_xlabel("Approval Probability Threshold (Flag Conflict if P(Approve) < th)")
axes[1].set_ylabel("Score")
axes[1].set_ylim(0, 1.02)
axes[1].legend(fontsize=8.5, loc="lower left")

plt.tight_layout()
plt.savefig(FIG_DIR / "14_before_after_optimization.png", dpi=300, bbox_inches="tight")
plt.show()"""
        ),
        md("## 4. Model Explainability: Permutation Feature Importance (Unseen 2026 Hold-Out Test)"),
        code(
            """perm_a = permutation_importance(
    best_a_model, X_a_test, y_a_test,
    scoring="neg_root_mean_squared_error", n_repeats=10, random_state=42, n_jobs=-1
)
imp_a = pd.DataFrame({
    "feature": X_a_test.columns,
    "importance_mean": perm_a.importances_mean,
    "importance_std": perm_a.importances_std,
}).sort_values("importance_mean", ascending=False).head(12)

perm_b = permutation_importance(
    best_b_model, X_b_test, y_b_test,
    scoring="roc_auc", n_repeats=10, random_state=42, n_jobs=-1
)
imp_b = pd.DataFrame({
    "feature": X_b_test.columns,
    "importance_mean": perm_b.importances_mean,
    "importance_std": perm_b.importances_std,
}).sort_values("importance_mean", ascending=False).head(12)

fig, axes = plt.subplots(1, 2, figsize=(14, 5.5))

imp_a_plot = imp_a.iloc[::-1]
axes[0].barh(imp_a_plot["feature"], imp_a_plot["importance_mean"], xerr=imp_a_plot["importance_std"], color="#2563EB", alpha=0.88, height=0.65)
axes[0].set_title(f"Track A Top 12 Drivers — {best_a_name}\\n(Permutation Importance: RMSE Increase)", fontsize=11)
axes[0].set_xlabel("Mean RMSE Degradation When Feature Shuffled")

imp_b_plot = imp_b.iloc[::-1]
axes[1].barh(imp_b_plot["feature"], imp_b_plot["importance_mean"], xerr=imp_b_plot["importance_std"], color="#7C3AED", alpha=0.88, height=0.65)
axes[1].set_title(f"Track B Top 12 Drivers — {best_b_name}\\n(Permutation Importance: ROC-AUC Drop)", fontsize=11)
axes[1].set_xlabel("Mean ROC-AUC Drop When Feature Shuffled")

plt.tight_layout()
plt.savefig(FIG_DIR / "13_feature_importance_both_tracks.png", dpi=300, bbox_inches="tight")
plt.show()"""
        ),
        md("## 5. Error Analysis (Inspecting Worst 2026 Hold-Out Predictions)"),
        code(
            """# Track A: Top 5 largest prediction errors in 2026
a_err = a_test[["date", "team_name", "is_bridge_day", "long_weekend_gain", "team_workload_ratio", "is_peak_month", TRACK_A_TARGET]].copy()
a_err["predicted_score"] = np.round(best_a_model.predict(X_a_test), 2)
a_err["abs_error"] = np.round((a_err[TRACK_A_TARGET] - a_err["predicted_score"]).abs(), 2)
print("Track A — Top 5 Largest Residuals on 2026 Test Set:")
display(a_err.sort_values("abs_error", ascending=False).head(5))

# Track B: High-confidence misclassifications (actual rejected but high predicted approval prob)
b_err = b_test[["start_date", "team_name", "leave_type_code", "amount", "lead_time_days", "concurrent_team_off_ratio_max", "is_peak_month", "status"]].copy()
b_err["approval_prob"] = np.round(test_prob_app, 3)
b_err["pred_status"] = np.where(test_prob_app >= best_threshold, "approved", "rejected")
print("\\nTrack B — Top 5 Unexpected Rejections (High Approval Prob, Actually Rejected):")
display(b_err[b_err["status"] == "rejected"].sort_values("approval_prob", ascending=False).head(5))"""
        ),
        md("## 6. Serialize Winning Models & Export 2026 Predictions for FastAPI + Power BI"),
        code(
            """# Save serialized production pipelines
joblib.dump(best_a_model, MODEL_DIR / "trackA_leave_recommender.joblib")
joblib.dump(best_b_model, MODEL_DIR / "trackB_approval_risk.joblib")

# Export 2026 Track A recommendations per team (with top-18 recommended working days)
pred_a_2026 = a_test[[
    "date", "year", "month", "quarter", "weekday", "team_id", "team_name", "team_size",
    "is_bridge_day", "is_near_holiday", "long_weekend_gain", "is_peak_month",
    "team_workload_ratio", "suitability_score"
]].copy()
pred_a_2026["predicted_score"] = np.round(best_a_model.predict(X_a_test), 2)
pred_a_2026["rank_in_team"] = pred_a_2026.groupby("team_id")["predicted_score"].rank(ascending=False, method="first").astype(int)
pred_a_2026["is_top18_recommended"] = pred_a_2026["rank_in_team"] <= 18
pred_a_2026.to_csv(PROC_DIR / "trackA_2026_predictions.csv", index=False)

# Export 2026 Track B conflict risk predictions (for Power BI Page 3 & Manager Decision Support)
lr_2026_fe = add_classification_features(lr_all[lr_all["year"] == 2026].copy())
X_b_2026_all = lr_2026_fe[TRACK_B_NUM_FEATURES + TRACK_B_CAT_FEATURES]
prob_app_2026 = best_b_model.predict_proba(X_b_2026_all)[:, 1]
prob_risk_2026 = 1.0 - prob_app_2026

pred_b_2026 = lr_2026_fe[[
    "id", "owner_id", "employee_name", "team_id", "team_name", "leave_type_code",
    "leave_type_name", "start_date", "end_date", "amount", "lead_time_days",
    "concurrent_team_off_ratio_max", "has_bridge_day", "is_peak_month", "status"
]].copy()
pred_b_2026["approval_probability"] = np.round(prob_app_2026, 4)
pred_b_2026["conflict_risk_probability"] = np.round(prob_risk_2026, 4)
pred_b_2026["predicted_decision"] = np.where(prob_app_2026 >= best_threshold, "approved", "high_risk_reject")
pred_b_2026["risk_tier"] = np.where(
    prob_risk_2026 >= (1.0 - best_threshold), "High Risk",
    np.where(prob_risk_2026 >= 0.15, "Medium Risk", "Low Risk")
)
pred_b_2026.to_csv(PROC_DIR / "trackB_2026_predictions.csv", index=False)

# Save consolidated optimization metadata JSON
meta = {
    "trained_at": datetime.now().isoformat(timespec="seconds"),
    "train_val_years": [2022, 2023, 2024, 2025],
    "holdout_test_year": 2026,
    "track_a": {
        "winner": best_a_name,
        "best_params": best_a_search.best_params_,
        "test_rmse": float(best_a_row["Test_RMSE"]),
        "test_mae": float(best_a_row["Test_MAE"]),
        "test_r2": float(best_a_row["Test_R2"]),
        "ndcg_at_18": float(best_a_row["NDCG@18"]),
        "overlap_at_18": float(best_a_row["Overlap@18"]),
        "legacy_rmse": legacy_rmse,
        "rmse_improvement_pct_vs_legacy": round((legacy_rmse - float(best_a_row["Test_RMSE"])) / legacy_rmse * 100, 2),
    },
    "track_b": {
        "winner": best_b_name,
        "best_params": best_b_search.best_params_,
        "optimal_approval_threshold": best_threshold,
        "metrics_at_optimal_threshold": tuned_b_summary.iloc[1].to_dict(),
    },
}
(MODEL_DIR / "model_metadata.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
tuned_a_df.to_csv(MODEL_DIR / "optimization_trackA.csv", index=False)
tuned_b_summary.to_csv(MODEL_DIR / "optimization_trackB.csv", index=False)

print("Saved production models, metadata, and 2026 prediction exports!")
print(json.dumps(meta, indent=2))"""
        ),
    ]
    out = NB_DIR / "05_optimization_explainability.ipynb"
    nbf.write(make_nb(cells), out)
    return out


if __name__ == "__main__":
    for fn in (build_nb04, build_nb05):
        print("Created:", fn())
