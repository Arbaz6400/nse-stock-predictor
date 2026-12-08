
import pandas as pd

stocks = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]

for stock in stocks:
    file = f"data/raw_v2/{stock}.NS.csv"
    df = pd.read_csv(file)

    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")

    row = df[df["Date"] == "2025-03-18"]

    print(f"\n{stock}")

    if row.empty:
        print("RECORD NOT FOUND")
        continue

    print(row[
        ["Date", "Open", "High", "Low", "Close", "Volume"]
    ].to_string(index=False))
