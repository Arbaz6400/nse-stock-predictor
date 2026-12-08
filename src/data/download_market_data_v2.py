from pathlib import Path
import yfinance as yf
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

OUTPUT_DIR = PROJECT_ROOT / "data" / "raw_v2"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

TICKERS = [
    "HDFCBANK.NS",
    "INFY.NS",
    "ITC.NS",
    "RELIANCE.NS",
    "TCS.NS",
]

for ticker in TICKERS:
    print(f"\nDownloading {ticker}...")

    stock = yf.Ticker(ticker)

    data = stock.history(
        period="5y",
        interval="1d",
        auto_adjust=False,
        actions=True,
        repair=True
    )

    if data.empty:
        print(f"WARNING: No data returned for {ticker}")
        continue

    data = data.reset_index()

    if "Date" not in data.columns:
        if "Datetime" in data.columns:
            data = data.rename(columns={"Datetime": "Date"})

    data["Date"] = pd.to_datetime(data["Date"]).dt.tz_localize(None)

    output_file = OUTPUT_DIR / f"{ticker}.csv"
    data.to_csv(output_file, index=False)

    print("Saved:", output_file)
    print("Rows:", len(data))
    print("Columns:", data.columns.tolist())

    dividends = data["Dividends"].fillna(0).ne(0).sum()
    splits = data["Stock Splits"].fillna(0).ne(0).sum()

    print("Dividend events:", dividends)
    print("Stock split events:", splits)