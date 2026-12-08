
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed_adjusted"
REPORT_DIR = PROJECT_ROOT / "reports"

TRAIN_FILE = DATA_DIR / "train_adjusted_v3.csv"
TEST_FILE = DATA_DIR / "test_adjusted_v3.csv"
MODEL_FILE = REPORT_DIR / "model_v3_predictions.csv"

TARGET = "Target_Return_5D"


def calculate_metrics(actual, predicted):
    return {
        "MAE": mean_absolute_error(actual, predicted),
        "RMSE": np.sqrt(mean_squared_error(actual, predicted)),
        "Direction": (
            np.mean(np.sign(actual) == np.sign(predicted)) * 100
        ),
    }


def main():
    train = pd.read_csv(TRAIN_FILE)
    test = pd.read_csv(TEST_FILE)
    model = pd.read_csv(MODEL_FILE)

    # Use the same test predictions and ordering.
    test = test.merge(
        model[["Date", "Ticker", "Predicted_Return_5D"]],
        on=["Date", "Ticker"],
        how="inner",
        validate="one_to_one",
    )

    # Calculate historical medians using training data only.
    global_median = train[TARGET].median()

    ticker_medians = train.groupby("Ticker")[TARGET].median()

    test["Zero"] = 0.0
    test["Global_Median"] = global_median
    test["Ticker_Median"] = test["Ticker"].map(ticker_medians)

    # Momentum features are decimals; target is in percentage points.
    test["Momentum_5D_Baseline"] = test["Momentum_5D"] * 100
    test["Momentum_10D_Baseline"] = test["Momentum_10D"] * 100

    prediction_columns = {
        "XGBoost_V3": "Predicted_Return_5D",
        "Zero": "Zero",
        "Global_Median": "Global_Median",
        "Ticker_Median": "Ticker_Median",
        "Momentum_5D": "Momentum_5D_Baseline",
        "Momentum_10D": "Momentum_10D_Baseline",
    }

    print("\nBASELINE COMPARISON")
    print("-------------------")
    print("Test records:", len(test))
    print(f"Training global median: {global_median:.4f}%")

    results = []

    for name, column in prediction_columns.items():
        metrics = calculate_metrics(
            test[TARGET],
            test[column],
        )

        results.append({
            "Method": name,
            **metrics,
        })

    result_df = pd.DataFrame(results).sort_values("MAE")

    print("\nOVERALL RESULTS")
    print("---------------")
    print(result_df.round(4).to_string(index=False))

    print("\nPER-STOCK MAE")
    print("-------------")

    for ticker in sorted(test["Ticker"].unique()):
        stock = test[test["Ticker"] == ticker]

        print(f"\n{ticker}")

        for name, column in prediction_columns.items():
            mae = mean_absolute_error(
                stock[TARGET],
                stock[column],
            )
            print(f"{name:18s}: {mae:.4f}%")

    output = REPORT_DIR / "baseline_comparison_v3.csv"
    result_df.to_csv(output, index=False)

    print("\nSaved:", output)


if __name__ == "__main__":
    main()
