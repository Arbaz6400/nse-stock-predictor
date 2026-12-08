
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd

INPUT = Path("data/processed_v1/features_targets_v1.csv")
OUTPUT_DIR = Path("data/processed_v2")
OUTPUT = OUTPUT_DIR / "features_targets_v2.csv"
MANIFEST = OUTPUT_DIR / "dataset_manifest_v2.json"

if OUTPUT.exists() or MANIFEST.exists():
    raise FileExistsError(
        "V2 output already exists. Refusing to overwrite."
    )

df = pd.read_csv(INPUT)

required = [
    "Volume_Ratio_20",
    "Volume_Change_1D",
]

for column in required:
    if column not in df.columns:
        raise ValueError(f"Missing required column: {column}")

if (df["Volume_Ratio_20"] <= 0).any():
    raise ValueError("Volume ratio must be positive")

if (df["Volume_Change_1D"] <= -1).any():
    raise ValueError("Volume change cannot be <= -1")

# Log transformations preserve all observations.
df["Log_Volume_Ratio_20"] = np.log(
    df["Volume_Ratio_20"]
)

df["Log_Volume_Change_1D"] = np.log1p(
    df["Volume_Change_1D"]
)

# Retain original volume features in the audit baseline,
# but exclude them from the V2 model feature set.
df = df.drop(
    columns=[
        "Volume_Ratio_20",
        "Volume_Change_1D",
    ]
)

if df.isna().any().any():
    raise ValueError("V2 contains missing values")

if not np.isfinite(
    df.select_dtypes(include=[np.number]).to_numpy()
).all():
    raise ValueError("V2 contains infinite values")

if len(df) != 5150:
    raise ValueError(f"Unexpected row count: {len(df)}")

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT, index=False)

digest = hashlib.sha256(OUTPUT.read_bytes()).hexdigest()

metadata = {
    "dataset": "features_targets_v2",
    "source": str(INPUT),
    "rows": len(df),
    "tickers": sorted(df["Ticker"].unique().tolist()),
    "features": [
        c for c in df.columns
        if c not in [
            "Date",
            "Ticker",
            "Target_End_Date",
            "Target_Return_5D",
        ]
    ],
    "feature_count": len([
        c for c in df.columns
        if c not in [
            "Date",
            "Ticker",
            "Target_End_Date",
            "Target_Return_5D",
        ]
    ]),
    "volume_transformations": {
        "Volume_Ratio_20": "natural_log",
        "Volume_Change_1D": "natural_log1p",
    },
    "original_volume_columns_removed": True,
    "rows_removed": 0,
    "training_performed": False,
    "sha256": digest,
    "status": "RESEARCH_ONLY_NOT_MODEL_VALIDATED",
}

MANIFEST.write_text(
    json.dumps(metadata, indent=2),
    encoding="utf-8",
)

print("=" * 65)
print("RESEARCH DATASET V2")
print("=" * 65)
print("Rows:", len(df))
print("Stocks:", df["Ticker"].nunique())
print("Features:", metadata["feature_count"])
print("Log volume ratio range:",
      round(df["Log_Volume_Ratio_20"].min(), 4),
      "to",
      round(df["Log_Volume_Ratio_20"].max(), 4))
print("Log volume change range:",
      round(df["Log_Volume_Change_1D"].min(), 4),
      "to",
      round(df["Log_Volume_Change_1D"].max(), 4))
print("Rows removed: 0")
print("Training performed: NO")
print("Output:", OUTPUT)
print("Manifest:", MANIFEST)
print("SHA256:", digest)
