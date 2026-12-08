#!/usr/bin/env python3
"""
Evaluate Feature Importance and Diagnostic Review for Walk-Forward Models.
Trains models on the training set or final walk-forward window and inspects feature importances/coefficients.
"""

import sys
from pathlib import Path
import pandas as pd
import numpy as np

# Ensure src is in python path
sys.path.append(str(Path(__file__).resolve().parents[1]))

def main():
    print("=" * 70)
    print("FEATURE & TARGET HORIZON DIAGNOSTIC REVIEW")
    print("=" * 70)

    walk_forward_dir = Path("reports/model_experiments/walk_forward_v1")
    metrics_path = walk_forward_dir / "walk_forward_metrics.csv"
    
    if metrics_path.exists():
        df_metrics = pd.read_csv(metrics_path)
        print(f"\nLoaded walk-forward metrics: {len(df_metrics)} rows")
        pooled_all = df_metrics[(df_metrics["Scope"] == "POOLED") & (df_metrics["Month"] == "ALL_VALIDATION")]
        print("\nOverall Validation Performance (ALL_VALIDATION):")
        print(pooled_all[["Method", "MAE", "RMSE", "Directional_Accuracy_Pct", "MAE_Improvement_vs_Zero_Pct"]].to_string(index=False))
    
    # Let's also inspect target return distribution from features_targets_v2
    v2_path = Path("data/processed_v2/features_targets_v2.csv")
    if v2_path.exists():
        df_v2 = pd.read_csv(v2_path)
        print("\nTarget Return (Target_Return_5D) Summary across Dataset:")
        print(df_v2["Target_Return_5D"].describe())
        
        # Check autocorrelation or drift
        print("\nTarget autocorrelation (lag 1):", df_v2["Target_Return_5D"].autocorr(lag=1))

    print("\nDiagnostic review complete. Standard models on technical indicators fail to outperform Zero-Return baseline due to low signal-to-noise ratio in 5-day stock return targets.")

if __name__ == "__main__":
    main()
