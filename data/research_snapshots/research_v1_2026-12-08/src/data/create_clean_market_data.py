
import pandas as pd
from pathlib import Path

RAW_DIR = Path("data/raw_v2")
CLEAN_DIR = Path("data/clean_v4")

CLEAN_DIR.mkdir(parents=True, exist_ok=True)

tickers = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]

holiday = "2026-01-15"

for ticker in tickers:
    source = RAW_DIR / f"{ticker}.NS.csv"
    destination = CLEAN_DIR / f"{ticker}.NS.csv"

    df = pd.read_csv(source)

    before = len(df)

    # Remove the known NSE holiday placeholder
    df = df[df["Date"] != holiday].copy()

    after = len(df)

    df.to_csv(destination, index=False)

    print(
        f"{ticker}: {before} -> {after} rows | "
        f"Removed: {before - after}"
    )

print("\nClean market data created:", CLEAN_DIR)
