
from pathlib import Path
import hashlib
import json

import pandas as pd

SOURCE = Path("data/processed_v2/features_targets_v2.csv")
SOURCE_MANIFEST = Path("data/processed_v2/dataset_manifest_v2.json")

OUTPUT_DIR = Path("data/split_plans/historical_v1")
ASSIGNMENTS = OUTPUT_DIR / "historical_split_assignments.csv"
SUMMARY = OUTPUT_DIR / "historical_split_summary.csv"
MANIFEST = OUTPUT_DIR / "historical_split_manifest.json"

if any(p.exists() for p in [ASSIGNMENTS, SUMMARY, MANIFEST]):
    raise FileExistsError(
        "Split plan already exists. Refusing to overwrite."
    )

# Verify source dataset against its manifest.
source_hash = hashlib.sha256(SOURCE.read_bytes()).hexdigest()
source_manifest = json.loads(SOURCE_MANIFEST.read_text())

if source_hash != source_manifest["sha256"]:
    raise ValueError("V2 source checksum does not match its manifest")

df = pd.read_csv(SOURCE)

required = [
    "Date",
    "Ticker",
    "Target_End_Date",
    "Target_Return_5D",
]

for column in required:
    if column not in df.columns:
        raise ValueError(f"Missing required column: {column}")

df["Date"] = pd.to_datetime(df["Date"])
df["Target_End_Date"] = pd.to_datetime(df["Target_End_Date"])

if df.duplicated(["Ticker", "Date"]).any():
    raise ValueError("Duplicate ticker/date records detected")

# Use common prediction dates across all stocks.
unique_dates = sorted(df["Date"].unique())

if len(unique_dates) < 100:
    raise ValueError("Insufficient dates for chronological splitting")

train_boundary = pd.Timestamp(
    unique_dates[int(len(unique_dates) * 0.70)]
)

test_boundary = pd.Timestamp(
    unique_dates[int(len(unique_dates) * 0.85)]
)

# Classify every row. Boundary-crossing observations are
# explicitly retained in the assignment file as embargo rows.
conditions = [
    (
        (df["Date"] < train_boundary)
        & (df["Target_End_Date"] < train_boundary)
    ),
    (
        (df["Date"] < train_boundary)
        & (df["Target_End_Date"] >= train_boundary)
    ),
    (
        (df["Date"] >= train_boundary)
        & (df["Date"] < test_boundary)
        & (df["Target_End_Date"] < test_boundary)
    ),
    (
        (df["Date"] >= train_boundary)
        & (df["Date"] < test_boundary)
        & (df["Target_End_Date"] >= test_boundary)
    ),
    df["Date"] >= test_boundary,
]

labels = [
    "TRAIN",
    "EMBARGO_BEFORE_VALIDATION",
    "VALIDATION",
    "EMBARGO_BEFORE_TEST",
    "HISTORICAL_TEST",
]

df["Split"] = "UNASSIGNED"

for condition, label in zip(conditions, labels):
    df.loc[condition, "Split"] = label

if (df["Split"] == "UNASSIGNED").any():
    raise ValueError("Some observations were not assigned")

# Validate the two split boundaries.
train = df[df["Split"] == "TRAIN"]
validation = df[df["Split"] == "VALIDATION"]
test = df[df["Split"] == "HISTORICAL_TEST"]

if not (train["Date"] < train_boundary).all():
    raise ValueError("Training prediction date crosses boundary")

if not (train["Target_End_Date"] < train_boundary).all():
    raise ValueError("Training target crosses validation boundary")

if not (validation["Date"] >= train_boundary).all():
    raise ValueError("Validation starts before training boundary")

if not (validation["Date"] < test_boundary).all():
    raise ValueError("Validation prediction date crosses test boundary")

if not (validation["Target_End_Date"] < test_boundary).all():
    raise ValueError("Validation target crosses test boundary")

if not (test["Date"] >= test_boundary).all():
    raise ValueError("Historical test starts before its boundary")

# Summarize all assignments by ticker.
summary = (
    df.groupby(["Ticker", "Split"])
    .size()
    .unstack(fill_value=0)
    .reset_index()
)

split_columns = [
    "TRAIN",
    "EMBARGO_BEFORE_VALIDATION",
    "VALIDATION",
    "EMBARGO_BEFORE_TEST",
    "HISTORICAL_TEST",
]

for column in split_columns:
    if column not in summary.columns:
        summary[column] = 0

summary = summary[["Ticker"] + split_columns]

# Save dates in ISO format.
df["Date"] = df["Date"].dt.strftime("%Y-%m-%d")
df["Target_End_Date"] = df["Target_End_Date"].dt.strftime("%Y-%m-%d")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

df.to_csv(ASSIGNMENTS, index=False)
summary.to_csv(SUMMARY, index=False)

manifest = {
    "name": "historical_split_v1",
    "source_dataset": str(SOURCE),
    "source_sha256": source_hash,
    "source_rows": len(df),
    "unique_prediction_dates": len(unique_dates),
    "training_boundary": train_boundary.strftime("%Y-%m-%d"),
    "historical_test_boundary": test_boundary.strftime("%Y-%m-%d"),
    "date_allocation": {
        "training": 0.70,
        "validation": 0.15,
        "historical_test": 0.15,
    },
    "target_horizon_sessions": 5,
    "boundary_rule": "Target_End_Date must be strictly before the next split boundary",
    "split_counts": {
        label: int((df["Split"] == label).sum())
        for label in labels
    },
    "training_performed": False,
    "historical_test_is_pristine": False,
    "prospective_validation_required": True,
    "status": "SPLIT_PLAN_CREATED_NOT_TRAINED",
}

MANIFEST.write_text(json.dumps(manifest, indent=2))

print("=" * 70)
print("CHRONOLOGICAL SPLIT PLAN")
print("=" * 70)

print("Source rows:", len(df))
print("Unique dates:", len(unique_dates))
print("Training boundary:", manifest["training_boundary"])
print("Historical test boundary:", manifest["historical_test_boundary"])

print("\nASSIGNMENT COUNTS")
for label, count in manifest["split_counts"].items():
    print(f"{label:30s}: {count}")

print("\nPER-STOCK SUMMARY")
print(summary.to_string(index=False))

print("\nBOUNDARY CHECKS")
print("Training target leakage: NONE")
print("Validation target leakage: NONE")
print("Cross-stock calendar boundaries: SHARED")
print("V2 source modified: NO")
print("Model training performed: NO")
print("Historical test pristine: NO")

print("\nOVERALL: PASS")
print("Assignments:", ASSIGNMENTS)
print("Summary:", SUMMARY)
print("Manifest:", MANIFEST)
