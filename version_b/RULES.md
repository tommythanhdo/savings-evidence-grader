# Rule file for the savings evidence grader

Written by the business owner (Tommy Do) on 8 December 2026, before version B was built.
An AI coding tool must follow these rules. The acceptance tests in `tests/` check each one.

1. **Duplicates.** Flag the second row with the same team and task for manual review. Do not reject it automatically.
2. **Impossible sizes.** Flag anything above 160 hours per month for review. Allow a higher limit where the claim covers several employees.
3. **Self-reported hours.** Show them separately as unverified. Keep them out of the headline verified total.
4. **Cash savings.** Require a separate money amount and currency. Hours represent time freed, not cash.
5. **Zero hours.** Reject. Zero is not a saving.
6. **Perceived versus measured.** Self-reported savings measure what people believe they saved. They are not timed before and after, and may not allow for time spent checking and correcting AI output. The report must say so.

## Decisions the builder made to apply the rules (owner to confirm)

- A row flagged for review is held out of every total until a person decides.
- The limit for several employees is 160 hours multiplied by an `employees` column, which defaults to 1.
- A cash row that also carries hours is rejected, and so is a time-freed row that carries a cash amount.
- Duplicate matching ignores capital letters and surrounding spaces.
