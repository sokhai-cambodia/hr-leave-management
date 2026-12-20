import ast
from datetime import datetime
from typing import Any

import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException, Query
from sklearn.ensemble import GradientBoostingRegressor
from sqlmodel import func, select

from app.api.deps import CurrentUser, SessionDep
from app.leave_models.leave_balance_model import LeaveBalance
from app.leave_models.leave_plan_request_model import LeavePlanDetail, LeavePlanRequest
from app.leave_models.leave_policy_model import Policy
from app.leave_models.leave_request_model import LeaveRequest
from app.leave_models.leave_type_model import LeaveType
from app.leave_models.public_holiday_model import PublicHoliday
from app.models import LeaveRecommendations, User

RECOMMEND_FEATURE_COLS = [
    "day_of_year",
    "month",
    "weekday",
    "sin_day_of_year",
    "cos_day_of_year",
    "is_mon_or_fri",
    "bridge_holiday_int",
    "days_to_next_holiday",
    "days_since_prev_holiday",
    "inv_holiday_distance",
    "long_weekend_gain",
    "team_workload",
    "team_workload_ratio",
    "rolling_7d_workload_ratio",
]


class RecommendLeavePlanRouter:
    def __init__(self) -> None:
        self.router = APIRouter(
            prefix="/recommends",
            tags=["recommends"],
        )

        self.router.add_api_route(
            "/leave-plan",
            self.recommend_leave_plan,
            methods=["GET"],
            response_model=LeaveRecommendations,
        )

    # ---------------------------
    # Endpoint
    # ---------------------------
    def recommend_leave_plan(
        self,
        session: SessionDep,
        current_user: CurrentUser,
        year: int | None = Query(
            default=None,
            description="Year to generate leave recommendations",
        ),
    ) -> Any:
        """
        Generate AI-ranked working-day leave recommendations for the caller's
        remaining plannable leave balance.
        """
        target_year = year or datetime.now().year
        leave_type_id, leave_entitlement = self.get_leave_type_with_balance(
            session=session, current_user=current_user, year=target_year
        )
        data = self.generate_leave_data(
            session=session, current_user=current_user, year=target_year
        )
        _, scored_workdays = self.train_leave_model(data)
        recommendations = self.recommend_leave_days(
            scored_workdays, leave_entitlement=int(leave_entitlement)
        )
        response_list = self.format_recommendations_for_response(recommendations)

        return LeaveRecommendations(
            data=response_list,
            leave_type_id=leave_type_id,
            year=target_year,
        )

    # ---------------------------
    # Helper methods
    # ---------------------------
    def get_leave_type_with_balance(
        self, session: SessionDep, current_user: CurrentUser, year: int
    ) -> tuple[Any, float]:
        statement = select(LeaveType).where(
            (LeaveType.is_active == True) & (LeaveType.is_allow_plan == True)  # noqa: E712
        )
        leave_type = session.exec(statement).first()

        if not leave_type:
            raise HTTPException(
                status_code=404,
                detail="No leave type found that is allowed for leave planning.",
            )

        balance_statement = select(LeaveBalance).where(
            (LeaveBalance.leave_type_id == leave_type.id)
            & (LeaveBalance.owner_id == current_user.id)
            & (LeaveBalance.year == str(year))
        )
        leave_balance = session.exec(balance_statement).first()
        available_balance = leave_balance.available_balance if leave_balance else 0

        if available_balance <= 0:
            raise HTTPException(
                status_code=404,
                detail="No remaining leave balance available to create a leave plan.",
            )

        return leave_type.id, available_balance

    def format_recommendations_for_response(
        self, recommendations: pd.DataFrame
    ) -> list[dict[str, Any]]:
        """
        Convert a DataFrame of recommended leave days to a list of dicts
        matching the LeaveRecommendation Pydantic response model.
        """
        response_df = recommendations[
            [
                "date",
                "bridge_holiday",
                "team_workload",
                "preference_score",
                "predicted_score",
            ]
        ].copy()
        response_df["date"] = pd.to_datetime(response_df["date"]).dt.date
        response_df["bridge_holiday"] = response_df["bridge_holiday"].astype(bool)
        response_df["team_workload"] = response_df["team_workload"].astype(int)
        response_df["preference_score"] = (
            response_df["preference_score"].round().astype(int)
        )
        response_df["predicted_score"] = response_df["predicted_score"].round(4)
        response_df = response_df.rename(columns={"date": "leave_date"})
        return response_df.to_dict(orient="records")

    def get_holidays(
        self, data: pd.DataFrame, session: SessionDep, year: int
    ) -> pd.DataFrame:
        statement = select(PublicHoliday.date).where(
            PublicHoliday.date.like(f"{year}-%")
        )
        public_holidays = session.exec(statement).all()
        return self.apply_holiday_flags(data, public_holidays)

    @staticmethod
    def apply_holiday_flags(
        data: pd.DataFrame, public_holidays: list[str]
    ) -> pd.DataFrame:
        out = data.copy()
        holidays = pd.to_datetime(public_holidays) if public_holidays else pd.DatetimeIndex([])
        out["is_public_holiday"] = out["date"].isin(holidays)
        out["is_holiday"] = out["is_public_holiday"] | out["weekday"].isin([5, 6])
        return out

    @staticmethod
    def find_bridge_days_and_proximity(data: pd.DataFrame) -> pd.DataFrame:
        """
        Compute bridge_holiday, distance to nearest public holiday, and
        long_weekend_gain (contiguous off-days unlocked by taking this day).
        """
        out = data.sort_values("date").reset_index(drop=True)
        n = len(out)
        off = out["is_holiday"].to_numpy(dtype=bool)
        pub = out["is_public_holiday"].to_numpy(dtype=bool)

        bridge_day = np.zeros(n, dtype=bool)
        long_weekend_gain = np.ones(n, dtype=int)
        days_to_next = np.full(n, 60, dtype=int)
        days_since_prev = np.full(n, 60, dtype=int)

        pub_idx = np.where(pub)[0]
        for i in range(n):
            if len(pub_idx) > 0:
                next_h = pub_idx[pub_idx >= i]
                prev_h = pub_idx[pub_idx <= i]
                if len(next_h) > 0:
                    days_to_next[i] = min(60, int(next_h[0] - i))
                if len(prev_h) > 0:
                    days_since_prev[i] = min(60, int(i - prev_h[-1]))

            if not off[i]:
                if i > 0 and i < n - 1 and off[i - 1] and off[i + 1]:
                    bridge_day[i] = True
                left = 0
                j = i - 1
                while j >= 0 and off[j]:
                    left += 1
                    j -= 1
                right = 0
                j = i + 1
                while j < n and off[j]:
                    right += 1
                    j += 1
                long_weekend_gain[i] = 1 + left + right

        out["bridge_holiday"] = bridge_day
        out["bridge_holiday_int"] = bridge_day.astype(int)
        out["days_to_next_holiday"] = days_to_next
        out["days_since_prev_holiday"] = days_since_prev
        min_dist = np.minimum(days_to_next, days_since_prev)
        out["inv_holiday_distance"] = 1.0 / (1.0 + min_dist)
        out["long_weekend_gain"] = long_weekend_gain
        return out

    def get_total_team(self, session: SessionDep, current_user: CurrentUser) -> int:
        if not current_user.team_id:
            return 1
        statement = (
            select(func.count())
            .select_from(User)
            .where(User.team_id == current_user.team_id)
        )
        return max(1, int(session.exec(statement).one()))

    def get_team_workloads(
        self,
        data: pd.DataFrame,
        session: SessionDep,
        current_user: CurrentUser,
        year: int,
    ) -> tuple[pd.DataFrame, int]:
        total_team = self.get_total_team(session=session, current_user=current_user)
        out = data.copy()

        if not current_user.team_id:
            out["team_workload"] = 0
            out["team_workload_ratio"] = 0.0
            out["rolling_7d_workload_ratio"] = 0.0
            return out, total_team

        workload_counts: dict[pd.Timestamp, int] = {}

        # 1. Approved LeavePlanDetail dates for this team & year
        plan_stmt = (
            select(
                LeavePlanDetail.leave_date,
                func.count(LeavePlanDetail.id).label("total_leave_days"),
            )
            .join(
                LeavePlanRequest,
                LeavePlanDetail.leave_plan_id == LeavePlanRequest.id,
            )
            .where(
                (LeavePlanRequest.team_id == current_user.team_id)
                & (LeavePlanRequest.year == str(year))
                & (LeavePlanRequest.status == "approved")
            )
            .group_by(LeavePlanDetail.leave_date)
        )
        for date_obj, count in session.exec(plan_stmt).all():
            ts = pd.Timestamp(date_obj)
            workload_counts[ts] = workload_counts.get(ts, 0) + int(count)

        # 2. Approved single-range LeaveRequest spans for this team & year
        req_stmt = select(LeaveRequest.start_date, LeaveRequest.end_date).where(
            (LeaveRequest.team_id == current_user.team_id)
            & (LeaveRequest.year == str(year))
            & (LeaveRequest.status == "approved")
        )
        for start_d, end_d in session.exec(req_stmt).all():
            for d in pd.date_range(start_d, end_d, freq="D"):
                ts = pd.Timestamp(d)
                workload_counts[ts] = workload_counts.get(ts, 0) + 1

        out["team_workload"] = (
            out["date"].map(workload_counts).fillna(0).astype(int)
        )
        out["team_workload_ratio"] = out["team_workload"] / float(total_team)
        out["rolling_7d_workload_ratio"] = (
            out["team_workload_ratio"]
            .rolling(window=7, min_periods=1)
            .mean()
            .shift(1)
            .fillna(0.0)
        )
        return out, total_team

    def set_recommend_policy(
        self, data: pd.DataFrame, session: SessionDep, total_team: int
    ) -> pd.DataFrame:
        statement = select(Policy).where(Policy.is_active == True)  # noqa: E712
        policies = session.exec(statement).all()
        return self.apply_policies(data, policies, total_team=total_team)

    @staticmethod
    def apply_policies(
        data: pd.DataFrame, policies: list[Any], total_team: int
    ) -> pd.DataFrame:
        out = data.copy()
        out["preference_score"] = 0

        for p in policies:
            col = p.code
            if col not in out.columns:
                continue
            op = p.operation
            val: Any = p.value
            score = int(p.score or 0)

            try:
                if col == "team_workload" and isinstance(val, str) and val.endswith("%"):
                    val = total_team * float(val.strip("%")) / 100.0
                elif isinstance(val, str):
                    val = ast.literal_eval(val)
            except (ValueError, SyntaxError):
                pass

            if op == "in":
                mask = out[col].isin(val) if isinstance(val, list) else out[col] == val
            elif op == ">":
                mask = out[col] > float(val)
            elif op == "<":
                mask = out[col] < float(val)
            elif op == ">=":
                mask = out[col] >= float(val)
            elif op == "<=":
                mask = out[col] <= float(val)
            elif op == "==":
                mask = out[col] == val
            else:
                continue

            out.loc[mask, "preference_score"] += score
        return out

    @staticmethod
    def add_calendar_features(data: pd.DataFrame) -> pd.DataFrame:
        out = data.copy()
        out["month"] = out["date"].dt.month
        out["sin_day_of_year"] = np.sin(2.0 * np.pi * out["day_of_year"] / 365.25)
        out["cos_day_of_year"] = np.cos(2.0 * np.pi * out["day_of_year"] / 365.25)
        out["is_mon_or_fri"] = out["weekday"].isin([0, 4]).astype(int)
        return out

    def generate_leave_data(
        self, session: SessionDep, current_user: CurrentUser, year: int
    ) -> pd.DataFrame:
        days = pd.date_range(f"{year}-01-01", f"{year}-12-31", freq="D")
        data = pd.DataFrame(
            {
                "day_of_year": days.dayofyear,
                "date": days,
                "weekday": days.day_of_week,
                "team_workload": 0,
            }
        )
        data = self.get_holidays(data=data, session=session, year=year)
        data = self.find_bridge_days_and_proximity(data)
        data = self.add_calendar_features(data)
        data, total_team = self.get_team_workloads(
            data=data, session=session, current_user=current_user, year=year
        )
        data = self.set_recommend_policy(
            data=data, session=session, total_team=total_team
        )
        return data

    def train_leave_model(
        self, data: pd.DataFrame
    ) -> tuple[GradientBoostingRegressor, pd.DataFrame]:
        """
        Train the tuned GradientBoostingRegressor strictly on working days
        (`is_holiday == False`) using engineered calendar, holiday-proximity,
        and team-workload features.
        """
        workdays = data[~data["is_holiday"]].copy().reset_index(drop=True)
        if workdays.empty:
            return GradientBoostingRegressor(random_state=42), workdays

        X = workdays[RECOMMEND_FEATURE_COLS]
        # Combine active policy preference_score with continuous holiday-leverage
        # and workload tie-breaking signal so recommendations rank smoothly
        y = (
            workdays["preference_score"].astype(float)
            + 0.25 * (workdays["long_weekend_gain"] - 1)
            - 1.5 * workdays["team_workload_ratio"]
            - 0.5 * workdays["rolling_7d_workload_ratio"]
        )

        model = GradientBoostingRegressor(
            n_estimators=150,
            learning_rate=0.04,
            max_depth=3,
            min_samples_leaf=5,
            subsample=0.85,
            random_state=42,
        )
        model.fit(X, y)
        workdays["predicted_score"] = model.predict(X)
        return model, workdays

    @staticmethod
    def recommend_leave_days(
        data: pd.DataFrame, leave_entitlement: int = 18
    ) -> pd.DataFrame:
        """Select top-N working days by predicted_score, returned chronologically."""
        if data.empty or leave_entitlement <= 0:
            return data.iloc[0:0].copy()

        candidates = data[~data["is_holiday"]].copy() if "is_holiday" in data.columns else data.copy()
        n_select = min(int(leave_entitlement), len(candidates))
        top_days = candidates.nlargest(n_select, "predicted_score")
        return top_days.sort_values("day_of_year").reset_index(drop=True)


router = RecommendLeavePlanRouter().router
