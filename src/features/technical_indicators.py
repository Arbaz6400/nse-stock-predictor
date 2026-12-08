
from pathlib import Path

import pandas as pd


# Find project directories
PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "raw"
PROCESSED_DIR = PROJECT_ROOT / "data" / "processed"

PROCESSED_DIR.mkdir(parents=True, exist_ok=True)


def calculate_indicators(data):

    # Ensure dates are in chronological order
    data["Date"] = pd.to_datetime(data["Date"])
    data = data.sort_values("Date").copy()

    close = data["Close"]

    # 1. Simple Moving Averages
    data["SMA_20"] = close.rolling(window=20).mean()
    data["SMA_50"] = close.rolling(window=50).mean()
    data["SMA_200"] = close.rolling(window=200).mean()

    # 2. Daily percentage returns
    data["Daily_Return"] = close.pct_change()

    # 3. RSI (14-day)
    price_change = close.diff()

    gains = price_change.clip(lower=0)
    losses = -price_change.clip(upper=0)

    average_gain = gains.ewm(
        alpha=1 / 14,
        min_periods=14,
        adjust=False
    ).mean()

    average_loss = losses.ewm(
        alpha=1 / 14,
        min_periods=14,
        adjust=False
    ).mean()

    relative_strength = average_gain / average_loss

    data["RSI_14"] = 100 - (
        100 / (1 + relative_strength)
    )

    # Handle periods with no price losses
    data.loc[average_loss == 0, "RSI_14"] = 100

    # 4. MACD
    ema_12 = close.ewm(
        span=12,
        adjust=False
    ).mean()

    ema_26 = close.ewm(
        span=26,
        adjust=False
    ).mean()

    data["MACD"] = ema_12 - ema_26

    data["MACD_Signal"] = data["MACD"].ewm(
        span=9,
        adjust=False
    ).mean()

    data["MACD_Histogram"] = (
        data["MACD"] - data["MACD_Signal"]
    )

    # 5. Annualized 20-day volatility
    data["Volatility_20"] = (
        data["Daily_Return"]
        .rolling(window=20)
        .std()
        * (252 ** 0.5)
    )

    return data


def main():

    csv_files = list(RAW_DIR.glob("*.csv"))

    if not csv_files:
        print("No stock CSV files found.")
        return

    for file_path in csv_files:

        print(f"\nProcessing {file_path.name}...")

        data = pd.read_csv(file_path)

        result = calculate_indicators(data)

        output_file = PROCESSED_DIR / file_path.name

        result.to_csv(output_file, index=False)

        print(f"Saved: {output_file}")
        print(f"Rows: {len(result)}")

        print("\nLatest indicators:")
        print(
            result[
                [
                    "Date",
                    "Close",
                    "SMA_20",
                    "SMA_50",
                    "RSI_14",
                    "MACD",
                    "Volatility_20",
                ]
            ].tail(1).to_string(index=False)
        )


if __name__ == "__main__":
    main()
