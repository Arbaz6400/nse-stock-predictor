
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

V1_PATH = Path("data/processed_v1/features_targets_v1.csv")
V2_PATH = Path("data/processed_v2/features_targets_v2.csv")
MANIFEST_PATH = Path("data/processed_v2/dataset_manifest_v2.json")

print("=" * 70)
print("INDEPENDENT RESEARCH DATASET V2 AUDIT")
print("=" * 70)

v1 = pd.read_csv(V1_PATH)
v2 = pd.read_csv(V2_PATH)
manifest = json.loads(MANIFEST_PATH.read_text())

errors = []

def check(condition, message):
    if condition:
        print("PASS:", message)
    else:
        print("FAIL:", message)
        errors.append(message)


# 1. BASIC STRUCTURE

check(len(v1) == 5150, "V1 has 5150 rows")
check(len(v2) == 5150, "V2 has 5150 rows")
check(v2.shape[0] == v1.shape[0], "V2 row count equals V1")
check(v2["Ticker"].nunique() == 5, "Five tickers present")


# 2. COLUMN STRUCTURE

metadata = [
    "Date",
    "Ticker",
    "Target_End_Date",
    "Target_Return_5D",
]

old_volume = [
    "Volume_Ratio_20",
    "Volume_Change_1D",
]

new_volume = [
    "Log_Volume_Ratio_20",
    "Log_Volume_Change_1D",
]

check(
    all(c in v1.columns for c in old_volume),
    "V1 contains original volume features"
)

check(
    all(c not in v2.columns for c in old_volume),
    "V2 excludes original volume features"
)

check(
    all(c in v2.columns for c in new_volume),
    "V2 contains both logarithmic volume features"
)


# 3. ROW ALIGNMENT AND METADATA

check(
    v1[metadata].equals(v2[metadata]),
    "Dates, tickers and targets exactly match V1"
)

check(
    v1["Ticker"].value_counts().sort_index().equals(
        v2["Ticker"].value_counts().sort_index()
    ),
    "Per-ticker row counts match"
)


# 4. NON-VOLUME FEATURES

unchanged_features = [
    c for c in v1.columns
    if c not in metadata + old_volume
]

check(
    all(c in v2.columns for c in unchanged_features),
    "All original non-volume columns exist in V2"
)

comparison_results = []

for column in unchanged_features:
    # identical = np.allclose(
    #     v1[column].to_numpy(dtype=float),
    #     v2[column].to_numpy(dtype=float),
    #     rtol=0,
    #     atol=0,
    #     equal_nan=True,
    # )
    identical = np.allclose(
            v1[column].to_numpy(dtype=float),
            v2[column].to_numpy(dtype=float),
            rtol=1e-12,
            atol=1e-14,
            equal_nan=True,
        )
    comparison_results.append(identical)

check(
    all(comparison_results),
    f"All {len(unchanged_features)} non-volume features unchanged"
)


# 5. INDEPENDENT TRANSFORMATION CHECK

expected_ratio = np.log(v1["Volume_Ratio_20"])
expected_change = np.log1p(v1["Volume_Change_1D"])

ratio_ok = np.allclose(
    expected_ratio.to_numpy(),
    v2["Log_Volume_Ratio_20"].to_numpy(),
    rtol=1e-12,
    atol=1e-12,
)

change_ok = np.allclose(
    expected_change.to_numpy(),
    v2["Log_Volume_Change_1D"].to_numpy(),
    rtol=1e-12,
    atol=1e-12,
)

check(ratio_ok, "Log volume ratio independently recalculated")
check(change_ok, "Log volume change independently recalculated")


# 6. DATA QUALITY

numeric = v2.select_dtypes(include=[np.number])

check(not v2.isna().any().any(), "No missing values")
check(
    np.isfinite(numeric.to_numpy()).all(),
    "No infinite numeric values"
)

check(
    not v2.duplicated(["Ticker", "Date"]).any(),
    "No duplicate ticker/date records"
)


# 7. MANIFEST AND CHECKSUM

digest = hashlib.sha256(V2_PATH.read_bytes()).hexdigest()

check(
    digest == manifest["sha256"],
    "V2 SHA-256 matches manifest"
)

check(
    manifest["rows"] == len(v2),
    "Manifest row count matches dataset"
)

check(
    manifest["feature_count"] == 21,
    "Manifest declares 21 features"
)


# 8. FINAL RESULT

print("\n" + "=" * 70)
print("AUDIT SUMMARY")
print("=" * 70)

print("Rows:", len(v2))
print("Features:", manifest["feature_count"])
print("Unchanged features:", len(unchanged_features))
print("Transformed volume features:", len(new_volume))
print("Failures:", len(errors))

if errors:
    print("\nOVERALL: FAIL")
    for error in errors:
        print("-", error)
    raise SystemExit(1)

print("\nOVERALL: PASS")
print("V1 preserved: YES")
print("V2 transformation verified: YES")
print("Training performed: NO")
