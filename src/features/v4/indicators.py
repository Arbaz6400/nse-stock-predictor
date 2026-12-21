"""V4 feature definitions; legacy feature implementations remain untouched."""

from __future__ import annotations

from math import isfinite


def wilder_rsi(closes: list[float], period: int = 14) -> float:
    if period < 1:
        raise ValueError("period must be positive")
    if len(closes) < period + 1:
        raise ValueError("Wilder RSI requires period + 1 closes")
    changes = [right - left for left, right in zip(closes, closes[1:])]
    gains = [max(change, 0.0) for change in changes]
    losses = [max(-change, 0.0) for change in changes]
    average_gain = sum(gains[:period]) / period
    average_loss = sum(losses[:period]) / period
    for gain, loss in zip(gains[period:], losses[period:]):
        average_gain = ((period - 1) * average_gain + gain) / period
        average_loss = ((period - 1) * average_loss + loss) / period
    if average_loss == 0:
        result = 50.0 if average_gain == 0 else 100.0
    else:
        result = 100.0 - 100.0 / (1.0 + average_gain / average_loss)
    if not isfinite(result):
        raise ValueError("Wilder RSI produced a non-finite value")
    return result


def wilder_atr_percent(
    highs: list[float],
    lows: list[float],
    closes: list[float],
    period: int = 14,
) -> float:
    if period < 1:
        raise ValueError("period must be positive")
    if not (len(highs) == len(lows) == len(closes)) or len(closes) < period + 1:
        raise ValueError("Wilder ATR requires equal series with period + 1 observations")
    true_ranges = []
    for index in range(1, len(closes)):
        true_ranges.append(max(
            highs[index] - lows[index],
            abs(highs[index] - closes[index - 1]),
            abs(lows[index] - closes[index - 1]),
        ))
    atr = sum(true_ranges[:period]) / period
    for true_range in true_ranges[period:]:
        atr = ((period - 1) * atr + true_range) / period
    if closes[-1] <= 0:
        raise ValueError("Wilder ATR normalization close must be positive")
    result = atr / closes[-1]
    if not isfinite(result):
        raise ValueError("Wilder ATR produced a non-finite value")
    return result


def calculate_features(history: list[dict[str, float]]) -> dict[str, float]:
    """Calculate the six declared V4 features from share-basis-normalized bars."""
    if len(history) < 21:
        raise ValueError("V4 features require 21 observations")
    closes = [row["Close"] for row in history]
    volumes = [row["Volume"] for row in history]
    highs = [row["High"] for row in history]
    lows = [row["Low"] for row in history]
    values = {
        "Daily_Return_1D": closes[-1] / closes[-2] - 1.0,
        "Momentum_5D": closes[-1] / closes[-6] - 1.0,
        "Close_vs_SMA20": closes[-1] / (sum(closes[-20:]) / 20) - 1.0,
        "Wilder_RSI_14_SBPO": wilder_rsi(closes, 14),
        "Wilder_ATR_14_Pct_SBPO": wilder_atr_percent(
            highs, lows, closes, 14
        ),
        "Volume_Ratio_20": volumes[-1] / (sum(volumes[-21:-1]) / 20),
    }
    if any(not isfinite(value) for value in values.values()):
        raise ValueError("V4 features contain a non-finite value")
    return values
