from pathlib import Path
import json
import hashlib
import numpy as np
import pandas as pd

ROOT = Path(".")
INPUT = ROOT / "reports/model_experiments/walk_forward_v1/walk_forward_predictions.csv"
OUTPUT = ROOT / "reports/model_experiments/walk_forward_audit_v1"

EXPECTED_METHODS = [
    "Zero_Return", "Training_Mean", "Training_Median",
    "Ridge", "RandomForest", "HistGradientBoosting"
]
KEYS = ["Date", "Ticker", "Target_End_Date", "Month"]
REQUIRED = KEYS + ["Method", "Target_Return_5D", "Predicted_Return", "Actual_Return"]

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def calculate_metrics(group):
    actual = group["Actual_Return"].to_numpy(dtype=float)
    predicted = group["Predicted_Return"].to_numpy(dtype=float)
    errors = predicted - actual
    mae = np.mean(np.abs(errors))
    rmse = np.sqrt(np.mean(errors ** 2))
    bias = np.mean(errors)
    eligible = (actual != 0) & (predicted != 0)
    direction_accuracy = np.mean(np.sign(actual[eligible]) == np.sign(predicted[eligible])) * 100 if eligible.sum() else np.nan
    actual_nonzero = actual != 0
    coverage = eligible.sum() / actual_nonzero.sum() * 100 if actual_nonzero.sum() else np.nan
    return {
        "Rows": len(group), "MAE": mae, "RMSE": rmse, "Bias": bias,
        "Directional_Accuracy_Pct": direction_accuracy,
        "Directional_Coverage_Pct": coverage,
        "Directional_Sample_Count": int(eligible.sum())
    }

def main():
    print("=" * 78)
    print("INDEPENDENT WALK-FORWARD PREDICTION AUDIT V1")
    print("=" * 78)
    if not INPUT.exists():
        raise FileNotFoundError(INPUT)
    if OUTPUT.exists():
        raise FileExistsError(f"Output already exists: {OUTPUT}")
    
    df = pd.read_csv(INPUT)
    missing = sorted(set(REQUIRED) - set(df.columns))
    if missing:
        raise ValueError(f"Missing required columns: {missing}")
    
    for col in ["Target_Return_5D", "Predicted_Return", "Actual_Return"]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    if df[REQUIRED].isna().any().any():
        raise ValueError("Missing values found.")
    if not np.isfinite(df[["Target_Return_5D", "Predicted_Return", "Actual_Return"]].to_numpy(dtype=float)).all():
        raise ValueError("Non-finite values found.")
    
    df["Date"] = pd.to_datetime(df["Date"])
    df["Target_End_Date"] = pd.to_datetime(df["Target_End_Date"])
    
    methods = set(df["Method"].unique())
    if methods != set(EXPECTED_METHODS):
        raise ValueError(f"Unexpected methods: {methods}")
    if len(df) != 750 * len(EXPECTED_METHODS):
        raise ValueError(f"Expected {750 * len(EXPECTED_METHODS)} rows, got {len(df)}")
    if df.duplicated(KEYS + ["Method"]).any():
        raise ValueError("Duplicate prediction keys found.")
    
    reference = None
    for method in EXPECTED_METHODS:
        subset = df[df["Method"] == method].sort_values(KEYS).reset_index(drop=True)
        comp = subset[KEYS + ["Target_Return_5D", "Actual_Return"]].copy()
        if reference is None:
            reference = comp
        elif not reference.equals(comp):
            raise ValueError(f"Parity failed for method: {method}")
    print("PARITY CHECK: PASS")
    
    zero = df[df["Method"] == "Zero_Return"]
    if not np.allclose(zero["Predicted_Return"], 0.0):
        raise ValueError("Zero_Return non-zero predictions.")
    print("Zero_Return check: PASS")
    
    results = []
    group_defs = [
        ("POOLED", ["Method"]),
        ("TICKER", ["Ticker", "Method"]),
        ("MONTH", ["Month", "Method"]),
        ("TICKER_MONTH", ["Ticker", "Month", "Method"])
    ]
    for scope, cols in group_defs:
        for keys, group in df.groupby(cols, sort=True):
            if not isinstance(keys, tuple):
                keys = (keys,)
            row = {"Scope": scope}
            for col, val in zip(cols, keys):
                if col != "Method":
                    row[col] = val
            row["Method"] = group["Method"].iloc[0]
            row.update(calculate_metrics(group))
            results.append(row)
            
    metrics = pd.DataFrame(results)
    comp_keys = [c for c in ["Scope", "Ticker", "Month"] if c in metrics.columns]
    baseline = metrics[metrics["Method"] == "Zero_Return"][comp_keys + ["MAE", "RMSE"]].rename(
        columns={"MAE": "Zero_Return_MAE", "RMSE": "Zero_Return_RMSE"}
    )
    metrics = metrics.merge(baseline, on=comp_keys, how="left", validate="many_to_one")
    metrics["MAE_Improvement_vs_Zero_Pct"] = (metrics["Zero_Return_MAE"] - metrics["MAE"]) / metrics["Zero_Return_MAE"] * 100
    metrics["RMSE_Change_vs_Zero_Pct"] = (metrics["RMSE"] - metrics["Zero_Return_RMSE"]) / metrics["Zero_Return_RMSE"] * 100
    
    OUTPUT.mkdir(parents=True)
    metrics.to_csv(OUTPUT / "independent_metrics.csv", index=False, float_format="%.10f")
    
    pooled = metrics[metrics["Scope"] == "POOLED"].copy()
    ticker = metrics[metrics["Scope"] == "TICKER"].copy()
    monthly = metrics[metrics["Scope"] == "MONTH"].copy()
    ticker_month = metrics[metrics["Scope"] == "TICKER_MONTH"].copy()
    
    pooled.to_csv(OUTPUT / "pooled_comparison.csv", index=False)
    ticker.to_csv(OUTPUT / "ticker_comparison.csv", index=False)
    monthly.to_csv(OUTPUT / "monthly_comparison.csv", index=False)
    ticker_month.to_csv(OUTPUT / "ticker_month_comparison.csv", index=False)
    
    manifest = {
        "experiment": "independent_walk_forward_prediction_audit_v1",
        "input_file": str(INPUT), "input_sha256": sha256(INPUT),
        "input_rows": len(df), "methods": EXPECTED_METHODS,
        "unique_tickers": sorted(df["Ticker"].unique().tolist()),
        "unique_months": sorted(df["Month"].unique().tolist()),
        "parity_check": "PASS", "zero_return_check": "PASS",
        "historical_test_used": False, "metrics_recomputed_from_predictions": True
    }
    with open(OUTPUT / "audit_manifest.json", "w") as f:
        json.dump(manifest, f, indent=2)
        
    print("\nPOOLED RESULTS:")
    print(pooled[["Method", "Rows", "MAE", "RMSE", "Directional_Accuracy_Pct", "MAE_Improvement_vs_Zero_Pct"]].to_string(index=False))
    print("\nAUDIT SUMMARY: PASS")

if __name__ == "__main__":
    main()
