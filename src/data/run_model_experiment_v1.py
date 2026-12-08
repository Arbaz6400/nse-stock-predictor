
import json
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.ensemble import RandomForestRegressor, HistGradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(".")
INPUT = ROOT / "data/split_plans/historical_v1/historical_split_assignments.csv"
OUTPUT = ROOT / "reports/model_experiments/experiment_v1"

FEATURES = [
    "Daily_Return_1D",
    "Momentum_5D",
    "Momentum_10D",
    "Momentum_20D",
    "Close_vs_SMA20",
    "Close_vs_SMA50",
    "Close_vs_SMA200",
    "RSI_14",
    "MACD_Pct",
    "MACD_Signal_Pct",
    "MACD_Histogram_Pct",
    "Volatility_5D",
    "Volatility_10D",
    "Volatility_20D",
    "Open_Gap_Return",
    "Open_Close_Return",
    "High_Low_Range",
    "Close_Location",
    "ATR_14_Pct",
    "Log_Volume_Ratio_20",
    "Log_Volume_Change_1D",
]

TARGET = "Target_Return_5D"


def build_models():
    return {
        "Ridge": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
            ("model", Ridge(alpha=10.0)),
        ]),

        "RandomForest": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", RandomForestRegressor(
                n_estimators=400,
                max_depth=None,
                min_samples_leaf=10,
                max_features=0.8,
                random_state=42,
                n_jobs=-1,
            )),
        ]),

        "HistGradientBoosting": Pipeline([
            ("imputer", SimpleImputer(strategy="median")),
            ("model", HistGradientBoostingRegressor(
                max_iter=200,
                learning_rate=0.05,
                max_leaf_nodes=15,
                min_samples_leaf=20,
                l2_regularization=1.0,
                random_state=42,
            )),
        ]),
    }


def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    bias = float(np.mean(predicted - actual))

    nonzero_actual = actual != 0
    eligible = nonzero_actual & (predicted != 0)

    direction_coverage = (
        float(eligible.sum() / nonzero_actual.sum() * 100)
        if nonzero_actual.sum() else np.nan
    )

    direction_accuracy = (
        float(
            (np.sign(actual[eligible]) == np.sign(predicted[eligible]))
            .mean() * 100
        )
        if eligible.sum() else np.nan
    )

    return {
        "MAE": mae,
        "RMSE": rmse,
        "Bias": bias,
        "Directional_Accuracy_Pct": direction_accuracy,
        "Directional_Coverage_Pct": direction_coverage,
        "Directional_Sample_Count": int(eligible.sum()),
    }


def main():
    if OUTPUT.exists():
        raise FileExistsError(
            f"{OUTPUT} already exists. Refusing to overwrite."
        )

    df = pd.read_csv(INPUT)
    df["Date"] = pd.to_datetime(df["Date"])
    df["Target_End_Date"] = pd.to_datetime(df["Target_End_Date"])

    required = FEATURES + [
        TARGET, "Date", "Ticker", "Target_End_Date", "Split"
    ]

    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if df[required].isna().any().any():
        raise ValueError("Missing values found in experiment inputs.")

    if df.duplicated(["Date", "Ticker"]).any():
        raise ValueError("Duplicate date/ticker records found.")

    train = df[df["Split"] == "TRAIN"].copy()
    validation = df[df["Split"] == "VALIDATION"].copy()

    if len(train) != 3575 or len(validation) != 750:
        raise ValueError("Unexpected train or validation row count.")

    if set(train["Ticker"]) != set(validation["Ticker"]):
        raise ValueError("Train/validation ticker mismatch.")

    if not (train["Target_End_Date"].max() < validation["Date"].min()):
        raise ValueError("Training target dates overlap validation.")

    X_train = train[FEATURES]
    y_train = train[TARGET].astype(float)

    X_val = validation[FEATURES]
    y_val = validation[TARGET].astype(float)

    # Training-only ticker statistics.
    train_stats = train.groupby("Ticker")[TARGET].agg(
        Training_Mean="mean",
        Training_Median="median",
    )

    majority_direction = train.groupby("Ticker")[TARGET].apply(
        lambda x: 1 if (x > 0).sum() >= (x < 0).sum() else -1
    )

    prediction_frames = []

    def add_predictions(name, predicted_return=None, predicted_direction=None):
        result = validation[["Date", "Ticker", TARGET]].copy()
        result["Method"] = name

        if predicted_return is None:
            result["Predicted_Return"] = np.nan
        else:
            result["Predicted_Return"] = np.asarray(
                predicted_return, dtype=float
            )

        if predicted_direction is None:
            result["Predicted_Direction"] = np.sign(
                result["Predicted_Return"]
            )
        else:
            result["Predicted_Direction"] = np.asarray(
                predicted_direction, dtype=float
            )

        prediction_frames.append(result)

    # Simple regression baselines.
    add_predictions("Zero_Return", np.zeros(len(validation)))

    means = validation["Ticker"].map(train_stats["Training_Mean"]).to_numpy()
    medians = validation["Ticker"].map(train_stats["Training_Median"]).to_numpy()

    add_predictions("Training_Mean", means)
    add_predictions("Training_Median", medians)

    # Direction-only baseline. No arbitrary return magnitude is assigned.
    majority = validation["Ticker"].map(majority_direction).to_numpy()
    add_predictions(
        "Training_Majority_Direction",
        predicted_direction=majority,
    )

    # Fit each candidate using TRAIN only.
    models = build_models()

    for name, model in models.items():
        print(f"Fitting {name}...")
        model.fit(X_train, y_train)
        predictions = model.predict(X_val)
        add_predictions(name, predictions)

    all_predictions = pd.concat(prediction_frames, ignore_index=True)

    metric_rows = []

    methods = all_predictions["Method"].unique()

    for method in methods:
        part = all_predictions[all_predictions["Method"] == method]

        for ticker in sorted(validation["Ticker"].unique()):
            stock = part[part["Ticker"] == ticker]

            if method == "Training_Majority_Direction":
                actual = stock[TARGET].to_numpy()
                pred_direction = stock["Predicted_Direction"].to_numpy()
                eligible = (actual != 0) & (pred_direction != 0)

                metrics = {
                    "MAE": np.nan,
                    "RMSE": np.nan,
                    "Bias": np.nan,
                    "Directional_Accuracy_Pct": (
                        float(
                            (np.sign(actual[eligible]) ==
                             np.sign(pred_direction[eligible])).mean() * 100
                        ) if eligible.any() else np.nan
                    ),
                    "Directional_Coverage_Pct": (
                        float(eligible.sum() / (actual != 0).sum() * 100)
                        if (actual != 0).any() else np.nan
                    ),
                    "Directional_Sample_Count": int(eligible.sum()),
                }
            else:
                metrics = calculate_metrics(
                    stock[TARGET],
                    stock["Predicted_Return"],
                )

            metric_rows.append({
                "Split": "VALIDATION",
                "Method": method,
                "Ticker": ticker,
                "Rows": len(stock),
                **metrics,
            })

        # Pooled result.
        if method == "Training_Majority_Direction":
            actual = part[TARGET].to_numpy()
            pred_direction = part["Predicted_Direction"].to_numpy()
            eligible = (actual != 0) & (pred_direction != 0)

            metrics = {
                "MAE": np.nan,
                "RMSE": np.nan,
                "Bias": np.nan,
                "Directional_Accuracy_Pct": (
                    float(
                        (np.sign(actual[eligible]) ==
                         np.sign(pred_direction[eligible])).mean() * 100
                    ) if eligible.any() else np.nan
                ),
                "Directional_Coverage_Pct": (
                    float(eligible.sum() / (actual != 0).sum() * 100)
                    if (actual != 0).any() else np.nan
                ),
                "Directional_Sample_Count": int(eligible.sum()),
            }
        else:
            metrics = calculate_metrics(
                part[TARGET],
                part["Predicted_Return"],
            )

        metric_rows.append({
            "Split": "VALIDATION",
            "Method": method,
            "Ticker": "POOLED",
            "Rows": len(part),
            **metrics,
        })

    metrics_df = pd.DataFrame(metric_rows)

    # Compare regression methods against zero-return baseline.
    pooled = metrics_df[metrics_df["Ticker"] == "POOLED"].copy()
    zero = pooled[pooled["Method"] == "Zero_Return"].iloc[0]

    metrics_df["MAE_Improvement_vs_Zero_Pct"] = np.nan
    metrics_df["RMSE_Change_vs_Zero_Pct"] = np.nan

    for index, row in metrics_df.iterrows():
        if pd.notna(row["MAE"]) and row["MAE"] >= 0:
            metrics_df.loc[index, "MAE_Improvement_vs_Zero_Pct"] = (
                (1 - row["MAE"] / zero["MAE"]) * 100
            )
            metrics_df.loc[index, "RMSE_Change_vs_Zero_Pct"] = (
                (row["RMSE"] / zero["RMSE"] - 1) * 100
            )

    OUTPUT.mkdir(parents=True)

    metrics_path = OUTPUT / "validation_metrics.csv"
    predictions_path = OUTPUT / "validation_predictions.csv"
    manifest_path = OUTPUT / "experiment_manifest.json"

    metrics_df.to_csv(metrics_path, index=False)
    all_predictions.to_csv(predictions_path, index=False)

    manifest = {
        "experiment": "pooled_models_v1",
        "status": "VALIDATION_EVALUATED",
        "training_rows": len(train),
        "validation_rows": len(validation),
        "historical_test_evaluated": False,
        "features": FEATURES,
        "target": TARGET,
        "models": list(models.keys()),
        "random_seed": 42,
        "training_only_baselines": {
            ticker: {
                "mean": float(train_stats.loc[ticker, "Training_Mean"]),
                "median": float(train_stats.loc[ticker, "Training_Median"]),
                "majority_direction": int(majority_direction.loc[ticker]),
            }
            for ticker in sorted(train_stats.index)
        },
        "outputs": [
            str(metrics_path),
            str(predictions_path),
        ],
    }

    manifest_path.write_text(json.dumps(manifest, indent=2))

    print("\nEXPERIMENT COMPLETE")
    print("===================")
    print("Training rows:", len(train))
    print("Validation rows:", len(validation))
    print("Features:", len(FEATURES))
    print("Historical test evaluated: NO")

    print("\nPOOLED VALIDATION RESULTS")
    print("=========================")
    display = metrics_df[metrics_df["Ticker"] == "POOLED"][
        [
            "Method",
            "MAE",
            "RMSE",
            "Bias",
            "Directional_Accuracy_Pct",
            "MAE_Improvement_vs_Zero_Pct",
            "RMSE_Change_vs_Zero_Pct",
        ]
    ]
    print(display.to_string(index=False, float_format=lambda x: f"{x:.6f}"))

    print("\nReports saved to:", OUTPUT)


if __name__ == "__main__":
    main()
