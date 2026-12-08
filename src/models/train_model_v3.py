
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from xgboost import XGBRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed_adjusted"
ARTIFACT_DIR = PROJECT_ROOT / "artifacts"
REPORT_DIR = PROJECT_ROOT / "reports"

TRAIN_FILE = DATA_DIR / "train_adjusted_v3.csv"
TEST_FILE = DATA_DIR / "test_adjusted_v3.csv"

MODEL_FILE = ARTIFACT_DIR / "xgb_stock_return_model_v3.joblib"
PREDICTIONS_FILE = REPORT_DIR / "model_v3_predictions.csv"

FEATURE_COLUMNS = [
    "Close_vs_SMA20",
    "Close_vs_SMA50",
    "Close_vs_SMA200",
    "SMA20_vs_SMA50",
    "SMA50_vs_SMA200",
    "MACD_pct",
    "MACD_Signal_pct",
    "MACD_Histogram_pct",
    "Momentum_5D",
    "Momentum_10D",
    "Open_Close_Return",
    "High_Low_Range",
    "Volume_Ratio_20",
]

TARGET_COLUMN = "Target_Return_5D"


def calculate_metrics(actual, predicted):
    mae = mean_absolute_error(actual, predicted)
    rmse = np.sqrt(mean_squared_error(actual, predicted))
    r2 = r2_score(actual, predicted)

    return mae, rmse, r2


def main():
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    train = pd.read_csv(TRAIN_FILE)
    test = pd.read_csv(TEST_FILE)

    print("TRAINING MODEL V3")
    print("-----------------")

    print("Training rows:", len(train))
    print("Testing rows:", len(test))

    # Check that all required columns exist.
    required_columns = (
        FEATURE_COLUMNS + ["Ticker", TARGET_COLUMN]
    )

    for column in required_columns:
        if column not in train.columns:
            raise ValueError(f"Missing training column: {column}")

        if column not in test.columns:
            raise ValueError(f"Missing testing column: {column}")

    # Check for missing feature values.
    if train[FEATURE_COLUMNS].isna().any().any():
        raise ValueError("Training data contains missing features.")

    if test[FEATURE_COLUMNS].isna().any().any():
        raise ValueError("Testing data contains missing features.")

    # Separate numerical features.
    X_train = train[FEATURE_COLUMNS].copy()
    X_test = test[FEATURE_COLUMNS].copy()

    # Convert ticker names into numerical columns.
    train_tickers = pd.get_dummies(
        train["Ticker"],
        prefix="Ticker",
        dtype=int,
    )

    test_tickers = pd.get_dummies(
        test["Ticker"],
        prefix="Ticker",
        dtype=int,
    )

    # Keep exactly the same ticker columns in both datasets.
    test_tickers = test_tickers.reindex(
        columns=train_tickers.columns,
        fill_value=0,
    )

    X_train = pd.concat(
        [X_train.reset_index(drop=True),
         train_tickers.reset_index(drop=True)],
        axis=1,
    )

    X_test = pd.concat(
        [X_test.reset_index(drop=True),
         test_tickers.reset_index(drop=True)],
        axis=1,
    )

    y_train = train[TARGET_COLUMN]
    y_test = test[TARGET_COLUMN]

    print("Features used:", len(X_train.columns))

    # Train XGBoost.
    model = XGBRegressor(
        n_estimators=300,
        max_depth=3,
        learning_rate=0.03,
        subsample=0.8,
        colsample_bytree=0.8,
        objective="reg:squarederror",
        eval_metric="mae",
        random_state=42,
        n_jobs=-1,
    )

    model.fit(X_train, y_train)

    # Predict five-day returns.
    predictions = model.predict(X_test)

    # Compare model with a simple zero-return baseline.
    model_mae, model_rmse, model_r2 = calculate_metrics(
        y_test, predictions
    )

    baseline_predictions = np.zeros(len(y_test))

    baseline_mae, baseline_rmse, baseline_r2 = calculate_metrics(
        y_test, baseline_predictions
    )

    print("\nOVERALL MODEL PERFORMANCE")
    print("--------------------------")

    print(f"Model MAE:       {model_mae:.4f}%")
    print(f"Baseline MAE:    {baseline_mae:.4f}%")
    print(f"Model RMSE:      {model_rmse:.4f}%")
    print(f"Baseline RMSE:   {baseline_rmse:.4f}%")
    print(f"Model R2:        {model_r2:.4f}")

    direction_accuracy = np.mean(
        np.sign(y_test) == np.sign(predictions)
    ) * 100

    print(f"Direction accuracy: {direction_accuracy:.2f}%")

    # Evaluate each stock separately.
    results = test[["Date", "Ticker", TARGET_COLUMN]].copy()
    results["Predicted_Return_5D"] = predictions

    print("\nPERFORMANCE BY STOCK")
    print("--------------------")

    for ticker in sorted(results["Ticker"].unique()):
        stock = results[results["Ticker"] == ticker]

        actual = stock[TARGET_COLUMN]
        predicted = stock["Predicted_Return_5D"]

        stock_mae = mean_absolute_error(actual, predicted)
        stock_baseline_mae = mean_absolute_error(
            actual, np.zeros(len(actual))
        )

        stock_rmse = np.sqrt(mean_squared_error(actual, predicted))

        stock_direction = np.mean(
            np.sign(actual) == np.sign(predicted)
        ) * 100

        print(f"\n{ticker}")
        print(f"  Model MAE:       {stock_mae:.4f}%")
        print(f"  Baseline MAE:    {stock_baseline_mae:.4f}%")
        print(f"  Model RMSE:      {stock_rmse:.4f}%")
        print(f"  Direction:       {stock_direction:.2f}%")

    # Save predictions for later analysis.
    results.to_csv(PREDICTIONS_FILE, index=False)

    # Save model and the exact feature layout needed later.
    joblib.dump(
        {
            "model": model,
            "feature_columns": FEATURE_COLUMNS,
            "ticker_columns": list(train_tickers.columns),
            "model_version": "v3_adjusted_relative_features",
        },
        MODEL_FILE,
    )

    print("\nMODEL SAVED")
    print("-----------")
    print(MODEL_FILE)

    print("\nPredictions saved:")
    print(PREDICTIONS_FILE)

    # Display the most influential features.
    importance = pd.DataFrame({
        "Feature": X_train.columns,
        "Importance": model.feature_importances_,
    })

    importance = importance.sort_values(
        "Importance",
        ascending=False,
    )

    print("\nTOP 10 FEATURES")
    print("---------------")
    print(importance.head(10).to_string(index=False))


if __name__ == "__main__":
    main()
