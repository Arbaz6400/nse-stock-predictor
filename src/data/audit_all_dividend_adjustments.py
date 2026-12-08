
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "clean_v4"

OUTPUT_DIR = PROJECT_ROOT / "reports"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

OUTPUT_FILE = OUTPUT_DIR / "dividend_adjustment_audit.csv"

REQUIRED_COLUMNS = [
    "Date",
    "Close",
    "Adj Close",
    "Dividends",
    "Stock Splits",
]


# ---------------------------------------------------------
# Audit every dividend event
# ---------------------------------------------------------

audit_records = []

files = sorted(DATA_DIR.glob("*.NS.csv"))

if not files:
    raise FileNotFoundError(
        f"No stock CSV files found in {DATA_DIR}"
    )

for file in files:

    ticker = file.stem.replace(".NS", "")

    df = pd.read_csv(file)

    missing = [
        column
        for column in REQUIRED_COLUMNS
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"{ticker}: Missing columns {missing}"
        )

    df["Date"] = pd.to_datetime(df["Date"])

    df = (
        df.sort_values("Date")
        .drop_duplicates(subset=["Date"])
        .reset_index(drop=True)
    )

    df["Adjustment_Factor"] = (
        df["Adj Close"] / df["Close"]
    )

    dividend_indices = df.index[
        df["Dividends"].fillna(0) != 0
    ]

    print(
        f"{ticker}: found {len(dividend_indices)} dividend events"
    )

    for idx in dividend_indices:

        event = df.iloc[idx]

        if idx == 0:
            audit_records.append({
                "Ticker": ticker,
                "Ex_Date": event["Date"],
                "Dividend": event["Dividends"],
                "Status": "NO_PREVIOUS_SESSION",
            })
            continue

        previous = df.iloc[idx - 1]

        previous_close = float(previous["Close"])
        dividend = float(event["Dividends"])

        factor_before = float(
            previous["Adjustment_Factor"]
        )

        factor_after = float(
            event["Adjustment_Factor"]
        )

        # Expected factor ratio if the dividend adjustment
        # is consistent with the previous closing price.
        if previous_close <= dividend or previous_close <= 0:

            expected_ratio = float("nan")
            observed_ratio = float("nan")
            error_percent = float("nan")
            status = "INVALID_PRICE_OR_DIVIDEND"

        else:

            expected_ratio = (
                previous_close / (previous_close - dividend)
            )

            observed_ratio = (
                factor_after / factor_before
            )

            error_percent = (
                (observed_ratio / expected_ratio) - 1
            ) * 100

            # Initial diagnostic tolerance.
            if abs(error_percent) <= 0.10:
                status = "PASS"
            else:
                status = "REVIEW"

        audit_records.append({
            "Ticker": ticker,
            "Previous_Date": previous["Date"],
            "Ex_Date": event["Date"],
            "Previous_Close": previous_close,
            "Dividend": dividend,
            "Factor_Before": factor_before,
            "Factor_After": factor_after,
            "Expected_Ratio": expected_ratio,
            "Observed_Ratio": observed_ratio,
            "Error_Percent": error_percent,
            "Status": status,
        })


# ---------------------------------------------------------
# Build report
# ---------------------------------------------------------

audit = pd.DataFrame(audit_records)

if audit.empty:
    raise ValueError("No dividend events found.")

audit.to_csv(OUTPUT_FILE, index=False)

print("\n")
print("=" * 85)
print("ALL DIVIDEND ADJUSTMENT AUDIT")
print("=" * 85)

print(f"Total dividend events: {len(audit)}")

print(
    "\nStatus counts:"
)

print(
    audit["Status"].value_counts(dropna=False).to_string()
)

valid = audit.dropna(
    subset=["Error_Percent"]
)

if not valid.empty:

    print("\nLargest adjustment discrepancies:")

    largest = (
        valid.assign(
            Absolute_Error=valid["Error_Percent"].abs()
        )
        .sort_values(
            "Absolute_Error",
            ascending=False,
        )
        .head(15)
    )

    display_columns = [
        "Ticker",
        "Previous_Date",
        "Ex_Date",
        "Previous_Close",
        "Dividend",
        "Expected_Ratio",
        "Observed_Ratio",
        "Error_Percent",
        "Status",
    ]

    print(
        largest[display_columns].to_string(
            index=False,
            float_format=lambda value: f"{value:.6f}",
        )
    )

print("\n")
print("=" * 85)
print("COMPLETE DIVIDEND AUDIT")
print("=" * 85)

print(
    audit.to_string(
        index=False,
        float_format=lambda value: f"{value:.6f}",
    )
)

print("\nReport saved to:")
print(OUTPUT_FILE)

print("\nAudit complete.")
