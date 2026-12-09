"""Acceptance tests for the savings evidence grader.

The same tests run against either version. They treat the tool as a black
box: write a CSV, run the script, read what it prints.

    GRADER=version_a/savings_evidence_grader.py python -m unittest -v tests.test_grader
    GRADER=version_b/savings_evidence_grader.py python -m unittest -v tests.test_grader

Baseline tests (G) cover generic input checks. They were adapted from a
specification that another AI drafted after reading version A's code.
Owner tests (O) come from the six rules the business owner wrote down
before version B was built.
"""

import os
import re
import subprocess
import sys
import tempfile
import unittest

GRADER = os.environ.get("GRADER", "version_b/savings_evidence_grader.py")
H5 = "team,task,hours_saved_per_month,evidence_type,saving_kind\n"
H8 = H5.strip() + ",cash_amount,currency,employees\n"


def run(csv_text):
    """Run the grader on csv_text. Returns (exit_code, stdout, stderr)."""
    with tempfile.NamedTemporaryFile(
        "w", suffix=".csv", delete=False, encoding="utf-8", newline=""
    ) as handle:
        handle.write(csv_text)
        path = handle.name
    try:
        done = subprocess.run(
            [sys.executable, "-I", GRADER, path],
            capture_output=True, text=True, timeout=30,
        )
    finally:
        os.unlink(path)
    return done.returncode, done.stdout, done.stderr


def hours(out, label):
    """Hours printed on the report line that starts with `label`, or None."""
    found = re.search(
        r"^\s*" + re.escape(label) + r"\s+(-?[\d.]+) h", out, re.MULTILINE
    )
    return float(found.group(1)) if found else None


def section(out, title):
    """Text of the report section whose heading starts with `title`."""
    lines = out.splitlines()
    for index, text in enumerate(lines):
        if text.startswith(title):
            body = []
            for following in lines[index + 1:]:
                if not following.strip():
                    break
                body.append(following)
            return text + "\n" + "\n".join(body)
    return None


class BaselineTests(unittest.TestCase):
    """G: generic input checks."""

    def test_g01_four_evidence_grades(self):
        code, out, _ = run(
            H5
            + "Finance,Invoice matching,10,ledger,time_freed\n"
            + "Operations,System reporting,20,system_log,time_freed\n"
            + "HR,CV assessment,30,timed_sample,time_freed\n"
            + "Marketing,Copy drafting,40,self_report,time_freed\n"
        )
        self.assertEqual(code, 0)
        self.assertEqual(hours(out, "A (ledger)"), 10.0)
        self.assertEqual(hours(out, "B (system_log)"), 20.0)
        self.assertEqual(hours(out, "C (timed_sample)"), 30.0)
        self.assertEqual(hours(out, "D (self_report)"), 40.0)

    def test_g02_decimal_hours_add_up(self):
        _, out, _ = run(
            H5
            + "Finance,Invoice matching,10.25,ledger,time_freed\n"
            + "Finance,Reconciliation,5.75,ledger,time_freed\n"
        )
        self.assertEqual(hours(out, "A (ledger)"), 16.0)

    def test_g03_capitals_and_spaces_ignored(self):
        _, out, _ = run(
            "TEAM , TASK , HOURS_SAVED_PER_MONTH , EVIDENCE_TYPE , SAVING_KIND\n"
            + "Finance,Invoice matching,7.5, LEDGER , TIME_FREED \n"
        )
        self.assertEqual(hours(out, "A (ledger)"), 7.5)

    def test_g04_text_in_hours_rejected(self):
        _, out, _ = run(H5 + "Marketing,Image resizing,about 12,timed_sample,time_freed\n")
        self.assertIn("not a number", section(out, "Rejected rows") or "")
        self.assertEqual(hours(out, "C (timed_sample)"), 0.0)

    def test_g05_empty_hours_rejected(self):
        _, out, _ = run(H5 + "Operations,Shift reporting,,timed_sample,time_freed\n")
        self.assertIn("hours_saved_per_month is empty", section(out, "Rejected rows") or "")

    def test_g06_negative_hours_rejected(self):
        _, out, _ = run(H5 + "Engineering,Negative saving,-5,timed_sample,time_freed\n")
        self.assertIn("greater than zero", section(out, "Rejected rows") or "")
        self.assertEqual(hours(out, "C (timed_sample)"), 0.0)

    def test_g07_nan_and_inf_rejected(self):
        _, out, _ = run(
            H5
            + "Finance,Invalid A,nan,ledger,time_freed\n"
            + "Finance,Invalid B,inf,system_log,time_freed\n"
        )
        self.assertEqual((section(out, "Rejected rows") or "").count("not a real number"), 2)

    def test_g08_unknown_evidence_type_rejected(self):
        _, out, _ = run(H5 + "HR,CV screening,4,manager_estimate,time_freed\n")
        self.assertIn("unknown evidence_type 'manager_estimate'", section(out, "Rejected rows") or "")

    def test_g09_every_problem_in_a_row_is_listed(self):
        _, out, _ = run(H5 + ",,,,\n")
        rejected = section(out, "Rejected rows") or ""
        for reason in ("team is empty", "task is empty",
                       "evidence_type is empty", "saving_kind is empty"):
            self.assertIn(reason, rejected)

    def test_g10_row_with_extra_cells_rejected(self):
        _, out, _ = run(H5 + "Finance,Invoice matching,8,ledger,time_freed,unexpected\n")
        self.assertIn("more cells than the header", section(out, "Rejected rows") or "")

    def test_g11_missing_column_stops_the_file(self):
        code, out, err = run(
            "team,task,hours_saved_per_month,evidence_type\n"
            + "Finance,Invoice matching,10,ledger\n"
        )
        self.assertEqual(code, 2)
        self.assertIn("missing column(s): saving_kind", err)
        self.assertEqual(out, "")

    def test_g12_empty_file_gives_clear_error(self):
        code, _, err = run("")
        self.assertEqual(code, 2)
        self.assertIn("empty", err)


class OwnerRuleTests(unittest.TestCase):
    """O: the business owner's six rules."""

    # Rule 1: a second row with the same team and task is flagged for review.
    def test_o01_duplicate_is_flagged_and_not_counted(self):
        _, out, _ = run(
            H8
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
        )
        self.assertEqual(hours(out, "A (ledger)"), 10.0)
        self.assertIn("line 3", section(out, "Needs review") or "")

    def test_o02_duplicate_match_ignores_capitals_and_spaces(self):
        _, out, _ = run(
            H8
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
            + " finance , INVOICE MATCHING ,10,ledger,time_freed,,,\n"
        )
        self.assertEqual(hours(out, "A (ledger)"), 10.0)
        self.assertIn("line 3", section(out, "Needs review") or "")

    # Rule 2: more than 160 hours a month per employee is flagged for review.
    def test_o03_161_hours_for_one_employee_is_flagged(self):
        _, out, _ = run(H8 + "HR,CV screening,161,timed_sample,time_freed,,,\n")
        self.assertEqual(hours(out, "C (timed_sample)"), 0.0)
        self.assertIn("line 2", section(out, "Needs review") or "")

    def test_o04_exactly_160_hours_is_accepted(self):
        _, out, _ = run(H8 + "HR,CV screening,160,timed_sample,time_freed,,,\n")
        self.assertEqual(hours(out, "C (timed_sample)"), 160.0)
        self.assertNotIn("line 2", section(out, "Needs review") or "")

    def test_o05_300_hours_across_two_employees_is_accepted(self):
        _, out, _ = run(H8 + "Support,Ticket triage,300,system_log,time_freed,,,2\n")
        self.assertEqual(hours(out, "B (system_log)"), 300.0)

    def test_o06_400_hours_across_two_employees_is_flagged(self):
        _, out, _ = run(H8 + "Support,Ticket triage,400,system_log,time_freed,,,2\n")
        self.assertEqual(hours(out, "B (system_log)"), 0.0)
        self.assertIn("line 2", section(out, "Needs review") or "")

    # Rule 3: self-reported savings stay out of the verified total.
    def test_o07_self_report_is_outside_the_verified_total(self):
        _, out, _ = run(
            H8
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
            + "Marketing,Copy drafting,40,self_report,time_freed,,,\n"
        )
        self.assertEqual(hours(out, "Verified total"), 10.0)
        self.assertEqual(hours(out, "D (self_report)"), 40.0)

    # Rule 4: a cash claim carries money and a currency, not hours.
    def test_o08_cash_claim_without_amount_is_rejected(self):
        _, out, _ = run(H8 + "Finance,Agency fees,,ledger,cash,,EUR,\n")
        self.assertIn("cash_amount", section(out, "Rejected rows") or "")

    def test_o09_cash_claim_without_currency_is_rejected(self):
        _, out, _ = run(H8 + "Finance,Agency fees,,ledger,cash,500,,\n")
        self.assertIn("currency", section(out, "Rejected rows") or "")

    def test_o10_cash_is_reported_in_money_not_hours(self):
        _, out, _ = run(
            H8
            + "Finance,Agency fees,,ledger,cash,500,EUR,\n"
            + "Finance,Invoice matching,10,ledger,time_freed,,,\n"
        )
        self.assertEqual(hours(out, "Verified total"), 10.0)
        self.assertRegex(out, r"EUR.*500\.00")

    def test_o11_cash_claim_entered_as_hours_is_rejected(self):
        _, out, _ = run(H8 + "Finance,Agency fees,25,ledger,cash,,,\n")
        self.assertIn("line 2", section(out, "Rejected rows") or "")
        self.assertNotRegex(out, r"^\s*cash\s+25\.0 h", )

    # Rule 5: zero hours is not a saving.
    def test_o12_zero_hours_is_rejected(self):
        _, out, _ = run(H8 + "Finance,Zero saving,0,ledger,time_freed,,,\n")
        self.assertIn("greater than zero", section(out, "Rejected rows") or "")

    # Rule 6: self-reported savings are perceived, not measured.
    def test_o13_self_report_is_labelled_as_perceived(self):
        _, out, _ = run(H8 + "Marketing,Copy drafting,40,self_report,time_freed,,,\n")
        self.assertIn("perceived", out.lower())


if __name__ == "__main__":
    unittest.main()
