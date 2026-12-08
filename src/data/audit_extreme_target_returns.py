
from pathlib import Path
import pandas as pd

RAW_DIR = Path("data/raw_v2")
CLEAN_DIR = Path("data/clean_v4")
REPORT_DIR = Path("reports")

THRESHOLD = 10.0

REPORT_DIR.mkdir(parents=True, exist_ok=True)

preview = pd.read_csv(REPORT_DIR / "eligible_targets_preview.csv")
preview["Start_Date"] = pd.to_datetime(preview["Start_Date"])
preview["End_Date"] = pd.to_datetime(preview["End_Date"])

extreme = preview[
    preview["Eligible"]
    & (preview["Target_Return_5D_Pct"].abs() > THRESHOLD)
].copy()

results = []

for ticker in sorted(extreme["Ticker"].unique()):
    raw = pd.read_csv(RAW_DIR / f"{ticker}.NS.csv")
    clean = pd.read_csv(CLEAN_DIR / f"{ticker}.NS.csv")

    raw["Date"] = pd.to_datetime(raw["Date"])
    clean["Date"] = pd.to_datetime(clean["Date"])

    raw = raw.sort_values("Date").reset_index(drop=True)

    for _, target in extreme[extreme["Ticker"] == ticker].iterrows():
        start = target["Start_Date"]
        end = target["End_Date"]

        window = raw[
            (raw["Date"] >= start)
            & (raw["Date"] <= end)
        ].copy()

        if len(window) != 6:
            raise ValueError(
                f"{ticker}: expected 6 dates from {start} to {end}, "
                f"found {len(window)}"
            )

        first = window.iloc[0]
        last = window.iloc[-1]

        raw_return = (
            last["Close"] / first["Close"] - 1
        ) * 100

        start_factor = first["Adj Close"] / first["Close"]
        end_factor = last["Adj Close"] / last["Close"]

        factor_change_pct = (
            end_factor / start_factor - 1
        ) * 100

        dividend_events = window[
            window["Dividends"].fillna(0) > 0
        ]

        split_events = window[
            window["Stock Splits"].fillna(0) > 0
        ]

        results.append({
            "Ticker": ticker,
            "Start_Date": start.date(),
            "End_Date": end.date(),
            "Adjusted_Return_Pct": target["Target_Return_5D_Pct"],
            "Raw_Close_Return_Pct": raw_return,
            "Adjustment_Factor_Change_Pct": factor_change_pct,
            "Start_Close": first["Close"],
            "End_Close": last["Close"],
            "Start_Adj_Close": first["Adj Close"],
            "End_Adj_Close": last["Adj Close"],
            "Dividend_Events": len(dividend_events),
            "Dividend_Dates": ";".join(
                dividend_events["Date"].dt.strftime("%Y-%m-%d")
            ),
            "Split_Events": len(split_events),
            "Split_Dates": ";".join(
                split_events["Date"].dt.strftime("%Y-%m-%d")
            ),
        })

report = pd.DataFrame(results)

if not report.empty:
    report["Absolute_Return"] = report["Adjusted_Return_Pct"].abs()
    report = report.sort_values(
        "Absolute_Return", ascending=False
    ).drop(columns="Absolute_Return")

output = REPORT_DIR / "extreme_target_return_audit.csv"
report.to_csv(output, index=False)

print("\nEXTREME TARGET RETURN AUDIT")
print("=" * 75)
print(f"Threshold: absolute return above {THRESHOLD}%")
print(f"Observations: {len(report)}")

if not report.empty:
    print("\nCounts by ticker:")
    print(report.groupby("Ticker").size().to_string())

    print("\nLargest absolute returns:")
    print(
        report.head(20)[
            [
                "Ticker",
                "Start_Date",
                "End_Date",
                "Adjusted_Return_Pct",
                "Raw_Close_Return_Pct",
                "Dividend_Events",
                "Split_Events",
            ]
        ].round(4).to_string(index=False)
    )

    print("\nWindows containing corporate actions:")
    action_windows = report[
        (report["Dividend_Events"] > 0)
        | (report["Split_Events"] > 0)
    ]
    print(action_windows.to_string(index=False))

print(f"\nFull report saved: {output}")
print("\nSource data modified: NO")
print("Training datasets modified: NO")
