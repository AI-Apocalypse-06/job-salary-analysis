# Remote IT Job Postings: Skills and Advertised Salary Analysis (UDE5014CM CW2)

Individual Data Science and Database Development Project evaluating technical skill demand and advertised annual USD midpoint salaries across remote Software Engineering and QA & Testing vacancies on [Jobicy](https://jobicy.com).

## Attribution & Frozen Dataset Provenance
Primary data was collected via the public Jobicy API (`https://jobicy.com/api/v2/remote-jobs?count=100&industry=dev`) in accordance with Jobicy API terms permitting storage and processing with attribution. The assessed snapshot (`data/jobicy_assessed.db`) is frozen between **21 November 2026 and 4 December 2026** (Asia/Tashkent), comprising **641 unique IT vacancies** and **196 validated annual USD salary-eligible listings** across **118 unique employers** (with 1 upstream `$200,000k/yr` parser anomaly quarantined and audited in `quarantine_records`).

## Setup & Clean-Checkout Reproduction

1. **Install dependencies:**
   `python3 -m pip install -r requirements.txt`

2. **Run automated unit and leakage-prevention tests (7/7 passing):**
   `python3 -m pytest -v`

3. **Run Checkpoint 2/4 stakeholder SQL queries and daily yield report:**
   `python3 src/run_queries.py`

4. **Run statistical analysis and grouped ML pipeline (frozen evaluation):**
   `python3 src/analysis_and_modeling.py --evaluate-holdout`
