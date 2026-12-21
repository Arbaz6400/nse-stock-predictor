"""Canonical V4 input and output column sets."""

SCHEMA_VERSION = "4.1"
OUTPUT_MANIFEST_VERSION = "4.2"
V4_TICKERS = ("HDFCBANK", "INFY", "RELIANCE", "TCS")

RAW_OBSERVATION_COLUMNS = (
    "Observation_ID",
    "Date",
    "Ticker",
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
)

PROVENANCE_COLUMNS = (
    "Observation_ID",
    "Source_ID",
    "Source_File_SHA256",
    "Public_Available_At",
    "Raw_Data_Captured_At",
    "Parse_Completed_At",
    "QA_Completed_At",
    "Evidence_Status",
    "Raw_Unadjusted_OHLCV",
    "Evidence_Path",
    "Evidence_SHA256",
    "Lifecycle_Evidence_Path",
    "Lifecycle_Evidence_SHA256",
)

CALENDAR_COLUMNS = (
    "Calendar_Version",
    "Date",
    "Session_Status",
    "Public_Available_At",
    "Session_Closed_At",
    "QA_Completed_At",
    "Verification_Status",
    "Evidence_Path",
    "Evidence_SHA256",
    "Lifecycle_Evidence_Path",
    "Lifecycle_Evidence_SHA256",
)

ACTION_COLUMNS = (
    "Ledger_Version",
    "Event_ID",
    "Revision_ID",
    "Supersedes_Revision_ID",
    "Revision_Status",
    "Ticker",
    "Event_Type",
    "Source_Reported_Event_Type",
    "Effective_Date",
    "Public_Available_At",
    "Evidence_Status",
    "Classification",
    "Share_Ratio_Numerator",
    "Share_Ratio_Denominator",
    "Cash_Dividend_Per_Share",
    "Record_Date",
    "Dividend_Currency",
    "Per_Share_Basis",
    "Dividend_Classification",
    "QA_Completed_At",
    "Evidence_Path",
    "Evidence_SHA256",
    "QA_Evidence_Path",
    "QA_Evidence_SHA256",
)

ACTION_TYPES = ("SPLIT", "BONUS", "DIVIDEND", "UNRESOLVED")
EVIDENCE_STATUSES = ("VERIFIED", "UNRESOLVED")

SOURCE_MANIFEST_KEYS = (
    "schema_version",
    "source_id",
    "raw_observations_sha256",
    "source_file_path",
    "source_file_sha256",
    "basis",
    "verification_status",
    "evidence_path",
    "evidence_sha256",
    "parser_id",
    "parser_version",
    "parser_path",
    "parser_sha256",
    "calendar_version",
    "corporate_action_ledger_version",
)

OUTPUT_MANIFEST_KEYS = (
    "schema_version",
    "dataset",
    "universe",
    "status",
    "source_manifest_sha256",
    "raw_observations_sha256",
    "source_provenance_sha256",
    "session_calendar_sha256",
    "corporate_action_ledger_sha256",
    "source_id",
    "source_file_sha256",
    "source_file_path",
    "parser_id",
    "parser_version",
    "parser_sha256",
    "calendar_version",
    "corporate_action_ledger_version",
    "build_version",
    "build_sha256",
    "configuration_sha256",
    "rows",
    "feature_eligible_rows",
    "target_eligible_rows",
    "gross_cash_held_eligible_rows",
    "feature_columns",
    "target",
    "secondary_target",
    "target_includes_dividends",
    "secondary_target_includes_dividends",
    "dividend_accounting",
    "training_performed",
    "backtesting_performed",
    "predictions_generated",
    "network_access_performed",
    "artifacts",
)

FEATURE_COLUMNS = (
    "Daily_Return_1D",
    "Momentum_5D",
    "Close_vs_SMA20",
    "Wilder_RSI_14_SBPO",
    "Wilder_ATR_14_Pct_SBPO",
    "Volume_Ratio_20",
)

RECONSTRUCTED_PRICE_COLUMNS = (
    "As_Of_Observation_ID",
    "As_Of_Date",
    "Price_Observation_ID",
    "Price_Date",
    "Ticker",
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "As_Of_Available_At",
    "Applied_Event_IDs",
    "Price_Basis",
)

FEATURE_OUTPUT_COLUMNS = (
    "Observation_ID",
    "Date",
    "Ticker",
    "Feature_Available_At",
    "Feature_Eligible",
    "Ineligibility_Reason",
) + FEATURE_COLUMNS

TARGET_OUTPUT_COLUMNS = (
    "Observation_ID",
    "Date",
    "Ticker",
    "Target_End_Date",
    "Target_Available_At",
    "Target_Eligible",
    "Ineligibility_Reason",
    "Price_Return_5_Session",
    "Gross_Cash_Held_Return_5_Session",
    "Gross_Cash_Held_Eligible",
    "Gross_Cash_Held_Ineligibility_Reason",
)

EXCLUSION_COLUMNS = (
    "Observation_ID",
    "Ticker",
    "Date",
    "Scope",
    "Reason_Code",
    "Reason",
    "Blocker_ID",
)

ARTIFACT_SCHEMAS = {
    "raw_observations_v4.csv": RAW_OBSERVATION_COLUMNS,
    "source_provenance_v4.csv": PROVENANCE_COLUMNS,
    "corporate_action_ledger_v4.csv": ACTION_COLUMNS,
    "reconstructed_prices_v4.csv": RECONSTRUCTED_PRICE_COLUMNS,
    "features_v4.csv": FEATURE_OUTPUT_COLUMNS,
    "targets_v4.csv": TARGET_OUTPUT_COLUMNS,
    "exclusions_v4.csv": EXCLUSION_COLUMNS,
}


def schema_document():
    """Return a deterministic, machine-readable column schema inventory."""
    return {
        "schema_version": SCHEMA_VERSION,
        "output_manifest_version": OUTPUT_MANIFEST_VERSION,
        "universe": list(V4_TICKERS),
        "inputs": {
            "raw_observations": list(RAW_OBSERVATION_COLUMNS),
            "point_in_time_lifecycle": {
                "source_timestamps": ["Public_Available_At", "Raw_Data_Captured_At", "Parse_Completed_At", "QA_Completed_At"],
                "source_lifecycle_evidence": ["Lifecycle_Evidence_Path", "Lifecycle_Evidence_SHA256"],
                "calendar_timestamps": ["Public_Available_At", "Session_Closed_At", "QA_Completed_At"],
                "calendar_lifecycle_evidence": ["Lifecycle_Evidence_Path", "Lifecycle_Evidence_SHA256"],
                "action_qa_evidence": ["QA_Completed_At", "QA_Evidence_Path", "QA_Evidence_SHA256"],
            },
            "source_provenance": list(PROVENANCE_COLUMNS),
            "nse_session_calendar": list(CALENDAR_COLUMNS),
            "corporate_action_ledger": list(ACTION_COLUMNS),
            "source_manifest_keys": list(SOURCE_MANIFEST_KEYS),
        },
        "outputs": {
            name: list(columns)
            for name, columns in sorted(ARTIFACT_SCHEMAS.items())
        },
        "features": {
            "Daily_Return_1D": "reconstructed close[t] / close[t-1] - 1",
            "Momentum_5D": "reconstructed close[t] / close[t-5] - 1",
            "Close_vs_SMA20": "reconstructed close[t] / mean(close[t-19:t]) - 1",
            "Wilder_RSI_14_SBPO": "14-period Wilder RSI over split/bonus-unit-normalized, dividend-unadjusted OHLCV; price-only basis",
            "Wilder_ATR_14_Pct_SBPO": "14-period Wilder ATR divided by reconstructed close[t], using split/bonus-unit-normalized, dividend-unadjusted OHLCV; price-only basis",
            "Volume_Ratio_20": "volume[t] / mean(volume[t-20:t]); split-normalized volume",
        },
        "target": {
            "Price_Return_5_Session": "split/bonus-normalized close at the fifth subsequent verified open session divided by normalized start close, minus 1; excludes dividends",
            "Gross_Cash_Held_Return_5_Session": "price return plus verified ordinary gross INR cash dividends held without reinvestment, using explicit ex-date share basis and share-action entitlement",
        },
        "output_manifest_keys": list(OUTPUT_MANIFEST_KEYS),
        "output_manifest_artifact_record": ["sha256", "rows", "columns"],
    }
