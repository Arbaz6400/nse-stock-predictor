from pathlib import Path
import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[2]

RAW_DIR = PROJECT_ROOT / "data" / "raw_v2"
REPORT_DIR = PROJECT_ROOT / "reports"
REPORT_DIR.mkdir(exist_ok=True)

all_events = []

for file_path in sorted(RAW_DIR.glob("*.NS.csv")):

    ticker = file_path.stem
    df = pd.read_csv(file_path)

    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").copy()

    df["Adjustment_Factor"] = (
        df["Adj Close"] / df["Close"]
    )

    print("\n" + "=" * 65)
    print(ticker)
    print("=" * 65)

    print("Date range:", df["Date"].min(), "to", df["Date"].max())
    print("Rows:", len(df))

    print("\nCorporate actions:")

    events = df[
        (df["Dividends"].fillna(0) != 0)
        | (df["Stock Splits"].fillna(0) != 0)
    ].copy()

    if events.empty:
        print("No corporate actions found.")
    else:
        print(
            events[
                [
                    "Date",
                    "Close",
                    "Adj Close",
                    "Dividends",
                    "Stock Splits",
                    "Adjustment_Factor",
                ]
            ].to_string(index=False)
        )

        events["Ticker"] = ticker
        all_events.append(events)

    if "Repaired?" in df.columns:
        repaired = df["Repaired?"].fillna(False).astype(bool)

        print("\nRepaired rows:", int(repaired.sum()))

        if repaired.any():
            print(
                df.loc[
                    repaired,
                    ["Date", "Close", "Adj Close", "Repaired?"]
                ].to_string(index=False)
            )

    print("\nAdjustment factor:")
    print("Minimum:", df["Adjustment_Factor"].min())
    print("Maximum:", df["Adjustment_Factor"].max())
    print("Unique values:", df["Adjustment_Factor"].nunique())

if all_events:
    combined = pd.concat(all_events, ignore_index=True)

    output = REPORT_DIR / "corporate_action_audit_v2.csv"
    combined.to_csv(output, index=False)

    print("\nCorporate action report saved:", output)
else:
    print("\nNo corporate actions to report.")