from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/clean_v4")
OUTPUT = Path("reports/daily_price_jumps.csv")

rows = []

for path in sorted(DATA_DIR.glob("*.NS.csv")):
    ticker = path.stem.replace(".NS", "")

    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    df["Raw_Return_Pct"] = df["Close"].pct_change() * 100
    df["Adjusted_Return_Pct"] = df["Adj Close"].pct_change() * 100

    df["Volume_20D_Median"] = (
        df["Volume"].shift(1).rolling(20).median()
    )

    df["Volume_Ratio_20D"] = (
        df["Volume"] / df["Volume_20D_Median"]
    )

    jumps = df[df["Adjusted_Return_Pct"].abs() >= 5].copy()

    for _, row in jumps.iterrows():
        rows.append({
            "Ticker": ticker,
            "Date": row["Date"].date(),
            "Open": row["Open"],
            "High": row["High"],
            "Low": row["Low"],
            "Close": row["Close"],
            "Adj_Close": row["Adj Close"],
            "Raw_Return_Pct": row["Raw_Return_Pct"],
            "Adjusted_Return_Pct": row["Adjusted_Return_Pct"],
            "Volume": row["Volume"],
            "Volume_Ratio_20D": row["Volume_Ratio_20D"],
            "Dividend": row["Dividends"],
            "Stock_Split": row["Stock Splits"],
        })

result = pd.DataFrame(rows)

if not result.empty:
    result["Abs_Return"] = result["Adjusted_Return_Pct"].abs()
    result = result.sort_values("Abs_Return", ascending=False)
    result = result.drop(columns=["Abs_Return"])

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    result.to_csv(OUTPUT, index=False)

    print(f"Daily jumps found: {len(result)}")
    print("\nCounts by stock:")
    print(result.groupby("Ticker").size().to_string())

    print("\nLargest 20 daily moves:")
    print(result.head(20).round(3).to_string(index=False))

    print(f"\nFull report: {OUTPUT}")
else:
    print("No daily moves above threshold.")

print("\nSource data modified: NO")
print("Training data modified: NO")