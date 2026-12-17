# Savings evidence grader: one tool, built twice

![tests](https://github.com/tommythanhdo/savings-evidence-grader/actions/workflows/tests.yml/badge.svg)

A small pilot by Tommy Do (MSc Digital Innovation, UCD Smurfit), December 2026.

I am not a software engineer. This was my first time building software with an AI tool. I built the same small tool twice to see what a non-engineer's rules add to an AI-coded build.

## The tool

It reads a CSV of claimed savings from an AI tool and grades each claim by its evidence: ledger (A), system log (B), timed sample (C), self-report (D).

## What I did

1. **Version A, ungated.** I gave an AI one paragraph describing the tool and accepted what it built. About 15 minutes.
2. **My rules.** I wrote six business rules from my own experience in audit and banking (`version_b/RULES.md`). About 30 minutes.
3. **Version B, gated.** An AI (Claude) built the tool again from my rules and wrote 25 automated tests. I confirmed four design decisions it had to make.
4. **Comparison.** The same 25 tests were run against both versions. A second AI reran them and got the same counts.

## What happened

| Test group | Tests | Version A | Version B |
|---|---|---|---|
| Generic input checks | 12 | 12 passed | 12 passed |
| My business rules | 13 | 3 passed | 13 passed |

Version A handled everything a programmer would check. It missed what only the business owner knew: duplicate claims, impossible hours, cash reported as hours, and self-reported savings mixed in with evidenced ones.

Version B cost me about 4.5 hours against 15 minutes for version A.

## What surprised me

- When I asked a second AI to draft my tests, I showed it version A's code. It wrote tests that described what version A already did, so version A would have passed all of them. I had to start again from my own rules. Tests written after the build certify whatever was built.
- Before building version A, the AI listed four rules it had chosen for me. All four were generic. It made business decisions on my behalf and told me afterwards.

## Limits

See `RESULTS.md`. In short: version A was never told my rules, an AI wrote the code and the tests, the times are estimates, and this is one person building one small tool once.

## Automatic check

Every change to this repository reruns the 25 tests on both builds (`.github/workflows/tests.yml`). The check passes only if version B passes all 25 and version A still fails exactly 10, so the table above cannot drift from the code.

It was added on 9 December 2026, after the comparison was scored. Claude wrote the workflow at my request, and it arrived as a pull request with the check run on it.

## Further tests

On 17 December 2026 eight more tests were added in `tests/test_edge_cases.py`. Claude wrote them at my request and I reviewed them in a pull request before merging. They check version B only and cover cases the first 25 did not: the exact limit for three employees (480 and 481 hours), three copies of one claim, a flagged self-report, a time-freed row carrying cash, two currencies, and the published sample file's totals. They sit in their own file so the 25-test comparison above stays as it was scored.

## Run it

Python 3, nothing to install.

```
python version_b/savings_evidence_grader.py version_b/sample_savings.csv
GRADER=version_a/savings_evidence_grader.py python -m unittest tests.test_grader
GRADER=version_b/savings_evidence_grader.py python -m unittest tests.test_grader
GRADER=version_b/savings_evidence_grader.py python -m unittest tests.test_edge_cases
```

All data is invented.
