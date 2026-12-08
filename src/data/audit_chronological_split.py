
from pathlib import Path
import hashlib
import json

import pandas as pd

SOURCE = Path("data/processed_v2/features_targets_v2.csv")
PLAN_DIR = Path("data/split_plans/historical_v1")

ASSIGNMENTS = PLAN_DIR / "historical_split_assignments.csv"
SUMMARY = PLAN_DIR / "historical_split_summary.csv"
MANIFEST = PLAN_DIR / "historical_split_manifest.json"

source = pd.read_csv(SOURCE)
assignments = pd.read_csv(ASSIGNMENTS)
summary = pd.read_csv(SUMMARY)
manifest = json.loads(MANIFEST.read_text())

source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()

failures = []

def check(condition, message):
    if condition:
        print("PASS:", message)
    else:
        print("FAIL:", message)
        failures.append(message)

source["Date"] = pd.to_datetime(source["Date"])
source["Target_End_Date"] = pd.to_datetime(
    source["Target_End_Date"]
)

assignments["Date"] = pd.to_datetime(assignments["Date"])
assignments["Target_End_Date"] = pd.to_datetime(
    assignments["Target_End_Date"]
)

train_boundary = pd.Timestamp(manifest["training_boundary"])
test_boundary = pd.Timestamp(manifest["historical_test_boundary"])

check(source_hash == manifest["source_sha256"],
      "V2 source checksum matches split manifest")

check(len(source) == len(assignments),
      "Assignment row count matches source")

keys = ["Ticker", "Date"]

check(
    source[keys].equals(assignments[keys]),
    "Every source observation has a matching assignment"
)

check(
    source["Target_End_Date"].equals(
        assignments["Target_End_Date"]
    ),
    "Target end dates match source"
)

check(
    source["Target_Return_5D"].equals(
        assignments["Target_Return_5D"]
    ),
    "Target values match source"
)

check(
    not assignments.duplicated(keys).any(),
    "No duplicate ticker/date assignments"
)

allowed = {
    "TRAIN",
    "EMBARGO_BEFORE_VALIDATION",
    "VALIDATION",
    "EMBARGO_BEFORE_TEST",
    "HISTORICAL_TEST",
}

check(
    set(assignments["Split"].unique()) == allowed,
    "All split labels are valid"
)

train = assignments[assignments["Split"] == "TRAIN"]
embargo1 = assignments[
    assignments["Split"] == "EMBARGO_BEFORE_VALIDATION"
]
validation = assignments[
    assignments["Split"] == "VALIDATION"
]
embargo2 = assignments[
    assignments["Split"] == "EMBARGO_BEFORE_TEST"
]
test = assignments[
    assignments["Split"] == "HISTORICAL_TEST"
]

check(
    (train["Date"] < train_boundary).all()
    and (train["Target_End_Date"] < train_boundary).all(),
    "Training targets do not cross validation boundary"
)

check(
    (validation["Date"] >= train_boundary).all()
    and (validation["Date"] < test_boundary).all()
    and (validation["Target_End_Date"] < test_boundary).all(),
    "Validation targets do not cross historical test boundary"
)

check(
    (test["Date"] >= test_boundary).all(),
    "Historical test starts at or after its boundary"
)

check(
    (embargo1["Date"] < train_boundary).all()
    and (embargo1["Target_End_Date"] >= train_boundary).all(),
    "First embargo contains only boundary-crossing targets"
)

check(
    (embargo2["Date"] < test_boundary).all()
    and (embargo2["Target_End_Date"] >= test_boundary).all(),
    "Second embargo contains only boundary-crossing targets"
)

expected_counts = {
    "TRAIN": 3575,
    "EMBARGO_BEFORE_VALIDATION": 25,
    "VALIDATION": 750,
    "EMBARGO_BEFORE_TEST": 25,
    "HISTORICAL_TEST": 775,
}

for label, expected in expected_counts.items():
    actual = int((assignments["Split"] == label).sum())
    check(actual == expected, f"{label} count is {expected}")

check(
    summary["Ticker"].nunique() == 5,
    "Summary contains all five stocks"
)

check(
    manifest["training_performed"] is False,
    "No training performed"
)

check(
    manifest["historical_test_is_pristine"] is False,
    "Historical test correctly marked non-pristine"
)

print("\n" + "=" * 65)
print("SPLIT AUDIT SUMMARY")
print("=" * 65)
print("Source rows:", len(source))
print("Assignment rows:", len(assignments))
print("Failures:", len(failures))

if failures:
    print("\nOVERALL: FAIL")
    for item in failures:
        print("-", item)
    raise SystemExit(1)

print("\nOVERALL: PASS")
