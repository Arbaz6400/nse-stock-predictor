from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data" / "processed_adjusted"


FEATURE_COLUMNS = [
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


def add_relative_features(df):

    df = df.sort_values(
        ["Ticker", "Date"]
    ).copy()

    # Price compared with moving averages
    df["Close_vs_SMA20"] = df["Close"] / df["SMA_20"] - 1
    df["Close_vs_SMA50"] = df["Close"] / df["SMA_50"] - 1
    df["Close_vs_SMA200"] = df["Close"] / df["SMA_200"] - 1

    df["SMA20_vs_SMA50"] = df["SMA_20"] / df["SMA_50"] - 1
    df["SMA50_vs_SMA200"] = df["SMA_50"] / df["SMA_200"] - 1

    # MACD relative to price
    df["MACD_pct"] = df["MACD"] / df["Close"]
    df["MACD_Signal_pct"] = df["MACD_Signal"] / df["Close"]
    df["MACD_Histogram_pct"] = df["MACD_Histogram"] / df["Close"]

    # Momentum
    df["Momentum_5D"] = (
        df.groupby("Ticker")["Close"].pct_change(5)
    )

    df["Momentum_10D"] = (
        df.groupby("Ticker")["Close"].pct_change(10)
    )

    # Daily candle features
    df["Open_Close_Return"] = df["Close"] / df["Open"] - 1
    df["High_Low_Range"] = (
        (df["High"] - df["Low"]) / df["Close"]
    )

    # Relative volume
    volume_average = (
        df.groupby("Ticker")["Volume"]
        .transform(lambda x: x.rolling(20).mean())
    )

    df["Volume_Ratio_20"] = df["Volume"] / volume_average

    return df


def main():

    # Load original train and test datasets
    train = pd.read_csv(DATA_DIR / "train_adjusted.csv")
    test = pd.read_csv(DATA_DIR / "test_adjusted.csv")

    train["Date"] = pd.to_datetime(train["Date"])
    test["Date"] = pd.to_datetime(test["Date"])

    # Load complete adjusted price history
    stock_files = sorted(DATA_DIR.glob("*.NS.csv"))

    history_frames = []

    for file in stock_files:

        stock_data = pd.read_csv(file)

        # Example: ITC.NS.csv becomes ITC.NS
        ticker = file.name.replace(".csv", "")

        stock_data["Ticker"] = ticker

        history_frames.append(stock_data)

    if not history_frames:
        raise FileNotFoundError(
            "No adjusted stock CSV files found."
        )

    history = pd.concat(
        history_frames,
        ignore_index=True
    )

    history["Date"] = pd.to_datetime(history["Date"])

    # Calculate features using complete historical data
    history = add_relative_features(history)

    feature_data = history[
        ["Date", "Ticker", *FEATURE_COLUMNS]
    ]

    # Join features to original train/test datasets
    train_features = train.merge(
        feature_data,
        on=["Date", "Ticker"],
        how="left",
        validate="one_to_one"
    )

    test_features = test.merge(
        feature_data,
        on=["Date", "Ticker"],
        how="left",
        validate="one_to_one"
    )

    # Save separate V3 datasets
    train_output = DATA_DIR / "train_adjusted_v3.csv"
    test_output = DATA_DIR / "test_adjusted_v3.csv"

    train_features.to_csv(train_output, index=False)
    test_features.to_csv(test_output, index=False)

    print("\nAdjusted relative features created!")

    print("\nTraining records:", len(train_features))
    print("Testing records:", len(test_features))

    print("\nMissing training features:")
    print(train_features[FEATURE_COLUMNS].isna().sum())

    print("\nMissing testing features:")
    print(test_features[FEATURE_COLUMNS].isna().sum())

    print("\nSaved:")
    print(train_output)
    print(test_output)


if __name__ == "__main__":
    main()
