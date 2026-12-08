
from pathlib import Path

import joblib
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_FILE = PROJECT_ROOT / "data" / "processed" / "test.csv"
MODEL_FILE = PROJECT_ROOT / "artifacts" / "xgb_stock_return_model.joblib"

FEATURES = [
    "Open", "High", "Low", "Close", "Volume",
    "SMA_20", "SMA_50", "SMA_200",
    "Daily_Return", "RSI_14",
    "MACD", "MACD_Signal", "MACD_Histogram",
    "Volatility_20",
]

TARGET = "Target_Return_5D"


def main():
    test = pd.read_csv(DATA_FILE)
    artifact = joblib.load(MODEL_FILE)

    model = artifact["model"]
    feature_columns = artifact["feature_columns"]

    X_test = pd.get_dummies(
        test[FEATURES + ["Ticker"]],
        columns=["Ticker"],
        dtype=int,
    )

    X_test = X_test.reindex(
        columns=feature_columns,
        fill_value=0,
    )

    test["Predicted_Return"] = model.predict(X_test)

    print("\nMODEL DIAGNOSTICS BY STOCK")
    print("==========================")

    for ticker, group in test.groupby("Ticker"):

        actual = group[TARGET]
        predicted = group["Predicted_Return"]

        mae = mean_absolute_error(actual, predicted)

        rmse = mean_squared_error(
            actual, predicted
        ) ** 0.5

        baseline_mae = mean_absolute_error(
            actual,
            [0.0] * len(actual),
        )

        directional_accuracy = (
            (actual > 0) == (predicted > 0)
        ).mean() * 100

        correlation = actual.corr(predicted)

        print(f"\n{ticker}")
        print("-" * 35)

        print(f"Records:               {len(group)}")
        print(f"Model MAE:             {mae:.4f}%")
        print(f"Baseline MAE:          {baseline_mae:.4f}%")
        print(f"Model RMSE:            {rmse:.4f}%")

        print(f"Actual average:        {actual.mean():.4f}%")
        print(f"Predicted average:     {predicted.mean():.4f}%")

        print(f"Actual std deviation:  {actual.std():.4f}")
        print(f"Predicted std dev:     {predicted.std():.4f}")

        print(f"Directional accuracy: {directional_accuracy:.2f}%")
        print(f"Correlation:           {correlation:.4f}")

    print("\nSAMPLE PREDICTIONS")
    print("==================")

    print(
        test[
            [
                "Date",
                "Ticker",
                TARGET,
                "Predicted_Return",
            ]
        ].tail(15).to_string(index=False)
    )


if __name__ == "__main__":
    main()
