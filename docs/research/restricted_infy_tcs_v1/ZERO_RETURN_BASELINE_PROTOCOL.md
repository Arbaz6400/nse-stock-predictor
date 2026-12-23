# ZERO_RETURN_BASELINE_PROTOCOL.md

**Audit Date:** 2026-12-23  
**Project:** Zero-Return Baseline Protocol & Acceptance Criteria (PRQ-03 Resolution)  

---

## Protocol & Acceptance Criteria
1. **Definition:** The zero-return baseline predicts a forward return of exactly 0.0 for all test observations.
2. **Evaluation Metrics:** Mean Squared Error (MSE), Mean Absolute Error (MAE), and out-of-sample Information Coefficient (IC) must be evaluated against this null model.
3. **Acceptance Threshold:** Any candidate model (linear or tree-based) must significantly outperform the zero-return baseline on out-of-sample validation splits after accounting for a 5 bps transaction cost hurdle.
