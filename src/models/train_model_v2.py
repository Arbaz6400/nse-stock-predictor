
from pathlib import Path

import joblib
import pandas as pd

from xgboost import XGBRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "processed"
ARTIFACT_DIR = PROJECT_ROOT / "artifacts"

ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)

TRAIN_FILE = DATA_DIR / "train_v2.csv"
TEST_FILE = DATA_DIR / "test_v2.csv"

TARGET = "Target_Return_5D"

# Use comparable features rather than absolute price levels
FEATURES = [
    "Daily_Return",
    "RSI_14",
    "Volatility_20",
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


def main():

    print("Loading relative-feature datasets...")

    train = pd.read_csv(TRAIN_FILE)
    test = pd.read_csv(TEST_FILE)

    train = train.dropna(subset=FEATURES + [TARGET]).copy()
    test = test.dropna(subset=FEATURES + [TARGET]).copy()

    print("\nDATASET INFORMATION")
    print("-------------------")
    print("Training records:", len(train))
    print("Testing records:", len(test))
    print("Features:", len(FEATURES) + 5)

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

    X_test = X_test.reindex(
        columns=X_train.columns,
        fill_value=0,
    )

    y_train = train[TARGET]
    y_test = test[TARGET]

    print("\nTraining second XGBoost model...")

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

    predictions = model.predict(X_test)

    test["Predicted_Return"] = predictions

    mae = mean_absolute_error(y_test, predictions)

    rmse = mean_squared_error(
        y_test, predictions
    ) ** 0.5

    r2 = r2_score(y_test, predictions)

    baseline_mae = mean_absolute_error(
        y_test,
        [0.0] * len(y_test),
    )

    baseline_rmse = mean_squared_error(
        y_test,
        [0.0] * len(y_test),
    ) ** 0.5

    print("\nMODEL V2 PERFORMANCE")
    print("--------------------")
    print(f"MAE:           {mae:.4f}%")
    print(f"RMSE:          {rmse:.4f}%")
    print(f"R2:            {r2:.4f}")

    print("\nZERO-RETURN BASELINE")
    print("--------------------")
    print(f"MAE:           {baseline_mae:.4f}%")
    print(f"RMSE:          {baseline_rmse:.4f}%")

    print("\nPERFORMANCE BY STOCK")
    print("--------------------")

    for ticker, group in test.groupby("Ticker"):

        actual = group[TARGET]
        predicted = group["Predicted_Return"]

        stock_mae = mean_absolute_error(
            actual, predicted
        )

        stock_baseline = mean_absolute_error(
            actual,
            [0.0] * len(actual),
        )

        direction = (
            (actual > 0) == (predicted > 0)
        ).mean() * 100

        print(f"\n{ticker}")
        print(f"Records:              {len(group)}")
        print(f"Model MAE:            {stock_mae:.4f}%")
        print(f"Baseline MAE:         {stock_baseline:.4f}%")
        print(f"Directional accuracy: {direction:.2f}%")

    artifact = {
        "model": model,
        "feature_columns": list(X_train.columns),
        "features": FEATURES,
        "target": TARGET,
        "horizon": 5,
    }

    model_path = ARTIFACT_DIR / "xgb_stock_return_model_v2.joblib"

    joblib.dump(artifact, model_path)

    print("\nModel saved:", model_path)

    print("\nTOP 10 FEATURES")
    print("---------------")

    importance = pd.Series(
        model.feature_importances_,
        index=X_train.columns,
    ).sort_values(ascending=False)

    print(importance.head(10))


if __name__ == "__main__":
    main()
