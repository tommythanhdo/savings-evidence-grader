#!/usr/bin/env python3
"""Savings evidence grader.

Reads a CSV of claimed time savings from an AI tool and grades each claim
by how strong its evidence is.

Expected columns:
    team, task, hours_saved_per_month, evidence_type, saving_kind

Grades (strongest evidence first):
    ledger = A, system_log = B, timed_sample = C, self_report = D

saving_kind must be "cash" or "time_freed".

Usage:
    python savings_evidence_grader.py sample_savings.csv
"""

import argparse
import csv
import math
import sys

# Evidence type -> grade. Order here is the order used in the report.
GRADES = {
    "ledger": "A",
    "system_log": "B",
    "timed_sample": "C",
    "self_report": "D",
}

SAVING_KINDS = ("cash", "time_freed")

REQUIRED_COLUMNS = (
    "team",
    "task",
    "hours_saved_per_month",
    "evidence_type",
    "saving_kind",
)


def clean(value):
    """Return a trimmed string; a missing cell becomes an empty string."""
    return (value or "").strip()


def parse_hours(text):
    """Turn the hours cell into a number.

    Returns (hours, None) when the value is usable,
    or (None, reason) when the row should be rejected.
    """
    if text == "":
        return None, "hours_saved_per_month is empty"
    try:
        hours = float(text)
    except ValueError:
        return None, f"hours_saved_per_month is not a number: '{text}'"
    if math.isnan(hours) or math.isinf(hours):
        return None, f"hours_saved_per_month is not a real number: '{text}'"
    if hours <= 0:
        return None, f"hours_saved_per_month must be greater than zero: {text}"
    return hours, None


def check_row(row):
    """Validate one row.

    Returns (record, reasons). `reasons` is an empty list when the row is
    accepted; otherwise it lists every problem found, so the person fixing
    the file sees all of them at once.
    """
    reasons = []

    # csv.DictReader stores surplus cells under the key None.
    if row.get(None):
        reasons.append("row has more cells than the header has columns")

    team = clean(row.get("team"))
    task = clean(row.get("task"))
    evidence_type = clean(row.get("evidence_type")).lower()
    saving_kind = clean(row.get("saving_kind")).lower()

    if not team:
        reasons.append("team is empty")
    if not task:
        reasons.append("task is empty")

    hours, hours_problem = parse_hours(clean(row.get("hours_saved_per_month")))
    if hours_problem:
        reasons.append(hours_problem)

    if not evidence_type:
        reasons.append("evidence_type is empty")
    elif evidence_type not in GRADES:
        reasons.append(
            f"unknown evidence_type '{evidence_type}' "
            f"(expected one of: {', '.join(GRADES)})"
        )

    if not saving_kind:
        reasons.append("saving_kind is empty")
    elif saving_kind not in SAVING_KINDS:
        reasons.append(
            f"unknown saving_kind '{saving_kind}' "
            f"(expected one of: {', '.join(SAVING_KINDS)})"
        )

    record = {
        "team": team,
        "task": task,
        "hours": hours,
        "evidence_type": evidence_type,
        "saving_kind": saving_kind,
        "grade": GRADES.get(evidence_type),
    }
    return record, reasons


def grade_file(path):
    """Read the CSV and return the totals and the rejected rows."""
    hours_by_grade = {grade: 0.0 for grade in GRADES.values()}
    rows_by_grade = {grade: 0 for grade in GRADES.values()}
    hours_by_kind = {kind: 0.0 for kind in SAVING_KINDS}
    rows_by_kind = {kind: 0 for kind in SAVING_KINDS}
    rejected = []
    rows_read = 0

    # utf-8-sig copes with the invisible marker Excel adds to CSV files.
    with open(path, newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError("the file is empty")

        reader.fieldnames = [clean(name).lower() for name in reader.fieldnames]
        missing = [c for c in REQUIRED_COLUMNS if c not in reader.fieldnames]
        if missing:
            raise ValueError(
                "missing column(s): " + ", ".join(missing)
                + ". Found: " + ", ".join(reader.fieldnames)
            )

        for row in reader:
            rows_read += 1
            record, reasons = check_row(row)
            if reasons:
                rejected.append(
                    {
                        "line": reader.line_num,
                        "team": record["team"],
                        "task": record["task"],
                        "reasons": reasons,
                    }
                )
                continue

            hours_by_grade[record["grade"]] += record["hours"]
            rows_by_grade[record["grade"]] += 1
            hours_by_kind[record["saving_kind"]] += record["hours"]
            rows_by_kind[record["saving_kind"]] += 1

    return {
        "rows_read": rows_read,
        "hours_by_grade": hours_by_grade,
        "rows_by_grade": rows_by_grade,
        "hours_by_kind": hours_by_kind,
        "rows_by_kind": rows_by_kind,
        "rejected": rejected,
    }


def print_report(path, result):
    """Print the three sections of the report."""
    accepted = result["rows_read"] - len(result["rejected"])
    evidence_for_grade = {grade: name for name, grade in GRADES.items()}

    print("Savings evidence grader")
    print(f"File: {path}")
    print(
        f"Rows read: {result['rows_read']}   "
        f"accepted: {accepted}   rejected: {len(result['rejected'])}"
    )

    print()
    print("Total hours per month by grade")
    for grade, hours in result["hours_by_grade"].items():
        label = f"{grade} ({evidence_for_grade[grade]})"
        count = result["rows_by_grade"][grade]
        print(f"  {label:<18}{hours:>10.1f} h   {count:>3} row(s)")
    total = sum(result["hours_by_grade"].values())
    print(f"  {'Total':<18}{total:>10.1f} h   {accepted:>3} row(s)")

    print()
    print("Total hours per month by saving_kind")
    for kind, hours in result["hours_by_kind"].items():
        count = result["rows_by_kind"][kind]
        print(f"  {kind:<18}{hours:>10.1f} h   {count:>3} row(s)")
    print(f"  {'Total':<18}{total:>10.1f} h   {accepted:>3} row(s)")

    print()
    print(f"Rejected rows ({len(result['rejected'])})")
    if not result["rejected"]:
        print("  none")
    for item in result["rejected"]:
        team = item["team"] or "(no team)"
        task = item["task"] or "(no task)"
        print(f"  line {item['line']}: {team} / {task}")
        for reason in item["reasons"]:
            print(f"      - {reason}")


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Grade claimed AI time savings by strength of evidence."
    )
    parser.add_argument("csv_file", help="path to the CSV file of claimed savings")
    args = parser.parse_args(argv)

    try:
        result = grade_file(args.csv_file)
    except FileNotFoundError:
        print(f"Error: file not found: {args.csv_file}", file=sys.stderr)
        return 2
    except (ValueError, UnicodeDecodeError, csv.Error) as problem:
        print(f"Error: could not read {args.csv_file}: {problem}", file=sys.stderr)
        return 2

    print_report(args.csv_file, result)
    return 0


if __name__ == "__main__":
    sys.exit(main())
