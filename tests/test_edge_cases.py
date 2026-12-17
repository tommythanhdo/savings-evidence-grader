"""Eight further edge-case tests, added 17 December 2026.

Written by Claude at Tommy Do's request and reviewed by him in a pull request.
They are separate from tests/test_grader.py so the published 25-test comparison stays unchanged.

They reuse the helpers from tests/test_grader.py and check version B only.
Run them with:  python3 -m unittest -v tests.test_edge_cases
"""

import unittest

from tests.test_grader import run, hours, section, H8


class EdgeCaseTests(unittest.TestCase):

    # Rule 1: every extra copy of a claim is flagged, not only the second.
    def test_three_copies_first_counts_others_flagged(self):
        _, out, _ = run(
            H8
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
        )
        self.assertEqual(hours(out, "A (ledger)"), 10.0)
        review = section(out, "Needs review") or ""
        self.assertIn("line 3", review)
        self.assertIn("line 4", review)

    # Rule 1: same team but a different task is not a duplicate.
    def test_same_team_different_task_is_not_a_duplicate(self):
        _, out, _ = run(
            H8
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
            + "Finance,Reconciliation,5,ledger,time_freed,,,\n"
        )
        self.assertEqual(hours(out, "A (ledger)"), 15.0)
        self.assertNotIn("line 3", section(out, "Needs review") or "")

    def test_480_hours_for_three_employees_is_accepted(self):
        _, out, _ = run(H8 + "Support,Ticket triage,480,system_log,time_freed,,,3\n")
        self.assertEqual(hours(out, "B (system_log)"), 480.0)

    def test_481_hours_for_three_employees_is_flagged(self):
        _, out, _ = run(H8 + "Support,Ticket triage,481,system_log,time_freed,,,3\n")
        self.assertEqual(hours(out, "B (system_log)"), 0.0)
        self.assertIn("line 2", section(out, "Needs review") or "")

    def test_flagged_self_report_is_held_out_of_its_total(self):
        _, out, _ = run(H8 + "Marketing,Copy drafting,200,self_report,time_freed,,,\n")
        self.assertEqual(hours(out, "D (self_report)"), 0.0)
        self.assertIn("line 2", section(out, "Needs review") or "")

    def test_time_freed_row_with_cash_amount_is_rejected(self):
        _, out, _ = run(H8 + "Finance,Invoice matching,10,ledger,time_freed,500,EUR,\n")
        self.assertIn("line 2", section(out, "Rejected rows") or "")
        self.assertEqual(hours(out, "A (ledger)"), 0.0)

    def test_cash_in_two_currencies_is_reported_separately(self):
        _, out, _ = run(
            H8
            + "Finance,Agency fees,,ledger,cash,500,EUR,\n"
            + "Marketing,Translation,,ledger,cash,900,USD,\n"
        )
        self.assertRegex(out, r"EUR.*500\.00")
        self.assertRegex(out, r"USD.*900\.00")

    def test_published_sample_file_keeps_its_totals(self):
        with open("version_b/sample_savings.csv", encoding="utf-8") as handle:
            _, out, _ = run(handle.read())
        self.assertEqual(hours(out, "Verified total"), 429.0)
        self.assertEqual(hours(out, "D (self_report)"), 63.0)


if __name__ == "__main__":
    unittest.main()
