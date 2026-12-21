"""Deterministic, fail-closed V4 point-in-time dataset builder."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import os
import re
import shutil
import tempfile
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from . import SCHEMA_VERSION
from .actions import (
    action_volume_factor,
    actions_as_of,
    event_blocker,
    normalize_price,
    parse_timestamp,
    read_action_ledger,
    sha256_file,
    verify_evidence,
)
from .indicators import calculate_features
from .availability import derive_data_ready_at
from .dividends import CashDividend, ShareAction, gross_cash_held_tsr
from .schemas import (
    OUTPUT_MANIFEST_VERSION,
    ACTION_COLUMNS,
    CALENDAR_COLUMNS,
    EXCLUSION_COLUMNS,
    FEATURE_COLUMNS,
    FEATURE_OUTPUT_COLUMNS,
    PROVENANCE_COLUMNS,
    RAW_OBSERVATION_COLUMNS,
    RECONSTRUCTED_PRICE_COLUMNS,
    SOURCE_MANIFEST_KEYS,
    TARGET_OUTPUT_COLUMNS,
    V4_TICKERS,
    schema_document,
)

_HASH = re.compile(r"^[0-9a-f]{64}$")
_TICKER = re.compile(r"^[A-Z0-9._-]+$")
BUILD_VERSION = "4.2.0"
PARSER_INTERFACE_VERSION = "4.0"
_PIT03_BOUNDARY = date.fromisoformat("2025-08-26")


def _verify_bound_json_evidence(
    evidence_root: Path, relative_path: str, expected_hash: str, expected: dict[str, str], label: str
) -> None:
    evidence_path = verify_evidence(evidence_root, relative_path, expected_hash)
    try:
        payload = json.loads(evidence_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"{label}: lifecycle evidence must be valid JSON") from exc
    if not isinstance(payload, dict) or any(payload.get(key) != value for key, value in expected.items()):
        raise ValueError(f"{label}: lifecycle evidence does not bind the supplied timestamps/identity")


def _read_csv(path: Path, columns: tuple[str, ...]) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != columns:
            raise ValueError(f"{path}: unexpected CSV schema")
        rows = list(reader)
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError(f"{path}: malformed CSV row")
    return rows


def _read_source_manifest(path: Path, raw_path: Path, evidence_root: Path) -> dict[str, Any]:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError("Cannot read source manifest") from exc
    if not isinstance(manifest, dict) or set(manifest) != set(SOURCE_MANIFEST_KEYS):
        raise ValueError("Source manifest has missing or unexpected fields")
    if manifest["schema_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported source manifest schema version")
    if not manifest["source_id"]:
        raise ValueError("Source manifest source_id must be nonempty")
    if manifest["basis"] != "UNADJUSTED_OHLCV":
        raise ValueError("Source is not affirmatively declared unadjusted OHLCV")
    if manifest["verification_status"] != "VERIFIED":
        raise ValueError("Raw OHLCV source provenance is not verified")
    if not _HASH.fullmatch(str(manifest["raw_observations_sha256"])):
        raise ValueError("Invalid raw observation SHA-256")
    if sha256_file(raw_path) != manifest["raw_observations_sha256"]:
        raise ValueError("Raw observation SHA-256 does not match source manifest")
    if not manifest["parser_id"] or not manifest["parser_version"]:
        raise ValueError("Parser identity and version are required")
    if manifest["corporate_action_ledger_version"] != SCHEMA_VERSION:
        raise ValueError("Unsupported corporate-action ledger version")
    if not manifest["calendar_version"]:
        raise ValueError("Calendar version is required")
    verify_evidence(
        evidence_root,
        manifest["source_file_path"],
        manifest["source_file_sha256"],
    )
    verify_evidence(
        evidence_root,
        manifest["parser_path"],
        manifest["parser_sha256"],
    )
    verify_evidence(
        evidence_root,
        manifest["evidence_path"],
        manifest["evidence_sha256"],
    )
    return manifest


def _number(value: str, field: str, *, positive: bool = False) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be numeric") from exc
    if not math.isfinite(result) or (positive and result <= 0):
        raise ValueError(f"{field} must be finite and positive")
    return result


def _load_raw(path: Path) -> list[dict[str, Any]]:
    rows = _read_csv(path, RAW_OBSERVATION_COLUMNS)
    seen_ids: set[str] = set()
    seen_keys: set[tuple[str, date]] = set()
    parsed: list[dict[str, Any]] = []
    for source in rows:
        observation_id = source["Observation_ID"]
        ticker = source["Ticker"]
        if not observation_id or observation_id in seen_ids:
            raise ValueError("Observation_ID values must be nonempty and unique")
        if not _TICKER.fullmatch(ticker):
            raise ValueError(f"Invalid ticker: {ticker}")
        day = date.fromisoformat(source["Date"])
        key = (ticker, day)
        if key in seen_keys:
            raise ValueError(f"Duplicate ticker/date observation: {ticker} {day}")
        seen_ids.add(observation_id)
        seen_keys.add(key)
        row: dict[str, Any] = {
            "Observation_ID": observation_id,
            "Date": day,
            "Ticker": ticker,
        }
        for field in ("Open", "High", "Low", "Close", "Volume"):
            row[field] = _number(source[field], field, positive=True)
        if (
            row["Low"] > min(row["Open"], row["Close"])
            or row["High"] < max(row["Open"], row["Close"])
            or row["Low"] > row["High"]
        ):
            raise ValueError(f"{observation_id}: inconsistent OHLC range")
        parsed.append(row)
    return sorted(parsed, key=lambda row: (row["Ticker"], row["Date"]))


def _load_calendar(
    path: Path, evidence_root: Path, calendar_version: str
) -> tuple[dict[date, dict[str, Any]], list[dict[str, str]]]:
    rows = _read_csv(path, CALENDAR_COLUMNS)
    sessions: dict[date, dict[str, Any]] = {}
    for row in rows:
        if row["Calendar_Version"] != calendar_version:
            raise ValueError("Calendar row version does not match source manifest")
        day = date.fromisoformat(row["Date"])
        if day in sessions:
            raise ValueError(f"Duplicate calendar date: {day}")
        if row["Session_Status"] not in {"OPEN", "CLOSED"}:
            raise ValueError(f"{day}: invalid session status")
        published = parse_timestamp(row["Public_Available_At"], "calendar.Public_Available_At")
        qa_completed = parse_timestamp(row["QA_Completed_At"], "calendar.QA_Completed_At")
        if qa_completed < published:
            raise ValueError(f"{day}: calendar QA predates publication")
        session_closed = None
        if row["Session_Status"] == "OPEN":
            session_closed = parse_timestamp(row["Session_Closed_At"], "calendar.Session_Closed_At")
            if session_closed.date() != day:
                raise ValueError(f"{day}: session close timestamp date mismatch")
        elif row["Session_Closed_At"]:
            raise ValueError(f"{day}: closed session cannot have a session-close timestamp")
        available = max(published, qa_completed, *( [session_closed] if session_closed else [] ))
        verified = row["Verification_Status"] == "VERIFIED"
        evidence_ok = False
        if not verified:
            raise ValueError(f"{day}: session calendar must be independently verified")
        if not row["Evidence_Path"]:
            raise ValueError(f"{day}: verified calendar row requires evidence")
        verify_evidence(evidence_root, row["Evidence_Path"], row["Evidence_SHA256"])
        _verify_bound_json_evidence(
            evidence_root, row["Lifecycle_Evidence_Path"], row["Lifecycle_Evidence_SHA256"],
            {"calendar_date": day.isoformat(), "session_status": row["Session_Status"],
             "public_available_at": row["Public_Available_At"],
             "session_closed_at": row["Session_Closed_At"],
             "qa_completed_at": row["QA_Completed_At"]}, f"calendar {day}",
        )
        evidence_ok = True
        sessions[day] = {
            **row,
            "day": day,
            "available": available,
            "calendar_known_at": max(published, qa_completed),
            "qa_completed": qa_completed,
            "session_closed": session_closed,
            "verified": verified and evidence_ok,
        }
    if sessions:
        ordered_days = sorted(sessions)
        expected_days = [
            ordered_days[0] + timedelta(days=offset)
            for offset in range((ordered_days[-1] - ordered_days[0]).days + 1)
        ]
        if ordered_days != expected_days:
            raise ValueError("Calendar is missing one or more dates within its declared span")
    return sessions, rows


def _load_provenance(
    path: Path,
    raw_rows: list[dict[str, Any]],
    source_id: str,
    source_file_sha256: str,
    sessions: dict[date, dict[str, Any]],
    evidence_root: Path,
) -> tuple[dict[str, dict[str, Any]], list[dict[str, str]]]:
    rows = _read_csv(path, PROVENANCE_COLUMNS)
    raw_by_id = {row["Observation_ID"]: row for row in raw_rows}
    provenance: dict[str, dict[str, Any]] = {}
    for row in rows:
        observation_id = row["Observation_ID"]
        if observation_id not in raw_by_id or observation_id in provenance:
            raise ValueError(f"Unexpected or duplicate provenance row: {observation_id}")
        if row["Source_ID"] != source_id:
            raise ValueError(f"{observation_id}: source ID does not match manifest")
        if row["Source_File_SHA256"] != source_file_sha256:
            raise ValueError(f"{observation_id}: source-file hash does not match manifest")
        status = row["Evidence_Status"] == "VERIFIED"
        raw_unadjusted = row["Raw_Unadjusted_OHLCV"] == "true"
        evidence_ok = False
        available = None
        raw = raw_by_id[observation_id]
        session = sessions.get(raw["Date"])
        calendar_ok = False
        if status and raw_unadjusted:
            published = parse_timestamp(row["Public_Available_At"], "Public_Available_At")
            captured = parse_timestamp(row["Raw_Data_Captured_At"], "Raw_Data_Captured_At")
            parsed_at = parse_timestamp(row["Parse_Completed_At"], "Parse_Completed_At")
            qa_completed = parse_timestamp(row["QA_Completed_At"], "QA_Completed_At")
            if not published <= captured <= parsed_at <= qa_completed:
                raise ValueError(f"{observation_id}: source lifecycle timestamps are out of order")
            if not row["Evidence_Path"]:
                raise ValueError(f"{observation_id}: verified provenance requires evidence")
            verify_evidence(evidence_root, row["Evidence_Path"], row["Evidence_SHA256"])
            if not row["Lifecycle_Evidence_Path"]:
                raise ValueError(f"{observation_id}: lifecycle evidence is required")
            _verify_bound_json_evidence(
                evidence_root, row["Lifecycle_Evidence_Path"], row["Lifecycle_Evidence_SHA256"],
                {"observation_id": observation_id, "public_available_at": row["Public_Available_At"],
                 "raw_data_captured_at": row["Raw_Data_Captured_At"],
                 "parse_completed_at": row["Parse_Completed_At"],
                 "qa_completed_at": row["QA_Completed_At"]}, observation_id,
            )
            evidence_ok = True
            calendar_ok = bool(
                session
                and session["Session_Status"] == "OPEN"
                and session["verified"]
                and session["session_closed"] is not None
                and session["session_closed"] <= captured
            )
            if calendar_ok and session is not None:
                available = derive_data_ready_at(
                    public_available_at=row["Public_Available_At"],
                    captured_at=row["Raw_Data_Captured_At"],
                    parsed_at=row["Parse_Completed_At"],
                    qa_completed_at=row["QA_Completed_At"],
                    session_closed_at=session["session_closed"],
                    calendar_qa_completed_at=session["qa_completed"],
                )
        provenance[observation_id] = {
            **row,
            "available": available,
            "eligible": status and raw_unadjusted and evidence_ok and calendar_ok,
            "calendar_ok": calendar_ok,
        }
    if set(provenance) != set(raw_by_id):
        missing = sorted(set(raw_by_id) - set(provenance))
        raise ValueError(f"Missing observation provenance rows: {missing[:5]}")
    return provenance, rows


def _wire_raw(row: dict[str, Any]) -> dict[str, str]:
    return {
        field: row[field].isoformat() if field == "Date" else str(row[field])
        for field in RAW_OBSERVATION_COLUMNS
    }


def _wire_provenance(row: dict[str, str]) -> dict[str, str]:
    return {field: row[field] for field in PROVENANCE_COLUMNS}


def _append_exclusion(
    exclusions: list[dict[str, str]],
    observation: dict[str, Any],
    scope: str,
    reason: str,
    blocker: str = "",
) -> None:
    if blocker in {"PIT-02", "PIT-03"}:
        reason_code = "KNOWN_PIT_QUARANTINE"
    elif reason.startswith("UNRESOLVED_ACTION:"):
        reason_code = "UNRESOLVED_CORPORATE_ACTION"
    elif reason.startswith("ACTION_NOT_PUBLIC_AS_OF:"):
        reason_code = "ACTION_NOT_PUBLIC_AS_OF"
    elif reason.isupper() and all(char.isalnum() or char == "_" for char in reason):
        reason_code = reason
    else:
        reason_code = "FEATURE_CALCULATION_ERROR"
    exclusions.append({
        "Observation_ID": observation["Observation_ID"],
        "Ticker": observation["Ticker"],
        "Date": observation["Date"].isoformat(),
        "Scope": scope,
        "Reason_Code": reason_code,
        "Reason": reason,
        "Blocker_ID": blocker,
    })


def _policy_feature_blocker(ticker: str, history: list[dict[str, Any]]) -> tuple[str, str] | None:
    # PIT-02 is a ticker-wide fail-closed policy, not a date-window quarantine.
    # Keep raw observations available for audit, but never qualify RELIANCE
    # features while the event identity/terms remain unresolved.
    if ticker == "RELIANCE":
        return "PIT-02", "RELIANCE ticker-wide exclusion: historical adjustment identity/terms unresolved"
    if ticker == "HDFCBANK" and history[-1]["Date"] >= _PIT03_BOUNDARY:
        return "PIT-03", "HDFCBANK 2025 corporate-action classification unresolved"
    return None


def _policy_target_blocker(ticker: str, interval: list[dict[str, Any]]) -> tuple[str, str] | None:
    # No RELIANCE target interval is eligible, irrespective of its dates.
    if ticker == "RELIANCE":
        return "PIT-02", "RELIANCE ticker-wide exclusion: historical adjustment identity/terms unresolved"
    if ticker == "HDFCBANK" and interval[-1]["Date"] >= _PIT03_BOUNDARY:
        return "PIT-03", "Target endpoint is at/after unresolved HDFCBANK event boundary"
    return None


def _feature_row(
    observation: dict[str, Any],
    history: list[dict[str, Any]],
    history_issue: str | None,
    provenance: dict[str, dict[str, Any]],
    events: list[dict[str, str]],
    exclusions: list[dict[str, str]],
    reconstructed: list[dict[str, str]],
) -> dict[str, str]:
    result = {
        "Observation_ID": observation["Observation_ID"],
        "Date": observation["Date"].isoformat(),
        "Ticker": observation["Ticker"],
        "Feature_Available_At": "",
        "Feature_Eligible": "false",
        "Ineligibility_Reason": "",
        **{field: "" for field in FEATURE_COLUMNS},
    }
    if not provenance[observation["Observation_ID"]]["eligible"]:
        result["Ineligibility_Reason"] = "SOURCE_NOT_ELIGIBLE"
        _append_exclusion(exclusions, observation, "FEATURE", "SOURCE_NOT_ELIGIBLE")
        return result
    result["Feature_Available_At"] = provenance[observation["Observation_ID"]]["available"].isoformat()
    if history_issue:
        result["Ineligibility_Reason"] = history_issue
        _append_exclusion(exclusions, observation, "FEATURE", history_issue)
        return result
    window = history[-21:]
    if any(not provenance[row["Observation_ID"]]["eligible"] for row in window):
        result["Ineligibility_Reason"] = "HISTORY_SOURCE_NOT_ELIGIBLE"
        _append_exclusion(exclusions, observation, "FEATURE", "HISTORY_SOURCE_NOT_ELIGIBLE")
        return result
    cutoff = provenance[observation["Observation_ID"]]["available"]
    if any(provenance[row["Observation_ID"]]["available"] > cutoff for row in window):
        result["Ineligibility_Reason"] = "HISTORY_NOT_PUBLIC_AS_OF"
        _append_exclusion(exclusions, observation, "FEATURE", "HISTORY_NOT_PUBLIC_AS_OF")
        return result
    policy = _policy_feature_blocker(observation["Ticker"], window)
    if policy:
        result["Ineligibility_Reason"] = policy[1]
        _append_exclusion(exclusions, observation, "FEATURE", policy[1], policy[0])
        return result
    blocked = event_blocker(
        observation["Ticker"], window[0]["Date"], observation["Date"], cutoff, events
    )
    if blocked:
        result["Ineligibility_Reason"] = blocked
        _append_exclusion(exclusions, observation, "FEATURE", blocked, blocked.split(":")[-1])
        return result

    normalized: list[dict[str, float]] = []
    reconstructed_rows: list[dict[str, str]] = []
    for row in window:
        prices: dict[str, float] = {}
        row_action_ids: set[str] = set()
        for field in ("Open", "High", "Low", "Close"):
            value, applied, error = normalize_price(
                row[field],
                observation["Ticker"],
                row["Date"],
                observation["Date"],
                cutoff,
                events,
            )
            if error:
                result["Ineligibility_Reason"] = error
                _append_exclusion(exclusions, observation, "FEATURE", error)
                return result
            prices[field] = value
            row_action_ids.update(applied)
        volume_factor = action_volume_factor(sorted(row_action_ids), events)
        normalized_row = {
            **prices,
            "Volume": row["Volume"] * volume_factor,
        }
        normalized.append(normalized_row)
        reconstructed_rows.append({
            "As_Of_Observation_ID": observation["Observation_ID"],
            "As_Of_Date": observation["Date"].isoformat(),
            "Price_Observation_ID": row["Observation_ID"],
            "Price_Date": row["Date"].isoformat(),
            "Ticker": observation["Ticker"],
            **{field: format(normalized_row[field], ".17g")
               for field in ("Open", "High", "Low", "Close", "Volume")},
            "As_Of_Available_At": result["Feature_Available_At"],
            "Applied_Event_IDs": "|".join(sorted(row_action_ids)),
            "Price_Basis": (
                "SPLIT_BONUS_NORMALIZED" if row_action_ids else "RAW_UNADJUSTED"
            ),
        })
    try:
        values = calculate_features(normalized)
    except ValueError as exc:
        result["Ineligibility_Reason"] = str(exc)
        _append_exclusion(exclusions, observation, "FEATURE", str(exc))
        return result
    reconstructed.extend(reconstructed_rows)
    result["Feature_Eligible"] = "true"
    for field, value in values.items():
        result[field] = format(value, ".17g")
    return result


def _target_row(
    observation: dict[str, Any],
    row_by_date: dict[date, dict[str, Any]],
    calendar_dates: list[date],
    sessions: dict[date, dict[str, Any]],
    provenance: dict[str, dict[str, Any]],
    events: list[dict[str, str]],
    exclusions: list[dict[str, str]],
) -> dict[str, str]:
    result = {
        "Observation_ID": observation["Observation_ID"],
        "Date": observation["Date"].isoformat(),
        "Ticker": observation["Ticker"],
        "Target_End_Date": "",
        "Target_Available_At": "",
        "Target_Eligible": "false",
        "Ineligibility_Reason": "",
        "Price_Return_5_Session": "",
        "Gross_Cash_Held_Return_5_Session": "",
        "Gross_Cash_Held_Eligible": "false",
        "Gross_Cash_Held_Ineligibility_Reason": "PRICE_TARGET_NOT_ELIGIBLE",
    }
    future_sessions = [day for day in calendar_dates if day > observation["Date"]][:5]
    if len(future_sessions) < 5:
        reason = "FIFTH_SUBSEQUENT_SESSION_UNAVAILABLE"
        result["Ineligibility_Reason"] = reason
        _append_exclusion(exclusions, observation, "TARGET", reason)
        return result
    endpoint = future_sessions[-1]
    result["Target_End_Date"] = endpoint.isoformat()
    interval_dates = [observation["Date"], *future_sessions]
    interval = [row_by_date.get(day) for day in interval_dates]
    if any(row is None for row in interval):
        reason = "TARGET_OBSERVATION_MISSING"
        result["Ineligibility_Reason"] = reason
        _append_exclusion(exclusions, observation, "TARGET", reason)
        return result
    bars = [row for row in interval if row is not None]
    endpoint_provenance = provenance[bars[-1]["Observation_ID"]]
    result["Target_Available_At"] = (
        endpoint_provenance["available"].isoformat()
        if endpoint_provenance["available"] is not None else ""
    )
    if any(not provenance[row["Observation_ID"]]["eligible"] for row in bars):
        reason = "TARGET_SOURCE_NOT_ELIGIBLE"
        result["Ineligibility_Reason"] = reason
        _append_exclusion(exclusions, observation, "TARGET", reason)
        return result
    cutoff = endpoint_provenance["available"]
    if any(provenance[row["Observation_ID"]]["available"] > cutoff for row in bars):
        reason = "TARGET_DATA_NOT_PUBLIC_AS_OF_END"
        result["Ineligibility_Reason"] = reason
        _append_exclusion(exclusions, observation, "TARGET", reason)
        return result
    if any(
        not sessions[day]["verified"] or sessions[day]["available"] > cutoff
        for day in future_sessions
    ):
        reason = "TARGET_CALENDAR_NOT_VERIFIED_AS_OF_END"
        result["Ineligibility_Reason"] = reason
        _append_exclusion(exclusions, observation, "TARGET", reason)
        return result
    policy = _policy_target_blocker(observation["Ticker"], bars)
    if policy:
        result["Ineligibility_Reason"] = policy[1]
        _append_exclusion(exclusions, observation, "TARGET", policy[1], policy[0])
        return result
    blocked = event_blocker(
        observation["Ticker"], observation["Date"], endpoint, cutoff, events
    )
    if blocked:
        result["Ineligibility_Reason"] = blocked
        _append_exclusion(exclusions, observation, "TARGET", blocked, blocked.split(":")[-1])
        return result
    start_close, _, error = normalize_price(
        bars[0]["Close"],
        observation["Ticker"],
        observation["Date"],
        endpoint,
        cutoff,
        events,
    )
    if error:
        result["Ineligibility_Reason"] = error
        _append_exclusion(exclusions, observation, "TARGET", error)
        return result
    from .actions import price_return

    result["Price_Return_5_Session"] = format(
        price_return(start_close, bars[-1]["Close"]), ".17g"
    )
    result["Target_Eligible"] = "true"

    # The gross cash-held return is a separate label. It never alters the
    # existing price-only target or reconstructed price series.
    visible_actions = actions_as_of(observation["Ticker"], cutoff, events)
    interval_actions = [
        event for event in visible_actions
        if event["Revision_Status"] == "ACTIVE"
        and event["Evidence_Status"] == "VERIFIED"
        and event["Effective_Date"]
        and observation["Date"] < date.fromisoformat(event["Effective_Date"]) <= endpoint
    ]
    dividends = [
        CashDividend(
            ex_date=date.fromisoformat(event["Effective_Date"]),
            record_date=date.fromisoformat(event["Record_Date"]),
            gross_cash_per_share=Decimal(event["Cash_Dividend_Per_Share"]),
            currency=event["Dividend_Currency"],
            per_share_basis=event["Per_Share_Basis"],
            verified=True,
            ordinary=event["Dividend_Classification"] == "ORDINARY",
            event_id=event["Event_ID"],
        )
        for event in interval_actions if event["Event_Type"] == "DIVIDEND"
    ]
    share_actions = [
        ShareAction(
            effective_date=date.fromisoformat(event["Effective_Date"]),
            numerator=Decimal(event["Share_Ratio_Numerator"]),
            denominator=Decimal(event["Share_Ratio_Denominator"]),
            verified=True,
            event_id=event["Event_ID"],
        )
        for event in interval_actions if event["Event_Type"] in {"SPLIT", "BONUS"}
    ]
    try:
        for dividend_event in dividends:
            record_session = sessions.get(dividend_event.record_date)
            if (
                record_session is None
                or record_session["Session_Status"] != "OPEN"
                or not record_session["verified"]
                or record_session["calendar_known_at"] > cutoff
            ):
                raise ValueError("dividend record date lacks verified, as-of open-session evidence")
        gross_return = gross_cash_held_tsr(
            entry_close=bars[0]["Close"],
            exit_close=bars[-1]["Close"],
            start_date=observation["Date"],
            exit_date=endpoint,
            dividends=dividends,
            share_actions=share_actions,
        )
    except (ValueError, ArithmeticError) as exc:
        result["Gross_Cash_Held_Ineligibility_Reason"] = f"DIVIDEND_LABEL_BLOCKED:{exc}"
    else:
        result["Gross_Cash_Held_Return_5_Session"] = format(gross_return, ".17g")
        result["Gross_Cash_Held_Eligible"] = "true"
        result["Gross_Cash_Held_Ineligibility_Reason"] = ""
    return result


def _write_csv(path: Path, columns: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    with path.open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _build_sha256() -> str:
    digest = hashlib.sha256()
    for path in sorted(Path(__file__).parent.glob("*.py")):
        digest.update(path.name.encode("utf-8"))
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()


def _configuration_sha256(allowed_tickers: set[str]) -> str:
    configuration = {
        "schemas": schema_document(),
        "allowed_tickers": sorted(allowed_tickers),
        "build_version": BUILD_VERSION,
        "parser_interface_version": PARSER_INTERFACE_VERSION,
        "pit02_policy": "RELIANCE_TICKER_WIDE_FAIL_CLOSED",
        "pit03_boundary": _PIT03_BOUNDARY.isoformat(),
        "feature_history_sessions": 21,
        "target_horizon_sessions": 5,
    }
    encoded = json.dumps(configuration, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def build_v4(
    raw_path: Path,
    source_manifest_path: Path,
    provenance_path: Path,
    calendar_path: Path,
    actions_path: Path,
    evidence_root: Path,
    output_dir: Path,
    allowed_tickers: set[str] | None = None,
) -> dict[str, Any]:
    output_dir = output_dir.absolute()
    if output_dir.exists():
        raise FileExistsError(f"Refusing to overwrite existing V4 output: {output_dir}")
    raw_path = raw_path.resolve(strict=True)
    source_manifest_path = source_manifest_path.resolve(strict=True)
    evidence_root = evidence_root.resolve(strict=True)
    source_manifest = _read_source_manifest(source_manifest_path, raw_path, evidence_root)
    provenance_path = provenance_path.resolve(strict=True)
    calendar_path = calendar_path.resolve(strict=True)
    actions_path = actions_path.resolve(strict=True)

    allowed_tickers = set(V4_TICKERS) if allowed_tickers is None else {
        ticker.strip().upper() for ticker in allowed_tickers
    }
    if not allowed_tickers:
        raise ValueError("V4 universe must not be empty")
    raw_rows = _load_raw(raw_path)
    unexpected_tickers = sorted({row["Ticker"] for row in raw_rows} - allowed_tickers)
    if unexpected_tickers:
        raise ValueError(f"Raw source contains tickers outside the V4 universe: {unexpected_tickers}")
    sessions, _ = _load_calendar(
        calendar_path, evidence_root, source_manifest["calendar_version"]
    )
    provenance, provenance_rows = _load_provenance(
        provenance_path,
        raw_rows,
        source_manifest["source_id"],
        source_manifest["source_file_sha256"],
        sessions,
        evidence_root,
    )
    events = read_action_ledger(actions_path, evidence_root)
    for event in events:
        _verify_bound_json_evidence(
            evidence_root, event["QA_Evidence_Path"], event["QA_Evidence_SHA256"],
            {"event_id": event["Event_ID"], "revision_id": event["Revision_ID"],
             "public_available_at": event["Public_Available_At"],
             "qa_completed_at": event["QA_Completed_At"]}, event["Revision_ID"],
        )

    exclusions: list[dict[str, str]] = []
    source_rows_by_ticker: dict[str, list[dict[str, Any]]] = {}
    for row in raw_rows:
        row_provenance = provenance[row["Observation_ID"]]
        if not row_provenance["eligible"]:
            reason = (
                "PROVENANCE_NOT_VERIFIED"
                if row_provenance["Evidence_Status"] != "VERIFIED"
                or row_provenance["Raw_Unadjusted_OHLCV"] != "true"
                else "SESSION_NOT_VERIFIED_OR_NOT_PUBLIC"
            )
            _append_exclusion(exclusions, row, "SOURCE", reason)
        source_rows_by_ticker.setdefault(row["Ticker"], []).append(row)

    raw_wires = [_wire_raw(row) for row in raw_rows]
    provenance_wires = sorted(
        (_wire_provenance(row) for row in provenance_rows),
        key=lambda row: row["Observation_ID"],
    )
    reconstructed: list[dict[str, str]] = []
    features: list[dict[str, str]] = []
    targets: list[dict[str, str]] = []
    calendar_dates = sorted(
        day for day, row in sessions.items()
        if row["Session_Status"] == "OPEN" and row["verified"]
    )
    for ticker_rows in sorted(source_rows_by_ticker.values(), key=lambda rows: rows[0]["Ticker"]):
        by_date = {row["Date"]: row for row in ticker_rows}
        for row in ticker_rows:
            prior_sessions = [day for day in calendar_dates if day <= row["Date"]][-21:]
            if len(prior_sessions) < 21:
                history_issue = "INSUFFICIENT_HISTORY_21"
                history = [by_date[day] for day in prior_sessions if day in by_date]
            elif any(day not in by_date for day in prior_sessions):
                history_issue = "HISTORY_SESSION_MISSING"
                history = [by_date[day] for day in prior_sessions if day in by_date]
            else:
                history_issue = None
                history = [by_date[day] for day in prior_sessions]
            features.append(_feature_row(
                row, history, history_issue, provenance, events, exclusions, reconstructed
            ))
            targets.append(_target_row(
                row,
                by_date,
                calendar_dates,
                sessions,
                provenance,
                events,
                exclusions,
            ))

    features.sort(key=lambda row: (row["Date"], row["Ticker"]))
    targets.sort(key=lambda row: (row["Date"], row["Ticker"]))
    reconstructed.sort(key=lambda row: (
        row["As_Of_Date"], row["Ticker"], row["Price_Date"], row["As_Of_Observation_ID"]
    ))
    exclusions.sort(key=lambda row: (
        row["Date"], row["Ticker"], row["Scope"], row["Reason"], row["Observation_ID"]
    ))

    action_wires = [dict(row) for row in events]
    if not set(calendar_dates):
        raise ValueError("No verified open NSE sessions are available")

    output_rows: dict[str, tuple[tuple[str, ...], list[dict[str, str]]]] = {
        "raw_observations_v4.csv": (RAW_OBSERVATION_COLUMNS, raw_wires),
        "source_provenance_v4.csv": (PROVENANCE_COLUMNS, provenance_wires),
        "corporate_action_ledger_v4.csv": (ACTION_COLUMNS, action_wires),
        "reconstructed_prices_v4.csv": (RECONSTRUCTED_PRICE_COLUMNS, reconstructed),
        "features_v4.csv": (FEATURE_OUTPUT_COLUMNS, features),
        "targets_v4.csv": (TARGET_OUTPUT_COLUMNS, targets),
        "exclusions_v4.csv": (EXCLUSION_COLUMNS, exclusions),
    }
    eligible_features = sum(row["Feature_Eligible"] == "true" for row in features)
    eligible_targets = sum(row["Target_Eligible"] == "true" for row in targets)
    eligible_gross_targets = sum(row["Gross_Cash_Held_Eligible"] == "true" for row in targets)
    manifest: dict[str, Any] = {
        "schema_version": OUTPUT_MANIFEST_VERSION,
        "dataset": "nse_point_in_time_v4",
        "universe": sorted(allowed_tickers),
        "status": (
            "PIT_CANDIDATE_RESEARCH_ONLY"
            if eligible_features and eligible_targets
            else "INFRASTRUCTURE_ONLY_NO_ELIGIBLE_DATASET"
        ),
        "source_manifest_sha256": sha256_file(source_manifest_path),
        "raw_observations_sha256": sha256_file(raw_path),
        "source_provenance_sha256": sha256_file(provenance_path),
        "session_calendar_sha256": sha256_file(calendar_path),
        "corporate_action_ledger_sha256": sha256_file(actions_path),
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
        "build_version": BUILD_VERSION,
        "build_sha256": _build_sha256(),
        "configuration_sha256": _configuration_sha256(allowed_tickers),
        "rows": len(raw_rows),
        "feature_eligible_rows": eligible_features,
        "target_eligible_rows": eligible_targets,
        "gross_cash_held_eligible_rows": eligible_gross_targets,
        "feature_columns": list(FEATURE_COLUMNS),
        "target": "Price_Return_5_Session",
        "secondary_target": "Gross_Cash_Held_Return_5_Session",
        "target_includes_dividends": False,
        "secondary_target_includes_dividends": True,
        "dividend_accounting": "separate gross cash-held INR ordinary dividend return; no reinvestment",
        "training_performed": False,
        "backtesting_performed": False,
        "predictions_generated": False,
        "network_access_performed": False,
        "artifacts": {},
    }

    output_dir.parent.mkdir(parents=True, exist_ok=True)
    staging = Path(tempfile.mkdtemp(prefix=".v4-build-", dir=output_dir.parent))
    try:
        for name, (columns, rows) in output_rows.items():
            path = staging / name
            _write_csv(path, columns, rows)
            manifest["artifacts"][name] = {
                "sha256": sha256_file(path),
                "rows": len(rows),
                "columns": list(columns),
            }
        with (staging / "manifest.json").open("x", encoding="utf-8", newline="") as stream:
            json.dump(manifest, stream, indent=2, sort_keys=True)
            stream.write("\n")
        if output_dir.exists():
            raise FileExistsError(f"Refusing to overwrite existing V4 output: {output_dir}")
        os.rename(staging, output_dir)
    except BaseException:
        if staging.exists():
            shutil.rmtree(staging)
        raise
    return manifest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", type=Path, required=True)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--provenance", type=Path, required=True)
    parser.add_argument("--calendar", type=Path, required=True)
    parser.add_argument("--actions", type=Path, required=True)
    parser.add_argument("--evidence-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build_v4(
        args.raw,
        args.source_manifest,
        args.provenance,
        args.calendar,
        args.actions,
        args.evidence_root,
        args.output,
        set(V4_TICKERS),
    ), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
