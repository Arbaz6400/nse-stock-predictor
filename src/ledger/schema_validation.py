import re
import uuid
from datetime import datetime, date
from pathlib import PurePosixPath


# Approved project universe

PROJECT_TICKERS = frozenset({
    "HDFCBANK",
    "INFY",
    "ITC",
    "RELIANCE",
    "TCS",
})

PRIMARY_TICKERS = frozenset({
    "HDFCBANK",
    "INFY",
    "RELIANCE",
    "TCS",
})


# Approved schema constants

SCHEMA_VERSION = "1.0"
FEATURE_VERSION = "V2"
PROTOCOL_VERSION = "prospective_evaluation_protocol_v1"
PROJECT_TIMEZONE = "Asia/Kolkata"

PREDICTION_METHODS = (
    "Zero_Return",
    "Training_Mean",
    "Training_Median",
    "Ridge",
    "Random_Forest",
    "HistGradientBoosting",
)

BASELINE_METHODS = frozenset({
    "Zero_Return",
    "Training_Mean",
    "Training_Median",
})

PREDICTION_STATUSES = frozenset({
    "VALID",
    "REJECTED",
})

EVALUATION_GROUPS = frozenset({
    "PRIMARY",
    "EXPLORATORY",
})

V2_FEATURE_COLUMNS = (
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


# Validation patterns

_SHA256_PATTERN = re.compile(r"[0-9a-fA-F]{64}\Z", re.ASCII)
_DATE_PATTERN = re.compile(r"\d{4}-\d{2}-\d{2}\Z", re.ASCII)
_TIMESTAMP_PATTERN = re.compile(
    r"\d{4}-\d{2}-\d{2}T"
    r"\d{2}:\d{2}:\d{2}"
    r"(?:\.\d+)?"
    r"(?:Z|[+-]\d{2}:\d{2})\Z",
    re.ASCII,
)


def validate_uuid4(value: str) -> str:
    if type(value) is not str:
        raise TypeError("UUID must be a string")

    try:
        parsed = uuid.UUID(value)
    except (ValueError, AttributeError) as exc:
        raise ValueError("invalid UUID") from exc

    if parsed.version != 4 or str(parsed) != value:
        raise ValueError("UUID must be canonical lowercase UUID v4")

    return value


def validate_date(value: str) -> str:
    if type(value) is not str:
        raise TypeError("date must be a string")

    if not _DATE_PATTERN.fullmatch(value):
        raise ValueError("date must use YYYY-MM-DD format")

    try:
        date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("invalid calendar date") from exc

    return value


def validate_timestamp(value: str) -> str:
    if type(value) is not str:
        raise TypeError("timestamp must be a string")

    if not _TIMESTAMP_PATTERN.fullmatch(value):
        raise ValueError(
            "timestamp must be ISO 8601 with an explicit UTC offset"
        )

    parse_value = (
        value[:-1] + "+00:00"
        if value.endswith("Z")
        else value
    )

    try:
        parsed = datetime.fromisoformat(parse_value)
    except ValueError as exc:
        raise ValueError("invalid ISO 8601 timestamp") from exc

    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError("timestamp must include an explicit UTC offset")

    return value


def validate_sha256(value: str) -> str:
    if type(value) is not str:
        raise TypeError("SHA-256 digest must be a string")

    if not _SHA256_PATTERN.fullmatch(value):
        raise ValueError(
            "SHA-256 digest must contain 64 hexadecimal characters"
        )

    return value


def validate_ticker(value: str) -> str:
    if type(value) is not str:
        raise TypeError("ticker must be a string")

    if value not in PROJECT_TICKERS:
        raise ValueError(
            "ticker is not in the approved V1 project universe"
        )

    return value


def validate_evaluation_group(
    ticker: str,
    evaluation_group: str,
) -> str:
    validate_ticker(ticker)

    if type(evaluation_group) is not str:
        raise TypeError("evaluation group must be a string")

    if ticker == "ITC":
        if evaluation_group != "EXPLORATORY":
            raise ValueError("ITC must use the EXPLORATORY evaluation group")
    elif evaluation_group != "PRIMARY":
        raise ValueError("primary project tickers must use PRIMARY")

    return evaluation_group


def validate_safe_relative_path(value: str) -> str:
    if type(value) is not str:
        raise TypeError("relative path must be a string")

    if not value or "\x00" in value or "\\" in value:
        raise ValueError("invalid relative path")

    if value.startswith("/") or re.match(r"^[A-Za-z]:", value):
        raise ValueError("path must be relative")

    parts = value.split("/")

    if any(part in ("", ".", "..") for part in parts):
        raise ValueError("path contains an unsafe component")

    path = PurePosixPath(value)

    if path.is_absolute():
        raise ValueError("path must be relative")

    return value
