
from pathlib import Path
from datetime import date
import pandas as pd


# ------------------------------------------------------------
# PATHS
# ------------------------------------------------------------

MANIFEST = Path("reports/remaining_jump_audit_manifest.csv")
NSE_DIR = Path("data/nse_bhavcopy")
YAHOO_DIR = Path("data/clean_v4")
OUTPUT = Path("reports/consolidated_jump_audit.csv")


# ------------------------------------------------------------
# CORPORATE ACTION COMPARISON FACTORS
# These factors are ONLY for comparing Yahoo historical data
# against original NSE share units.
# They do not modify source or training data.
# ------------------------------------------------------------

BONUS_EVENTS = {
    "HDFCBANK": date(2025, 8, 26),
    "RELIANCE": date(2024, 10, 28),
}

# RELIANCE Jio Financial demerger.
# Empirical Yahoo historical price factor from NSE comparisons.
RELIANCE_DEMERGER_DATE = date(2023, 7, 20)
RELIANCE_DEMERGER_FACTOR = 0.92299955

# ITC Hotels demerger historical Yahoo adjustment.
ITC_DEMERGER_DATE = date(2025, 1, 6)
ITC_DEMERGER_FACTOR = 1.038512982


# ------------------------------------------------------------
# FIND NSE BHAVCOPY FILE
# ------------------------------------------------------------

def find_nse_file(dt):
    month = dt.strftime("%b").upper()

    if dt < date(2024, 7, 8):
        expected_name = (
            f"cm{dt.day:02d}{month}{dt.year}bhav.csv"
        )
    else:
        expected_name = (
            f"BhavCopy_NSE_CM_0_0_0_"
            f"{dt.strftime('%Y%m%d')}_F_0000.csv"
        )

    search_dirs = [NSE_DIR, Path(".")]

    for directory in search_dirs:
        if not directory.exists():
            continue

        for path in directory.iterdir():
            if path.is_file() and path.name.lower() == expected_name.lower():
                return path

    return None


# ------------------------------------------------------------
# READ OFFICIAL NSE ROW
# Supports legacy and UDiFF bhavcopy formats.
# ------------------------------------------------------------

def read_nse_row(file_path, ticker, dt):
    df = pd.read_csv(file_path, low_memory=False)

    df.columns = df.columns.astype(str).str.strip()

    # Legacy NSE format
    if "SYMBOL" in df.columns:
        df["SYMBOL"] = df["SYMBOL"].astype(str).str.strip()
        df["SERIES"] = df["SERIES"].astype(str).str.strip()

        rows = df[
            (df["SYMBOL"] == ticker)
            & (df["SERIES"] == "EQ")
        ]

        if len(rows) != 1:
            raise ValueError(
                f"Expected one legacy NSE EQ row for {ticker} "
                f"on {dt}, found {len(rows)}"
            )

        row = rows.iloc[0]

        return {
            "Format": "LEGACY",
            "Open": float(row["OPEN"]),
            "High": float(row["HIGH"]),
            "Low": float(row["LOW"]),
            "Close": float(row["CLOSE"]),
            "Volume": float(row["TOTTRDQTY"]),
        }

    # New UDiFF NSE format
    if "TckrSymb" in df.columns:
        df["TckrSymb"] = df["TckrSymb"].astype(str).str.strip()
        df["SctySrs"] = df["SctySrs"].astype(str).str.strip()

        rows = df[
            (df["TckrSymb"] == ticker)
            & (df["SctySrs"] == "EQ")
        ]

        if len(rows) != 1:
            raise ValueError(
                f"Expected one UDiFF NSE EQ row for {ticker} "
                f"on {dt}, found {len(rows)}"
            )

        row = rows.iloc[0]

        return {
            "Format": "UDiFF",
            "Open": float(row["OpnPric"]),
            "High": float(row["HghPric"]),
            "Low": float(row["LwPric"]),
            "Close": float(row["ClsPric"]),
            "Volume": float(row["TtlTradgVol"]),
        }

    raise ValueError(
        f"Unrecognized NSE file format: {file_path}"
    )


# ------------------------------------------------------------
# LOAD MANIFEST
# ------------------------------------------------------------

if not MANIFEST.exists():
    raise FileNotFoundError(f"Manifest not found: {MANIFEST}")

manifest = pd.read_csv(MANIFEST)
manifest["Date"] = pd.to_datetime(
    manifest["Date"]
).dt.date

results = []


# ------------------------------------------------------------
# PROCESS EACH FLAGGED PRICE-JUMP OBSERVATION
# ------------------------------------------------------------

for _, item in manifest.iterrows():

    ticker = str(item["Ticker"]).strip()
    dt = item["Date"]

    result = {
        "Ticker": ticker,
        "Date": dt.strftime("%Y-%m-%d"),
        "Adjusted_Return_Pct": item.get(
            "Adjusted_Return_Pct", None
        ),
        "Volume_Ratio_20D": item.get(
            "Volume_Ratio_20D", None
        ),
        "NSE_Format": None,
        "Price_Scale": 1.0,
        "Volume_Scale": 1.0,
        "Status": "CHECK REQUIRED",
        "Reason": "",
    }

    try:
        # ----------------------------------------------------
        # NSE DATA
        # ----------------------------------------------------

        nse_file = find_nse_file(dt)

        if nse_file is None:
            raise FileNotFoundError(
                f"NSE report missing for {dt}"
            )

        nse = read_nse_row(nse_file, ticker, dt)
        result["NSE_Format"] = nse["Format"]

        # ----------------------------------------------------
        # YAHOO DATA
        # ----------------------------------------------------

        yahoo_file = YAHOO_DIR / f"{ticker}.NS.csv"

        if not yahoo_file.exists():
            raise FileNotFoundError(
                f"Yahoo file missing: {yahoo_file}"
            )

        yahoo = pd.read_csv(yahoo_file)
        yahoo["Date"] = pd.to_datetime(
            yahoo["Date"]
        ).dt.date

        yahoo_rows = yahoo[yahoo["Date"] == dt]

        if len(yahoo_rows) != 1:
            raise ValueError(
                f"Expected one Yahoo row for {ticker} "
                f"on {dt}, found {len(yahoo_rows)}"
            )

        yahoo_row = yahoo_rows.iloc[0]

        # ----------------------------------------------------
        # HISTORICAL SHARE-UNIT NORMALIZATION
        # ----------------------------------------------------

        price_scale = 1.0
        volume_scale = 1.0

        # RELIANCE: Jio Financial demerger adjustment.
        if (
            ticker == "RELIANCE"
            and dt < RELIANCE_DEMERGER_DATE
        ):
            price_scale *= RELIANCE_DEMERGER_FACTOR
            volume_scale /= RELIANCE_DEMERGER_FACTOR

        # 1:1 bonus adjustments.
        bonus_date = BONUS_EVENTS.get(ticker)

        if bonus_date and dt < bonus_date:
            price_scale *= 0.5
            volume_scale *= 2.0

        # ITC: historical Yahoo basis before ITC Hotels demerger.
        if (
            ticker == "ITC"
            and dt < ITC_DEMERGER_DATE
        ):
            price_scale = 1.0 / ITC_DEMERGER_FACTOR
            volume_scale = ITC_DEMERGER_FACTOR

        result["Price_Scale"] = price_scale
        result["Volume_Scale"] = volume_scale

        # ----------------------------------------------------
        # COMPARE OHLC
        # ----------------------------------------------------

        price_fields = ["Open", "High", "Low", "Close"]
        price_matches = []

        for field in price_fields:
            official = nse[field]
            yahoo_value = float(yahoo_row[field])

            expected_yahoo = official * price_scale
            difference = yahoo_value - expected_yahoo

            result[f"NSE_{field}"] = official
            result[f"Yahoo_{field}"] = yahoo_value
            result[f"{field}_Diff"] = difference

            price_matches.append(
                abs(difference) < 0.011
            )

        # ----------------------------------------------------
        # COMPARE VOLUME
        # ----------------------------------------------------

        official_volume = nse["Volume"]
        yahoo_volume = float(yahoo_row["Volume"])

        expected_yahoo_volume = (
            official_volume * volume_scale
        )
        volume_difference = abs(
            yahoo_volume - expected_yahoo_volume
        )     
        # Allow a maximum relative difference of 0.0001%
        # for historically adjusted and rounded Yahoo volume.
        volume_tolerance = max(
            0.5,
            official_volume * 1e-6
        )

        volume_match = volume_difference <= volume_tolerance      
        # volume_match = (
        #     abs(yahoo_volume - expected_yahoo_volume) < 0.5
        # )

        result["NSE_Volume"] = official_volume
        result["Yahoo_Volume"] = yahoo_volume
        result["Volume_Diff"] = (
            yahoo_volume - expected_yahoo_volume
        )

        # ----------------------------------------------------
        # FINAL STATUS
        # ----------------------------------------------------

        if all(price_matches) and volume_match:
            result["Status"] = "PASS"
            result["Reason"] = "All OHLCV fields match"

        else:
            failed_fields = [
                field
                for field, matched in zip(
                    price_fields, price_matches
                )
                if not matched
            ]

            if not volume_match:
                failed_fields.append("Volume")

            result["Status"] = "CHECK REQUIRED"
            result["Reason"] = (
                "Mismatch: " + ", ".join(failed_fields)
            )

    except Exception as exc:
        result["Status"] = "CHECK REQUIRED"
        result["Reason"] = str(exc)

    results.append(result)


# ------------------------------------------------------------
# SAVE REPORT
# ------------------------------------------------------------

audit = pd.DataFrame(results)

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
audit.to_csv(OUTPUT, index=False)


# ------------------------------------------------------------
# SUMMARY
# ------------------------------------------------------------

print("=" * 75)
print("CONSOLIDATED NSE PRICE-JUMP AUDIT")
print("=" * 75)

print(f"Observations checked : {len(audit)}")
print(
    f"PASS                 : "
    f"{(audit['Status'] == 'PASS').sum()}"
)
print(
    f"CHECK REQUIRED       : "
    f"{(audit['Status'] == 'CHECK REQUIRED').sum()}"
)

print("\nSTATUS BY TICKER:")

summary = pd.crosstab(
    audit["Ticker"],
    audit["Status"]
)

print(summary.to_string())

exceptions = audit[
    audit["Status"] == "CHECK REQUIRED"
]

if not exceptions.empty:
    print("\nOBSERVATIONS NEEDING INVESTIGATION:")

    print(
        exceptions[
            ["Ticker", "Date", "Status", "Reason"]
        ].to_string(index=False)
    )
else:
    print("\nAll observations passed.")

print(f"\nFull report saved: {OUTPUT}")
print("Source market data modified: NO")
print("Training data modified: NO")
