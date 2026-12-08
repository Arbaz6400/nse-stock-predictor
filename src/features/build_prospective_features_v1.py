from pathlib import Path
import hashlib
import json

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(".")
INPUT_DIR = ROOT / "data/clean_v4"

HISTORICAL_V2 = (
    ROOT / "data/processed_v2/features_targets_v2.csv"
)

OUTPUT_DIR = ROOT / "data/prospective_v1"
OUTPUT_FILE = OUTPUT_DIR / "latest_features_v1.csv"
MANIFEST_FILE = OUTPUT_DIR / "prospective_feature_manifest_v1.json"

TICKERS = ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"]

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
    "Log_Volume_Ratio_20",
    "Log_Volume_Change_1D",
]

SOURCE_COLUMNS = [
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

RTOL = 1e-10
ATOL = 1e-12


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

    rsi = rsi.mask(
        (average_loss == 0) & (average_gain > 0), 100
    )

    rsi = rsi.mask(
        (average_loss == 0) & (average_gain == 0), 50
    )

    return rsi


def build_features(raw, ticker):
    df = raw.copy()

    missing = [
        column for column in SOURCE_COLUMNS
        if column not in df.columns
    ]

    if missing:
        raise ValueError(f"{ticker}: missing columns {missing}")

    df["Date"] = pd.to_datetime(
        df["Date"], errors="raise"
    )

    df = df.sort_values("Date").reset_index(drop=True)

    if df["Date"].duplicated().any():
        raise ValueError(f"{ticker}: duplicate dates")

    if not df["Date"].is_monotonic_increasing:
        raise ValueError(f"{ticker}: dates not sorted")

    numeric_columns = [
        "Open", "High", "Low", "Close", "Adj Close", "Volume"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(
            df[column], errors="raise"
        )

    if df[numeric_columns].isna().any().any():
        raise ValueError(f"{ticker}: missing numeric source values")

    if (df[["Open", "High", "Low", "Close", "Adj Close"]] <= 0).any().any():
        raise ValueError(f"{ticker}: non-positive price")

    if (df["Volume"] <= 0).any():
        raise ValueError(f"{ticker}: non-positive volume")

    # --------------------------------------------------------
    # PRICE FEATURES
    # Same definitions as historical V1.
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

    for period in [20, 50, 200]:
        sma = close.rolling(
            window=period,
            min_periods=period
        ).mean()

        df[f"Close_vs_SMA{period}"] = close / sma - 1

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
    df["MACD_Histogram_Pct"] = (
        (macd - macd_signal) / close
    )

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

    df["Open_Gap_Return"] = (
        open_price / close.shift(1) - 1
    )

    df["Open_Close_Return"] = close / open_price - 1

    df["High_Low_Range"] = (high - low) / close

    candle_range = high - low

    df["Close_Location"] = (
        (close - low) / candle_range.replace(0, np.nan)
    )

    # --------------------------------------------------------
    # ATR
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
    # VOLUME
    # --------------------------------------------------------

    previous_average_volume = (
        volume.shift(1)
        .rolling(20, min_periods=20)
        .mean()
    )

    volume_ratio = volume / previous_average_volume
    volume_change = volume.pct_change()

    if (volume_ratio.dropna() <= 0).any():
        raise ValueError(f"{ticker}: non-positive volume ratio")

    if (volume_change.dropna() <= -1).any():
        raise ValueError(f"{ticker}: invalid volume change")

    df["Log_Volume_Ratio_20"] = np.log(volume_ratio)
    df["Log_Volume_Change_1D"] = np.log1p(volume_change)

    # No future target is calculated here.
    result = df[["Date"] + FEATURES].copy()
    result["Ticker"] = ticker

    result = result.replace(
        [np.inf, -np.inf], np.nan
    )

    result = result.dropna(
        subset=FEATURES
    ).reset_index(drop=True)

    if result.empty:
        raise ValueError(f"{ticker}: no valid feature rows")

    if result[FEATURES].isna().any().any():
        raise ValueError(f"{ticker}: missing feature values")

    if not np.isfinite(
        result[FEATURES].to_numpy(dtype=float)
    ).all():
        raise ValueError(f"{ticker}: infinite feature values")

    return result


# ============================================================
# MAIN
# ============================================================

def main():
    print("=" * 72)
    print("PROSPECTIVE FEATURE GENERATOR V1")
    print("=" * 72)

    if not HISTORICAL_V2.exists():
        raise FileNotFoundError(HISTORICAL_V2)

    if OUTPUT_FILE.exists() or MANIFEST_FILE.exists():
        raise FileExistsError(
            "Prospective output already exists. "
            "Refusing to overwrite."
        )

    historical = pd.read_csv(HISTORICAL_V2)

    required_historical = [
        "Date", "Ticker"
    ] + FEATURES

    missing = [
        column for column in required_historical
        if column not in historical.columns
    ]

    if missing:
        raise ValueError(
            f"Historical V2 is missing columns: {missing}"
        )

    historical["Date"] = pd.to_datetime(
        historical["Date"], errors="raise"
    )

    if historical.duplicated(["Ticker", "Date"]).any():
        raise ValueError("Duplicate historical ticker/date rows")

    generated_frames = []
    source_records = []

    # --------------------------------------------------------
    # BUILD FEATURES FOR EACH STOCK
    # --------------------------------------------------------

    for ticker in TICKERS:
        source_path = INPUT_DIR / f"{ticker}.NS.csv"

        if not source_path.exists():
            raise FileNotFoundError(source_path)

        raw = pd.read_csv(source_path)

        featured = build_features(raw, ticker)

        generated_frames.append(featured)

        source_records.append({
            "ticker": ticker,
            "source_file": str(source_path),
            "source_sha256": sha256_file(source_path),
            "source_rows": len(raw),
            "first_source_date": raw["Date"].min(),
            "last_source_date": raw["Date"].max(),
            "valid_feature_rows": len(featured),
            "latest_feature_date": (
                featured["Date"].max().strftime("%Y-%m-%d")
            ),
        })

        print(
            f"{ticker}: source rows={len(raw)}, "
            f"valid feature rows={len(featured)}, "
            f"latest={featured['Date'].max().date()}"
        )

    generated = pd.concat(
        generated_frames,
        ignore_index=True
    )

    generated = generated.sort_values(
        ["Date", "Ticker"]
    ).reset_index(drop=True)

    if generated.duplicated(["Ticker", "Date"]).any():
        raise ValueError("Duplicate generated ticker/date rows")

    # --------------------------------------------------------
    # VERIFY ALL HISTORICAL V2 KEYS ARE PRESENT
    # --------------------------------------------------------

    comparison = historical[
        ["Date", "Ticker"] + FEATURES
    ].merge(
        generated,
        on=["Date", "Ticker"],
        how="left",
        suffixes=("_historical", "_generated"),
        indicator=True,
        validate="one_to_one"
    )

    missing_rows = comparison[
        comparison["_merge"] != "both"
    ]

    if not missing_rows.empty:
        raise ValueError(
            f"{len(missing_rows)} historical rows missing "
            "from prospective feature calculation"
        )

    # --------------------------------------------------------
    # INDEPENDENT FEATURE VALUE PARITY CHECK
    # --------------------------------------------------------

    parity_results = []

    for feature in FEATURES:
        historical_values = comparison[
            f"{feature}_historical"
        ].to_numpy(dtype=float)

        generated_values = comparison[
            f"{feature}_generated"
        ].to_numpy(dtype=float)

        if not np.isfinite(historical_values).all():
            raise ValueError(
                f"Historical feature {feature} contains invalid values"
            )

        if not np.isfinite(generated_values).all():
            raise ValueError(
                f"Generated feature {feature} contains invalid values"
            )

        differences = np.abs(
            historical_values - generated_values
        )

        passed = np.allclose(
            historical_values,
            generated_values,
            rtol=RTOL,
            atol=ATOL
        )

        parity_results.append({
            "feature": feature,
            "passed": bool(passed),
            "max_absolute_difference": float(
                differences.max()
            ),
        })

        print(
            f"{'PASS' if passed else 'FAIL'} "
            f"{feature}: max_abs_diff="
            f"{differences.max():.12g}"
        )

        if not passed:
            raise ValueError(
                f"Feature parity failed: {feature}"
            )

    # --------------------------------------------------------
    # VERIFY LATEST DATE IS COMMON TO ALL STOCKS
    # --------------------------------------------------------

    latest_dates = (
        generated.groupby("Ticker")["Date"]
        .max()
        .to_dict()
    )

    unique_latest_dates = {
        value.strftime("%Y-%m-%d")
        for value in latest_dates.values()
    }

    if len(unique_latest_dates) != 1:
        raise ValueError(
            f"Latest dates differ across stocks: {latest_dates}"
        )

    latest_date = next(iter(unique_latest_dates))

    latest = generated[
        generated["Date"].dt.strftime("%Y-%m-%d") == latest_date
    ].copy()

    if set(latest["Ticker"]) != set(TICKERS):
        raise ValueError(
            "Latest feature output does not contain all five stocks"
        )

    if len(latest) != len(TICKERS):
        raise ValueError(
            "Expected exactly one latest row per ticker"
        )

    latest = latest[
        ["Date", "Ticker"] + FEATURES
    ].sort_values("Ticker").reset_index(drop=True)

    if latest.isna().any().any():
        raise ValueError("Latest feature output contains missing values")

    # --------------------------------------------------------
    # SAVE OUTPUTS
    # --------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=False
    )

    latest.to_csv(
        OUTPUT_FILE,
        index=False,
        float_format="%.15g"
    )

    output_hash = sha256_file(OUTPUT_FILE)

    manifest = {
        "name": "prospective_features_v1",
        "status": "FEATURES_CREATED_HISTORICAL_PARITY_PASSED",
        "prediction_date": latest_date,
        "tickers": TICKERS,
        "row_count": len(latest),
        "feature_count": len(FEATURES),
        "features": FEATURES,
        "target_calculated": False,
        "future_data_used_for_features": False,
        "historical_reference": str(HISTORICAL_V2),
        "historical_reference_sha256": sha256_file(HISTORICAL_V2),
        "historical_rows_compared": len(historical),
        "historical_feature_parity": {
            "status": "PASS",
            "relative_tolerance": RTOL,
            "absolute_tolerance": ATOL,
            "features": parity_results,
        },
        "source_files": source_records,
        "output_file": str(OUTPUT_FILE),
        "output_sha256": output_hash,
        "model_training_performed": False,
        "predictions_generated": False,
        "research_only": True,
    }

    MANIFEST_FILE.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    # --------------------------------------------------------
    # SUMMARY
    # --------------------------------------------------------

    print("\n" + "=" * 72)
    print("PROSPECTIVE FEATURE GENERATION COMPLETED")
    print("=" * 72)

    print("Prediction date:", latest_date)
    print("Tickers:", len(latest))
    print("Features:", len(FEATURES))
    print("Historical rows compared:", len(historical))
    print("Feature parity: PASS")
    print("Target calculated: NO")
    print("Model trained: NO")
    print("Predictions generated: NO")

    print("\nLATEST FEATURE ROWS:")
    print(
        latest[["Date", "Ticker"]].to_string(index=False)
    )

    print("\nOUTPUT:")
    print(OUTPUT_FILE)
    print(MANIFEST_FILE)

    print("\nOUTPUT SHA256:")
    print(output_hash)


if __name__ == "__main__":
    main()
