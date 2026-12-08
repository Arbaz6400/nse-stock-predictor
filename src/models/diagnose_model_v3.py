
from pathlib import Path
import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
REPORT_DIR = PROJECT_ROOT / "reports"

FILE = REPORT_DIR / "model_v3_predictions.csv"


def main():
    df = pd.read_csv(FILE)
    df["Date"] = pd.to_datetime(df["Date"])

    actual = df["Target_Return_5D"]
    predicted = df["Predicted_Return_5D"]

    print("\nPREDICTION DISTRIBUTION")
    print("----------------------")

    print("\nActual returns:")
    print(actual.describe().round(3))

    print("\nPredicted returns:")
    print(predicted.describe().round(3))

    print("\nBIAS AND CORRELATION")
    print("-------------------")

    print(f"Actual average:    {actual.mean():.4f}%")
    print(f"Predicted average: {predicted.mean():.4f}%")
    print(f"Actual std:        {actual.std():.4f}%")
    print(f"Predicted std:     {predicted.std():.4f}%")
    print(f"Correlation:       {actual.corr(predicted):.4f}")

    print("\nPREDICTION DIRECTION")
    print("-------------------")

    direction = np.mean(
        np.sign(actual) == np.sign(predicted)
    ) * 100

    print(f"Direction accuracy: {direction:.2f}%")

    print("\nPERFORMANCE BY MONTH")
    print("--------------------")

    df["Month"] = df["Date"].dt.to_period("M")

    monthly = df.groupby("Month").apply(
        lambda group: pd.Series({
            "Model_MAE": np.mean(
                np.abs(
                    group["Target_Return_5D"]
                    - group["Predicted_Return_5D"]
                )
            ),
            "Baseline_MAE": np.mean(
                np.abs(group["Target_Return_5D"])
            ),
            "Direction_Accuracy": np.mean(
                np.sign(group["Target_Return_5D"])
                == np.sign(group["Predicted_Return_5D"])
            ) * 100,
            "Records": len(group),
        }),
        include_groups=False,
    )

    print(monthly.round(3).to_string())

    print("\nSAVED MODEL PREDICTIONS:")
    print(FILE)


if __name__ == "__main__":
    main()
