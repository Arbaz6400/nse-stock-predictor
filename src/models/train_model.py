
from pathlib import Path

import joblib
import pandas as pd

from xgboost import XGBRegressor
from sklearn.metrics import (
    mean_absolute_error,
    mean_squared_error,
    r2_score,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "processed"
ARTIFACT_DIR = PROJECT_ROOT / "artifacts"

ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_FILE = DATA_DIR / "train.csv"
TEST_FILE = DATA_DIR / "test.csv"

TARGET = "Target_Return_5D"

FEATURES = [
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "SMA_20",
    "SMA_50",
    "SMA_200",
    "Daily_Return",
    "RSI_14",
    "MACD",
    "MACD_Signal",
    "MACD_Histogram",
    "Volatility_20",
]


def main():

    print("Loading training and testing data...")

    train = pd.read_csv(TRAIN_FILE)
    test = pd.read_csv(TEST_FILE)

    # Keep the stock identity as a categorical feature.
    # Convert it into numerical one-hot columns.
    X_train = pd.get_dummies(
        train[FEATURES + ["Ticker"]],
        columns=["Ticker"],
        dtype=int,
    )

    X_test = pd.get_dummies(
        test[FEATURES + ["Ticker"]],
        columns=["Ticker"],
        dtype=int,
    )

    # Ensure both datasets have identical feature columns
    X_test = X_test.reindex(
        columns=X_train.columns,
        fill_value=0,
    )

    y_train = train[TARGET]
    y_test = test[TARGET]

    print("\nTraining records:", len(X_train))
    print("Testing records:", len(X_test))
    print("Number of features:", len(X_train.columns))

    print("\nTraining XGBoost model...")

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

    print("Model training completed!")

    # Predict returns on unseen dates
    predictions = model.predict(X_test)

    # Evaluate model performance
    mae = mean_absolute_error(y_test, predictions)

    rmse = mean_squared_error(
        y_test,
        predictions
    ) ** 0.5

    r2 = r2_score(y_test, predictions)

    # Compare against a simple zero-return baseline
    baseline_predictions = [0.0] * len(y_test)

    baseline_mae = mean_absolute_error(
        y_test,
        baseline_predictions
    )

    baseline_rmse = mean_squared_error(
        y_test,
        baseline_predictions
    ) ** 0.5

    print("\nMODEL PERFORMANCE")
    print("-------------------------")
    print(f"MAE:  {mae:.4f}%")
    print(f"RMSE: {rmse:.4f}%")
    print(f"R2:   {r2:.4f}")

    print("\nZERO-RETURN BASELINE")
    print("-------------------------")
    print(f"MAE:  {baseline_mae:.4f}%")
    print(f"RMSE: {baseline_rmse:.4f}%")

    # Save model and feature information together
    model_artifact = {
        "model": model,
        "feature_columns": list(X_train.columns),
        "target": TARGET,
        "horizon": 5,
    }

    model_file = ARTIFACT_DIR / "xgb_stock_return_model.joblib"

    joblib.dump(model_artifact, model_file)

    print("\nModel saved successfully:")
    print(model_file)

    # Show the most important features
    importance = pd.Series(
        model.feature_importances_,
        index=X_train.columns,
    ).sort_values(ascending=False)

    print("\nTOP 10 IMPORTANT FEATURES")
    print(importance.head(10))


if __name__ == "__main__":
    main()
