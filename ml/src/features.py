"""
Steps 7 & 8: Shared Feature Engineering & ML Preprocessing Module
=================================================================
Used by both Phase 2 notebooks (04_modeling_evaluation.ipynb,
05_optimization_explainability.ipynb) and the FastAPI recommender upgrade
so training and inference feature logic stay 100% identical (zero skew).

Anti-leakage guarantees:
  - Track A (Regression) ONLY uses calendar, holiday-proximity, team metadata,
    and already-booked team workload features observable before planning.
    Post-hoc day outcomes (observed_approval_rate, submitted_count, rejected_count)
    are strictly excluded from X.
  - Track B (Classification) ONLY uses point-in-time submission features
    (concurrent workload already approved BEFORE submission, advance lead time,
    leave type, peak month, employee profile). Post-decision fields
    (approval_at, approval_turnaround_hours, status) are strictly excluded from X.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


# ---------------------------------------------------------------------------
# Track A: Leave Plan Recommendation (Regression -> suitability_score)
# ---------------------------------------------------------------------------
TRACK_A_NUM_FEATURES = [
    "day_of_year",
    "month",
    "quarter",
    "weekday",
    "sin_day_of_year",
    "cos_day_of_year",
    "sin_month",
    "cos_month",
    "is_monday",
    "is_friday",
    "is_mon_or_fri",
    "is_bridge_day",
    "is_near_holiday",
    "days_to_next_holiday",
    "days_since_prev_holiday",
    "min_holiday_distance",
    "inv_holiday_distance",
    "long_weekend_gain",
    "team_size",
    "coverage_strictness",
    "is_peak_month",
    "team_workload_ratio",
    "rolling_7d_workload_ratio",
    "workload_delta_7d",
    "workload_x_strictness",
    "overload_flag_25",
    "overload_excess_25",
    "peak_x_strictness",
    "bridge_x_low_workload",
]

TRACK_A_CAT_FEATURES = ["team_name"]
TRACK_A_TARGET = "suitability_score"


def add_regression_features(df: pd.DataFrame) -> pd.DataFrame:
    """Engineer domain & cyclical features for Track A (Leave Suitability Score)."""
    out = df.copy()

    # Ensure boolean flags are numeric 0/1
    for col in ("is_bridge_day", "is_near_holiday", "is_peak_month"):
        out[col] = out[col].astype(int)

    # Cyclical calendar encodings
    out["sin_day_of_year"] = np.sin(2.0 * np.pi * out["day_of_year"] / 365.25)
    out["cos_day_of_year"] = np.cos(2.0 * np.pi * out["day_of_year"] / 365.25)
    out["sin_month"] = np.sin(2.0 * np.pi * out["month"] / 12.0)
    out["cos_month"] = np.cos(2.0 * np.pi * out["month"] / 12.0)

    # Weekday long-weekend edge flags
    out["is_monday"] = (out["weekday"] == 0).astype(int)
    out["is_friday"] = (out["weekday"] == 4).astype(int)
    out["is_mon_or_fri"] = out["weekday"].isin([0, 4]).astype(int)

    # Holiday proximity features
    out["min_holiday_distance"] = np.minimum(
        out["days_to_next_holiday"], out["days_since_prev_holiday"]
    )
    out["inv_holiday_distance"] = 1.0 / (1.0 + out["min_holiday_distance"])

    # Non-linear team workload & policy interaction features
    out["workload_delta_7d"] = out["team_workload_ratio"] - out["rolling_7d_workload_ratio"]
    out["workload_x_strictness"] = out["team_workload_ratio"] * out["coverage_strictness"]
    out["overload_flag_25"] = (out["team_workload_ratio"] > 0.25).astype(int)
    out["overload_excess_25"] = np.maximum(0.0, out["team_workload_ratio"] - 0.25) * out["coverage_strictness"]
    out["peak_x_strictness"] = out["is_peak_month"] * out["coverage_strictness"]
    out["bridge_x_low_workload"] = out["is_bridge_day"] * (1.0 - out["team_workload_ratio"])

    return out


def build_regression_preprocessor(scale_numeric: bool = True) -> ColumnTransformer:
    """Build ColumnTransformer for Track A Regression models."""
    num_steps: list[tuple[str, object]] = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        num_steps.append(("scaler", StandardScaler()))

    cat_steps = [
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]

    return ColumnTransformer(
        transformers=[
            ("num", Pipeline(num_steps), TRACK_A_NUM_FEATURES),
            ("cat", Pipeline(cat_steps), TRACK_A_CAT_FEATURES),
        ],
        remainder="drop",
    )


# ---------------------------------------------------------------------------
# Track B: Leave Approval & Conflict Risk (Classification -> is_approved)
# ---------------------------------------------------------------------------
TRACK_B_NUM_FEATURES = [
    "tenure_years",
    "team_size",
    "coverage_strictness",
    "start_month",
    "start_quarter",
    "start_weekday",
    "sin_month",
    "cos_month",
    "amount",
    "is_long_request",
    "lead_time_days",
    "log_lead_time",
    "is_last_minute",
    "is_short_notice",
    "is_well_planned",
    "has_bridge_day",
    "is_near_holiday",
    "is_peak_month",
    "max_long_weekend_gain",
    "concurrent_team_off_max",
    "concurrent_team_off_avg",
    "concurrent_team_off_ratio_max",
    "concurrent_team_off_ratio_avg",
    "workload_x_strictness",
    "overload_flag_25",
    "overload_flag_30",
    "peak_x_workload",
    "is_annual_or_unpaid",
    "annual_x_last_minute",
    "annual_x_workload",
    "annual_x_peak",
]

TRACK_B_CAT_FEATURES = ["team_name", "leave_type_code", "role_level"]
TRACK_B_TARGET = "is_approved"


def add_classification_features(df: pd.DataFrame) -> pd.DataFrame:
    """Engineer domain & interaction features for Track B (Approval / Conflict Risk)."""
    out = df.copy()

    for col in ("has_bridge_day", "is_near_holiday", "is_peak_month"):
        out[col] = out[col].astype(int)

    # Cyclical seasonality
    out["sin_month"] = np.sin(2.0 * np.pi * out["start_month"] / 12.0)
    out["cos_month"] = np.cos(2.0 * np.pi * out["start_month"] / 12.0)

    # Duration & advance-notice features
    out["is_long_request"] = (out["amount"] >= 4).astype(int)
    out["log_lead_time"] = np.log1p(out["lead_time_days"].clip(lower=0))
    out["is_last_minute"] = (out["lead_time_days"] <= 2).astype(int)
    out["is_short_notice"] = ((out["lead_time_days"] > 2) & (out["lead_time_days"] <= 5)).astype(int)
    out["is_well_planned"] = (out["lead_time_days"] >= 14).astype(int)

    # Workload & leave-type interaction features
    out["workload_x_strictness"] = out["concurrent_team_off_ratio_max"] * out["coverage_strictness"]
    out["overload_flag_25"] = (out["concurrent_team_off_ratio_max"] >= 0.25).astype(int)
    out["overload_flag_30"] = (out["concurrent_team_off_ratio_max"] >= 0.30).astype(int)
    out["peak_x_workload"] = out["is_peak_month"] * out["concurrent_team_off_ratio_max"]

    out["is_annual_or_unpaid"] = out["leave_type_code"].isin(["annual", "unpaid"]).astype(int)
    out["annual_x_last_minute"] = out["is_annual_or_unpaid"] * out["is_last_minute"]
    out["annual_x_workload"] = out["is_annual_or_unpaid"] * out["workload_x_strictness"]
    out["annual_x_peak"] = out["is_annual_or_unpaid"] * out["is_peak_month"]

    return out


def build_classification_preprocessor(scale_numeric: bool = True) -> ColumnTransformer:
    """Build ColumnTransformer for Track B Classification models."""
    num_steps: list[tuple[str, object]] = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        num_steps.append(("scaler", StandardScaler()))

    cat_steps = [
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("onehot", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
    ]

    return ColumnTransformer(
        transformers=[
            ("num", Pipeline(num_steps), TRACK_B_NUM_FEATURES),
            ("cat", Pipeline(cat_steps), TRACK_B_CAT_FEATURES),
        ],
        remainder="drop",
    )


# ---------------------------------------------------------------------------
# Ranking Evaluation Helpers for Track A (Top-K Leave Plan Quality)
# ---------------------------------------------------------------------------
def evaluate_top_k_ranking(
    df_eval: pd.DataFrame,
    y_true_col: str,
    y_pred_col: str,
    group_cols: list[str] = ["team_id", "year"],
    k: int = 18,
) -> dict[str, float]:
    """
    Evaluate Top-K leave-day recommendation quality per (team, year):
      - overlap_at_k: fraction of top-K predicted dates that fall in the true top-K
      - ndcg_at_k: Normalized Discounted Cumulative Gain for top-K ranked days
      - mean_true_score_at_k: average ground-truth suitability score of recommended top-K days
    """
    overlaps, ndcgs, topk_scores = [], [], []

    for _, grp in df_eval.groupby(group_cols):
        if len(grp) < k:
            continue
        true_top = set(grp.nlargest(k, y_true_col).index)
        pred_top_df = grp.nlargest(k, y_pred_col)
        pred_top = set(pred_top_df.index)

        overlaps.append(len(true_top & pred_top) / k)
        topk_scores.append(float(pred_top_df[y_true_col].mean()))

        # NDCG@K using suitability_score as relevance gain
        rel_pred = pred_top_df[y_true_col].to_numpy()
        rel_ideal = np.sort(grp[y_true_col].to_numpy())[::-1][:k]
        discounts = np.log2(np.arange(2, k + 2))
        dcg = float(np.sum(rel_pred / discounts))
        idcg = float(np.sum(rel_ideal / discounts))
        ndcgs.append(dcg / idcg if idcg > 0 else 0.0)

    return {
        f"Overlap@{k}": round(float(np.mean(overlaps)), 4),
        f"NDCG@{k}": round(float(np.mean(ndcgs)), 4),
        f"AvgTrueScore@{k}": round(float(np.mean(topk_scores)), 2),
    }
