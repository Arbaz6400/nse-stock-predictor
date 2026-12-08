
import pandas as pd

# Official NSE values for 18 March 2025.
# HDFCBANK values below are in the original NSE share units.
official = {
    "HDFCBANK": [1728.00, 1737.40, 1715.05, 1732.20, 10953589],
    "INFY":     [1597.65, 1612.90, 1582.35, 1609.35, 6298054],
    "ITC":      [410.00, 411.95, 407.75, 409.10, 13861897],
    "RELIANCE": [1244.70, 1248.35, 1235.00, 1238.80, 15745877],
    "TCS":      [3502.35, 3556.95, 3478.45, 3552.45, 3069109],
}

columns = ["Open", "High", "Low", "Close", "Volume"]

all_passed = True

for stock, expected in official.items():
    df = pd.read_csv(f"data/raw_v2/{stock}.NS.csv")
    df["Date"] = pd.to_datetime(df["Date"]).dt.strftime("%Y-%m-%d")

    row = df[df["Date"] == "2025-03-18"].iloc[0]

    # Convert HDFCBANK NSE values into Yahoo's bonus-adjusted
    # share units. Other stocks use a factor of 1.
    price_factor = 0.5 if stock == "HDFCBANK" else 1.0
    volume_factor = 2 if stock == "HDFCBANK" else 1

    expected_adjusted = [
        expected[0] * price_factor,
        expected[1] * price_factor,
        expected[2] * price_factor,
        expected[3] * price_factor,
        expected[4] * volume_factor,
    ]

    actual = [row[col] for col in columns]

    passed = all(
        abs(float(a) - float(e)) < 0.01
        for a, e in zip(actual, expected_adjusted)
    )

    print(f"{stock}: {'PASS' if passed else 'FAIL'}")

    if not passed:
        all_passed = False
        for col, a, e in zip(columns, actual, expected_adjusted):
            print(f"  {col}: actual={a}, expected={e}")

print("\nOVERALL:", "PASS" if all_passed else "FAIL")
