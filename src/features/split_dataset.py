
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT / "data" / "processed" / "training_dataset.csv"
)

OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

HORIZON = 5
TRAIN_RATIO = 0.80


def main():

    df = pd.read_csv(INPUT_FILE)

    df["Date"] = pd.to_datetime(df["Date"])

    # Split using unique dates shared across all stocks
    dates = sorted(df["Date"].unique())

    split_index = int(len(dates) * TRAIN_RATIO)

    test_start_date = dates[split_index]

    # Keep training labels from extending into the test period
    train_end_date = dates[split_index - HORIZON]

    train_df = df[df["Date"] < train_end_date].copy()
    test_df = df[df["Date"] >= test_start_date].copy()

    train_file = OUTPUT_DIR / "train.csv"
    test_file = OUTPUT_DIR / "test.csv"

    train_df.to_csv(train_file, index=False)
    test_df.to_csv(test_file, index=False)

    print("Dataset split completed!")

    print("\nTraining data:")
    print("Records:", len(train_df))
    print("Date range:", train_df["Date"].min(), "to",
          train_df["Date"].max())

    print("\nTesting data:")
    print("Records:", len(test_df))
    print("Date range:", test_df["Date"].min(), "to",
          test_df["Date"].max())

    print("\nTraining records by stock:")
    print(train_df.groupby("Ticker").size())

    print("\nTesting records by stock:")
    print(test_df.groupby("Ticker").size())

    print("\nSaved files:")
    print(train_file)
    print(test_file)


if __name__ == "__main__":
    main()
