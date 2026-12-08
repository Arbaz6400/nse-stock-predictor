
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw_v2")
REPORT_DIR = Path("reports")

REPORT_DIR.mkdir(parents=True, exist_ok=True)

extreme = pd.read_csv(
    REPORT_DIR / "extreme_target_return_audit.csv"
)

extreme["Start_Date"] = pd.to_datetime(extreme["Start_Date"])
extreme["End_Date"] = pd.to_datetime(extreme["End_Date"])

daily_results = []

for ticker in sorted(extreme["Ticker"].unique()):
    path = RAW_DIR / f"{ticker}.NS.csv"

    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    df["Raw_Daily_Return_Pct"] = (
        df["Close"].pct_change() * 100
    )

    df["Adjusted_Daily_Return_Pct"] = (
        df["Adj Close"].pct_change() * 100
    )

    df["Open_Gap_Pct"] = (
        (df["Open"] / df["Close"].shift(1) - 1) * 100
    )

    df["Intraday_Range_Pct"] = (
        (df["High"] - df["Low"]) / df["Close"].shift(1) * 100
    )

    relevant_dates = set()

    for _, target in extreme[
        extreme["Ticker"] == ticker
    ].iterrows():
        dates = df.loc[
            (df["Date"] >= target["Start_Date"])
            & (df["Date"] <= target["End_Date"]),
            "Date",
        ]

        relevant_dates.update(dates.tolist())

    selected = df[df["Date"].isin(relevant_dates)].copy()

    for _, row in selected.iterrows():
        daily_results.append({
            "Ticker": ticker,
            "Date": row["Date"].date(),
            "Open": row["Open"],
            "High": row["High"],
            "Low": row["Low"],
            "Close": row["Close"],
            "Volume": row["Volume"],
            "Raw_Daily_Return_Pct": row["Raw_Daily_Return_Pct"],
            "Adjusted_Daily_Return_Pct": row["Adjusted_Daily_Return_Pct"],
            "Open_Gap_Pct": row["Open_Gap_Pct"],
            "Intraday_Range_Pct": row["Intraday_Range_Pct"],
            "Dividend": row.get("Dividends", 0),
            "Stock_Split": row.get("Stock Splits", 0),
        })

daily = pd.DataFrame(daily_results)

daily["Abs_Daily_Return"] = (
    daily["Raw_Daily_Return_Pct"].abs()
)

daily = daily.sort_values(
    "Abs_Daily_Return", ascending=False
)

daily = daily.drop(columns="Abs_Daily_Return")

output = REPORT_DIR / "extreme_daily_move_audit.csv"
daily.to_csv(output, index=False)

print("\nDAILY MOVES INSIDE EXTREME TARGET WINDOWS")
print("=" * 75)

print(f"Unique ticker/date observations: {len(daily)}")

print("\nDaily close-to-close moves above 5%:")
large_moves = daily[
    daily["Raw_Daily_Return_Pct"].abs() > 5
]

if large_moves.empty:
    print("None found.")
else:
    print(
        large_moves[
            [
                "Ticker",
                "Date",
                "Raw_Daily_Return_Pct",
                "Adjusted_Daily_Return_Pct",
                "Open_Gap_Pct",
                "Intraday_Range_Pct",
                "Volume",
                "Dividend",
                "Stock_Split",
            ]
        ].round(4).to_string(index=False)
    )

print("\nLargest 25 daily moves:")
print(
    daily.head(25)[
        [
            "Ticker",
            "Date",
            "Raw_Daily_Return_Pct",
            "Adjusted_Daily_Return_Pct",
            "Open_Gap_Pct",
            "Intraday_Range_Pct",
            "Volume",
        ]
    ].round(4).to_string(index=False)
)

print(f"\nFull report saved: {output}")
print("\nSource data modified: NO")
print("Training datasets modified: NO")

