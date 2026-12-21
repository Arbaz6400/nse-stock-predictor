"""Multi-file Bhavcopy coverage analysis against an explicit verified calendar."""
from __future__ import annotations

import csv
from datetime import date, timedelta
from pathlib import Path
from typing import Iterable

from .actions import verify_evidence
from .intake import parse_bhavcopy_session, sha256_file
from .schemas import CALENDAR_COLUMNS, V4_TICKERS


def load_verified_open_sessions(calendar_path: Path, evidence_root: Path) -> tuple[str, list[date]]:
    """Load a structurally complete, hash-checked V4 calendar CSV.

    Hash checks establish byte integrity only. A reviewer must still confirm
    that the retained evidence substantively supports each classification.
    """
    with Path(calendar_path).open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != CALENDAR_COLUMNS:
            raise ValueError("Calendar has an unexpected V4 schema")
        rows = list(reader)
    if not rows:
        raise ValueError("Calendar is empty")
    if any(None in row or any(value is None for value in row.values()) for row in rows):
        raise ValueError("Calendar contains malformed rows")
    versions = {row["Calendar_Version"] for row in rows}
    if len(versions) != 1 or not next(iter(versions)):
        raise ValueError("Calendar must use one nonempty version")
    parsed: dict[date, dict] = {}
    for row in rows:
        day = date.fromisoformat(row["Date"])
        if day in parsed:
            raise ValueError(f"Duplicate calendar date: {day}")
        if row["Session_Status"] not in {"OPEN", "CLOSED"}:
            raise ValueError(f"{day}: invalid session status")
        if row["Verification_Status"] != "VERIFIED":
            raise ValueError(f"{day}: calendar row is not verified")
        if not row["Evidence_Path"] or not row["Evidence_SHA256"]:
            raise ValueError(f"{day}: calendar evidence reference is missing")
        verify_evidence(Path(evidence_root), row["Evidence_Path"], row["Evidence_SHA256"])
        parsed[day] = row
    ordered = sorted(parsed)
    expected = [ordered[0] + timedelta(days=i) for i in range((ordered[-1] - ordered[0]).days + 1)]
    if ordered != expected:
        raise ValueError("Calendar is missing one or more dates within its declared span")
    version = next(iter(versions))
    return version, [day for day in ordered if parsed[day]["Session_Status"] == "OPEN"]


def _longest_run(expected: list[date], present: set[date]) -> tuple[int, date | None, date | None]:
    """Longest run in exchange-session order (weekends/holidays do not break it)."""
    best_length = current_length = 0
    best_start = best_end = current_start = None
    for day in expected:
        if day in present:
            if current_length == 0:
                current_start = day
            current_length += 1
            if current_length > best_length:
                best_length, best_start, best_end = current_length, current_start, day
        else:
            current_length = 0
            current_start = None
    return best_length, best_start, best_end


def analyze_bhavcopy_coverage(
    paths: Iterable[Path],
    target_tickers: set[str],
    verified_open_sessions: Iterable[date],
) -> dict:
    """Analyse retained files without inferring sessions from filenames or weekdays.

    `verified_open_sessions` must come from a separately reviewed exchange calendar.
    This function checks sequence coverage against that explicit input; it does not
    establish the authenticity or completeness of the calendar evidence itself.
    """
    tickers = sorted({ticker.strip().upper() for ticker in target_tickers})
    supplied_sessions = list(verified_open_sessions)
    expected = sorted(set(supplied_sessions))
    if not tickers:
        raise ValueError("target_tickers must not be empty")
    if set(tickers) != set(V4_TICKERS):
        raise ValueError(f"coverage qualification requires the complete V4 universe: {list(V4_TICKERS)}")
    if not expected:
        raise ValueError("verified_open_sessions must be explicitly supplied")
    if len(expected) != len(supplied_sessions):
        raise ValueError("verified_open_sessions contains duplicate dates")

    by_date: dict[date, dict] = {}
    source_hashes: dict[str, str] = {}
    source_paths: dict[str, str] = {}
    for path in sorted((Path(item) for item in paths), key=lambda item: str(item)):
        day, observations = parse_bhavcopy_session(path, set(tickers))
        if day in by_date:
            raise ValueError(f"Multiple bhavcopy files claim the same session date: {day}")
        by_date[day] = observations
        source_hashes[day.isoformat()] = sha256_file(path)
        source_paths[day.isoformat()] = str(path)

    expected_set = set(expected)
    unexpected_dates = sorted(set(by_date) - expected_set)
    missing_source_dates = sorted(expected_set - set(by_date))
    per_ticker = {}
    all_complete_dates = set(by_date)
    for ticker in tickers:
        present = {
            day for day, observations in by_date.items()
            if ticker in observations
        }
        missing = sorted(expected_set - present)
        run_length, run_start, run_end = _longest_run(expected, present)
        per_ticker[ticker] = {
            "present_sessions": len(present & expected_set),
            "missing_sessions": [day.isoformat() for day in missing],
            "longest_contiguous_run_sessions": run_length,
            "longest_run_start": run_start.isoformat() if run_start else None,
            "longest_run_end": run_end.isoformat() if run_end else None,
        }
        all_complete_dates &= present

    common_length, common_start, common_end = _longest_run(expected, all_complete_dates)
    complete = not missing_source_dates and not unexpected_dates and all(
        not item["missing_sessions"] for item in per_ticker.values()
    )
    return {
        "schema_version": "1.0",
        "calendar_basis": "caller-supplied verified open sessions; not independently authenticated here",
        "target_tickers": tickers,
        "calendar_coverage_start": expected[0].isoformat(),
        "calendar_coverage_end": expected[-1].isoformat(),
        "expected_open_sessions": len(expected),
        "source_files": len(by_date),
        "source_file_path_by_date": dict(sorted(source_paths.items())),
        "source_file_sha256_by_date": dict(sorted(source_hashes.items())),
        "missing_source_dates": [day.isoformat() for day in missing_source_dates],
        "unexpected_source_dates": [day.isoformat() for day in unexpected_dates],
        "per_ticker": per_ticker,
        "common_complete_sessions": len(all_complete_dates & expected_set),
        "longest_common_contiguous_run_sessions": common_length,
        "longest_common_run_start": common_start.isoformat() if common_start else None,
        "longest_common_run_end": common_end.isoformat() if common_end else None,
        "complete_for_declared_calendar": complete,
    }
