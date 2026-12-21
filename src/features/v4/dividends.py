"""Explicit gross cash-held dividend arithmetic for the V4 research label.

This module is deliberately pure: callers must supply evidence-qualified events
and verified share transformations. It does not infer legal event identity.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Iterable


@dataclass(frozen=True)
class ShareAction:
    effective_date: date
    numerator: Decimal
    denominator: Decimal
    verified: bool = True
    event_id: str = ""


@dataclass(frozen=True)
class CashDividend:
    ex_date: date
    record_date: date
    gross_cash_per_share: Decimal
    currency: str
    per_share_basis: str
    verified: bool = True
    ordinary: bool = True
    event_id: str = ""


def _positive_decimal(value: Decimal, field: str, *, allow_zero: bool = False) -> Decimal:
    try:
        value = Decimal(value)
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError(f"{field} must be a finite decimal") from exc
    if not value.is_finite() or value < 0 or (not allow_zero and value == 0):
        raise ValueError(f"{field} must be finite and {'nonnegative' if allow_zero else 'positive'}")
    return value


def gross_cash_held_tsr(
    *,
    start_date: date,
    exit_date: date,
    entry_close: Decimal,
    exit_close: Decimal,
    dividends: Iterable[CashDividend],
    share_actions: Iterable[ShareAction] = (),
) -> Decimal:
    """Return cash-held TSR for one share bought at the start-date close.

    Only verified ordinary INR cash dividends with EX_DATE_SHARE basis qualify.
    Ex-date entitlement is strict: start_date < ex_date <= exit_date. Verified
    split/bonus ratios multiply shares from their effective date onward. Same-day
    dividend/share-action ordering is intentionally rejected as ambiguous.
    """
    entry = _positive_decimal(entry_close, "entry_close")
    exit_value = _positive_decimal(exit_close, "exit_close")
    if exit_date <= start_date:
        raise ValueError("exit_date must be after start_date")
    actions = sorted(share_actions, key=lambda a: a.effective_date)
    cash_events = sorted(dividends, key=lambda d: d.ex_date)
    for action in actions:
        if not action.verified:
            raise ValueError("unverified share action blocks gross cash-held TSR")
        n = _positive_decimal(action.numerator, "share action numerator")
        d = _positive_decimal(action.denominator, "share action denominator")
        if not start_date < action.effective_date <= exit_date:
            raise ValueError("share action supplied outside the target interval")
    for dividend in cash_events:
        if not dividend.verified or not dividend.ordinary:
            raise ValueError("unverified or non-ordinary dividend blocks gross cash-held TSR")
        if dividend.currency != "INR" or dividend.per_share_basis != "EX_DATE_SHARE":
            raise ValueError("only INR dividends on EX_DATE_SHARE basis are supported")
        if dividend.record_date is None or dividend.record_date < dividend.ex_date:
            raise ValueError("record date is missing or precedes ex-date")
        _positive_decimal(dividend.gross_cash_per_share, "gross_cash_per_share", allow_zero=True)
        if not start_date < dividend.ex_date <= exit_date:
            raise ValueError("dividend supplied outside the entitlement interval")
        if any(a.effective_date == dividend.ex_date for a in actions):
            raise ValueError("same-day dividend/share-action ordering is unresolved")

    cash = Decimal("0")
    for dividend in cash_events:
        shares_on_ex_date = Decimal("1")
        for action in actions:
            if start_date < action.effective_date <= dividend.ex_date:
                shares_on_ex_date *= action.numerator / action.denominator
        cash += shares_on_ex_date * dividend.gross_cash_per_share

    exit_shares = Decimal("1")
    for action in actions:
        if start_date < action.effective_date <= exit_date:
            exit_shares *= action.numerator / action.denominator
    return ((exit_shares * exit_value + cash) / entry) - Decimal("1")
