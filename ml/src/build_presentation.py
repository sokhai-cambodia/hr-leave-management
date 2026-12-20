"""
Generates a clean 14-slide 16:9 executive PowerPoint presentation covering
all 14 Steps of the HR Leave Management & AI Recommendation Final Project.

Output:
    docs/HR_Leave_Final_Project_Presentation.pptx

Run:
    python ml/src/build_presentation.py
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

ROOT_DIR = Path(__file__).resolve().parents[2]
FIG_DIR = ROOT_DIR / "ml" / "figures"
OUT_PATH = ROOT_DIR / "docs" / "HR_Leave_Final_Project_Presentation.pptx"

# Palette
NAVY = RGBColor(15, 23, 42)        # #0F172A
SLATE = RGBColor(51, 65, 85)       # #334155
MUTED = RGBColor(100, 116, 139)    # #64748B
LIGHT_BG = RGBColor(248, 250, 252) # #F8FAFC
CARD_BG = RGBColor(255, 255, 255)
BORDER = RGBColor(226, 232, 240)   # #E2E8F0
BLUE = RGBColor(37, 99, 235)       # #2563EB
BLUE_SOFT = RGBColor(239, 246, 255)
GREEN = RGBColor(22, 163, 74)      # #16A34A
GREEN_SOFT = RGBColor(240, 253, 244)
RED = RGBColor(220, 38, 38)        # #DC2626
RED_SOFT = RGBColor(254, 242, 242)
AMBER = RGBColor(217, 119, 6)      # #D97706
PURPLE = RGBColor(124, 58, 237)    # #7C3AED
WHITE = RGBColor(255, 255, 255)

FONT = "Calibri"


def set_bg(slide, color: RGBColor) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, step_tag: str, title: str, subtitle: str = "") -> None:
    set_bg(slide, LIGHT_BG)
    # Top accent bar
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = BLUE
    bar.line.fill.background()

    # Step pill
    pill = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.55), Inches(0.24), Inches(2.5), Inches(0.32))
    pill.fill.solid()
    pill.fill.fore_color.rgb = BLUE_SOFT
    pill.line.color.rgb = BLUE
    pill.line.width = Pt(0.75)
    tf = pill.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = step_tag
    r.font.name = FONT
    r.font.size = Pt(11)
    r.font.bold = True
    r.font.color.rgb = BLUE

    # Title
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.60), Inches(12.2), Inches(0.50))
    tf = tb.text_frame
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT
    r.font.size = Pt(26)
    r.font.bold = True
    r.font.color.rgb = NAVY

    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.55), Inches(1.10), Inches(12.2), Inches(0.35))
        tf2 = sb.text_frame
        tf2.margin_left = tf2.margin_top = tf2.margin_right = tf2.margin_bottom = 0
        p2 = tf2.paragraphs[0]
        r2 = p2.add_run()
        r2.text = subtitle
        r2.font.name = FONT
        r2.font.size = Pt(13)
        r2.font.color.rgb = MUTED


def add_footer(slide, slide_num: int, total: int = 14) -> None:
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.23), Inches(0.28))
    tf = tb.text_frame
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = f"HR Smart Leave Management & AI Leave Plan Recommendation  |  Slide {slide_num} / {total}"
    r.font.name = FONT
    r.font.size = Pt(9.5)
    r.font.color.rgb = MUTED
    p.alignment = PP_ALIGN.RIGHT


def add_card(
    slide,
    left: float,
    top: float,
    width: float,
    height: float,
    title: str,
    bullets: list[str],
    accent: RGBColor = BLUE,
    bg: RGBColor = CARD_BG,
) -> None:
    card = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    card.fill.solid()
    card.fill.fore_color.rgb = bg
    card.line.color.rgb = BORDER
    card.line.width = Pt(1.0)

    # Left accent stripe
    stripe = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(left), Inches(top + 0.12), Inches(0.08), Inches(height - 0.24))
    stripe.fill.solid()
    stripe.fill.fore_color.rgb = accent
    stripe.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(left + 0.22), Inches(top + 0.14), Inches(width - 0.36), Inches(height - 0.24))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0

    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = title
    r.font.name = FONT
    r.font.size = Pt(15)
    r.font.bold = True
    r.font.color.rgb = NAVY

    for b in bullets:
        pb = tf.add_paragraph()
        pb.space_before = Pt(6)
        rb = pb.add_run()
        rb.text = f"•  {b}"
        rb.font.name = FONT
        rb.font.size = Pt(12.5)
        rb.font.color.rgb = SLATE


def add_kpi_box(
    slide, left: float, top: float, width: float, height: float, value: str, label: str, accent: RGBColor = BLUE
) -> None:
    box = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    box.fill.solid()
    box.fill.fore_color.rgb = CARD_BG
    box.line.color.rgb = accent
    box.line.width = Pt(1.5)

    tf = box.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE

    p1 = tf.paragraphs[0]
    p1.alignment = PP_ALIGN.CENTER
    r1 = p1.add_run()
    r1.text = value
    r1.font.name = FONT
    r1.font.size = Pt(24)
    r1.font.bold = True
    r1.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.space_before = Pt(2)
    r2 = p2.add_run()
    r2.text = label
    r2.font.name = FONT
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = SLATE


def add_image_fit(slide, img_path: Path, left: float, top: float, max_w: float, max_h: float) -> None:
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = min(max_w / iw, max_h / ih)
    w = iw * ratio
    h = ih * ratio
    x = left + (max_w - w) / 2.0
    y = top + (max_h - h) / 2.0
    slide.shapes.add_picture(str(img_path), Inches(x), Inches(y), width=Inches(w), height=Inches(h))


def add_styled_table(
    slide, left: float, top: float, width: float, height: float, headers: list[str], rows: list[list[str]], col_widths: list[float] | None = None
) -> None:
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left), Inches(top), Inches(width), Inches(height))
    table = shape.table
    if col_widths:
        for i, cw in enumerate(col_widths):
            table.columns[i].width = Inches(cw)

    # Header row
    for c, h in enumerate(headers):
        cell = table.cell(0, c)
        cell.fill.solid()
        cell.fill.fore_color.rgb = NAVY
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT if c == 0 else PP_ALIGN.CENTER
        r = p.add_run()
        r.text = h
        r.font.name = FONT
        r.font.size = Pt(11.5)
        r.font.bold = True
        r.font.color.rgb = WHITE

    # Body rows
    for r_i, row in enumerate(rows, start=1):
        bg = CARD_BG if r_i % 2 == 1 else LIGHT_BG
        for c_i, val in enumerate(row):
            cell = table.cell(r_i, c_i)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT if c_i == 0 else PP_ALIGN.CENTER
            r = p.add_run()
            r.text = val
            r.font.name = FONT
            r.font.size = Pt(11)
            r.font.color.rgb = SLATE


def build_deck() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # ------------------------------------------------------------------
    # Slide 1: Title Slide
    # ------------------------------------------------------------------
    s1 = prs.slides.add_slide(blank)
    set_bg(s1, NAVY)

    accent = s1.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0.8), Inches(1.55), Inches(1.1), Inches(0.10))
    accent.fill.solid()
    accent.fill.fore_color.rgb = BLUE
    accent.line.fill.background()

    tb = s1.shapes.add_textbox(Inches(0.8), Inches(1.85), Inches(11.6), Inches(2.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    r = p.add_run()
    r.text = "HR Smart Leave Management &\nAI Leave Plan Recommendation"
    r.font.name = FONT
    r.font.size = Pt(44)
    r.font.bold = True
    r.font.color.rgb = WHITE

    p2 = tf.add_paragraph()
    p2.space_before = Pt(14)
    r2 = p2.add_run()
    r2.text = "End-to-End 14-Step Data Science, Machine Learning & Power BI Analytics Project"
    r2.font.name = FONT
    r2.font.size = Pt(20)
    r2.font.color.rgb = RGBColor(148, 163, 184)

    # KPI highlight strip on cover
    cover_stats = [
        ("64.9%", "RMSE Reduction vs. Legacy App"),
        ("0.961", "NDCG@18 Top-18 Ranking Quality"),
        ("70.1%", "Conflict / Rejection Recall"),
        ("3.93 d", "Contiguous Off-Days / Leave Day"),
    ]
    for i, (v, lbl) in enumerate(cover_stats):
        bx = s1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(0.8 + i * 2.98), Inches(4.55), Inches(2.75), Inches(1.2))
        bx.fill.solid()
        bx.fill.fore_color.rgb = RGBColor(30, 41, 59)
        bx.line.color.rgb = BLUE
        bx.line.width = Pt(1.2)
        btf = bx.text_frame
        btf.word_wrap = True
        btf.vertical_anchor = MSO_ANCHOR.MIDDLE
        bp1 = btf.paragraphs[0]
        bp1.alignment = PP_ALIGN.CENTER
        br1 = bp1.add_run()
        br1.text = v
        br1.font.name = FONT
        br1.font.size = Pt(26)
        br1.font.bold = True
        br1.font.color.rgb = WHITE
        bp2 = btf.add_paragraph()
        bp2.alignment = PP_ALIGN.CENTER
        br2 = bp2.add_run()
        br2.text = lbl
        br2.font.name = FONT
        br2.font.size = Pt(11)
        br2.font.color.rgb = RGBColor(203, 213, 225)

    meta_tb = s1.shapes.add_textbox(Inches(0.8), Inches(6.25), Inches(11.6), Inches(0.7))
    mtf = meta_tb.text_frame
    mp = mtf.paragraphs[0]
    mr = mp.add_run()
    mr.text = "Topic: Human Resources (HR)   |   Dataset: Cambodia Official Holidays & Multi-Team HR Operations (2022–2026)\nStack: Python (pandas, scikit-learn)  •  FastAPI + PostgreSQL + React  •  Power BI"
    mr.font.name = FONT
    mr.font.size = Pt(12.5)
    mr.font.color.rgb = RGBColor(148, 163, 184)

    # ------------------------------------------------------------------
    # Slide 2: Step 1 — Real-World Problem
    # ------------------------------------------------------------------
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "STEP 1 • PROBLEM", "Real-World HR Problem: The Leave Planning Dilemma", "Balancing employee rest & entitlement utilization against operational team coverage")
    add_kpi_box(s2, 0.55, 1.60, 2.9, 1.15, "16.9%", "Overall Request Rejection Rate", RED)
    add_kpi_box(s2, 3.68, 1.60, 2.9, 1.15, "22.6%", "Rejection Rate in Customer Ops", RED)
    add_kpi_box(s2, 6.80, 1.60, 2.9, 1.15, "4.4×", "Demand Surge on Bridge Days", AMBER)
    add_kpi_box(s2, 9.93, 1.60, 2.85, 1.15, "33.2%", "Employee-Years Using <50% Leave", BLUE)

    add_card(
        s2, 0.55, 3.05, 3.9, 3.75, "Employees",
        [
            "Pick dates without visibility into teammates' approved leave.",
            "Miss high-leverage bridge holidays around Khmer New Year, Pchum Ben & Water Festival.",
            "Leave 37.6% of annual entitlement unused on average, causing Q4 rush & burnout.",
        ],
        accent=BLUE,
    )
    add_card(
        s2, 4.72, 3.05, 3.9, 3.75, "Line Managers",
        [
            "Approve or reject requests manually without conflict risk alerts.",
            "Face sudden >25–35% concurrent absences during peak delivery months.",
            "Short-notice annual leave (0–2d) forces painful last-minute rejections.",
        ],
        accent=AMBER,
    )
    add_card(
        s2, 8.88, 3.05, 3.9, 3.75, "HR & Leadership",
        [
            "Legacy app recommender fit only 2 features (day_of_year, workload) with no test split.",
            "No quantitative visibility into department conflict thresholds or leave liability.",
            "Need data-driven policies + proactive AI planning across web & BI.",
        ],
        accent=RED,
    )
    add_footer(s2, 2)

    # ------------------------------------------------------------------
    # Slide 3: Step 2 — Problem Formulation
    # ------------------------------------------------------------------
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "STEP 2 • FORMULATION", "Dual-Track Machine Learning Formulation", "Two complementary supervised models powering both employee planning and manager risk triage")
    add_card(
        s3, 0.55, 1.65, 5.95, 5.15, "Track A — Leave Plan Recommendation (Regression + Ranking)",
        [
            "Unit of Analysis: (Team × Working Date) across 2022–2026 (9,864 rows).",
            "Hard Constraint: Weekends & official public holidays strictly excluded.",
            "Target: Continuous Suitability Score (0–100) reflecting bridge-day leverage, observed team coverage health, and peak-month pressure.",
            "Evaluation Metrics: RMSE, MAE, R², plus ranking quality NDCG@18 & Overlap@18 (matching employee's 18-day annual entitlement).",
            "Production Integration: Directly upgrades FastAPI GET /api/v1/recommends/leave-plan.",
        ],
        accent=BLUE,
    )
    add_card(
        s3, 6.83, 1.65, 5.95, 5.15, "Track B — Approval & Conflict Risk Prediction (Classification)",
        [
            "Unit of Analysis: Submitted & decided leave requests (4,363 rows).",
            "Class Distribution: 83.1% Approved (1) vs. 16.9% Rejected / Conflict (0).",
            "Zero-Leakage Guarantee: Concurrent team workload computed strictly from approvals finalized BEFORE submission timestamp.",
            "Evaluation Metrics: ROC-AUC, PR-AUC (Rejected class), Conflict Recall, F1-Rejected & Balanced Accuracy (avoiding majority-class trap).",
            "Business Output: Pre-submission Low / Medium / High Conflict Risk badge.",
        ],
        accent=PURPLE,
    )
    add_footer(s3, 3)

    # ------------------------------------------------------------------
    # Slide 4: Step 3 — Data Collection
    # ------------------------------------------------------------------
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "STEP 3 • COLLECTION", "Hybrid Privacy-Safe Data Collection (Cambodia 2022–2026)", "Combining real national holiday calendars, empirical HR priors, and exact PostgreSQL app schema")

    add_card(
        s4, 0.55, 1.62, 3.9, 2.35, "Layer 1: Real Cambodia Holidays",
        [
            "106 unique official dates (2022–2026).",
            "Includes lunar festivals: Khmer New Year, Visak Bochea, Pchum Ben & Water Festival.",
        ],
        accent=BLUE,
    )
    add_card(
        s4, 4.72, 1.62, 3.9, 2.35, "Layer 2: Empirical HR Priors",
        [
            "Cambodia Labor Law entitlements (18d + tenure bonus), Mon/Fri bias, Q4 rush.",
            "Stochastic manager variance (non-circular, realistic targets).",
        ],
        accent=GREEN,
    )
    add_card(
        s4, 8.88, 1.62, 3.9, 2.35, "Layer 3: App PostgreSQL Schema",
        [
            "9 schema-faithful tables matching backend/app/leave_models/.",
            "~2–4% realistic raw data defects injected & logged for Step 5.",
        ],
        accent=AMBER,
    )

    add_styled_table(
        s4, 0.55, 4.25, 12.23, 2.55,
        ["Raw Table", "Rows", "Role in Pipeline", "Key Attributes"],
        [
            ["teams.csv / users.csv", "8 / 121", "Org & Employee Dimensions", "8 departments, 120 staff + 1 admin, tenure, coverage strictness"],
            ["public_holidays.csv", "108 raw", "Calendar Anchor", "Official 2022–2026 Cambodia holidays (2 raw duplicates)"],
            ["leave_balances.csv", "2,208", "Entitlement Tracking", "Per employee-year-type balance, taken_balance & utilization %"],
            ["leave_requests.csv", "4,710 raw", "Track B Fact Table", "Single-range requests with status, timestamps & approval outcomes"],
            ["leave_plan_requests / details", "393 / 1,573", "Proactive Multi-Date Plans", "Planned annual leave dates feeding concurrent team workload"],
        ],
        col_widths=[2.7, 1.3, 2.6, 5.63],
    )
    add_footer(s4, 4)

    # ------------------------------------------------------------------
    # Slide 5: Steps 4 & 5 — Data Understanding & Cleaning
    # ------------------------------------------------------------------
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "STEPS 4 & 5 • CLEANING", "Data Understanding & Automated Cleaning Audit", "All 9 raw data quality defects resolved and verified with automated post-cleaning assertions")

    add_styled_table(
        s5, 0.55, 1.60, 12.23, 3.85,
        ["Table", "Cleaning Action", "Before → After", "Impact"],
        [
            ["public_holidays", "Strip whitespace & deduplicate dates", "108 → 106", "Removed 2 duplicate holiday rows"],
            ["leave_plan_details", "Deduplicate (leave_plan_id, leave_date)", "1,573 → 1,543", "Removed 30 duplicate planned dates"],
            ["leave_requests", "Drop exact duplicate rows", "4,710 → 4,664", "Removed 46 duplicate requests"],
            ["leave_requests", "Normalize status casing & whitespace", "4,664 → 4,664", "Fixed 115 inconsistent status strings"],
            ["leave_requests", "Drop inverted dates (end < start)", "4,664 → 4,641", "Removed 23 corrupt date ranges"],
            ["leave_requests", "Drop weekend / holiday-only requests", "4,641 → 4,609", "Removed 32 zero-working-day rows"],
            ["leave_requests", "Repair corrupt amount & impute submitted_at", "4,609 → 4,609", "Repaired 37 outliers; imputed 64 timestamps"],
            ["leave_balances", "Reconcile taken_balance vs. approved leave", "2,208 → 2,208", "Corrected 40 negative/overflow rows"],
        ],
        col_widths=[2.2, 4.4, 1.9, 3.73],
    )

    add_card(
        s5, 0.55, 5.62, 12.23, 1.25, "Post-Cleaning Verification & Zero-Leakage Guarantee",
        [
            "Outputs: leave_requests_clean.csv (4,609 clean rows; 4,363 decided) & daily_team_calendar_clean.csv (9,864 working team-days).",
            "All 8 automated integrity assertions passed; concurrent team absence computed strictly from prior approvals before submission.",
        ],
        accent=GREEN, bg=GREEN_SOFT,
    )
    add_footer(s5, 5)

    # ------------------------------------------------------------------
    # Slide 6: Step 6 — EDA Part 1 (Seasonality & Bridge Days)
    # ------------------------------------------------------------------
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "STEP 6 • EDA (1/3)", "Festival Seasonality & 4.4× Bridge-Day Demand Surge", "Cambodia national holidays create sharp, predictable demand clusters and rejection spikes")
    add_image_fit(s6, FIG_DIR / "01_monthly_seasonality_holidays.png", 0.45, 1.55, 6.25, 4.25)
    add_image_fit(s6, FIG_DIR / "02_weekday_and_bridge_day_effect.png", 6.75, 1.55, 6.15, 4.25)
    add_card(
        s6, 0.55, 5.90, 12.23, 1.05, "Key Findings",
        [
            "Peak months: Khmer New Year (Apr), Pchum Ben (Oct), Water Festival (Nov) & Q4 Rush (Dec) push rejection rates to 21–23%.",
            "Bridge days average 21.6% team absence vs. 4.9% on regular working days (4.4× higher); Mondays & Fridays dominate weekly bookings.",
        ],
        accent=BLUE,
    )
    add_footer(s6, 6)

    # ------------------------------------------------------------------
    # Slide 7: Step 6 — EDA Part 2 (Conflict Cliff & Lead Time)
    # ------------------------------------------------------------------
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "STEP 6 • EDA (2/3)", "The 25% Team Conflict Cliff & Advance-Notice Payoff", "Two strongest operational levers controlling annual leave approval outcomes")
    add_image_fit(s7, FIG_DIR / "03_team_workload_vs_approval_rate.png", 0.45, 1.55, 6.10, 4.25)
    add_image_fit(s7, FIG_DIR / "05_leave_type_and_lead_time.png", 6.65, 1.55, 6.25, 4.25)
    add_card(
        s7, 0.55, 5.90, 12.23, 1.05, "Key Findings",
        [
            "Annual approval plunges from 86.2% (0–5% away) to 45.6% (25–35% away) and 23.1% (>35% away) — 25% is the breaking point.",
            "Submitting annual leave 15+ days ahead lifts approval to 85.2% vs. 64.1% for last-minute (0–2d) requests (+21 percentage points).",
        ],
        accent=RED,
    )
    add_footer(s7, 7)

    # ------------------------------------------------------------------
    # Slide 8: Step 6 — EDA Part 3 (Departments & Balance Utilization)
    # ------------------------------------------------------------------
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "STEP 6 • EDA (3/3)", "Department Rejection Disparity & Unused Leave Liability", "High-strictness operational teams reject nearly 2× more leave while 1/3 of staff underutilize balance")
    add_image_fit(s8, FIG_DIR / "04_department_approval_and_volume.png", 0.45, 1.55, 6.10, 4.25)
    add_image_fit(s8, FIG_DIR / "06_annual_balance_utilization.png", 6.65, 1.55, 6.25, 4.25)
    add_card(
        s8, 0.55, 5.90, 12.23, 1.05, "Key Findings",
        [
            "Customer Operations (22.6%), Engineering (17.6%) & Sales (17.4%) face the highest rejection rates vs. HR (12.0%).",
            "Mean annual leave utilization is only 62.4% — 33.2% of employee-years use less than 50% of their legal annual entitlement.",
        ],
        accent=AMBER,
    )
    add_footer(s8, 8)

    # ------------------------------------------------------------------
    # Slide 9: Steps 7 & 8 — Feature Engineering & ML Preprocessing
    # ------------------------------------------------------------------
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "STEPS 7 & 8 • FEATURES", "Shared Feature Engineering & Time-Aware ML Preprocessing", "Reusable ml/src/features.py module ensures identical logic across training, validation & live FastAPI")

    add_card(
        s9, 0.55, 1.60, 5.95, 3.55, "Track A Features (29 Numeric + 1 Categorical)",
        [
            "Cyclical Calendar: sin/cos(day_of_year), sin/cos(month), weekday, is_mon_or_fri.",
            "Holiday Leverage: is_bridge_day, days_to_next/since_prev_holiday, inv_holiday_distance, long_weekend_gain.",
            "Team Workload Dynamics: team_workload_ratio, rolling_7d_workload_ratio, workload_delta_7d.",
            "Non-Linear Interactions: workload_x_strictness, overload_excess_25, peak_x_strictness, bridge_x_low_workload.",
        ],
        accent=BLUE,
    )
    add_card(
        s9, 6.83, 1.60, 5.95, 3.55, "Track B Features (31 Numeric + 3 Categorical)",
        [
            "Advance Notice: lead_time_days, log_lead_time, is_last_minute (<=2d), is_short_notice, is_well_planned (>=14d).",
            "Point-in-Time Conflict: concurrent_team_off_ratio_max/avg, overload_flag_25/30.",
            "Leave-Type Interactions: is_annual_or_unpaid, annual_x_last_minute, annual_x_workload, annual_x_peak.",
            "Pipeline: ColumnTransformer (Median/Mode Imputer + StandardScaler + OneHotEncoder).",
        ],
        accent=PURPLE,
    )

    # Time-aware split bar
    splits = [
        ("TRAIN: 2022–2024 (3 Years)", "Track A: 5,920  |  Track B: 2,519", 0.55, 6.10, BLUE),
        ("VAL: 2025 (1 Yr)", "A: 1,968 | B: 970", 6.75, 2.95, AMBER),
        ("HOLD-OUT TEST: 2026", "A: 1,976 | B: 874 (Untouched)", 9.80, 2.98, GREEN),
    ]
    for title_s, sub_s, lx, wx, col in splits:
        sh = s9.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(lx), Inches(5.45), Inches(wx), Inches(1.25))
        sh.fill.solid()
        sh.fill.fore_color.rgb = col
        sh.line.fill.background()
        stf = sh.text_frame
        stf.word_wrap = True
        stf.vertical_anchor = MSO_ANCHOR.MIDDLE
        p1 = stf.paragraphs[0]
        p1.alignment = PP_ALIGN.CENTER
        r1 = p1.add_run()
        r1.text = title_s
        r1.font.name = FONT
        r1.font.size = Pt(13)
        r1.font.bold = True
        r1.font.color.rgb = WHITE
        p2 = stf.add_paragraph()
        p2.alignment = PP_ALIGN.CENTER
        r2 = p2.add_run()
        r2.text = sub_s
        r2.font.name = FONT
        r2.font.size = Pt(10.5)
        r2.font.color.rgb = WHITE
    add_footer(s9, 9)

    # ------------------------------------------------------------------
    # Slide 10: Steps 9 & 10 — Track A Regression Benchmark
    # ------------------------------------------------------------------
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "STEPS 9 & 10 • TRACK A", "Track A Evaluation: Leave Plan Recommendation (2026 Test)", "Feature engineering cuts RMSE by >64% vs. the original 2-feature app baseline")
    add_image_fit(s10, FIG_DIR / "09_trackA_regression_comparison.png", 0.45, 1.55, 8.35, 5.25)

    add_kpi_box(s10, 9.00, 1.65, 3.78, 1.15, "5.97 RMSE", "Tuned GBR (vs. 17.00 Legacy App)", GREEN)
    add_kpi_box(s10, 9.00, 2.95, 3.78, 1.15, "0.961", "NDCG@18 Top-18 Ranking Quality", BLUE)
    add_card(
        s10, 9.00, 4.25, 3.78, 2.55, "Why Legacy Model Failed",
        [
            "Legacy RF only used day_of_year + workload (R² = -0.728).",
            "Cambodia lunar holidays & weekdays shift dates every year.",
            "Engineered Ridge (5.84) & Tuned GBR (5.97) approach the 5.5 noise floor.",
        ],
        accent=RED,
    )
    add_footer(s10, 10)

    # ------------------------------------------------------------------
    # Slide 11: Steps 9 & 10 — Track B Classification Benchmark
    # ------------------------------------------------------------------
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "STEPS 9 & 10 • TRACK B", "Track B Evaluation: Approval & Conflict Risk (2026 Test)", "Balanced classifiers catch high-risk conflicts while Dummy Majority catches 0%")
    add_image_fit(s11, FIG_DIR / "11_trackB_roc_pr_curves.png", 0.45, 1.55, 8.35, 5.25)

    add_kpi_box(s11, 9.00, 1.65, 3.78, 1.15, "0.738", "Tuned RF ROC-AUC (2026 Test)", PURPLE)
    add_kpi_box(s11, 9.00, 2.95, 3.78, 1.15, "70.1%", "Conflict / Rejection Recall", GREEN)
    add_card(
        s11, 9.00, 4.25, 3.78, 2.55, "Business Risk Separation",
        [
            "PR-AUC = 0.451–0.465 (2.4× higher than 0.191 base rate).",
            "2026 High-Risk tier suffers 32.1% actual rejection rate.",
            "3.3× higher than Low/Medium Risk requests (9.8–10.0%).",
        ],
        accent=PURPLE,
    )
    add_footer(s11, 11)

    # ------------------------------------------------------------------
    # Slide 12: Step 11 — Optimization & Explainability
    # ------------------------------------------------------------------
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "STEP 11 • OPTIMIZATION", "Hyperparameter Tuning, Threshold Optimization & Explainability", "TimeSeriesSplit CV (2022–2025) + Permutation Feature Importance on unseen 2026 test set")
    add_image_fit(s12, FIG_DIR / "14_before_after_optimization.png", 0.45, 1.55, 6.15, 4.25)
    add_image_fit(s12, FIG_DIR / "13_feature_importance_both_tracks.png", 6.70, 1.55, 6.20, 4.25)
    add_card(
        s12, 0.55, 5.90, 12.23, 1.05, "Model Explainability Takeaways",
        [
            "Track A top drivers: long_weekend_gain, peak_x_strictness, workload_x_strictness, bridge_x_low_workload & rolling 7d workload.",
            "Track B top drivers: leave_type_code, annual_x_last_minute, annual_x_peak, annual_x_workload & tenure_years.",
        ],
        accent=GREEN,
    )
    add_footer(s12, 12)

    # ------------------------------------------------------------------
    # Slide 13: Step 12 — Power BI Dashboard Blueprint (with 3 Live Renders)
    # ------------------------------------------------------------------
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "STEP 12 • POWER BI", "Power BI Star Schema & 3-Page Executive Dashboard", "Rendered directly from bi/powerbi_exports/ (interactive companion: bi/HR_Leave_Analytics_Dashboard.html)")

    prev_dir = ROOT_DIR / "bi" / "dashboard_previews"
    previews = [
        ("Page 1: HR Executive Overview", prev_dir / "page1_executive_overview.png", 0.45, BLUE),
        ("Page 2: Workload & Conflict Monitor", prev_dir / "page2_workload_conflict.png", 4.65, AMBER),
        ("Page 3: 2026 AI Impact & Risk", prev_dir / "page3_ai_recommendations_2026.png", 8.85, GREEN),
    ]
    for cap, img_p, lx, col in previews:
        # Caption badge
        cap_box = s13.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(lx), Inches(1.56), Inches(4.02), Inches(0.36))
        cap_box.fill.solid()
        cap_box.fill.fore_color.rgb = col
        cap_box.line.fill.background()
        ctf = cap_box.text_frame
        ctf.vertical_anchor = MSO_ANCHOR.MIDDLE
        cp = ctf.paragraphs[0]
        cp.alignment = PP_ALIGN.CENTER
        cr = cp.add_run()
        cr.text = cap
        cr.font.name = FONT
        cr.font.size = Pt(11.5)
        cr.font.bold = True
        cr.font.color.rgb = WHITE

        # White frame + dashboard preview
        frame = s13.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(lx), Inches(1.98), Inches(4.02), Inches(3.30))
        frame.fill.solid()
        frame.fill.fore_color.rgb = CARD_BG
        frame.line.color.rgb = BORDER
        frame.line.width = Pt(1.0)
        add_image_fit(s13, img_p, lx + 0.04, 2.02, 3.94, 3.22)

    add_card(
        s13, 0.45, 5.45, 12.42, 1.40, "Star Schema Package (bi/powerbi_exports/ + hr_leave_theme.json + powerbi_queries.pq)",
        [
            "Dimensions: DimDate (1,826 rows)  •  DimTeam (8)  •  DimEmployee (120)  •  DimLeaveType (4)",
            "Facts: FactLeaveRequests (4,609 + 2026 Risk Scores)  •  FactLeaveBalances (2,208)  •  FactDailyCalendarAndRecommendations (9,864 + Top-18 AI Flags)",
        ],
        accent=NAVY, bg=BLUE_SOFT,
    )
    add_footer(s13, 13)

    # ------------------------------------------------------------------
    # Slide 14: Steps 13 & 14 — Business Insights & HR Recommendations
    # ------------------------------------------------------------------
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "STEPS 13 & 14 • ACTION", "Executive Insights & Actionable HR Roadmap", "Translating ML & BI discoveries into measurable workforce outcomes + live FastAPI upgrade")

    add_card(
        s14, 0.55, 1.58, 5.25, 5.25, "Step 13 — Top Business Insights",
        [
            "Bridge-Day Bottleneck: 4.4× demand spike around Khmer New Year, Pchum Ben & Water Festival drives peak conflicts.",
            "25% Operational Breaking Point: Approval falls below 50% once >25% of a team is concurrently absent.",
            "+21pp Advance Notice Effect: Planning 15+ days ahead raises approval from 64.1% to 85.2%.",
            "33.2% Underutilization Risk: One-third of employee-years use <50% of annual leave, creating Q4 burnout.",
            "AI Doubles Vacation Leverage: Top-18 AI dates yield 3.93 contiguous off-days per leave day at just 9.9% team absence.",
        ],
        accent=BLUE,
    )

    add_styled_table(
        s14, 6.05, 1.58, 6.73, 4.10,
        ["Actionable Recommendation", "Expected Impact", "Timeline"],
        [
            ["1. Q1 AI Leave Planner Kickoff", "Lift utilization 62% → 80%+; flatten Q4 rush", "Immediate"],
            ["2. Soft Conflict Warnings at 25%", "Cut avoidable rejections 30–40%", "30 Days"],
            ["3. 14-Day Annual Leave Guideline", "Shift requests to 85%+ approval window", "30 Days"],
            ["4. Rotating Bridge-Day Rosters", "Eliminate >35% festival staffing crunches", "Quarterly"],
            ["5. Q3 Unused-Balance Nudges", "Reduce burnout & year-end leave liability", "60 Days"],
            ["6. Quarterly Model Retraining", "Keep RMSE < 6.0 & AUC > 0.74 as holidays shift", "Ongoing"],
        ],
        col_widths=[2.75, 2.83, 1.15],
    )

    add_card(
        s14, 6.05, 5.82, 6.73, 1.02, "Live App Upgrade Shipped (recommends.py)",
        [
            "Upgraded FastAPI /recommends/leave-plan with 14 engineered features, working-day filter, leap-year support & GradientBoostingRegressor.",
        ],
        accent=GREEN, bg=GREEN_SOFT,
    )
    add_footer(s14, 14)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PATH))
    return OUT_PATH


if __name__ == "__main__":
    p = build_deck()
    print("Generated PowerPoint presentation:", p, f"({p.stat().st_size / 1024:.1f} KB)")
