# Representative Dated AI-Use Log (UDE5014CM Assessment 2)

**Author:** Abdurakhmon Ibragimov  
**Repository:** `https://github.com/AI-Apocalypse-06/job-salary-analysis.git`  
**AI Assessment Category:** Green — AI Integrated  
**Tools Used:** Google Gemini & Anthropic Claude (code scaffolding, SQL query structuring, unit-test drafting, data-governance debugging, and report proofreading/structuring)

---

## Dated Development & Verification Entries

### 1. 19 November 2026 — Project Proposal & Feasibility Scoping (Teaching Week 5)
* **AI Assistance:** Used Gemini to refine the employer-deduplication rationale (1 earliest listing per employer to preserve observation independence for Welch's *t*-test) and verify regex salary-masking rules against target leakage.
* **Student Verification & Rejection:** Rejected generic advice to supplement small early samples with public Kaggle salary CSVs, enforcing the strict primary-data rule via `feasibility/feasibility_snapshot_20261119.json` (100/100 live Jobicy API records) and obtaining written Module Leader approval from Sanjar Bekov.

### 2. 21 November 2026 — Checkpoints 1, 2 & 3 Implementation (`7d86ba7`, `4ce3393`, `639ae63`)
* **AI Assistance:** Used AI scaffolding to structure the 3NF SQLite DDL (`sql/schema.sql`), pagination/retry collector (`src/collector.py`), stakeholder SQL queries (`src/run_queries.py`), and `sklearn` `GroupShuffleSplit` / `GroupKFold` modeling pipeline (`src/analysis_and_modeling.py`).
* **Student Verification & Correction:** Independently ran `pytest -v` at each checkpoint tag (`checkpoint-1`, `checkpoint-2`, `checkpoint-3`), verified foreign-key enforcement (`PRAGMA foreign_keys = ON`), and locked `--evaluate-holdout` behind a CLI flag (`holdout_evaluated: false` in `reports/checkpoint3_dev_results.json`) so the held-out test split remained untouched during development.

### 3. 5 December 2026 — Cutoff Freeze & `$200,000k/yr` Anomaly Quarantine (`1b20416`)
* **AI Assistance:** Used Gemini to audit SQL Query 4/5 outputs prior to test evaluation, identifying `job_id = 503` (*Staff Software Engineer* at Elation Health, `salaryMax = 200000000.0`) caused by an upstream Jobicy parser bug on `$200,000k/yr`.
* **Student Verification & Correction:** Corrected an initial AI test draft that passed 4 positional arguments to `evaluate_salary(raw_job: dict)` (causing a `TypeError`), updated the test to pass a dictionary and assert 7-tuple outputs (`res[2] is None and res[5] == 0`), tightened `evaluate_salary()` with `s_max <= 1_000_000`, logged an immutable `quarantine_records` entry under `run_id = 22`, and verified `7 passed` in `pytest -v`.

### 4. 7 December 2026 — Frozen Held-Out Evaluation & Live Dashboard (`1b20416`, `27b80f7`)
* **AI Assistance:** Used Gemini to build `src/live_dashboard.py` (standard-library `ThreadingHTTPServer` + Chart.js on port 8050) and draft the initial Markdown/Word report export script.
* **Student Verification & Correction:** Executed `--evaluate-holdout` once on the frozen dataset (`reports/final_frozen_results.json`), caught and fixed an `IndexError` in the `.docx` table exporter caused by pipe characters inside table cells, and pushed commit `27b80f7`.

### 5. 14 December 2026 — Final Brief Compliance Audit, 8th Test, 5th Figure & Report Refinement
* **AI Assistance:** Used Claude and Gemini to audit the repository against every UDE5014CM Assessment 2 rubric rule, implement an 8th automated dashboard integration test (`tests/test_dashboard.py`), generate a 5th visualization (`05_salary_disclosure_breakdown.png`), measure case-sensitive vs. case-insensitive `Go`/`React` false-positive rates (`100` vs. `82` for Go; `150` vs. `2` for React), redact full copyrighted HTML `job_description` text from the committed SQLite snapshot, and verify the ~3,500-word final report and PDF.
* **Student Verification:** Verified all 8 `pytest` tests, inspected all 5 figures, executed a fresh clean-checkout test run, and confirmed every metric against `reports/final_frozen_results.json` and `src/run_queries.py`.
