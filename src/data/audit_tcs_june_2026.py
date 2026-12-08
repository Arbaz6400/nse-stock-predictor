
from pathlib import Path
import pandas as pd

DATES = ["2026-06-02", "2026-06-03"]

DATA_FILE = Path("data/clean_v4/TCS.NS.csv")

NSE_FILES = {
    "2026-06-02": Path("BhavCopy_NSE_CM_0_0_0_20260602_F_0000.csv"),
    "2026-06-03": Path("BhavCopy_NSE_CM_0_0_0_20260603_F_0000.csv"),
}

nse_columns = {
    "Open": "OpnPric",
    "High": "HghPric",
    "Low": "LwPric",
    "Close": "ClsPric",
    "Volume": "TtlTradgVol",
}

yahoo = pd.read_csv(DATA_FILE)
yahoo["Date"] = pd.to_datetime(yahoo["Date"]).dt.strftime("%Y-%m-%d")

all_pass = True

for date in DATES:
    print("\n" + "=" * 70)
    print(f"TCS | {date}")
    print("=" * 70)

    nse_file = NSE_FILES[date]

    if not nse_file.exists():
        print(f"ERROR: Missing NSE file: {nse_file}")
        all_pass = False
        continue

    nse = pd.read_csv(nse_file)
    nse["TradDt"] = pd.to_datetime(
        nse["TradDt"], errors="coerce"
    ).dt.strftime("%Y-%m-%d")

    nse_row = nse[
        (nse["TradDt"] == date)
        & (nse["TckrSymb"] == "TCS")
        & (nse["SctySrs"] == "EQ")
    ]

    yahoo_row = yahoo[yahoo["Date"] == date]

    if len(nse_row) != 1:
        print(f"ERROR: Expected one NSE TCS EQ row, found {len(nse_row)}")
        all_pass = False
        continue

    if len(yahoo_row) != 1:
        print(f"ERROR: Expected one Yahoo row, found {len(yahoo_row)}")
        all_pass = False
        continue

    nse_row = nse_row.iloc[0]
    yahoo_row = yahoo_row.iloc[0]

    print(f"{'Field':<10} {'NSE':>16} {'Yahoo':>16} {'Difference':>16}")
    print("-" * 62)

    for field, source_column in nse_columns.items():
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

print("\n" + "=" * 70)
print("OVERALL:", "PASS" if all_pass else "CHECK REQUIRED")
print("Source data modified: NO")
print("Training data modified: NO")
