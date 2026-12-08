import pandas as pd
from pathlib import Path

events = [
    {
        "ticker": "HDFCBANK",
        "dates": ["2025-08-25", "2025-08-28"],
        "nse_files": [
            "BhavCopy_NSE_CM_0_0_0_20250825_F_0000.csv",
            "BhavCopy_NSE_CM_0_0_0_20250828_F_0000.csv",
        ],
    },
    {
        "ticker": "RELIANCE",
        "dates": ["2024-10-25", "2024-10-29"],
        "nse_files": [
            "BhavCopy_NSE_CM_0_0_0_20241025_F_0000.csv",
            "BhavCopy_NSE_CM_0_0_0_20241029_F_0000.csv",
        ],
    },
]

price_columns = {
    "Open": "OpnPric",
    "High": "HghPric",
    "Low": "LwPric",
    "Close": "ClsPric",
}

results = []

for event in events:
    ticker = event["ticker"]

    yahoo_file = Path(
        f"data/raw_v2/{ticker}.NS.csv.pre_repair"
    )

    yahoo = pd.read_csv(yahoo_file)
    yahoo["Date"] = pd.to_datetime(yahoo["Date"]).dt.date

    print("\n" + "=" * 85)
    print(f"{ticker} | OFFICIAL NSE vs ORIGINAL YAHOO")
    print("=" * 85)

    for date, nse_file in zip(event["dates"], event["nse_files"]):

        official = pd.read_csv(nse_file)
        official.columns = official.columns.str.strip()

        official["TradDt"] = pd.to_datetime(
            official["TradDt"],
            format="%Y-%m-%d"
        ).dt.date

        official = official[
            (official["TckrSymb"].str.strip() == ticker)
            & (official["SctySrs"].str.strip() == "EQ")
            & (official["TradDt"] == pd.Timestamp(date).date())
        ]

        if len(official) != 1:
            print(
                f"\n{date}: Expected one NSE equity record, "
                f"found {len(official)}"
            )
            continue

        nse = official.iloc[0]

        yahoo_rows = yahoo[
            yahoo["Date"] == pd.Timestamp(date).date()
        ]

        if len(yahoo_rows) != 1:
            print(
                f"\n{date}: Expected one Yahoo record, "
                f"found {len(yahoo_rows)}"
            )
            continue

        y = yahoo_rows.iloc[0]

        print(f"\nDATE: {date}")
        print("-" * 85)

        for yahoo_col, nse_col in price_columns.items():

            nse_value = float(nse[nse_col])
            yahoo_value = float(y[yahoo_col])

            ratio = (
                nse_value / yahoo_value
                if yahoo_value != 0 else float("nan")
            )

            print(
                f"{yahoo_col:<12} "
                f"NSE={nse_value:>12.4f} "
                f"Yahoo={yahoo_value:>12.4f} "
                f"Ratio={ratio:.6f}"
            )

            results.append({
                "Ticker": ticker,
                "Date": date,
                "Field": yahoo_col,
                "NSE_Value": nse_value,
                "Yahoo_Value": yahoo_value,
                "NSE_Yahoo_Ratio": ratio,
            })

        nse_volume = float(nse["TtlTradgVol"])
        yahoo_volume = float(y["Volume"])

        volume_ratio = (
            yahoo_volume / nse_volume
            if nse_volume != 0 else float("nan")
        )

        print(
            f"{'Volume':<12} "
            f"NSE={nse_volume:>12.0f} "
            f"Yahoo={yahoo_volume:>12.0f} "
            f"Ratio={volume_ratio:.6f}"
        )

        results.append({
            "Ticker": ticker,
            "Date": date,
            "Field": "Volume",
            "NSE_Value": nse_volume,
            "Yahoo_Value": yahoo_volume,
            "NSE_Yahoo_Ratio": volume_ratio,
        })

output_dir = Path("reports")
output_dir.mkdir(parents=True, exist_ok=True)

output_file = output_dir / "bonus_adjustment_audit.csv"

result_df = pd.DataFrame(results)
result_df.to_csv(output_file, index=False)

print("\n" + "=" * 85)
print("AUDIT SUMMARY")
print("=" * 85)
print(f"Total comparisons: {len(result_df)}")
print(f"Report saved: {output_file}")

if len(result_df) == 20:
    print("PASS: All expected comparisons completed.")
else:
    print("WARNING: Some comparisons are missing. Investigate before accepting.")