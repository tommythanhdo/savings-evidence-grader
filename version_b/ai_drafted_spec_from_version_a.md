I reviewed both supplied files: `sample_savings.csv` and `savings_evidence_grader.py`. I also ran the supplied tool against the sample CSV to establish its current baseline.

Below is a test specification written from your perspective as the business owner, not as a programmer. It contains **8 business rules, 12 acceptance tests and a pre-release checklist**.

# **Savings Evidence Grader — Acceptance Test Specification**

## **1. My eight business rules**

1. **One claim per row:** I want each row to represent one claimed monthly saving, with team, task, hours saved, evidence type and saving kind.
2. **Evidence determines the grade:** I want the evidence quality, not the size of the claimed saving, to determine the grade.
3. **Four evidence grades:** I want ledger evidence graded A, system logs B, timed samples C and self-reports D.
4. **Two saving categories:** I want every accepted claim classified as either `cash` or `time_freed`.
5. **Valid hours only:** I want only usable, positive monthly-hour figures included in the calculations.
6. **Separate reporting:** I want to see total hours by evidence grade and separately by saving kind.
7. **Transparent rejection:** I want every rejected row identified, with its CSV line number, team, task and reasons for rejection.
8. **No silent loss of valid data:** I want valid rows included even when other rows in the same CSV are rejected.

The first four rules are explicitly defined in your description. The remaining rules reflect the validation and reporting behaviour in your supplied Python tool.&#x20;

savings_evidence_grader.py



## **2. Acceptance tests**

For consistency, every test uses this CSV header unless stated otherwise:

`team, task, hours_saved_per_month, evidence_type, saving_kind`

The expected results below use the report's displayed precision of one decimal place.

### **Test 1 — Correctly assign all four evidence grades**

**Input rows**

| team       | task             | hours_saved_per_month | evidence_type | saving_kind |
| ---------- | ---------------- | --------------------- | ------------- | ----------- |
| Finance    | Invoice matching | 10                    | ledger        | cash        |
| Operations | System reporting | 20                    | system_log    | time_freed  |
| HR         | CV assessment    | 30                    | timed_sample  | cash        |
| Marketing  | Copy drafting    | 40                    | self_report   | time_freed  |

**Expected result**

- Rows read: 4; accepted: 4; rejected: 0.
- Grade A: 10.0 hours, 1 row.
- Grade B: 20.0 hours, 1 row.
- Grade C: 30.0 hours, 1 row.
- Grade D: 40.0 hours, 1 row.
- Total: 100.0 hours.
- Cash: 40.0 hours, 2 rows.
- Time freed: 60.0 hours, 2 rows.
- Rejected rows: none.

### **Test 2 — Correctly add multiple claims and decimal hours**

**Input rows**

| team       | task               | hours_saved_per_month | evidence_type | saving_kind |
| ---------- | ------------------ | --------------------- | ------------- | ----------- |
| Finance    | Invoice matching   | 10.25                 | ledger        | cash        |
| Finance    | Reconciliation     | 5.75                  | ledger        | cash        |
| IT         | System monitoring  | 4.5                   | system_log    | cash        |
| Operations | Report compilation | 12.5                  | system_log    | time_freed  |

**Expected result**

- Rows read: 4; accepted: 4; rejected: 0.
- Grade A: 16.0 hours, 2 rows.
- Grade B: 17.0 hours, 2 rows.
- Grade C: 0.0 hours, 0 rows.
- Grade D: 0.0 hours, 0 rows.
- Total: 33.0 hours.
- Cash: 20.5 hours, 3 rows.
- Time freed: 12.5 hours, 1 row.
- Rejected rows: none.

### **Test 3 — Handle capitalisation and surrounding spaces**

**Input**

Header: `TEAM , TASK , HOURS_SAVED_PER_MONTH , EVIDENCE_TYPE , SAVING_KIND`

| team    | task             | hours_saved_per_month | evidence_type | saving_kind |
| ------- | ---------------- | --------------------- | ------------- | ----------- |
| Finance | Invoice matching | 7.5                   | LEDGER        | CASH        |

**Expected result**

- Rows read: 1; accepted: 1; rejected: 0.
- Grade A: 7.5 hours, 1 row.
- Grades B, C and D: 0.0 hours, 0 rows each.
- Cash: 7.5 hours, 1 row.
- Time freed: 0.0 hours, 0 rows.
- Rejected rows: none.

This test checks the normalisation behaviour currently present in the script.

### **Test 4 — Reject a non-numeric hours claim**

**Input rows**

| team      | task           | hours_saved_per_month | evidence_type | saving_kind |
| --------- | -------------- | --------------------- | ------------- | ----------- |
| Marketing | Image resizing | about 12              | timed_sample  | time_freed  |

**Expected result**

- Rows read: 1; accepted: 0; rejected: 1.
- All grade totals: 0.0 hours.
- Both saving-kind totals: 0.0 hours.
- Rejected row, line 2: Marketing / Image resizing.
- Reason: `hours_saved_per_month is not a number: 'about 12'`

### **Test 5 — Reject an empty hours field**

**Input rows**

| team       | task            | hours_saved_per_month | evidence_type | saving_kind |
| ---------- | --------------- | --------------------- | ------------- | ----------- |
| Operations | Shift reporting |                       | timed_sample  | time_freed  |

**Expected result**

- Rows read: 1; accepted: 0; rejected: 1.
- All grade and saving-kind totals: 0.0 hours.
- Rejected row, line 2: Operations / Shift reporting.
- Reason: `hours_saved_per_month is empty`

### **Test 6 — Reject zero and negative hours**

**Input rows**

| team        | task            | hours_saved_per_month | evidence_type | saving_kind |
| ----------- | --------------- | --------------------- | ------------- | ----------- |
| Finance     | Zero saving     | 0                     | ledger        | cash        |
| Engineering | Negative saving | -5                    | timed_sample  | time_freed  |

**Expected result**

- Rows read: 2; accepted: 0; rejected: 2.
- All grade and saving-kind totals: 0.0 hours.
- Line 2: Finance / Zero saving.
  - Reason: `hours_saved_per_month must be greater than zero: 0`
- Line 3: Engineering / Negative saving.
  - Reason: `hours_saved_per_month must be greater than zero: -5`

### **Test 7 — Reject non-finite numerical values**

**Input rows**

| team    | task              | hours_saved_per_month | evidence_type | saving_kind |
| ------- | ----------------- | --------------------- | ------------- | ----------- |
| Finance | Invalid numeric A | nan                   | ledger        | cash        |
| Finance | Invalid numeric B | inf                   | system_log    | time_freed  |

**Expected result**

- Rows read: 2; accepted: 0; rejected: 2.
- All grade and saving-kind totals: 0.0 hours.
- Line 2: Finance / Invalid numeric A.
  - Reason: `hours_saved_per_month is not a real number: nan`
- Line 3: Finance / Invalid numeric B.
  - Reason: `hours_saved_per_month is not a real number: inf`

### **Test 8 — Reject unsupported evidence and saving categories**

**Input rows**

| team | task         | hours_saved_per_month | evidence_type    | saving_kind |
| ---- | ------------ | --------------------- | ---------------- | ----------- |
| HR   | CV screening | 4                     | manager_estimate | voucher     |

**Expected result**

- Rows read: 1; accepted: 0; rejected: 1.
- All grade and saving-kind totals: 0.0 hours.
- Rejected row, line 2: HR / CV screening.
- Both reasons must appear:
  1. `unknown evidence_type 'manager_estimate' (expected one of: ledger, system_log, timed_sample, self_report)`
  2. `unknown saving_kind 'voucher' (expected one of: cash, time_freed)`

### **Test 9 — Report every problem in a row, not just the first**

**Input rows**

| team | task | hours_saved_per_month | evidence_type | saving_kind |
| ---- | ---- | --------------------- | ------------- | ----------- |
|      |      |                       |               |             |

**Expected result**

- Rows read: 1; accepted: 0; rejected: 1.
- All grade and saving-kind totals: 0.0 hours.
- Rejected row, line 2: (no team) / (no task).
- All five reasons must appear:
  1. `team is empty`
  2. `task is empty`
  3. `hours_saved_per_month is empty`
  4. `evidence_type is empty`
  5. `saving_kind is empty`

### **Test 10 — Reject a row containing extra cells**

**Input rows**

| team    | task             | hours_saved_per_month | evidence_type | saving_kind | Extra cell |
| ------- | ---------------- | --------------------- | ------------- | ----------- | ---------- |
| Finance | Invoice matching | 8                     | ledger        | cash        | unexpected |

**Expected result**

- Rows read: 1; accepted: 0; rejected: 1.
- All grade and saving-kind totals: 0.0 hours.
- Rejected row, line 2: Finance / Invoice matching.
- Reason: `row has more cells than the header has columns`

### **Test 11 — Identify missing required CSV columns**

**Input header**

`team,task,hours_saved_per_month,evidence_type`

**Input row**

`Finance,Invoice matching,10,ledger`

**Expected result**

- The file must fail validation before processing any data rows.
- No normal totals report must be produced.
- The program must return exit status 2.
- Error message:

`Error: could not read test.csv: missing column(s): saving_kind. Found: team, task, hours_saved_per_month, evidence_type`

### **Test 12 — Reproduce the supplied sample CSV results**

**Input**

Use the attached `sample_savings.csv` without changing any of its 20 data rows.

**Expected result**

Baseline verified against supplied tool

| Evidence grade   | Hours     | Accepted rows |
| ---------------- | --------- | ------------- |
| A — ledger       | 108.0     | 5             |
| B — system_log   | 149.0     | 5             |
| C — timed_sample | 42.0      | 2             |
| D — self_report  | 91.0      | 4             |
| **Total**        | **390.0** | **16**        |

| Saving kind | Hours     | Accepted rows |
| ----------- | --------- | ------------- |
| Cash        | 119.0     | 6             |
| Time freed  | 271.0     | 10            |
| **Total**   | **390.0** | **16**        |

Rows read: 20; accepted: 16; rejected: 4.

The rejected rows must be:

| CSV line | Team / task                           | Expected reason                                       |
| -------- | ------------------------------------- | ----------------------------------------------------- |
| 10       | Marketing / Image resizing            | `hours_saved_per_month is not a number: 'about 12'`   |
| 13       | HR / CV screening                     | Unknown evidence type `manager_estimate`              |
| 16       | Engineering / Test case writing       | `hours_saved_per_month must be greater than zero: -5` |
| 20       | Operations / Shift report compilation | `saving_kind is empty`                                |

The exact reason wording for each is specified in Tests 4, 6, 7 and 8 where applicable. These baseline figures were obtained by running the supplied script against your attached CSV.

## **3. Checklist: gates before trusting an AI-built internal tool**

A tool running without errors is not necessarily a tool producing reliable business results. I would require these gates before using its output for management reporting.

| Gate                                         | Who checks it?                             | Evidence that it has passed                                                                                                                  | Can it be automated?                                                                                              |
| -------------------------------------------- | ------------------------------------------ | -------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------- |
| **1. Business rules approved**               | Business owner (you)                       | Written agreement on evidence grades, saving categories, validation rules and calculation logic.                                             | Partly. Rules can be documented and checked, but business judgement requires a person.                            |
| **2. Input data verified**                   | Data owner or team submitting the CSV      | Source documents support the claimed hours; samples are traceable to ledgers, system logs or timed observations.                             | Partly. Format and missing-value checks can be automated; evidence authenticity needs human review.               |
| **3. Acceptance tests passed**               | Developer and non-engineer business tester | All 12 tests produce the specified totals, rejection messages and error behaviour.                                                           | Yes, largely. Tests can run automatically whenever the tool changes.                                              |
| **4. Calculations independently reconciled** | Finance or Operations representative       | A separate spreadsheet reproduces the grade and saving-kind totals for selected test files.                                                  | Partly. Totals can be recalculated automatically, but an independent reviewer should approve the reconciliation.  |
| **5. Security and access reviewed**          | IT or security reviewer                    | No exposed passwords, API keys or unnecessary personal data; access to input files and reports is restricted appropriately.                  | Partly. Secret scanning and dependency checks can be automated; access and privacy decisions need human approval. |
| **6. Release and monitoring approved**       | Business owner and IT support              | A version-controlled release, backup of the original data, rollback procedure and a documented process for investigating unexpected results. | Partly. Versioning, backups and logs can be automated; release approval remains a human responsibility.           |

**My release rule:** I would not trust the savings figures for a business decision until the business rules are approved, the acceptance tests pass, and Finance or Operations has independently reconciled the totals.

## **4. Questions I need you to decide**

The supplied Python script already makes some choices that are not explicit in your written business rules. I have reflected its current behaviour in the relevant tests, but these should be confirmed before treating them as permanent requirements.

1. **Cash versus hours:** Should a `cash` claim still be entered as hours and reported in hours, as the current tool does? Or should cash savings have a separate monetary amount and currency?
2. **Duplicate claims:** If two rows describe the same team's task and claim the same saving, should both count, or should the tool flag a possible duplicate?
3. **Capitalisation and spaces:** Should values such as `LEDGER`, `Ledger` and `ledger` be accepted as equivalent to `ledger`?
4. **Missing team or task:** Should a row be rejected whenever either field is blank, as the current tool does?
5. **Valid hours:** Do you want to require a positive, finite number only, rejecting zero, negative values, `nan` and `inf`?
6. **Missing columns:** Should a missing required column stop the entire file from being processed, or should the tool report a file-level error and leave the user to correct it?
7. **Extra cells:** Should a row with an unexpected additional value be rejected, as in Test 10, or should the extra value be ignored?
8. **Precision:** Is one decimal place sufficient for the displayed totals, or should the report preserve more precision?

These are the decisions I would get from you before a programmer locks the acceptance criteria.

## **80/20**

**Your most important control is independent reconciliation: prove that accepted rows, rejected rows and reported totals all match the underlying evidence before anyone uses the savings figure.**