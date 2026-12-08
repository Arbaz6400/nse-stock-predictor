
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw_v2")

EVENTS = {
    "HDFCBANK.NS.csv": ("2025-08-26", 2.0),
    "RELIANCE.NS.csv": ("2024-10-28", 2.0),
}

for filename, (event_date, ratio) in EVENTS.items():
    df = pd.read_csv(RAW_DIR / filename)

    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    event_date = pd.Timestamp(event_date)
    idx = df.index[df["Date"] == event_date][0]

    before = df.iloc[idx - 1]
    event = df.iloc[idx]
    after = df.iloc[idx + 1]

    print("\n" + "=" * 70)
    print(filename)
    print("=" * 70)

    print(f"Split ratio: {ratio}:1")
    print(f"Previous close: {before['Close']:.2f}")
    print(f"Event-date close: {event['Close']:.2f}")
    print(f"Next-session close: {after['Close']:.2f}")

    print(f"Previous volume: {before['Volume']:.0f}")
    print(f"Event-date volume: {event['Volume']:.0f}")
    print(f"Next-session volume: {after['Volume']:.0f}")

    print(
        "\nPrice ratio, event / previous:",
        round(event["Close"] / before["Close"], 4)
    )

    print(
        "Volume ratio, event / previous:",
        round(event["Volume"] / before["Volume"], 4)
    )
