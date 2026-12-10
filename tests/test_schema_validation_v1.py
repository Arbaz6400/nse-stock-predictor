import pytest

from src.ledger.schema_validation import (
    BASELINE_METHODS,
    EVALUATION_GROUPS,
    FEATURE_VERSION,
    PREDICTION_METHODS,
    PREDICTION_STATUSES,
    PRIMARY_TICKERS,
    PROJECT_TIMEZONE,
    PROTOCOL_VERSION,
    SCHEMA_VERSION,
    V2_FEATURE_COLUMNS,
    validate_date,
    validate_evaluation_group,
    validate_safe_relative_path,
    validate_sha256,
    validate_ticker,
    validate_timestamp,
    validate_uuid4,
)


def test_validate_uuid4_accepts_canonical_uuid4():
    value = "550e8400-e29b-41d4-a716-446655440000"
    assert validate_uuid4(value) == value


@pytest.mark.parametrize(
    "value",
    [
        "550e8400-e29b-11d4-a716-446655440000",
        "550E8400-E29B-41D4-A716-446655440000",
        "not-a-uuid",
        "",
    ],
)
def test_validate_uuid4_rejects_invalid_values(value):
    with pytest.raises(ValueError):
        validate_uuid4(value)


def test_validate_date_accepts_valid_date():
    assert validate_date("2026-12-10") == "2026-12-10"


@pytest.mark.parametrize(
    "value",
    [
        "2026-2-10",
        "10-12-2026",
        "2026-02-30",
        "2026/12/10",
        "",
    ],
)
def test_validate_date_rejects_invalid_values(value):
    with pytest.raises(ValueError):
        validate_date(value)


def test_validate_timestamp_accepts_explicit_offsets():
    assert validate_timestamp("2026-12-10T20:15:30+05:30")
    assert validate_timestamp("2026-12-10T14:45:30Z")


@pytest.mark.parametrize(
    "value",
    [
        "2026-12-10T20:15:30",
        "2026-12-10 20:15:30+05:30",
        "2026-12-10T25:15:30+05:30",
        "not-a-timestamp",
    ],
)
def test_validate_timestamp_rejects_invalid_values(value):
    with pytest.raises(ValueError):
        validate_timestamp(value)


def test_validate_sha256_accepts_64_hexadecimal_characters():
    value = "a" * 64
    assert validate_sha256(value) == value


@pytest.mark.parametrize("value", ["a" * 63, "a" * 65, "g" * 64, ""])
def test_validate_sha256_rejects_invalid_values(value):
    with pytest.raises(ValueError):
        validate_sha256(value)


@pytest.mark.parametrize(
    "ticker",
    ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"],
)
def test_validate_ticker_accepts_project_universe(ticker):
    assert validate_ticker(ticker) == ticker


@pytest.mark.parametrize("ticker", ["NIFTY", "ABC", "hdfcbank", ""])
def test_validate_ticker_rejects_unapproved_tickers(ticker):
    with pytest.raises(ValueError):
        validate_ticker(ticker)


@pytest.mark.parametrize(
    ("ticker", "group"),
    [
        ("HDFCBANK", "PRIMARY"),
        ("INFY", "PRIMARY"),
        ("RELIANCE", "PRIMARY"),
        ("TCS", "PRIMARY"),
        ("ITC", "EXPLORATORY"),
    ],
)
def test_validate_evaluation_group_accepts_approved_pairs(ticker, group):
    assert validate_evaluation_group(ticker, group) == group


@pytest.mark.parametrize(
    ("ticker", "group"),
    [
        ("ITC", "PRIMARY"),
        ("HDFCBANK", "EXPLORATORY"),
        ("INFY", "EXPLORATORY"),
        ("RELIANCE", "EXPLORATORY"),
        ("TCS", "EXPLORATORY"),
        ("UNKNOWN", "PRIMARY"),
    ],
)
def test_validate_evaluation_group_rejects_invalid_pairs(ticker, group):
    with pytest.raises(ValueError):
        validate_evaluation_group(ticker, group)


@pytest.mark.parametrize(
    "value",
    [
        "batches/batch-001/batch.json",
        "publications/receipt.json",
        "ledger_index/index.json",
    ],
)
def test_validate_safe_relative_path_accepts_safe_paths(value):
    assert validate_safe_relative_path(value) == value


@pytest.mark.parametrize(
    "value",
    [
        "",
        "../outside.json",
        "batches/../outside.json",
        "/absolute/path.json",
        "C:/outside.json",
        r"batches\batch.json",
        "batches//batch.json",
        "./batch.json",
        "batches/./batch.json",
    ],
)
def test_validate_safe_relative_path_rejects_unsafe_paths(value):
    with pytest.raises(ValueError):
        validate_safe_relative_path(value)


def test_validate_uuid4_rejects_non_string_input():
    with pytest.raises(TypeError):
        validate_uuid4(123)


def test_validate_timestamp_rejects_invalid_timezone_offset():
    with pytest.raises(ValueError):
        validate_timestamp("2026-12-10T20:15:30+25:00")


def test_validate_sha256_accepts_uppercase_hexadecimal():
    value = "A" * 64
    assert validate_sha256(value) == value


def test_validate_sha256_rejects_non_string_input():
    with pytest.raises(TypeError):
        validate_sha256(123)


# ---------------------------------------------------------------------
# Approved schema constant tests
# ---------------------------------------------------------------------

def test_schema_version_is_approved():
    assert SCHEMA_VERSION == "1.0"


def test_feature_version_is_approved():
    assert FEATURE_VERSION == "V2"


def test_protocol_version_is_approved():
    assert PROTOCOL_VERSION == "prospective_evaluation_protocol_v1"


def test_project_timezone_is_approved():
    assert PROJECT_TIMEZONE == "Asia/Kolkata"


def test_prediction_methods_are_exact_and_ordered():
    assert PREDICTION_METHODS == (
        "Zero_Return",
        "Training_Mean",
        "Training_Median",
        "Ridge",
        "Random_Forest",
        "HistGradientBoosting",
    )


def test_baseline_methods_are_exact():
    assert BASELINE_METHODS == frozenset({
        "Zero_Return",
        "Training_Mean",
        "Training_Median",
    })


def test_prediction_statuses_are_exact():
    assert PREDICTION_STATUSES == frozenset({
        "VALID",
        "REJECTED",
    })


def test_evaluation_groups_are_exact():
    assert EVALUATION_GROUPS == frozenset({
        "PRIMARY",
        "EXPLORATORY",
    })


def test_primary_tickers_are_exact():
    assert PRIMARY_TICKERS == frozenset({
        "HDFCBANK",
        "INFY",
        "RELIANCE",
        "TCS",
    })


def test_v2_feature_columns_are_exact_and_ordered():
    assert V2_FEATURE_COLUMNS == (
        "Daily_Return_1D",
        "Momentum_5D",
        "Momentum_10D",
        "Momentum_20D",
        "Close_vs_SMA20",
        "Close_vs_SMA50",
        "Close_vs_SMA200",
        "RSI_14",
        "MACD_Pct",
        "MACD_Signal_Pct",
        "MACD_Histogram_Pct",
        "Volatility_5D",
        "Volatility_10D",
        "Volatility_20D",
        "Open_Gap_Return",
        "Open_Close_Return",
        "High_Low_Range",
        "Close_Location",
        "ATR_14_Pct",
        "Log_Volume_Ratio_20",
        "Log_Volume_Change_1D",
    )


def test_v2_feature_column_count_is_21():
    assert len(V2_FEATURE_COLUMNS) == 21


def test_v2_feature_columns_have_no_duplicates():
    assert len(V2_FEATURE_COLUMNS) == len(set(V2_FEATURE_COLUMNS))
