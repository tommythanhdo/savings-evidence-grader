# Results: one test suite, two builds

Run on 8 December 2026 with Python 3, no installed packages.

| Test group | Tests | Version A (ungated) | Version B (gated) |
|---|---|---|---|
| G: generic input checks | 12 | 12 passed | 12 passed |
| O: owner's business rules | 13 | 3 passed, 10 failed | 13 passed |
| Total | 25 | 15 passed | 25 passed |

## Time the owner spent

| Build | Owner's time | What it went on |
|---|---|---|
| Version A | about 15 minutes | One prompt, one answer ("build straight away"), download. |
| Version B | about 4.5 hours | 30 minutes writing six rules; about 4 hours across two sessions with a second AI (drafting tests, then reviewing the build). |

Both figures are the owner's estimates, not clocked. Much of version B's time went on a false start: the second AI was shown version A's code and wrote tests that matched it, which had to be replaced. A repeat build would be faster.

## Version A's ten failures

| Rule | Failed tests | What version A did |
|---|---|---|
| 1. Duplicates | o01, o02 | Counted the same saving twice. |
| 2. Impossible sizes | o03, o06 | Accepted 161 hours for one person and 400 hours for two. |
| 3. Self-reported hours | o07 | Added them into the one grand total. |
| 4. Cash savings | o08, o09, o10, o11 | Has no money amount or currency; reported cash claims in hours. |
| 6. Perceived versus measured | o13 | Gave no warning on self-reported figures. |

## Limits of this comparison

- Version A was never told the owner's rules. The failures show rules that were missing from the request, not careless coding.
- In o08 and o09 version A does reject the row, but for an unrelated reason (its hours cell is blank). The tests count this as a failure because the stated reason is wrong.
- The G tests were adapted from a specification another AI drafted after reading version A's code, so version A passing all of them is expected.
- Version B and the automated tests were written by an AI (Claude) from the owner's rules. One person built one small tool once. This is a pilot, not evidence of a general effect.
- Version A's passes on o04 and o05 (160 hours, and 300 hours across two employees) are not evidence of a size limit. Version A has no limit at all and accepts any positive number, so it passes those two tests by default. Only o12 (zero hours rejected) shows version A applying an owner rule.
- Known gap in version B: duplicate matching ignores capital letters and surrounding spaces but not extra spaces inside a name, so "Invoice  matching" and "Invoice matching" would not be matched.
- A second AI reran the 25 tests on both builds and got the same counts. Both AI findings above came from that review.
