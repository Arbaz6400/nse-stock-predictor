
from pathlib import Path
import pandas as pd
import numpy as np


# ------------------------------------------------------------
# CONFIGURATION
# ------------------------------------------------------------

DATA_DIR = Path("data/clean_v4")
REPORT_DIR = Path("reports")

ANOMALY_REPORT = REPORT_DIR / "full_daily_data_anomalies.csv"
SUMMARY_REPORT = REPORT_DIR / "full_daily_data_quality_summary.csv"

PRICE_MOVE_THRESHOLD = 5.0       # Absolute daily return (%)
VOLUME_SPIKE_THRESHOLD = 5.0     # Versus previous 20-day median
VOLUME_COLLAPSE_THRESHOLD = 0.20
FACTOR_CHANGE_THRESHOLD = 0.00001


# ------------------------------------------------------------
# HELPERS
# ------------------------------------------------------------

def add_reason(reasons, reason):
    reasons.append(reason)


def safe_float(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return np.nan


# ------------------------------------------------------------
# LOAD ALL STOCK FILES
# ------------------------------------------------------------

files = sorted(DATA_DIR.glob("*.NS.csv"))

if not files:
    raise FileNotFoundError(
        f"No stock CSV files found in {DATA_DIR}"
    )

REPORT_DIR.mkdir(parents=True, exist_ok=True)

all_anomalies = []
all_summaries = []

total_rows = 0

for file_path in files:

    ticker = file_path.name.replace(".NS.csv", "")

    df = pd.read_csv(file_path)

    required = [
        "Date", "Open", "High", "Low",
        "Close", "Adj Close", "Volume"
    ]

    missing_columns = [
        col for col in required if col not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{ticker}: Missing columns: {missing_columns}"
        )

    df["Date"] = pd.to_datetime(
        df["Date"], errors="coerce"
    )

    numeric_columns = [
        "Open", "High", "Low",
        "Close", "Adj Close", "Volume"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(
            df[col], errors="coerce"
        )

    if "Dividends" in df.columns:
        df["Dividends"] = pd.to_numeric(
            df["Dividends"], errors="coerce"
        ).fillna(0)
    else:
        df["Dividends"] = 0.0

    df = df.sort_values("Date").reset_index(drop=True)

    total_rows += len(df)

    # --------------------------------------------------------
    # DAILY METRICS
    # --------------------------------------------------------

    df["Daily_Return_Pct"] = (
        df["Close"].pct_change() * 100
    )

    df["Previous_20D_Median_Volume"] = (
        df["Volume"]
        .shift(1)
        .rolling(window=20, min_periods=10)
        .median()
    )

    df["Volume_Ratio_20D"] = (
        df["Volume"] /
        df["Previous_20D_Median_Volume"]
    )

    df["Adjustment_Factor"] = (
        df["Adj Close"] / df["Close"]
    )

    df["Adjustment_Factor_Change"] = (
        df["Adjustment_Factor"].diff()
    )

    df["Adjustment_Factor_Change_Pct"] = (
        df["Adjustment_Factor"].pct_change() * 100
    )

    # --------------------------------------------------------
    # STRUCTURAL CHECKS
    # --------------------------------------------------------

    duplicate_count = int(df["Date"].duplicated().sum())
    invalid_date_count = int(df["Date"].isna().sum())

    missing_value_count = int(
        df[numeric_columns].isna().any(axis=1).sum()
    )

    zero_volume_count = int(
        (df["Volume"] <= 0).sum()
    )

    invalid_ohlc = (
        (df["High"] < df["Low"])
        | (df["High"] < df["Open"])
        | (df["High"] < df["Close"])
        | (df["Low"] > df["Open"])
        | (df["Low"] > df["Close"])
        | (df[["Open", "High", "Low", "Close"]] <= 0).any(axis=1)
    )

    invalid_ohlc_count = int(invalid_ohlc.sum())

    # --------------------------------------------------------
    # BUILD ANOMALY RECORDS
    # --------------------------------------------------------

    stock_anomaly_count = 0

    for index, row in df.iterrows():

        reasons = []

        daily_return = safe_float(
            row["Daily_Return_Pct"]
        )

        volume_ratio = safe_float(
            row["Volume_Ratio_20D"]
        )

        factor_change = safe_float(
            row["Adjustment_Factor_Change"]
        )

        factor_change_pct = safe_float(
            row["Adjustment_Factor_Change_Pct"]
        )

        dividend = safe_float(row["Dividends"])

        # Large daily price movement.
        if (
            pd.notna(daily_return)
            and abs(daily_return) >= PRICE_MOVE_THRESHOLD
        ):
            add_reason(
                reasons,
                "LARGE_DAILY_PRICE_MOVE"
            )

        # Unusual volume.
        if (
            pd.notna(volume_ratio)
            and volume_ratio >= VOLUME_SPIKE_THRESHOLD
        ):
            add_reason(
                reasons,
                "UNUSUAL_VOLUME_SPIKE"
            )

        elif (
            pd.notna(volume_ratio)
            and volume_ratio <= VOLUME_COLLAPSE_THRESHOLD
        ):
            add_reason(
                reasons,
                "UNUSUAL_VOLUME_COLLAPSE"
            )

        # Invalid OHLC.
        if bool(invalid_ohlc.iloc[index]):
            add_reason(
                reasons,
                "INVALID_OHLC"
            )

        # Missing or invalid values.
        if row[numeric_columns].isna().any():
            add_reason(
                reasons,
                "MISSING_OR_INVALID_NUMERIC_VALUE"
            )

        # Zero or negative volume.
        if safe_float(row["Volume"]) <= 0:
            add_reason(
                reasons,
                "ZERO_OR_NEGATIVE_VOLUME"
            )

        # Adjustment factor changes.
        if (
            pd.notna(factor_change)
            and abs(factor_change) >= FACTOR_CHANGE_THRESHOLD
        ):
            if dividend > 0:
                add_reason(
                    reasons,
                    "ADJUSTMENT_FACTOR_CHANGE_WITH_DIVIDEND"
                )
            else:
                add_reason(
                    reasons,
                    "ADJUSTMENT_FACTOR_CHANGE_WITHOUT_DIVIDEND"
                )

        if reasons:

            stock_anomaly_count += 1

            all_anomalies.append({
                "Ticker": ticker,
                "Date": (
                    row["Date"].strftime("%Y-%m-%d")
                    if pd.notna(row["Date"])
                    else None
                ),
                "Daily_Return_Pct": daily_return,
                "Volume": safe_float(row["Volume"]),
                "Previous_20D_Median_Volume": safe_float(
                    row["Previous_20D_Median_Volume"]
                ),
                "Volume_Ratio_20D": volume_ratio,
                "Adjustment_Factor": safe_float(
                    row["Adjustment_Factor"]
                ),
                "Adjustment_Factor_Change": factor_change,
                "Adjustment_Factor_Change_Pct": factor_change_pct,
                "Dividend": dividend,
                "Reasons": ";".join(reasons),
            })

    # --------------------------------------------------------
    # STOCK SUMMARY
    # --------------------------------------------------------

    factor_changes = (
        df["Adjustment_Factor_Change"].abs()
        >= FACTOR_CHANGE_THRESHOLD
    )

    expected_factor_changes = (
        factor_changes & (df["Dividends"] > 0)
    )

    unexpected_factor_changes = (
        factor_changes & (df["Dividends"] <= 0)
    )

    all_summaries.append({
        "Ticker": ticker,
        "Rows": len(df),
        "First_Date": (
            df["Date"].min().strftime("%Y-%m-%d")
            if df["Date"].notna().any()
            else None
        ),
        "Last_Date": (
            df["Date"].max().strftime("%Y-%m-%d")
            if df["Date"].notna().any()
            else None
        ),
        "Duplicate_Dates": duplicate_count,
        "Invalid_Dates": invalid_date_count,
        "Rows_With_Missing_Numeric_Values": missing_value_count,
        "Zero_Or_Negative_Volume_Rows": zero_volume_count,
        "Invalid_OHLC_Rows": invalid_ohlc_count,
        "Large_Price_Moves": int(
            (df["Daily_Return_Pct"].abs()
             >= PRICE_MOVE_THRESHOLD).sum()
        ),
        "Volume_Spikes": int(
            (df["Volume_Ratio_20D"]
             >= VOLUME_SPIKE_THRESHOLD).sum()
        ),
        "Volume_Collapses": int(
            (df["Volume_Ratio_20D"]
             <= VOLUME_COLLAPSE_THRESHOLD).sum()
        ),
        "Adjustment_Factor_Changes": int(
            factor_changes.sum()
        ),
        "Factor_Changes_With_Dividends": int(
            expected_factor_changes.sum()
        ),
        "Factor_Changes_Without_Dividends": int(
            unexpected_factor_changes.sum()
        ),
        "Rows_Flagged_For_Review": stock_anomaly_count,
    })


# ------------------------------------------------------------
# SAVE REPORTS
# ------------------------------------------------------------

anomalies = pd.DataFrame(all_anomalies)
summary = pd.DataFrame(all_summaries)

if not anomalies.empty:
    anomalies = anomalies.sort_values(
        ["Ticker", "Date"]
    )

anomalies.to_csv(ANOMALY_REPORT, index=False)
summary.to_csv(SUMMARY_REPORT, index=False)


# ------------------------------------------------------------
# PRINT SUMMARY
# ------------------------------------------------------------

print("=" * 75)
print("FULL DAILY MARKET DATA ANOMALY SCAN")
print("=" * 75)

print(f"Stocks scanned       : {len(files)}")
print(f"Total daily rows     : {total_rows}")
print(
    f"Rows flagged         : "
    f"{len(anomalies)}"
)

print("\nSTRUCTURAL DATA QUALITY:")

structural_columns = [
    "Ticker",
    "Rows",
    "Duplicate_Dates",
    "Invalid_Dates",
    "Rows_With_Missing_Numeric_Values",
    "Zero_Or_Negative_Volume_Rows",
    "Invalid_OHLC_Rows",
]

print(
    summary[structural_columns].to_string(index=False)
)

print("\nADJUSTMENT FACTOR CHECK:")

factor_columns = [
    "Ticker",
    "Adjustment_Factor_Changes",
    "Factor_Changes_With_Dividends",
    "Factor_Changes_Without_Dividends",
]

print(
    summary[factor_columns].to_string(index=False)
)

print("\nANOMALY COUNTS:")

anomaly_columns = [
    "Ticker",
    "Large_Price_Moves",
    "Volume_Spikes",
    "Volume_Collapses",
    "Rows_Flagged_For_Review",
]

print(
    summary[anomaly_columns].to_string(index=False)
)

print("\nREPORTS SAVED:")
print(ANOMALY_REPORT)
print(SUMMARY_REPORT)

print("\nSource market data modified: NO")
print("Training data modified: NO")

