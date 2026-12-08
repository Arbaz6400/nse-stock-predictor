
import pandas as pd
from pathlib import Path

tickers = [
    "HDFCBANK",
    "INFY",
    "ITC",
    "RELIANCE",
    "TCS",
]

nse_files = sorted(
    Path(".").glob("BhavCopy_NSE_CM_0_0_0_*_F_0000.csv")
)

results = []

price_fields = {
    "Open": "OpnPric",
    "High": "HghPric",
    "Low": "LwPric",
    "Close": "ClsPric",
}

for nse_file in nse_files:

    date_text = nse_file.name.split("_")[6]
    audit_date = pd.to_datetime(
        date_text, format="%Y%m%d"
    ).date()

    nse_df = pd.read_csv(nse_file)
    nse_df.columns = nse_df.columns.str.strip()

    nse_df["TradDt"] = pd.to_datetime(
        nse_df["TradDt"], format="%Y-%m-%d"
    ).dt.date

    print("\n" + "=" * 100)
    print(f"NSE DATE: {audit_date}")
    print("=" * 100)

    for ticker in tickers:

        backup = Path(
            f"data/raw_v2/{ticker}.NS.csv.pre_repair"
        )

        current = Path(
            f"data/raw_v2/{ticker}.NS.csv"
        )

        yahoo_file = backup if backup.exists() else current

        yahoo_df = pd.read_csv(yahoo_file)
        yahoo_df["Date"] = pd.to_datetime(
            yahoo_df["Date"]
        ).dt.date

        nse_rows = nse_df[
            (nse_df["TckrSymb"].str.strip() == ticker)
            & (nse_df["SctySrs"].str.strip() == "EQ")
            & (nse_df["TradDt"] == audit_date)
        ]

        yahoo_rows = yahoo_df[
            yahoo_df["Date"] == audit_date
        ]

        if len(nse_rows) != 1 or len(yahoo_rows) != 1:
            print(
                f"{ticker}: MISSING OR DUPLICATE "
                f"(NSE={len(nse_rows)}, Yahoo={len(yahoo_rows)})"
            )
            continue

        nse = nse_rows.iloc[0]
        yahoo = yahoo_rows.iloc[0]

        record = {
            "Date": str(audit_date),
            "Ticker": ticker,
            "Yahoo_File": yahoo_file.name,
        }

        price_ratios = []

        for yahoo_field, nse_field in price_fields.items():

            nse_value = float(nse[nse_field])
            yahoo_value = float(yahoo[yahoo_field])

            ratio = (
                nse_value / yahoo_value
                if yahoo_value != 0 else float("nan")
            )

            record[f"{yahoo_field}_NSE"] = nse_value
            record[f"{yahoo_field}_Yahoo"] = yahoo_value
            record[f"{yahoo_field}_Ratio"] = ratio

            price_ratios.append(ratio)

        nse_volume = float(nse["TtlTradgVol"])
        yahoo_volume = float(yahoo["Volume"])

        volume_ratio = (
            yahoo_volume / nse_volume
            if nse_volume != 0 else float("nan")
        )

        record["NSE_Volume"] = nse_volume
        record["Yahoo_Volume"] = yahoo_volume
        record["Yahoo_NSE_Volume_Ratio"] = volume_ratio

        results.append(record)

        print(
            f"{ticker:<12} "
            f"Close ratio={price_ratios[3]:.6f} "
            f"Volume ratio={volume_ratio:.6f}"
        )

output_dir = Path("reports")
output_dir.mkdir(exist_ok=True)

output_file = output_dir / "nse_daily_price_audit.csv"

result_df = pd.DataFrame(results)
result_df.to_csv(output_file, index=False)

print("\n" + "=" * 100)
print("DAILY NSE VALIDATION SUMMARY")
print("=" * 100)

print(f"Official files found: {len(nse_files)}")
print(f"Expected stock-date combinations: {len(nse_files) * len(tickers)}")
print(f"Successful comparisons: {len(result_df)}")
print(f"Missing comparisons: {len(nse_files) * len(tickers) - len(result_df)}")
print(f"Report: {output_file}")
