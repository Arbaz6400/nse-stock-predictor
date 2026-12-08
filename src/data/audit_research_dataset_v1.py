
from pathlib import Path
import numpy as np
import pandas as pd

SNAPSHOT = Path("data/research_snapshots/research_v1_2026-12-08")
INPUT_DIR = SNAPSHOT / "data/clean_v4"
EXCLUSION_FILE = SNAPSHOT / "reports/corporate_action_target_exclusions.csv"
DATASET_FILE = Path("data/processed_v1/features_targets_v1.csv")

TICKERS = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]
HORIZON = 5

FEATURES = [
    "Daily_Return_1D",
    "Momentum_5D",
    "Momentum_10D",
    "Momentum_20D",
    "Close_vs_SMA20",
    "Close_vs_SMA50",
    "Close_vs_SMA200",
    "RSI_14",
    "MACD_Pct",
    "MACD_Signal_Pct",
    "MACD_Histogram_Pct",
    "Volatility_5D",
    "Volatility_10D",
    "Volatility_20D",
    "Open_Gap_Return",
    "Open_Close_Return",
    "High_Low_Range",
    "Close_Location",
    "ATR_14_Pct",
    "Volume_Ratio_20",
    "Volume_Change_1D",
]

FORBIDDEN = [
    "Adj Close",
    "Dividends",
    "Stock Splits",
    "Future_Close_5D",
]


def calculate_features(source):
    df = source.copy().sort_values("Date").reset_index(drop=True)

    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    open_price = df["Open"]
    volume = df["Volume"]

    df["Daily_Return_1D"] = close.pct_change()
    df["Momentum_5D"] = close / close.shift(5) - 1
    df["Momentum_10D"] = close / close.shift(10) - 1
    df["Momentum_20D"] = close / close.shift(20) - 1

    for period in [20, 50, 200]:
        sma = close.rolling(period, min_periods=period).mean()
        df[f"Close_vs_SMA{period}"] = close / sma - 1

    delta = close.diff()
    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)

    avg_gain = gains.rolling(14, min_periods=14).mean()
    avg_loss = losses.rolling(14, min_periods=14).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    rsi = rsi.mask((avg_loss == 0) & (avg_gain > 0), 100)
    rsi = rsi.mask((avg_loss == 0) & (avg_gain == 0), 50)
    df["RSI_14"] = rsi

    ema12 = close.ewm(
        span=12, adjust=False, min_periods=12
    ).mean()
    ema26 = close.ewm(
        span=26, adjust=False, min_periods=26
    ).mean()

    macd = ema12 - ema26
    signal = macd.ewm(
        span=9, adjust=False, min_periods=9
    ).mean()

    df["MACD_Pct"] = macd / close
    df["MACD_Signal_Pct"] = signal / close
    df["MACD_Histogram_Pct"] = (macd - signal) / close

    daily_return = close.pct_change()

    for period in [5, 10, 20]:
        df[f"Volatility_{period}D"] = (
            daily_return.rolling(period, min_periods=period).std()
        )

    df["Open_Gap_Return"] = open_price / close.shift(1) - 1
    df["Open_Close_Return"] = close / open_price - 1
    df["High_Low_Range"] = (high - low) / close

    candle_range = high - low
    df["Close_Location"] = (
        (close - low) / candle_range.replace(0, np.nan)
    )

    previous_close = close.shift(1)

    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1,
    ).max(axis=1)

    atr14 = true_range.rolling(14, min_periods=14).mean()
    df["ATR_14_Pct"] = atr14 / close

    previous_average_volume = (
        volume.shift(1).rolling(20, min_periods=20).mean()
    )

    df["Volume_Ratio_20"] = volume / previous_average_volume
    df["Volume_Change_1D"] = volume.pct_change()

    df["Target_End_Date"] = df["Date"].shift(-HORIZON)
    df["Target_Return_5D"] = (
        df["Adj Close"].shift(-HORIZON) / df["Adj Close"] - 1
    )

    return df


def check(condition, message):
    if not condition:
        raise AssertionError(message)


print("=" * 70)
print("INDEPENDENT RESEARCH DATASET V1 AUDIT")
print("=" * 70)

check(DATASET_FILE.exists(), "Dataset file does not exist")

data = pd.read_csv(DATASET_FILE, parse_dates=["Date", "Target_End_Date"])
exclusions = pd.read_csv(
    EXCLUSION_FILE,
    parse_dates=["Start_Date", "End_Date"],
)

check(len(data) == 5150, f"Unexpected total rows: {len(data)}")
check(data["Ticker"].nunique() == 5, "Unexpected ticker count")
check(not data.duplicated(["Ticker", "Date"]).any(), "Duplicate ticker/date")
check(not data.isna().any().any(), "Dataset contains missing values")
check(np.isfinite(data[FEATURES + ["Target_Return_5D"]].to_numpy()).all(),
      "Dataset contains infinite values")

check(
    not any(column in data.columns for column in FORBIDDEN),
    "Forbidden source/target columns found in dataset",
)

check(
    set(data["Ticker"].unique()) == set(TICKERS),
    "Ticker names do not match expected cohort",
)

print("\nBasic dataset checks: PASS")

total_feature_comparisons = 0

for ticker in TICKERS:
    print(f"\nChecking {ticker}...")

    source = pd.read_csv(
        INPUT_DIR / f"{ticker}.NS.csv",
        parse_dates=["Date"],
    )

    expected = calculate_features(source)

    actual = data[data["Ticker"] == ticker].copy()

    # Verify the exact corporate-action exclusions.
    ticker_exclusions = exclusions[
        (exclusions["Ticker"] == ticker)
        & exclusions["Exclude_From_Training"].astype(str).str.lower().isin(
            ["true", "1"]
        )
        & exclusions["Exclude_From_Evaluation"].astype(str).str.lower().isin(
            ["true", "1"]
        )
    ]

    excluded_pairs = set(
        zip(ticker_exclusions["Start_Date"], ticker_exclusions["End_Date"])
    )

    actual_pairs = set(zip(actual["Date"], actual["Target_End_Date"]))

    check(
        not (excluded_pairs & actual_pairs),
        f"{ticker}: excluded corporate-action window is present",
    )

    if ticker == "ITC":
        check(len(ticker_exclusions) == 5, "ITC exclusion register mismatch")
        check(
            len(excluded_pairs & actual_pairs) == 0,
            "ITC demerger exclusion failed",
        )
    else:
        check(len(ticker_exclusions) == 0, f"{ticker}: unexpected exclusions")

    expected = expected.set_index("Date")
    actual = actual.set_index("Date")

    check(
        set(actual.index).issubset(set(expected.index)),
        f"{ticker}: output contains dates absent from source",
    )

    expected_rows = expected.loc[actual.index]

    # Verify target end date exactly matches five source sessions ahead.
    target_dates_match = (
        actual["Target_End_Date"].to_numpy()
        == expected_rows["Target_End_Date"].to_numpy()
    ).all()

    check(target_dates_match, f"{ticker}: target end dates do not match")

    # Verify five-session total-return target.
    target_match = np.allclose(
        actual["Target_Return_5D"].to_numpy(),
        expected_rows["Target_Return_5D"].to_numpy(),
        rtol=1e-9,
        atol=1e-10,
    )

    check(target_match, f"{ticker}: target values do not match source")

    # Verify every feature independently.
    for feature in FEATURES:
        expected_values = expected_rows[feature].to_numpy()
        actual_values = actual[feature].to_numpy()

        check(
            np.isfinite(expected_values).all(),
            f"{ticker}: expected feature {feature} contains invalid values",
        )

        match = np.allclose(
            actual_values,
            expected_values,
            rtol=1e-8,
            atol=1e-10,
        )

        check(match, f"{ticker}: feature mismatch: {feature}")
        total_feature_comparisons += len(actual)

    print(f"  Rows: {len(actual)}")
    print(f"  Exclusions checked: {len(ticker_exclusions)}")
    print("  Target dates: PASS")
    print("  Target values: PASS")
    print("  All 21 features: PASS")

print("\n" + "=" * 70)
print("AUDIT SUMMARY")
print("=" * 70)
print("Total rows:", len(data))
print("Feature comparisons:", total_feature_comparisons)
print("Target calculations: PASS")
print("Five-session alignment: PASS")
print("Corporate-action exclusions: PASS")
print("Forbidden columns: NONE")
print("Missing/infinite values: NONE")
print("OVERALL: PASS")
print("\nNo source data or snapshot files were modified.")
