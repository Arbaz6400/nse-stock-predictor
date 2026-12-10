# Prediction Ledger Schema V1

Status: APPROVED
Schema version: 1.0
Research purpose: Five-trading-session stock return prediction

## 1. Objective

Define an immutable, auditable record of every prospective prediction
batch, individual prediction, and subsequently verified outcome.

The ledger is research evidence only. It does not generate trading
signals or establish profitability.

The ledger must preserve the exact information needed to reproduce
and independently audit each prediction.

## 2. Directory structure

data/prospective_v1/ledger_v1/
    batches/
        <batch_id>/
            batch.json
            predictions.csv
            training_evidence.json
            checksums.json
            audit_report.json
    publications/
        <batch_id>.json
    verification_reports/
        <batch_id>.json
    outcomes/
        <batch_id>/
            <prediction_id>.json
    amendments/
        <amendment_id>.json
    ledger_index.json

Original batch files must never be overwritten.

Outcome records are stored separately from original prediction
batches. Adding an outcome must not modify the original batch.

The index is a rebuildable convenience file. Individual batch
records and their verified checksums are authoritative.

## 3. Identifiers and conventions

- Schema version: 1.0.
- Feature version: V2.
- Protocol: prospective_evaluation_protocol_v1.
- Timezone: Asia/Kolkata.
- Timestamps: ISO 8601 with explicit timezone offset.
- Returns: decimal fractions, not percentages.
- Dates: ISO 8601 YYYY-MM-DD.
- Identifiers: UUID version 4.
- Hash algorithm: SHA-256.
- Text encoding: UTF-8.
- CSV delimiter: comma.
- CSV line endings: LF.

A return of 0.0125 represents 1.25%.

Ticker values must use canonical NSE symbols.

## 4. Batch manifest: batch.json

Exactly one final manifest per published prediction batch.

A batch must be assembled and validated in a temporary staging
directory. The manifest is written with its final status only after
validation has completed.

Allowed batch_status values:

- VALIDATED
- REJECTED

CREATED is a temporary internal staging state and must never be
published as a batch status.

Required fields:

- schema_version: string
- batch_id: UUID string
- batch_status: VALIDATED or REJECTED
- rejection_reasons: array; empty for VALIDATED batches
- prediction_date: ISO date
- generated_at: timezone-aware timestamp
- timezone: Asia/Kolkata
- protocol_version: string
- protocol_sha256: SHA-256 of the frozen protocol file
- git_commit: full Git commit hash of the code used
- feature_version: V2
- feature_columns: ordered array of the exact 21 feature names
- feature_file: relative path to the feature input
- feature_file_sha256: SHA-256
- source_data_checksums: array of ticker, source path and SHA-256
- nse_verification_status: verification status
- nse_verification_evidence: references to supporting evidence
- training_cutoff: latest eligible target end date
- training_data_sha256: deterministic fingerprint of eligible
  training observations
- training_evidence_file: relative path to the exact training
  eligibility evidence record
- training_evidence_sha256: SHA-256 of that evidence record
- training_row_counts: eligible rows by ticker
- training_tickers: exact list of tickers used for training
- model_configurations: complete candidate model parameters
- software_versions: Python, pandas, NumPy and scikit-learn versions
- prediction_count: integer
- evaluation_tickers: tickers eligible for primary evaluation

The manifest must distinguish the prediction anchor date from the
actual generation timestamp.

Training evidence must identify the exact eligible observation set.
For every training observation it must record:

- ticker
- prediction date
- target end date
- target maturity status
- verification status
- evidence reference for source verification
- evidence that the observation and verified label were available
  before generated_at

The evidence record must use deterministic serialization and stable
row and column ordering. Its SHA-256 must be recorded in the manifest.

The training-data fingerprint must be calculated from the exact
eligible observations, with documented deterministic serialization
and stable row and column ordering.

No training observation may be included unless its target was
matured, verified and available before generated_at.

A rejected batch must include explicit rejection reasons and must
not be used for prospective performance evaluation.
## 5. Prediction records: predictions.csv

One row per ticker and prediction method.

Required columns:

- prediction_id
- batch_id
- prediction_date
- ticker
- method
- predicted_return_5d
- prediction_status
- evaluation_group
- feature_row_sha256
- training_data_sha256
- model_artifact_path
- model_artifact_sha256

For fitted models, model_artifact_path must identify the exact
serialized estimator artifact whose SHA-256 is recorded.
For baselines without a fitted estimator, both artifact fields
must use the documented null representation.

Allowed methods:

- Zero_Return
- Training_Mean
- Training_Median
- Ridge
- Random_Forest
- HistGradientBoosting

Allowed prediction_status values:

- VALID
- REJECTED

Allowed evaluation_group values:

- PRIMARY
- EXPLORATORY

For the initial five-stock universe:

- HDFCBANK, INFY, RELIANCE and TCS are primary candidates.
- ITC is exploratory only while its demerger adjustment issue
  remains unresolved.
- Each primary ticker must have exactly one prediction for each
  of the six methods.
- A complete primary batch therefore contains 24 predictions.
- ITC may have six additional exploratory predictions.

Model artifact hashes must identify the exact fitted estimator
used for that batch. Baselines must use an explicit documented
representation when no fitted estimator artifact exists.

Feature-row hashes must use a documented canonical serialization
of the ticker's date and ordered feature values.

## 6. Checksums: checksums.json

The checksum manifest is created as the final file in the staged
batch publication process.

It must cover:

- batch.json
- predictions.csv
- audit_report.json
- source files or immutable source evidence files included in the
  package
- feature input or an immutable reference with its verified hash
- protocol file or an immutable reference with its verified hash
- training eligibility evidence
- training-data fingerprint evidence
- model artifacts, where applicable

Each entry must contain:

- relative_path
- sha256
- file_size_bytes

The checksum manifest must not contain its own checksum.

Publication sequence:

1. Create a temporary staging directory.
2. Assemble batch.json with its final VALIDATED or REJECTED status,
   predictions.csv, required evidence and model artifacts.
3. Run independent validation against the staged contents.
4. Write audit_report.json with the audit result, checks performed,
   failures and references to the staged batch.
5. Generate checksums.json covering all required package files,
   including audit_report.json, but excluding checksums.json itself.
6. Independently recalculate and verify every checksum entry.
7. Publish the completed staging directory atomically under its
   permanent batch_id directory.
8. Commit the published batch and its evidence to Git so the
   checksum manifest itself is protected by repository history.

If any step fails, do not publish the batch as VALIDATED. Preserve
the failed staging evidence separately as a rejected batch or
validation failure record.

No published batch file may be modified. Corrections require a
separate batch or an append-only amendment.

The package root digest is the SHA-256 of checksums.json.

After independent checksum verification, create a separate
Git-tracked publication receipt at:

publications/<batch_id>.json

The receipt must contain:

- schema_version
- batch_id
- package_root_sha256
- checksum_verification_status
- checksum_verification_timestamp
- verification_tool_version
- verification_report_path: relative path to the separate
  verification report
- verification_report_sha256
- publication_status
- publication_timestamp

The receipt must be outside the immutable batch package and
must not be included in checksums.json.

The receipt records the post-checksum verification result.
The audit_report.json records the earlier independent content
and protocol audit. These are distinct verification stages.

The separate verification report must be written to
verification_reports/<batch_id>.json. It must record the package
root digest, every checksum verification result, the verification
tool version, timestamp and any failures.

The verification report is outside the immutable batch package.
Its SHA-256 is recorded in the publication receipt. The report
must not be included in checksums.json.

The publication receipt and verification report must both be
committed to Git after the batch package has been published.
The receipt must reference the exact verification report hash.

Do not attempt a self-referential checksum.
## 7. Outcome records

Location:

outcomes/<batch_id>/<prediction_id>.json

Outcome records are created separately after maturity.

Required fields:

- schema_version
- outcome_id
- prediction_id
- batch_id
- ticker
- prediction_date
- outcome_status
- source_data_checksums
- nse_verification_status
- verification_evidence
- verified_at

Conditional fields:

- actual_target_end_date: required for MATURED; null for REJECTED
- actual_return_5d: required for MATURED; null for REJECTED
- rejection_reason: required for REJECTED; null for MATURED

Allowed outcome_status values:

- MATURED
- REJECTED

An outcome must not be created as MATURED until the fifth subsequent
trading session has closed and its required market data has been
verified.

The actual return must use the frozen protocol target definition:

Adj Close[t+5] / Adj Close[t] - 1

The actual target end date must be verified against the trading
observations for that ticker.

A REJECTED outcome must include a specific rejection_reason and
supporting verification evidence. It must not be assigned an
invented actual return or target end date.

An outcome must reference exactly one existing prediction. Each
prediction may have at most one authoritative outcome record.
Corrections to an existing outcome must use append-only amendments.

No outcome may change the original prediction.

Missing outcome records mean that the outcome is still pending.
A pending record must not be fabricated.
## 8. Amendments

Corrections must never silently overwrite existing records.

Each amendment must contain:

- amendment_id
- target_record_type
- target_record_id
- created_at
- reason
- previous_record_sha256
- replacement_or_correction_data
- replacement_record_sha256
- supporting_evidence
- authorizing_git_commit
- amendment_sequence

Each amendment must reference the exact preceding record hash.
The replacement_record_sha256 must be independently recalculated
from the canonical replacement record.

Amendments must be append-only and independently auditable.
Conflicting amendments against the same previous hash must be
rejected for manual resolution; they must not silently establish
multiple authoritative replacement records.

An amendment does not erase the original record.

## 9. Batch completeness and validity

A batch may be published as VALIDATED only when all of the following
conditions pass:

- The prediction date is a verified NSE trading session.
- The batch was generated after the relevant market close.
- All source files and feature inputs have verified checksums.
- The feature version and exact feature order match V2.
- All required features are finite and non-missing.
- Training observations satisfy the frozen protocol.
- The exact training observation set has a complete eligibility
  evidence record and matching fingerprint.
- Every training target was matured, verified and available before
  generated_at.
- ITC is excluded from primary training.
- All required model configurations match the protocol.
- All primary tickers have all six required methods.
- Prediction identifiers are unique.
- Each ticker-method combination is unique.
- All predictions are finite decimal returns.
- All prediction records reference the correct batch.
- The prediction file checksum is verified.
- The independent audit has passed all mandatory checks.

Validation occurs in a temporary staging directory. The final
batch.json is written only after the validation result is known.
It must contain VALIDATED if all required checks pass, otherwise
REJECTED with explicit rejection reasons.

A rejected batch must be preserved for audit and must not be
included in prospective performance evaluation.

Once published, batch files are immutable. A published batch must
never be changed from REJECTED to VALIDATED by editing its manifest.
A later corrected attempt requires a new batch_id and a new batch.

The published directory must be committed to Git. Any later
correction must preserve the original batch and use a separate
append-only amendment or replacement batch.
## 10. Independent audit requirements

The independent audit must verify:

1. Schema versions and required fields.
2. Batch identifier uniqueness.
3. Prediction identifier uniqueness.
4. Referential integrity between batch and predictions.
5. Referential integrity between predictions and outcomes.
6. Exactly one prediction per primary ticker and method.
7. Correct primary and exploratory classification.
8. ITC exclusion from primary training and scoring.
9. Feature count, names and order.
10. Feature-row checksum correctness.
11. Source-data checksum correctness.
12. Protocol checksum correctness.
13. Training-data fingerprint correctness.
14. Training eligibility and target maturity.
15. Prediction timestamp and market-close ordering.
16. Prediction numerical validity.
17. Model configuration and artifact identity.
18. Outcome maturity and five-session alignment.
19. Outcome source verification.
20. Detection of unexpected file modification.
21. Amendment history and previous-record hashes.
22. Rejection of incomplete or invalid batches.

The independent audit must not rely exclusively on the same
implementation functions that created the ledger.

## 11. Failure handling

- Never overwrite an existing batch.
- Never overwrite an existing prediction.
- Never silently replace source data.
- Never convert a rejected batch into a validated batch by
  modifying its original evidence.
- Preserve failed validation reports.
- Record corrections through amendments or a separately
  generated batch.
- Fail closed when checksums, required fields or source
  verification are missing.

## 12. Security and reproducibility

- Do not store credentials, access tokens or private keys.
- Do not store unnecessary personal information.
- Preserve the exact software versions.
- Preserve model configuration and artifact identity.
- Use deterministic serialization for fingerprints.
- Keep original evidence separate from derived reports.
- Ensure a clean Git working tree and record the exact
  source-code commit for every prediction batch.

## 13. Explicit exclusions

This schema does not authorize:

- Any first prospective prediction before protocol approval and
  a newly verified NSE market close occurring after that approval.
- Historical backdated predictions or treating an existing
  historical feature row as a prospective prediction.
- Model training.
- Prediction generation.
- Historical backfilled predictions.
- Trading recommendations.
- Use of immature targets.
- Primary ITC evaluation before the unresolved demerger
  adjustment issue is independently resolved.

## 14. Approval

Approved by the project owner on 2026-12-10.

Schema version 1.0 is frozen. Any future schema changes require
a separately reviewed and versioned schema revision.
