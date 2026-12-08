
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/clean_v4")
REPORT_DIR = Path("reports")
EXCLUSION_FILE = REPORT_DIR / "corporate_action_target_exclusions.csv"

HORIZON = 5

REPORT_DIR.mkdir(parents=True, exist_ok=True)

exclusions = pd.read_csv(EXCLUSION_FILE)
exclusion_keys = set(
    zip(
        exclusions["Ticker"],
        pd.to_datetime(exclusions["Start_Date"]),
        pd.to_datetime(exclusions["End_Date"]),
    )
)

all_targets = []

for path in sorted(DATA_DIR.glob("*.NS.csv")):
    ticker = path.stem.replace(".NS", "")

    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    required = {"Date", "Adj Close", "Close"}
    missing = required - set(df.columns)

    if missing:
        raise ValueError(f"{ticker}: missing columns {missing}")

    if df["Adj Close"].isna().any() or (df["Adj Close"] <= 0).any():
        raise ValueError(f"{ticker}: invalid adjusted closing prices")

    for i in range(len(df) - HORIZON):
        start_date = df.loc[i, "Date"]
        end_date = df.loc[i + HORIZON, "Date"]

        start_price = df.loc[i, "Adj Close"]
        end_price = df.loc[i + HORIZON, "Adj Close"]

        target = (end_price / start_price - 1) * 100

        key = (ticker, start_date, end_date)
        excluded = key in exclusion_keys

        all_targets.append({
            "Ticker": ticker,
            "Start_Date": start_date,
            "End_Date": end_date,
            "Start_Adj_Close": start_price,
            "End_Adj_Close": end_price,
            "Target_Return_5D_Pct": target,
            "Eligible": not excluded,
            "Exclusion_Reason": (
                "Unresolved corporate action" if excluded else ""
            ),
        })

targets = pd.DataFrame(all_targets)

if targets.empty:
    raise ValueError("No target observations generated")

if targets.duplicated(["Ticker", "Start_Date"]).any():
    raise ValueError("Duplicate ticker/start-date observations found")

preview_file = REPORT_DIR / "eligible_targets_preview.csv"
summary_file = REPORT_DIR / "eligible_targets_summary.csv"

targets.to_csv(preview_file, index=False)

summary = []

for ticker, group in targets.groupby("Ticker"):
    eligible = group[group["Eligible"]]
    excluded = group[~group["Eligible"]]
    returns = eligible["Target_Return_5D_Pct"]

    summary.append({
        "Ticker": ticker,
        "Total_Targets": len(group),
        "Excluded_Targets": len(excluded),
        "Eligible_Targets": len(eligible),
        "Minimum_Return_Pct": returns.min(),
        "P01_Return_Pct": returns.quantile(0.01),
        "Median_Return_Pct": returns.median(),
        "P99_Return_Pct": returns.quantile(0.99),
        "Maximum_Return_Pct": returns.max(),
        "Returns_Above_10Pct": int((returns.abs() > 10).sum()),
        "Returns_Above_20Pct": int((returns.abs() > 20).sum()),
    })

summary = pd.DataFrame(summary)
summary.to_csv(summary_file, index=False)

print("\nELIGIBLE TARGET DATASET PREVIEW")
print("=" * 70)
print(summary.round(4).to_string(index=False))

print("\nOVERALL COUNTS")
print("=" * 70)
print(f"Total targets:   {len(targets)}")
print(f"Excluded:        {(~targets['Eligible']).sum()}")
print(f"Eligible:        {targets['Eligible'].sum()}")

print("\nEXTREME ELIGIBLE RETURNS: ABSOLUTE VALUE ABOVE 20%")
print("=" * 70)

extreme = targets[
    targets["Eligible"]
    & (targets["Target_Return_5D_Pct"].abs() > 20)
]

if extreme.empty:
    print("None found.")
else:
    print(
        extreme[
            ["Ticker", "Start_Date", "End_Date", "Target_Return_5D_Pct"]
        ].to_string(index=False)
    )

print(f"\nFull preview: {preview_file}")
print(f"Summary:      {summary_file}")
print("\nSource data modified: NO")
print("Training datasets modified: NO")
print("Model training performed: NO")
