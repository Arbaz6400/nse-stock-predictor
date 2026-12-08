
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/clean_v4")
REPORT_DIR = Path("reports")
HORIZON = 5

# ITC Hotels demerger: first ex-demerger trading session
EVENTS = {
    "ITC": {
        "event_date": pd.Timestamp("2025-01-06"),
        "event": "ITC Hotels demerger",
        "reason": (
            "Spin-off entitlement valuation is unresolved; "
            "Yahoo adjustment is not independently verified."
        ),
    }
}

REPORT_DIR.mkdir(parents=True, exist_ok=True)

results = []

for file_path in sorted(DATA_DIR.glob("*.NS.csv")):
    ticker = file_path.stem.replace(".NS", "")
    df = pd.read_csv(file_path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    if ticker not in EVENTS:
        continue

    event = EVENTS[ticker]
    event_date = event["event_date"]

    for i in range(len(df) - HORIZON):
        start_date = df.loc[i, "Date"]
        end_date = df.loc[i + HORIZON, "Date"]

        # Target is affected if its five-session holding
        # period includes the corporate-action event.
        if start_date < event_date <= end_date:
            results.append({
                "Ticker": ticker,
                "Start_Date": start_date.date(),
                "End_Date": end_date.date(),
                "Horizon_Sessions": HORIZON,
                "Event_Date": event_date.date(),
                "Event": event["event"],
                "Exclude_From_Training": True,
                "Exclude_From_Evaluation": True,
                "Reason": event["reason"],
            })

report = pd.DataFrame(results)

output_file = REPORT_DIR / "corporate_action_target_exclusions.csv"
report.to_csv(output_file, index=False)

print("\nCORPORATE ACTION TARGET EXCLUSION AUDIT")
print("=" * 65)

if report.empty:
    print("No affected target windows found.")
else:
    print(report.to_string(index=False))
    print(f"\nAffected target windows: {len(report)}")
    print(f"Tickers affected: {report['Ticker'].nunique()}")

print(f"\nReport saved: {output_file}")
print("\nSource data modified: NO")
