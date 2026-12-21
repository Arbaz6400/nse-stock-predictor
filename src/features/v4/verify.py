"""Independent structural, feature-value, target-value, and hash verification."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from datetime import date, datetime, timedelta
from decimal import Decimal
from pathlib import Path

from .schemas import (
    OUTPUT_MANIFEST_VERSION,
    ACTION_COLUMNS,
    ARTIFACT_SCHEMAS,
    CALENDAR_COLUMNS,
    FEATURE_COLUMNS,
    OUTPUT_MANIFEST_KEYS,
    PROVENANCE_COLUMNS,
    RAW_OBSERVATION_COLUMNS,
    SOURCE_MANIFEST_KEYS,
    V4_TICKERS,
    schema_document,
)

_OUTPUT_NAMES = set(ARTIFACT_SCHEMAS)
_RELIANCE_POLICY = "RELIANCE_TICKER_WIDE_FAIL_CLOSED"
_HDFCBANK_BLOCK_DATE = "2025-08-26"
_BUILD_VERSION = "4.2.0"
_PARSER_INTERFACE_VERSION = "4.0"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _csv(path: Path, expected_columns: tuple[str, ...]) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != expected_columns:
            raise ValueError(f"{path}: schema mismatch")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"{path}: malformed row")
    return rows


def _actions_as_of(
    ticker: str, available_at: datetime, actions: list[dict[str, str]]
) -> list[dict[str, str]]:
    visible: dict[str, dict[str, str]] = {}
    for action in actions:
        if action["Ticker"] != ticker:
            continue
        published = datetime.fromisoformat(action["Public_Available_At"])
        qa_completed = datetime.fromisoformat(action["QA_Completed_At"])
        if max(published, qa_completed) <= available_at:
            previous = visible.get(action["Event_ID"])
            if previous is None or published > datetime.fromisoformat(
                previous["Public_Available_At"]
            ):
                visible[action["Event_ID"]] = action
    return list(visible.values())


def _verify_bound_json_evidence(
    root: Path, relative_path: str, expected_hash: str, expected: dict[str, str], label: str
) -> None:
    _verify_evidence(root, relative_path, expected_hash)
    path = (root.resolve(strict=True) / relative_path).resolve(strict=True)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label}: lifecycle evidence must be valid JSON") from exc
    if not isinstance(payload, dict) or any(payload.get(key) != value for key, value in expected.items()):
        raise ValueError(f"{label}: lifecycle evidence does not bind the supplied timestamps/identity")


def _verify_revision_chains(actions: list[dict[str, str]]) -> None:
    if len({action["Revision_ID"] for action in actions}) != len(actions):
        raise ValueError("Duplicate action Revision_ID")
    by_event: dict[str, list[dict[str, str]]] = {}
    for action in actions:
        if action["Ledger_Version"] != "4.1":
            raise ValueError("Unsupported action ledger version")
        try:
            published = datetime.fromisoformat(action["Public_Available_At"])
        except ValueError as exc:
            raise ValueError("Invalid action publication timestamp") from exc
        if published.tzinfo is None or published.utcoffset() is None:
            raise ValueError("Action publication timestamp lacks an explicit timezone")
        if action["Revision_Status"] not in {"ACTIVE", "RETRACTED"}:
            raise ValueError("Invalid action revision status")
        if action["Evidence_Status"] not in {"VERIFIED", "UNRESOLVED"}:
            raise ValueError("Invalid action evidence status")
        qa = datetime.fromisoformat(action["QA_Completed_At"])
        if qa.tzinfo is None or qa.utcoffset() is None or qa < published:
            raise ValueError("Action QA timestamp is missing, naive or before publication")
        if not action["Source_Reported_Event_Type"].strip():
            raise ValueError("Source-reported corporate-action type is missing")
        if action["Event_Type"] not in {"SPLIT", "BONUS", "DIVIDEND", "UNRESOLVED"}:
            raise ValueError("Unsupported source corporate-action taxonomy")
        if action["Effective_Date"]:
            date.fromisoformat(action["Effective_Date"])
        elif action["Event_Type"] != "UNRESOLVED":
            raise ValueError("Classified corporate action has no effective date")
        if action["Event_Type"] == "UNRESOLVED" and action["Evidence_Status"] != "UNRESOLVED":
            raise ValueError("Unresolved action is incorrectly marked verified")
        if action["Revision_Status"] == "RETRACTED" and (
            action["Event_Type"] != "UNRESOLVED" or action["Evidence_Status"] != "UNRESOLVED"
        ):
            raise ValueError("Retracted action retains classified/verified terms")
        if action["Event_Type"] != "UNRESOLVED" and action["Classification"] != action["Event_Type"]:
            raise ValueError("Corporate-action normalized taxonomy mismatch")
        unresolved = action["Revision_Status"] == "RETRACTED" or action["Evidence_Status"] == "UNRESOLVED"
        if unresolved:
            if action["Event_Type"] != "UNRESOLVED" or any(action[field] for field in (
                "Classification", "Share_Ratio_Numerator", "Share_Ratio_Denominator",
                "Cash_Dividend_Per_Share", "Record_Date", "Dividend_Currency",
                "Per_Share_Basis", "Dividend_Classification",
            )):
                raise ValueError("Unresolved/retracted action contains asserted event terms")
        elif action["Event_Type"] in {"SPLIT", "BONUS"}:
            numerator = Decimal(action["Share_Ratio_Numerator"])
            denominator = Decimal(action["Share_Ratio_Denominator"])
            if not numerator.is_finite() or not denominator.is_finite() or numerator <= 0 or denominator <= 0:
                raise ValueError("Invalid share-action ratio")
            if any(action[field] for field in ("Cash_Dividend_Per_Share", "Record_Date", "Dividend_Currency", "Per_Share_Basis", "Dividend_Classification")):
                raise ValueError("Share action carries dividend-only terms")
        elif action["Event_Type"] == "DIVIDEND":
            amount = Decimal(action["Cash_Dividend_Per_Share"])
            if not amount.is_finite() or amount < 0:
                raise ValueError("Invalid dividend amount")
            if action["Dividend_Classification"] != "ORDINARY" or action["Dividend_Currency"] != "INR" or action["Per_Share_Basis"] != "EX_DATE_SHARE":
                raise ValueError("Unsupported dividend terms in independent verification")
            if not action["Record_Date"]:
                raise ValueError("Dividend record date is missing")
            if date.fromisoformat(action["Record_Date"]) < date.fromisoformat(action["Effective_Date"]):
                raise ValueError("Dividend record date precedes ex-date")
        by_event.setdefault(action["Event_ID"], []).append(action)
    for event_id, revisions in by_event.items():
        revisions.sort(key=lambda row: datetime.fromisoformat(row["Public_Available_At"]))
        prior = None
        for revision in revisions:
            if prior is None:
                if revision["Supersedes_Revision_ID"]:
                    raise ValueError(f"{event_id}: first revision has a predecessor")
            elif (
                revision["Supersedes_Revision_ID"] != prior["Revision_ID"]
                or revision["Ticker"] != prior["Ticker"]
                or datetime.fromisoformat(revision["Public_Available_At"])
                <= datetime.fromisoformat(prior["Public_Available_At"])
            ):
                raise ValueError(f"{event_id}: invalid revision chain")
            prior = revision


def _verify_evidence(root: Path, relative_path: str, expected_hash: str) -> None:
    if len(expected_hash) != 64 or any(char not in "0123456789abcdef" for char in expected_hash):
        raise ValueError("Invalid evidence SHA-256")
    relative = Path(relative_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Evidence path must be relative and cannot traverse")
    resolved_root = root.resolve(strict=True)
    path = (resolved_root / relative).resolve(strict=True)
    if not path.is_file() or not path.is_relative_to(resolved_root):
        raise ValueError("Evidence reference escapes evidence root or is not a file")
    if _digest(path) != expected_hash:
        raise ValueError(f"Evidence checksum mismatch: {relative_path}")


def _build_digest() -> str:
    digest = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()




def _reject_ticker_wide_policy_eligibility(ticker: str, artifact_kind: str) -> None:
    """Reject any eligible RELIANCE feature/target row under PIT-02."""
    if ticker == "RELIANCE":
        raise ValueError(
            f"PIT-02 ticker-wide blocked {artifact_kind} row was marked eligible"
        )


def _configuration_digest(allowed_tickers: set[str]) -> str:
    configuration = {
        "schemas": schema_document(),
        "allowed_tickers": sorted(allowed_tickers),
        "build_version": _BUILD_VERSION,
        "parser_interface_version": _PARSER_INTERFACE_VERSION,
        "pit02_policy": _RELIANCE_POLICY,
        "pit03_boundary": _HDFCBANK_BLOCK_DATE,
        "feature_history_sessions": 21,
        "target_horizon_sessions": 5,
    }
    data = json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _independent_features(rows: list[dict[str, str]]) -> dict[str, float]:
    closes = [float(row["Close"]) for row in rows]
    highs = [float(row["High"]) for row in rows]
    lows = [float(row["Low"]) for row in rows]
    volumes = [float(row["Volume"]) for row in rows]
    deltas = [closes[index] - closes[index - 1] for index in range(1, len(closes))]
    gains = [max(value, 0.0) for value in deltas]
    losses = [max(-value, 0.0) for value in deltas]
    mean_up = sum(gains[:14]) / 14
    mean_down = sum(losses[:14]) / 14
    for gain, loss in zip(gains[14:], losses[14:]):
        mean_up = (13 * mean_up + gain) / 14
        mean_down = (13 * mean_down + loss) / 14
    if mean_down == 0:
        rsi = 50.0 if mean_up == 0 else 100.0
    else:
        rsi = 100.0 - 100.0 / (1.0 + mean_up / mean_down)

    ranges = [
        max(
            highs[index] - lows[index],
            abs(highs[index] - closes[index - 1]),
            abs(lows[index] - closes[index - 1]),
        )
        for index in range(1, len(closes))
    ]
    atr = sum(ranges[:14]) / 14
    for true_range in ranges[14:]:
        atr = (13 * atr + true_range) / 14
    return {
        "Daily_Return_1D": closes[-1] / closes[-2] - 1.0,
        "Momentum_5D": closes[-1] / closes[-6] - 1.0,
        "Close_vs_SMA20": closes[-1] / (sum(closes[-20:]) / 20) - 1.0,
        "Wilder_RSI_14_SBPO": rsi,
        "Wilder_ATR_14_Pct_SBPO": atr / closes[-1],
        "Volume_Ratio_20": volumes[-1] / (sum(volumes[-21:-1]) / 20),
    }


def _independent_gross_cash_held_target(
    start: dict[str, str], endpoint: dict[str, str], actions: list[dict[str, str]],
    ticker: str, cutoff: datetime, calendar_by_date: dict[str, dict[str, str]],
) -> float:
    """Independent Decimal recomputation; intentionally does not call dividends.py."""
    visible = _actions_as_of(ticker, cutoff, actions)
    interval = [
        row for row in visible
        if row["Revision_Status"] == "ACTIVE" and row["Evidence_Status"] == "VERIFIED"
        and row["Effective_Date"]
        and start["Date"] < row["Effective_Date"] <= endpoint["Date"]
    ]
    shares = Decimal("1")
    cash = Decimal("0")
    share_actions = []
    dividend_rows = [row for row in interval if row["Event_Type"] == "DIVIDEND"]
    for row in interval:
        if row["Event_Type"] in {"SPLIT", "BONUS"}:
            ratio = Decimal(row["Share_Ratio_Numerator"]) / Decimal(row["Share_Ratio_Denominator"])
            share_actions.append((row["Effective_Date"], ratio))
    for dividend in dividend_rows:
        record_session = calendar_by_date.get(dividend["Record_Date"])
        if (
            record_session is None
            or record_session["Session_Status"] != "OPEN"
            or record_session["Verification_Status"] != "VERIFIED"
            or max(datetime.fromisoformat(record_session["Public_Available_At"]),
                   datetime.fromisoformat(record_session["QA_Completed_At"])) > cutoff
        ):
            raise ValueError("Dividend record date lacks verified, as-of open-session evidence")
        if (
            dividend["Dividend_Classification"] != "ORDINARY"
            or dividend["Dividend_Currency"] != "INR"
            or dividend["Per_Share_Basis"] != "EX_DATE_SHARE"
            or not dividend["Record_Date"]
            or dividend["Record_Date"] < dividend["Effective_Date"]
        ):
            raise ValueError("Unsupported dividend terms in gross cash-held target")
        entitlement_shares = Decimal("1")
        for effective, ratio in share_actions:
            if start["Date"] < effective <= dividend["Effective_Date"]:
                entitlement_shares *= ratio
        cash += entitlement_shares * Decimal(dividend["Cash_Dividend_Per_Share"])
    for _, ratio in share_actions:
        shares *= ratio
    entry = Decimal(start["Close"])
    exit_value = Decimal(endpoint["Close"])
    if entry <= 0 or exit_value <= 0:
        raise ValueError("Gross cash-held target prices must be positive")
    return float(((shares * exit_value + cash) / entry) - Decimal("1"))


def _expected_price_target(
    start: dict[str, str],
    end: dict[str, str],
    actions: list[dict[str, str]],
    ticker: str,
    available_at: datetime,
) -> float:
    start_date = date.fromisoformat(start["Date"])
    end_date = date.fromisoformat(end["Date"])
    adjusted_start = float(start["Close"])
    for action in _actions_as_of(ticker, available_at, actions):
        if (
            action["Ticker"] != ticker
            or action["Event_Type"] not in {"SPLIT", "BONUS"}
            or action["Evidence_Status"] != "VERIFIED"
            or action["Revision_Status"] != "ACTIVE"
        ):
            continue
        effective = date.fromisoformat(action["Effective_Date"])
        public_at = datetime.fromisoformat(action["Public_Available_At"])
        if start_date < effective <= end_date and public_at <= available_at:
            adjusted_start *= float(
                Decimal(action["Share_Ratio_Denominator"])
                / Decimal(action["Share_Ratio_Numerator"])
            )
    return float(end["Close"]) / adjusted_start - 1.0


def _expected_reconstruction(
    raw: dict[str, str],
    as_of_date: str,
    ticker: str,
    cutoff: datetime,
    actions: list[dict[str, str]],
) -> tuple[dict[str, float], list[str]]:
    expected = {
        field: float(raw[field])
        for field in ("Open", "High", "Low", "Close", "Volume")
    }
    applied_ids = []
    for action in _actions_as_of(ticker, cutoff, actions):
        if (
            action["Ticker"] != ticker
            or action["Event_Type"] not in {"SPLIT", "BONUS"}
            or action["Evidence_Status"] != "VERIFIED"
            or action["Revision_Status"] != "ACTIVE"
        ):
            continue
        effective = action["Effective_Date"]
        if not raw["Date"] < effective <= as_of_date:
            continue
        price_factor = float(
            Decimal(action["Share_Ratio_Denominator"])
            / Decimal(action["Share_Ratio_Numerator"])
        )
        volume_factor = 1.0 / price_factor
        for field in ("Open", "High", "Low", "Close"):
            expected[field] *= price_factor
        expected["Volume"] *= volume_factor
        applied_ids.append(action["Revision_ID"])
    return expected, sorted(applied_ids)


def _unresolved_action_crosses(
    ticker: str,
    start_date: str,
    end_date: str,
    cutoff: datetime,
    actions: list[dict[str, str]],
) -> bool:
    latest_public: dict[str, dict[str, str]] = {}
    for action in actions:
        if action["Ticker"] != ticker:
            continue
        published = datetime.fromisoformat(action["Public_Available_At"])
        if published > cutoff:
            continue
        previous = latest_public.get(action["Event_ID"])
        if previous is None or published > datetime.fromisoformat(previous["Public_Available_At"]):
            latest_public[action["Event_ID"]] = action
    for action in latest_public.values():
        qa = datetime.fromisoformat(action["QA_Completed_At"])
        unresolved = (
            action["Revision_Status"] == "RETRACTED"
            or action["Evidence_Status"] == "UNRESOLVED"
            or action["Event_Type"] == "UNRESOLVED"
            or qa > cutoff
        )
        if not unresolved:
            continue
        effective = action["Effective_Date"]
        if not effective or start_date < effective <= end_date:
            return True
    return False


def verify_v4(
    output_dir: Path,
    raw_path: Path,
    source_manifest_path: Path,
    provenance_path: Path,
    calendar_path: Path,
    actions_path: Path,
    evidence_root: Path,
    allowed_tickers: set[str] | None = None,
) -> str:
    output_dir = output_dir.resolve(strict=True)
    raw_path = raw_path.resolve(strict=True)
    source_manifest_path = source_manifest_path.resolve(strict=True)
    provenance_path = provenance_path.resolve(strict=True)
    calendar_path = calendar_path.resolve(strict=True)
    actions_path = actions_path.resolve(strict=True)
    evidence_root = evidence_root.resolve(strict=True)
    allowed_tickers = set(V4_TICKERS) if allowed_tickers is None else {
        ticker.strip().upper() for ticker in allowed_tickers
    }
    if not allowed_tickers:
        raise ValueError("V4 universe must not be empty")
    manifest_path = output_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if set(manifest) != set(OUTPUT_MANIFEST_KEYS):
        raise ValueError("Output manifest has missing or unexpected fields")
    if manifest.get("schema_version") != OUTPUT_MANIFEST_VERSION:
        raise ValueError("Unsupported V4 output manifest")
    if (
        manifest.get("dataset") != "nse_point_in_time_v4"
        or manifest.get("universe") != sorted(allowed_tickers)
        or manifest.get("feature_columns") != list(FEATURE_COLUMNS)
        or manifest.get("target") != "Price_Return_5_Session"
        or manifest.get("secondary_target") != "Gross_Cash_Held_Return_5_Session"
    ):
        raise ValueError("Output manifest dataset definition mismatch")
    input_hashes = {
        "source_manifest_sha256": source_manifest_path,
        "raw_observations_sha256": raw_path,
        "source_provenance_sha256": provenance_path,
        "session_calendar_sha256": calendar_path,
        "corporate_action_ledger_sha256": actions_path,
    }
    for field, path in input_hashes.items():
        if manifest.get(field) != _digest(path):
            raise ValueError(f"Input hash mismatch: {field}")
    if set(manifest.get("artifacts", {})) != _OUTPUT_NAMES:
        raise ValueError("Manifest artifact inventory mismatch")

    output_tables: dict[str, list[dict[str, str]]] = {}
    for name, columns in ARTIFACT_SCHEMAS.items():
        path = output_dir / name
        record = manifest["artifacts"][name]
        if _digest(path) != record.get("sha256"):
            raise ValueError(f"Output hash mismatch: {name}")
        if record.get("columns") != list(columns):
            raise ValueError(f"Manifest column schema mismatch: {name}")
        rows = _csv(path, columns)
        if len(rows) != record.get("rows"):
            raise ValueError(f"Manifest row count mismatch: {name}")
        output_tables[name] = rows

    raw = _csv(raw_path, RAW_OBSERVATION_COLUMNS)
    unexpected_tickers = sorted({row["Ticker"] for row in raw} - allowed_tickers)
    if unexpected_tickers:
        raise ValueError(f"Raw source contains tickers outside the V4 universe: {unexpected_tickers}")
    raw_out = output_tables["raw_observations_v4.csv"]
    if len(raw) != len(raw_out):
        raise ValueError("Raw observation count changed during build")
    raw_out_by_id = {row["Observation_ID"]: row for row in raw_out}
    if len(raw_out_by_id) != len(raw_out):
        raise ValueError("Duplicate raw observation IDs in V4 output")
    for expected in raw:
        actual = raw_out_by_id.get(expected["Observation_ID"])
        if actual is None:
            raise ValueError("Raw observation omitted during build")
        for field in ("Observation_ID", "Date", "Ticker"):
            if expected[field] != actual[field]:
                raise ValueError("Raw observation identity changed during build")
        for field in ("Open", "High", "Low", "Close", "Volume"):
            if float(expected[field]) != float(actual[field]):
                raise ValueError("Raw observation value changed during build")

    provenance = _csv(provenance_path, PROVENANCE_COLUMNS)
    provenance_out = output_tables["source_provenance_v4.csv"]
    if sorted(provenance, key=lambda row: row["Observation_ID"]) != provenance_out:
        raise ValueError("Source provenance changed during build")
    actions = _csv(actions_path, ACTION_COLUMNS)
    canonical_actions = sorted(actions, key=lambda row: (
        row["Event_ID"], datetime.fromisoformat(row["Public_Available_At"])
    ))
    if canonical_actions != output_tables["corporate_action_ledger_v4.csv"]:
        raise ValueError("Corporate-action ledger changed during build")
    _verify_revision_chains(actions)
    calendar = _csv(calendar_path, CALENDAR_COLUMNS)
    source_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
    if set(source_manifest) != set(SOURCE_MANIFEST_KEYS):
        raise ValueError("Input source manifest schema mismatch")
    if (
        source_manifest["schema_version"] != "4.1"
        or source_manifest["basis"] != "UNADJUSTED_OHLCV"
        or source_manifest["verification_status"] != "VERIFIED"
        or source_manifest["raw_observations_sha256"] != _digest(raw_path)
        or source_manifest["corporate_action_ledger_version"] != "4.1"
    ):
        raise ValueError("Input source manifest does not qualify the raw observations")
    _verify_evidence(
        evidence_root,
        source_manifest["source_file_path"],
        source_manifest["source_file_sha256"],
    )
    _verify_evidence(
        evidence_root,
        source_manifest["parser_path"],
        source_manifest["parser_sha256"],
    )
    _verify_evidence(
        evidence_root,
        source_manifest["evidence_path"],
        source_manifest["evidence_sha256"],
    )
    expected_manifest_metadata = {
        "source_id": source_manifest["source_id"],
        "source_file_sha256": source_manifest["source_file_sha256"],
        "source_file_path": source_manifest["source_file_path"],
        "parser_id": source_manifest["parser_id"],
        "parser_version": source_manifest["parser_version"],
        "parser_sha256": source_manifest["parser_sha256"],
        "calendar_version": source_manifest["calendar_version"],
        "corporate_action_ledger_version": source_manifest[
            "corporate_action_ledger_version"
        ],
        "build_version": _BUILD_VERSION,
        "build_sha256": _build_digest(),
        "configuration_sha256": _configuration_digest(allowed_tickers),
    }
    if any(manifest.get(key) != value for key, value in expected_manifest_metadata.items()):
        raise ValueError("Output provenance/build/configuration metadata mismatch")
    if any(
        row["Calendar_Version"] != source_manifest["calendar_version"]
        for row in calendar
    ):
        raise ValueError("Calendar version mismatch")
    if any(action["Ledger_Version"] != source_manifest["corporate_action_ledger_version"]
           for action in actions):
        raise ValueError("Corporate-action ledger version mismatch")
    for row in provenance:
        if row["Source_File_SHA256"] != source_manifest["source_file_sha256"]:
            raise ValueError("Observation provenance source-file hash mismatch")
        # Match the builder's eligibility contract: evidence is mandatory and
        # verified only when the row affirmatively claims verified raw OHLCV.
        if row["Evidence_Status"] == "VERIFIED" and row["Raw_Unadjusted_OHLCV"] == "true":
            if not row["Evidence_Path"] or not row["Evidence_SHA256"]:
                raise ValueError("Verified raw provenance is missing evidence")
            _verify_evidence(evidence_root, row["Evidence_Path"], row["Evidence_SHA256"])
            if not row["Lifecycle_Evidence_Path"] or not row["Lifecycle_Evidence_SHA256"]:
                raise ValueError("Verified raw provenance is missing lifecycle evidence")
            _verify_bound_json_evidence(
                evidence_root, row["Lifecycle_Evidence_Path"], row["Lifecycle_Evidence_SHA256"],
                {"observation_id": row["Observation_ID"], "public_available_at": row["Public_Available_At"],
                 "raw_data_captured_at": row["Raw_Data_Captured_At"],
                 "parse_completed_at": row["Parse_Completed_At"],
                 "qa_completed_at": row["QA_Completed_At"]}, row["Observation_ID"],
            )
            lifecycle = [datetime.fromisoformat(row[field]) for field in (
                "Public_Available_At", "Raw_Data_Captured_At", "Parse_Completed_At", "QA_Completed_At"
            )]
            if any(value.tzinfo is None or value.utcoffset() is None for value in lifecycle) or lifecycle != sorted(lifecycle):
                raise ValueError("Source lifecycle timestamps are naive or out of order")
    for row in calendar:
        _verify_evidence(evidence_root, row["Evidence_Path"], row["Evidence_SHA256"])
        _verify_bound_json_evidence(
            evidence_root, row["Lifecycle_Evidence_Path"], row["Lifecycle_Evidence_SHA256"],
            {"calendar_date": row["Date"], "session_status": row["Session_Status"],
             "public_available_at": row["Public_Available_At"],
             "session_closed_at": row["Session_Closed_At"],
             "qa_completed_at": row["QA_Completed_At"]}, f"calendar {row['Date']}",
        )
        published = datetime.fromisoformat(row["Public_Available_At"])
        qa = datetime.fromisoformat(row["QA_Completed_At"])
        if published.tzinfo is None or qa.tzinfo is None or qa < published:
            raise ValueError("Calendar QA lifecycle is invalid")
        if row["Session_Status"] == "OPEN":
            closed = datetime.fromisoformat(row["Session_Closed_At"])
            if closed.tzinfo is None or closed.date().isoformat() != row["Date"]:
                raise ValueError("Open-session close timestamp is invalid")
        elif row["Session_Closed_At"]:
            raise ValueError("Closed calendar row has a session-close timestamp")
    for row in actions:
        _verify_evidence(evidence_root, row["Evidence_Path"], row["Evidence_SHA256"])
        _verify_bound_json_evidence(
            evidence_root, row["QA_Evidence_Path"], row["QA_Evidence_SHA256"],
            {"event_id": row["Event_ID"], "revision_id": row["Revision_ID"],
             "public_available_at": row["Public_Available_At"],
             "qa_completed_at": row["QA_Completed_At"]}, row["Revision_ID"],
        )

    raw_by_id = {row["Observation_ID"]: row for row in raw}
    if len(raw_by_id) != len(raw):
        raise ValueError("Duplicate raw observation IDs")
    provenance_by_id = {row["Observation_ID"]: row for row in provenance}
    if set(provenance_by_id) != set(raw_by_id):
        raise ValueError("Provenance does not cover the raw observations exactly")
    feature_rows = output_tables["features_v4.csv"]
    target_rows = output_tables["targets_v4.csv"]
    if {row["Observation_ID"] for row in feature_rows} != set(raw_by_id):
        raise ValueError("Feature eligibility rows do not cover raw observations")
    if {row["Observation_ID"] for row in target_rows} != set(raw_by_id):
        raise ValueError("Target eligibility rows do not cover raw observations")
    if len({row["Observation_ID"] for row in feature_rows}) != len(feature_rows):
        raise ValueError("Duplicate feature eligibility rows")
    if len({row["Observation_ID"] for row in target_rows}) != len(target_rows):
        raise ValueError("Duplicate target eligibility rows")

    calendar_by_date = {row["Date"]: row for row in calendar}
    calendar_dates = sorted(date.fromisoformat(row["Date"]) for row in calendar)
    if calendar_dates:
        expected_calendar_dates = [
            calendar_dates[0] + timedelta(days=offset)
            for offset in range((calendar_dates[-1] - calendar_dates[0]).days + 1)
        ]
        if calendar_dates != expected_calendar_dates:
            raise ValueError("Calendar is missing one or more dates within its declared span")
    open_dates = sorted(
        row["Date"] for row in calendar
        if row["Session_Status"] == "OPEN"
        and row["Verification_Status"] == "VERIFIED"
    )
    raw_by_key = {(row["Ticker"], row["Date"]): row for row in raw}
    reconstructed_by_asof: dict[str, list[dict[str, str]]] = {}
    for row in output_tables["reconstructed_prices_v4.csv"]:
        reconstructed_by_asof.setdefault(row["As_Of_Observation_ID"], []).append(row)
    feature_eligible_count = 0
    for feature in feature_rows:
        eligible = feature["Feature_Eligible"] == "true"
        if feature["Feature_Eligible"] not in {"true", "false"}:
            raise ValueError("Invalid feature eligibility flag")
        values = [feature[field] for field in FEATURE_COLUMNS]
        if not eligible:
            if any(values):
                raise ValueError("Ineligible feature row contains feature values")
            if not feature["Ineligibility_Reason"]:
                raise ValueError("Ineligible feature row lacks a reason")
            if reconstructed_by_asof.get(feature["Observation_ID"]):
                raise ValueError("Ineligible feature row has reconstructed input bars")
            continue
        feature_eligible_count += 1
        if any(value == "" or not math.isfinite(float(value)) for value in values):
            raise ValueError("Eligible feature row contains missing/nonfinite values")
        current_source = raw_by_id[feature["Observation_ID"]]
        current_provenance = provenance_by_id[feature["Observation_ID"]]
        if (
            current_source["Date"] != feature["Date"]
            or current_source["Ticker"] != feature["Ticker"]
            or current_provenance["Evidence_Status"] != "VERIFIED"
            or current_provenance["Raw_Unadjusted_OHLCV"] != "true"
            or max(
                *(datetime.fromisoformat(current_provenance[field]) for field in ("Public_Available_At", "Raw_Data_Captured_At", "Parse_Completed_At", "QA_Completed_At")),
                datetime.fromisoformat(calendar_by_date[feature["Date"]]["Public_Available_At"]),
                datetime.fromisoformat(calendar_by_date[feature["Date"]]["Session_Closed_At"]),
                datetime.fromisoformat(calendar_by_date[feature["Date"]]["QA_Completed_At"]),
            ).isoformat() != feature["Feature_Available_At"]
        ):
            raise ValueError("Eligible feature row source identity/availability mismatch")
        cutoff = datetime.fromisoformat(feature["Feature_Available_At"])
        expected_session_dates = [
            day for day in open_dates if day <= feature["Date"]
        ][-21:]
        if len(expected_session_dates) != 21:
            raise ValueError("Eligible feature row lacks 21 verified open sessions")
        expected_history = [
            raw_by_key.get((feature["Ticker"], day))
            for day in expected_session_dates
        ]
        if any(row is None for row in expected_history):
            raise ValueError("Eligible feature row skips a verified open session")
        expected_history = [row for row in expected_history if row is not None]
        _reject_ticker_wide_policy_eligibility(feature["Ticker"], "feature")
        if feature["Ticker"] == "HDFCBANK" and feature["Date"] >= _HDFCBANK_BLOCK_DATE:
            raise ValueError("PIT-03-blocked feature row was marked eligible")
        for source_row in expected_history:
            source_provenance = provenance_by_id[source_row["Observation_ID"]]
            session = calendar_by_date.get(source_row["Date"])
            if (
                source_provenance["Evidence_Status"] != "VERIFIED"
                or source_provenance["Raw_Unadjusted_OHLCV"] != "true"
                or max(datetime.fromisoformat(source_provenance[field]) for field in ("Public_Available_At", "Raw_Data_Captured_At", "Parse_Completed_At", "QA_Completed_At")) > cutoff
                or session is None
                or session["Session_Status"] != "OPEN"
                or session["Verification_Status"] != "VERIFIED"
                or max(datetime.fromisoformat(session["Public_Available_At"]), datetime.fromisoformat(session["QA_Completed_At"]), datetime.fromisoformat(session["Session_Closed_At"])) > cutoff
            ):
                raise ValueError("Eligible feature history includes unqualified/future data")
        bars = sorted(
            reconstructed_by_asof.get(feature["Observation_ID"], []),
            key=lambda row: row["Price_Date"],
        )
        if len(bars) != 21:
            raise ValueError("Eligible feature row must have exactly 21 reconstructed bars")
        if any(row["As_Of_Date"] != feature["Date"] for row in bars):
            raise ValueError("Reconstructed bars have inconsistent as-of dates")
        if [row["Price_Observation_ID"] for row in bars] != [
            row["Observation_ID"] for row in expected_history
        ]:
            raise ValueError("Reconstructed bars are not the exact point-in-time history")
        for source_row, reconstructed_row in zip(expected_history, bars):
            if (
                reconstructed_row["Ticker"] != feature["Ticker"]
                or reconstructed_row["As_Of_Available_At"] != feature["Feature_Available_At"]
            ):
                raise ValueError("Reconstructed bar identity/availability mismatch")
            expected_prices, expected_actions = _expected_reconstruction(
                source_row, feature["Date"], feature["Ticker"], cutoff, actions
            )
            actual_actions = (
                reconstructed_row["Applied_Event_IDs"].split("|")
                if reconstructed_row["Applied_Event_IDs"] else []
            )
            if actual_actions != expected_actions:
                raise ValueError("Reconstructed event lineage mismatch")
            for field, expected_value in expected_prices.items():
                if not math.isclose(
                    float(reconstructed_row[field]), expected_value,
                    rel_tol=1e-12, abs_tol=1e-12,
                ):
                    raise ValueError(f"Reconstructed price/volume mismatch: {field}")
        if _unresolved_action_crosses(
            feature["Ticker"], expected_history[0]["Date"], feature["Date"], cutoff, actions
        ):
            raise ValueError("Unresolved corporate action affects eligible feature history")
        expected = _independent_features(bars)
        for field, value in expected.items():
            if not math.isclose(float(feature[field]), value, rel_tol=1e-12, abs_tol=1e-12):
                raise ValueError(f"Independent feature recomputation mismatch: {field}")

    target_eligible_count = 0
    for target in target_rows:
        if target["Target_Eligible"] not in {"true", "false"}:
            raise ValueError("Invalid target eligibility flag")
        if target["Target_Eligible"] == "false":
            if target["Price_Return_5_Session"] or target["Gross_Cash_Held_Return_5_Session"] or target["Gross_Cash_Held_Eligible"] != "false":
                raise ValueError("Ineligible target row contains a target value")
            if not target["Ineligibility_Reason"]:
                raise ValueError("Ineligible target row lacks a reason")
            continue
        target_eligible_count += 1
        start = raw_by_id[target["Observation_ID"]]
        later = [day for day in open_dates if day > start["Date"]]
        if len(later) < 5 or later[4] != target["Target_End_Date"]:
            raise ValueError("Target endpoint is not the fifth subsequent open session")
        endpoint = raw_by_key.get((target["Ticker"], target["Target_End_Date"]))
        if endpoint is None:
            raise ValueError("Eligible target endpoint missing from raw source")
        endpoint_provenance = provenance_by_id[endpoint["Observation_ID"]]
        if (
            max(
                *(datetime.fromisoformat(endpoint_provenance[field]) for field in ("Public_Available_At", "Raw_Data_Captured_At", "Parse_Completed_At", "QA_Completed_At")),
                datetime.fromisoformat(calendar_by_date[target["Target_End_Date"]]["Public_Available_At"]),
                datetime.fromisoformat(calendar_by_date[target["Target_End_Date"]]["Session_Closed_At"]),
                datetime.fromisoformat(calendar_by_date[target["Target_End_Date"]]["QA_Completed_At"]),
            ).isoformat() != target["Target_Available_At"]
            or endpoint_provenance["Evidence_Status"] != "VERIFIED"
            or endpoint_provenance["Raw_Unadjusted_OHLCV"] != "true"
        ):
            raise ValueError("Eligible target endpoint provenance mismatch")
        interval = [start, *[
            raw_by_key.get((target["Ticker"], day)) for day in later[:5]
        ]]
        if any(row is None for row in interval):
            raise ValueError("Eligible target interval has missing observations")
        verified_interval = [row for row in interval if row is not None]
        cutoff = datetime.fromisoformat(target["Target_Available_At"])
        _reject_ticker_wide_policy_eligibility(target["Ticker"], "target")
        if target["Ticker"] == "HDFCBANK" and target["Target_End_Date"] >= _HDFCBANK_BLOCK_DATE:
            raise ValueError("PIT-03-blocked target row was marked eligible")
        for interval_row in verified_interval:
            interval_provenance = provenance_by_id[interval_row["Observation_ID"]]
            session = calendar_by_date.get(interval_row["Date"])
            if (
                interval_provenance["Evidence_Status"] != "VERIFIED"
                or interval_provenance["Raw_Unadjusted_OHLCV"] != "true"
                or max(datetime.fromisoformat(interval_provenance[field]) for field in ("Public_Available_At", "Raw_Data_Captured_At", "Parse_Completed_At", "QA_Completed_At")) > cutoff
                or session is None
                or session["Session_Status"] != "OPEN"
                or session["Verification_Status"] != "VERIFIED"
                or max(datetime.fromisoformat(session["Public_Available_At"]), datetime.fromisoformat(session["QA_Completed_At"]), datetime.fromisoformat(session["Session_Closed_At"])) > cutoff
            ):
                raise ValueError("Eligible target interval includes unqualified/future data")
        if _unresolved_action_crosses(
            target["Ticker"], start["Date"], target["Target_End_Date"], cutoff, actions
        ):
            raise ValueError("Unresolved corporate action affects eligible target")
        expected = _expected_price_target(
            start,
            endpoint,
            actions,
            target["Ticker"],
            cutoff,
        )
        if not math.isclose(
            float(target["Price_Return_5_Session"]), expected,
            rel_tol=1e-12, abs_tol=1e-12,
        ):
            raise ValueError("Independent price-only target recomputation mismatch")
        gross_flag = target["Gross_Cash_Held_Eligible"]
        if gross_flag not in {"true", "false"}:
            raise ValueError("Invalid gross cash-held target eligibility flag")
        if gross_flag == "true":
            if not target["Gross_Cash_Held_Return_5_Session"] or target["Gross_Cash_Held_Ineligibility_Reason"]:
                raise ValueError("Gross cash-held eligible row has invalid value/reason fields")
            expected_gross = _independent_gross_cash_held_target(
                start, endpoint, actions, target["Ticker"], cutoff, calendar_by_date
            )
            if not math.isclose(float(target["Gross_Cash_Held_Return_5_Session"]), expected_gross, rel_tol=1e-12, abs_tol=1e-12):
                raise ValueError("Independent gross cash-held target recomputation mismatch")
        elif target["Gross_Cash_Held_Return_5_Session"] or not target["Gross_Cash_Held_Ineligibility_Reason"]:
            raise ValueError("Gross cash-held ineligible row lacks a reason or contains a value")
    if feature_eligible_count != manifest["feature_eligible_rows"]:
        raise ValueError("Feature eligibility count mismatch")
    if target_eligible_count != manifest["target_eligible_rows"]:
        raise ValueError("Target eligibility count mismatch")
    gross_eligible_count = sum(row["Gross_Cash_Held_Eligible"] == "true" for row in target_rows)
    if gross_eligible_count != manifest["gross_cash_held_eligible_rows"]:
        raise ValueError("Gross cash-held target eligibility count mismatch")
    expected_status = (
        "PIT_CANDIDATE_RESEARCH_ONLY"
        if feature_eligible_count and target_eligible_count
        else "INFRASTRUCTURE_ONLY_NO_ELIGIBLE_DATASET"
    )
    if manifest.get("status") != expected_status:
        raise ValueError("Output manifest status does not match eligibility counts")
    if manifest.get("target_includes_dividends") is not False:
        raise ValueError("Price-only target must exclude dividends")
    if manifest.get("secondary_target_includes_dividends") is not True:
        raise ValueError("Secondary gross cash-held target must include dividends")
    if manifest.get("dividend_accounting") != "separate gross cash-held INR ordinary dividend return; no reinvestment":
        raise ValueError("Gross cash-held dividend accounting definition mismatch")
    if any(manifest.get(field) is not False for field in (
        "training_performed",
        "backtesting_performed",
        "predictions_generated",
        "network_access_performed",
    )):
        raise ValueError("V4 manifest contains an out-of-scope activity flag")
    return (
        "PASS: inputs and outputs hashed; schemas and row coverage verified; "
        "features, price-only targets and gross cash-held targets independently recomputed"
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--provenance", type=Path, required=True)
    parser.add_argument("--calendar", type=Path, required=True)
    parser.add_argument("--actions", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, required=True)
    args = parser.parse_args()
    print(verify_v4(
        args.output,
        args.raw,
        args.source_manifest,
        args.provenance,
        args.calendar,
        args.actions,
        args.evidence_root,
        set(V4_TICKERS),
    ))


if __name__ == "__main__":
    main()
