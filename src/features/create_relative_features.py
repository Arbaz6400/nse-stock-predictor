
from pathlib import Path

import numpy as np
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data" / "processed"

SOURCE_FILE = DATA_DIR / "training_dataset.csv"
TRAIN_FILE = DATA_DIR / "train.csv"
TEST_FILE = DATA_DIR / "test.csv"

OUTPUT_TRAIN = DATA_DIR / "train_v2.csv"
OUTPUT_TEST = DATA_DIR / "test_v2.csv"


def create_features(df):

    df = df.copy()

    # Process each stock in chronological order
    df = df.sort_values(["Ticker", "Date"]).reset_index(drop=True)

    grouped = df.groupby("Ticker", sort=False)

    # Price relative to moving averages
    df["Close_vs_SMA20"] = df["Close"] / df["SMA_20"] - 1
    df["Close_vs_SMA50"] = df["Close"] / df["SMA_50"] - 1
    df["Close_vs_SMA200"] = df["Close"] / df["SMA_200"] - 1

    # Moving average relationships
    df["SMA20_vs_SMA50"] = df["SMA_20"] / df["SMA_50"] - 1
    df["SMA50_vs_SMA200"] = df["SMA_50"] / df["SMA_200"] - 1

    # MACD relative to stock price
    df["MACD_pct"] = df["MACD"] / df["Close"]
    df["MACD_Signal_pct"] = df["MACD_Signal"] / df["Close"]
    df["MACD_Histogram_pct"] = df["MACD_Histogram"] / df["Close"]

    # Previous price momentum (no future information)
    df["Momentum_5D"] = grouped["Close"].transform(
        lambda x: x / x.shift(5) - 1
    )

    df["Momentum_10D"] = grouped["Close"].transform(
        lambda x: x / x.shift(10) - 1
    )

    # Daily price range
    df["Open_Close_Return"] = df["Close"] / df["Open"] - 1
    df["High_Low_Range"] = (
        df["High"] - df["Low"]
    ) / df["Close"]

    # Volume compared with previous 20-session average
    average_volume = grouped["Volume"].transform(
        lambda x: x.rolling(20, min_periods=20).mean()
    )

    df["Volume_Ratio_20"] = df["Volume"] / average_volume

    # Replace invalid numerical values
    df = df.replace([np.inf, -np.inf], np.nan)

    return df


def main():

    print("Loading complete historical dataset...")

    dataset = pd.read_csv(SOURCE_FILE)
    dataset["Date"] = pd.to_datetime(dataset["Date"])

    train = pd.read_csv(TRAIN_FILE)
    test = pd.read_csv(TEST_FILE)

    train["Date"] = pd.to_datetime(train["Date"])
    test["Date"] = pd.to_datetime(test["Date"])

    print("Creating relative features...")

    enhanced = create_features(dataset)

    new_features = [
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

    # Keep only the new features for merging
    feature_data = enhanced[
        ["Date", "Ticker"] + new_features
    ]

    # Preserve the original chronological train/test split
    train = train.merge(
        feature_data,
        on=["Date", "Ticker"],
        how="left",
        validate="one_to_one",
    )

    test = test.merge(
        feature_data,
        on=["Date", "Ticker"],
        how="left",
        validate="one_to_one",
    )

    train.to_csv(OUTPUT_TRAIN, index=False)
    test.to_csv(OUTPUT_TEST, index=False)

    print("\nFEATURE ENGINEERING COMPLETE")
    print("----------------------------")

    print("New features:", len(new_features))
    print("Training records:", len(train))
    print("Testing records:", len(test))

    print("\nNew feature missing values:")
    print(enhanced[new_features].isna().sum())

    print("\nSaved:")
    print(OUTPUT_TRAIN)
    print(OUTPUT_TEST)


if __name__ == "__main__":
    main()
