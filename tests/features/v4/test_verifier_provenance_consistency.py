from __future__ import annotations

import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from src.features.v4.build import build_v4
from src.features.v4.schemas import ACTION_COLUMNS, CALENDAR_COLUMNS, PROVENANCE_COLUMNS, RAW_OBSERVATION_COLUMNS
from src.features.v4.verify import verify_v4


def _write_json_evidence(root, relative_path, payload):
    path = root / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, sort_keys=True), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class V4VerifierProvenanceConsistencyTests(unittest.TestCase):
    def test_unresolved_provenance_without_evidence_builds_and_verifies(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            evidence_root = root / "evidence"
            evidence_root.mkdir()
            evidence = evidence_root / "evidence.txt"
            evidence.write_text("synthetic source evidence\n", encoding="utf-8")
            evidence_hash = hashlib.sha256(evidence.read_bytes()).hexdigest()
            parser = evidence_root / "parser.txt"
            parser.write_text("synthetic parser identity\n", encoding="utf-8")
            parser_hash = hashlib.sha256(parser.read_bytes()).hexdigest()

            start = date(2026, 1, 1)
            raw_rows, provenance_rows, calendar_rows = [], [], []
            for index in range(28):
                day = start + timedelta(days=index)
                observation_id = f"OBS-{index:03d}"
                close = 100 + index
                raw_rows.append({
                    "Observation_ID": observation_id,
                    "Date": day.isoformat(),
                    "Ticker": "FIXTURE",
                    "Open": str(close),
                    "High": str(close + 1),
                    "Low": str(close - 1),
                    "Close": str(close),
                    "Volume": "1000",
                })
                unresolved = index == 0
                provenance_rows.append({
                    "Observation_ID": observation_id,
                    "Source_ID": "SYNTH",
                    "Source_File_SHA256": evidence_hash,
                    "Public_Available_At": f"{day.isoformat()}T16:00:00+05:30",
                    "Raw_Data_Captured_At": "" if unresolved else f"{day.isoformat()}T16:01:00+05:30",
                    "Parse_Completed_At": "" if unresolved else f"{day.isoformat()}T16:02:00+05:30",
                    "QA_Completed_At": "" if unresolved else f"{day.isoformat()}T16:03:00+05:30",
                    "Evidence_Status": "UNRESOLVED" if unresolved else "VERIFIED",
                    "Raw_Unadjusted_OHLCV": "false" if unresolved else "true",
                    "Evidence_Path": "" if unresolved else "evidence.txt",
                    "Evidence_SHA256": "" if unresolved else evidence_hash,
                    "Lifecycle_Evidence_Path": "" if unresolved else f"source_lifecycle/{observation_id}.json",
                    "Lifecycle_Evidence_SHA256": "" if unresolved else _write_json_evidence(evidence_root, f"source_lifecycle/{observation_id}.json", {
                        "observation_id": observation_id,
                        "public_available_at": f"{day.isoformat()}T16:00:00+05:30",
                        "raw_data_captured_at": f"{day.isoformat()}T16:01:00+05:30",
                        "parse_completed_at": f"{day.isoformat()}T16:02:00+05:30",
                        "qa_completed_at": f"{day.isoformat()}T16:03:00+05:30"}),
                })
                calendar_rows.append({
                    "Calendar_Version": "CAL-1",
                    "Date": day.isoformat(),
                    "Session_Status": "OPEN",
                    "Public_Available_At": f"{day.isoformat()}T15:30:00+05:30",
                    "Session_Closed_At": f"{day.isoformat()}T15:30:00+05:30",
                    "QA_Completed_At": f"{day.isoformat()}T15:45:00+05:30",
                    "Verification_Status": "VERIFIED",
                    "Evidence_Path": "evidence.txt",
                    "Evidence_SHA256": evidence_hash,
                    "Lifecycle_Evidence_Path": f"calendar_lifecycle/{day.isoformat()}.json",
                    "Lifecycle_Evidence_SHA256": _write_json_evidence(evidence_root, f"calendar_lifecycle/{day.isoformat()}.json", {
                        "calendar_date": day.isoformat(), "session_status": "OPEN",
                        "public_available_at": f"{day.isoformat()}T15:30:00+05:30",
                        "session_closed_at": f"{day.isoformat()}T15:30:00+05:30",
                        "qa_completed_at": f"{day.isoformat()}T15:45:00+05:30"}),
                })

            raw = root / "raw.csv"
            provenance = root / "provenance.csv"
            calendar = root / "calendar.csv"
            actions = root / "actions.csv"
            _write(raw, RAW_OBSERVATION_COLUMNS, raw_rows)
            _write(provenance, PROVENANCE_COLUMNS, provenance_rows)
            _write(calendar, CALENDAR_COLUMNS, calendar_rows)
            _write(actions, ACTION_COLUMNS, [])
            manifest = root / "source_manifest.json"
            manifest.write_text(json.dumps({
                "schema_version": "4.1",
                "source_id": "SYNTH",
                "raw_observations_sha256": hashlib.sha256(raw.read_bytes()).hexdigest(),
                "source_file_path": "evidence.txt",
                "source_file_sha256": evidence_hash,
                "basis": "UNADJUSTED_OHLCV",
                "verification_status": "VERIFIED",
                "evidence_path": "evidence.txt",
                "evidence_sha256": evidence_hash,
                "parser_id": "SYNTH-PARSER",
                "parser_version": "1",
                "parser_path": "parser.txt",
                "parser_sha256": parser_hash,
                "calendar_version": "CAL-1",
                "corporate_action_ledger_version": "4.1",
            }, sort_keys=True), encoding="utf-8")
            output = root / "output"
            build_v4(raw, manifest, provenance, calendar, actions, evidence_root, output, allowed_tickers={"FIXTURE"})
            result = verify_v4(output, raw, manifest, provenance, calendar, actions, evidence_root, allowed_tickers={"FIXTURE"})
            self.assertTrue(result.startswith("PASS:"))

            # A rewritten artifact hash must not make altered feature values pass.
            tampered_features = root / "tampered-features"
            shutil.copytree(output, tampered_features)
            feature_path = tampered_features / "features_v4.csv"
            with feature_path.open("r", encoding="utf-8", newline="") as stream:
                feature_rows = list(csv.DictReader(stream))
            eligible_feature = next(row for row in feature_rows if row["Feature_Eligible"] == "true")
            eligible_feature["Daily_Return_1D"] = str(float(eligible_feature["Daily_Return_1D"]) + 0.01)
            with feature_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=feature_rows[0].keys(), lineterminator="\n")
                writer.writeheader()
                writer.writerows(feature_rows)
            tampered_manifest_path = tampered_features / "manifest.json"
            tampered_manifest = json.loads(tampered_manifest_path.read_text(encoding="utf-8"))
            tampered_manifest["artifacts"]["features_v4.csv"]["sha256"] = hashlib.sha256(feature_path.read_bytes()).hexdigest()
            tampered_manifest_path.write_text(json.dumps(tampered_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Independent feature recomputation mismatch"):
                verify_v4(tampered_features, raw, manifest, provenance, calendar, actions, evidence_root, allowed_tickers={"FIXTURE"})

            # The same independent check must reject a tampered target value.
            tampered_targets = root / "tampered-targets"
            shutil.copytree(output, tampered_targets)
            target_path = tampered_targets / "targets_v4.csv"
            with target_path.open("r", encoding="utf-8", newline="") as stream:
                target_rows = list(csv.DictReader(stream))
            eligible_target = next(row for row in target_rows if row["Target_Eligible"] == "true")
            eligible_target["Price_Return_5_Session"] = str(float(eligible_target["Price_Return_5_Session"]) + 0.01)
            with target_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=target_rows[0].keys(), lineterminator="\n")
                writer.writeheader()
                writer.writerows(target_rows)
            tampered_manifest_path = tampered_targets / "manifest.json"
            tampered_manifest = json.loads(tampered_manifest_path.read_text(encoding="utf-8"))
            tampered_manifest["artifacts"]["targets_v4.csv"]["sha256"] = hashlib.sha256(target_path.read_bytes()).hexdigest()
            tampered_manifest_path.write_text(json.dumps(tampered_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Independent price-only target recomputation mismatch"):
                verify_v4(tampered_targets, raw, manifest, provenance, calendar, actions, evidence_root, allowed_tickers={"FIXTURE"})


if __name__ == "__main__":
    unittest.main()
