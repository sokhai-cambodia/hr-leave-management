// ============================================================================
// Power BI Power Query (M) Quick-Loader for HR Leave Analytics Star Schema
// ============================================================================
// Usage in Power BI Desktop:
//   1. Home -> Transform data -> Manage Parameters -> New Parameter:
//        Name: DataFolderPath  |  Type: Text
//        Current Value: D:\MIT Class\Development\hr-leave-management\bi\powerbi_exports
//   2. Create 7 Blank Queries using the blocks below (or simply Home -> Get Data -> Folder).
// ============================================================================

// --- Query 1: DimDate ---
let
    Source = Csv.Document(File.Contents(DataFolderPath & "\DimDate.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"date_key", Int64.Type}, {"date", type date}, {"year", Int64.Type},
        {"quarter", type text}, {"quarter_num", Int64.Type}, {"month_num", Int64.Type},
        {"month_name", type text}, {"month_short", type text}, {"year_month", type text},
        {"week_of_year", Int64.Type}, {"weekday_num", Int64.Type}, {"weekday_name", type text},
        {"weekday_short", type text}, {"is_weekend", type logical}, {"is_public_holiday", type logical},
        {"holiday_name", type text}, {"is_working_day", type logical}, {"is_bridge_day", type logical},
        {"is_near_holiday", type logical}, {"long_weekend_gain", Int64.Type}, {"day_category", type text}
    })
in
    Typed

// --- Query 2: DimTeam ---
let
    Source = Csv.Document(File.Contents(DataFolderPath & "\DimTeam.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"team_id", type text}, {"team_name", type text}, {"description", type text},
        {"team_owner_id", type text}, {"coverage_strictness", type number},
        {"peak_months", type text}, {"is_active", type logical}, {"headcount", Int64.Type}
    })
in
    Typed

// --- Query 3: DimEmployee ---
let
    Source = Csv.Document(File.Contents(DataFolderPath & "\DimEmployee.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"employee_id", type text}, {"employee_name", type text}, {"email", type text},
        {"team_id", type text}, {"role_level", type text}, {"hire_date", type date},
        {"tenure_years", type number}, {"is_active", type logical}
    })
in
    Typed

// --- Query 4: DimLeaveType ---
let
    Source = Csv.Document(File.Contents(DataFolderPath & "\DimLeaveType.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"leave_type_id", type text}, {"leave_type_code", type text}, {"leave_type_name", type text},
        {"entitlement", Int64.Type}, {"is_allow_plan", type logical}, {"is_active", type logical}
    })
in
    Typed

// --- Query 5: FactLeaveRequests ---
let
    Source = Csv.Document(File.Contents(DataFolderPath & "\FactLeaveRequests.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"request_id", type text}, {"employee_id", type text}, {"team_id", type text},
        {"leave_type_id", type text}, {"year", Int64.Type}, {"start_date", type date},
        {"end_date", type date}, {"amount", type number}, {"lead_time_days", Int64.Type},
        {"has_bridge_day", type logical}, {"is_near_holiday", type logical}, {"is_peak_month", type logical},
        {"max_long_weekend_gain", Int64.Type}, {"concurrent_team_off_max", Int64.Type},
        {"concurrent_team_off_ratio_max", type number}, {"status", type text},
        {"is_approved", type number}, {"approval_turnaround_hours", type number},
        {"start_date_key", Int64.Type}, {"workload_bucket", type text}, {"lead_time_bucket", type text},
        {"approval_probability", type number}, {"conflict_risk_probability", type number},
        {"predicted_decision", type text}, {"risk_tier", type text}
    })
in
    Typed

// --- Query 6: FactLeaveBalances ---
let
    Source = Csv.Document(File.Contents(DataFolderPath & "\FactLeaveBalances.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"balance_id", type text}, {"employee_id", type text}, {"team_id", type text},
        {"leave_type_id", type text}, {"year", Int64.Type}, {"balance", type number},
        {"taken_balance", type number}, {"available_balance", type number},
        {"utilization_pct", type number}, {"year_date_key", Int64.Type}, {"underutilized_flag", type logical}
    })
in
    Typed

// --- Query 7: FactDailyCalendarAndRecommendations ---
let
    Source = Csv.Document(File.Contents(DataFolderPath & "\FactDailyCalendarAndRecommendations.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"date", type date}, {"year", Int64.Type}, {"month", Int64.Type},
        {"team_id", type text}, {"team_size", Int64.Type}, {"is_peak_month", type logical},
        {"is_bridge_day", type logical}, {"is_near_holiday", type logical}, {"long_weekend_gain", Int64.Type},
        {"approved_off_count", Int64.Type}, {"submitted_count", Int64.Type}, {"rejected_count", Int64.Type},
        {"team_workload_ratio", type number}, {"rolling_7d_workload_ratio", type number},
        {"observed_approval_rate", type number}, {"suitability_score", type number},
        {"predicted_score", type number}, {"rank_in_team", Int64.Type},
        {"is_top18_recommended", type logical}, {"date_key", Int64.Type}, {"is_high_conflict_day", type logical}
    })
in
    Typed
