
from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

PROJECT = Path(".")
SNAPSHOT = (
    PROJECT
    / "data/research_snapshots/research_v1_2026-12-08"
)

INPUT_DIR = SNAPSHOT / "data/clean_v4"
EXCLUSION_FILE = (
    SNAPSHOT / "reports/corporate_action_target_exclusions.csv"
)

OUTPUT_DIR = PROJECT / "data/processed_v1"
OUTPUT_FILE = OUTPUT_DIR / "features_targets_v1.csv"
MANIFEST_FILE = OUTPUT_DIR / "dataset_manifest_v1.json"

TICKERS = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]
HORIZON = 5

EXPECTED_ROWS_PER_STOCK = 1235
EXPECTED_EXCLUSIONS = 5


# ============================================================
# HELPERS
# ============================================================

def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def calculate_rsi(close, period=14):
    delta = close.diff()

    gains = delta.clip(lower=0)
    losses = -delta.clip(upper=0)

    average_gain = gains.rolling(
        period, min_periods=period
    ).mean()

    average_loss = losses.rolling(
        period, min_periods=period
    ).mean()

    rs = average_gain / average_loss.replace(0, np.nan)

    rsi = 100 - (100 / (1 + rs))

    # Handle zero-loss and completely flat periods.
    rsi = rsi.mask(
        (average_loss == 0) & (average_gain > 0), 100
    )
    rsi = rsi.mask(
        (average_loss == 0) & (average_gain == 0), 50
    )

    return rsi


def build_features(df, ticker):

    df = df.copy()

    df["Date"] = pd.to_datetime(df["Date"])
    df = df.sort_values("Date").reset_index(drop=True)

    # --------------------------------------------------------
    # REQUIRED SOURCE COLUMNS
    # --------------------------------------------------------

    required = [
        "Date",
        "Open",
        "High",
        "Low",
        "Close",
        "Adj Close",
        "Volume",
        "Dividends",
        "Stock Splits",
    ]

    missing = [column for column in required if column not in df.columns]

    if missing:
        raise ValueError(f"{ticker}: missing columns {missing}")

    if len(df) != EXPECTED_ROWS_PER_STOCK:
        raise ValueError(
            f"{ticker}: expected {EXPECTED_ROWS_PER_STOCK} rows, "
            f"found {len(df)}"
        )

    if df["Date"].duplicated().any():
        raise ValueError(f"{ticker}: duplicate dates detected")

    if not df["Date"].is_monotonic_increasing:
        raise ValueError(f"{ticker}: dates are not sorted")

    numeric_columns = [
        "Open", "High", "Low", "Close",
        "Adj Close", "Volume"
    ]

    if df[numeric_columns].isna().any().any():
        raise ValueError(f"{ticker}: missing numeric source values")

    if (df[["Open", "High", "Low", "Close", "Adj Close"]] <= 0).any().any():
        raise ValueError(f"{ticker}: non-positive price detected")

    if (df["Volume"] <= 0).any():
        raise ValueError(f"{ticker}: non-positive volume detected")

    # --------------------------------------------------------
    # PRICE FEATURES
    # OHLC is split/bonus adjusted but not dividend adjusted.
    # --------------------------------------------------------

    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    open_price = df["Open"]
    volume = df["Volume"]

    df["Daily_Return_1D"] = close.pct_change()

    df["Momentum_5D"] = close / close.shift(5) - 1
    df["Momentum_10D"] = close / close.shift(10) - 1
    df["Momentum_20D"] = close / close.shift(20) - 1

    # --------------------------------------------------------
    # MOVING AVERAGES
    # --------------------------------------------------------

    for period in [20, 50, 200]:
        sma = close.rolling(
            window=period,
            min_periods=period
        ).mean()

        df[f"Close_vs_SMA{period}"] = close / sma - 1

    # --------------------------------------------------------
    # RSI
    # --------------------------------------------------------

    df["RSI_14"] = calculate_rsi(close, 14)

    # --------------------------------------------------------
    # MACD
    # --------------------------------------------------------

    ema12 = close.ewm(
        span=12,
        adjust=False,
        min_periods=12
    ).mean()

    ema26 = close.ewm(
        span=26,
        adjust=False,
        min_periods=26
    ).mean()

    macd = ema12 - ema26

    macd_signal = macd.ewm(
        span=9,
        adjust=False,
        min_periods=9
    ).mean()

    df["MACD_Pct"] = macd / close
    df["MACD_Signal_Pct"] = macd_signal / close
    df["MACD_Histogram_Pct"] = (macd - macd_signal) / close

    # --------------------------------------------------------
    # VOLATILITY
    # --------------------------------------------------------

    for period in [5, 10, 20]:
        df[f"Volatility_{period}D"] = (
            df["Daily_Return_1D"]
            .rolling(period, min_periods=period)
            .std()
        )

    # --------------------------------------------------------
    # CANDLE / PRICE STRUCTURE
    # --------------------------------------------------------

    df["Open_Gap_Return"] = open_price / close.shift(1) - 1

    df["Open_Close_Return"] = close / open_price - 1

    df["High_Low_Range"] = (high - low) / close

    candle_range = high - low

    df["Close_Location"] = (
        (close - low) / candle_range.replace(0, np.nan)
    )

    # --------------------------------------------------------
    # AVERAGE TRUE RANGE
    # --------------------------------------------------------

    previous_close = close.shift(1)

    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1
    ).max(axis=1)

    atr14 = true_range.rolling(
        14, min_periods=14
    ).mean()

    df["ATR_14_Pct"] = atr14 / close

    # --------------------------------------------------------
    # VOLUME FEATURES
    # Compare current volume with PREVIOUS 20 sessions.
    # --------------------------------------------------------

    previous_average_volume = (
        volume.shift(1)
        .rolling(20, min_periods=20)
        .mean()
    )

    df["Volume_Ratio_20"] = (
        volume / previous_average_volume
    )

    df["Volume_Change_1D"] = volume.pct_change()

    # --------------------------------------------------------
    # FIVE-SESSION TOTAL-RETURN TARGET
    # Adj Close is used ONLY for the target.
    # --------------------------------------------------------

    df["Target_End_Date"] = df["Date"].shift(-HORIZON)

    future_adjusted_close = df["Adj Close"].shift(-HORIZON)

    df["Target_Return_5D"] = (
        future_adjusted_close / df["Adj Close"] - 1
    )

    df["Ticker"] = ticker

    return df


# ============================================================
# VALIDATE EXCLUSION REGISTER
# ============================================================

print("=" * 75)
print("RESEARCH DATASET BUILDER V1")
print("=" * 75)

if not SNAPSHOT.exists():
    raise FileNotFoundError(f"Snapshot not found: {SNAPSHOT}")

if not EXCLUSION_FILE.exists():
    raise FileNotFoundError(f"Exclusion register missing: {EXCLUSION_FILE}")

exclusions = pd.read_csv(EXCLUSION_FILE)

required_exclusion_columns = [
    "Ticker",
    "Start_Date",
    "End_Date",
    "Exclude_From_Training",
    "Exclude_From_Evaluation",
]

for column in required_exclusion_columns:
    if column not in exclusions.columns:
        raise ValueError(f"Exclusion register missing {column}")

exclusions["Start_Date"] = pd.to_datetime(exclusions["Start_Date"])
exclusions["End_Date"] = pd.to_datetime(exclusions["End_Date"])

exclusions = exclusions[
    exclusions["Exclude_From_Training"].astype(str).str.lower().isin(
        ["true", "1"]
    )
    &
    exclusions["Exclude_From_Evaluation"].astype(str).str.lower().isin(
        ["true", "1"]
    )
].copy()

if len(exclusions) != EXPECTED_EXCLUSIONS:
    raise ValueError(
        f"Expected {EXPECTED_EXCLUSIONS} exclusions, "
        f"found {len(exclusions)}"
    )

if not (
    (exclusions["Ticker"] == "ITC").all()
    and (exclusions["Horizon_Sessions"] == HORIZON).all()
):
    raise ValueError("Unexpected exclusion records detected")

print(f"Validated corporate-action exclusions: {len(exclusions)}")


# ============================================================
# OUTPUT SAFETY
# ============================================================

if OUTPUT_FILE.exists() or MANIFEST_FILE.exists():
    raise FileExistsError(
        "Output already exists. Refusing to overwrite:\n"
        f"{OUTPUT_DIR}"
    )

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ============================================================
# BUILD ALL STOCK DATASETS
# ============================================================

all_datasets = []
stock_summaries = []

for ticker in TICKERS:

    print("\n" + "-" * 65)
    print(f"PROCESSING {ticker}")
    print("-" * 65)

    source_file = INPUT_DIR / f"{ticker}.NS.csv"

    if not source_file.exists():
        raise FileNotFoundError(source_file)

    raw = pd.read_csv(source_file)

    featured = build_features(raw, ticker)

    before_exclusion = len(featured)

    # Exact start/end date matching.
    ticker_exclusions = exclusions[
        exclusions["Ticker"] == ticker
    ][["Start_Date", "End_Date"]].copy()

    exclusion_keys = set(
        zip(
            ticker_exclusions["Start_Date"],
            ticker_exclusions["End_Date"]
        )
    )

    featured["Excluded_Corporate_Action"] = [
        (start, end) in exclusion_keys
        for start, end in zip(
            featured["Date"],
            featured["Target_End_Date"]
        )
    ]

    excluded_rows = int(
        featured["Excluded_Corporate_Action"].sum()
    )

    if ticker == "ITC" and excluded_rows != EXPECTED_EXCLUSIONS:
        raise ValueError(
            f"ITC: expected {EXPECTED_EXCLUSIONS} excluded rows, "
            f"found {excluded_rows}"
        )

    if ticker != "ITC" and excluded_rows != 0:
        raise ValueError(
            f"{ticker}: unexpected corporate-action exclusions"
        )

    # --------------------------------------------------------
    # SELECT ONLY MODEL FEATURES AND TARGET METADATA
    # --------------------------------------------------------

    feature_columns = [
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

    output_columns = [
        "Date",
        "Ticker",
        "Target_End_Date",
    ] + feature_columns + [
        "Target_Return_5D"
    ]

    dataset = featured.loc[
        ~featured["Excluded_Corporate_Action"],
        output_columns
    ].copy()

    rows_before_dropna = len(dataset)

    dataset = dataset.replace(
        [np.inf, -np.inf],
        np.nan
    )

    dataset = dataset.dropna().reset_index(drop=True)

    if dataset.empty:
        raise ValueError(f"{ticker}: dataset is empty")

    if dataset[feature_columns].isna().any().any():
        raise ValueError(f"{ticker}: missing feature values remain")

    if dataset["Target_Return_5D"].isna().any():
        raise ValueError(f"{ticker}: missing target values remain")

    if (dataset["Date"] >= dataset["Target_End_Date"]).any():
        raise ValueError(f"{ticker}: invalid target end dates")

    if not (
        dataset["Target_End_Date"] > dataset["Date"]
    ).all():
        raise ValueError(f"{ticker}: invalid target horizon")

    # The target end date must be exactly five observations ahead.
    date_to_index = {
        dt: index
        for index, dt in enumerate(featured["Date"])
    }

    for row in dataset.itertuples(index=False):
        start_index = date_to_index[row.Date]
        end_index = date_to_index[row.Target_End_Date]

        if end_index - start_index != HORIZON:
            raise ValueError(
                f"{ticker}: target is not exactly "
                f"{HORIZON} trading sessions ahead"
            )

    all_datasets.append(dataset)

    stock_summary = {
        "ticker": ticker,
        "source_rows": len(raw),
        "corporate_action_exclusions": excluded_rows,
        "rows_before_dropna": rows_before_dropna,
        "final_rows": len(dataset),
        "feature_count": len(feature_columns),
        "first_prediction_date": dataset["Date"].min().strftime("%Y-%m-%d"),
        "last_prediction_date": dataset["Date"].max().strftime("%Y-%m-%d"),
        "first_target_end_date": dataset["Target_End_Date"].min().strftime("%Y-%m-%d"),
        "last_target_end_date": dataset["Target_End_Date"].max().strftime("%Y-%m-%d"),
        "target_mean": float(dataset["Target_Return_5D"].mean()),
        "target_std": float(dataset["Target_Return_5D"].std()),
    }

    stock_summaries.append(stock_summary)

    print(f"Source rows             : {len(raw)}")
    print(f"Corporate action excluded: {excluded_rows}")
    print(f"Rows before dropna      : {rows_before_dropna}")
    print(f"Final rows              : {len(dataset)}")
    print(f"Features                : {len(feature_columns)}")
    print(f"Date range              : {stock_summary['first_prediction_date']} "
          f"to {stock_summary['last_prediction_date']}")


# ============================================================
# COMBINE AND VALIDATE
# ============================================================

combined = pd.concat(
    all_datasets,
    ignore_index=True
)

combined = combined.sort_values(
    ["Date", "Ticker"]
).reset_index(drop=True)

if combined.duplicated(["Ticker", "Date"]).any():
    raise ValueError("Duplicate ticker/date records found")

if combined.isna().any().any():
    raise ValueError("Combined dataset contains missing values")

if combined["Ticker"].nunique() != len(TICKERS):
    raise ValueError("Unexpected ticker count")

feature_columns = [
    column for column in combined.columns
    if column not in [
        "Date", "Ticker", "Target_End_Date", "Target_Return_5D"
    ]
]

# Explicitly prohibit target leakage columns from inputs.
for forbidden in [
    "Adj Close",
    "Dividends",
    "Stock Splits",
    "Future_Close_5D",
    "Target_End_Date",
    "Target_Return_5D",
]:
    if forbidden in feature_columns:
        raise ValueError(
            f"Forbidden target or corporate-action column: {forbidden}"
        )


# ============================================================
# SAVE DATASET
# ============================================================

combined.to_csv(OUTPUT_FILE, index=False)

output_hash = sha256_file(OUTPUT_FILE)

manifest = {
    "dataset_name": "features_targets_v1",
    "snapshot_source": str(SNAPSHOT),
    "source_snapshot_name": "research_v1_2026-12-08",
    "source_snapshot_read_only": True,
    "tickers": TICKERS,
    "horizon_trading_sessions": HORIZON,
    "target_definition": "Adj Close[t+5] / Adj Close[t] - 1",
    "target_uses_adj_close": True,
    "features_use_dividend_unadjusted_ohlc": True,
    "feature_columns": feature_columns,
    "feature_count": len(feature_columns),
    "excluded_corporate_action_windows": len(exclusions),
    "exclusion_source": str(EXCLUSION_FILE),
    "exclusion_source_sha256": sha256_file(EXCLUSION_FILE),
    "total_rows": len(combined),
    "ticker_summaries": stock_summaries,
    "output_file": str(OUTPUT_FILE),
    "output_sha256": output_hash,
    "training_performed": False,
    "research_status": "FEATURE_DATASET_CREATED_NOT_TRAINED",
}

MANIFEST_FILE.write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8"
)


# ============================================================
# FINAL SUMMARY
# ============================================================

print("\n" + "=" * 75)
print("FEATURE DATASET BUILD COMPLETED")
print("=" * 75)

print("Total records :", len(combined))
print("Stocks        :", combined["Ticker"].nunique())
print("Features      :", len(feature_columns))
print("Excluded ITC windows:", len(exclusions))

print("\nRECORDS BY TICKER:")
print(
    combined.groupby("Ticker")
    .size()
    .to_string()
)

print("\nTARGET SUMMARY:")
print(
    combined["Target_Return_5D"]
    .describe()
    .to_string()
)

print("\nOUTPUT FILES:")
print(OUTPUT_FILE)
print(MANIFEST_FILE)

print("\nSHA256:")
print(output_hash)

print("\nSnapshot modified: NO")
print("Training performed: NO")
print("ITC demerger windows excluded: YES")
print("Research status: NOT YET MODEL VALIDATED")
