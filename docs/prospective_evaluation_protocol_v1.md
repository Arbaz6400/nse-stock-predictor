# Prospective Evaluation Protocol V1

Status: DRAFT_PENDING_REVIEW
Protocol version: 1.0
Research purpose: Five-trading-session stock return prediction

## 1. Objective

Evaluate whether candidate machine-learning models can improve
five-session-ahead return prediction compared with simple baselines.

This is research only. No investment recommendations, BUY/SELL
signals, or profitability claims are permitted.

## 2. Prediction target

Target:

Adj Close[t+5] / Adj Close[t] - 1

The horizon is five subsequent trading observations for the same stock.

The prediction anchor is the verified market close on the prediction date.

The target outcome is considered mature only after the fifth subsequent
trading session has closed and the required market data is verified.

## 3. Prediction timing

Predictions must be generated after the relevant market close.

The prediction date, generation timestamp, source-data checksums,
feature-data checksum, code commit, model configuration, and training
data cutoff must be recorded.

A prediction must be recorded before its outcome is known.

No historical prediction may be backdated or represented as a
prospective forecast.

## 4. Training-data eligibility

For a prediction made after the close on date D:

Only training observations satisfying:

Target_End_Date <= D

are eligible, provided the corresponding market data and target
are verified as available by the prediction generation time.

No immature target may enter training.

The target data must also have been available and verified before
the prediction generation timestamp. A target ending on date D is
not automatically eligible merely because its end date is D.

Exclude ITC from primary training while its demerger adjustment
methodology remains unresolved.

The training cutoff, eligible row count, ticker counts, and latest
target end date must be recorded for every prediction batch.

## 5. Baselines

Every evaluation must include:

1. Zero_Return: predicted return is zero.
2. Training_Mean: mean target return from eligible training data.
3. Training_Median: median target return from eligible training data.

## 6. Candidate models

The initial candidates are:

1. Ridge regression:
   alpha=10.0

2. Random Forest:
   n_estimators=400
   max_depth=None
   min_samples_leaf=10
   max_features=0.8
   random_state=42

3. HistGradientBoosting:
   max_iter=200
   learning_rate=0.05
   max_leaf_nodes=15
   min_samples_leaf=20
   l2_regularization=1.0
   random_state=42

Use the V2 feature definitions and exact feature order from the validated prospective feature generator and V2 dataset.

For Ridge regression, use StandardScaler within a scikit-learn
Pipeline. Fit the scaler exclusively on the eligible training data
for each prediction date. Never fit preprocessing on validation,
prospective, or future observations.

Tree-based models do not require feature standardisation.

Fail the prediction batch if required features contain missing or
infinite values. Do not silently impute missing values.

Refit all candidate models using only eligible non-ITC historical
training observations.

Do not reuse models trained with ITC for primary prospective scoring.

Do not tune model hyperparameters using prospective outcomes.

## 7. ITC treatment

ITC's demerger adjustment methodology remains unresolved.

Until independently resolved:

- Retain ITC feature data for research.
- Exclude ITC from primary model training.
- Exclude ITC from primary performance scoring.
- Report ITC separately as exploratory evidence.
- Do not claim that ITC historical results are fully comparable.

## 8. Primary and secondary metrics

Primary metric:

- Date-balanced Mean Absolute Error (MAE).
- For each prediction date, calculate the mean absolute error
  across all eligible stocks.
- Calculate the overall MAE as the arithmetic mean of these
  date-level MAE values.
- Apply the same date-balanced calculation to every candidate
  model and baseline.

Secondary metrics:

- Date-balanced Root Mean Squared Error (RMSE).
- For each prediction date, calculate the square root of the
  mean squared error across all eligible stocks.
- Calculate overall RMSE as the arithmetic mean of these
  date-level RMSE values.
- Directional accuracy.
- Mean prediction error (bias).
- Results by ticker.
- Results by prediction date.

Compare candidate models against Zero_Return.

Training mean and median remain additional baselines.

## 9. Statistical comparison

Use paired moving-block bootstrap comparisons against Zero_Return.

The comparison unit is the prediction date. Retain all eligible
stock observations for each sampled date together. This preserves
cross-sectional dependence between stocks.

Initial methodology:

- Block length: 20 consecutive trading dates.
- Replications: 5,000.
- Random seed: 20261208.
- Confidence interval: 95%.
- Use identical sampled date blocks for all candidate models and
  Zero_Return.
- Select valid starting positions for consecutive 20-date blocks
  uniformly with replacement.
- Concatenate sampled blocks until the original number of prediction
  dates is reached, then truncate to that number. Do not wrap blocks
  across the end of the date series.
- Calculate each date's paired MAE difference as the mean across
  eligible stocks of candidate absolute error minus Zero_Return
  absolute error.
- Calculate the overall MAE difference as the mean of these
  date-level differences.
- Negative differences indicate improvement.
- Test the one-sided hypothesis that the candidate model has
  lower MAE than Zero_Return.
- For each bootstrap replication, calculate the resampled mean
  paired difference.
- Construct the null-centred bootstrap distribution by subtracting
  the observed mean paired difference from each bootstrap replicate.
- Calculate the one-sided p-value as:
  (1 + number of null-centred replicates less than or equal to
  the observed mean paired difference) / (replications + 1).
- Apply Holm-Bonferroni correction to the three candidate-model
  comparison p-values.
- Report unadjusted and Holm-adjusted p-values.
- Report percentile 95% bootstrap confidence intervals for the
  paired MAE differences as descriptive uncertainty, not as
  family-wise adjusted confidence intervals.
- Preserve the bootstrap implementation, random seed, sampled-date
  methodology, and complete statistical results for independent
  audit.

## 10. Evaluation duration

At 60 matured prediction dates:

- Perform an interim monitoring review.
- Do not declare a model successful solely from this review.

Formal evaluation requires at least 250 distinct matured prediction
dates, with at least four eligible non-ITC stocks represented.

This is a minimum observation requirement, not proof of statistical
power or automatic model acceptance.

Longer observation is required if confidence intervals remain
inconclusive or market regimes are insufficiently represented.

## 11. Model acceptance

A candidate cannot be accepted merely because it has positive
directional accuracy or performs well over a short period.

For primary acceptance:

- MAE must improve against Zero_Return.
- The Holm-adjusted p-value for the paired MAE comparison must
  be below 0.05.
- The estimated paired MAE difference must be negative.
- Report the 95% bootstrap confidence interval as descriptive
  uncertainty, not as a family-wise adjusted interval.
- RMSE, prediction bias, and ticker-level stability must be reviewed.
- Results must use only prospective predictions recorded before
  their outcomes were known.

If these conditions are not met, the model remains unaccepted.

## 12. Data and audit controls

- Preserve original source data.
- Record SHA256 checksums.
- Never overwrite prediction records.
- Never modify historical evaluation results to improve performance.
- Record code commit and model configuration.
- Record data exclusions and corporate-action limitations.
- Preserve the source data and checksums used to calculate every
  matured outcome.
- Record any subsequent source-data revisions separately.
- Keep prospective outcomes separate from training until mature.
- Retrain candidate models daily using an expanding training
  window containing all eligible, verified, matured historical
  observations available before the prediction generation time.
- Record model configuration, training cutoff, and model artifact
  checksum for each prediction batch.

## 13. Current research status

Historical experiments have not demonstrated a reliable improvement
over the zero-return baseline.

No model is currently accepted.

The December 7, 2026 feature artifact passed historical feature parity,
but it is not a prospective prediction.

The first prospective prediction must use a newly verified market
close after this protocol is approved and frozen.

## 14. Approval

Status remains DRAFT_PENDING_REVIEW until the project owner
approves the rules and the final protocol is committed.
