
from pathlib import Path

import yfinance as yf
import pandas as pd

# Find the project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[2]

# Stocks we want to download
TICKERS = [
    "RELIANCE.NS",
    "TCS.NS",
    "INFY.NS",
    "HDFCBANK.NS",
    "ITC.NS",
]

PERIOD = "5y"
INTERVAL = "1d"

# Folder to store downloaded data
RAW_DATA_DIR = PROJECT_ROOT / "data" / "raw"
RAW_DATA_DIR.mkdir(parents=True, exist_ok=True)


def download_stock_data(ticker):

    print(f"\nDownloading {ticker}...")

    try:
        data = yf.download(
            ticker,
            period=PERIOD,
            interval=INTERVAL,
            auto_adjust=False,
            progress=False,
            timeout=30,
            multi_level_index=False,
        )

        if data.empty:
            print(f"No data received for {ticker}")
            return

        # Handle multi-level columns if returned
        if isinstance(data.columns, pd.MultiIndex):
            data.columns = data.columns.get_level_values(0)

        # Convert index into a Date column
        data = data.reset_index()

        # Sort by date and remove duplicates
        data = data.sort_values("Date")
        data = data.drop_duplicates(subset=["Date"])

        # Remove rows with missing essential values
        required = ["Open", "High", "Low", "Close", "Volume"]
        data = data.dropna(subset=required)

        # Save each stock separately
        output_file = RAW_DATA_DIR / f"{ticker}.csv"
        data.to_csv(output_file, index=False)

        print(f"Successfully saved: {output_file}")
        print(f"Records downloaded: {len(data)}")

    except Exception as error:
        print(f"Failed to download {ticker}: {error}")


def main():

    for ticker in TICKERS:
        download_stock_data(ticker)

    print("\nStock data download process completed.")


if __name__ == "__main__":
    main()
