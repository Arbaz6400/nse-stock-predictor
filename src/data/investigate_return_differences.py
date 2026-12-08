
from pathlib import Path

import pandas as pd


# ---------------------------------------------------------
# Configuration
# ---------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "clean_v4"

HORIZON = 5
TOP_N = 15

required_columns = [
    "Date",
    "Close",
    "Adj Close",
    "Dividends",
    "Stock Splits",
]


# ---------------------------------------------------------
# Load data and calculate five-session returns
# ---------------------------------------------------------

all_results = []
stock_data = {}

files = sorted(DATA_DIR.glob("*.NS.csv"))

if not files:
    raise FileNotFoundError(
        f"No stock CSV files found in {DATA_DIR}"
    )

for file in files:
    ticker = file.stem.replace(".NS", "")

    print(f"Investigating {ticker}...")

    df = pd.read_csv(file)

    missing_columns = [
        column
        for column in required_columns
        if column not in df.columns
    ]

    if missing_columns:
        raise ValueError(
            f"{ticker}: Missing columns {missing_columns}"
        )

    df["Date"] = pd.to_datetime(df["Date"])

    df = (
        df.sort_values("Date")
        .drop_duplicates(subset=["Date"])
        .reset_index(drop=True)
    )

    # Dividend-adjustment factor
    df["Adjustment_Factor"] = (
        df["Adj Close"] / df["Close"]
    )

    # Five trading-session forward returns
    df["Raw_Return"] = (
        df["Close"].shift(-HORIZON) / df["Close"]
    ) - 1

    df["Adjusted_Return"] = (
        df["Adj Close"].shift(-HORIZON) / df["Adj Close"]
    ) - 1

    # Difference in percentage points
    df["Difference_pp"] = (
        df["Adjusted_Return"] - df["Raw_Return"]
    ) * 100

    valid = df.dropna(
        subset=[
            "Raw_Return",
            "Adjusted_Return",
            "Difference_pp",
        ]
    )

    for _, row in valid.iterrows():
        all_results.append({
            "Ticker": ticker,
            "Date": row["Date"],
            "Raw_Return": row["Raw_Return"],
            "Adjusted_Return": row["Adjusted_Return"],
            "Difference_pp": row["Difference_pp"],
            "Absolute_Difference_pp": abs(
                row["Difference_pp"]
            ),
        })

    # Keep the complete DataFrame for corporate-action checks
    stock_data[ticker] = df


# ---------------------------------------------------------
# Select the largest adjustment differences
# ---------------------------------------------------------

results = pd.DataFrame(all_results)

if results.empty:
    raise ValueError("No valid five-session return records found.")

top = (
    results.sort_values(
        "Absolute_Difference_pp",
        ascending=False,
    )
    .head(TOP_N)
)


# ---------------------------------------------------------
# Investigate corporate actions in each selected window
# ---------------------------------------------------------

print("\n")
print("=" * 70)
print("INVESTIGATION OF LARGEST FIVE-SESSION RETURN DIFFERENCES")
print("=" * 70)

for _, row in top.iterrows():

    ticker = row["Ticker"]
    df = stock_data[ticker]

    start_date = row["Date"]

    matching_indices = df.index[
        df["Date"] == start_date
    ]

    if len(matching_indices) == 0:
        print(f"\nCould not find {ticker} date {start_date}")
        continue

    start_idx = matching_indices[0]

    # Start date plus the next five trading sessions
    window = df.iloc[
        start_idx:start_idx + HORIZON + 1
    ]

    if len(window) < HORIZON + 1:
        print(f"\nIncomplete window for {ticker} on {start_date}")
        continue

    actions = window[
        (window["Dividends"].fillna(0) != 0)
        | (window["Stock Splits"].fillna(0) != 0)
    ]

    print("\n" + "=" * 70)

    print(
        f"{ticker} | Start: {start_date.date()}"
    )

    print(
        f"End: {window.iloc[-1]['Date'].date()}"
    )

    print(
        f"Raw return:      {row['Raw_Return'] * 100:.4f}%"
    )

    print(
        f"Adjusted return: {row['Adjusted_Return'] * 100:.4f}%"
    )

    print(
        f"Difference:      {row['Difference_pp']:.4f} pp"
    )

    print(
        "Adjustment factor:",
        f"{window.iloc[0]['Adjustment_Factor']:.6f}",
        "->",
        f"{window.iloc[-1]['Adjustment_Factor']:.6f}",
    )

    if actions.empty:

        print("Corporate actions in window: NONE")

    else:

        print("Corporate actions in window:")

        print(
            actions[
                ["Date", "Dividends", "Stock Splits"]
            ].to_string(index=False)
        )


# ---------------------------------------------------------
# Summary
# ---------------------------------------------------------

print("\n")
print("=" * 70)
print("INVESTIGATION SUMMARY")
print("=" * 70)

print(f"Stocks investigated: {len(stock_data)}")
print(f"Total valid return records: {len(results)}")
print(f"Top differences displayed: {len(top)}")

print(
    "Largest absolute difference:",
    f"{top['Absolute_Difference_pp'].max():.4f} pp",
)

print(
    "Average absolute difference:",
    f"{results['Absolute_Difference_pp'].mean():.4f} pp",
)

print("\nInvestigation complete.")
