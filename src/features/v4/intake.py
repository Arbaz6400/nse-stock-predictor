"""Strict offline NSE equity-bhavcopy intake.

This module parses retained source files only. It does not retrieve market data,
attest to source authenticity, or qualify an exchange calendar.
"""
from __future__ import annotations

import csv
import hashlib
import io
import math
import re
import stat
import zipfile
from datetime import date, datetime
from pathlib import Path
from typing import Any

from .schemas import V4_TICKERS

# Local parser resource safeguards. These are implementation limits, not a
# declaration that any proposed source-capture contract has been approved.
MAX_ARCHIVE_BYTES = 256 * 1024 * 1024
MAX_ARCHIVE_MEMBERS = 100
MAX_CSV_MEMBER_BYTES = 64 * 1024 * 1024
MAX_TOTAL_UNCOMPRESSED_BYTES = 256 * 1024 * 1024
MAX_COMPRESSION_RATIO = 200

_HEADER_ALIASES = {
    "symbol": {"SYMBOL", "TCKRSYMB"},
    "series": {"SERIES", "SCTYSRS"},
    "date": {"TIMESTAMP", "TRADDT", "DATE1", "DATE", "TRADEDATE"},
    "open": {"OPEN", "OPENPRICE", "OPNPRIC"},
    "high": {"HIGH", "HIGHPRICE", "HGHPRIC"},
    "low": {"LOW", "LOWPRICE", "LWPRIC"},
    "close": {"CLOSE", "CLOSEPRICE", "CLSPRIC"},
    "volume": {"TOTTRDQTY", "TTLTRDQNTY", "TTLTRADGVOL", "TOTALTRADEDQUANTITY"},
}
_REQUIRED_FIELDS = tuple(_HEADER_ALIASES)
_TICKER_RE = re.compile(r"^[A-Z0-9._-]+$")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _normalise_header(value: str) -> str:
    return re.sub(r"[^A-Z0-9]", "", value.strip().upper())


def _resolve_columns(fieldnames: list[str] | None, source_name: str) -> dict[str, str]:
    if not fieldnames:
        raise ValueError(f"{source_name}: empty or malformed CSV header")
    if any(not name or not name.strip() for name in fieldnames):
        raise ValueError(f"{source_name}: blank CSV header name")
    normalised = [_normalise_header(name) for name in fieldnames]
    if len(normalised) != len(set(normalised)):
        raise ValueError(f"{source_name}: duplicate CSV header names")
    resolved: dict[str, str] = {}
    for canonical, aliases in _HEADER_ALIASES.items():
        matches = [name for name, norm in zip(fieldnames, normalised) if norm in aliases]
        if len(matches) > 1:
            raise ValueError(f"{source_name}: ambiguous {canonical} columns: {matches}")
        if matches:
            resolved[canonical] = matches[0]
    missing = [name for name in _REQUIRED_FIELDS if name not in resolved]
    if "symbol" in missing:
        raise ValueError(f"{source_name}: missing symbol/ticker column")
    if missing:
        raise ValueError(f"{source_name}: missing required columns: {', '.join(missing)}")
    return resolved


def _read_csv_bytes(content: bytes, source_name: str) -> list[dict[str, str]]:
    try:
        text = content.decode("utf-8-sig", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValueError(f"{source_name}: CSV is not valid UTF-8") from exc
    try:
        reader = csv.DictReader(io.StringIO(text, newline=""), strict=True)
        _resolve_columns(reader.fieldnames, source_name)
        rows: list[dict[str, str]] = []
        for line_number, row in enumerate(reader, start=2):
            if None in row:
                raise ValueError(f"{source_name}: extra fields at CSV line {line_number}")
            if any(value is None for value in row.values()):
                raise ValueError(f"{source_name}: missing fields at CSV line {line_number}")
            if not any((value or "").strip() for value in row.values()):
                continue
            rows.append(row)
    except csv.Error as exc:
        raise ValueError(f"{source_name}: malformed CSV: {exc}") from exc
    if not rows:
        raise ValueError(f"{source_name}: CSV contains no data rows")
    return rows


def _read_source_bytes(path: Path) -> bytes:
    if not path.is_file():
        raise FileNotFoundError(f"Bhavcopy source not found: {path}")
    size = path.stat().st_size
    if size > MAX_ARCHIVE_BYTES:
        raise ValueError(f"{path.name}: source exceeds local parser size limit")
    if path.suffix.lower() == ".csv":
        if size > MAX_CSV_MEMBER_BYTES:
            raise ValueError(f"{path.name}: CSV exceeds local parser size limit")
        return path.read_bytes()
    if path.suffix.lower() != ".zip":
        raise ValueError(f"{path.name}: unsupported Bhavcopy source format")

    try:
        with zipfile.ZipFile(path, "r") as archive:
            infos = archive.infolist()
            if not infos:
                raise ValueError(f"{path.name}: empty ZIP archive")
            if len(infos) > MAX_ARCHIVE_MEMBERS:
                raise ValueError(f"{path.name}: ZIP member count exceeds local parser limit")
            names = [info.filename for info in infos]
            if len(names) != len(set(names)):
                raise ValueError(f"{path.name}: duplicate ZIP member names")
            total_size = 0
            csv_members = []
            for info in infos:
                member_name = info.filename.replace("\\", "/")
                name_parts = member_name.split("/")
                mode = (info.external_attr >> 16) & 0xFFFF
                if (
                    member_name.startswith("/")
                    or re.match(r"^[A-Za-z]:", member_name)
                    or ".." in name_parts
                ):
                    raise ValueError(f"{path.name}: unsafe ZIP member path: {info.filename}")
                if stat.S_ISLNK(mode):
                    raise ValueError(f"{path.name}: symbolic-link ZIP member is not permitted")
                if info.flag_bits & 0x1:
                    raise ValueError(f"{path.name}: encrypted ZIP members are not supported")
                if info.is_dir():
                    continue
                total_size += info.file_size
                if total_size > MAX_TOTAL_UNCOMPRESSED_BYTES:
                    raise ValueError(f"{path.name}: ZIP uncompressed size exceeds local parser limit")
                if info.file_size and info.compress_size == 0:
                    raise ValueError(f"{path.name}: invalid zero-size compressed member")
                if info.compress_size and info.file_size / info.compress_size > MAX_COMPRESSION_RATIO:
                    raise ValueError(f"{path.name}: ZIP compression ratio exceeds local parser limit")
                if info.filename.lower().endswith(".csv"):
                    if info.file_size > MAX_CSV_MEMBER_BYTES:
                        raise ValueError(f"{path.name}: CSV member exceeds local parser size limit")
                    csv_members.append(info)
            if len(csv_members) != 1:
                raise ValueError(
                    f"{path.name}: expected exactly one CSV member, found {len(csv_members)}"
                )
            corrupt_member = archive.testzip()
            if corrupt_member is not None:
                raise ValueError(f"{path.name}: ZIP CRC failure in member {corrupt_member}")
            return archive.read(csv_members[0])
    except zipfile.BadZipFile as exc:
        raise ValueError(f"{path.name}: invalid ZIP archive") from exc


def intake_bhavcopy_archive(path: Path) -> tuple[str, list[dict[str, str]]]:
    """Validate a retained CSV/ZIP and return source SHA-256 plus parsed rows."""
    content = _read_source_bytes(path)
    rows = _read_csv_bytes(content, path.name)
    return sha256_file(path), rows


def _parse_session_date(value: str, source_name: str) -> date:
    value = value.strip()
    if not value:
        raise ValueError(f"{source_name}: blank session date")
    try:
        return date.fromisoformat(value)
    except ValueError:
        pass
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        pass
    for fmt in ("%d-%b-%Y", "%d/%m/%Y", "%Y%m%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"{source_name}: unsupported session date: {value!r}")


def _finite_number(value: str, field: str, ticker: str, *, positive: bool) -> float:
    try:
        number = float(value.strip().replace(",", ""))
    except (AttributeError, ValueError) as exc:
        raise ValueError(f"{ticker}: malformed {field} value") from exc
    if not math.isfinite(number):
        raise ValueError(f"{ticker}: non-finite {field} value")
    if positive and number <= 0:
        raise ValueError(f"{ticker}: non-positive prices")
    return number


def parse_bhavcopy_session(
    path: Path, target_tickers: set[str]
) -> tuple[date, dict[str, dict[str, Any]]]:
    """Parse one complete NSE bhavcopy; retain exactly one EQ row per target ticker."""
    tickers = {ticker.strip().upper() for ticker in target_tickers}
    if not tickers or any(not _TICKER_RE.fullmatch(ticker) for ticker in tickers):
        raise ValueError("target_tickers must be a nonempty set of valid ticker symbols")
    if not tickers.issubset(set(V4_TICKERS)):
        raise ValueError(f"target_tickers must be within the approved V4 universe: {list(V4_TICKERS)}")
    _, rows = intake_bhavcopy_archive(path)
    columns = _resolve_columns(list(rows[0].keys()), path.name)

    session_dates: set[date] = set()
    extracted: dict[str, dict[str, Any]] = {}
    for row_number, row in enumerate(rows, start=2):
        day = _parse_session_date(row[columns["date"]], path.name)
        session_dates.add(day)
        if len(session_dates) > 1:
            raise ValueError(f"{path.name}: multiple session dates found in one bhavcopy")
        ticker = row[columns["symbol"]].strip().upper()
        series = row[columns["series"]].strip().upper()
        if not ticker:
            raise ValueError(f"{path.name}: blank ticker at data row {row_number}")
        if series != "EQ" or ticker not in tickers:
            continue
        if ticker in extracted:
            raise ValueError(f"{path.name}: Duplicate ticker record in Bhavcopy: {ticker}")
        values = {
            "Open": _finite_number(row[columns["open"]], "Open", ticker, positive=True),
            "High": _finite_number(row[columns["high"]], "High", ticker, positive=True),
            "Low": _finite_number(row[columns["low"]], "Low", ticker, positive=True),
            "Close": _finite_number(row[columns["close"]], "Close", ticker, positive=True),
            "Volume": _finite_number(row[columns["volume"]], "Volume", ticker, positive=True),
        }
        if (
            values["Low"] > min(values["Open"], values["Close"])
            or values["High"] < max(values["Open"], values["Close"])
            or values["Low"] > values["High"]
        ):
            raise ValueError(f"{path.name}: {ticker} has inconsistent OHLC range")
        extracted[ticker] = {"Ticker": ticker, **values}

    if len(session_dates) != 1:
        raise ValueError(f"{path.name}: cannot establish exactly one session date")
    return next(iter(session_dates)), extracted
