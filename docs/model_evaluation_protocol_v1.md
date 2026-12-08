# Model Evaluation Protocol V1

Status: PRE-TRAINING RESEARCH RULES
Created: 2026-12-08

## Objective

Develop a genuinely reliable five-trading-session NSE stock
return prediction system.

Research only. No live BUY/SELL signals.

## Target

Target_Return_5D =
Adj_Close(t+5 trading sessions) / Adj_Close(t) - 1

Prediction is generated after market close.

## Primary benchmark

Zero-return forecast.

## Directional benchmark

Training-only majority direction, calculated separately
for each stock.

Current majority direction: UP for all five stocks.

## Acceptance gates

1. Validation pooled MAE must improve by at least 5%
   relative to the zero-return baseline.

2. MAE must improve on at least four of five stocks.

3. Validation pooled RMSE must not deteriorate by more
   than 2% relative to zero-return baseline.

4. Directional accuracy must exceed the 46.32%
   validation majority-direction baseline by at least
   3 percentage points.

5. Paired 95% date-block-bootstrap confidence interval
   for MAE improvement must exclude zero.
   Use 20-trading-session blocks and preserve all
   stocks within each date block.

6. Report MAE, RMSE, bias and directional accuracy
   both pooled and separately for each stock.

## Data separation

- Training data: model fitting.
- Validation data: model selection and tuning.
- Historical test: exploratory only; already examined.
- Future prospective data: final untouched evaluation.

## Prospective validation

Generate and timestamp predictions after market close.
Do not modify predictions retrospectively.
Evaluate each prediction after five trading sessions.
Do not tune the model using prospective results.

## Reliability rule

Passing historical criteria does not establish
profitability or reliability.

No live signals until prospective validation
also supports the model's performance.

## Current status

Baseline evaluation completed.
No machine-learning model trained.
Research remains in progress.