
from pathlib import Path
import pandas as pd

DATA_DIR = Path("data/clean_v4")
REPORT_DIR = Path("reports")
HORIZON = 5

# Independently verified against NSE records.
VERIFIED_DIVIDENDS = {
    "HDFCBANK": 6,
    "INFY": 10,
    "ITC": 10,
    "RELIANCE": 5,
    "TCS": 20,
}

VERIFIED_BONUSES = {
    ("HDFCBANK", "2025-08-26"),
    ("RELIANCE", "2024-10-28"),
}

# Demerger valuation remains unresolved.
UNRESOLVED_EVENTS = {
    ("ITC", "2025-01-06"): "ITC Hotels demerger"
}

REPORT_DIR.mkdir(parents=True, exist_ok=True)

events = []
windows = []

for path in sorted(DATA_DIR.glob("*.NS.csv")):
    ticker = path.stem.replace(".NS", "")
    df = pd.read_csv(path)
    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    if not {"Date", "Dividends", "Stock Splits"}.issubset(df.columns):
        raise ValueError(f"Missing corporate-action columns: {path}")

    stock_events = []

    for i, row in df.iterrows():
        date = row["Date"]
        date_text = date.strftime("%Y-%m-%d")

        dividend = float(row["Dividends"])
        split = float(row["Stock Splits"])

        if dividend > 0:
            count = VERIFIED_DIVIDENDS.get(ticker, 0)

            stock_events.append({
                "Ticker": ticker,
                "Event_Date": date,
                "Event_Type": "Dividend",
                "Amount_or_Ratio": dividend,
                "Verification_Status": (
                    "NSE verified" if count else "Needs verification"
                ),
                "Treatment": (
                    "Keep: dividend-aware total-return target"
                    if count else "Review before dataset approval"
                ),
            })

        if split > 0:
            bonus_key = (ticker, date_text)
            verified = bonus_key in VERIFIED_BONUSES

            stock_events.append({
                "Ticker": ticker,
                "Event_Date": date,
                "Event_Type": "Stock split/bonus",
                "Amount_or_Ratio": split,
                "Verification_Status": (
                    "NSE verified" if verified else "Needs verification"
                ),
                "Treatment": (
                    "Keep: verified share-unit adjustment"
                    if verified else "Review before dataset approval"
                ),
            })

    for (event_ticker, event_date), event_name in UNRESOLVED_EVENTS.items():
        if event_ticker == ticker:
            stock_events.append({
                "Ticker": ticker,
                "Event_Date": pd.Timestamp(event_date),
                "Event_Type": "Demerger",
                "Amount_or_Ratio": None,
                "Verification_Status": "Unresolved",
                "Treatment": "Exclude crossing target windows",
            })

    for event in stock_events:
        event_date = event["Event_Date"]
        events.append(event)

        for i in range(len(df) - HORIZON):
            start_date = df.loc[i, "Date"]
            end_date = df.loc[i + HORIZON, "Date"]

            if start_date < event_date <= end_date:
                windows.append({
                    "Ticker": ticker,
                    "Start_Date": start_date.date(),
                    "End_Date": end_date.date(),
                    "Horizon_Sessions": HORIZON,
                    "Event_Date": event_date.date(),
                    "Event_Type": event["Event_Type"],
                    "Verification_Status": event["Verification_Status"],
                    "Treatment": event["Treatment"],
                })

event_df = pd.DataFrame(events)
window_df = pd.DataFrame(windows)

if not event_df.empty:
    event_df = event_df.sort_values(
        ["Ticker", "Event_Date", "Event_Type"]
    )

if not window_df.empty:
    window_df = window_df.sort_values(
        ["Ticker", "Event_Date", "Start_Date"]
    )

event_file = REPORT_DIR / "corporate_action_event_register.csv"
window_file = REPORT_DIR / "corporate_action_target_windows.csv"

event_df.to_csv(event_file, index=False)
window_df.to_csv(window_file, index=False)

print("\nCORPORATE ACTION REGISTER")
print("=" * 65)
print(f"Total events: {len(event_df)}")

if not event_df.empty:
    print("\nEvents by type:")
    print(event_df.groupby("Event_Type").size().to_string())

    print("\nVerification status:")
    print(event_df.groupby("Verification_Status").size().to_string())

print("\nFIVE-SESSION TARGET WINDOW AUDIT")
print("=" * 65)
print(f"Total event-crossing windows: {len(window_df)}")

if not window_df.empty:
    print("\nWindows by event type and treatment:")
    print(
        window_df.groupby(
            ["Event_Type", "Treatment"]
        ).size().to_string()
    )

    print("\nUnresolved event windows:")
    unresolved = window_df[
        window_df["Verification_Status"] == "Unresolved"
    ]
    print(unresolved.to_string(index=False))

print(f"\nEvent register: {event_file}")
print(f"Target windows: {window_file}")
print("\nSource data modified: NO")
print("Existing training datasets modified: NO")
