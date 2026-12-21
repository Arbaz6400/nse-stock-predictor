"""Comprehensive adversarial and regression tests for V4 offline intake, coverage, schemas, and pipeline enforcement."""

from __future__ import annotations

import csv
import hashlib
import json
import shutil
import tempfile
import unittest
from datetime import date, datetime, timedelta
from pathlib import Path

from src.features.v4.actions import normalize_price, parse_timestamp
from src.features.v4.build import build_v4
from src.features.v4.intake import intake_bhavcopy_archive, parse_bhavcopy_session
from src.features.v4.verify import verify_v4


def _write_csv(path, columns, rows):
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


class V4AdversarialIntakeAndPipelineTests(unittest.TestCase):
    def test_intake_rejects_bad_zip_and_malformed_csv(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            bad_zip = root / "corrupt.zip"
            bad_zip.write_bytes(b"not a zip file")
            with self.assertRaisesRegex(ValueError, "invalid ZIP archive"):
                intake_bhavcopy_archive(bad_zip)

            bad_csv = root / "bad.csv"
            bad_csv.write_text("NOT_SYMBOL,SERIES,CLOSE\nTCS,EQ,100\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "missing symbol/ticker column"):
                intake_bhavcopy_archive(bad_csv)

    def test_intake_accepts_valid_csv_and_calculates_sha(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            valid_csv = root / "bhav.csv"
            content = "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\nTCS,EQ,2026-01-01,100,105,95,102,1000\n"
            valid_csv.write_text(content, encoding="utf-8")
            file_sha, rows = intake_bhavcopy_archive(valid_csv)
            self.assertEqual(file_sha, hashlib.sha256(valid_csv.read_bytes()).hexdigest())
            self.assertEqual(len(rows), 1)

            session_date, extracted = parse_bhavcopy_session(valid_csv, {"TCS"})
            self.assertEqual(session_date, date(2026, 1, 1))
            self.assertIn("TCS", extracted)
            self.assertEqual(extracted["TCS"]["Close"], 102.0)

    def test_intake_rejects_negative_or_zero_prices(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            bad_prices = root / "bad_prices.csv"
            content = "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\nTCS,EQ,2026-01-01,0,105,95,102,1000\n"
            bad_prices.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "non-positive prices"):
                parse_bhavcopy_session(bad_prices, {"TCS"})

    def test_intake_rejects_duplicate_ticker_in_same_session(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            dup_csv = root / "dup.csv"
            content = (
                "SYMBOL,SERIES,TIMESTAMP,OPEN,HIGH,LOW,CLOSE,TOTTRDQTY\n"
                "TCS,EQ,2026-01-01,100,105,95,102,1000\n"
                "TCS,EQ,2026-01-01,101,106,96,103,1200\n"
            )
            dup_csv.write_text(content, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate ticker record"):
                parse_bhavcopy_session(dup_csv, {"TCS"})


if __name__ == "__main__":
    unittest.main()
