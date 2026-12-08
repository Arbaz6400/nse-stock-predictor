
from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]
RAW_DIR = PROJECT_ROOT / "data" / "clean_v4"

HORIZON = 5


def main():

    results = []

    for file in sorted(RAW_DIR.glob("*.NS.csv")):

        ticker = file.stem
        df = pd.read_csv(file)

        if "Adj Close" not in df.columns:
            print(f"Skipping {ticker}: Adj Close missing")
            continue

        df["Date"] = pd.to_datetime(df["Date"])
        df = df.sort_values("Date").reset_index(drop=True)

        # Five-session future prices
        df["Future_Close"] = df["Close"].shift(-HORIZON)
        df["Future_Adj_Close"] = df["Adj Close"].shift(-HORIZON)

        # Compare unadjusted and adjusted returns
        df["Unadjusted_Return"] = (
            df["Future_Close"] / df["Close"] - 1
        ) * 100

        df["Adjusted_Return"] = (
            df["Future_Adj_Close"] / df["Adj Close"] - 1
        ) * 100

        df["Return_Difference"] = (
            df["Adjusted_Return"] - df["Unadjusted_Return"]
        )

        valid = df.dropna(
            subset=["Unadjusted_Return", "Adjusted_Return"]
        ).copy()

        valid["Ticker"] = ticker
        results.append(valid)

    if not results:
        print("No valid stock data found.")
        return

    combined = pd.concat(results, ignore_index=True)

    print("\nPRICE ADJUSTMENT AUDIT")
    print("======================")

    print("\nOverall statistics:")
    print(
        combined["Return_Difference"]
        .abs()
        .describe()
        .round(4)
    )

    print(
        "\nRows with adjustment difference above 0.5 percentage points:",
        (combined["Return_Difference"].abs() > 0.5).sum(),
    )

    print("\nLARGEST ADJUSTMENT DIFFERENCES")
    print("=============================")

    columns = [
        "Date",
        "Ticker",
        "Unadjusted_Return",
        "Adjusted_Return",
        "Return_Difference",
    ]

    print(
        combined.assign(
            Abs_Difference=combined["Return_Difference"].abs()
        )
        .sort_values("Abs_Difference", ascending=False)
        [columns]
        .head(15)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main()
