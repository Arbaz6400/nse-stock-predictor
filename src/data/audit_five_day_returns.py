
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw_v2")
HORIZON = 5
THRESHOLD = 0.1  # percentage points

for path in sorted(RAW_DIR.glob("*.NS.csv")):
    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    df["End_Date"] = df["Date"].shift(-HORIZON)

    df["Raw_Return_5D"] = (
        df["Close"].shift(-HORIZON) / df["Close"] - 1
    ) * 100

    df["Adjusted_Return_5D"] = (
        df["Adj Close"].shift(-HORIZON) / df["Adj Close"] - 1
    ) * 100

    df["Return_Difference"] = (
        df["Adjusted_Return_5D"] - df["Raw_Return_5D"]
    )

    # Ignore rows without a complete five-session target.
    valid = df.dropna(
        subset=["End_Date", "Return_Difference"]
    ).copy()

    dividend_dates = df.loc[
        df["Dividends"].fillna(0) != 0, "Date"
    ].sort_values().tolist()

    def has_dividend(row):
        return any(
            row["Date"] < event_date <= row["End_Date"]
            for event_date in dividend_dates
        )

    valid["Has_Dividend"] = valid.apply(has_dividend, axis=1)

    with_dividend = valid[valid["Has_Dividend"]]
    without_dividend = valid[~valid["Has_Dividend"]]

    print("\n" + "=" * 65)
    print(path.name)
    print("=" * 65)

    print(f"Total valid windows: {len(valid)}")
    print(f"Windows containing dividend: {len(with_dividend)}")
    print(f"Windows without dividend: {len(without_dividend)}")

    print("\nWITHOUT DIVIDEND")
    print(
        "Mean absolute difference:",
        without_dividend["Return_Difference"].abs().mean()
    )
    print(
        "Maximum absolute difference:",
        without_dividend["Return_Difference"].abs().max()
    )
    print(
        f"Windows above {THRESHOLD} pp:",
        (
            without_dividend["Return_Difference"].abs()
            > THRESHOLD
        ).sum()
    )

    print("\nWITH DIVIDEND")
    print(
        "Mean absolute difference:",
        with_dividend["Return_Difference"].abs().mean()
    )
    print(
        "Maximum absolute difference:",
        with_dividend["Return_Difference"].abs().max()
    )
    print(
        f"Windows at or below {THRESHOLD} pp:",
        (
            with_dividend["Return_Difference"].abs()
            <= THRESHOLD
        ).sum()
    )
