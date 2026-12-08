
from pathlib import Path
import json

import numpy as np
import pandas as pd

INPUT = Path(
    "data/split_plans/historical_v1/"
    "historical_split_assignments.csv"
)

OUTPUT_DIR = Path("reports/baselines_v1")
DETAILS = OUTPUT_DIR / "baseline_metrics_by_stock.csv"
POOLED = OUTPUT_DIR / "baseline_metrics_pooled.csv"
MANIFEST = OUTPUT_DIR / "baseline_manifest.json"

if any(path.exists() for path in [DETAILS, POOLED, MANIFEST]):
    raise FileExistsError(
        "Baseline output already exists. Refusing to overwrite."
    )

df = pd.read_csv(INPUT)

required = [
    "Date",
    "Ticker",
    "Split",
    "Target_Return_5D",
]

for column in required:
    if column not in df.columns:
        raise ValueError(f"Missing column: {column}")

if df[required].isna().any().any():
    raise ValueError("Missing values in baseline inputs")

if not np.isfinite(
    df["Target_Return_5D"].to_numpy(dtype=float)
).all():
    raise ValueError("Non-finite target values")

train = df[df["Split"] == "TRAIN"].copy()

evaluation = df[
    df["Split"].isin(["VALIDATION", "HISTORICAL_TEST"])
].copy()

if train.empty or evaluation.empty:
    raise ValueError("Training or evaluation data is empty")

# Forecast constants are learned from TRAIN ONLY.
training_stats = train.groupby("Ticker")["Target_Return_5D"].agg(
    Training_Mean="mean",
    Training_Median="median",
)

if set(training_stats.index) != set(df["Ticker"].unique()):
    raise ValueError("A ticker is missing from training statistics")

evaluation = evaluation.join(
    training_stats,
    on="Ticker",
    validate="many_to_one",
)

evaluation["Zero_Return"] = 0.0
evaluation["Training_Mean"] = evaluation["Training_Mean"].astype(float)
evaluation["Training_Median"] = evaluation["Training_Median"].astype(float)

forecast_columns = [
    "Zero_Return",
    "Training_Mean",
    "Training_Median",
]

def calculate_metrics(part, forecast_column):
    actual = part["Target_Return_5D"].to_numpy(dtype=float)
    predicted = part[forecast_column].to_numpy(dtype=float)

    error = predicted - actual

    return {
        "Observations": len(part),
        "MAE": float(np.mean(np.abs(error))),
        "RMSE": float(np.sqrt(np.mean(error ** 2))),
        "Directional_Accuracy_Pct": float(
            np.mean(np.sign(predicted) == np.sign(actual)) * 100
        ),
        "Mean_Actual_Return": float(np.mean(actual)),
        "Mean_Predicted_Return": float(np.mean(predicted)),
        "Forecast_Bias": float(np.mean(error)),
    }

rows = []

for split_name in ["VALIDATION", "HISTORICAL_TEST"]:
    split_data = evaluation[
        evaluation["Split"] == split_name
    ]

    for ticker in sorted(split_data["Ticker"].unique()):
        stock_data = split_data[
            split_data["Ticker"] == ticker
        ]

        for forecast in forecast_columns:
            result = calculate_metrics(stock_data, forecast)

            rows.append({
                "Split": split_name,
                "Ticker": ticker,
                "Baseline": forecast,
                **result,
            })

details = pd.DataFrame(rows)

pooled_rows = []

for split_name in ["VALIDATION", "HISTORICAL_TEST"]:
    split_data = evaluation[
        evaluation["Split"] == split_name
    ]

    for forecast in forecast_columns:
        result = calculate_metrics(split_data, forecast)

        pooled_rows.append({
            "Split": split_name,
            "Baseline": forecast,
            **result,
        })

pooled = pd.DataFrame(pooled_rows)

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

details.to_csv(DETAILS, index=False)
pooled.to_csv(POOLED, index=False)

manifest = {
    "name": "baseline_evaluation_v1",
    "input": str(INPUT),
    "forecast_methods": forecast_columns,
    "training_rows": len(train),
    "validation_rows": int(
        (df["Split"] == "VALIDATION").sum()
    ),
    "historical_test_rows": int(
        (df["Split"] == "HISTORICAL_TEST").sum()
    ),
    "training_statistics_by_ticker": {
        ticker: {
            "mean": float(values["Training_Mean"]),
            "median": float(values["Training_Median"]),
        }
        for ticker, values in training_stats.to_dict("index").items()
    },
    "metrics": [
        "MAE",
        "RMSE",
        "Directional_Accuracy_Pct",
        "Mean_Actual_Return",
        "Mean_Predicted_Return",
        "Forecast_Bias",
    ],
    "historical_test_is_pristine": False,
    "model_training_performed": False,
    "status": "BASELINES_EVALUATED_RESEARCH_ONLY",
}

MANIFEST.write_text(json.dumps(manifest, indent=2))

print("=" * 72)
print("BASELINE EVALUATION")
print("=" * 72)

print("Training observations:", len(train))
print("Validation observations:", manifest["validation_rows"])
print("Historical test observations:", manifest["historical_test_rows"])

print("\nTRAINING-ONLY FORECAST STATISTICS")
print(
    training_stats.rename_axis("Ticker")
    .round(6)
    .to_string()
)

print("\nPOOLED BASELINE METRICS")
print(
    pooled.round(6).to_string(index=False)
)

print("\nOUTPUT FILES")
print(DETAILS)
print(POOLED)
print(MANIFEST)

print("\nTraining statistics used: TRAIN ONLY")
print("Historical test used for tuning: NO")
print("Machine-learning model trained: NO")
print("OVERALL: COMPLETE")
