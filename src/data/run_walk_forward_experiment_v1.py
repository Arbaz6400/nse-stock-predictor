import json
from pathlib import Path

import numpy as np
import pandas as pd

from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler


ROOT = Path(".")
INPUT = ROOT / "data/split_plans/historical_v1/historical_split_assignments.csv"
OUTPUT = ROOT / "reports/model_experiments/walk_forward_v1"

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
RANDOM_SEED = 42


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
                random_state=RANDOM_SEED,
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
                random_state=RANDOM_SEED,
            )),
        ]),
    }


def calculate_metrics(actual, predicted):
    actual = np.asarray(actual, dtype=float)
    predicted = np.asarray(predicted, dtype=float)

    if len(actual) == 0:
        raise ValueError("Cannot calculate metrics on an empty sample")

    mae = float(mean_absolute_error(actual, predicted))
    rmse = float(np.sqrt(mean_squared_error(actual, predicted)))
    bias = float(np.mean(predicted - actual))

    eligible = (actual != 0) & (predicted != 0)
    direction_accuracy = (
        float(np.mean(np.sign(actual[eligible]) == np.sign(predicted[eligible])) * 100)
        if eligible.sum() else np.nan
    )

    return {
        "MAE": mae,
        "RMSE": rmse,
        "Bias": bias,
        "Directional_Accuracy_Pct": direction_accuracy,
        "Directional_Coverage_Pct": (
            float(eligible.sum() / np.count_nonzero(actual) * 100)
            if np.count_nonzero(actual) else np.nan
        ),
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
        TARGET,
        "Date",
        "Ticker",
        "Target_End_Date",
        "Split",
    ]
    missing = sorted(set(required) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    if df[required].isna().any().any():
        raise ValueError("Missing values found in walk-forward inputs")

    numeric_columns = FEATURES + [TARGET]
    if not np.isfinite(df[numeric_columns].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite values found in walk-forward inputs")

    if df.duplicated(["Date", "Ticker"]).any():
        raise ValueError("Duplicate date/ticker records found")

    train_base = df[df["Split"] == "TRAIN"].copy()
    validation = df[df["Split"] == "VALIDATION"].copy()
    historical_test = df[df["Split"] == "HISTORICAL_TEST"]

    if train_base.empty:
        raise ValueError("Original training split is empty")
    if validation.empty:
        raise ValueError("Validation split is empty")
    if not historical_test.empty:
        print("Historical test rows excluded:", len(historical_test))

    if len(train_base) != 3575:
        raise ValueError("Unexpected original training row count")
    if len(validation) != 750:
        raise ValueError("Unexpected validation row count")

    if not set(train_base["Ticker"]) == set(validation["Ticker"]):
        raise ValueError("Train/validation ticker mismatch")

    if not (
        train_base["Target_End_Date"].max()
        < validation["Date"].min()
    ):
        raise ValueError("Original training targets overlap validation")

    validation = validation.sort_values(["Date", "Ticker"])
    validation["Month"] = validation["Date"].dt.to_period("M").astype(str)
    months = sorted(validation["Month"].unique())

    prediction_frames = []
    training_logs = []

    print("Starting monthly walk-forward experiment")
    print("Validation months:", months)

    for month in months:
        month_rows = validation[validation["Month"] == month].copy()
        first_prediction_date = month_rows["Date"].min()

        base_training = train_base[
            train_base["Target_End_Date"] < first_prediction_date
        ].copy()

        matured_validation = validation[
            (validation["Split"] == "VALIDATION")
            & (validation["Target_End_Date"] < first_prediction_date)
        ].copy()

        training = pd.concat(
            [base_training, matured_validation],
            ignore_index=True,
        ).drop_duplicates(["Date", "Ticker"])

        if training.duplicated(["Date", "Ticker"]).any():
            raise ValueError("Duplicate rows in monthly training data")

        if (training["Target_End_Date"] >= first_prediction_date).any():
            raise ValueError("Immature target entered monthly training")

        if set(training["Ticker"]) != set(month_rows["Ticker"]):
            raise ValueError("Training/month ticker mismatch")

        X_train = training[FEATURES]
        y_train = training[TARGET].astype(float)

        X_month = month_rows[FEATURES]

        training_stats = training.groupby("Ticker")[TARGET].agg(
            Training_Mean="mean",
            Training_Median="median",
        )

        month_result = month_rows[["Date", "Ticker", "Target_End_Date", TARGET, "Month"]].copy()

        month_result["Method"] = "Zero_Return"
        month_result["Predicted_Return"] = 0.0
        prediction_frames.append(month_result)

        mean_predictions = month_rows["Ticker"].map(
            training_stats["Training_Mean"]
        ).to_numpy(dtype=float)

        median_predictions = month_rows["Ticker"].map(
            training_stats["Training_Median"]
        ).to_numpy(dtype=float)

        mean_result = month_rows[["Date", "Ticker", "Target_End_Date", TARGET, "Month"]].copy()
        mean_result["Method"] = "Training_Mean"
        mean_result["Predicted_Return"] = mean_predictions
        prediction_frames.append(mean_result)

        median_result = month_rows[["Date", "Ticker", "Target_End_Date", TARGET, "Month"]].copy()
        median_result["Method"] = "Training_Median"
        median_result["Predicted_Return"] = median_predictions
        prediction_frames.append(median_result)

        for name, model in build_models().items():
            model.fit(X_train, y_train)
            predictions = model.predict(X_month)

            model_result = month_rows[["Date", "Ticker", "Target_End_Date", TARGET, "Month"]].copy()
            model_result["Method"] = name
            model_result["Predicted_Return"] = np.asarray(predictions, dtype=float)
            prediction_frames.append(model_result)

        training_logs.append({
            "Month": month,
            "First_Prediction_Date": first_prediction_date.strftime("%Y-%m-%d"),
            "Prediction_Rows": len(month_rows),
            "Training_Rows": len(training),
            "Training_Max_Target_End_Date": training["Target_End_Date"].max().strftime("%Y-%m-%d"),
            "Historical_Test_Rows_Used": int(
                training["Split"].eq("HISTORICAL_TEST").sum()
            ),
        })

        print(
            f"{month}: {len(month_rows)} predictions, "
            f"{len(training)} matured training rows"
        )

    all_predictions = pd.concat(prediction_frames, ignore_index=True)
    all_predictions["Actual_Return"] = all_predictions[TARGET]
    all_predictions["Predicted_Direction"] = np.sign(
        all_predictions["Predicted_Return"]
    )

    metric_rows = []

    methods = all_predictions["Method"].unique()

    for method in methods:
        method_predictions = all_predictions[
            all_predictions["Method"] == method
        ]

        # Pooled metrics.
        metrics = calculate_metrics(
            method_predictions["Actual_Return"],
            method_predictions["Predicted_Return"],
        )
        metric_rows.append({
            "Scope": "POOLED",
            "Month": "ALL_VALIDATION",
            "Method": method,
            "Ticker": "POOLED",
            "Rows": len(method_predictions),
            **metrics,
        })

        # Per-stock pooled metrics.
        for ticker in sorted(method_predictions["Ticker"].unique()):
            stock = method_predictions[
                method_predictions["Ticker"] == ticker
            ]
            metrics = calculate_metrics(
                stock["Actual_Return"],
                stock["Predicted_Return"],
            )
            metric_rows.append({
                "Scope": "TICKER",
                "Month": "ALL_VALIDATION",
                "Method": method,
                "Ticker": ticker,
                "Rows": len(stock),
                **metrics,
            })

        # Per-month pooled metrics.
        for month in months:
            month_data = method_predictions[
                method_predictions["Month"] == month
            ]
            metrics = calculate_metrics(
                month_data["Actual_Return"],
                month_data["Predicted_Return"],
            )
            metric_rows.append({
                "Scope": "MONTH",
                "Month": month,
                "Method": method,
                "Ticker": "POOLED",
                "Rows": len(month_data),
                **metrics,
            })

        # Per-stock, per-month metrics.
        for month in months:
            month_data = method_predictions[
                method_predictions["Month"] == month
            ]
            for ticker in sorted(month_data["Ticker"].unique()):
                stock_month = month_data[month_data["Ticker"] == ticker]
                metrics = calculate_metrics(
                    stock_month["Actual_Return"],
                    stock_month["Predicted_Return"],
                )
                metric_rows.append({
                    "Scope": "TICKER_MONTH",
                    "Month": month,
                    "Method": method,
                    "Ticker": ticker,
                    "Rows": len(stock_month),
                    **metrics,
                })

    metrics_df = pd.DataFrame(metric_rows)

    pooled = metrics_df[
        (metrics_df["Scope"] == "POOLED")
        & (metrics_df["Ticker"] == "POOLED")
    ].copy()

    zero_mae = float(
        pooled.loc[pooled["Method"] == "Zero_Return", "MAE"].iloc[0]
    )
    zero_rmse = float(
        pooled.loc[pooled["Method"] == "Zero_Return", "RMSE"].iloc[0]
    )

    metrics_df["MAE_Improvement_vs_Zero_Pct"] = (
        (1 - metrics_df["MAE"] / zero_mae) * 100
    )
    metrics_df["RMSE_Change_vs_Zero_Pct"] = (
        (metrics_df["RMSE"] / zero_rmse - 1) * 100
    )

    OUTPUT.mkdir(parents=True)

    predictions_path = OUTPUT / "walk_forward_predictions.csv"
    training_log_path = OUTPUT / "monthly_training_log.csv"
    metrics_path = OUTPUT / "walk_forward_metrics.csv"
    ticker_metrics_path = OUTPUT / "walk_forward_metrics_by_stock.csv"
    manifest_path = OUTPUT / "experiment_manifest.json"

    all_predictions.to_csv(predictions_path, index=False)
    pd.DataFrame(training_logs).to_csv(training_log_path, index=False)
    metrics_df.to_csv(metrics_path, index=False)

    ticker_metrics = metrics_df[
        metrics_df["Scope"] == "TICKER"
    ].copy()
    ticker_metrics.to_csv(ticker_metrics_path, index=False)

    manifest = {
        "experiment": "monthly_walk_forward_v1",
        "status": "VALIDATION_EVALUATED",
        "source": str(INPUT),
        "features": FEATURES,
        "target": TARGET,
        "retraining_unit": "calendar_month",
        "training_rule": "Target_End_Date < first_prediction_date_of_month",
        "original_training_rows": len(train_base),
        "validation_rows": len(validation),
        "months_evaluated": len(months),
        "historical_test_evaluated": False,
        "historical_test_rows_used": 0,
        "random_seed": RANDOM_SEED,
        "methods": [
            "Zero_Return",
            "Training_Mean",
            "Training_Median",
            "Ridge",
            "RandomForest",
            "HistGradientBoosting",
        ],
        "model_configuration": {
            "Ridge": {"alpha": 10.0},
            "RandomForest": {
                "n_estimators": 400,
                "max_depth": None,
                "min_samples_leaf": 10,
                "max_features": 0.8,
                "random_state": RANDOM_SEED,
            },
            "HistGradientBoosting": {
                "max_iter": 200,
                "learning_rate": 0.05,
                "max_leaf_nodes": 15,
                "min_samples_leaf": 20,
                "l2_regularization": 1.0,
                "random_state": RANDOM_SEED,
            },
        },
        "outputs": [
            str(predictions_path),
            str(training_log_path),
            str(metrics_path),
            str(ticker_metrics_path),
        ],
    }
    manifest_path.write_text(json.dumps(manifest, indent=2))

    print("\nWALK-FORWARD VALIDATION RESULTS")
    print("=" * 72)
    display = pooled[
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
