
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

PROJECT_ROOT = Path(__file__).resolve().parents[2]
FILE = PROJECT_ROOT / "reports" / "model_v3_predictions.csv"


def evaluate(data):
    actual = data["Target_Return_5D"]
    predicted = data["Predicted_Return_5D"]

    model_mae = mean_absolute_error(actual, predicted)
    baseline_mae = mean_absolute_error(actual, np.zeros(len(actual)))

    model_rmse = np.sqrt(mean_squared_error(actual, predicted))
    baseline_rmse = np.sqrt(mean_squared_error(actual, np.zeros(len(actual))))

    direction = (
        np.mean(np.sign(actual) == np.sign(predicted)) * 100
    )

    return model_mae, baseline_mae, model_rmse, baseline_rmse, direction


def main():
    df = pd.read_csv(FILE)
    df["Date"] = pd.to_datetime(df["Date"])

    df = df.sort_values(["Ticker", "Date"]).copy()

    # Number each stock's trading sessions independently.
    df["Session_Number"] = df.groupby("Ticker").cumcount()

    print("\nNON-OVERLAPPING FIVE-DAY EVALUATION")
    print("----------------------------------")

    for offset in range(5):
        sample = df[df["Session_Number"] % 5 == offset]

        metrics = evaluate(sample)

        print(f"\nOFFSET {offset}")
        print("Records:", len(sample))
        print(f"Model MAE:       {metrics[0]:.4f}%")
        print(f"Baseline MAE:    {metrics[1]:.4f}%")
        print(f"Model RMSE:      {metrics[2]:.4f}%")
        print(f"Baseline RMSE:   {metrics[3]:.4f}%")
        print(f"Direction:       {metrics[4]:.2f}%")

    print("\nPER-STOCK NON-OVERLAPPING RESULTS")
    print("--------------------------------")

    # Show results for each stock and each offset.
    for ticker in sorted(df["Ticker"].unique()):
        stock = df[df["Ticker"] == ticker]

        print(f"\n{ticker}")

        for offset in range(5):
            sample = stock[
                stock["Session_Number"] % 5 == offset
            ]

            metrics = evaluate(sample)

            print(
                f"Offset {offset}: "
                f"Rows={len(sample)}, "
                f"MAE={metrics[0]:.3f}%, "
                f"Baseline={metrics[1]:.3f}%, "
                f"Direction={metrics[4]:.1f}%"
            )


if __name__ == "__main__":
    main()
