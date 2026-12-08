
import pandas as pd
from pathlib import Path
from shutil import copy2

official = {
    "HDFCBANK": [1728.00, 1737.40, 1715.05, 1732.20, 10953589],
    "INFY": [1597.65, 1612.90, 1582.35, 1609.35, 6298054],
    "RELIANCE": [1244.70, 1248.35, 1235.00, 1238.80, 15745877],
    "TCS": [3502.35, 3556.95, 3478.45, 3552.45, 3069109],
}

date = pd.Timestamp("2025-03-18")

for ticker, values in official.items():
    path = Path(f"data/raw_v2/{ticker}.NS.csv")
    backup = path.with_suffix(".csv.pre_repair")

    if not backup.exists():
        copy2(path, backup)

    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])

    matches = df.index[df["Date"] == date]

    if len(matches) != 1:
        raise ValueError(f"{ticker}: unexpected row count: {len(matches)}")

    idx = matches[0]
    old_factor = df.loc[idx, "Adj Close"] / df.loc[idx, "Close"]

    open_, high, low, close, volume = values

    if ticker == "HDFCBANK":
        open_, high, low, close = [
            x / 2 for x in [open_, high, low, close]
        ]

    df.loc[idx, ["Open", "High", "Low", "Close"]] = [
        open_, high, low, close
    ]

    if ticker == "HDFCBANK":
        volume *= 2

    df.loc[idx, "Volume"] = volume
    df.loc[idx, "Adj Close"] = close * old_factor

    df.to_csv(path, index=False)

    print(f"{ticker}: repaired successfully")

print("Repair completed. Original backups preserved.")
