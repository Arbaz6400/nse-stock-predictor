# FIRST_EXPERIMENT_EXECUTION_PLAN.md

**Date:** 2026-12-23  

---

## Execution Sequence for First Model Experiment
1. **Immutable Manifest:** Generate SHA-256 hashes and file manifests for .
2. **Dataset Integrity Check:** Run read-only verification of session coverage and rolling features.
3. **Zero-Return Baseline:** Execute baseline script to establish null model performance.
4. **Regularized Linear Benchmark:** Train Ridge/Lasso regression with walk-forward cross-validation.
5. **Tree-Based Benchmark:** Train LightGBM/XGBoost with hyperparameter bounds.
6. **Walk-Forward Evaluation:** Measure out-of-sample Sharpe ratio, Information Coefficient, and drawdown.
7. **Transaction-Cost Sensitivity:** Simulate performance under 5 bps and 10 bps fee hurdles.
