"""Tests for the reconciliation logic. Standard library only: python3 -m unittest discover tests"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

import reconcile  # noqa: E402


class ReconciliationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.results, cls.breaks = reconcile.run()
        cls.by_key = {(r["fund_id"], r["cusip"]): r for r in cls.results}

    def test_every_planted_break_is_found(self):
        self.assertEqual(len(self.breaks), 4)

    def test_quantity_break_detected(self):
        r = self.by_key[("FUND-FI-02", "CUSIP-BBB222")]
        self.assertEqual(r["break_type"], "QUANTITY_BREAK")
        self.assertEqual(r["qty_diff"], -250.0)

    def test_value_break_detected(self):
        r = self.by_key[("FUND-BAL-03", "CUSIP-EEE555")]
        self.assertEqual(r["break_type"], "VALUE_BREAK")

    def test_missing_at_book_detected(self):
        r = self.by_key[("FUND-EQ-01", "CUSIP-FFF666")]
        self.assertEqual(r["break_type"], "MISSING_IN_BOOK")

    def test_missing_at_custodian_detected(self):
        r = self.by_key[("FUND-EQ-01", "CUSIP-GGG777")]
        self.assertEqual(r["break_type"], "MISSING_AT_CUSTODIAN")

    def test_clean_position_matches(self):
        r = self.by_key[("FUND-EQ-01", "CUSIP-AAA111")]
        self.assertEqual(r["break_type"], "MATCHED")


if __name__ == "__main__":
    unittest.main()
