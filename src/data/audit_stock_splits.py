
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw_v2")

SPLIT_EVENTS = {
    "HDFCBANK.NS.csv": ["2025-08-26"],
    "RELIANCE.NS.csv": ["2024-10-28"],
}

for filename, dates in SPLIT_EVENTS.items():
    path = RAW_DIR / filename
    df = pd.read_csv(path)

    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    print("\n" + "=" * 85)
    print(filename)
    print("=" * 85)

    for event_date in dates:
        event_date = pd.Timestamp(event_date)

        index = df.index[df["Date"] == event_date]

        if len(index) == 0:
            print(f"\nEvent date not found: {event_date.date()}")
            continue

        i = index[0]

        window = df.iloc[max(0, i - 5):min(len(df), i + 6)]

        print(f"\nSplit event: {event_date.date()}")
        print(
            window[
                [
                    "Date",
                    "Open",
                    "High",
                    "Low",
                    "Close",
                    "Adj Close",
                    "Volume",
                    "Stock Splits",
                ]
            ].to_string(index=False)
        )
