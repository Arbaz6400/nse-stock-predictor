"""Evidence-backed, timezone-aware PIT availability timestamp derivation."""
from __future__ import annotations

from datetime import datetime
from typing import Iterable


def require_aware(value: datetime | str, field: str) -> datetime:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError as exc:
            raise ValueError(f"{field} must be ISO-8601") from exc
    if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field} must include an explicit timezone")
    return value


def validate_source_lifecycle(*, public_available_at, captured_at, parsed_at, qa_completed_at) -> tuple[datetime, ...]:
    """Require actual, ordered publication/capture/parse/QA timestamps."""
    names = ("Public_Available_At", "Raw_Data_Captured_At", "Parse_Completed_At", "QA_Completed_At")
    values = tuple(require_aware(v, n) for v, n in zip(
        (public_available_at, captured_at, parsed_at, qa_completed_at), names
    ))
    if not values[0] <= values[1] <= values[2] <= values[3]:
        raise ValueError("source lifecycle timestamps are missing, contradictory or out of order")
    return values


def derive_feature_available_at(*, session_closed_at, source_lifecycle: Iterable[tuple], calendar_ready_at: Iterable, action_ready_at: Iterable = (), feature_computed_at) -> datetime:
    """Availability is the latest evidenced dependency and computation time."""
    source_lifecycle = tuple(source_lifecycle)
    calendar_ready_at = tuple(calendar_ready_at)
    action_ready_at = tuple(action_ready_at)
    if not source_lifecycle:
        raise ValueError("at least one evidenced source lifecycle is required")
    if not calendar_ready_at:
        raise ValueError("at least one evidenced calendar QA timestamp is required")
    dependencies = [require_aware(session_closed_at, "Session_Closed_At")]
    for index, lifecycle in enumerate(source_lifecycle):
        if len(lifecycle) != 5:
            raise ValueError(
                f"source lifecycle {index} must contain its session close plus publication/capture/parse/QA"
            )
        source_session_close = require_aware(lifecycle[0], f"source[{index}].Session_Closed_At")
        checked = validate_source_lifecycle(
            public_available_at=lifecycle[1], captured_at=lifecycle[2],
            parsed_at=lifecycle[3], qa_completed_at=lifecycle[4],
        )
        if source_session_close > checked[1]:
            raise ValueError("source session close must precede its raw capture")
        dependencies.append(source_session_close)
        dependencies.extend(checked)
    dependencies.extend(require_aware(v, "Calendar_QA_Completed_At") for v in calendar_ready_at)
    dependencies.extend(require_aware(v, "Corporate_Action_QA_Completed_At") for v in action_ready_at)
    computed = require_aware(feature_computed_at, "Feature_Computed_At")
    if computed < max(dependencies):
        raise ValueError("feature computation predates a required dependency")
    dependencies.append(computed)
    return max(dependencies)


def derive_label_ready_at(*, endpoint_session_closed_at, source_lifecycle: Iterable[tuple], calendar_ready_at: Iterable, action_ready_at: Iterable = (), label_computed_at) -> datetime:
    """Label readiness is the latest evidenced interval dependency/computation."""
    return derive_feature_available_at(
        session_closed_at=endpoint_session_closed_at,
        source_lifecycle=source_lifecycle,
        calendar_ready_at=calendar_ready_at,
        action_ready_at=action_ready_at,
        feature_computed_at=label_computed_at,
    )


def derive_data_ready_at(*, public_available_at, captured_at, parsed_at, qa_completed_at,
                         session_closed_at, calendar_qa_completed_at,
                         action_qa_completed_at: Iterable = ()) -> datetime:
    """Return the latest evidence-backed dependency readiness timestamp.

    The function deliberately excludes wall-clock build time: it represents
    when the source/calendar/action information was ready for a reproducible
    calculation, not when a particular machine happened to execute it.
    """
    lifecycle = validate_source_lifecycle(
        public_available_at=public_available_at,
        captured_at=captured_at,
        parsed_at=parsed_at,
        qa_completed_at=qa_completed_at,
    )
    closed = require_aware(session_closed_at, "Session_Closed_At")
    calendar_qa = require_aware(calendar_qa_completed_at, "Calendar_QA_Completed_At")
    if closed > lifecycle[1]:
        raise ValueError("session close must precede raw capture")
    dependencies = [*lifecycle, closed, calendar_qa]
    dependencies.extend(
        require_aware(value, "Corporate_Action_QA_Completed_At")
        for value in action_qa_completed_at
    )
    return max(dependencies)
