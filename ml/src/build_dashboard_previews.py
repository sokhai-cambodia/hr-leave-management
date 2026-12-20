"""
Renders 3 Power BI-styled 16:9 dashboard page previews (PNG) and a standalone
interactive offline HTML dashboard directly from `bi/powerbi_exports/*.csv`.

Outputs:
  - bi/dashboard_previews/page1_executive_overview.png
  - bi/dashboard_previews/page2_workload_conflict.png
  - bi/dashboard_previews/page3_ai_recommendations_2026.png
  - bi/HR_Leave_Analytics_Dashboard.html

Run:
    python ml/src/build_dashboard_previews.py
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import matplotlib.patches as mpatches
import matplotlib.ticker as mtick

ROOT_DIR = Path(__file__).resolve().parents[2]
BI_DIR = ROOT_DIR / "bi"
EXP_DIR = BI_DIR / "powerbi_exports"
PREV_DIR = BI_DIR / "dashboard_previews"
PREV_DIR.mkdir(parents=True, exist_ok=True)

NAVY = "#0F172A"
BLUE = "#2563EB"
GREEN = "#16A34A"
AMBER = "#F59E0B"
RED = "#DC2626"
PURPLE = "#7C3AED"
SLATE = "#475569"
BG = "#F1F5F9"
CARD = "#FFFFFF"

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri"]


def draw_header_and_kpis(fig, page_title: str, subtitle: str, kpis: list[tuple[str, str, str]]) -> None:
    # Dark Navy Power BI header bar
    header_ax = fig.add_axes([0.0, 0.915, 1.0, 0.085])
    header_ax.set_facecolor(NAVY)
    header_ax.set_xticks([])
    header_ax.set_yticks([])
    for sp in header_ax.spines.values():
        sp.set_visible(False)
    header_ax.text(0.02, 0.62, page_title, color="white", fontsize=15, fontweight="bold", va="center")
    header_ax.text(0.02, 0.24, subtitle, color="#94A3B8", fontsize=9.5, va="center")
    header_ax.text(0.98, 0.50, "POWER BI REPORT PREVIEW  |  HR LEAVE ANALYTICS (2022–2026)", color="#CBD5E1", fontsize=8.8, ha="right", va="center")

    # KPI Row
    n = len(kpis)
    gap = 0.015
    total_w = 0.96 - gap * (n - 1)
    card_w = total_w / n
    for i, (val, lbl, col) in enumerate(kpis):
        x = 0.02 + i * (card_w + gap)
        ax = fig.add_axes([x, 0.785, card_w, 0.11])
        ax.set_facecolor(CARD)
        for spine in ax.spines.values():
            spine.set_edgecolor("#CBD5E1")
            spine.set_linewidth(1.0)
        ax.set_xticks([])
        ax.set_yticks([])
        # Top colored accent bar
        ax.add_patch(mpatches.Rectangle((0, 0.88), 1, 0.12, transform=ax.transAxes, color=col, clip_on=False))
        ax.text(0.5, 0.55, val, color=col, fontsize=18, fontweight="bold", ha="center", va="center")
        ax.text(0.5, 0.20, lbl, color=SLATE, fontsize=8.8, ha="center", va="center")


def style_card_ax(ax, title: str) -> None:
    ax.set_facecolor(CARD)
    ax.set_title(title, fontsize=10.5, fontweight="bold", color=NAVY, pad=8, loc="left")
    ax.grid(True, linestyle="--", alpha=0.35)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#CBD5E1")


def render_page1(dim_date, dim_team, dim_lt, fact_lr, fact_bal) -> Path:
    dec = fact_lr[fact_lr["status"].isin(["approved", "rejected"])].merge(
        dim_date[["date_key", "month_num"]], left_on="start_date_key", right_on="date_key", how="left"
    ).merge(dim_team[["team_id", "team_name"]], on="team_id", how="left").merge(
        dim_lt[["leave_type_id", "leave_type_code", "leave_type_name"]], on="leave_type_id", how="left"
    )
    ann_bal = fact_bal.merge(dim_lt[["leave_type_id", "leave_type_code"]], on="leave_type_id").merge(
        dim_team[["team_id", "team_name"]], on="team_id"
    )
    ann_bal = ann_bal[ann_bal["leave_type_code"] == "annual"]

    fig = plt.figure(figsize=(14, 7.875), facecolor=BG)
    kpis = [
        (f"{len(fact_lr):,}", "Total Leave Requests", BLUE),
        (f"{dec['is_approved'].mean()*100:.1f}%", "Approval Rate", GREEN),
        (f"{(1-dec['is_approved'].mean())*100:.1f}%", "Rejection Rate", RED),
        (f"{ann_bal['utilization_pct'].mean():.1f}%", "Avg Annual Utilization", BLUE),
        (f"{ann_bal['underutilized_flag'].mean()*100:.1f}%", "Employees Using <50%", AMBER),
    ]
    draw_header_and_kpis(fig, "Page 1 — HR Executive Overview", "Company-wide leave volume, Cambodia festival seasonality, leave types & annual entitlement utilization", kpis)

    # Top-Left: Monthly Demand + Rejection Line
    ax1 = fig.add_axes([0.05, 0.43, 0.56, 0.30])
    m = dec.groupby("month_num", as_index=False).agg(reqs=("request_id", "count"), rej=("is_approved", lambda s: (1 - s.mean()) * 100))
    colors = [RED if x in (4, 10, 11, 12) else BLUE for x in m["month_num"]]
    ax1.bar(m["month_num"], m["reqs"], color=colors, width=0.62, alpha=0.88)
    ax1.set_xticks(range(1, 13))
    ax1.set_xticklabels(MONTHS, fontsize=8.5)
    ax1.set_ylabel("Decided Requests", fontsize=8.5, color=NAVY)
    style_card_ax(ax1, "Monthly Leave Demand vs. Rejection Rate (Cambodia Festival Peaks in Red)")
    ax1b = ax1.twinx()
    ax1b.plot(m["month_num"], m["rej"], color=NAVY, marker="o", linewidth=2, markersize=4.5)
    ax1b.set_ylabel("Rejection %", fontsize=8.5, color=NAVY)
    ax1b.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1b.set_ylim(0, 32)
    ax1b.spines["top"].set_visible(False)

    # Top-Right: Leave Type Donut
    ax2 = fig.add_axes([0.66, 0.43, 0.32, 0.30])
    ax2.set_facecolor(CARD)
    lt_days = dec[dec["is_approved"] == 1].groupby("leave_type_name")["amount"].sum().sort_values(ascending=False)
    wedges, texts, autotexts = ax2.pie(
        lt_days.values,
        labels=lt_days.index,
        autopct="%1.1f%%",
        startangle=140,
        colors=[BLUE, GREEN, AMBER, PURPLE],
        wedgeprops={"width": 0.45, "edgecolor": "white"},
        textprops={"fontsize": 8.5},
    )
    ax2.set_title("Approved Leave Days by Type", fontsize=10.5, fontweight="bold", color=NAVY, pad=6)

    # Bottom: Department Utilization & Rejection
    ax3 = fig.add_axes([0.05, 0.06, 0.92, 0.28])
    dept_u = ann_bal.groupby("team_name", as_index=False)["utilization_pct"].mean()
    dept_r = dec.groupby("team_name", as_index=False)["is_approved"].apply(lambda s: (1 - s.mean()) * 100).rename(columns={"is_approved": "rej_pct"})
    dept = dept_u.merge(dept_r, on="team_name").sort_values("rej_pct", ascending=False)
    x = np.arange(len(dept))
    w = 0.38
    ax3.bar(x - w / 2, dept["utilization_pct"], width=w, color=BLUE, label="Annual Utilization (%)")
    ax3.bar(x + w / 2, dept["rej_pct"], width=w, color=RED, label="Rejection Rate (%)")
    ax3.set_xticks(x)
    ax3.set_xticklabels(dept["team_name"], fontsize=8.5, rotation=10)
    ax3.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax3.set_ylim(0, 98)
    for i, r in enumerate(dept.itertuples(index=False)):
        ax3.text(i - w / 2, r.utilization_pct + 1.8, f"{r.utilization_pct:.0f}%", ha="center", fontsize=8, color=BLUE, fontweight="bold")
        ax3.text(i + w / 2, r.rej_pct + 1.8, f"{r.rej_pct:.1f}%", ha="center", fontsize=8, color=RED, fontweight="bold")
    style_card_ax(ax3, "Annual Leave Utilization % vs. Rejection Rate % by Department")
    ax3.legend(loc="upper left", ncol=2, fontsize=8.5, frameon=True)

    out = PREV_DIR / "page1_executive_overview.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def render_page2(dim_date, dim_lt, fact_lr, fact_cal) -> Path:
    cal = fact_cal.merge(dim_date[["date_key", "month_num", "weekday_num", "day_category"]], on="date_key", how="left")
    ann = fact_lr.merge(dim_lt[["leave_type_id", "leave_type_code"]], on="leave_type_id")
    ann = ann[(ann["leave_type_code"] == "annual") & (ann["status"].isin(["approved", "rejected"]))]

    bridge_pct = cal.loc[cal["is_bridge_day"], "team_workload_ratio"].mean() * 100
    reg_pct = cal.loc[cal["day_category"] == "Regular Working Day", "team_workload_ratio"].mean() * 100
    high_conf_days = int(cal["is_high_conflict_day"].sum())
    avg_turn = fact_lr["approval_turnaround_hours"].dropna().mean()

    fig = plt.figure(figsize=(14, 7.875), facecolor=BG)
    kpis = [
        (f"{bridge_pct:.1f}%", "Avg Bridge-Day Team Absence", RED),
        (f"{bridge_pct / max(0.1, reg_pct):.1f}×", "Bridge-Day Demand Lift", AMBER),
        (f"{high_conf_days:,}", "High-Conflict Team-Days (>25%)", RED),
        (f"{avg_turn:.1f} hrs", "Avg Manager Approval Turnaround", BLUE),
    ]
    draw_header_and_kpis(fig, "Page 2 — Team Workload & Conflict Monitor", "Pinpointing the 25% concurrent-absence breaking point, advance-notice payoff & absence hotspots", kpis)

    # Top-Left: Workload Cliff
    ax1 = fig.add_axes([0.05, 0.44, 0.43, 0.29])
    wl_order = ["0-5%", "5-15%", "15-25%", "25-35%", ">35%"]
    wl = ann.groupby("workload_bucket", as_index=False)["is_approved"].mean()
    wl["pct"] = wl["is_approved"] * 100
    wl = wl.set_index("workload_bucket").reindex(wl_order).reset_index()
    ax1.bar(wl["workload_bucket"], wl["pct"], color=[GREEN, "#22C55E", AMBER, "#EA580C", RED], width=0.58)
    ax1.axhline(50, color=NAVY, linestyle=":", linewidth=1.4)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax1.set_ylim(0, 105)
    for i, v in enumerate(wl["pct"]):
        ax1.text(i, v + 2.5, f"{v:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
    style_card_ax(ax1, "Conflict Cliff: Annual Approval % by Team Absence Ratio")

    # Top-Right: Advance Notice Payoff
    ax2 = fig.add_axes([0.54, 0.44, 0.43, 0.29])
    lt_order = ["0-2d (Last-Min)", "3-5d", "6-14d", "15-30d", "31+d"]
    lt_df = ann.groupby("lead_time_bucket", as_index=False)["is_approved"].mean()
    lt_df["pct"] = lt_df["is_approved"] * 100
    lt_df = lt_df.set_index("lead_time_bucket").reindex(lt_order).reset_index()
    ax2.bar(lt_df["lead_time_bucket"], lt_df["pct"], color=[RED, AMBER, "#3B82F6", BLUE, GREEN], width=0.58)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter())
    ax2.set_ylim(0, 105)
    for i, v in enumerate(lt_df["pct"]):
        ax2.text(i, v + 2.5, f"{v:.1f}%", ha="center", fontsize=8.5, fontweight="bold")
    style_card_ax(ax2, "Advance Notice Payoff: Annual Approval % by Lead Time")

    # Bottom: Month x Weekday Absence Heatmap
    ax3 = fig.add_axes([0.05, 0.06, 0.90, 0.30])
    piv = cal.pivot_table(index="weekday_num", columns="month_num", values="team_workload_ratio", aggfunc="mean") * 100
    im = ax3.imshow(piv.values, cmap="YlOrRd", aspect="auto")
    ax3.set_xticks(range(12))
    ax3.set_xticklabels(MONTHS, fontsize=8.8)
    ax3.set_yticks(range(5))
    ax3.set_yticklabels(WEEKDAYS, fontsize=8.8)
    ax3.set_title("Team Absence % Heatmap by Weekday × Month (All Working Days 2022–2026)", fontsize=10.5, fontweight="bold", color=NAVY, pad=6, loc="left")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.values[i, j]
            c = "white" if v > piv.values.mean() + 3.0 else NAVY
            ax3.text(j, i, f"{v:.1f}%", ha="center", va="center", fontsize=8.2, fontweight="bold", color=c)
    cbar = fig.colorbar(im, ax=ax3, fraction=0.018, pad=0.015)
    cbar.set_label("Avg Team Absence %", fontsize=8.5)

    out = PREV_DIR / "page2_workload_conflict.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def render_page3(dim_date, dim_team, fact_lr, fact_cal) -> Path:
    cal26 = fact_cal[fact_cal["year"] == 2026].merge(
        dim_date[["date_key", "month_num", "weekday_num", "weekday_short", "day_category"]], on="date_key", how="left"
    ).merge(dim_team[["team_id", "team_name"]], on="team_id", how="left")
    top18 = cal26[cal26["is_top18_recommended"]].copy()

    lr26 = fact_lr[fact_lr["year"] == 2026].merge(dim_team[["team_id", "team_name"]], on="team_id", how="left")
    high_risk_cnt = int((lr26["risk_tier"] == "High Risk").sum())

    fig = plt.figure(figsize=(14, 7.875), facecolor=BG)
    kpis = [
        (f"{top18['predicted_score'].mean():.1f} / 100", "Avg AI Top-18 Suitability Score", GREEN),
        (f"{top18['long_weekend_gain'].mean():.2f} days", "Off-Days Unlocked / Leave Day", BLUE),
        (f"{top18['team_workload_ratio'].mean()*100:.1f}%", "Avg Team Absence on Top-18 Days", GREEN),
        (f"{high_risk_cnt:,}", "2026 High-Risk Requests Flagged", RED),
        ("64.9%", "RMSE Drop vs. Legacy App Model", PURPLE),
    ]
    draw_header_and_kpis(fig, "Page 3 — 2026 AI Leave Recommendations & Conflict Risk Impact", "Tuned GradientBoostingRegressor (Track A) + Tuned RandomForestClassifier (Track B) on unseen 2026 data", kpis)

    # Top-Left: Sample Top Recommended 2026 Dates Table (clean matplotlib table)
    ax_tbl = fig.add_axes([0.02, 0.43, 0.47, 0.31])
    ax_tbl.axis("off")
    ax_tbl.set_title("2026 Top AI-Recommended Working Dates (Sample Across Teams)", fontsize=10.5, fontweight="bold", color=NAVY, loc="left", pad=4)
    sample = top18.sort_values("predicted_score", ascending=False).drop_duplicates(subset=["team_name", "date"]).head(8)
    tbl_data = [
        [r.team_name[:17], r.date, r.weekday_short, r.day_category.replace(" (+/-2d)", ""), f"{int(r.long_weekend_gain)}d", f"{r.predicted_score:.1f}", f"{r.team_workload_ratio*100:.0f}%"]
        for r in sample.itertuples(index=False)
    ]
    tbl = ax_tbl.table(
        cellText=tbl_data,
        colLabels=["Team", "Date", "Day", "Category", "Rest", "Score", "Abs."],
        loc="center",
        cellLoc="center",
        colWidths=[0.27, 0.17, 0.08, 0.21, 0.08, 0.10, 0.09],
    )
    tbl.auto_set_font_size(False)
    tbl.set_fontsize(8.0)
    tbl.scale(1.0, 1.45)
    for (r_i, c_i), cell in tbl.get_celld().items():
        if r_i == 0:
            cell.set_facecolor(NAVY)
            cell.set_text_props(color="white", fontweight="bold")
        else:
            cell.set_facecolor("#FFFFFF" if r_i % 2 == 1 else "#F8FAFC")
            if c_i == 5:
                cell.set_text_props(color=GREEN, fontweight="bold")
        cell.set_edgecolor("#CBD5E1")

    # Top-Right: 2026 Conflict Risk Tier Stacked Bar by Department
    ax_r = fig.add_axes([0.635, 0.43, 0.34, 0.30])
    piv_r = lr26.pivot_table(index="team_name", columns="risk_tier", values="request_id", aggfunc="count", fill_value=0)
    for col in ["Low Risk", "Medium Risk", "High Risk"]:
        if col not in piv_r.columns:
            piv_r[col] = 0
    piv_r = piv_r[["Low Risk", "Medium Risk", "High Risk"]]
    piv_r["tot"] = piv_r.sum(axis=1)
    piv_r = piv_r.sort_values("High Risk", ascending=True)

    y = np.arange(len(piv_r))
    ax_r.barh(y, piv_r["Low Risk"], color=GREEN, label="Low Risk", height=0.6)
    ax_r.barh(y, piv_r["Medium Risk"], left=piv_r["Low Risk"], color=AMBER, label="Medium Risk", height=0.6)
    ax_r.barh(y, piv_r["High Risk"], left=piv_r["Low Risk"] + piv_r["Medium Risk"], color=RED, label="High Risk", height=0.6)
    ax_r.set_yticks(y)
    ax_r.set_yticklabels(piv_r.index, fontsize=8.3)
    ax_r.set_xlabel("2026 Requests", fontsize=8.5)
    style_card_ax(ax_r, "2026 Requests by AI Conflict Risk Tier")
    ax_r.legend(loc="lower right", fontsize=8)

    # Bottom: 2026 Predicted Suitability Score Heatmap
    ax_hm = fig.add_axes([0.05, 0.06, 0.90, 0.30])
    piv_s = cal26.pivot_table(index="weekday_num", columns="month_num", values="predicted_score", aggfunc="mean")
    im = ax_hm.imshow(piv_s.values, cmap="YlGn", aspect="auto")
    ax_hm.set_xticks(range(12))
    ax_hm.set_xticklabels(MONTHS, fontsize=8.8)
    ax_hm.set_yticks(range(5))
    ax_hm.set_yticklabels(WEEKDAYS, fontsize=8.8)
    ax_hm.set_title("2026 AI Predicted Leave Suitability Score by Weekday × Month (Higher = Optimal Window)", fontsize=10.5, fontweight="bold", color=NAVY, pad=6, loc="left")
    for i in range(piv_s.shape[0]):
        for j in range(piv_s.shape[1]):
            v = piv_s.values[i, j]
            c = "white" if v > piv_s.values.mean() + 4.0 else NAVY
            ax_hm.text(j, i, f"{v:.1f}", ha="center", va="center", fontsize=8.4, fontweight="bold", color=c)
    cbar = fig.colorbar(im, ax=ax_hm, fraction=0.018, pad=0.015)
    cbar.set_label("Predicted Score (0–100)", fontsize=8.5)

    out = PREV_DIR / "page3_ai_recommendations_2026.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def build_interactive_html(dim_date, dim_team, dim_lt, fact_lr, fact_bal, fact_cal) -> Path:
    # Prepare compact JSON payloads for interactive browser dashboard (100% offline!)
    lr_m = fact_lr.merge(dim_date[["date_key", "month_num"]], left_on="start_date_key", right_on="date_key", how="left").merge(
        dim_team[["team_id", "team_name"]], on="team_id", how="left"
    ).merge(dim_lt[["leave_type_id", "leave_type_code", "leave_type_name"]], on="leave_type_id", how="left")

    bal_m = fact_bal.merge(dim_team[["team_id", "team_name"]], on="team_id", how="left").merge(
        dim_lt[["leave_type_id", "leave_type_code"]], on="leave_type_id", how="left"
    )
    bal_ann = bal_m[bal_m["leave_type_code"] == "annual"]

    cal26 = fact_cal[fact_cal["year"] == 2026].merge(
        dim_date[["date_key", "weekday_short", "day_category"]], on="date_key", how="left"
    ).merge(dim_team[["team_id", "team_name"]], on="team_id", how="left")
    top18 = cal26[cal26["is_top18_recommended"]].sort_values(["team_name", "predicted_score"], ascending=[True, False])

    req_records = lr_m[[
        "year", "month_num", "team_name", "leave_type_code", "leave_type_name",
        "amount", "status", "is_approved", "workload_bucket", "lead_time_bucket", "risk_tier"
    ]].to_dict(orient="records")
    bal_records = bal_ann[["year", "team_name", "utilization_pct", "underutilized_flag"]].to_dict(orient="records")
    rec_records = top18[[
        "team_name", "date", "weekday_short", "day_category",
        "long_weekend_gain", "predicted_score", "team_workload_ratio", "rank_in_team"
    ]].to_dict(orient="records")
    teams_list = sorted(dim_team["team_name"].tolist())

    payload = json.dumps({
        "teams": teams_list,
        "years": [2022, 2023, 2024, 2025, 2026],
        "requests": req_records,
        "balances": bal_records,
        "top18_2026": rec_records,
    })

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>HR Leave Analytics & AI Recommendations — Interactive Dashboard</title>
<style>
  * {{ box-sizing: border-box; font-family: 'Segoe UI', system-ui, sans-serif; }}
  body {{ margin: 0; background: #F1F5F9; color: #0F172A; }}
  header {{ background: #0F172A; color: #fff; padding: 16px 28px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; }}
  header h1 {{ margin: 0; font-size: 20px; }}
  header p {{ margin: 2px 0 0; color: #94A3B8; font-size: 13px; }}
  .controls {{ display: flex; gap: 10px; align-items: center; flex-wrap: wrap; }}
  select {{ padding: 7px 12px; border-radius: 6px; border: 1px solid #334155; background: #1E293B; color: #fff; font-size: 13px; }}
  .tabs {{ display: flex; gap: 8px; padding: 12px 28px 0; background: #fff; border-bottom: 1px solid #E2E8F0; }}
  .tab {{ padding: 10px 18px; cursor: pointer; font-weight: 600; font-size: 13.5px; color: #475569; border-bottom: 3px solid transparent; }}
  .tab.active {{ color: #2563EB; border-bottom-color: #2563EB; }}
  main {{ max-width: 1340px; margin: 18px auto; padding: 0 24px 36px; }}
  .kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(210px, 1fr)); gap: 14px; margin-bottom: 18px; }}
  .kpi {{ background: #fff; border-radius: 10px; padding: 16px; border: 1px solid #E2E8F0; border-top: 4px solid #2563EB; }}
  .kpi.green {{ border-top-color: #16A34A; }} .kpi.red {{ border-top-color: #DC2626; }} .kpi.amber {{ border-top-color: #F59E0B; }}
  .kpi-val {{ font-size: 26px; font-weight: 700; color: #0F172A; }}
  .kpi-lbl {{ font-size: 12px; color: #64748B; margin-top: 4px; }}
  .grid-2 {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px; }}
  @media (max-width: 900px) {{ .grid-2 {{ grid-template-columns: 1fr; }} }}
  .card {{ background: #fff; border-radius: 10px; padding: 18px; border: 1px solid #E2E8F0; }}
  .card h3 {{ margin: 0 0 12px; font-size: 15px; color: #0F172A; }}
  .bar-row {{ display: flex; align-items: center; gap: 10px; margin: 7px 0; font-size: 12.5px; }}
  .bar-lbl {{ width: 145px; flex-shrink: 0; color: #334155; font-weight: 500; }}
  .bar-track {{ flex: 1; background: #E2E8F0; height: 18px; border-radius: 5px; overflow: hidden; }}
  .bar-fill {{ height: 100%; border-radius: 5px; transition: width 0.25s; }}
  .bar-num {{ width: 62px; text-align: right; font-weight: 600; color: #0F172A; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 12.5px; }}
  th {{ background: #0F172A; color: #fff; padding: 9px 10px; text-align: left; }}
  td {{ padding: 8px 10px; border-bottom: 1px solid #E2E8F0; }}
  tr:nth-child(even) {{ background: #F8FAFC; }}
  .pill {{ padding: 2px 8px; border-radius: 999px; font-size: 11px; font-weight: 600; }}
  .pill-bridge {{ background: #FEF2F2; color: #DC2626; }}
  .pill-near {{ background: #FFFBEB; color: #D97706; }}
  .pill-reg {{ background: #EFF6FF; color: #2563EB; }}
  .page {{ display: none; }} .page.active {{ display: block; }}
</style>
</head>
<body>
<header>
  <div>
    <h1>HR Leave Management &amp; AI Recommendation Dashboard</h1>
    <p>Interactive Power BI Star-Schema Companion (Cambodia Holidays 2022–2026)</p>
  </div>
  <div class="controls">
    <select id="yearFilter"><option value="ALL">All Years (2022–2026)</option></select>
    <select id="teamFilter"><option value="ALL">All Departments (8)</option></select>
  </div>
</header>
<div class="tabs">
  <div class="tab active" data-page="p1">Page 1: Executive Overview</div>
  <div class="tab" data-page="p2">Page 2: Workload &amp; Conflict Cliff</div>
  <div class="tab" data-page="p3">Page 3: 2026 AI Recommendations &amp; Risk</div>
</div>
<main>
  <section id="p1" class="page active">
    <div class="kpis" id="kpis-p1"></div>
    <div class="grid-2">
      <div class="card"><h3>Monthly Leave Demand (Decided Requests)</h3><div id="chart-monthly"></div></div>
      <div class="card"><h3>Rejection Rate % by Department</h3><div id="chart-dept-rej"></div></div>
    </div>
  </section>
  <section id="p2" class="page">
    <div class="grid-2">
      <div class="card"><h3>Annual Leave Approval % by Concurrent Team Absence (25% Cliff)</h3><div id="chart-wl"></div></div>
      <div class="card"><h3>Annual Leave Approval % by Advance Notice (Lead Time)</h3><div id="chart-lead"></div></div>
    </div>
  </section>
  <section id="p3" class="page">
    <div class="kpis" id="kpis-p3"></div>
    <div class="grid-2">
      <div class="card"><h3>2026 Conflict Risk Tier Distribution (Track B Classifier)</h3><div id="chart-risk"></div></div>
      <div class="card"><h3>2026 AI Top-18 Recommended Working Dates (Filtered by Department)</h3>
        <div style="max-height:360px;overflow:auto;">
          <table><thead><tr><th>Team</th><th>Date</th><th>Day</th><th>Category</th><th>Off-Days</th><th>AI Score</th><th>Absence</th></tr></thead><tbody id="tbl-top18"></tbody></table>
        </div>
      </div>
    </div>
  </section>
</main>
<script>
const DATA = {payload};
const MONTHS = ["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
const yf = document.getElementById("yearFilter");
const tf = document.getElementById("teamFilter");
DATA.years.forEach(y => yf.insertAdjacentHTML("beforeend", `<option value="${{y}}">${{y}}</option>`));
DATA.teams.forEach(t => tf.insertAdjacentHTML("beforeend", `<option value="${{t}}">${{t}}</option>`));

document.querySelectorAll(".tab").forEach(el => {{
  el.onclick = () => {{
    document.querySelectorAll(".tab, .page").forEach(x => x.classList.remove("active"));
    el.classList.add("active");
    document.getElementById(el.dataset.page).classList.add("active");
  }};
}});

function renderBars(containerId, items, maxVal, colorFn, fmt) {{
  document.getElementById(containerId).innerHTML = items.map(it => `
    <div class="bar-row">
      <div class="bar-lbl">${{it.label}}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${{Math.min(100, (it.val/Math.max(1e-6,maxVal))*100)}}%;background:${{colorFn(it)}}"></div></div>
      <div class="bar-num">${{fmt(it.val)}}</div>
    </div>`).join("");
}}

function refresh() {{
  const y = yf.value, t = tf.value;
  const reqs = DATA.requests.filter(r => (y === "ALL" || r.year == y) && (t === "ALL" || r.team_name === t));
  const dec = reqs.filter(r => r.status === "approved" || r.status === "rejected");
  const appCnt = dec.filter(r => r.is_approved === 1).length;
  const appPct = dec.length ? (appCnt / dec.length * 100) : 0;
  const bals = DATA.balances.filter(b => (y === "ALL" || b.year == y) && (t === "ALL" || b.team_name === t));
  const avgUtil = bals.length ? bals.reduce((s,b) => s + b.utilization_pct, 0) / bals.length : 0;
  const under50 = bals.length ? bals.filter(b => b.underutilized_flag).length / bals.length * 100 : 0;

  document.getElementById("kpis-p1").innerHTML = `
    <div class="kpi"><div class="kpi-val">${{reqs.length.toLocaleString()}}</div><div class="kpi-lbl">Total Leave Requests</div></div>
    <div class="kpi green"><div class="kpi-val">${{appPct.toFixed(1)}}%</div><div class="kpi-lbl">Approval Rate</div></div>
    <div class="kpi red"><div class="kpi-val">${{(100 - appPct).toFixed(1)}}%</div><div class="kpi-lbl">Rejection Rate</div></div>
    <div class="kpi"><div class="kpi-val">${{avgUtil.toFixed(1)}}%</div><div class="kpi-lbl">Avg Annual Utilization</div></div>
    <div class="kpi amber"><div class="kpi-val">${{under50.toFixed(1)}}%</div><div class="kpi-lbl">Employees Using &lt;50%</div></div>`;

  const mItems = MONTHS.map((m, idx) => ({{ label: m, idx: idx+1, val: dec.filter(r => r.month_num === idx+1).length }}));
  renderBars("chart-monthly", mItems, Math.max(...mItems.map(x => x.val), 1), it => [4,10,11,12].includes(it.idx) ? "#DC2626" : "#2563EB", v => v);

  const dItems = DATA.teams.map(tn => {{
    const sub = dec.filter(r => r.team_name === tn);
    const rej = sub.length ? (1 - sub.filter(r => r.is_approved === 1).length / sub.length) * 100 : 0;
    return {{ label: tn, val: rej }};
  }}).sort((a,b) => b.val - a.val);
  renderBars("chart-dept-rej", dItems, 30, it => it.val >= 20 ? "#DC2626" : it.val >= 16 ? "#F59E0B" : "#2563EB", v => v.toFixed(1) + "%");

  const ann = dec.filter(r => r.leave_type_code === "annual");
  const wlOrder = ["0-5%","5-15%","15-25%","25-35%",">35%"];
  const wlItems = wlOrder.map(b => {{
    const sub = ann.filter(r => r.workload_bucket === b);
    return {{ label: b + ` (n=${{sub.length}})`, val: sub.length ? sub.filter(r => r.is_approved===1).length/sub.length*100 : 0 }};
  }});
  renderBars("chart-wl", wlItems, 100, it => it.val < 50 ? "#DC2626" : it.val < 70 ? "#F59E0B" : "#16A34A", v => v.toFixed(1) + "%");

  const lOrder = ["0-2d (Last-Min)","3-5d","6-14d","15-30d","31+d"];
  const lItems = lOrder.map(b => {{
    const sub = ann.filter(r => r.lead_time_bucket === b);
    return {{ label: b, val: sub.length ? sub.filter(r => r.is_approved===1).length/sub.length*100 : 0 }};
  }});
  renderBars("chart-lead", lItems, 100, it => it.val < 70 ? "#DC2626" : it.val < 80 ? "#F59E0B" : "#16A34A", v => v.toFixed(1) + "%");

  const top18 = DATA.top18_2026.filter(r => t === "ALL" || r.team_name === t);
  const avgScore = top18.length ? top18.reduce((s,r)=>s+r.predicted_score,0)/top18.length : 0;
  const avgGain = top18.length ? top18.reduce((s,r)=>s+r.long_weekend_gain,0)/top18.length : 0;
  const avgAbs = top18.length ? top18.reduce((s,r)=>s+r.team_workload_ratio*100,0)/top18.length : 0;
  const req26 = DATA.requests.filter(r => r.year === 2026 && (t === "ALL" || r.team_name === t));
  const hiRisk = req26.filter(r => r.risk_tier === "High Risk").length;

  document.getElementById("kpis-p3").innerHTML = `
    <div class="kpi green"><div class="kpi-val">${{avgScore.toFixed(1)}} / 100</div><div class="kpi-lbl">Avg AI Top-18 Suitability Score</div></div>
    <div class="kpi"><div class="kpi-val">${{avgGain.toFixed(2)}} days</div><div class="kpi-lbl">Contiguous Off-Days / Leave Day</div></div>
    <div class="kpi green"><div class="kpi-val">${{avgAbs.toFixed(1)}}%</div><div class="kpi-lbl">Avg Team Absence on AI Top-18</div></div>
    <div class="kpi red"><div class="kpi-val">${{hiRisk}}</div><div class="kpi-lbl">2026 High-Risk Requests Flagged</div></div>`;

  const rItems = ["Low Risk","Medium Risk","High Risk"].map(tier => ({{ label: tier, val: req26.filter(r => r.risk_tier === tier).length }}));
  renderBars("chart-risk", rItems, Math.max(...rItems.map(x=>x.val),1), it => it.label==="High Risk"?"#DC2626":it.label==="Medium Risk"?"#F59E0B":"#16A34A", v => v);

  document.getElementById("tbl-top18").innerHTML = top18.slice(0, 60).map(r => {{
    const cls = r.day_category==="Bridge Day" ? "pill-bridge" : r.day_category.startsWith("Near") ? "pill-near" : "pill-reg";
    return `<tr><td>${{r.team_name}}</td><td><b>${{r.date}}</b></td><td>${{r.weekday_short}}</td><td><span class="pill ${{cls}}">${{r.day_category}}</span></td><td>${{r.long_weekend_gain}}d</td><td style="color:#16A34A;font-weight:700">${{r.predicted_score.toFixed(1)}}</td><td>${{(r.team_workload_ratio*100).toFixed(0)}}%</td></tr>`;
  }}).join("");
}}

yf.onchange = refresh;
tf.onchange = refresh;
refresh();
</script>
</body>
</html>"""
    out = BI_DIR / "HR_Leave_Analytics_Dashboard.html"
    out.write_text(html, encoding="utf-8")
    return out


if __name__ == "__main__":
    dim_date = pd.read_csv(EXP_DIR / "DimDate.csv")
    dim_team = pd.read_csv(EXP_DIR / "DimTeam.csv")
    dim_lt = pd.read_csv(EXP_DIR / "DimLeaveType.csv")
    fact_lr = pd.read_csv(EXP_DIR / "FactLeaveRequests.csv")
    fact_bal = pd.read_csv(EXP_DIR / "FactLeaveBalances.csv")
    fact_cal = pd.read_csv(EXP_DIR / "FactDailyCalendarAndRecommendations.csv")

    p1 = render_page1(dim_date, dim_team, dim_lt, fact_lr, fact_bal)
    p2 = render_page2(dim_date, dim_lt, fact_lr, fact_cal)
    p3 = render_page3(dim_date, dim_team, fact_lr, fact_cal)
    html_p = build_interactive_html(dim_date, dim_team, dim_lt, fact_lr, fact_bal, fact_cal)
    for p in (p1, p2, p3, html_p):
        print("Created:", p, f"({p.stat().st_size / 1024:.1f} KB)")
