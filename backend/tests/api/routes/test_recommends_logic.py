"""Unit tests for the upgraded ML recommendation pipeline in recommends.py."""

from dataclasses import dataclass
from datetime import date

import pandas as pd

from app.api.routes.recommends import RecommendLeavePlanRouter


@dataclass
class _DummyPolicy:
    code: str
    operation: str
    value: str
    score: float


def _build_synthetic_year_df(
    year: int,
    holidays: list[str],
    workload_by_date: dict[str, int] | None = None,
    total_team: int = 10,
) -> pd.DataFrame:
    days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
    df = pd.DataFrame(
        {
            "day_of_year": days.dayofyear,
            "date": days,
            "weekday": days.day_of_week,
            "team_workload": 0,
        }
    )
    df = RecommendLeavePlanRouter.apply_holiday_flags(df, holidays)
    df = RecommendLeavePlanRouter.find_bridge_days_and_proximity(df)
    df = RecommendLeavePlanRouter.add_calendar_features(df)

    wl_map = {pd.Timestamp(k): v for k, v in (workload_by_date or {}).items()}
    df["team_workload"] = df["date"].map(wl_map).fillna(0).astype(int)
    df["team_workload_ratio"] = df["team_workload"] / float(max(1, total_team))
    df["rolling_7d_workload_ratio"] = (
        df["team_workload_ratio"].rolling(window=7, min_periods=1).mean().shift(1).fillna(0.0)
    )

    policies = [
        _DummyPolicy("weekday", "in", "[0,4]", 1.0),
        _DummyPolicy("bridge_holiday", "==", "True", 2.0),
        _DummyPolicy("team_workload", ">", "35%", -2.0),
    ]
    return RecommendLeavePlanRouter.apply_policies(df, policies, total_team=total_team)


def test_leap_year_and_no_weekends_or_holidays_recommended() -> None:
    router_obj = RecommendLeavePlanRouter()
    holidays_2024 = ["2024-01-01", "2024-04-15", "2024-05-01", "2024-11-09"]
    df = _build_synthetic_year_df(2024, holidays_2024)
    assert len(df) == 366  # leap year fully covered

    _, scored = router_obj.train_leave_model(df)
    recs = router_obj.recommend_leave_days(scored, leave_entitlement=18)

    assert len(recs) == 18
    assert not recs["is_holiday"].any()
    assert not recs["weekday"].isin([5, 6]).any()
    rec_dates = {d.date() for d in recs["date"]}
    for h in holidays_2024:
        assert date.fromisoformat(h) not in rec_dates


def test_bridge_day_prioritized_and_high_workload_penalized() -> None:
    router_obj = RecommendLeavePlanRouter()
    # 2026-04-30 is Thursday (Visak Bochea) -> Friday 2026-05-01 is Labor Day ->
    # pick a Thursday holiday 2026-06-18 (Queen Mother's Birthday) => Friday 2026-06-19 is a bridge day!
    holidays_2026 = ["2026-01-01", "2026-06-18"]
    # Put heavy team workload on another bridge day 2026-01-02 (Friday after Thu Jan 1)
    df = _build_synthetic_year_df(
        2026,
        holidays_2026,
        workload_by_date={"2026-01-02": 6},  # 60% of team already away!
        total_team=10,
    )

    bridge_june = df.loc[df["date"] == pd.Timestamp("2026-06-19")].iloc[0]
    assert bool(bridge_june["bridge_holiday"]) is True
    assert int(bridge_june["long_weekend_gain"]) == 4  # Thu hol + Fri bridge + Sat + Sun

    _, scored = router_obj.train_leave_model(df)
    score_june = float(scored.loc[scored["date"] == pd.Timestamp("2026-06-19"), "predicted_score"].iloc[0])
    score_jan_overloaded = float(scored.loc[scored["date"] == pd.Timestamp("2026-01-02"), "predicted_score"].iloc[0])

    # Uncongested June bridge day must strongly outrank overloaded Jan bridge day
    assert score_june > score_jan_overloaded

    recs = router_obj.recommend_leave_days(scored, leave_entitlement=10)
    formatted = router_obj.format_recommendations_for_response(recs)
    assert len(formatted) == 10
    assert date(2026, 6, 19) in {row["leave_date"] for row in formatted}
    assert set(formatted[0].keys()) == {
        "leave_date",
        "bridge_holiday",
        "team_workload",
        "preference_score",
        "predicted_score",
    }
