
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]

PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"
OUTPUT_DIR = PROJECT_ROOT / "data" / "processed"

HORIZON = 5

# Features available at prediction time
FEATURE_COLUMNS = [
    "Open",
    "High",
    "Low",
    "Close",
    "Volume",
    "SMA_20",
    "SMA_50",
    "SMA_200",
    "Daily_Return",
    "RSI_14",
    "MACD",
    "MACD_Signal",
    "MACD_Histogram",
    "Volatility_20",
]


def create_stock_dataset(file_path):

    ticker = file_path.stem

    print(f"\nPreparing {ticker}...")

    df = pd.read_csv(file_path)

    df["Date"] = pd.to_datetime(df["Date"])

    df = df.sort_values("Date").copy()

    # Future closing price after five trading sessions
    df["Future_Close_5D"] = df["Close"].shift(-HORIZON)

    # Percentage return over the next five sessions
    df["Target_Return_5D"] = (
        (df["Future_Close_5D"] / df["Close"]) - 1
    ) * 100

    # Retain only features, tracking information and target
    df["Ticker"] = ticker

    columns = [
        "Date",
        "Ticker",
        *FEATURE_COLUMNS,
        "Target_Return_5D",
    ]

    dataset = df[columns].copy()

    # Remove rows with missing features or unavailable targets
    dataset = dataset.dropna()

    print("Usable records:", len(dataset))

    return dataset


def main():

    csv_files = sorted(PROCESSED_DIR.glob("*.csv"))

    # Avoid reading a previously generated combined dataset
    csv_files = [
        file for file in csv_files
        if file.name != "training_dataset.csv"
    ]

    if not csv_files:
        print("No processed stock files found.")
        return

    datasets = []

    for file_path in csv_files:

        stock_data = create_stock_dataset(file_path)

        if not stock_data.empty:
            datasets.append(stock_data)

    if not datasets:
        print("No usable training records found.")
        return

    # Combine all stocks
    combined = pd.concat(datasets, ignore_index=True)

    combined = combined.sort_values(
        ["Ticker", "Date"]
    ).reset_index(drop=True)

    output_file = OUTPUT_DIR / "training_dataset.csv"

    combined.to_csv(output_file, index=False)

    print("\nTraining dataset created successfully!")
    print("Output:", output_file)
    print("Total records:", len(combined))
    print("Stocks:", combined["Ticker"].nunique())

    print("\nRecords per stock:")
    print(combined.groupby("Ticker").size())

    print("\nTarget return summary:")
    print(combined["Target_Return_5D"].describe())


if __name__ == "__main__":
    main()
