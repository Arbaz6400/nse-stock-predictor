
from pathlib import Path
from datetime import date
import pandas as pd

MANIFEST = Path("reports/volume_audit_manifest.csv")
YAHOO_DIR = Path("data/clean_v4")
NSE_DIRS = [Path("data/nse_bhavcopy"), Path(".")]

OUTPUT = Path("reports/consolidated_volume_audit.csv")

# Historical Yahoo share-unit normalizations established
# in the earlier independent NSE price audit.
ITC_DEMERGER_FACTOR = 1.038512982
RELIANCE_DEMERGER_FACTOR = 0.92299955


def yahoo_volume_scale(ticker, dt):
    """
    Expected Yahoo volume / official NSE volume.
    """

    if ticker == "HDFCBANK" and dt < date(2025, 8, 26):
        return 2.0

    if ticker == "RELIANCE" and dt < date(2024, 10, 28):
        if dt < date(2023, 7, 20):
            return 1.0 / (0.5 * RELIANCE_DEMERGER_FACTOR)
        return 2.0

    if ticker == "ITC" and dt < date(2025, 1, 6):
        return ITC_DEMERGER_FACTOR

    return 1.0


def expected_nse_filename(dt):
    if dt < date(2024, 7, 8):
        month = dt.strftime("%b").upper()
        return f"cm{dt.day:02d}{month}{dt.year}bhav.csv"

    return (
        f"BhavCopy_NSE_CM_0_0_0_"
        f"{dt.strftime('%Y%m%d')}_F_0000.csv"
    )


def find_nse_file(dt):
    filename = expected_nse_filename(dt)

    for directory in NSE_DIRS:
        path = directory / filename
        if path.exists():
            return path

        if directory.exists():
            matches = [
                p for p in directory.iterdir()
                if p.is_file()
                and p.name.lower() == filename.lower()
            ]
            if matches:
                return matches[0]

    return None


def read_nse_volume(path, ticker):
    """
    Supports legacy NSE bhavcopy and UDiFF formats.
    Returns the official NSE traded quantity.
    """

    df = pd.read_csv(path, low_memory=False)

    # Legacy format
    if {"SYMBOL", "SERIES", "TOTTRDQTY"}.issubset(df.columns):
        rows = df[
            (df["SYMBOL"].astype(str).str.strip() == ticker)
            & (df["SERIES"].astype(str).str.strip() == "EQ")
        ]

        if rows.empty:
            return None, "Ticker not found in legacy NSE file"

        return float(rows.iloc[0]["TOTTRDQTY"]), "LEGACY"

    # UDiFF format
    required = {"TckrSymb", "SctySrs", "TtlTradgVol"}

    if required.issubset(df.columns):
        rows = df[
            (df["TckrSymb"].astype(str).str.strip() == ticker)
            & (df["SctySrs"].astype(str).str.strip() == "EQ")
        ]

        if rows.empty:
            return None, "Ticker not found in UDiFF NSE file"

        return float(rows.iloc[0]["TtlTradgVol"]), "UDIFF"

    return None, "Unrecognized NSE file format"


# ------------------------------------------------------------
# LOAD MANIFEST
# ------------------------------------------------------------

manifest = pd.read_csv(MANIFEST)
manifest["Date"] = pd.to_datetime(manifest["Date"]).dt.date

yahoo_cache = {}
nse_cache = {}
results = []

print("=" * 75)
print("CONSOLIDATED NSE vs YAHOO VOLUME AUDIT")
print("=" * 75)

for _, item in manifest.iterrows():

    ticker = item["Ticker"]
    dt = item["Date"]
    anomaly_type = item["Volume_Anomaly_Type"]
    ratio_20d = item["Volume_Ratio_20D"]

    # Load Yahoo file once per ticker
    if ticker not in yahoo_cache:
        yahoo_path = YAHOO_DIR / f"{ticker}.NS.csv"
        yahoo = pd.read_csv(yahoo_path)
        yahoo["Date"] = pd.to_datetime(yahoo["Date"]).dt.date
        yahoo_cache[ticker] = yahoo.set_index("Date")

    yahoo = yahoo_cache[ticker]

    if dt not in yahoo.index:
        results.append({
            "Ticker": ticker,
            "Date": dt,
            "Anomaly_Type": anomaly_type,
            "Volume_Ratio_20D": ratio_20d,
            "Status": "YAHOO_DATE_MISSING",
        })
        continue

    yahoo_volume = float(yahoo.loc[dt, "Volume"])

    # Find and read official NSE file
    nse_path = find_nse_file(dt)

    if nse_path is None:
        results.append({
            "Ticker": ticker,
            "Date": dt,
            "Anomaly_Type": anomaly_type,
            "Volume_Ratio_20D": ratio_20d,
            "Yahoo_Volume": yahoo_volume,
            "Status": "NSE_FILE_MISSING",
        })
        continue

    cache_key = (str(nse_path), ticker)

    if cache_key not in nse_cache:
        nse_cache[cache_key] = read_nse_volume(nse_path, ticker)

    nse_volume, nse_format = nse_cache[cache_key]

    if nse_volume is None:
        results.append({
            "Ticker": ticker,
            "Date": dt,
            "Anomaly_Type": anomaly_type,
            "Volume_Ratio_20D": ratio_20d,
            "Yahoo_Volume": yahoo_volume,
            "NSE_File": nse_path.name,
            "Status": nse_format,
        })
        continue

    scale = yahoo_volume_scale(ticker, dt)
    expected_yahoo_volume = nse_volume * scale

    difference = yahoo_volume - expected_yahoo_volume
    difference_pct = (
        difference / expected_yahoo_volume * 100
        if expected_yahoo_volume else None
    )

    tolerance = max(0.5, expected_yahoo_volume * 1e-6)

    status = (
        "PASS"
        if abs(difference) <= tolerance
        else "CHECK_REQUIRED"
    )

    results.append({
        "Ticker": ticker,
        "Date": dt,
        "Anomaly_Type": anomaly_type,
        "Volume_Ratio_20D": ratio_20d,
        "NSE_Volume": nse_volume,
        "Yahoo_Volume": yahoo_volume,
        "Yahoo_NSE_Scale": scale,
        "Expected_Yahoo_Volume": expected_yahoo_volume,
        "Volume_Difference": difference,
        "Difference_Pct": difference_pct,
        "NSE_Format": nse_format,
        "NSE_File": nse_path.name,
        "Status": status,
    })


# ------------------------------------------------------------
# SAVE REPORT
# ------------------------------------------------------------

report = pd.DataFrame(results)
report.to_csv(OUTPUT, index=False)

print(f"Observations checked : {len(report)}")

if "Status" in report.columns:
    print("\nSTATUS COUNTS")
    print(report["Status"].value_counts().to_string())

    print("\nBY ANOMALY TYPE")
    print(
        report.groupby(["Anomaly_Type", "Status"])
        .size()
        .to_string()
    )

    print("\nMISMATCHES / MISSING RECORDS")

    exceptions = report[report["Status"] != "PASS"]

    if exceptions.empty:
        print("None")
    else:
        columns = [
            c for c in [
                "Ticker", "Date", "Anomaly_Type",
                "NSE_Volume", "Yahoo_Volume",
                "Expected_Yahoo_Volume",
                "Difference_Pct", "Status"
            ]
            if c in exceptions.columns
        ]
        print(exceptions[columns].to_string(index=False))

print(f"\nReport saved: {OUTPUT}")
print("Source market data modified: NO")
print("Training data modified: NO")
