
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import shutil
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT = Path(".")
CLEAN_DIR = PROJECT / "data" / "clean_v4"
REPORT_DIR = PROJECT / "reports"
SOURCE_DIR = PROJECT / "src" / "data"

SNAPSHOT_NAME = "research_v1_2026-12-08"
SNAPSHOT_DIR = PROJECT / "data" / "research_snapshots" / SNAPSHOT_NAME

TICKERS = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]

AUDIT_REPORTS = [
    "nse_daily_price_audit.csv",
    "dividend_adjustment_audit.csv",
    "bonus_adjustment_audit.csv",
    "consolidated_jump_audit.csv",
    "price_jump_audit_summary.csv",
    "full_daily_data_anomalies.csv",
    "full_daily_data_quality_summary.csv",
    "consolidated_volume_audit.csv",
    "corporate_action_event_register.csv",
    "corporate_action_target_windows.csv",
    "corporate_action_target_exclusions.csv",
    "eligible_targets_preview.csv",
    "eligible_targets_summary.csv",
    "daily_price_jumps.csv",
    "remaining_jump_audit_manifest.csv",
    "volume_audit_manifest.csv",
]

SOURCE_SCRIPTS = [
    "create_clean_market_data.py",
    "validate_clean_market_data.py",
    "audit_price_adjustments.py",
    "audit_all_dividend_adjustments.py",
    "audit_bonus_adjustments.py",
    "audit_bonus_factors.py",
    "audit_bonus_nse.py",
    "audit_nse_daily_prices.py",
    "audit_daily_price_jumps.py",
    "prepare_jump_audit_batch.py",
    "run_consolidated_jump_audit.py",
    "summarize_jump_audit.py",
    "scan_full_daily_data_anomalies.py",
    "prepare_volume_audit_batch.py",
    "run_consolidated_volume_audit.py",
    "build_corporate_action_register.py",
    "preview_eligible_targets.py",
    "audit_itc_demerger_target_windows.py",
    "audit_corporate_action_target_exclusions.py",
]


# ============================================================
# HELPERS
# ============================================================

def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def csv_details(path):
    try:
        df = pd.read_csv(path)

        details = {
            "rows": len(df),
            "columns": len(df.columns),
            "date_min": "",
            "date_max": "",
        }

        if "Date" in df.columns:
            dates = pd.to_datetime(df["Date"], errors="coerce").dropna()

            if not dates.empty:
                details["date_min"] = dates.min().strftime("%Y-%m-%d")
                details["date_max"] = dates.max().strftime("%Y-%m-%d")

        return details

    except Exception as exc:
        return {
            "rows": "",
            "columns": "",
            "date_min": "",
            "date_max": "",
            "csv_error": str(exc),
        }


# ============================================================
# PRE-CHECKS
# ============================================================

print("=" * 70)
print("RESEARCH DATASET SNAPSHOT")
print("=" * 70)

if not CLEAN_DIR.exists():
    raise FileNotFoundError(f"Missing clean data directory: {CLEAN_DIR}")

if SNAPSHOT_DIR.exists():
    raise FileExistsError(
        f"Snapshot already exists: {SNAPSHOT_DIR}\n"
        "Do not overwrite an existing snapshot."
    )

for ticker in TICKERS:
    source = CLEAN_DIR / f"{ticker}.NS.csv"

    if not source.exists():
        raise FileNotFoundError(f"Missing stock data: {source}")

    df = pd.read_csv(source)

    if len(df) != 1235:
        raise ValueError(
            f"{ticker}: expected 1235 rows, found {len(df)}"
        )

    print(f"VALIDATED  {ticker}: {len(df)} rows")


# ============================================================
# CREATE SNAPSHOT DIRECTORIES
# ============================================================

SNAPSHOT_DIR.mkdir(parents=True)
(SNAPSHOT_DIR / "data").mkdir()
(SNAPSHOT_DIR / "reports").mkdir()
(SNAPSHOT_DIR / "src" / "data").mkdir(parents=True)


# ============================================================
# COPY CLEAN DATA
# ============================================================

print("\nCOPYING CLEAN DATA")

destination_clean = SNAPSHOT_DIR / "data" / "clean_v4"

shutil.copytree(CLEAN_DIR, destination_clean)

for ticker in TICKERS:
    print(f"COPIED     {ticker}.NS.csv")


# ============================================================
# COPY AUDIT REPORTS
# ============================================================

print("\nCOPYING AUDIT REPORTS")

copied_reports = []
missing_reports = []

for filename in AUDIT_REPORTS:
    source = REPORT_DIR / filename

    if not source.exists():
        missing_reports.append(filename)
        continue

    destination = SNAPSHOT_DIR / "reports" / filename
    shutil.copy2(source, destination)

    copied_reports.append(filename)
    print(f"COPIED     {filename}")


# ============================================================
# COPY RESEARCH SCRIPTS
# ============================================================

print("\nCOPYING RESEARCH SCRIPTS")

copied_scripts = []
missing_scripts = []

for filename in SOURCE_SCRIPTS:
    source = SOURCE_DIR / filename

    if not source.exists():
        missing_scripts.append(filename)
        continue

    destination = SNAPSHOT_DIR / "src" / "data" / filename
    shutil.copy2(source, destination)

    copied_scripts.append(filename)
    print(f"COPIED     {filename}")


# ============================================================
# BUILD FILE MANIFEST
# ============================================================

manifest_rows = []

for path in sorted(SNAPSHOT_DIR.rglob("*")):
    if not path.is_file():
        continue

    relative_path = path.relative_to(SNAPSHOT_DIR).as_posix()

    row = {
        "Relative_Path": relative_path,
        "Size_Bytes": path.stat().st_size,
        "SHA256": sha256_file(path),
        "Rows": "",
        "Columns": "",
        "Date_Min": "",
        "Date_Max": "",
    }

    if path.suffix.lower() == ".csv":
        details = csv_details(path)
        row["Rows"] = details.get("rows", "")
        row["Columns"] = details.get("columns", "")
        row["Date_Min"] = details.get("date_min", "")
        row["Date_Max"] = details.get("date_max", "")

    manifest_rows.append(row)


manifest_path = SNAPSHOT_DIR / "file_manifest.csv"

pd.DataFrame(manifest_rows).to_csv(
    manifest_path,
    index=False,
)


# ============================================================
# SNAPSHOT METADATA
# ============================================================

metadata = {
    "snapshot_name": SNAPSHOT_NAME,
    "created_utc": datetime.now(timezone.utc).isoformat(),
    "purpose": "Research-only NSE stock prediction dataset",
    "tickers": TICKERS,
    "clean_data_directory": "data/clean_v4",
    "expected_rows_per_stock": 1235,
    "total_stock_rows": 6175,
    "target_horizon_trading_sessions": 5,
    "target_definition": "Adj Close shifted by -5 sessions / Adj Close - 1",
    "corporate_action_policy": {
        "dividends": "Included in total-return target",
        "bonus": "Included after historical share-unit verification",
        "itc_demerger": "Unresolved; five crossing target windows excluded",
    },
    "research_status": "RESEARCH_ONLY_NOT_MODEL_READY",
    "training_performed": False,
    "source_market_data_modified": False,
    "training_data_modified": False,
    "copied_reports": copied_reports,
    "missing_reports": missing_reports,
    "copied_scripts": copied_scripts,
    "missing_scripts": missing_scripts,
    "manifest": "file_manifest.csv",
}

metadata_path = SNAPSHOT_DIR / "snapshot_metadata.json"

metadata_path.write_text(
    json.dumps(metadata, indent=2),
    encoding="utf-8",
)


# ============================================================
# SHA256 CHECKSUM FILE
# ============================================================

checksum_path = SNAPSHOT_DIR / "checksums.sha256"

with checksum_path.open("w", encoding="utf-8") as file:
    for path in sorted(SNAPSHOT_DIR.rglob("*")):
        if not path.is_file() or path == checksum_path:
            continue

        relative_path = path.relative_to(SNAPSHOT_DIR).as_posix()
        file.write(f"{sha256_file(path)}  {relative_path}\n")


# ============================================================
# VERIFY SNAPSHOT COPIES
# ============================================================

print("\nVERIFYING COPIED STOCK FILES")

verification_passed = True

for ticker in TICKERS:
    original = CLEAN_DIR / f"{ticker}.NS.csv"
    copied = destination_clean / f"{ticker}.NS.csv"

    original_hash = sha256_file(original)
    copied_hash = sha256_file(copied)

    if original_hash != copied_hash:
        verification_passed = False
        print(f"FAIL       {ticker}")
    else:
        print(f"PASS       {ticker}")


if not verification_passed:
    raise RuntimeError("Snapshot verification failed")


# ============================================================
# FINAL SUMMARY
# ============================================================

total_size = sum(
    path.stat().st_size
    for path in SNAPSHOT_DIR.rglob("*")
    if path.is_file()
)

print("\n" + "=" * 70)
print("SNAPSHOT COMPLETED")
print("=" * 70)

print(f"Snapshot       : {SNAPSHOT_DIR}")
print(f"Stock files    : {len(TICKERS)}")
print(f"Stock rows     : {6175}")
print(f"Audit reports  : {len(copied_reports)}")
print(f"Research scripts: {len(copied_scripts)}")
print(f"Missing reports: {len(missing_reports)}")
print(f"Missing scripts: {len(missing_scripts)}")
print(f"Total size     : {total_size / (1024 * 1024):.2f} MB")

print("\nFILES CREATED:")
print("  file_manifest.csv")
print("  snapshot_metadata.json")
print("  checksums.sha256")

print("\nOriginal clean_v4 data modified: NO")
print("Original reports modified: NO")
print("Model artifacts modified: NO")
print("Training performed: NO")
print("ITC demerger status: UNRESOLVED")
print("Research status: NOT MODEL READY")
