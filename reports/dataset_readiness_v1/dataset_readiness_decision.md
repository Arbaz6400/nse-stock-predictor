# Dataset Readiness Decision — V1

## Decision

**DATASET CONSTRUCTION VALIDATED — PROSPECTIVE VALIDATION REQUIRED**

This is a research-only dataset readiness decision. It is not a declaration
that the model predicts stock returns reliably or is ready for production.

## Dataset scope

- Stocks: HDFCBANK, INFY, ITC, RELIANCE, TCS
- Rows: 5,150
- Features: 21
- Target: five-session adjusted-close return
- Prediction dates: 2022-09-23 through 2026-11-30
- Latest target end date: 2026-12-07

## Readiness findings

| Area | Result |
|---|---|
| Source structural validation | PASS |
| NSE price and volume verification | PASS, documented exceptions retained |
| Corporate-action review | PASS, ITC demerger limitation remains |
| Feature formula audit | PASS |
| Target alignment and maturity | PASS |
| Future perturbation test | PASS, 25/25 |
| Chronological split completeness | PASS |
| Predictive performance | NOT ESTABLISHED |
| Production readiness | NOT READY |

## Chronological split

| Partition | Rows |
|---|---:|
| Training | 3,575 |
| Embargo before validation | 25 |
| Validation | 750 |
| Embargo before historical test | 25 |
| Historical test | 775 |

The independent completeness audit verifies exact embargo membership,
consistent date assignments across all five stocks, and target maturity
before each subsequent partition.

The historical test is not pristine and must not be reused for model
selection.

## Corporate-action limitation

The ITC demerger methodology remains unresolved. Five target windows
crossing the demerger were excluded. The reviewed December 2026 NSE
announcements did not indicate a mechanical OHLC adjustment requirement,
but the targeted announcement review is not a guarantee of complete
corporate-action capture.

## Historical model findings

The zero-return baseline remains the primary reference. The tested
Random Forest and HistGradientBoosting configurations performed worse
than zero return on the historical walk-forward evaluation. Ridge,
training mean, and training median did not demonstrate clear improvement.

These results do not establish that all machine-learning approaches
are ineffective. They do establish that the tested configurations
have not demonstrated useful predictive improvement.

## Required next phase

Prospective forward validation must use frozen feature definitions,
model-selection decisions, and prediction procedures. Predictions must
be recorded before their five-session target outcomes are known and
evaluated only after those targets mature.

## Explicit restrictions

- No BUY/SELL signal.
- No profitability claim.
- No production-readiness claim.
- No further model selection using the inspected historical validation
  or historical test periods.
- Preserve the frozen research snapshot and existing experiment records.

## Reproducibility

See `dataset_readiness_decision.json`, `split_completeness_audit.json`,
and `dataset_readiness_manifest.json` for machine-readable details and
SHA-256 evidence checksums.
