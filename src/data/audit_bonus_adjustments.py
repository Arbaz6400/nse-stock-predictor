
import pandas as pd
from pathlib import Path

events = {
    "HDFCBANK": "2025-08-26",
    "RELIANCE": "2024-10-28",
}

columns = ["Date", "Open", "High", "Low", "Close", "Volume", "Stock Splits"]

for ticker, event_date in events.items():
    print("\n" + "=" * 75)
    print(f"{ticker} | Bonus event: {event_date}")
    print("=" * 75)

    original = Path(f"data/raw_v2/{ticker}.NS.csv.pre_repair")
    repaired = Path(f"data/raw_v2/{ticker}.NS.csv")

    for label, path in [("ORIGINAL BACKUP", original), ("CURRENT DATA", repaired)]:
        df = pd.read_csv(path)
        df["Date"] = pd.to_datetime(df["Date"])

        event = pd.Timestamp(event_date)
        start = event - pd.Timedelta(days=7)
        end = event + pd.Timedelta(days=7)

        subset = df[
            (df["Date"] >= start) &
            (df["Date"] <= end)
        ][columns]

        print(f"\n--- {label} ---")
        print(subset.to_string(index=False))
