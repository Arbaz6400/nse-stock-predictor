from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/clean_v4")
PREVIEW_FILE = Path("reports/eligible_targets_preview.csv")

targets = pd.read_csv(PREVIEW_FILE)
targets["Start_Date"] = pd.to_datetime(targets["Start_Date"])
targets["End_Date"] = pd.to_datetime(targets["End_Date"])

extreme = targets[
    targets["Eligible"]
    & (targets["Target_Return_5D_Pct"].abs() > 10)
].sort_values("Target_Return_5D_Pct", key=abs, ascending=False)

print("\nEXTREME TARGET WINDOWS")
print("=" * 90)
print(
    extreme[
        ["Ticker", "Start_Date", "End_Date", "Target_Return_5D_Pct"]
    ].to_string(index=False)
)

for ticker in sorted(extreme["Ticker"].unique()):
    path = DATA_DIR / f"{ticker}.NS.csv"
    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    selected = extreme[extreme["Ticker"] == ticker]
    windows = sorted(
        zip(selected["Start_Date"], selected["End_Date"])
    )

    # Merge overlapping windows so the daily data is printed only once.
    clusters = []
    for start, end in windows:
        if not clusters or start > clusters[-1][1]:
            clusters.append([start, end])
        else:
            clusters[-1][1] = max(clusters[-1][1], end)

    print(f"\n\n{'=' * 90}")
    print(f"{ticker} - DAILY PRICE INSPECTION")
    print("=" * 90)

    for start, end in clusters:
        start_idx = df.index[df["Date"] == start]
        end_idx = df.index[df["Date"] == end]

        if len(start_idx) == 0 or len(end_idx) == 0:
            print(f"Missing date: {start.date()} or {end.date()}")
            continue

        first = max(0, start_idx[0] - 1)
        last = end_idx[0]

        section = df.iloc[first:last + 1].copy()

        section["Dividend_Factor"] = (
            section["Adj Close"] / section["Close"]
        )
        section["Daily_Close_Return_Pct"] = (
            section["Close"].pct_change() * 100
        )
        section["Daily_Adj_Return_Pct"] = (
            section["Adj Close"].pct_change() * 100
        )

        print(
            f"\nPeriod: {start.date()} to {end.date()}"
        )
        print(
            section[
                [
                    "Date", "Open", "High", "Low", "Close",
                    "Adj Close", "Volume", "Dividends",
                    "Stock Splits", "Dividend_Factor",
                    "Daily_Close_Return_Pct",
                    "Daily_Adj_Return_Pct",
                ]
            ].round(4).to_string(index=False)
        )

print("\n\nInspection complete.")
print("Source data modified: NO")
print("Training data modified: NO")