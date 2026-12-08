
import pandas as pd

expected = {
    "HDFCBANK": [864.00, 868.70, 857.525, 866.10, 21907178],
    "INFY": [1597.65, 1612.90, 1582.35, 1609.35, 6298054],
    "ITC": [410.00, 411.95, 407.75, 409.10, 13861897],
    "RELIANCE": [1244.70, 1248.35, 1235.00, 1238.80, 15745877],
    "TCS": [3502.35, 3556.95, 3478.45, 3552.45, 3069109],
}

columns = ["Open", "High", "Low", "Close", "Volume"]
all_passed = True

for ticker, values in expected.items():
    df = pd.read_csv(f"data/raw_v2/{ticker}.NS.csv")
    row = df[df["Date"] == "2025-03-18"]

    if len(row) != 1:
        print(f"{ticker}: FAIL - expected exactly one row")
        all_passed = False
        continue

    actual = row.iloc[0]

    passed = True

    for column, expected_value in zip(columns, values):
        if abs(actual[column] - expected_value) > 0.01:
            print(
                f"{ticker} {column}: FAIL "
                f"(actual={actual[column]}, expected={expected_value})"
            )
            passed = False

    if passed:
        print(f"{ticker}: PASS")
    else:
        all_passed = False

print("\nOVERALL:", "PASS" if all_passed else "FAIL")
