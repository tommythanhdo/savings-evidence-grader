#!/usr/bin/env python3
"""Savings evidence grader, version B (built under the owner's rules).

Reads a CSV of claimed savings from an AI tool and grades each claim by how
strong its evidence is.

Columns:
    team, task, hours_saved_per_month, evidence_type, saving_kind,
    cash_amount, currency, employees

    cash_amount, currency and employees may be left blank or left out.
    employees defaults to 1.

Grades (strongest evidence first):
    ledger = A, system_log = B, timed_sample = C, self_report = D

Owner's rules (see RULES.md):
    1. A second row with the same team and task is flagged for review.
    2. More than 160 hours per month per employee is flagged for review.
    3. Self-reported savings are shown separately and never enter the
       verified totals.
    4. A cash claim carries a money amount and a currency, not hours.
       Hours are for time freed only.
    5. Zero or negative hours are rejected.
    6. Self-reported savings are labelled as perceived, not measured.

Rows flagged for review are held out of every total until a person decides.

Usage:
    python savings_evidence_grader.py sample_savings.csv
"""

import argparse
import csv
import math
import sys

GRADES = {
    "ledger": "A",
    "system_log": "B",
    "timed_sample": "C",
    "self_report": "D",
}
VERIFIED_GRADES = ("A", "B", "C")
UNVERIFIED_GRADE = "D"

SAVING_KINDS = ("cash", "time_freed")

REQUIRED_COLUMNS = (
    "team",
    "task",
    "hours_saved_per_month",
    "evidence_type",
    "saving_kind",
)

# Rule 2: the most hours per month one employee can plausibly save.
MAX_HOURS_PER_EMPLOYEE = 160

PERCEIVED_NOTE = (
    "Self-reported figures are perceived savings, not measured. They are not "
    "independently timed and may not allow for time spent checking and "
    "correcting AI output."
)


def clean(value):
    """Return a trimmed string; a missing cell becomes an empty string."""
    return (value or "").strip()


def parse_positive_number(text, name):
    """Return (number, None) or (None, reason)."""
    try:
        number = float(text)
    except ValueError:
        return None, f"{name} is not a number: '{text}'"
    if math.isnan(number) or math.isinf(number):
        return None, f"{name} is not a real number: '{text}'"
    if number <= 0:
        return None, f"{name} must be greater than zero: {text}"
    return number, None


def parse_employees(text):
    """Blank means one employee. Returns (count, None) or (None, reason)."""
    if text == "":
        return 1, None
    try:
        count = int(text)
    except ValueError:
        return None, f"employees is not a whole number: '{text}'"
    if count < 1:
        return None, f"employees must be at least 1: {text}"
    return count, None


def check_row(row):
    """Validate one row. Returns (record, reasons); reasons is empty if valid."""
    reasons = []

    if row.get(None):
        reasons.append("row has more cells than the header has columns")

    team = clean(row.get("team"))
    task = clean(row.get("task"))
    evidence_type = clean(row.get("evidence_type")).lower()
    saving_kind = clean(row.get("saving_kind")).lower()
    hours_text = clean(row.get("hours_saved_per_month"))
    amount_text = clean(row.get("cash_amount"))
    currency = clean(row.get("currency")).upper()

    if not team:
        reasons.append("team is empty")
    if not task:
        reasons.append("task is empty")

    if not evidence_type:
        reasons.append("evidence_type is empty")
    elif evidence_type not in GRADES:
        reasons.append(
            f"unknown evidence_type '{evidence_type}' "
            f"(expected one of: {', '.join(GRADES)})"
        )

    hours = None
    amount = None
    if not saving_kind:
        reasons.append("saving_kind is empty")
    elif saving_kind not in SAVING_KINDS:
        reasons.append(
            f"unknown saving_kind '{saving_kind}' "
            f"(expected one of: {', '.join(SAVING_KINDS)})"
        )
    elif saving_kind == "time_freed":
        if hours_text == "":
            reasons.append("hours_saved_per_month is empty")
        else:
            hours, problem = parse_positive_number(
                hours_text, "hours_saved_per_month"
            )
            if problem:
                reasons.append(problem)
        if amount_text or currency:
            reasons.append(
                "a time_freed claim must not carry a cash amount or currency"
            )
    else:  # cash (rule 4)
        if amount_text == "":
            reasons.append("a cash claim needs a cash_amount")
        else:
            amount, problem = parse_positive_number(amount_text, "cash_amount")
            if problem:
                reasons.append(problem)
        if currency == "":
            reasons.append("a cash claim needs a currency")
        elif not (len(currency) == 3 and currency.isalpha()):
            reasons.append(
                f"currency must be a three-letter code such as EUR: '{currency}'"
            )
        if hours_text:
            reasons.append(
                "a cash claim must not carry hours; hours are for time freed"
            )

    employees, problem = parse_employees(clean(row.get("employees")))
    if problem:
        reasons.append(problem)

    record = {
        "team": team,
        "task": task,
        "hours": hours,
        "amount": amount,
        "currency": currency,
        "employees": employees,
        "evidence_type": evidence_type,
        "saving_kind": saving_kind,
        "grade": GRADES.get(evidence_type),
    }
    return record, reasons


def grade_file(path):
    """Read the CSV and return totals, flagged rows and rejected rows."""
    hours_by_grade = {grade: 0.0 for grade in GRADES.values()}
    rows_by_grade = {grade: 0 for grade in GRADES.values()}
    cash = {}  # (currency, grade) -> [amount, rows]
    review = []
    rejected = []
    first_seen = {}  # (team, task) -> line number of the first valid row
    rows_read = 0
    accepted = 0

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
            line = reader.line_num
            record, reasons = check_row(row)
            label = {"line": line, "team": record["team"], "task": record["task"]}

            if reasons:
                rejected.append({**label, "reasons": reasons})
                continue

            flags = []
            key = (record["team"].lower(), record["task"].lower())
            if key in first_seen:  # rule 1
                flags.append(
                    f"possible duplicate of line {first_seen[key]} "
                    "(same team and task)"
                )
            else:
                first_seen[key] = line

            if record["saving_kind"] == "time_freed":  # rule 2
                limit = MAX_HOURS_PER_EMPLOYEE * record["employees"]
                if record["hours"] > limit:
                    flags.append(
                        f"{record['hours']:g} hours per month is above the "
                        f"limit of {limit} for {record['employees']} employee(s)"
                    )

            if flags:
                review.append({**label, "reasons": flags})
                continue

            accepted += 1
            if record["saving_kind"] == "time_freed":
                hours_by_grade[record["grade"]] += record["hours"]
                rows_by_grade[record["grade"]] += 1
            else:
                entry = cash.setdefault((record["currency"], record["grade"]), [0.0, 0])
                entry[0] += record["amount"]
                entry[1] += 1

    return {
        "rows_read": rows_read,
        "accepted": accepted,
        "hours_by_grade": hours_by_grade,
        "rows_by_grade": rows_by_grade,
        "cash": cash,
        "review": review,
        "rejected": rejected,
    }


def print_rows(items):
    if not items:
        print("  none")
    for item in items:
        team = item["team"] or "(no team)"
        task = item["task"] or "(no task)"
        print(f"  line {item['line']}: {team} / {task}")
        for reason in item["reasons"]:
            print(f"      - {reason}")


def print_report(path, result):
    evidence_for_grade = {grade: name for name, grade in GRADES.items()}
    hours = result["hours_by_grade"]
    rows = result["rows_by_grade"]

    print("Savings evidence grader (version B)")
    print(f"File: {path}")
    print(
        f"Rows read: {result['rows_read']}   accepted: {result['accepted']}   "
        f"needs review: {len(result['review'])}   "
        f"rejected: {len(result['rejected'])}"
    )

    print()
    print("Verified time freed, hours per month (grades A to C)")
    for grade in VERIFIED_GRADES:
        label = f"{grade} ({evidence_for_grade[grade]})"
        print(f"  {label:<20}{hours[grade]:>10.1f} h   {rows[grade]:>3} row(s)")
    verified = sum(hours[g] for g in VERIFIED_GRADES)
    verified_rows = sum(rows[g] for g in VERIFIED_GRADES)
    print(f"  {'Verified total':<20}{verified:>10.1f} h   {verified_rows:>3} row(s)")

    print()
    print("Unverified time freed, hours per month (not in the verified total)")
    label = f"{UNVERIFIED_GRADE} ({evidence_for_grade[UNVERIFIED_GRADE]})"
    print(
        f"  {label:<20}{hours[UNVERIFIED_GRADE]:>10.1f} h   "
        f"{rows[UNVERIFIED_GRADE]:>3} row(s)"
    )
    print(f"  Note: {PERCEIVED_NOTE}")

    print()
    print("Cash savings per month, by currency")
    if not result["cash"]:
        print("  none")
    for currency in sorted({c for c, _ in result["cash"]}):
        verified_cash = 0.0
        for grade in GRADES.values():
            if (currency, grade) not in result["cash"]:
                continue
            amount, count = result["cash"][(currency, grade)]
            status = "verified" if grade in VERIFIED_GRADES else "unverified"
            if grade in VERIFIED_GRADES:
                verified_cash += amount
            label = f"{currency} {grade} ({evidence_for_grade[grade]})"
            print(f"  {label:<24}{amount:>12.2f}   {count:>3} row(s)   {status}")
        print(f"  {currency + ' verified cash total':<24}{verified_cash:>12.2f}")

    print()
    print(f"Needs review ({len(result['review'])}) - held out of all totals")
    print_rows(result["review"])

    print()
    print(f"Rejected rows ({len(result['rejected'])})")
    print_rows(result["rejected"])


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Grade claimed AI savings by strength of evidence."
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
