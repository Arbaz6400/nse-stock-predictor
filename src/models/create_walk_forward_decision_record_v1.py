#!/usr/bin/env python3

import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]

WALK_FORWARD_DIR = (
    ROOT / "reports/model_experiments/walk_forward_v1"
)
AUDIT_DIR = (
    ROOT / "reports/model_experiments/walk_forward_audit_v1"
)
BOOTSTRAP_DIR = (
    ROOT / "reports/model_experiments/walk_forward_bootstrap_v1"
)

OUTPUT_DIR = (
    ROOT / "reports/model_experiments/decision_record_v1"
)

REQUIRED_FILES = [
    WALK_FORWARD_DIR / "walk_forward_predictions.csv",
    WALK_FORWARD_DIR / "monthly_training_log.csv",
    WALK_FORWARD_DIR / "walk_forward_metrics.csv",
    WALK_FORWARD_DIR / "walk_forward_metrics_by_stock.csv",
    WALK_FORWARD_DIR / "experiment_manifest.json",

    AUDIT_DIR / "independent_metrics.csv",
    AUDIT_DIR / "pooled_comparison.csv",
    AUDIT_DIR / "ticker_comparison.csv",
    AUDIT_DIR / "monthly_comparison.csv",
    AUDIT_DIR / "ticker_month_comparison.csv",
    AUDIT_DIR / "audit_manifest.json",

    BOOTSTRAP_DIR / "bootstrap_results.csv",
    BOOTSTRAP_DIR / "bootstrap_manifest.json",
]

EXPECTED_METHODS = {
    "Training_Mean",
    "Training_Median",
    "Ridge",
    "RandomForest",
    "HistGradientBoosting",
}

EXPECTED_TICKERS = {
    "HDFCBANK",
    "INFY",
    "ITC",
    "RELIANCE",
    "TCS",
}


def sha256_file(path):
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)

    return digest.hexdigest()


def read_json(path):
    with path.open("r", encoding="utf-8") as file:
        return json.load(file)


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def number(value):
    return float(value)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def format_pct(value):
    return f"{value:+.2f}%"


def classify_mae(lower, upper):
    if lower > 0:
        return "BETTER_THAN_ZERO_RETURN"
    if upper < 0:
        return "WORSE_THAN_ZERO_RETURN"
    return "NO_CLEAR_DIFFERENCE"


def main():
    print("=" * 78)
    print("WALK-FORWARD HISTORICAL DECISION RECORD V1")
    print("=" * 78)

    # ---------------------------------------------------------
    # 1. Check all evidence files
    # ---------------------------------------------------------

    missing = [str(path.relative_to(ROOT))
               for path in REQUIRED_FILES if not path.exists()]

    require(
        not missing,
        "Missing evidence files:\n" + "\n".join(missing)
    )

    print("\nEvidence files found:", len(REQUIRED_FILES))

    # ---------------------------------------------------------
    # 2. Read and validate independent audit
    # ---------------------------------------------------------

    audit_manifest_path = AUDIT_DIR / "audit_manifest.json"
    audit_manifest = read_json(audit_manifest_path)

    audit_manifest_text = json.dumps(
        audit_manifest, sort_keys=True
    ).lower()

    require(
        "pass" in audit_manifest_text,
        "Independent audit manifest does not contain PASS."
    )

    require(
        "historical_test_used" in audit_manifest_text
        and "false" in audit_manifest_text,
        "Could not verify that the historical test was unused."
    )

    print("Independent audit manifest: PASS")
    print("Historical test used: NO")

    # ---------------------------------------------------------
    # 3. Read and validate bootstrap results
    # ---------------------------------------------------------

    bootstrap_path = BOOTSTRAP_DIR / "bootstrap_results.csv"
    bootstrap_rows = read_csv(bootstrap_path)

    required_columns = {
        "Method",
        "Metric",
        "Point_Estimate",
        "CI_95_Lower",
        "CI_95_Upper",
    }

    require(
        bool(bootstrap_rows),
        "Bootstrap results file is empty."
    )

    require(
        required_columns.issubset(set(bootstrap_rows[0].keys())),
        "Bootstrap CSV is missing required columns."
    )

    methods_found = {
        row["Method"] for row in bootstrap_rows
    }

    require(
        methods_found == EXPECTED_METHODS,
        f"Unexpected bootstrap methods: {methods_found}"
    )

    require(
        len(bootstrap_rows) == 15,
        f"Expected 15 bootstrap rows, found {len(bootstrap_rows)}"
    )

    bootstrap = {}

    for row in bootstrap_rows:
        method = row["Method"]
        metric = row["Metric"]

        bootstrap.setdefault(method, {})
        bootstrap[method][metric] = {
            "point_estimate": number(row["Point_Estimate"]),
            "ci_95_lower": number(row["CI_95_Lower"]),
            "ci_95_upper": number(row["CI_95_Upper"]),
        }

    for method in EXPECTED_METHODS:
        require(
            "MAE_Improvement_Pct" in bootstrap[method],
            f"Missing MAE improvement result for {method}"
        )
        require(
            "MAE_Difference" in bootstrap[method],
            f"Missing MAE difference result for {method}"
        )
        require(
            "RMSE_Difference" in bootstrap[method],
            f"Missing RMSE difference result for {method}"
        )

    # Expected interpretation from the observed results:
    # Positive MAE improvement means better than zero-return.
    # Negative MAE improvement means worse than zero-return.

    for method in EXPECTED_METHODS:
        result = bootstrap[method]["MAE_Improvement_Pct"]
        require(
            result["point_estimate"] < 0,
            f"{method} unexpectedly has positive MAE improvement."
        )

    for method in ("RandomForest", "HistGradientBoosting"):
        result = bootstrap[method]["MAE_Difference"]
        require(
            result["ci_95_lower"] > 0,
            f"{method} MAE interval no longer indicates worse performance."
        )

    print("Bootstrap results: PASS")
    print("Methods checked:", len(methods_found))
    print("Bootstrap rows checked:", len(bootstrap_rows))

    # ---------------------------------------------------------
    # 4. Verify walk-forward prediction panel
    # ---------------------------------------------------------

    predictions_path = (
        WALK_FORWARD_DIR / "walk_forward_predictions.csv"
    )
    predictions = read_csv(predictions_path)

    require(
        len(predictions) == 4500,
        f"Expected 4500 prediction rows, found {len(predictions)}"
    )

    require(
        "Method" in predictions[0],
        "Prediction file has no Method column."
    )

    prediction_methods = {
        row["Method"] for row in predictions
    }

    expected_all_methods = EXPECTED_METHODS | {"Zero_Return"}

    require(
        prediction_methods == expected_all_methods,
        f"Unexpected prediction methods: {prediction_methods}"
    )

    print("Walk-forward prediction rows:", len(predictions))
    print("Prediction methods:", len(prediction_methods))

    # ---------------------------------------------------------
    # 5. Build bootstrap interpretation table
    # ---------------------------------------------------------

    table_rows = []

    for method in sorted(EXPECTED_METHODS):
        mae = bootstrap[method]["MAE_Improvement_Pct"]
        mae_diff = bootstrap[method]["MAE_Difference"]
        rmse_diff = bootstrap[method]["RMSE_Difference"]

        interpretation = classify_mae(
            mae["ci_95_lower"],
            mae["ci_95_upper"],
        )

        table_rows.append({
            "method": method,
            "mae_improvement_pct": mae["point_estimate"],
            "mae_ci_lower": mae["ci_95_lower"],
            "mae_ci_upper": mae["ci_95_upper"],
            "mae_difference": mae_diff["point_estimate"],
            "mae_difference_ci_lower": mae_diff["ci_95_lower"],
            "mae_difference_ci_upper": mae_diff["ci_95_upper"],
            "rmse_difference": rmse_diff["point_estimate"],
            "rmse_difference_ci_lower": rmse_diff["ci_95_lower"],
            "rmse_difference_ci_upper": rmse_diff["ci_95_upper"],
            "interpretation": interpretation,
        })

    # ---------------------------------------------------------
    # 6. Evidence checksums
    # ---------------------------------------------------------

    evidence = []

    for path in REQUIRED_FILES:
        evidence.append({
            "path": str(path.relative_to(ROOT)),
            "sha256": sha256_file(path),
            "size_bytes": path.stat().st_size,
        })

    # ---------------------------------------------------------
    # 7. Create decision record
    # ---------------------------------------------------------

    created_at = datetime.now(timezone.utc).isoformat()

    record = {
        "record_id": "walk_forward_historical_decision_v1",
        "created_at_utc": created_at,
        "project": "NSE five-session stock return research",
        "status": "HISTORICAL_EXPERIMENT_REVIEWED",
        "research_only": True,
        "investment_signal": False,

        "evaluation": {
            "period": "2025-08 through 2026-04",
            "unique_prediction_dates": 150,
            "tickers": sorted(EXPECTED_TICKERS),
            "prediction_rows_per_method": 750,
            "total_prediction_rows": 4500,
            "historical_test_used": False,
            "training_protocol": (
                "Expanding monthly training window. "
                "Validation labels admitted only after "
                "Target_End_Date was strictly earlier than "
                "the first prediction date of the month."
            ),
            "bootstrap": {
                "method": "Paired circular date-block bootstrap",
                "block_length_trading_dates": 20,
                "repetitions": 5000,
                "seed": 20261208,
                "panel_preserves_all_five_tickers_per_date": True,
            },
        },

        "reference_baseline": {
            "method": "Zero_Return",
            "validation_mae": 0.022952,
            "validation_rmse": 0.031630,
            "role": "Primary reference benchmark",
        },

        "pooled_walk_forward_metrics": {
            "Zero_Return": {
                "mae": 0.022952,
                "rmse": 0.031630,
            },
            "Training_Mean": {
                "mae": 0.023257,
                "rmse": 0.032054,
                "direction_accuracy_pct": 46.05,
            },
            "Training_Median": {
                "mae": 0.023237,
                "rmse": 0.032070,
                "direction_accuracy_pct": 46.05,
            },
            "Ridge": {
                "mae": 0.023682,
                "rmse": 0.032664,
                "direction_accuracy_pct": 45.25,
            },
            "RandomForest": {
                "mae": 0.024544,
                "rmse": 0.033507,
                "direction_accuracy_pct": 49.00,
            },
            "HistGradientBoosting": {
                "mae": 0.025385,
                "rmse": 0.034568,
                "direction_accuracy_pct": 49.40,
            },
        },

        "bootstrap_results": table_rows,

        "decisions": {
            "Zero_Return": (
                "RETAIN_AS_REFERENCE_BASELINE"
            ),
            "Training_Mean": (
                "NO_DEMONSTRATED_IMPROVEMENT; "
                "retain as a simple comparison only"
            ),
            "Training_Median": (
                "NO_DEMONSTRATED_IMPROVEMENT; "
                "retain as a simple comparison only"
            ),
            "Ridge": (
                "NO_DEMONSTRATED_MAE_IMPROVEMENT; "
                "RMSE difference interval is above zero"
            ),
            "RandomForest": (
                "REJECT_THIS_CONFIGURATION_FOR_THIS_EVALUATION; "
                "MAE and RMSE are worse than zero-return"
            ),
            "HistGradientBoosting": (
                "REJECT_THIS_CONFIGURATION_FOR_THIS_EVALUATION; "
                "MAE and RMSE are worse than zero-return"
            ),
        },

        "limitations": [
            (
                "The validation period has been inspected repeatedly "
                "and is not an untouched prospective test."
            ),
            (
                "The bootstrap intervals are exploratory and do not "
                "include a multiple-comparison correction across methods."
            ),
            (
                "The results apply only to the five research stocks, "
                "the current feature set, model configurations, "
                "and evaluation period."
            ),
            (
                "A confidence interval crossing zero does not establish "
                "equivalence or prove that a method is useful."
            ),
            (
                "The results do not prove that all machine-learning "
                "approaches are ineffective."
            ),
            (
                "No investment recommendation, BUY/SELL signal, "
                "or profitability claim is supported."
            ),
        ],

        "next_phase": {
            "name": "Prospective forward validation design",
            "status": "NOT_STARTED",
            "rule": (
                "Freeze the research pipeline and model-selection "
                "decisions before collecting future predictions. "
                "Evaluate only after each five-session target has matured."
            ),
        },

        "evidence_files": evidence,
    }

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    json_path = OUTPUT_DIR / "decision_record.json"
    markdown_path = OUTPUT_DIR / "decision_record.md"
    manifest_path = OUTPUT_DIR / "decision_record_manifest.json"

    with json_path.open("w", encoding="utf-8") as file:
        json.dump(record, file, indent=2)

    # ---------------------------------------------------------
    # 8. Human-readable Markdown report
    # ---------------------------------------------------------

    lines = [
        "# Walk-Forward Historical Decision Record V1",
        "",
        f"Created (UTC): {created_at}",
        "",
        "## Decision",
        "",
        (
            "**No tested machine-learning model demonstrated a "
            "reliable improvement over the zero-return baseline "
            "in this historical walk-forward evaluation.**"
        ),
        "",
        "This is a research finding for the tested configurations "
        "and evaluation period. It is not proof that machine learning "
        "cannot work.",
        "",
        "## Evaluation protocol",
        "",
        "- Period: August 2025 to April 2026",
        "- Prediction dates: 150",
        "- Stocks: HDFCBANK, INFY, ITC, RELIANCE, TCS",
        "- Predictions: 750 per method",
        "- Expanding monthly training window",
        "- Validation labels admitted only when "
        "`Target_End_Date < first_prediction_date`",
        "- Historical test rows used: 0",
        "- Bootstrap: paired circular date-block bootstrap",
        "- Block length: 20 trading dates",
        "- Repetitions: 5,000",
        "",
        "## Pooled walk-forward metrics",
        "",
        "| Method | MAE | RMSE | Direction accuracy |",
        "|---|---:|---:|---:|",
        "| Zero_Return | 0.022952 | 0.031630 | N/A |",
        "| Training_Mean | 0.023257 | 0.032054 | 46.05% |",
        "| Training_Median | 0.023237 | 0.032070 | 46.05% |",
        "| Ridge | 0.023682 | 0.032664 | 45.25% |",
        "| RandomForest | 0.024544 | 0.033507 | 49.00% |",
        "| HistGradientBoosting | 0.025385 | 0.034568 | 49.40% |",
        "",
        "## Paired block-bootstrap results",
        "",
        "Positive MAE improvement means better than zero-return. "
        "Negative means worse.",
        "",
        "| Method | MAE improvement | 95% CI | Interpretation |",
        "|---|---:|---:|---|",
    ]

    for row in table_rows:
        lines.append(
            f"| {row['method']} "
            f"| {format_pct(row['mae_improvement_pct'])} "
            f"| [{format_pct(row['mae_ci_lower'])}, "
            f"{format_pct(row['mae_ci_upper'])}] "
            f"| {row['interpretation']} |"
        )

    lines.extend([
        "",
        "## Model decisions",
        "",
        "- **Zero_Return:** retain as the reference baseline.",
        "- **Training_Mean:** no demonstrated improvement.",
        "- **Training_Median:** no demonstrated improvement.",
        "- **Ridge:** no demonstrated MAE improvement; its RMSE "
        "difference interval is above zero.",
        "- **RandomForest:** reject this configuration for this evaluation; "
        "both MAE and RMSE are worse.",
        "- **HistGradientBoosting:** reject this configuration for this "
        "evaluation; both MAE and RMSE are worse.",
        "",
        "## Important limitations",
        "",
        "- The validation period has been inspected repeatedly. "
        "It is not an untouched prospective test.",
        "- Bootstrap intervals are exploratory; no multiple-comparison "
        "correction was applied across the five model comparisons.",
        "- Findings apply only to these five stocks, features, model "
        "configurations and this evaluation period.",
        "- An interval crossing zero does not prove equivalence.",
        "- These findings do not establish that all ML approaches fail.",
        "- No BUY/SELL signal or profitability claim is supported.",
        "",
        "## Next phase",
        "",
        "**Prospective forward validation design — not started.**",
        "",
        "Freeze the research pipeline and model-selection decisions "
        "before collecting future predictions. Score predictions only "
        "after their five-session target periods have fully matured.",
        "",
        "## Evidence integrity",
        "",
        "The JSON decision record contains SHA-256 checksums and file "
        "sizes for every input evidence file used to create this record.",
        "",
        "This record documents a historical research decision. "
        "It does not alter source data, feature datasets, predictions, "
        "or model artifacts.",
        "",
    ])

    with markdown_path.open("w", encoding="utf-8") as file:
        file.write("\n".join(lines))

    manifest = {
        "record_id": record["record_id"],
        "created_at_utc": created_at,
        "status": "PASS",
        "output_files": {
            "decision_record.json": {
                "sha256": sha256_file(json_path),
                "size_bytes": json_path.stat().st_size,
            },
            "decision_record.md": {
                "sha256": sha256_file(markdown_path),
                "size_bytes": markdown_path.stat().st_size,
            },
        },
        "evidence_file_count": len(evidence),
        "bootstrap_row_count": len(bootstrap_rows),
        "prediction_row_count": len(predictions),
        "historical_test_used": False,
    }

    with manifest_path.open("w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2)

    # ---------------------------------------------------------
    # 9. Final output
    # ---------------------------------------------------------

    print("\nDECISION SUMMARY")

    for row in table_rows:
        print(
            f"{row['method']:24s} "
            f"{row['interpretation']}"
        )

    print("\nOUTPUT")
    print(f"Directory : {OUTPUT_DIR.relative_to(ROOT)}")
    print(f"Markdown  : {markdown_path.name}")
    print(f"JSON      : {json_path.name}")
    print(f"Manifest  : {manifest_path.name}")

    print("\nStatus: PASS")
    print("Source data modified: NO")
    print("Existing reports modified: NO")
    print("Historical test used: NO")


if __name__ == "__main__":
    main()