# Walk-Forward Historical Decision Record V1

Created (UTC): 2026-12-08T15:21:54.962886+00:00

## Decision

**No tested machine-learning model demonstrated a reliable improvement over the zero-return baseline in this historical walk-forward evaluation.**

This is a research finding for the tested configurations and evaluation period. It is not proof that machine learning cannot work.

## Evaluation protocol

- Period: August 2025 to April 2026
- Prediction dates: 150
- Stocks: HDFCBANK, INFY, ITC, RELIANCE, TCS
- Predictions: 750 per method
- Expanding monthly training window
- Validation labels admitted only when `Target_End_Date < first_prediction_date`
- Historical test rows used: 0
- Bootstrap: paired circular date-block bootstrap
- Block length: 20 trading dates
- Repetitions: 5,000

## Pooled walk-forward metrics

| Method | MAE | RMSE | Direction accuracy |
|---|---:|---:|---:|
| Zero_Return | 0.022952 | 0.031630 | N/A |
| Training_Mean | 0.023257 | 0.032054 | 46.05% |
| Training_Median | 0.023237 | 0.032070 | 46.05% |
| Ridge | 0.023682 | 0.032664 | 45.25% |
| RandomForest | 0.024544 | 0.033507 | 49.00% |
| HistGradientBoosting | 0.025385 | 0.034568 | 49.40% |

## Paired block-bootstrap results

Positive MAE improvement means better than zero-return. Negative means worse.

| Method | MAE improvement | 95% CI | Interpretation |
|---|---:|---:|---|
| HistGradientBoosting | -10.60% | [-15.13%, -6.03%] | WORSE_THAN_ZERO_RETURN |
| RandomForest | -6.94% | [-11.22%, -2.85%] | WORSE_THAN_ZERO_RETURN |
| Ridge | -3.18% | [-6.36%, +0.83%] | NO_CLEAR_DIFFERENCE |
| Training_Mean | -1.33% | [-2.74%, +0.35%] | NO_CLEAR_DIFFERENCE |
| Training_Median | -1.24% | [-2.92%, +0.88%] | NO_CLEAR_DIFFERENCE |

## Model decisions

- **Zero_Return:** retain as the reference baseline.
- **Training_Mean:** no demonstrated improvement.
- **Training_Median:** no demonstrated improvement.
- **Ridge:** no demonstrated MAE improvement; its RMSE difference interval is above zero.
- **RandomForest:** reject this configuration for this evaluation; both MAE and RMSE are worse.
- **HistGradientBoosting:** reject this configuration for this evaluation; both MAE and RMSE are worse.

## Important limitations

- The validation period has been inspected repeatedly. It is not an untouched prospective test.
- Bootstrap intervals are exploratory; no multiple-comparison correction was applied across the five model comparisons.
- Findings apply only to these five stocks, features, model configurations and this evaluation period.
- An interval crossing zero does not prove equivalence.
- These findings do not establish that all ML approaches fail.
- No BUY/SELL signal or profitability claim is supported.

## Next phase

**Prospective forward validation design — not started.**

Freeze the research pipeline and model-selection decisions before collecting future predictions. Score predictions only after their five-session target periods have fully matured.

## Evidence integrity

The JSON decision record contains SHA-256 checksums and file sizes for every input evidence file used to create this record.

This record documents a historical research decision. It does not alter source data, feature datasets, predictions, or model artifacts.
