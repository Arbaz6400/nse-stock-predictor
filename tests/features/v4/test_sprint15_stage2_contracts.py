from datetime import date, datetime, timezone, timedelta
from decimal import Decimal

import pytest

from src.features.v4.dividends import CashDividend, ShareAction, gross_cash_held_tsr
from src.features.v4.availability import (
    validate_source_lifecycle, derive_feature_available_at, derive_label_ready_at,
)

UTC = timezone.utc

def ts(hour):
    return datetime(2025, 1, 2, hour, tzinfo=UTC)


def test_cash_dividend_added_without_reinvestment():
    d = CashDividend(date(2025,1,3), date(2025,1,6), Decimal("5"), "INR", "EX_DATE_SHARE")
    result = gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,7),
        entry_close=Decimal("100"), exit_close=Decimal("96"), dividends=[d])
    assert result == Decimal("0.01")


def test_starting_on_ex_date_gets_no_dividend():
    with pytest.raises(ValueError, match="outside"):
        gross_cash_held_tsr(start_date=date(2025,1,3), exit_date=date(2025,1,7),
            entry_close=Decimal("100"), exit_close=Decimal("96"), dividends=[
                CashDividend(date(2025,1,3), date(2025,1,6), Decimal("5"), "INR", "EX_DATE_SHARE")])


def test_split_before_ex_date_changes_entitlement_and_exit_shares():
    d = CashDividend(date(2025,1,5), date(2025,1,7), Decimal("2"), "INR", "EX_DATE_SHARE")
    s = ShareAction(date(2025,1,4), Decimal("2"), Decimal("1"))
    result = gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,8),
        entry_close=Decimal("100"), exit_close=Decimal("48"), dividends=[d], share_actions=[s])
    assert result == Decimal("0")


@pytest.mark.parametrize("currency,basis", [("USD", "EX_DATE_SHARE"), ("INR", "RECORD_DATE_SHARE"), ("", "")])
def test_unknown_dividend_currency_or_basis_fails(currency, basis):
    d = CashDividend(date(2025,1,3), date(2025,1,6), Decimal("1"), currency, basis)
    with pytest.raises(ValueError, match="only INR"):
        gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,7),
            entry_close=Decimal("100"), exit_close=Decimal("100"), dividends=[d])


def test_special_dividend_fails():
    d = CashDividend(date(2025,1,3), date(2025,1,6), Decimal("1"), "INR", "EX_DATE_SHARE", ordinary=False)
    with pytest.raises(ValueError, match="non-ordinary"):
        gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,7),
            entry_close=Decimal("100"), exit_close=Decimal("100"), dividends=[d])


def test_unverified_dividend_fails():
    d = CashDividend(date(2025,1,3), date(2025,1,6), Decimal("1"), "INR", "EX_DATE_SHARE", verified=False)
    with pytest.raises(ValueError, match="unverified"):
        gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,7),
            entry_close=Decimal("100"), exit_close=Decimal("100"), dividends=[d])


def test_same_day_split_dividend_fails_closed():
    d = CashDividend(date(2025,1,4), date(2025,1,7), Decimal("1"), "INR", "EX_DATE_SHARE")
    s = ShareAction(date(2025,1,4), Decimal("2"), Decimal("1"))
    with pytest.raises(ValueError, match="same-day"):
        gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,8),
            entry_close=Decimal("100"), exit_close=Decimal("50"), dividends=[d], share_actions=[s])


def test_unverified_share_action_fails():
    s = ShareAction(date(2025,1,4), Decimal("2"), Decimal("1"), verified=False)
    with pytest.raises(ValueError, match="unverified share action"):
        gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,8),
            entry_close=Decimal("100"), exit_close=Decimal("50"), dividends=[], share_actions=[s])


def test_record_date_before_ex_date_fails():
    d = CashDividend(date(2025,1,4), date(2025,1,3), Decimal("1"), "INR", "EX_DATE_SHARE")
    with pytest.raises(ValueError, match="record date"):
        gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,8),
            entry_close=Decimal("100"), exit_close=Decimal("100"), dividends=[d])


def test_dividend_outside_interval_rejected():
    d = CashDividend(date(2025,1,9), date(2025,1,10), Decimal("1"), "INR", "EX_DATE_SHARE")
    with pytest.raises(ValueError, match="outside"):
        gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,8),
            entry_close=Decimal("100"), exit_close=Decimal("100"), dividends=[d])


def test_zero_entry_close_rejected():
    with pytest.raises(ValueError):
        gross_cash_held_tsr(start_date=date(2025,1,2), exit_date=date(2025,1,8),
            entry_close=Decimal("0"), exit_close=Decimal("100"), dividends=[])


def test_source_lifecycle_order_validates():
    assert validate_source_lifecycle(public_available_at=ts(10), captured_at=ts(11),
        parsed_at=ts(12), qa_completed_at=ts(13))[-1] == ts(13)


@pytest.mark.parametrize("values", [
    (ts(11), ts(10), ts(12), ts(13)),
    (ts(10), ts(12), ts(11), ts(13)),
    (ts(10), ts(11), ts(13), ts(12)),
])
def test_source_lifecycle_out_of_order_fails(values):
    with pytest.raises(ValueError, match="out of order"):
        validate_source_lifecycle(public_available_at=values[0], captured_at=values[1],
            parsed_at=values[2], qa_completed_at=values[3])


def test_naive_timestamp_fails():
    with pytest.raises(ValueError, match="timezone"):
        validate_source_lifecycle(public_available_at=datetime(2025,1,2,10), captured_at=ts(11),
            parsed_at=ts(12), qa_completed_at=ts(13))


def test_feature_available_is_latest_dependency():
    result = derive_feature_available_at(session_closed_at=ts(9),
        source_lifecycle=[(ts(9),ts(10),ts(11),ts(12),ts(13))],
        calendar_ready_at=[ts(14)], action_ready_at=[ts(15)], feature_computed_at=ts(16))
    assert result == ts(16)


def test_computation_before_qa_fails():
    with pytest.raises(ValueError, match="predates"):
        derive_feature_available_at(session_closed_at=ts(9),
            source_lifecycle=[(ts(9),ts(10),ts(11),ts(12),ts(13))],
            calendar_ready_at=[ts(10)], feature_computed_at=ts(12))


def test_source_session_close_after_capture_fails():
    with pytest.raises(ValueError, match="session close"):
        derive_feature_available_at(session_closed_at=ts(12),
            source_lifecycle=[(ts(12),ts(10),ts(11),ts(12),ts(13))],
            calendar_ready_at=[ts(10)], feature_computed_at=ts(14))


def test_label_ready_uses_endpoint_and_event_qa():
    result = derive_label_ready_at(endpoint_session_closed_at=ts(9),
        source_lifecycle=[(ts(9),ts(10),ts(11),ts(12),ts(13))],
        calendar_ready_at=[ts(14)], action_ready_at=[ts(15)], label_computed_at=ts(16))
    assert result == ts(16)


def test_empty_source_lifecycle_does_not_invent_capture_evidence():
    with pytest.raises(ValueError, match="source lifecycle"):
        derive_feature_available_at(session_closed_at=ts(9), source_lifecycle=[],
            calendar_ready_at=[ts(12)], feature_computed_at=ts(13))


def test_missing_calendar_qa_evidence_fails():
    with pytest.raises(ValueError, match="calendar QA"):
        derive_feature_available_at(session_closed_at=ts(9),
            source_lifecycle=[(ts(9),ts(10),ts(11),ts(12),ts(13))],
            calendar_ready_at=[], feature_computed_at=ts(14))
