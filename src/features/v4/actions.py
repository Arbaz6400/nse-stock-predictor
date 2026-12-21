"""Versioned, evidence-checked actions with strict point-in-time resolution."""

from __future__ import annotations

import csv
import hashlib
import re
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from .schemas import ACTION_COLUMNS, ACTION_TYPES

_SHA256 = re.compile(r"^[0-9a-f]{64}$")
_TICKER = re.compile(r"^[A-Z0-9._-]+$")
_PRICE_ACTIONS = {"SPLIT", "BONUS"}
_REVISION_STATES = {"ACTIVE", "RETRACTED"}


def parse_timestamp(value: str, field: str) -> datetime:
    try:
        parsed = datetime.fromisoformat(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be an ISO-8601 timestamp") from exc
    if parsed.tzinfo is None or parsed.utcoffset() is None:
        raise ValueError(f"{field} must include an explicit timezone and time")
    return parsed


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def verify_evidence(root: Path, relative_path: str, expected_hash: str) -> Path:
    if not _SHA256.fullmatch(expected_hash):
        raise ValueError("Evidence SHA-256 must be 64 lowercase hexadecimal characters")
    relative = Path(relative_path)
    if relative.is_absolute() or ".." in relative.parts:
        raise ValueError("Evidence path must be a safe relative path")
    root_resolved = root.resolve(strict=True)
    path = (root_resolved / relative).resolve(strict=True)
    if not path.is_file() or not path.is_relative_to(root_resolved):
        raise ValueError("Evidence path must resolve to a file within evidence root")
    if sha256_file(path) != expected_hash:
        raise ValueError(f"Evidence SHA-256 mismatch: {relative_path}")
    return path


def _validate_revision(event: dict[str, str], evidence_root: Path) -> None:
    if event["Ledger_Version"] != "4.1":
        raise ValueError(f"{event['Event_ID']}: unsupported ledger version")
    if not event["Event_ID"] or not event["Revision_ID"]:
        raise ValueError("Event_ID and Revision_ID must be nonempty")
    if not _TICKER.fullmatch(event["Ticker"]):
        raise ValueError(f"{event['Event_ID']}: invalid ticker")
    if event["Revision_Status"] not in _REVISION_STATES:
        raise ValueError(f"{event['Revision_ID']}: invalid revision status")
    if event["Evidence_Status"] not in {"VERIFIED", "UNRESOLVED"}:
        raise ValueError(f"{event['Revision_ID']}: invalid evidence status")
    if event["Event_Type"] not in ACTION_TYPES:
        raise ValueError(f"{event['Revision_ID']}: unsupported event type")
    if not event.get("Source_Reported_Event_Type", "").strip():
        raise ValueError(f"{event['Revision_ID']}: source-reported event wording is required")
    if event.get("Classification", "") != event["Event_Type"] and event["Event_Type"] != "UNRESOLVED":
        raise ValueError(f"{event['Revision_ID']}: normalized classification mismatch")

    if event["Effective_Date"]:
        date.fromisoformat(event["Effective_Date"])
    elif event["Event_Type"] != "UNRESOLVED":
        raise ValueError(f"{event['Revision_ID']}: effective date is required")
    published = parse_timestamp(
        event["Public_Available_At"],
        f"{event['Revision_ID']}.Public_Available_At",
    )
    qa_completed = parse_timestamp(
        event["QA_Completed_At"],
        f"{event['Revision_ID']}.QA_Completed_At",
    )
    if qa_completed < published:
        raise ValueError(f"{event['Revision_ID']}: action QA predates publication")
    if not event["Evidence_Path"]:
        raise ValueError(f"{event['Revision_ID']}: revision requires retained evidence")
    verify_evidence(evidence_root, event["Evidence_Path"], event["Evidence_SHA256"])
    if not event["QA_Evidence_Path"]:
        raise ValueError(f"{event['Revision_ID']}: QA lifecycle evidence is required")
    verify_evidence(evidence_root, event["QA_Evidence_Path"], event["QA_Evidence_SHA256"])

    if event["Event_Type"] == "UNRESOLVED" and event["Evidence_Status"] != "UNRESOLVED":
        raise ValueError(
            f"{event['Revision_ID']}: unresolved event type requires unresolved evidence status"
        )

    unresolved = (
        event["Evidence_Status"] == "UNRESOLVED"
        or event["Revision_Status"] == "RETRACTED"
    )
    if unresolved:
        if event["Event_Type"] != "UNRESOLVED":
            raise ValueError(
                f"{event['Revision_ID']}: unresolved/retracted terms cannot retain an event type"
            )
        if any(event[field] for field in (
            "Classification",
            "Share_Ratio_Numerator",
            "Share_Ratio_Denominator",
            "Cash_Dividend_Per_Share",
            "Record_Date", "Dividend_Currency", "Per_Share_Basis",
            "Dividend_Classification",
        )):
            raise ValueError(f"{event['Revision_ID']}: unresolved revision asserts event terms")
        return

    if event["Event_Type"] in _PRICE_ACTIONS:
        if event["Classification"] != event["Event_Type"]:
            raise ValueError(f"{event['Revision_ID']}: explicit legal classification is required")
        try:
            numerator = Decimal(event["Share_Ratio_Numerator"])
            denominator = Decimal(event["Share_Ratio_Denominator"])
        except InvalidOperation as exc:
            raise ValueError(f"{event['Revision_ID']}: invalid share ratio") from exc
        if not numerator.is_finite() or not denominator.is_finite():
            raise ValueError(f"{event['Revision_ID']}: share ratio must be finite")
        if numerator <= 0 or denominator <= 0:
            raise ValueError(f"{event['Revision_ID']}: share ratio must be positive")
        if any(event[field] for field in ("Cash_Dividend_Per_Share", "Record_Date", "Dividend_Currency", "Per_Share_Basis", "Dividend_Classification")):
            raise ValueError(f"{event['Revision_ID']}: share event cannot carry dividend terms")
    elif event["Event_Type"] == "DIVIDEND":
        if event["Classification"] != "DIVIDEND":
            raise ValueError(f"{event['Revision_ID']}: explicit dividend classification is required")
        if event["Share_Ratio_Numerator"] or event["Share_Ratio_Denominator"]:
            raise ValueError(f"{event['Revision_ID']}: dividend must not carry a share ratio")
        try:
            cash = Decimal(event["Cash_Dividend_Per_Share"])
        except InvalidOperation as exc:
            raise ValueError(f"{event['Revision_ID']}: invalid dividend amount") from exc
        if not cash.is_finite() or cash < 0:
            raise ValueError(f"{event['Revision_ID']}: dividend amount must be finite/nonnegative")
        if not event["Record_Date"]:
            raise ValueError(f"{event['Revision_ID']}: dividend record date is required")
        record_date = date.fromisoformat(event["Record_Date"])
        effective_date = date.fromisoformat(event["Effective_Date"])
        if record_date < effective_date:
            raise ValueError(f"{event['Revision_ID']}: record date cannot precede ex-date")
        if event["Dividend_Currency"] != "INR":
            raise ValueError(f"{event['Revision_ID']}: only INR cash dividends are supported")
        if event["Per_Share_Basis"] != "EX_DATE_SHARE":
            raise ValueError(f"{event['Revision_ID']}: EX_DATE_SHARE basis is required")
        if event["Dividend_Classification"] != "ORDINARY":
            raise ValueError(f"{event['Revision_ID']}: only explicitly ordinary dividends are supported")


def read_action_ledger(path: Path, evidence_root: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != ACTION_COLUMNS:
            raise ValueError("Corporate-action ledger has an unexpected schema")
        events = list(reader)

    if any(None in event or any(value is None for value in event.values()) for event in events):
        raise ValueError("Corporate-action ledger has malformed rows")
    revision_ids: set[str] = set()
    by_event: dict[str, list[dict[str, str]]] = {}
    for event in events:
        _validate_revision(event, evidence_root)
        if event["Revision_ID"] in revision_ids:
            raise ValueError("Revision_ID values must be globally unique")
        revision_ids.add(event["Revision_ID"])
        by_event.setdefault(event["Event_ID"], []).append(event)

    for event_id, revisions in by_event.items():
        revisions.sort(key=lambda item: parse_timestamp(
            item["Public_Available_At"], f"{item['Revision_ID']}.Public_Available_At"
        ))
        previous: dict[str, str] | None = None
        for revision in revisions:
            if previous is None:
                if revision["Supersedes_Revision_ID"]:
                    raise ValueError(f"{event_id}: first revision cannot supersede another revision")
            elif (
                revision["Supersedes_Revision_ID"] != previous["Revision_ID"]
                or revision["Ticker"] != previous["Ticker"]
                or parse_timestamp(revision["Public_Available_At"], revision["Revision_ID"])
                <= parse_timestamp(previous["Public_Available_At"], previous["Revision_ID"])
            ):
                raise ValueError(f"{event_id}: broken or non-chronological revision chain")
            previous = revision

    return sorted(events, key=lambda item: (
        item["Event_ID"],
        parse_timestamp(item["Public_Available_At"], item["Revision_ID"]),
    ))


def actions_as_of(
    ticker: str, available_at: datetime, events: list[dict[str, str]]
) -> list[dict[str, str]]:
    latest: dict[str, dict[str, str]] = {}
    for event in events:
        if event["Ticker"] != ticker:
            continue
        published = parse_timestamp(event["Public_Available_At"], event["Revision_ID"])
        qa_completed = parse_timestamp(event["QA_Completed_At"], f"{event['Revision_ID']}.QA_Completed_At")
        if max(published, qa_completed) > available_at:
            continue
        current = latest.get(event["Event_ID"])
        if current is None or published > parse_timestamp(
            current["Public_Available_At"], current["Revision_ID"]
        ):
            latest[event["Event_ID"]] = event
    return sorted(latest.values(), key=lambda event: event["Event_ID"])


def normalize_price(
    price: float,
    ticker: str,
    observation_date: date,
    as_of_date: date,
    available_at: datetime,
    events: list[dict[str, str]],
) -> tuple[float, list[str], str | None]:
    """Apply only the latest public, verified share-unit terms as of the cutoff."""
    result = price
    applied: list[str] = []
    for event in actions_as_of(ticker, available_at, events):
        if event["Revision_Status"] != "ACTIVE" or event["Evidence_Status"] != "VERIFIED":
            continue
        if event["Event_Type"] not in _PRICE_ACTIONS or not event["Effective_Date"]:
            continue
        effective = date.fromisoformat(event["Effective_Date"])
        if not observation_date < effective <= as_of_date:
            continue
        numerator = Decimal(event["Share_Ratio_Numerator"])
        denominator = Decimal(event["Share_Ratio_Denominator"])
        result *= float(denominator / numerator)
        applied.append(event["Revision_ID"])
    return result, applied, None


def event_blocker(
    ticker: str,
    start_date: date,
    end_date: date,
    available_at: datetime,
    events: list[dict[str, str]],
) -> str | None:
    """Block intervals crossing any public action not yet QA-qualified at cutoff."""
    latest_public: dict[str, dict[str, str]] = {}
    for event in events:
        if event["Ticker"] != ticker:
            continue
        published = parse_timestamp(event["Public_Available_At"], event["Revision_ID"])
        if published > available_at:
            continue
        current = latest_public.get(event["Event_ID"])
        if current is None or published > parse_timestamp(current["Public_Available_At"], current["Revision_ID"]):
            latest_public[event["Event_ID"]] = event
    for event in latest_public.values():
        qa_completed = parse_timestamp(event["QA_Completed_At"], f"{event['Revision_ID']}.QA_Completed_At")
        unresolved = (
            event["Revision_Status"] == "RETRACTED"
            or event["Evidence_Status"] == "UNRESOLVED"
            or event["Event_Type"] == "UNRESOLVED"
            or qa_completed > available_at
        )
        if not unresolved:
            continue
        effective_value = event["Effective_Date"]
        if not effective_value:
            return f"UNRESOLVED_ACTION:{event['Event_ID']}:{event['Revision_ID']}"
        effective = date.fromisoformat(effective_value)
        if start_date < effective <= end_date:
            return f"UNRESOLVED_ACTION:{event['Event_ID']}:{event['Revision_ID']}"
    return None


def action_volume_factor(
    revision_ids: list[str], events: list[dict[str, str]]
) -> float:
    """Convert historical volume to the share basis identified by revisions."""
    by_revision = {event["Revision_ID"]: event for event in events}
    factor = 1.0
    for revision_id in revision_ids:
        event = by_revision[revision_id]
        factor *= float(
            Decimal(event["Share_Ratio_Numerator"])
            / Decimal(event["Share_Ratio_Denominator"])
        )
    return factor


def price_return(start_price: float, end_price: float) -> float:
    """Price-only return. Cash distributions are intentionally excluded."""
    if start_price <= 0:
        raise ValueError("start_price must be positive")
    return end_price / start_price - 1.0


def shareholder_return(
    start_price: float,
    end_price: float,
    cash_distributions_per_initial_share: list[float],
) -> float:
    """Simple return if distributions are already known per initial share."""
    if start_price <= 0:
        raise ValueError("start_price must be positive")
    if any(cash < 0 for cash in cash_distributions_per_initial_share):
        raise ValueError("cash distributions cannot be negative")
    return (
        end_price + sum(cash_distributions_per_initial_share)
    ) / start_price - 1.0
