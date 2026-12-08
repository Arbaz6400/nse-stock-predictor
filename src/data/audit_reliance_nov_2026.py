
from pathlib import Path
import pandas as pd

date = "2026-11-02"

nse_file = Path("BhavCopy_NSE_CM_0_0_0_20261102_F_0000.csv")
yahoo_file = Path("data/clean_v4/RELIANCE.NS.csv")

if not nse_file.exists() or not yahoo_file.exists():
    raise FileNotFoundError("Required NSE or Yahoo CSV file is missing")

nse = pd.read_csv(nse_file)
nse["TradDt"] = pd.to_datetime(
    nse["TradDt"], errors="coerce"
).dt.strftime("%Y-%m-%d")

nse_row = nse[
    (nse["TradDt"] == date)
    & (nse["TckrSymb"] == "RELIANCE")
    & (nse["SctySrs"] == "EQ")
]

yahoo = pd.read_csv(yahoo_file)
yahoo["Date"] = pd.to_datetime(yahoo["Date"]).dt.strftime("%Y-%m-%d")
yahoo_row = yahoo[yahoo["Date"] == date]

if len(nse_row) != 1:
    raise ValueError(f"Expected one NSE RELIANCE EQ row, found {len(nse_row)}")

if len(yahoo_row) != 1:
    raise ValueError(f"Expected one Yahoo row, found {len(yahoo_row)}")

nse_row = nse_row.iloc[0]
yahoo_row = yahoo_row.iloc[0]

fields = {
    "Open": "OpnPric",
    "High": "HghPric",
    "Low": "LwPric",
    "Close": "ClsPric",
    "Volume": "TtlTradgVol",
}

all_pass = True

print("=" * 70)
print(f"RELIANCE | {date}")
print("=" * 70)
print(f"{'Field':<10} {'NSE':>16} {'Yahoo':>16} {'Difference':>16}")
print("-" * 62)

for field, source_column in fields.items():
    official = float(nse_row[source_column])
    downloaded = float(yahoo_row[field])
    difference = downloaded - official

    if field == "Volume":
        matched = difference == 0
        print(
            f"{field:<10} {official:>16,.0f} "
            f"{downloaded:>16,.0f} {difference:>16,.0f}"
        )
    else:
        matched = abs(difference) < 0.011
        print(
            f"{field:<10} {official:>16,.2f} "
            f"{downloaded:>16,.2f} {difference:>16,.4f}"
        )

    if not matched:
        all_pass = False

print("\nResult:", "PASS" if all_pass else "CHECK REQUIRED")
print("Source data modified: NO")
print("Training data modified: NO")
