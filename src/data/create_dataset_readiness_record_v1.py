import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(".")
OUT = ROOT / "reports/dataset_readiness_v1"
OUT.mkdir(parents=True, exist_ok=True)

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def require(path):
    p = ROOT / path
    if not p.is_file():
        raise FileNotFoundError(f"Required evidence file missing: {path}")
    return p

# ---------------------------------------------------------
# 1. Independently repeat chronological split completeness
# ---------------------------------------------------------

split_path = require(
    "data/split_plans/historical_v1/historical_split_assignments.csv"
)

df = pd.read_csv(split_path, parse_dates=["Date", "Target_End_Date"])

training_boundary = pd.Timestamp("2025-08-26")
test_boundary = pd.Timestamp("2026-04-16")

expected = []
for row in df.itertuples(index=False):
    if row.Date < training_boundary:
        label = (
            "TRAIN"
            if row.Target_End_Date < training_boundary
            else "EMBARGO_BEFORE_VALIDATION"
        )
    elif row.Date < test_boundary:
        label = (
            "VALIDATION"
            if row.Target_End_Date < test_boundary
            else "EMBARGO_BEFORE_TEST"
        )
    else:
        label = "HISTORICAL_TEST"
    expected.append(label)

checks = {
    "every_row_has_correct_independent_split": (
        df["Split"].to_numpy() == expected
    ).all(),
    "first_embargo_is_complete": (
        (
            (df["Date"] < training_boundary)
            & (df["Target_End_Date"] >= training_boundary)
        ).to_numpy()
        == df["Split"].eq("EMBARGO_BEFORE_VALIDATION").to_numpy()
    ).all(),
    "second_embargo_is_complete": (
        (
            (df["Date"] >= training_boundary)
            & (df["Date"] < test_boundary)
            & (df["Target_End_Date"] >= test_boundary)
        ).to_numpy()
        == df["Split"].eq("EMBARGO_BEFORE_TEST").to_numpy()
    ).all(),
    "all_tickers_share_same_date_split": (
        df.pivot(index="Date", columns="Ticker", values="Split")
          .nunique(axis=1).eq(1).all()
    ),
    "training_targets_mature_before_validation": (
        df.loc[df["Split"] == "TRAIN", "Target_End_Date"]
          .lt(training_boundary).all()
    ),
    "validation_targets_mature_before_historical_test": (
        df.loc[df["Split"] == "VALIDATION", "Target_End_Date"]
          .lt(test_boundary).all()
    ),
    "no_duplicate_ticker_date": (
        ~df.duplicated(["Ticker", "Date"])
    ).all(),
}

if not all(checks.values()):
    raise RuntimeError(
        "Split completeness audit failed: "
        + str([k for k, v in checks.items() if not v])
    )

split_counts = {
    str(k): int(v)
    for k, v in df["Split"].value_counts().items()
}

split_audit = {
    "audit_name": "Independent chronological split completeness audit",
    "created_at_utc": datetime.now(timezone.utc).isoformat(),
    "result": "PASS",
    "checks": {k: bool(v) for k, v in checks.items()},
    "row_count": int(len(df)),
    "split_counts": split_counts,
    "training_boundary": str(training_boundary.date()),
    "historical_test_boundary": str(test_boundary.date()),
    "historical_test_is_pristine": False,
}

audit_path = OUT / "split_completeness_audit.json"
audit_path.write_text(json.dumps(split_audit, indent=2) + "\n")

# ---------------------------------------------------------
# 2. Verify key dataset manifests and source files exist
# ---------------------------------------------------------

evidence_paths = [
    "data/research_snapshots/research_v1_2026-12-08/snapshot_metadata.json",
    "data/processed_v1/features_targets_v1.csv",
    "data/processed_v1/dataset_manifest_v1.json",
    "data/processed_v2/features_targets_v2.csv",
    "data/processed_v2/dataset_manifest_v2.json",
    "data/split_plans/historical_v1/historical_split_assignments.csv",
    "data/split_plans/historical_v1/historical_split_summary.csv",
    "data/split_plans/historical_v1/historical_split_manifest.json",
    "reports/model_experiments/decision_record_v1/decision_record.json",
    "reports/model_experiments/walk_forward_audit_v1/independent_metrics.csv",
    "reports/model_experiments/walk_forward_bootstrap_v1/bootstrap_results.csv",
    "data/nse_verification/december_2026/corporate_action_review.csv",
    str(audit_path),
]

evidence = []
for item in evidence_paths:
    p = require(item)
    evidence.append({
        "path": item,
        "sha256": sha256(p),
        "size_bytes": p.stat().st_size,
    })

# ---------------------------------------------------------
# 3. Dataset readiness decision
# ---------------------------------------------------------

record = {
    "record_id": "dataset_readiness_v1",
    "created_at_utc": datetime.now(timezone.utc).isoformat(),
    "project": "NSE five-session stock return research",
    "status": "DATASET_CONSTRUCTION_VALIDATED_PROSPECTIVE_VALIDATION_REQUIRED",
    "research_only": True,
    "investment_signal": False,
    "scope": {
        "tickers": ["HDFCBANK", "INFY", "ITC", "RELIANCE", "TCS"],
        "target_horizon_trading_sessions": 5,
        "target": "Adj Close[t+5] / Adj Close[t] - 1",
        "dataset_version": "V2",
        "rows": 5150,
        "features": 21,
        "prediction_date_start": "2022-09-23",
        "prediction_date_end": "2026-11-30",
        "latest_target_end_date": "2026-12-07",
    },
    "readiness_assessment": {
        "source_data_structural_validation": "PASS",
        "nse_price_volume_verification": "PASS_WITH_DOCUMENTED_EXCEPTIONS",
        "corporate_action_review": "PASS_WITH_ITC_DEMERGER_LIMITATION",
        "feature_formula_independent_audit": "PASS",
        "target_alignment_and_maturity": "PASS",
        "future_perturbation_causality_test": "PASS_25_OF_25",
        "chronological_split_completeness": "PASS",
        "predictive_performance": "NOT_ESTABLISHED",
        "production_readiness": "NOT_READY",
    },
    "feature_and_target_policy": {
        "features_use_dividend_unadjusted_ohlc": True,
        "target_uses_adjusted_close": True,
        "target_definition": "Adj Close[t+5] / Adj Close[t] - 1",
        "future_features_used": False,
        "volume_outliers_silently_removed_or_capped": False,
        "rsi_definition": "Simple rolling average gain/loss RSI, not Wilder-smoothed RSI",
    },
    "corporate_action_limitations": [
        "ITC demerger methodology remains unresolved.",
        "Five ITC target windows crossing the demerger were excluded.",
        "The proposed ITC Sproutlife amalgamation was pending approvals in the reviewed announcement; no ITC fresh-share issuance was indicated in the reviewed scheme.",
        "December 2026 announcement review was targeted to the five research stocks and retrieved NSE records; it is not a guarantee that every possible corporate action was captured.",
        "No mechanical OHLC rebuild was indicated by the reviewed December 2026 events.",
    ],
    "chronological_split": {
        "training_boundary": "2025-08-26",
        "historical_test_boundary": "2026-04-16",
        "allocation": {
            "TRAIN": 3575,
            "EMBARGO_BEFORE_VALIDATION": 25,
            "VALIDATION": 750,
            "EMBARGO_BEFORE_TEST": 25,
            "HISTORICAL_TEST": 775,
        },
        "independent_completeness_audit": "PASS",
        "historical_test_is_pristine": False,
    },
    "historical_model_findings": {
        "zero_return_baseline_remains_primary_reference": True,
        "no_tested_model_demonstrated_clear_mae_improvement": True,
        "random_forest_configuration": "WORSE_THAN_ZERO_RETURN",
        "hist_gradient_boosting_configuration": "WORSE_THAN_ZERO_RETURN",
        "ridge": "NO_CLEAR_MAE_DIFFERENCE",
        "training_mean": "NO_CLEAR_DIFFERENCE",
        "training_median": "NO_CLEAR_DIFFERENCE",
        "historical_validation_repeatedly_inspected": True,
        "historical_test_used_for_model_selection": False,
    },
    "limitations": [
        "The dataset contains only five research stocks and does not establish broad NSE-universe generalization.",
        "Historical validation was repeatedly inspected and is not an untouched prospective test.",
        "Historical test results must not be used for further model selection.",
        "Causal feature calculations do not prove that every source value was available at the exact historical prediction time.",
        "ITC demerger treatment remains a documented limitation.",
        "No predictive improvement over the zero-return baseline has been established.",
        "No investment recommendation, BUY/SELL signal, or profitability claim is supported.",
    ],
    "next_phase": {
        "name": "Prospective forward validation",
        "status": "NOT_STARTED",
        "requirements": [
            "Freeze feature definitions and model-selection decisions.",
            "Freeze the prediction and data collection procedure.",
            "Record predictions before their five-session outcomes are known.",
            "Evaluate only after each target has matured.",
            "Compare against the zero-return baseline.",
            "Do not tune against prospective evaluation results.",
        ],
    },
    "evidence_files": evidence,
}

json_path = OUT / "dataset_readiness_decision.json"
json_path.write_text(json.dumps(record, indent=2) + "\n")

# ---------------------------------------------------------
# 4. Human-readable report
# ---------------------------------------------------------

report = """# Dataset Readiness Decision — V1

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
"""

md_path = OUT / "dataset_readiness_decision.md"
md_path.write_text(report)

# ---------------------------------------------------------
# 5. Evidence manifest (hashes the generated decision too)
# ---------------------------------------------------------

manifest_files = [json_path, md_path, audit_path] + [
    ROOT / item["path"] for item in evidence
]

manifest = {
    "manifest_id": "dataset_readiness_manifest_v1",
    "created_at_utc": datetime.now(timezone.utc).isoformat(),
    "record_id": record["record_id"],
    "status": record["status"],
    "files": [
        {
            "path": str(p),
            "sha256": sha256(p),
            "size_bytes": p.stat().st_size,
        }
        for p in manifest_files
    ],
}

manifest_path = OUT / "dataset_readiness_manifest.json"
manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

print("=" * 72)
print("DATASET READINESS RECORD CREATED")
print("=" * 72)
print("Status:", record["status"])
print("Split completeness:", split_audit["result"])
print("Evidence files:", len(evidence))
print()
for p in sorted(OUT.iterdir()):
    print(f"{p} ({p.stat().st_size} bytes)")
print()
print("No source data, feature datasets, frozen snapshots, or prior")
print("experiment decision records were modified.")
