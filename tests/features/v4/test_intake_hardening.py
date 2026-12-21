from __future__ import annotations

import csv
import tempfile
import unittest
import zipfile
from datetime import date
from pathlib import Path

from src.features.v4.coverage import analyze_bhavcopy_coverage, load_verified_open_sessions
from src.features.v4.schemas import CALENDAR_COLUMNS, V4_TICKERS
from src.features.v4.intake import intake_bhavcopy_archive, parse_bhavcopy_session


MODERN = (
    "TckrSymb,SctySrs,TradDt,OpnPric,HghPric,LwPric,ClsPric,TtlTradgVol\n"
)
LEGACY = (
    "SYMBOL,SERIES,DATE1,OPEN_PRICE,HIGH_PRICE,LOW_PRICE,CLOSE_PRICE,TTL_TRD_QNTY\n"
)


def _row(ticker="TCS", series="EQ", day="2026-01-02", open_="100", high="105", low="95", close="102", volume="1000"):
    return f"{ticker},{series},{day},{open_},{high},{low},{close},{volume}\n"


class V4HardenedIntakeTests(unittest.TestCase):
    def test_modern_nse_headers_and_dd_mmm_date(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "modern.csv"
            path.write_text(MODERN + _row(day="02-Jan-2026"), encoding="utf-8")
            day, rows = parse_bhavcopy_session(path, {"TCS"})
            self.assertEqual(day, date(2026, 1, 2))
            self.assertEqual(rows["TCS"]["Close"], 102.0)

    def test_legacy_nse_headers_and_date1(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "legacy.csv"
            path.write_text(LEGACY + _row(day="02/01/2026"), encoding="utf-8")
            day, rows = parse_bhavcopy_session(path, {"TCS"})
            self.assertEqual(day, date(2026, 1, 2))
            self.assertEqual(rows["TCS"]["Volume"], 1000.0)

    def test_non_finite_values_rejected(self):
        for bad in ("nan", "inf", "-inf"):
            with self.subTest(value=bad), tempfile.TemporaryDirectory() as temp:
                path = Path(temp) / "bad.csv"
                path.write_text(
                    "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                    + _row(open_=bad), encoding="utf-8"
                )
                with self.assertRaisesRegex(ValueError, "non-finite"):
                    parse_bhavcopy_session(path, {"TCS"})

    def test_itc_is_rejected_from_v4_intake_universe(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "itc.csv"
            path.write_text(
                "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                + _row(ticker="ITC"), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "approved V4 universe"):
                parse_bhavcopy_session(path, {"ITC"})

    def test_zero_volume_rejected_consistently_with_v4_raw_schema(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "zero_volume.csv"
            path.write_text(
                "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                + _row(volume="0"), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "non-positive prices"):
                parse_bhavcopy_session(path, {"TCS"})

    def test_non_eq_series_is_not_intaken(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "series.csv"
            path.write_text(
                "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                + _row(series="BE"), encoding="utf-8"
            )
            _, rows = parse_bhavcopy_session(path, {"TCS"})
            self.assertEqual(rows, {})

    def test_malformed_date_suffix_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "bad_date.csv"
            path.write_text(
                "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                + _row(day="2026-01-02garbage"), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "unsupported session date"):
                parse_bhavcopy_session(path, {"TCS"})

    def test_multiple_dates_in_one_file_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "mixed.csv"
            path.write_text(
                "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                + _row(day="2026-01-02")
                + _row(ticker="INFY", day="2026-01-05"), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "multiple session dates"):
                parse_bhavcopy_session(path, {"TCS", "INFY"})

    def test_zip_selects_single_csv_not_first_member(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "multi.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("README.txt", "not a data file")
                archive.writestr("bhav.csv", MODERN + _row(day="2026-01-02"))
            _, rows = intake_bhavcopy_archive(path)
            self.assertEqual(len(rows), 1)
            self.assertEqual(parse_bhavcopy_session(path, {"TCS"})[0], date(2026, 1, 2))

    def test_zip_path_traversal_member_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "unsafe.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("../outside.csv", MODERN + _row())
            with self.assertRaisesRegex(ValueError, "unsafe ZIP member path"):
                intake_bhavcopy_archive(path)

    def test_invalid_utf8_csv_rejected_without_silent_byte_dropping(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "invalid_encoding.csv"
            path.write_bytes(
                b"SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                b"TCS,EQ,2026-01-02,100,105,95,102,1000\xff\n"
            )
            with self.assertRaisesRegex(ValueError, "not valid UTF-8"):
                intake_bhavcopy_archive(path)

    def test_zip_with_multiple_csv_members_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "ambiguous.zip"
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("a.csv", MODERN + _row())
                archive.writestr("b.csv", MODERN + _row(ticker="INFY"))
            with self.assertRaisesRegex(ValueError, "exactly one CSV member"):
                intake_bhavcopy_archive(path)

    def test_coverage_uses_explicit_exchange_session_order_across_weekends(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sessions = [date(2026, 1, 2), date(2026, 1, 5), date(2026, 1, 6)]
            paths = []
            for day in sessions:
                path = root / f"{day.isoformat()}.csv"
                path.write_text(
                    "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                    + "".join(_row(ticker=ticker, day=day.isoformat()) for ticker in V4_TICKERS),
                    encoding="utf-8"
                )
                paths.append(path)
            report = analyze_bhavcopy_coverage(paths, set(V4_TICKERS), sessions)
            self.assertTrue(report["complete_for_declared_calendar"])
            self.assertEqual(report["longest_common_contiguous_run_sessions"], 3)

    def test_coverage_reports_missing_ticker_without_shifting_session(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            day = date(2026, 1, 2)
            path = root / "session.csv"
            present = [ticker for ticker in V4_TICKERS if ticker != "TCS"]
            path.write_text(
                "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                + "".join(_row(ticker=ticker, day=day.isoformat()) for ticker in present),
                encoding="utf-8"
            )
            report = analyze_bhavcopy_coverage([path], set(V4_TICKERS), [day])
            self.assertFalse(report["complete_for_declared_calendar"])
            self.assertEqual(report["per_ticker"]["TCS"]["missing_sessions"], [day.isoformat()])
            self.assertEqual(report["longest_common_contiguous_run_sessions"], 0)

    def test_coverage_rejects_two_files_for_same_session(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            day = date(2026, 1, 2)
            paths = []
            for name in ("a.csv", "b.csv"):
                path = root / name
                path.write_text(
                    "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                    + "".join(_row(ticker=ticker, day=day.isoformat()) for ticker in V4_TICKERS),
                    encoding="utf-8"
                )
                paths.append(path)
            with self.assertRaisesRegex(ValueError, "same session date"):
                analyze_bhavcopy_coverage(paths, set(V4_TICKERS), [day])

    def test_verified_calendar_loader_requires_complete_dates_and_evidence(self):
        import hashlib
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            evidence_root = root / "evidence"
            evidence_root.mkdir()
            evidence = evidence_root / "calendar.txt"
            evidence.write_text("synthetic calendar evidence\n", encoding="utf-8")
            digest = hashlib.sha256(evidence.read_bytes()).hexdigest()
            calendar = root / "calendar.csv"
            rows = [
                {
                    "Calendar_Version": "CAL-1",
                    "Date": "2026-01-02",
                    "Session_Status": "OPEN",
                    "Public_Available_At": "2026-01-02T16:00:00+05:30",
                    "Verification_Status": "VERIFIED",
                    "Evidence_Path": "calendar.txt",
                    "Evidence_SHA256": digest,
                },
                {
                    "Calendar_Version": "CAL-1",
                    "Date": "2026-01-03",
                    "Session_Status": "CLOSED",
                    "Public_Available_At": "2026-01-03T10:00:00+05:30",
                    "Verification_Status": "VERIFIED",
                    "Evidence_Path": "calendar.txt",
                    "Evidence_SHA256": digest,
                },
                {
                    "Calendar_Version": "CAL-1",
                    "Date": "2026-01-04",
                    "Session_Status": "OPEN",
                    "Public_Available_At": "2026-01-04T16:00:00+05:30",
                    "Verification_Status": "VERIFIED",
                    "Evidence_Path": "calendar.txt",
                    "Evidence_SHA256": digest,
                },
            ]
            with calendar.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=CALENDAR_COLUMNS, lineterminator="\n")
                writer.writeheader()
                writer.writerows(rows)
            version, sessions = load_verified_open_sessions(calendar, evidence_root)
            self.assertEqual(version, "CAL-1")
            self.assertEqual(sessions, [date(2026, 1, 2), date(2026, 1, 4)])

            with calendar.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=CALENDAR_COLUMNS, lineterminator="\n")
                writer.writeheader()
                writer.writerows([rows[0], rows[2]])
            with self.assertRaisesRegex(ValueError, "missing one or more dates"):
                load_verified_open_sessions(calendar, evidence_root)

    def test_coverage_does_not_infer_missing_calendar_sessions(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            sessions = [date(2026, 1, 2), date(2026, 1, 5), date(2026, 1, 6)]
            paths = []
            for day in (sessions[0], sessions[2]):
                path = root / f"{day.isoformat()}.csv"
                path.write_text(
                    "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                    + "".join(_row(ticker=ticker, day=day.isoformat()) for ticker in V4_TICKERS),
                    encoding="utf-8"
                )
                paths.append(path)
            report = analyze_bhavcopy_coverage(paths, set(V4_TICKERS), sessions)
            self.assertFalse(report["complete_for_declared_calendar"])
            self.assertEqual(report["missing_source_dates"], ["2026-01-05"])
            self.assertEqual(report["longest_common_contiguous_run_sessions"], 1)


if __name__ == "__main__":
    unittest.main()
