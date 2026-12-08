
import pandas as pd

original = pd.read_csv(
    "data/raw_v2/HDFCBANK.NS.csv.pre_repair"
)

repaired = pd.read_csv(
    "data/raw_v2/HDFCBANK.NS.csv"
)

dates = ["2025-03-17", "2025-03-18", "2025-03-19"]

columns = [
    "Date", "Open", "High", "Low",
    "Close", "Volume"
]

for name, df in [
    ("ORIGINAL BACKUP", original),
    ("REPAIRED DATA", repaired)
]:
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")

    print(f"\n{name}")
    print(
        df[df["Date"].isin(dates)][columns]
        .to_string(index=False)
    )
