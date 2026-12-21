import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from src.features.v4.actions import (
    _validate_revision,
    event_blocker,
    normalize_price,
    parse_timestamp,
    price_return,
    shareholder_return,
)
from src.features.v4.build import (
    _policy_feature_blocker,
    _policy_target_blocker,
    build_v4,
)
from src.features.v4.indicators import wilder_atr_percent, wilder_rsi
from src.features.v4.schemas import (
    ACTION_COLUMNS,
    CALENDAR_COLUMNS,
    FEATURE_OUTPUT_COLUMNS,
    PROVENANCE_COLUMNS,
    RAW_OBSERVATION_COLUMNS,
    TARGET_OUTPUT_COLUMNS,
)
from src.features.v4.verify import (
    _reject_ticker_wide_policy_eligibility,
    verify_v4,
)


def _write_csv(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def _write_json_evidence(root, relative_path, payload):
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _build_v4_fixture(*args, **kwargs):
    return build_v4(*args, allowed_tickers={"FIXTURE"}, **kwargs)


def _verify_v4_fixture(*args, **kwargs):
    return verify_v4(*args, allowed_tickers={"FIXTURE"}, **kwargs)


class V4HandCalculationTests(unittest.TestCase):
    def test_wilder_rsi_uses_seeded_average_gain_and_loss(self):
        # Gains: (1 + 0 + 2) / 3 = 1; losses: (0 + 1 + 0) / 3 = 1/3.
        self.assertAlmostEqual(wilder_rsi([10.0, 11.0, 10.0, 12.0], 3), 75.0)

    def test_wilder_rsi_recursively_smooths_changes_after_initial_seed(self):
        closes = [100.0]
        closes.extend(closes[-1] + 1.0 for _ in range(14))
        closes.append(closes[-1] - 14.0)
        # Initial 14 gains seed average gain=1, average loss=0.
        # The fifteenth change must enter via Wilder's recursive update.
        expected_gain = (13 * 1.0 + 0.0) / 14
        expected_loss = (13 * 0.0 + 14.0) / 14
        expected = 100.0 - 100.0 / (1.0 + expected_gain / expected_loss)
        self.assertAlmostEqual(wilder_rsi(closes, 14), expected)

    def test_wilder_atr_recursively_smooths_true_ranges_after_seed(self):
        closes = [100.0 + index for index in range(15)]
        highs = [value + 1.0 for value in closes]
        lows = [value - 1.0 for value in closes]
        # Add a fifteenth true range of 10 after the first 14 ranges of 2.
        closes.append(closes[-1] + 1.0)
        highs.append(closes[-1] + 5.0)
        lows.append(closes[-1] - 5.0)
        expected_atr = (13 * 2.0 + 10.0) / 14
        self.assertAlmostEqual(
            wilder_atr_percent(highs, lows, closes, 14),
            expected_atr / closes[-1],
        )

    def test_wilder_atr_uses_true_range_and_normalizes_by_close(self):
        # Both true ranges are 2, so ATR=2 and normalized ATR=2/11.
        actual = wilder_atr_percent(
            [11.0, 12.0, 12.0],
            [9.0, 10.0, 10.0],
            [10.0, 11.0, 11.0],
            2,
        )
        self.assertAlmostEqual(actual, 2.0 / 11.0)

    def test_price_return_and_shareholder_return_are_separate(self):
        self.assertAlmostEqual(price_return(100.0, 105.0), 0.05)
        self.assertAlmostEqual(shareholder_return(100.0, 105.0, [2.0]), 0.07)

    def test_dividend_is_not_silently_applied_to_price_continuity(self):
        dividend = {
            "Event_ID": "CASH-DIVIDEND",
            "Revision_ID": "CASH-DIVIDEND-R1",
            "Ticker": "FIXTURE",
            "Event_Type": "DIVIDEND",
            "Revision_Status": "ACTIVE",
            "Effective_Date": "2026-01-02",
            "Public_Available_At": "2026-01-01T10:00:00+05:30",
            "QA_Completed_At": "2026-01-01T10:05:00+05:30",
            "Evidence_Status": "VERIFIED",
        }
        adjusted, applied, error = normalize_price(
            100.0,
            "FIXTURE",
            date(2026, 1, 1),
            date(2026, 1, 2),
            datetime.fromisoformat("2026-01-02T16:00:00+05:30"),
            [dividend],
        )
        self.assertEqual(adjusted, 100.0)
        self.assertEqual(applied, [])
        self.assertIsNone(error)
        self.assertAlmostEqual(price_return(100.0, 95.0), -0.05)
        self.assertAlmostEqual(shareholder_return(100.0, 95.0, [5.0]), 0.0)

    def test_known_pit_blockers_quarantine_affected_observations(self):
        reliance_history = [
            {"Date": date(2022, 3, 8)},
            {"Date": date(2022, 3, 9)},
        ]
        self.assertEqual(
            _policy_feature_blocker("RELIANCE", reliance_history)[0],
            "PIT-02",
        )
        self.assertEqual(
            _policy_target_blocker("RELIANCE", reliance_history)[0],
            "PIT-02",
        )
        hdfc_boundary = [{"Date": date(2025, 8, 26)}]
        self.assertEqual(
            _policy_feature_blocker("HDFCBANK", hdfc_boundary)[0],
            "PIT-03",
        )
        self.assertEqual(
            _policy_target_blocker("HDFCBANK", hdfc_boundary)[0],
            "PIT-03",
        )

    def test_reliance_feature_and_target_blockers_apply_on_any_date(self):
        unrelated_history = [{"Date": date(2026, 12, 1)}]
        unrelated_interval = [
            {"Date": date(2026, 12, 1)},
            {"Date": date(2026, 12, 8)},
        ]
        self.assertEqual(
            _policy_feature_blocker("RELIANCE", unrelated_history)[0], "PIT-02"
        )
        self.assertEqual(
            _policy_target_blocker("RELIANCE", unrelated_interval)[0], "PIT-02"
        )
        self.assertEqual(
            _policy_feature_blocker("INFY", unrelated_history), None
        )
        self.assertEqual(
            _policy_target_blocker("TCS", unrelated_interval), None
        )

    def test_independent_verifier_rejects_any_eligible_reliance_feature_or_target(self):
        for artifact_kind in ("feature", "target"):
            with self.subTest(artifact_kind=artifact_kind):
                with self.assertRaisesRegex(ValueError, "ticker-wide blocked"):
                    _reject_ticker_wide_policy_eligibility("RELIANCE", artifact_kind)
        _reject_ticker_wide_policy_eligibility("INFY", "feature")
        _reject_ticker_wide_policy_eligibility("TCS", "target")

    def test_split_is_not_applied_before_its_public_availability(self):
        event = {
            "Event_ID": "LATE-SPLIT",
            "Revision_ID": "LATE-SPLIT-R1",
            "Ticker": "FIXTURE",
            "Event_Type": "SPLIT",
            "Revision_Status": "ACTIVE",
            "Effective_Date": "2026-01-02",
            "Public_Available_At": "2026-01-02T18:00:00+05:30",
            "QA_Completed_At": "2026-01-02T18:05:00+05:30",
            "Evidence_Status": "VERIFIED",
            "Share_Ratio_Numerator": "2",
            "Share_Ratio_Denominator": "1",
        }
        price, applied, error = normalize_price(
            100.0,
            "FIXTURE",
            date(2026, 1, 1),
            date(2026, 1, 2),
            datetime.fromisoformat("2026-01-02T16:00:00+05:30"),
            [event],
        )
        self.assertEqual(price, 100.0)
        self.assertEqual(applied, [])
        self.assertIsNone(error)

    def test_public_but_not_yet_qa_completed_action_blocks_interval(self):
        event = {
            "Event_ID": "PENDING-QA-SPLIT",
            "Revision_ID": "PENDING-QA-SPLIT-R1",
            "Ticker": "FIXTURE",
            "Event_Type": "SPLIT",
            "Revision_Status": "ACTIVE",
            "Effective_Date": "2026-01-03",
            "Public_Available_At": "2026-01-02T08:00:00+05:30",
            "QA_Completed_At": "2026-01-03T17:00:00+05:30",
            "Evidence_Status": "VERIFIED",
        }
        blocked = event_blocker(
            "FIXTURE", date(2026, 1, 1), date(2026, 1, 5),
            datetime.fromisoformat("2026-01-03T16:00:00+05:30"), [event],
        )
        self.assertEqual(blocked, "UNRESOLVED_ACTION:PENDING-QA-SPLIT:PENDING-QA-SPLIT-R1")

    def test_date_only_and_naive_publication_timestamps_are_rejected(self):
        for value in ("2026-01-02", "2026-01-02T16:00:00"):
            with self.subTest(value=value), self.assertRaisesRegex(ValueError, "explicit timezone"):
                parse_timestamp(value, "published_at")

    def test_corporate_action_taxonomy_rejects_unsupported_and_mislabelled_events(self):
        unsupported = {
            "Ledger_Version": "4.1",
            "Event_ID": "UNSUPPORTED",
            "Revision_ID": "UNSUPPORTED-R1",
            "Ticker": "FIXTURE",
            "Revision_Status": "ACTIVE",
            "Evidence_Status": "VERIFIED",
            "Event_Type": "MERGER",
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(ValueError, "unsupported event type"):
                _validate_revision(unsupported, Path(temp_dir))

            evidence_root = Path(temp_dir)
            evidence = evidence_root / "evidence.txt"
            evidence.write_text("synthetic evidence\n", encoding="utf-8")
            evidence_hash = hashlib.sha256(evidence.read_bytes()).hexdigest()
            mislabelled = {
                "Ledger_Version": "4.1",
                "Event_ID": "UNRESOLVED-AS-VERIFIED",
                "Revision_ID": "UNRESOLVED-AS-VERIFIED-R1",
                "Supersedes_Revision_ID": "",
                "Revision_Status": "ACTIVE",
                "Ticker": "FIXTURE",
                "Event_Type": "UNRESOLVED",
                "Source_Reported_Event_Type": "Issuer event text pending classification",
                "Effective_Date": "2026-01-02",
                "Public_Available_At": "2026-01-01T10:00:00+05:30",
                "QA_Completed_At": "2026-01-01T10:05:00+05:30",
                "Evidence_Status": "VERIFIED",
                "Classification": "",
                "Share_Ratio_Numerator": "",
                "Share_Ratio_Denominator": "",
                "Cash_Dividend_Per_Share": "",
                "Record_Date": "",
                "Dividend_Currency": "",
                "Per_Share_Basis": "",
                "Dividend_Classification": "",
                "Evidence_Path": "evidence.txt",
                "Evidence_SHA256": evidence_hash,
                "QA_Evidence_Path": "evidence.txt",
                "QA_Evidence_SHA256": evidence_hash,
            }
            with self.assertRaisesRegex(ValueError, "requires unresolved evidence status"):
                _validate_revision(mislabelled, evidence_root)

    def test_unresolved_action_blocks_crossing_interval_without_terms(self):
        event = {
            "Event_ID": "UNKNOWN-EVENT",
            "Revision_ID": "UNKNOWN-EVENT-R1",
            "Ticker": "FIXTURE",
            "Event_Type": "UNRESOLVED",
            "Revision_Status": "ACTIVE",
            "Effective_Date": "2026-01-03",
            "Public_Available_At": "2026-01-01T10:00:00+05:30",
            "QA_Completed_At": "2026-01-01T10:05:00+05:30",
            "Evidence_Status": "UNRESOLVED",
        }
        self.assertEqual(
            event_blocker(
                "FIXTURE",
                date(2026, 1, 2),
                date(2026, 1, 4),
                datetime.fromisoformat("2026-01-02T16:00:00+05:30"),
                [event],
            ),
            "UNRESOLVED_ACTION:UNKNOWN-EVENT:UNKNOWN-EVENT-R1",
        )
        self.assertIsNone(
            event_blocker(
                "FIXTURE",
                date(2026, 1, 4),
                date(2026, 1, 5),
                datetime.fromisoformat("2026-01-05T16:00:00+05:30"),
                [event],
            )
        )

    def test_later_revision_does_not_change_earlier_point_in_time_resolution(self):
        first = {
            "Event_ID": "CORRECTED-SPLIT",
            "Revision_ID": "CORRECTED-SPLIT-R1",
            "Ticker": "FIXTURE",
            "Event_Type": "SPLIT",
            "Revision_Status": "ACTIVE",
            "Effective_Date": "2026-01-02",
            "Public_Available_At": "2026-01-02T08:00:00+05:30",
            "QA_Completed_At": "2026-01-02T08:05:00+05:30",
            "Evidence_Status": "VERIFIED",
            "Share_Ratio_Numerator": "2",
            "Share_Ratio_Denominator": "1",
        }
        correction = {
            **first,
            "Revision_ID": "CORRECTED-SPLIT-R2",
            "Supersedes_Revision_ID": "CORRECTED-SPLIT-R1",
            "Public_Available_At": "2026-01-10T18:00:00+05:30",
            "QA_Completed_At": "2026-01-10T18:05:00+05:30",
            "Share_Ratio_Numerator": "4",
        }
        at_early_cutoff = datetime.fromisoformat("2026-01-05T16:00:00+05:30")
        before, before_ids, _ = normalize_price(
            100.0,
            "FIXTURE",
            date(2026, 1, 1),
            date(2026, 1, 5),
            at_early_cutoff,
            [first],
        )
        after, after_ids, _ = normalize_price(
            100.0,
            "FIXTURE",
            date(2026, 1, 1),
            date(2026, 1, 5),
            at_early_cutoff,
            [first, correction],
        )
        self.assertEqual((before, before_ids), (after, after_ids))
        self.assertEqual(after, 50.0)
        late, late_ids, _ = normalize_price(
            100.0,
            "FIXTURE",
            date(2026, 1, 1),
            date(2026, 1, 11),
            datetime.fromisoformat("2026-01-11T16:00:00+05:30"),
            [first, correction],
        )
        self.assertEqual(late, 25.0)
        self.assertEqual(late_ids, ["CORRECTED-SPLIT-R2"])

    def test_builder_and_independent_verifier_normalize_verified_split(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            evidence_root = root / "evidence"
            evidence_root.mkdir()
            evidence = evidence_root / "market_record.txt"
            evidence.write_text("synthetic hand-verified fixture\n", encoding="utf-8")
            evidence_hash = hashlib.sha256(evidence.read_bytes()).hexdigest()
            parser = evidence_root / "parser.txt"
            parser.write_text("synthetic parser fixture\n", encoding="utf-8")
            parser_hash = hashlib.sha256(parser.read_bytes()).hexdigest()

            first_day = date(2026, 1, 1)
            session_dates = []
            calendar_rows = []
            for offset in range(35):
                day = first_day + timedelta(days=offset)
                if offset == 3:
                    calendar_rows.append({
                        "Calendar_Version": "SYNTH-CALENDAR-1",
                        "Date": day.isoformat(),
                        "Session_Status": "CLOSED",
                        "Public_Available_At": f"{day.isoformat()}T10:00:00+05:30",
                        "Session_Closed_At": "",
                        "QA_Completed_At": f"{day.isoformat()}T10:05:00+05:30",
                        "Verification_Status": "VERIFIED",
                        "Evidence_Path": "market_record.txt",
                        "Evidence_SHA256": evidence_hash,
                        "Lifecycle_Evidence_Path": f"calendar_lifecycle/{day.isoformat()}.json",
                        "Lifecycle_Evidence_SHA256": _write_json_evidence(evidence_root, f"calendar_lifecycle/{day.isoformat()}.json", {
                            "calendar_date": day.isoformat(), "session_status": "CLOSED",
                            "public_available_at": f"{day.isoformat()}T10:00:00+05:30",
                            "session_closed_at": "", "qa_completed_at": f"{day.isoformat()}T10:05:00+05:30"}),
                    })
                    continue
                session_dates.append(day)
                calendar_rows.append({
                    "Calendar_Version": "SYNTH-CALENDAR-1",
                    "Date": day.isoformat(),
                    "Session_Status": "OPEN",
                    "Public_Available_At": f"{day.isoformat()}T15:30:00+05:30",
                    "Session_Closed_At": f"{day.isoformat()}T15:30:00+05:30",
                    "QA_Completed_At": f"{day.isoformat()}T15:45:00+05:30",
                    "Verification_Status": "VERIFIED",
                    "Evidence_Path": "market_record.txt",
                    "Evidence_SHA256": evidence_hash,
                    "Lifecycle_Evidence_Path": f"calendar_lifecycle/{day.isoformat()}.json",
                    "Lifecycle_Evidence_SHA256": _write_json_evidence(evidence_root, f"calendar_lifecycle/{day.isoformat()}.json", {
                        "calendar_date": day.isoformat(), "session_status": "OPEN",
                        "public_available_at": f"{day.isoformat()}T15:30:00+05:30",
                        "session_closed_at": f"{day.isoformat()}T15:30:00+05:30",
                        "qa_completed_at": f"{day.isoformat()}T15:45:00+05:30"}),
                })
                if len(session_dates) == 27:
                    break

            raw_rows = []
            provenance_rows = []
            for index in range(27):
                day = session_dates[index]
                close = 100.0 if index < 2 else 50.0 + 0.4 * (index - 2)
                raw_rows.append({
                    "Observation_ID": f"OBS-{index:03d}",
                    "Date": day.isoformat(),
                    "Ticker": "FIXTURE",
                    "Open": f"{close:.2f}",
                    "High": f"{close + 1.0:.2f}",
                    "Low": f"{close - 1.0:.2f}",
                    "Close": f"{close:.2f}",
                    "Volume": "100" if index < 2 else "200",
                })
                provenance_rows.append({
                    "Observation_ID": f"OBS-{index:03d}",
                    "Source_ID": "SYNTHETIC-FIXTURE",
                    "Source_File_SHA256": evidence_hash,
                    "Public_Available_At": f"{day.isoformat()}T16:00:00+05:30",
                    "Raw_Data_Captured_At": f"{day.isoformat()}T16:01:00+05:30",
                    "Parse_Completed_At": f"{day.isoformat()}T16:02:00+05:30",
                    "QA_Completed_At": f"{day.isoformat()}T16:03:00+05:30",
                    "Evidence_Status": "VERIFIED",
                    "Raw_Unadjusted_OHLCV": "true",
                    "Evidence_Path": "market_record.txt",
                    "Evidence_SHA256": evidence_hash,
                    "Lifecycle_Evidence_Path": f"source_lifecycle/OBS-{index:03d}.json",
                    "Lifecycle_Evidence_SHA256": _write_json_evidence(evidence_root, f"source_lifecycle/OBS-{index:03d}.json", {
                        "observation_id": f"OBS-{index:03d}",
                        "public_available_at": f"{day.isoformat()}T16:00:00+05:30",
                        "raw_data_captured_at": f"{day.isoformat()}T16:01:00+05:30",
                        "parse_completed_at": f"{day.isoformat()}T16:02:00+05:30",
                        "qa_completed_at": f"{day.isoformat()}T16:03:00+05:30"}),
                })

            raw_path = root / "raw.csv"
            provenance_path = root / "provenance.csv"
            calendar_path = root / "calendar.csv"
            actions_path = root / "actions.csv"
            _write_csv(raw_path, RAW_OBSERVATION_COLUMNS, raw_rows)
            _write_csv(provenance_path, PROVENANCE_COLUMNS, provenance_rows)
            _write_csv(calendar_path, CALENDAR_COLUMNS, calendar_rows)
            action = {
                "Ledger_Version": "4.1",
                "Event_ID": "FIXTURE-SPLIT",
                "Revision_ID": "FIXTURE-SPLIT-R1",
                "Supersedes_Revision_ID": "",
                "Revision_Status": "ACTIVE",
                "Ticker": "FIXTURE",
                "Event_Type": "SPLIT",
                "Source_Reported_Event_Type": "Stock split as announced by issuer",
                "Effective_Date": session_dates[2].isoformat(),
                "Public_Available_At": f"{session_dates[2].isoformat()}T08:00:00+05:30",
                "Evidence_Status": "VERIFIED",
                "Classification": "SPLIT",
                "Share_Ratio_Numerator": "2",
                "Share_Ratio_Denominator": "1",
                "Cash_Dividend_Per_Share": "",
                "Record_Date": "",
                "Dividend_Currency": "",
                "Per_Share_Basis": "",
                "Dividend_Classification": "",
                "QA_Completed_At": f"{session_dates[2].isoformat()}T09:00:00+05:30",
                "Evidence_Path": "market_record.txt",
                "Evidence_SHA256": evidence_hash,
                "QA_Evidence_Path": "action_qa/FIXTURE-SPLIT-R1.json",
                "QA_Evidence_SHA256": _write_json_evidence(evidence_root, "action_qa/FIXTURE-SPLIT-R1.json", {
                    "event_id": "FIXTURE-SPLIT", "revision_id": "FIXTURE-SPLIT-R1",
                    "public_available_at": f"{session_dates[2].isoformat()}T08:00:00+05:30",
                    "qa_completed_at": f"{session_dates[2].isoformat()}T09:00:00+05:30"}),
            }
            _write_csv(actions_path, ACTION_COLUMNS, [action])
            source_manifest_path = root / "source_manifest.json"
            source_manifest_path.write_text(json.dumps({
                "schema_version": "4.1",
                "source_id": "SYNTHETIC-FIXTURE",
                "raw_observations_sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                "source_file_path": "market_record.txt",
                "source_file_sha256": evidence_hash,
                "basis": "UNADJUSTED_OHLCV",
                "verification_status": "VERIFIED",
                "evidence_path": "market_record.txt",
                "evidence_sha256": evidence_hash,
                "parser_id": "SYNTHETIC-PARSER",
                "parser_version": "1.0",
                "parser_path": "parser.txt",
                "parser_sha256": parser_hash,
                "calendar_version": "SYNTH-CALENDAR-1",
                "corporate_action_ledger_version": "4.1",
            }, sort_keys=True), encoding="utf-8")

            output = root / "out"
            manifest = _build_v4_fixture(
                raw_path,
                source_manifest_path,
                provenance_path,
                calendar_path,
                actions_path,
                evidence_root,
                output,
            )
            result = _verify_v4_fixture(
                output,
                raw_path,
                source_manifest_path,
                provenance_path,
                calendar_path,
                actions_path,
                evidence_root,
            )
            self.assertTrue(result.startswith("PASS:"))

            # The latest dependency governs readiness: a later calendar QA
            # timestamp must move feature availability even when source QA is earlier.
            late_calendar_rows = [dict(row) for row in calendar_rows]
            late_calendar_row = next(row for row in late_calendar_rows if row["Date"] == session_dates[20].isoformat())
            late_calendar_row["QA_Completed_At"] = f"{session_dates[20].isoformat()}T16:05:00+05:30"
            late_calendar_row["Lifecycle_Evidence_Path"] = f"calendar_lifecycle_late/{session_dates[20].isoformat()}.json"
            late_calendar_row["Lifecycle_Evidence_SHA256"] = _write_json_evidence(
                evidence_root, late_calendar_row["Lifecycle_Evidence_Path"],
                {"calendar_date": late_calendar_row["Date"], "session_status": "OPEN",
                 "public_available_at": late_calendar_row["Public_Available_At"],
                 "session_closed_at": late_calendar_row["Session_Closed_At"],
                 "qa_completed_at": late_calendar_row["QA_Completed_At"]},
            )
            late_calendar_path = root / "late_calendar_qa.csv"
            _write_csv(late_calendar_path, CALENDAR_COLUMNS, late_calendar_rows)
            late_calendar_output = root / "late-calendar-output"
            _build_v4_fixture(
                raw_path, source_manifest_path, provenance_path, late_calendar_path,
                actions_path, evidence_root, late_calendar_output,
            )
            _verify_v4_fixture(
                late_calendar_output, raw_path, source_manifest_path, provenance_path,
                late_calendar_path, actions_path, evidence_root,
            )
            with (late_calendar_output / "features_v4.csv").open("r", encoding="utf-8", newline="") as stream:
                late_calendar_features = {row["Observation_ID"]: row for row in csv.DictReader(stream)}
            self.assertEqual(late_calendar_features["OBS-020"]["Feature_Available_At"], f"{session_dates[20].isoformat()}T16:05:00+05:30")

            # PIT-08 fail-closed checks: timestamp values must be ordered and
            # must exactly match the hash-verified lifecycle evidence record.
            bad_capture_rows = [dict(row) for row in provenance_rows]
            bad_capture_rows[0]["Raw_Data_Captured_At"] = f"{session_dates[0].isoformat()}T15:59:00+05:30"
            bad_capture_path = root / "bad_capture_provenance.csv"
            _write_csv(bad_capture_path, PROVENANCE_COLUMNS, bad_capture_rows)
            with self.assertRaisesRegex(ValueError, "timestamps are out of order"):
                _build_v4_fixture(
                    raw_path, source_manifest_path, bad_capture_path, calendar_path,
                    actions_path, evidence_root, root / "bad-capture-output",
                )

            mismatched_evidence_rows = [dict(row) for row in provenance_rows]
            mismatched_evidence_rows[0]["Raw_Data_Captured_At"] = f"{session_dates[0].isoformat()}T16:01:30+05:30"
            mismatched_evidence_path = root / "mismatched_lifecycle_evidence.csv"
            _write_csv(mismatched_evidence_path, PROVENANCE_COLUMNS, mismatched_evidence_rows)
            with self.assertRaisesRegex(ValueError, "does not bind"):
                _build_v4_fixture(
                    raw_path, source_manifest_path, mismatched_evidence_path, calendar_path,
                    actions_path, evidence_root, root / "mismatched-evidence-output",
                )

            bad_calendar_rows = [dict(row) for row in calendar_rows]
            bad_calendar_rows[0]["QA_Completed_At"] = f"{session_dates[0].isoformat()}T15:46:00+05:30"
            bad_calendar_path = root / "bad_calendar_qa.csv"
            _write_csv(bad_calendar_path, CALENDAR_COLUMNS, bad_calendar_rows)
            with self.assertRaisesRegex(ValueError, "does not bind"):
                _build_v4_fixture(
                    raw_path, source_manifest_path, provenance_path, bad_calendar_path,
                    actions_path, evidence_root, root / "bad-calendar-output",
                )

            bad_action = dict(action)
            bad_action["QA_Completed_At"] = f"{session_dates[2].isoformat()}T09:01:00+05:30"
            bad_action_path = root / "bad_action_qa.csv"
            _write_csv(bad_action_path, ACTION_COLUMNS, [bad_action])
            with self.assertRaisesRegex(ValueError, "does not bind"):
                _build_v4_fixture(
                    raw_path, source_manifest_path, provenance_path, calendar_path,
                    bad_action_path, evidence_root, root / "bad-action-output",
                )

            # Rehashing a modified output artifact must not make an old
            # publication-only availability timestamp pass independent QA.
            tampered_output = root / "pit08-tampered-output"
            shutil.copytree(output, tampered_output)
            feature_path = tampered_output / "features_v4.csv"
            with feature_path.open("r", encoding="utf-8", newline="") as stream:
                tampered_features = list(csv.DictReader(stream))
            eligible_feature = next(row for row in tampered_features if row["Feature_Eligible"] == "true")
            eligible_feature["Feature_Available_At"] = eligible_feature["Feature_Available_At"].replace("16:03:00", "16:00:00")
            _write_csv(feature_path, FEATURE_OUTPUT_COLUMNS, tampered_features)
            tampered_manifest_path = tampered_output / "manifest.json"
            tampered_manifest = json.loads(tampered_manifest_path.read_text(encoding="utf-8"))
            tampered_manifest["artifacts"]["features_v4.csv"]["sha256"] = hashlib.sha256(feature_path.read_bytes()).hexdigest()
            tampered_manifest_path.write_text(json.dumps(tampered_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "availability mismatch"):
                _verify_v4_fixture(
                    tampered_output, raw_path, source_manifest_path, provenance_path,
                    calendar_path, actions_path, evidence_root,
                )

            self.assertGreater(manifest["feature_eligible_rows"], 0)
            self.assertGreater(manifest["target_eligible_rows"], 0)
            reproduction = root / "reproduction"
            second_manifest = _build_v4_fixture(
                raw_path,
                source_manifest_path,
                provenance_path,
                calendar_path,
                actions_path,
                evidence_root,
                reproduction,
            )
            self.assertEqual(manifest, second_manifest)

            with (output / "reconstructed_prices_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                reconstructed = list(csv.DictReader(stream))
            split_basis_rows = [
                row for row in reconstructed
                if row["As_Of_Observation_ID"] == "OBS-020"
                and row["Price_Observation_ID"] == "OBS-000"
            ]
            self.assertEqual(len(split_basis_rows), 1)
            self.assertEqual(split_basis_rows[0]["Close"], "50")
            self.assertEqual(split_basis_rows[0]["Volume"], "200")
            self.assertEqual(split_basis_rows[0]["Applied_Event_IDs"], "FIXTURE-SPLIT-R1")

            with (output / "targets_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                targets = {row["Observation_ID"]: row for row in csv.DictReader(stream)}
            with (output / "features_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                features = {row["Observation_ID"]: row for row in csv.DictReader(stream)}
            self.assertEqual(targets["OBS-000"]["Target_Eligible"], "true")
            self.assertEqual(features["OBS-000"]["Feature_Eligible"], "false")
            self.assertEqual(targets["OBS-000"]["Target_End_Date"], session_dates[5].isoformat())
            self.assertAlmostEqual(
                float(targets["OBS-000"]["Price_Return_5_Session"]),
                51.2 / 50.0 - 1.0,
            )

            # End-to-end PIT-05: a verified ex-date dividend is emitted as a
            # separate gross cash-held label, with the split-adjusted share
            # entitlement, while the price-only label remains unchanged.
            dividend = {
                **action,
                "Event_ID": "FIXTURE-DIVIDEND",
                "Revision_ID": "FIXTURE-DIVIDEND-R1",
                "Event_Type": "DIVIDEND",
                "Source_Reported_Event_Type": "Ordinary cash dividend declared per share",
                "Effective_Date": session_dates[4].isoformat(),
                "Public_Available_At": f"{session_dates[4].isoformat()}T08:00:00+05:30",
                "Classification": "DIVIDEND",
                "Share_Ratio_Numerator": "",
                "Share_Ratio_Denominator": "",
                "Cash_Dividend_Per_Share": "2.00",
                "Record_Date": session_dates[5].isoformat(),
                "Dividend_Currency": "INR",
                "Per_Share_Basis": "EX_DATE_SHARE",
                "Dividend_Classification": "ORDINARY",
                "QA_Completed_At": f"{session_dates[4].isoformat()}T09:00:00+05:30",
                "QA_Evidence_Path": "action_qa/FIXTURE-DIVIDEND-R1.json",
            }
            dividend["QA_Evidence_SHA256"] = _write_json_evidence(evidence_root, dividend["QA_Evidence_Path"], {
                "event_id": dividend["Event_ID"], "revision_id": dividend["Revision_ID"],
                "public_available_at": dividend["Public_Available_At"],
                "qa_completed_at": dividend["QA_Completed_At"]})
            dividend_ledger = root / "actions_with_dividend.csv"
            _write_csv(dividend_ledger, ACTION_COLUMNS, [action, dividend])
            dividend_output = root / "dividend-output"
            dividend_manifest = _build_v4_fixture(
                raw_path, source_manifest_path, provenance_path, calendar_path,
                dividend_ledger, evidence_root, dividend_output,
            )
            _verify_v4_fixture(
                dividend_output, raw_path, source_manifest_path, provenance_path,
                calendar_path, dividend_ledger, evidence_root,
            )
            with (dividend_output / "targets_v4.csv").open("r", encoding="utf-8", newline="") as stream:
                dividend_targets = {row["Observation_ID"]: row for row in csv.DictReader(stream)}
            self.assertEqual(dividend_targets["OBS-000"]["Target_Eligible"], "true")
            self.assertAlmostEqual(float(dividend_targets["OBS-000"]["Price_Return_5_Session"]), 0.024)
            self.assertEqual(dividend_targets["OBS-000"]["Gross_Cash_Held_Eligible"], "true")
            self.assertAlmostEqual(float(dividend_targets["OBS-000"]["Gross_Cash_Held_Return_5_Session"]), 0.064)
            self.assertGreater(dividend_manifest["gross_cash_held_eligible_rows"], 0)

            tampered_dividend_output = root / "tampered-dividend-output"
            shutil.copytree(dividend_output, tampered_dividend_output)
            tampered_target_path = tampered_dividend_output / "targets_v4.csv"
            with tampered_target_path.open("r", encoding="utf-8", newline="") as stream:
                tampered_target_rows = list(csv.DictReader(stream))
            tampered_target_rows[0]["Gross_Cash_Held_Return_5_Session"] = "0.123456"
            _write_csv(tampered_target_path, TARGET_OUTPUT_COLUMNS, tampered_target_rows)
            tampered_dividend_manifest_path = tampered_dividend_output / "manifest.json"
            tampered_dividend_manifest = json.loads(tampered_dividend_manifest_path.read_text(encoding="utf-8"))
            tampered_dividend_manifest["artifacts"]["targets_v4.csv"]["sha256"] = hashlib.sha256(tampered_target_path.read_bytes()).hexdigest()
            tampered_dividend_manifest_path.write_text(json.dumps(tampered_dividend_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "gross cash-held target recomputation mismatch"):
                _verify_v4_fixture(
                    tampered_dividend_output, raw_path, source_manifest_path, provenance_path,
                    calendar_path, dividend_ledger, evidence_root,
                )

            # A later dividend correction must not rewrite the earlier target vintage.
            dividend_correction = {
                **dividend,
                "Revision_ID": "FIXTURE-DIVIDEND-R2",
                "Supersedes_Revision_ID": "FIXTURE-DIVIDEND-R1",
                "Public_Available_At": f"{session_dates[25].isoformat()}T18:00:00+05:30",
                "QA_Completed_At": f"{session_dates[25].isoformat()}T18:05:00+05:30",
                "Cash_Dividend_Per_Share": "5.00",
                "Evidence_Path": "market_record.txt",
                "Evidence_SHA256": evidence_hash,
                "QA_Evidence_Path": "action_qa/FIXTURE-DIVIDEND-R2.json",
            }
            dividend_correction["QA_Evidence_SHA256"] = _write_json_evidence(evidence_root, dividend_correction["QA_Evidence_Path"], {
                "event_id": dividend_correction["Event_ID"], "revision_id": dividend_correction["Revision_ID"],
                "public_available_at": dividend_correction["Public_Available_At"],
                "qa_completed_at": dividend_correction["QA_Completed_At"]})
            revised_dividend_ledger = root / "actions_with_dividend_revision.csv"
            _write_csv(revised_dividend_ledger, ACTION_COLUMNS, [action, dividend, dividend_correction])
            revised_dividend_output = root / "revised-dividend-output"
            _build_v4_fixture(
                raw_path, source_manifest_path, provenance_path, calendar_path,
                revised_dividend_ledger, evidence_root, revised_dividend_output,
            )
            _verify_v4_fixture(
                revised_dividend_output, raw_path, source_manifest_path, provenance_path,
                calendar_path, revised_dividend_ledger, evidence_root,
            )
            with (revised_dividend_output / "targets_v4.csv").open("r", encoding="utf-8", newline="") as stream:
                revised_targets = {row["Observation_ID"]: row for row in csv.DictReader(stream)}
            self.assertAlmostEqual(float(revised_targets["OBS-000"]["Gross_Cash_Held_Return_5_Session"]), 0.064)

            # Same-day split/dividend ordering is unresolved: retain the price
            # label, but fail closed on the cash-held label only.
            same_day_dividend = {
                **dividend,
                "Event_ID": "SAME-DAY-DIVIDEND",
                "Revision_ID": "SAME-DAY-DIVIDEND-R1",
                "Effective_Date": session_dates[2].isoformat(),
                "Public_Available_At": f"{session_dates[2].isoformat()}T08:00:00+05:30",
                "Record_Date": session_dates[3].isoformat(),
                "QA_Completed_At": f"{session_dates[2].isoformat()}T09:00:00+05:30",
                "QA_Evidence_Path": "action_qa/SAME-DAY-DIVIDEND-R1.json",
            }
            same_day_dividend["QA_Evidence_SHA256"] = _write_json_evidence(evidence_root, same_day_dividend["QA_Evidence_Path"], {
                "event_id": same_day_dividend["Event_ID"], "revision_id": same_day_dividend["Revision_ID"],
                "public_available_at": same_day_dividend["Public_Available_At"],
                "qa_completed_at": same_day_dividend["QA_Completed_At"]})
            same_day_ledger = root / "same_day_dividend_actions.csv"
            _write_csv(same_day_ledger, ACTION_COLUMNS, [action, same_day_dividend])
            same_day_output = root / "same-day-output"
            _build_v4_fixture(
                raw_path, source_manifest_path, provenance_path, calendar_path,
                same_day_ledger, evidence_root, same_day_output,
            )
            _verify_v4_fixture(
                same_day_output, raw_path, source_manifest_path, provenance_path,
                calendar_path, same_day_ledger, evidence_root,
            )
            with (same_day_output / "targets_v4.csv").open("r", encoding="utf-8", newline="") as stream:
                same_day_targets = {row["Observation_ID"]: row for row in csv.DictReader(stream)}
            self.assertEqual(same_day_targets["OBS-000"]["Target_Eligible"], "true")
            self.assertEqual(same_day_targets["OBS-000"]["Gross_Cash_Held_Eligible"], "false")
            self.assertIn("same-day", same_day_targets["OBS-000"]["Gross_Cash_Held_Ineligibility_Reason"])

            gap_raw_path = root / "raw_with_session_gap.csv"
            gap_provenance_path = root / "provenance_with_session_gap.csv"
            gap_raw_rows = [
                row for row in raw_rows if row["Observation_ID"] != "OBS-010"
            ]
            gap_provenance_rows = [
                row for row in provenance_rows if row["Observation_ID"] != "OBS-010"
            ]
            _write_csv(gap_raw_path, RAW_OBSERVATION_COLUMNS, gap_raw_rows)
            _write_csv(gap_provenance_path, PROVENANCE_COLUMNS, gap_provenance_rows)
            gap_source_manifest = root / "source_manifest_with_session_gap.json"
            gap_source_manifest.write_text(json.dumps({
                "schema_version": "4.1",
                "source_id": "SYNTHETIC-FIXTURE",
                "raw_observations_sha256": hashlib.sha256(
                    gap_raw_path.read_bytes()
                ).hexdigest(),
                "source_file_path": "market_record.txt",
                "source_file_sha256": evidence_hash,
                "basis": "UNADJUSTED_OHLCV",
                "verification_status": "VERIFIED",
                "evidence_path": "market_record.txt",
                "evidence_sha256": evidence_hash,
                "parser_id": "SYNTHETIC-PARSER",
                "parser_version": "1.0",
                "parser_path": "parser.txt",
                "parser_sha256": parser_hash,
                "calendar_version": "SYNTH-CALENDAR-1",
                "corporate_action_ledger_version": "4.1",
            }, sort_keys=True), encoding="utf-8")
            gap_output = root / "gap-output"
            gap_manifest = _build_v4_fixture(
                gap_raw_path,
                gap_source_manifest,
                gap_provenance_path,
                calendar_path,
                actions_path,
                evidence_root,
                gap_output,
            )
            _verify_v4_fixture(
                gap_output,
                gap_raw_path,
                gap_source_manifest,
                gap_provenance_path,
                calendar_path,
                actions_path,
                evidence_root,
            )
            with (gap_output / "features_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                gap_features = {
                    row["Observation_ID"]: row for row in csv.DictReader(stream)
                }
            self.assertEqual(gap_manifest["feature_eligible_rows"], 0)
            self.assertEqual(
                gap_features["OBS-020"]["Ineligibility_Reason"],
                "HISTORY_SESSION_MISSING",
            )
            with (gap_output / "exclusions_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                exclusions = list(csv.DictReader(stream))
            self.assertTrue(any(
                row["Reason_Code"] == "HISTORY_SESSION_MISSING"
                for row in exclusions
            ))

            correction_file = evidence_root / "corrected_action.txt"
            correction_file.write_text("synthetic correction notice\n", encoding="utf-8")
            correction_hash = hashlib.sha256(correction_file.read_bytes()).hexdigest()
            corrected_action = {
                **action,
                "Event_ID": "CORRECTED-SPLIT",
                "Revision_ID": "CORRECTED-SPLIT-R1",
                "Effective_Date": session_dates[10].isoformat(),
                "Public_Available_At": f"{session_dates[10].isoformat()}T08:00:00+05:30",
                "QA_Completed_At": f"{session_dates[10].isoformat()}T09:00:00+05:30",
            }
            corrected_action["QA_Evidence_Path"] = "action_qa/CORRECTED-SPLIT-R1.json"
            corrected_action["QA_Evidence_SHA256"] = _write_json_evidence(evidence_root, corrected_action["QA_Evidence_Path"], {
                "event_id": "CORRECTED-SPLIT", "revision_id": "CORRECTED-SPLIT-R1",
                "public_available_at": corrected_action["Public_Available_At"],
                "qa_completed_at": corrected_action["QA_Completed_At"]})
            corrected_revision = {
                **corrected_action,
                "Revision_ID": "CORRECTED-SPLIT-R2",
                "Supersedes_Revision_ID": "CORRECTED-SPLIT-R1",
                "Public_Available_At": f"{session_dates[25].isoformat()}T18:00:00+05:30",
                "QA_Completed_At": f"{session_dates[25].isoformat()}T18:05:00+05:30",
                "Share_Ratio_Numerator": "4",
                "Evidence_Path": "corrected_action.txt",
                "Evidence_SHA256": correction_hash,
            }
            corrected_revision["QA_Evidence_Path"] = "action_qa/CORRECTED-SPLIT-R2.json"
            corrected_revision["QA_Evidence_SHA256"] = _write_json_evidence(evidence_root, corrected_revision["QA_Evidence_Path"], {
                "event_id": "CORRECTED-SPLIT", "revision_id": "CORRECTED-SPLIT-R2",
                "public_available_at": corrected_revision["Public_Available_At"],
                "qa_completed_at": corrected_revision["QA_Completed_At"]})
            correction_ledger = root / "actions_with_later_correction.csv"
            _write_csv(
                correction_ledger,
                ACTION_COLUMNS,
                [corrected_action, corrected_revision],
            )
            initial_correction_ledger = root / "actions_initial_revision.csv"
            _write_csv(
                initial_correction_ledger,
                ACTION_COLUMNS,
                [corrected_action],
            )
            initial_correction_output = root / "initial-correction-output"
            _build_v4_fixture(
                raw_path,
                source_manifest_path,
                provenance_path,
                calendar_path,
                initial_correction_ledger,
                evidence_root,
                initial_correction_output,
            )
            correction_output = root / "correction-output"
            _build_v4_fixture(
                raw_path,
                source_manifest_path,
                provenance_path,
                calendar_path,
                correction_ledger,
                evidence_root,
                correction_output,
            )
            _verify_v4_fixture(
                correction_output,
                raw_path,
                source_manifest_path,
                provenance_path,
                calendar_path,
                correction_ledger,
                evidence_root,
            )
            with (correction_output / "features_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                correction_features = {
                    row["Observation_ID"]: row for row in csv.DictReader(stream)
                }
            with (initial_correction_output / "features_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                initial_correction_features = {
                    row["Observation_ID"]: row for row in csv.DictReader(stream)
                }
            with (correction_output / "targets_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                correction_targets = {
                    row["Observation_ID"]: row for row in csv.DictReader(stream)
                }
            with (initial_correction_output / "targets_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                initial_correction_targets = {
                    row["Observation_ID"]: row for row in csv.DictReader(stream)
                }
            with (correction_output / "reconstructed_prices_v4.csv").open(
                "r", encoding="utf-8", newline=""
            ) as stream:
                correction_prices = list(csv.DictReader(stream))
            self.assertEqual(
                [correction_features["OBS-020"][column] for column in FEATURE_OUTPUT_COLUMNS],
                [
                    initial_correction_features["OBS-020"][column]
                    for column in FEATURE_OUTPUT_COLUMNS
                ],
            )
            self.assertEqual(
                correction_targets["OBS-005"],
                initial_correction_targets["OBS-005"],
            )
            late_vintage_price = next(
                row for row in correction_prices
                if row["As_Of_Observation_ID"] == "OBS-026"
                and row["Price_Observation_ID"] == "OBS-009"
            )
            self.assertEqual(
                late_vintage_price["Applied_Event_IDs"], "CORRECTED-SPLIT-R2"
            )
            self.assertAlmostEqual(float(late_vintage_price["Close"]), 52.8 / 4.0)

            unsorted_raw = root / "unsorted_raw.csv"
            unsorted_provenance = root / "unsorted_provenance.csv"
            _write_csv(unsorted_raw, RAW_OBSERVATION_COLUMNS, list(reversed(raw_rows)))
            _write_csv(
                unsorted_provenance, PROVENANCE_COLUMNS, list(reversed(provenance_rows))
            )
            unsorted_manifest_path = root / "unsorted_source_manifest.json"
            unsorted_manifest = json.loads(source_manifest_path.read_text(encoding="utf-8"))
            unsorted_manifest["raw_observations_sha256"] = hashlib.sha256(
                unsorted_raw.read_bytes()
            ).hexdigest()
            unsorted_manifest_path.write_text(
                json.dumps(unsorted_manifest, sort_keys=True), encoding="utf-8"
            )
            unsorted_output = root / "unsorted-output"
            unsorted_result = _build_v4_fixture(
                unsorted_raw,
                unsorted_manifest_path,
                unsorted_provenance,
                calendar_path,
                actions_path,
                evidence_root,
                unsorted_output,
            )
            self.assertEqual(manifest["artifacts"], unsorted_result["artifacts"])

            duplicate_raw = root / "duplicate_raw.csv"
            duplicate_rows = [*raw_rows, {**raw_rows[0], "Observation_ID": "DUPLICATE"}]
            _write_csv(duplicate_raw, RAW_OBSERVATION_COLUMNS, duplicate_rows)
            duplicate_manifest = root / "duplicate_source_manifest.json"
            duplicate_source = json.loads(source_manifest_path.read_text(encoding="utf-8"))
            duplicate_source["raw_observations_sha256"] = hashlib.sha256(
                duplicate_raw.read_bytes()
            ).hexdigest()
            duplicate_manifest.write_text(
                json.dumps(duplicate_source, sort_keys=True), encoding="utf-8"
            )
            with self.assertRaisesRegex(ValueError, "Duplicate ticker/date"):
                _build_v4_fixture(
                    duplicate_raw,
                    duplicate_manifest,
                    provenance_path,
                    calendar_path,
                    actions_path,
                    evidence_root,
                    root / "duplicate-output",
                )

            tampered_output = root / "tampered-output"
            shutil.copytree(output, tampered_output)
            tampered_features_path = tampered_output / "features_v4.csv"
            with tampered_features_path.open("r", encoding="utf-8", newline="") as stream:
                tampered_features = list(csv.DictReader(stream))
            eligible_row = next(
                row for row in tampered_features if row["Feature_Eligible"] == "true"
            )
            eligible_row["Daily_Return_1D"] = str(
                float(eligible_row["Daily_Return_1D"]) + 0.01
            )
            _write_csv(tampered_features_path, FEATURE_OUTPUT_COLUMNS, tampered_features)
            tampered_manifest_path = tampered_output / "manifest.json"
            tampered_manifest = json.loads(tampered_manifest_path.read_text(encoding="utf-8"))
            tampered_manifest["artifacts"]["features_v4.csv"]["sha256"] = hashlib.sha256(
                tampered_features_path.read_bytes()
            ).hexdigest()
            tampered_manifest_path.write_text(
                json.dumps(tampered_manifest, indent=2, sort_keys=True) + "\n",
                encoding="utf-8",
            )
            with self.assertRaisesRegex(
                ValueError, "Independent feature recomputation mismatch"
            ):
                _verify_v4_fixture(
                    tampered_output,
                    raw_path,
                    source_manifest_path,
                    provenance_path,
                    calendar_path,
                    actions_path,
                    evidence_root,
                )

    def test_unqualified_source_manifest_fails_before_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            raw_path = root / "raw.csv"
            raw_path.write_text("not a dataset\n", encoding="utf-8")
            evidence_root = root / "evidence"
            evidence_root.mkdir()
            (evidence_root / "evidence.txt").write_text("evidence", encoding="utf-8")
            source_manifest = root / "source.json"
            source_manifest.write_text(json.dumps({
                "schema_version": "4.1",
                "source_id": "UNQUALIFIED",
                "raw_observations_sha256": hashlib.sha256(raw_path.read_bytes()).hexdigest(),
                "source_file_path": "evidence.txt",
                "source_file_sha256": hashlib.sha256(
                    (evidence_root / "evidence.txt").read_bytes()
                ).hexdigest(),
                "basis": "ADJUSTED_OHLCV",
                "verification_status": "UNVERIFIED",
                "evidence_path": "evidence.txt",
                "evidence_sha256": hashlib.sha256(
                    (evidence_root / "evidence.txt").read_bytes()
                ).hexdigest(),
                "parser_id": "TEST",
                "parser_version": "1.0",
                "parser_path": "evidence.txt",
                "parser_sha256": hashlib.sha256(
                    (evidence_root / "evidence.txt").read_bytes()
                ).hexdigest(),
                "calendar_version": "TEST",
                "corporate_action_ledger_version": "4.1",
            }), encoding="utf-8")
            output = root / "must-not-exist"
            with self.assertRaisesRegex(ValueError, "not affirmatively declared unadjusted"):
                _build_v4_fixture(
                    raw_path,
                    source_manifest,
                    root / "missing-provenance.csv",
                    root / "missing-calendar.csv",
                    root / "missing-actions.csv",
                    evidence_root,
                    output,
                )
            self.assertFalse(output.exists())

    def test_builder_refuses_to_overwrite_an_existing_output(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            output = Path(temp_dir) / "existing"
            output.mkdir()
            with self.assertRaises(FileExistsError):
                _build_v4_fixture(
                    Path(temp_dir) / "missing-raw.csv",
                    Path(temp_dir) / "missing-source.json",
                    Path(temp_dir) / "missing-provenance.csv",
                    Path(temp_dir) / "missing-calendar.csv",
                    Path(temp_dir) / "missing-actions.csv",
                    Path(temp_dir),
                    output,
                )


if __name__ == "__main__":
    unittest.main()
