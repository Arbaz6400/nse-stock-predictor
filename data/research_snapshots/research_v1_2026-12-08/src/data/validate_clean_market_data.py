import pandas as pd
from pathlib import Path

CLEAN_DIR = Path("data/clean_v4")
TICKERS = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]

holiday = "2026-01-15"

expected_march_18 = {
    "HDFCBANK": [864.00, 868.70, 857.525, 866.10, 21907178],
    "INFY": [1597.65, 1612.90, 1582.35, 1609.35, 6298054],
    "ITC": [410.00, 411.95, 407.75, 409.10, 13861897],
    "RELIANCE": [1244.70, 1248.35, 1235.00, 1238.80, 15745877],
    "TCS": [3502.35, 3556.95, 3478.45, 3552.45, 3069109],
}

all_passed = True

for ticker in TICKERS:
    print(f"\n{'=' * 55}")
    print(ticker)
    print("=" * 55)

    df = pd.read_csv(CLEAN_DIR / f"{ticker}.NS.csv")
    dates = pd.to_datetime(df["Date"], errors="coerce")

    checks = {
        "Expected row count": len(df) == 1235,
        "No invalid dates": dates.notna().all(),
        "Dates sorted": dates.is_monotonic_increasing,
        "No duplicate dates": not dates.duplicated().any(),
        "Holiday removed": holiday not in set(df["Date"]),
        "No missing OHLC/volume": not df[
            ["Open", "High", "Low", "Close", "Volume"]
        ].isna().any().any(),
        "No zero-volume rows": (df["Volume"] > 0).all(),
        "Positive prices": (df[["Open", "High", "Low", "Close"]] > 0).all().all(),
        "Valid high/low": (
            (df["High"] >= df[["Open", "Close", "Low"]].max(axis=1)).all()
            and
            (df["Low"] <= df[["Open", "Close", "High"]].min(axis=1)).all()
        ),
    }

    row = df[df["Date"] == "2025-03-18"]

    march_pass = len(row) == 1
    if march_pass:
        actual = row.iloc[0][
            ["Open", "High", "Low", "Close", "Volume"]
        ].astype(float).tolist()

        expected = expected_march_18[ticker]
        march_pass = all(
            abs(a - e) < 0.01 for a, e in zip(actual, expected)
        )

    checks["18 March repair persisted"] = march_pass

    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'FAIL'}: {name}")
        if not passed:
            all_passed = False

print("\n" + "=" * 55)
print("OVERALL:", "PASS" if all_passed else "FAIL")
print("=" * 55)