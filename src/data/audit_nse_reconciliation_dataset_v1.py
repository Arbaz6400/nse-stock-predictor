from pathlib import Path
from zipfile import ZipFile
import hashlib
import json

import pandas as pd

BASE = Path("data/nse_reconciliation/december_2026_v1")
SOURCE = Path("data/nse_verification/december_2026")

TICKERS = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]
DATES = ["2026-12-01", "2026-12-02", "2026-12-03", "2026-12-04", "2026-12-07"]

OBS_FILE = BASE / "observations/verified_nse_ohlcv.csv"
ACTION_FILE = BASE / "corporate_actions/yahoo_action_observations.csv"
MANIFEST_FILE = BASE / "manifests/dataset_manifest.json"
OVERRIDE_FILE = SOURCE / "verified_volume_overrides.csv"
FULL_FILE = SOURCE / "sec_bhavdata_full_07122026.csv"

checks = []


def check(name, condition):
    checks.append((name, bool(condition)))
    print(f"{'PASS' if condition else 'FAIL'}: {name}")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_udiff(date):
    date_key = date.replace("-", "")
    zip_path = SOURCE / f"{date_key}.zip"

    with ZipFile(zip_path) as z:
        csv_names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        assert len(csv_names) == 1, f"Unexpected CSV count in {zip_path}"
        df = pd.read_csv(z.open(csv_names[0]))

    df.columns = df.columns.str.strip()
    df["TckrSymb"] = df["TckrSymb"].astype(str).str.strip()
    df["SctySrs"] = df["SctySrs"].astype(str).str.strip()

    return df, csv_names[0]


print("=" * 75)
print("INDEPENDENT NSE RECONCILIATION DATASET AUDIT")
print("=" * 75)

obs = pd.read_csv(OBS_FILE)
actions = pd.read_csv(ACTION_FILE)
overrides = pd.read_csv(OVERRIDE_FILE)
manifest = json.loads(MANIFEST_FILE.read_text())

# 1. Dataset structure
check("Exactly 25 observations", len(obs) == 25)
check("Exactly five tickers", set(obs["Ticker"]) == set(TICKERS))
check("Exactly five dates", set(obs["Date"]) == set(DATES))
check(
    "No duplicate ticker/date observations",
    not obs.duplicated(["Date", "Ticker"]).any()
)
check("All expected ticker/date combinations present",
      set(zip(obs["Date"], obs["Ticker"])) ==
      {(d, t) for d in DATES for t in TICKERS})

# 2. Independently reconstruct NSE UDiFF values
udiff_records = {}
udiff_names = {}

for date in DATES:
    df, csv_name = read_udiff(date)
    udiff_names[date] = csv_name

    for ticker in TICKERS:
        rows = df[
            (df["TckrSymb"] == ticker) &
            (df["SctySrs"] == "EQ")
        ]
        assert len(rows) == 1, f"{date} {ticker}: expected one EQ row"

        row = rows.iloc[0]
        udiff_records[(date, ticker)] = {
            "Open": float(row["OpnPric"]),
            "High": float(row["HghPric"]),
            "Low": float(row["LwPric"]),
            "Close": float(row["ClsPric"]),
            "Volume": int(row["TtlTradgVol"]),
        }

nse_mismatches = []

for _, row in obs.iterrows():
    key = (row["Date"], row["Ticker"])
    expected = udiff_records[key]

    for field in ["Open", "High", "Low", "Close"]:
        actual = float(row[f"NSE_{field}"])
        if round(actual, 2) != round(expected[field], 2):
            nse_mismatches.append((key, field, actual, expected[field]))

    if int(row["NSE_Volume"]) != expected["Volume"]:
        nse_mismatches.append(
            (key, "Volume", row["NSE_Volume"], expected["Volume"])
        )

check("All 125 NSE OHLCV field comparisons match",
      len(nse_mismatches) == 0)

if nse_mismatches:
    print("NSE mismatches:", nse_mismatches[:10])

# 3. Verify original Yahoo values against raw and clean files
source_mismatches = []

for ticker in TICKERS:
    raw = pd.read_csv(f"data/raw_v2/{ticker}.NS.csv")
    clean = pd.read_csv(f"data/clean_v4/{ticker}.NS.csv")

    for frame in [raw, clean]:
        frame["Date"] = pd.to_datetime(frame["Date"]).dt.strftime("%Y-%m-%d")

    for _, row in obs[obs["Ticker"] == ticker].iterrows():
        date = row["Date"]
        raw_rows = raw[raw["Date"] == date]
        clean_rows = clean[clean["Date"] == date]

        if len(raw_rows) != 1 or len(clean_rows) != 1:
            source_mismatches.append((ticker, date, "missing/duplicate source row"))
            continue

        r = raw_rows.iloc[0]
        c = clean_rows.iloc[0]

        for field in ["Open", "High", "Low", "Close", "Volume"]:
            output_field = f"Original_Yahoo_{field}"

            if abs(float(row[output_field]) - float(r[field])) > 0.000001:
                source_mismatches.append((ticker, date, field, "raw mismatch"))

            if abs(float(r[field]) - float(c[field])) > 0.000001:
                source_mismatches.append((ticker, date, field, "raw/clean mismatch"))

check("Original Yahoo values independently match raw and clean files",
      len(source_mismatches) == 0)

if source_mismatches:
    print("Source mismatches:", source_mismatches[:10])

# 4. Verify the five December 7 volume overrides
override_mismatches = []

for ticker in TICKERS:
    row = obs[
        (obs["Date"] == "2026-12-07") &
        (obs["Ticker"] == ticker)
    ].iloc[0]

    ov = overrides[
        (overrides["Date"] == "2026-12-07") &
        (overrides["Ticker"] == ticker)
    ]

    if len(ov) != 1:
        override_mismatches.append((ticker, "override row count"))
        continue

    ov = ov.iloc[0]

    if int(row["NSE_Volume"]) != int(ov["Verified_NSE_Volume"]):
        override_mismatches.append((ticker, "verified NSE volume mismatch"))

    if int(row["Original_Yahoo_Volume"]) != int(ov["Original_Volume"]):
        override_mismatches.append((ticker, "original Yahoo volume mismatch"))

    if int(row["Yahoo_Minus_NSE_Volume"]) != int(ov["Volume_Difference"]):
        override_mismatches.append((ticker, "volume difference mismatch"))

check("All five December 7 overrides match the independent override register",
      len(override_mismatches) == 0)

if override_mismatches:
    print("Override mismatches:", override_mismatches)

# 5. Verify December 7 Full Bhavcopy
full = pd.read_csv(FULL_FILE)
full.columns = full.columns.str.strip()
full["SYMBOL"] = full["SYMBOL"].astype(str).str.strip()
full["SERIES"] = full["SERIES"].astype(str).str.strip()

full_mismatches = []

for ticker in TICKERS:
    rows = full[
        (full["SYMBOL"] == ticker) &
        (full["SERIES"] == "EQ")
    ]

    if len(rows) != 1:
        full_mismatches.append((ticker, "Full Bhavcopy row count"))
        continue

    expected = int(rows.iloc[0]["TTL_TRD_QNTY"])
    actual = int(obs[
        (obs["Date"] == "2026-12-07") &
        (obs["Ticker"] == ticker)
    ].iloc[0]["NSE_Volume"])

    if expected != actual:
        full_mismatches.append((ticker, actual, expected))

check("December 7 Full Bhavcopy independently matches all five volumes",
      len(full_mismatches) == 0)

if full_mismatches:
    print("Full Bhavcopy mismatches:", full_mismatches)

# 6. Verify Yahoo action observations against original raw files
action_mismatches = []

check("Exactly 25 Yahoo action observations", len(actions) == 25)
check("All corporate actions marked not independently verified",
      set(actions["Corporate_Action_Verification_Status"]) ==
      {"NOT_INDEPENDENTLY_VERIFIED"})

for ticker in TICKERS:
    raw = pd.read_csv(f"data/raw_v2/{ticker}.NS.csv")
    raw["Date"] = pd.to_datetime(raw["Date"]).dt.strftime("%Y-%m-%d")

    for _, row in actions[actions["Ticker"] == ticker].iterrows():
        source_rows = raw[raw["Date"] == row["Date"]]

        if len(source_rows) != 1:
            action_mismatches.append((ticker, row["Date"], "source row count"))
            continue

        source = source_rows.iloc[0]

        for output_col, source_col in [
            ("Yahoo_Dividends", "Dividends"),
            ("Yahoo_Stock_Splits", "Stock Splits"),
        ]:
            if abs(float(row[output_col]) - float(source[source_col])) > 0.000001:
                action_mismatches.append((ticker, row["Date"], output_col))

check("Yahoo action observations match original raw files",
      len(action_mismatches) == 0)

if action_mismatches:
    print("Action mismatches:", action_mismatches[:10])

# 7. Verify manifest and output checksums
check("Manifest has correct reconciliation-only status",
      manifest.get("status") ==
      "NSE_RECONCILIATION_ONLY_NOT_FORWARD_VALIDATION")

check("Manifest records 25 expected and actual observations",
      manifest.get("expected_observations") == 25 and
      manifest.get("actual_observations") == 25)

check("Manifest does not claim independent corporate-action verification",
      "not completed" in manifest.get("corporate_action_status", "").lower())

output_hashes = manifest.get("output_sha256", {})

for path in [OBS_FILE, ACTION_FILE]:
    relative = str(path)
    check(
        f"Manifest output checksum matches {path.name}",
        output_hashes.get(relative) == sha256(path)
    )

checksum_file = BASE / "checksums/SHA256SUMS"
checksum_lines = checksum_file.read_text().strip().splitlines()
checksum_map = {}

for line in checksum_lines:
    digest, filename = line.split(maxsplit=1)
    checksum_map[filename.strip()] = digest

for path in [OBS_FILE, ACTION_FILE, MANIFEST_FILE]:
    relative = str(path)
    check(
        f"SHA256SUMS matches {path.name}",
        checksum_map.get(relative) == sha256(path)
    )

# 8. Final result
print("\n" + "=" * 75)
passed = sum(result for _, result in checks)
failed = len(checks) - passed

print(f"CHECKS PASSED: {passed}")
print(f"CHECKS FAILED: {failed}")

if failed:
    print("\nFAILED CHECKS:")
    for name, result in checks:
        if not result:
            print("-", name)

print("\nCorporate actions: NOT INDEPENDENTLY VERIFIED")
print("Forward validation: NOT ESTABLISHED")
print("Model training: NOT PERFORMED")
print("=" * 75)

if failed:
    raise SystemExit("INDEPENDENT AUDIT FAILED")

print("STATUS: INDEPENDENT RECONCILIATION AUDIT PASSED")
