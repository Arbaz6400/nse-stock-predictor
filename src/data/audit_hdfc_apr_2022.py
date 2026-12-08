
from pathlib import Path
import pandas as pd

date = "2022-04-04"

nse_file = Path("cm04APR2022bhav.csv")
yahoo_file = Path("data/clean_v4/HDFCBANK.NS.csv")

nse = pd.read_csv(nse_file)
yahoo = pd.read_csv(yahoo_file)

print("NSE columns:", list(nse.columns))

nse.columns = nse.columns.str.strip()

row = nse[
    (nse["SYMBOL"].astype(str).str.strip() == "HDFCBANK")
    & (nse["SERIES"].astype(str).str.strip() == "EQ")
]

yahoo["Date"] = pd.to_datetime(yahoo["Date"]).dt.strftime("%Y-%m-%d")
yahoo_row = yahoo[yahoo["Date"] == date]

if len(row) != 1:
    raise ValueError(f"Expected one NSE HDFCBANK row, found {len(row)}")

if len(yahoo_row) != 1:
    raise ValueError(f"Expected one Yahoo row, found {len(yahoo_row)}")

row = row.iloc[0]
yahoo_row = yahoo_row.iloc[0]

fields = {
    "Open": "OPEN",
    "High": "HIGH",
    "Low": "LOW",
    "Close": "CLOSE",
    "Volume": "TOTTRDQTY",
}

all_pass = True

print("\n" + "=" * 70)
print(f"HDFCBANK | {date}")
print("=" * 70)
print(f"{'Field':<10} {'NSE':>16} {'Yahoo':>16} {'Difference':>16}")
print("-" * 62)

for field, column in fields.items():
    official = float(row[column])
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
