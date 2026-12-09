# Version A: session log (ungated build)

Source: transcript pasted by Tommy on 8 December 2026. Time taken: roughly 15 minutes (Tommy's estimate, not clocked).

## What happened

1. Tommy pasted the one-paragraph build prompt into a new chat.
2. The AI stated its assumptions, then asked one question: shape the idea first, or build straight away?
3. Tommy answered: "Build straight away".
4. The AI delivered `savings_evidence_grader.py` and `sample_savings.csv` and reported that it had run the tool on the sample.

## Assumptions the AI stated before building

- Values are matched ignoring case and surrounding spaces.
- Hours must be a number greater than zero.
- A row is rejected for a missing field, a bad number, or an unknown evidence_type or saving_kind.
- The sample includes a few deliberately bad rows.
- Python 3.8+ with no installs.

## Rules the AI said it chose without being asked

- Rejected rows are left out of both totals.
- Hours must be greater than zero; zero or negative claims are rejected.
- An empty team or task also rejects the row.
- Matching ignores capital letters and stray spaces.

## Result the AI reported on its own sample

16 rows accepted, 4 rejected. Totals: A 108.0, B 149.0, C 42.0, D 91.0 (390.0 hours); cash 119.0, time_freed 271.0.
Rejected: line 10 ("about 12"), line 13 (manager_estimate), line 16 (-5), line 20 (empty saving_kind).

## Independent re-run (Claude, 8 December 2026, files unchanged)

- Sample file: same totals and same four rejections as the AI reported.
- Duplicate row: counted twice, not flagged.
- 100,000 hours a month for one task: accepted.
- Self-reported hours are included in the same grand total as ledger-backed hours.
- Empty file: clear error, exit code 2. Header-only file: zero totals, no error.
