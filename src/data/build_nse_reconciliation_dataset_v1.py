from pathlib import Path
from zipfile import ZipFile
import hashlib
import json

import pandas as pd


TICKERS = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]

DATES = [
    "2026-12-01",
    "2026-12-02",
    "2026-12-03",
    "2026-12-04",
    "2026-12-07",
]

PROJECT = Path(".")
RAW_DIR = PROJECT / "data/raw_v2"
CLEAN_DIR = PROJECT / "data/clean_v4"
NSE_DIR = PROJECT / "data/nse_verification/december_2026"

OVERRIDE_FILE = NSE_DIR / "verified_volume_overrides.csv"
FULL_BHAVCOPY = NSE_DIR / "sec_bhavdata_full_07122026.csv"

OUTPUT = PROJECT / "data/nse_reconciliation/december_2026_v1"

OBSERVATION_DIR = OUTPUT / "observations"
ACTION_DIR = OUTPUT / "corporate_actions"
MANIFEST_DIR = OUTPUT / "manifests"
CHECKSUM_DIR = OUTPUT / "checksums"

for directory in [
    OBSERVATION_DIR,
    ACTION_DIR,
    MANIFEST_DIR,
    CHECKSUM_DIR,
]:
    directory.mkdir(parents=True, exist_ok=True)


def sha256(path):
    digest = hashlib.sha256()

    with open(path, "rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def read_stock_file(directory, ticker):
    path = directory / f"{ticker}.NS.csv"

    if not path.exists():
        raise FileNotFoundError(path)

    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")

    if df["Date"].duplicated().any():
        raise ValueError(f"Duplicate dates in {path}")

    return path, df


def read_udiff(date_text):
    date_key = pd.Timestamp(date_text).strftime("%Y%m%d")
    zip_path = NSE_DIR / f"{date_key}.zip"

    if not zip_path.exists():
        raise FileNotFoundError(zip_path)

    with ZipFile(zip_path) as archive:
        csv_files = [
            name for name in archive.namelist()
            if name.lower().endswith(".csv")
        ]

        if len(csv_files) != 1:
            raise ValueError(
                f"Expected one CSV in {zip_path}, found {csv_files}"
            )

        with archive.open(csv_files[0]) as file:
            df = pd.read_csv(file)

    df.columns = df.columns.str.strip()

    required = {
        "TckrSymb",
        "SctySrs",
        "OpnPric",
        "HghPric",
        "LwPric",
        "ClsPric",
        "TtlTradgVol",
    }

    missing = required - set(df.columns)

    if missing:
        raise ValueError(
            f"Missing UDiFF columns in {zip_path}: {sorted(missing)}"
        )

    df["TckrSymb"] = df["TckrSymb"].astype(str).str.strip()
    df["SctySrs"] = df["SctySrs"].astype(str).str.strip()

    return df, csv_files[0], zip_path


def numeric(value):
    result = pd.to_numeric(value, errors="raise")

    if pd.isna(result):
        raise ValueError("Unexpected missing numeric value")

    return float(result)


def get_single_row(df, ticker, source):
    selected = df[
        (df["TckrSymb"] == ticker) &
        (df["SctySrs"] == "EQ")
    ]

    if len(selected) != 1:
        raise ValueError(
            f"{source}: expected exactly one EQ row for {ticker}; "
            f"found {len(selected)}"
        )

    return selected.iloc[0]


# Load the documented December 7 volume overrides.
overrides = pd.read_csv(OVERRIDE_FILE)

required_override_columns = {
    "Date",
    "Ticker",
    "Original_Volume",
    "Verified_NSE_Volume",
    "Verification_Status",
    "UDiFF_Source",
    "Full_Bhavcopy_Source",
}

if not required_override_columns.issubset(overrides.columns):
    raise ValueError("Override file is missing required columns")

overrides["Date"] = pd.to_datetime(
    overrides["Date"]
).dt.strftime("%Y-%m-%d")

if overrides.duplicated(["Date", "Ticker"]).any():
    raise ValueError("Duplicate override records")

override_lookup = {
    (row["Date"], row["Ticker"]): row
    for _, row in overrides.iterrows()
}

if len(overrides) != 5:
    raise ValueError(
        f"Expected five documented overrides, found {len(overrides)}"
    )


# Load the December 7 NSE full Bhavcopy for cross-checking.
full_df = pd.read_csv(FULL_BHAVCOPY)
full_df.columns = full_df.columns.str.strip()

required_full_columns = {
    "SYMBOL",
    "SERIES",
    "TTL_TRD_QNTY",
}

if not required_full_columns.issubset(full_df.columns):
    raise ValueError("Full Bhavcopy is missing required columns")

full_df["SYMBOL"] = full_df["SYMBOL"].astype(str).str.strip()
full_df["SERIES"] = full_df["SERIES"].astype(str).str.strip()


observations = []
actions = []
source_paths = [OVERRIDE_FILE, FULL_BHAVCOPY]

for date_text in DATES:
    udiff_df, udiff_csv_name, udiff_zip_path = read_udiff(date_text)
    source_paths.append(udiff_zip_path)

    for ticker in TICKERS:
        raw_path, raw_df = read_stock_file(RAW_DIR, ticker)
        clean_path, clean_df = read_stock_file(CLEAN_DIR, ticker)

        source_paths.extend([raw_path, clean_path])

        raw_matches = raw_df[raw_df["Date"] == date_text]
        clean_matches = clean_df[clean_df["Date"] == date_text]

        if len(raw_matches) != 1 or len(clean_matches) != 1:
            raise ValueError(
                f"{ticker} {date_text}: expected one raw and one clean row"
            )

        raw = raw_matches.iloc[0]
        clean = clean_matches.iloc[0]

        nse = get_single_row(
            udiff_df,
            ticker,
            f"UDiFF {date_text}",
        )

        nse_values = {
            "Open": numeric(nse["OpnPric"]),
            "High": numeric(nse["HghPric"]),
            "Low": numeric(nse["LwPric"]),
            "Close": numeric(nse["ClsPric"]),
            "Volume": int(numeric(nse["TtlTradgVol"])),
        }

        yahoo_values = {
            field: numeric(raw[field])
            for field in ["Open", "High", "Low", "Close", "Volume"]
        }

        clean_values = {
            field: numeric(clean[field])
            for field in ["Open", "High", "Low", "Close", "Volume"]
        }

        # Raw and clean data must match exactly for these observations.
        for field in yahoo_values:
            if yahoo_values[field] != clean_values[field]:
                raise ValueError(
                    f"{ticker} {date_text}: raw/clean mismatch in {field}"
                )

        # Verify OHLC against official NSE UDiFF.
        for field in ["Open", "High", "Low", "Close"]:
            if abs(yahoo_values[field] - nse_values[field]) > 0.011:
                raise ValueError(
                    f"{ticker} {date_text}: unexplained {field} mismatch; "
                    f"Yahoo={yahoo_values[field]}, NSE={nse_values[field]}"
                )

        volume_difference = (
            int(yahoo_values["Volume"]) - nse_values["Volume"]
        )

        override = override_lookup.get((date_text, ticker))

        if volume_difference == 0:
            volume_status = "MATCH"
        else:
            if override is None:
                raise ValueError(
                    f"{ticker} {date_text}: unexplained volume difference "
                    f"of {volume_difference}"
                )

            if override["Verification_Status"] != "VERIFIED":
                raise ValueError(
                    f"{ticker} {date_text}: override is not verified"
                )

            if int(override["Original_Volume"]) != int(yahoo_values["Volume"]):
                raise ValueError(
                    f"{ticker} {date_text}: override original volume mismatch"
                )

            if int(override["Verified_NSE_Volume"]) != nse_values["Volume"]:
                raise ValueError(
                    f"{ticker} {date_text}: override NSE volume mismatch"
                )

            if date_text != "2026-12-07":
                raise ValueError(
                    f"Unexpected volume override date: {date_text}"
                )

            volume_status = "VERIFIED_NSE_OVERRIDE"

        full_volume = None
        full_status = "NOT_AVAILABLE"

        if date_text == "2026-12-07":
            full_matches = full_df[
                (full_df["SYMBOL"] == ticker) &
                (full_df["SERIES"] == "EQ")
            ]

            if len(full_matches) != 1:
                raise ValueError(
                    f"Full Bhavcopy: expected one EQ row for {ticker}"
                )

            full_volume = int(
                numeric(full_matches.iloc[0]["TTL_TRD_QNTY"])
            )

            if full_volume != nse_values["Volume"]:
                raise ValueError(
                    f"{ticker}: Full Bhavcopy and UDiFF volume differ"
                )

            full_status = "MATCH"

        observations.append({
            "Date": date_text,
            "Ticker": ticker,

            "NSE_Open": nse_values["Open"],
            "NSE_High": nse_values["High"],
            "NSE_Low": nse_values["Low"],
            "NSE_Close": nse_values["Close"],
            "NSE_Volume": nse_values["Volume"],

            "Original_Yahoo_Open": yahoo_values["Open"],
            "Original_Yahoo_High": yahoo_values["High"],
            "Original_Yahoo_Low": yahoo_values["Low"],
            "Original_Yahoo_Close": yahoo_values["Close"],
            "Original_Yahoo_Volume": int(yahoo_values["Volume"]),

            "Raw_Clean_Comparison": "MATCH",
            "NSE_OHLC_Comparison": "MATCH",
            "NSE_Volume_Comparison": volume_status,
            "Yahoo_Minus_NSE_Volume": volume_difference,

            "Full_Bhavcopy_Volume": full_volume,
            "Full_Bhavcopy_Comparison": full_status,

            "UDiFF_Zip": udiff_zip_path.name,
            "UDiFF_CSV": udiff_csv_name,
        })

        # Yahoo action fields are observations, not independent NSE proof.
        actions.append({
            "Date": date_text,
            "Ticker": ticker,
            "Yahoo_Dividends": numeric(raw["Dividends"]),
            "Yahoo_Stock_Splits": numeric(raw["Stock Splits"]),
            "Yahoo_Repaired_Flag": str(raw["Repaired?"]),
            "Corporate_Action_Verification_Status": (
                "NOT_INDEPENDENTLY_VERIFIED"
            ),
        })


observation_df = pd.DataFrame(observations)
action_df = pd.DataFrame(actions)

if len(observation_df) != 25:
    raise ValueError(
        f"Expected 25 observations, got {len(observation_df)}"
    )

if len(action_df) != 25:
    raise ValueError(
        f"Expected 25 action observations, got {len(action_df)}"
    )

if observation_df.duplicated(["Date", "Ticker"]).any():
    raise ValueError("Duplicate observation keys")

if action_df.duplicated(["Date", "Ticker"]).any():
    raise ValueError("Duplicate action observation keys")

expected_keys = {
    (date, ticker)
    for date in DATES
    for ticker in TICKERS
}

actual_keys = set(
    zip(observation_df["Date"], observation_df["Ticker"])
)

if actual_keys != expected_keys:
    raise ValueError("Observation date/ticker coverage is incomplete")

observation_path = (
    OBSERVATION_DIR / "verified_nse_ohlcv.csv"
)

action_path = (
    ACTION_DIR / "yahoo_action_observations.csv"
)

observation_df.to_csv(observation_path, index=False)
action_df.to_csv(action_path, index=False)


# Include source and output hashes in the manifest.
unique_sources = sorted(set(source_paths))

source_hashes = {
    str(path): sha256(path)
    for path in unique_sources
}

output_hashes = {
    str(observation_path): sha256(observation_path),
    str(action_path): sha256(action_path),
}

manifest = {
    "dataset_name": "December 2026 NSE reconciliation dataset v1",
    "status": "NSE_RECONCILIATION_ONLY_NOT_FORWARD_VALIDATION",
    "created_utc": pd.Timestamp.now(tz="UTC").isoformat(),

    "tickers": TICKERS,
    "dates": DATES,
    "expected_observations": 25,
    "actual_observations": len(observation_df),

    "price_volume_source": "Official NSE UDiFF Common Bhavcopy",
    "additional_cross_check": (
        "NSE Full Bhavcopy for 2026-12-07 only"
    ),

    "original_yahoo_values_preserved": True,
    "historical_files_modified": False,
    "training_performed": False,
    "features_or_targets_created": False,

    "volume_override_count": int(
        (observation_df["NSE_Volume_Comparison"] ==
         "VERIFIED_NSE_OVERRIDE").sum()
    ),

    "corporate_action_status": (
        "Yahoo observations recorded; independent NSE verification "
        "not completed by this dataset builder."
    ),

    "limitations": [
        "These dates have already been examined and are not untouched "
        "forward-validation observations.",
        "NSE Bhavcopy does not independently provide Yahoo dividend "
        "or stock-split fields.",
        "December corporate actions require separate NSE verification.",
        "ITC historical demerger valuation remains unresolved."
    ],

    "source_sha256": source_hashes,
    "output_sha256": output_hashes,
}

manifest_path = MANIFEST_DIR / "dataset_manifest.json"

with open(manifest_path, "w") as file:
    json.dump(manifest, file, indent=2)

checksum_path = CHECKSUM_DIR / "SHA256SUMS"

with open(checksum_path, "w") as file:
    for path in [observation_path, action_path, manifest_path]:
        file.write(f"{sha256(path)}  {path}\n")


print("=" * 72)
print("NSE RECONCILIATION DATASET BUILDER")
print("=" * 72)
print("Observations:", len(observation_df))
print("Tickers:", observation_df["Ticker"].nunique())
print("Dates:", observation_df["Date"].nunique())
print(
    "Exact Yahoo/NSE volume matches:",
    int((observation_df["NSE_Volume_Comparison"] == "MATCH").sum())
)
print(
    "Verified NSE volume overrides:",
    int((observation_df["NSE_Volume_Comparison"] ==
         "VERIFIED_NSE_OVERRIDE").sum())
)
print(
    "NSE Full Bhavcopy cross-checks:",
    int((observation_df["Full_Bhavcopy_Comparison"] == "MATCH").sum())
)
print(
    "Corporate actions independently verified:",
    int((action_df["Corporate_Action_Verification_Status"] ==
         "NSE_VERIFIED").sum())
)
print("Historical source files modified: NO")
print("Training performed: NO")
print("Output:", OUTPUT)
print("Manifest:", manifest_path)
print("Checksums:", checksum_path)
print("\nSTATUS: RECONCILIATION DATASET ONLY")
