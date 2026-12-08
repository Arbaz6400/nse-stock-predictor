from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "processed_adjusted"

HORIZON = 5
TRAIN_RATIO = 0.80


def main():

    input_file = DATA_DIR / "training_dataset_adjusted.csv"

    df = pd.read_csv(input_file)
    df["Date"] = pd.to_datetime(df["Date"])

    # Use unique dates across all stocks.
    dates = sorted(df["Date"].unique())

    split_index = int(len(dates) * TRAIN_RATIO)

    test_start = dates[split_index]

    # Leave five trading sessions between training and testing.
    train_end = dates[split_index - HORIZON]

    train = df[df["Date"] < train_end].copy()
    test = df[df["Date"] >= test_start].copy()

    train_file = DATA_DIR / "train_adjusted.csv"
    test_file = DATA_DIR / "test_adjusted.csv"

    train.to_csv(train_file, index=False)
    test.to_csv(test_file, index=False)

    print("\nAdjusted dataset split completed!")
    print("\nTraining records:", len(train))
    print("Testing records:", len(test))

    print("\nTraining date range:")
    print(train["Date"].min(), "to", train["Date"].max())

    print("\nTesting date range:")
    print(test["Date"].min(), "to", test["Date"].max())

    print("\nRecords per stock - Training:")
    print(train.groupby("Ticker").size())

    print("\nRecords per stock - Testing:")
    print(test.groupby("Ticker").size())

    print("\nEmbargo:")
    print("Training ends:", train["Date"].max())
    print("Testing starts:", test["Date"].min())


if __name__ == "__main__":
    main()