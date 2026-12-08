from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw_v2")

TOLERANCE = 0.00001

for path in sorted(RAW_DIR.glob("*.NS.csv")):

    df = pd.read_csv(path)

    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").copy()

    df["Adjustment_Factor"] = (
        df["Adj Close"] / df["Close"]
    )

    df["Factor_Change"] = (
        df["Adjustment_Factor"].diff()
    )

    meaningful = df[
        df["Factor_Change"].abs() > TOLERANCE
    ]

    print("\n" + "=" * 65)
    print(path.name)
    print("=" * 65)

    print("Total records:", len(df))
    print("Unique factors:", df["Adjustment_Factor"].nunique())
    print("Meaningful factor changes:", len(meaningful))

    print("\nMeaningful changes:")

    if meaningful.empty:
        print("None")
    else:
        print(
            meaningful[
                [
                    "Date",
                    "Adjustment_Factor",
                    "Factor_Change",
                    "Dividends",
                    "Stock Splits",
                ]
            ].to_string(index=False)
        )