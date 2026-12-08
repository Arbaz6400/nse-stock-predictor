import pandas as pd

events = {
    "HDFCBANK": "2025-08-26",
    "RELIANCE": "2024-10-28",
}

for ticker, event_date in events.items():
    df = pd.read_csv(
        f"data/raw_v2/{ticker}.NS.csv.pre_repair"
    )

    df["Date"] = pd.to_datetime(df["Date"])
    df["Adjustment_Factor"] = df["Adj Close"] / df["Close"]

    event = pd.Timestamp(event_date)

    print("\n" + "=" * 65)
    print(ticker)
    print("=" * 65)

    result = df[
        (df["Date"] >= event - pd.Timedelta(days=15)) &
        (df["Date"] <= event + pd.Timedelta(days=15))
    ][[
        "Date",
        "Close",
        "Adj Close",
        "Adjustment_Factor",
        "Volume",
        "Stock Splits",
        "Dividends"
    ]]

    print(result.to_string(index=False))