import subprocess
import sys
import unittest
from decimal import Decimal
from pathlib import Path

from timing import parse_report

ROOT = Path(__file__).resolve().parents[1]


class TimingTests(unittest.TestCase):
    def test_mixed_report_detects_setup_and_hold_violations(self):
        paths = parse_report((ROOT / "reports/violations.rpt").read_text())
        self.assertEqual([p.check for p in paths if p.violated], ["max", "min"])
        self.assertEqual(min(p.slack for p in paths), Decimal("-0.120"))

    def test_rounded_negative_zero_can_still_violate(self):
        report = "Startpoint: a\nEndpoint: b\nPath Type: max\n-0.000 slack (VIOLATED)"
        self.assertTrue(parse_report(report)[0].violated)

    def test_incomplete_report_is_rejected(self):
        clean = (ROOT / "reports/clean.rpt").read_text()
        for malformed in ("", clean + "\nStartpoint: missing", "0.5 slack (MET)"):
            with self.subTest(malformed=malformed), self.assertRaises(ValueError):
                parse_report(malformed)

    def test_timing_cli_exit_codes(self):
        for filename, expected in (
            ("clean.rpt", 0),
            ("violations.rpt", 1),
            ("missing.rpt", 2),
        ):
            result = subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "timing.py"),
                    str(ROOT / "reports" / filename),
                ],
                capture_output=True,
                check=False,
                text=True,
            )
            self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
