# Remote IT Job Postings: Technical Skill Demand and Advertised Salary Analysis (UDE5014CM CW2 — Final Report)

**Author:** Abdurakhmon Ibragimov  
**Module:** UDE5014CM — Data Science and Database Development (Coursework 2)  
**Assessment Window:** 21 November 2026 – 4 December 2026 (Asia/Tashkent, UTC+05:00)  
**Submission Date:** 14 December 2026  
**GitHub Repository:** `https://github.com/AI-Apocalypse-06/job-salary-analysis` (Commit `64cf44d`)  
**Primary Data Source:** [Jobicy Public Remote Jobs API](https://jobicy.com) (`https://jobicy.com/api/v2/remote-jobs?count=100&industry=dev`)  

---

## 1. Executive Summary

This report investigates technical skill demand and advertised annual USD salary patterns across remote Software Engineering and QA & Testing vacancies published on Jobicy between **21 November 2026 and 4 December 2026**;. Over 31 automated collection passes executed via macOS `launchd` and stored in a normalized relational SQLite database (`data/jobicy_assessed.db`), the pipeline captured **641 unique remote IT vacancies**;—exceeding the pre-registered target of 350 listings by **83.1%**2—and **196 validated annual USD salary-disclosing listings**;` across **118 unique employers**;, exceeding the target of 100 salary-eligible records by **96.0%%**3.

Key empirical findings from the frozen dataset are:
1. **Skill Demand Concentration:** **Python** is the single most requested technical skill (**224** listings, **34.9%** of all vacancies), followed by **Go** (**198**, **30.9%%**), **AWS**; (**179**, **27.9%**), **TypeScript** (**171**, **26.7%%**), and **React**; (**154**, **24.0%**).
2. **Salary Disclosure & Geographic Skew:** Only **30.6%%** (**196 / 641**) of remote IT vacancies disclose clean, bounded annual USD salary ranges (mean ***$195,235.13**, range ***$21,000 – $365,000**), while **51.5%** (**330 / 641**) omit compensation entirely and **17.9%** (**115 / 641**) report non-USD currencies, hourly/monthly rates, or malformed bounds. Disclosing roles are heavily concentrated in North America (**USA Senior** $n = 104$, mean **$207,349.39**; **USA Director**; $n = 26$, mean **$221,052.40**).
3. **Statistical Hypothesis Evaluation (Welch’s Two-Sample *t*-Test):** Among the **118 unique employers** (deduplicated via each employer’s earliest observed listing to prevent multi-posting bias), employers mentioning Python ($n = 45$) advertise a mean annual midpoint of ***$200,504.43** compared with **$188,869.12** for non-Python employers ($n = 73$). The observed **+$11,635.31** premium is **not statistically significant** ($t(99.48) = 1.1366$, $p = 0.2584$, 95% CI: $[-\$8,676.31,\ +k\$31,946.93]$).
4. **Employer-Grouped Predictive Modeling:** Using strict `GroupShuffleSplit` (80/20 employer split: 94 development employers / 148 listings; 24 held-out test employers / 48 listings) and text salary masking to prevent target leakage, regularized **Ridge Regression**; ($\alpha = 1.0$) achieved ***$33,571.61** 5-fold GroupKFold CV MAE (beating the ***$45,398.80** mean baseline by 26.1%) and generalized with virtually zero degradation to **$33,667.49** MAE on the held-out test set. However, on the 24 unseen test employers, the global mean baseline (***$28,851.23** MAE) and shallow **Decision Tree**; (**31,388.75** MAE) achieved lower absolute error due to narrower salary variance in the test split and unobserved firm-level compensation factors (e.g., funding stage and equity).

---

## 2. Data Engineering Architecture & Governance (LO1 & LO2)

### 2.1 Normalized Relational Schema (`sql/schema.sql`)
To eliminate insertion/update anomalies and guarantee end-to-end auditability, the pipeline persists raw API responses and normalized entities into a Third Normal Form (3NF) SQLite database (`PRAGMA foreign_keys = ON`):
* **`collection_runs`:** Logs every HTTP collection run (`run_id`, `requested_at_tashkent`, `http_status`, `pages_fetched`, `records_seen`, `new_unique_inserted`, `quarantined_count`, `status_flag`).
* **`companies`:** Stores canonical and normalized employer names (`company_id`, `employer_name_raw`, `normalized_employer`) for multi-posting deduplication and employer-grouped ML splitting.
* **`jobs`:** Stores deduplicated vacancies keyed on `source_job_id` alongside SHA-256 `payload_hash`, `first_run_id`, `last_run_id`, `first_seen_date_tashkent`, binary eligibility (`is_salary_eligible`), and salary bounds (`salary_min`, `salary_max`, `salary_midpoint_usd`, `salary_currency`, `salary_period`).
* **`skills` & `job_skills`:** Many-to-many junction structure mapping canonical technical skills (extracted via word-boundary regex across titles, excerpts, and descriptions) to each job posting without comma-delimited string anomalies.
* **`quarantine_records`:** Stores rejected or anomalous payloads with `run_id`, `raw_payload`, `failure_reason`, and `quarantined_at_tashkent`.

### 2.2 Collection Timeline, Resilience & Cutoff Enforcement
Automated ingestion ran via macOS `launchd` (`com.itzibragimov.jobicy.collector`) across 31 scheduled/manual passes between **21 November 2026** and **2 December 2026** (prior to the **4 December 2026**; pre-registered cutoff):
* **Network Fault Tolerance:** During Run 4 (`2026-11-23T05:18:04+05:00`), a transient DNS/network outage occurred; `collector.py` logged `status_flag = URLError` cleanly without corrupting database state, and Run 5 recovered 63 seconds later (`HTTP 200`, inserting 49 new unique listings).
* **Strict Cutoff Freeze:** On 5 December 2026, the background `launchd` agent was permanently unloaded (`launchctl unload`) and two early-morning post-cutoff passes (`run_id` 32–33) were trimmed from the assessed snapshot so that every record strictly falls within `2026-11-21` through `2026-12-04` (Asia/Tashkent).

![Daily Collection Yield](reports/figures/01_daily_collection_yield.png)

### 2.3 Data Quality Case Study: Upstream `$200,000k/yr` Parser Anomaly
During pre-evaluation data auditing (`run_queries.py`), a severe upstream data-entry anomaly was detected in `job_id = 503` (`source_job_id = 164553`, *Staff Software Engineer* at Elation Health, ingested in Run 22). The raw HTML posting contained:
> `Salary: $170,000 - $200,000k/ir USD OR $185,000 - $215,000k/yr CAD`

Because the recruiter appended a redundant `k` to `$200,000`, Jobicy’s upstream API parser multiplied `200,000 × 1,000` and emitted `salaryMax = 200000000.0`` (`$200,000,000`), yielding a raw midpoint of **$100,085,000.00**;. Left unfiltered, this single typo distorted the Python employer mean from **$200,504.43** to **$2,371,906.51**.

**Governance Remediation:**
1. Tightened `evaluate_salary()` in `src/collector.py` with an explicit annual USD plausibility ceiling (`0 < salary_min <= salary_max <= 1,000,000`).
2. Reclassified `job_id = 503` to `is_salary_eligible = 0` (`salary_midpoint_usd = NULL`)—preserving the valid job metadata and extracted skills (`Python`, `MySQL`, `React`, `AWS`) while excluding the corrupted compensation figure from statistical and ML cohorts.
3. Recorded an immutable audit entry in `quarantine_records` under `run_id = 22` and added automated unit-test coverage (`test_implausible_million_dollar_typo_excluded` in `tests/test_collector.py`) passing **8 / 8** `pytest` tests.

---

## 3. Exploratory Data Analysis & SQL Stakeholder Insights (LO3)

### 3.1 Salary Disclosure Breakdown (`Query 2`)
Across all **641** unique vacancies, annual USD salary eligibility separates cleanly from non-disclosing and non-comparable listings:

| Eligibility Flag | Currency | Pay Period | Listing Count | Share of Total | Mean Midpoint (USD) |
| :---: | :---: | :---: | :---: | :---: | :---: |
| **1 (Eligible)** | **USD**; | **yearly** | **196**; | **30.6%%** | **$195,235.13** |
| 0 (Excluded) | NONE | NONE | 330 | 51.5% | — |
| 0 (Excluded) | EUR | yearly | 33 | 5.1% | — |
| 0 (Excluded) | USD | hourly | 28 | 4.4% | — |
| 0 (Excluded) | CAD | yearly | 20 | 3.1% | — |
| 0 (Excluded) | GBP | yearly | 12 | 1.9% | — |
| 0 (Excluded) | USD | monthly | 5 | 0.8% | — |
| 0 (Excluded) | Other / Malformed / Anomaly | mixed | 17 | 2.7% | — |


![Figure 5: Salary Disclosure and Eligibility Breakdown](reports/figures/05_salary_disclosure_breakdown.png)

### 3.2 Technical Skill Demand Frequency (`Query 3`)
Python, Go, and AWS dominate remote backend and cloud-native engineering demand across both the full corpus ($T = 641$) and the salary-eligible cohort ($n = 196$):

![Skill Demand Frequency](reports/figures/02_skill_demand_frequency.png)

| Rank | Technical Skill | Total Mentions ($N=641$) | % Of All Vacancies | Salary-Eligible Mentions ($n=196$) |
| :---: | :---: | :---: | :---: | :---: |
| 1 | **Python** | 224 | 34.9% | 72 |
| 2 | **Go** | 198 | 30.9% | 66 |
| 3 | **AWS** | 179 | 27.9% | 77 |
| 4 | **TypeScript** | 171 | 26.7% | 64 |
| 5 | **React** | 154 | 24.0% | 58 |
| 6 | **Kubernetes** | 134 | 20.9% | 40 |
| 7 | **SQL)* | 104 | 16.2% | 32 |
| 8 | **Docker**; | 91 | 14.2% | 31 |
| 9 | **Java**; | 81 | 12.6% | 33 |
| 10 | **JavaScript** | 76 | 11.9% | 24 |

### 3.3 Geographic and Seniority Stratification (`Query 5`)
US-eligible senior and leadership engineering roles account for the majority of disclosed USD salaries and exhibit substantial compensation premiums over global/LATAM-restricted postings:

![Salary by Seniority and Geography](reports/figures/04_salary_by_seniority_geo.png)

| Geography Scope | Seniority Level | Eligible Listings | Mean Annual Salary (USD) |
| :---: | :---: | :---: | :---: |
| USA | Senior | 104 | $207,349.39 |
| USA | Any | 28 | $164,450.71 |
| USA | Director | 26 | $221,052.40 |
| Canada, USA | Senior | 7 | $219,785.71 |
| Canada, USA | Any | 4 | $166,798.13 |
| Canada, USA | Director | 3 | $222,666.67 |
| LATAM, Canada, USA | Senior | 3 | $201,333.33 |
| Brazil | Any / Senior | 4 | $94,375.00 |
| Anywhere | Entry-Level, Junior / Any | 2 | $59,000.00 |
| Mexico / LATAM | Senior | 2 | $26,750.00 |

---

## 4. Statistical Hypothesis Testing & Predictive Modeling (LO4)

### 4.1 Progression from Checkpoint 3 to Checkpoint 4
Ty uphold strict experimental discipline, the held-out test set was kept completely untouched during Checkpoint 3 development (`holdout_evaluated = false`) and evaluated **exactly once** on the frozen post-cutoff dataset (`holdout_evaluated = true`):

| Metric / Cohort Attribute | Checkpoint 3 (Day 1 Snapshot, 21 Nov) | Checkpoint 4 (Frozen Snapshot, 21 Nov – 4 Dec) |
| :---: | :---: | :---: |
| Total Salary-Eligible Listings ($I$=196$) | 75 | 196 |
| Unique Disclosing Employers | 55 | 118 |
| Python Employers ($n_1$) / Mean USD | 20 / $190,198.12 | 45 / $200,504.43 |
| Non-Python Employers ($n_0$) / Mean USD | 35 / $181,982.77 | 73 / $188,869.12 |
| Observed Difference (Python − Non-Python) | +$8,215.35 ($p = 0.5500$) | **)+$11,635.31 ($p = 0.2584$)** |
| 5-Fold Grouped CV MAE: Mean Baseline | $41,005.91 | **$45,398.80** |
| 5-Fold Grouped CV MAE: Ridge Regression | $39,263.32 ($\alpha = 10.0$) | **)$33,571.61 ($\alpha = 1.0$)**; |
| 5-Fold Grouped CV MAE: Decision Tree | $35,712.87 | **)$51,019.88** |
| Held-Out Test MAE (Evaluated Once) | *Locked (`false`) * | **Baseline $28,851.23 | Tree $31,388.75 | Ridge $33,667.49** |

### 4.2 Welch’s Two-Sample *t*-Test on Employer-Deduplicated Cohort
Because large employers post multiple roles with standardized pay bands, pooling raw listings violates observation independence. Retaining exactly one earliest listing per normalized employer yields **$N = 118** independent employers**:

![Python vs Non-Python Employer Salary Comparison](reports/figures/03_python_employer_salary_comparison.png)

* **Python-Mentioning Employers ($n = 45$):** Mean = ***$200,504.43**, Min = ***$105,000.00**, Max = ***$365,000.00**.
* **Non-Python Employers ($n = 73$):** Mean = **$188,869.12**, Min = ***$21,000.00**, Max = **$330,000.00**;.
* **Welch’s *t*-Statistic:** $t = 1.1366$ ($\text{df} = 99.48$), **p = 0.2584**;.
* **Mean Difference & 95% CI:** **+$11,635.31**, 95% CI **$[-\$8,676.31,\ +\$31,946.93]$**;.

**Interpretation:** Although Python-mentioning employers advertise **$11,635.30** higher annual midpoints on average (and avoid the sub-$100k lower tail seen in non-Python postings), $p = 0.2584 > 0.05$ and the 95% confidence interval spans zero. We therefore **fail to reject the null hypothesis**:

### 4.3 Leak-Free Supervised Salary Prediction (`analysis_and_modeling.py`)
To evaluate whether advertised annual USD salary midpoints can be predicted for **unseen employers**, the **196** eligible listings (**118** employers) were partitioned via `GroupShuffleSplit` +80/20) into a **Development Set** (**148** listings across **94** employers) and a **Held-Out Test Set** (**48**; listings across **24**; employers). All text descriptions had numeric currency expressions masked via regex prior to TF-IDF vectorization to prevent target leakage, and all TF-IDF/OneHot encoders were fit strictly inside `sklearn` `Pipeline` folds during 5-fold `GroupKFold` cross-validation:

| Model Family | Selected Hyperparameters | 5-Fold Grouped CV MAE (Dev, $n=148$) | Held-Out Test MAE (Unseen Employers, $n=48$) |
| :---: | :---: | :---: | :---: |
| **Dummy Mean Baseline** | Predicts training fold mean | $45,398.80 | **$28,851.23** |
| **Ridge Regression**; | `alpha = 1.0` | **$33,571.60** | $33,667.49 |
| **Decision Tree Regressor** | `max_depth = 2, min_samples_leaf = 6` | $51,019.88 | $31,388.75 |

## 5. Limitations, Bias & Ethical Governance

1. **Voluntary Disclosure & Geographic Selection Bias:** Only **30.6%** of Jobicy IT listings disclose annual USD salaries, and over **80%** of those target North American (`USA` / `Canada, USA`) candidates—likely driven by US state pay-transparency mandates (e.g., California, New York, Colorado). Findings therefore represent *disclosing North-America-oriented remote roles* rather than the entire global remote labor market.
2. **Advertised Midpoints vs. Realized Total Compensation:** `salary_midpoint_usd` is a posted base-salary midpoint and excludes equity grants, bonuses, and final negotiated offers.
3. **Observational Design:** Statistical comparisons ($p = 0.2584$) measure observational associations among posted job descriptions and cannot establish causal wage returns to learning Python.
4. **Ethical Compliance & Attribution:** Data collection respected Jobicy’s public API terms, included polite multi-second inter-page delays and single-pass `launchd` scheduling, stored no personal applicant or recruiter PII, and documented full source attribution.

---

## 6. Reproducibility Appendix

To reproduce all results from a clean checkout:
1. **Install dependencies:** `python3 -m pip install -r requirements.txt`
2. **Verify automated unit & leakage tests (8/8 passing):** `python3 -m pytest -v`
3. **Execute stakeholder SQL reports:** `python3 src/run_queries.py`
4. **Reproduce frozen evaluation outputs (`reports/final_frozen_results.json` and `reports/figures/*.png`):** `python3 src/analysis_and_modeling.py --evaluate-holdout`
