# Data Quality & Governance Checker

A Python + SQL tool that profiles a banking dataset for data-quality and governance gaps, tests it against business-rule controls, rates every finding by severity, and uses a local LLM (Ollama) to explain the results in plain English for non-technical readers.

## Why this exists
Banks rely on data they cannot always trust. This tool automates the first-pass checks a risk or compliance analyst would otherwise do by hand, and keeps everything local (no customer data leaves the machine, which matters for banking data).

## What it checks

**Field-level checks (run on every column)**

| Dimension | Check | Severity logic |
|---|---|---|
| Completeness | Missing / placeholder values (empty, "N/A", "null", "?") | High >= 20%, Medium >= 5%, else Low |
| Completeness | Structural nulls (column empty by design, e.g. employer only for salaried customers) | Reported as Info, not as a defect |
| Uniqueness | Fully duplicated rows | Same % scale |
| Validity | Non-numeric entries in numeric columns, unparseable dates, impossible negatives | Negatives = High |
| Accuracy | Outliers using the 1.5 x IQR rule (skipped for 0/1 flags and IDs) | Low / Medium |
| Consistency | Same category written in multiple spellings or cases | Medium |
| Governance | PII patterns (email, phone, PAN, Aadhaar-like) in text fields | High |

**Business-rule controls (SQL, defined in the `RULES` list)**

| Control | Severity |
|---|---|
| Last transaction dated before account opening | High |
| Active account with Rejected / Expired KYC | High |
| NPA flag consistent with 90+ days past due | High |
| Outstanding principal exceeds original loan amount | Medium |
| Loan type recorded but loan amount missing | Medium |
| Non-INR transaction currency in an `*_inr` amount field | Medium |
| Closed account with a login in the last 30 days | Low |

Controls with zero exceptions are listed in the report as "tested, passed", because a passing control is evidence too.

## Run it
```bash
pip install -r requirements.txt
# The dataset is included in data/ (CC0 license)
python dq_checker.py data/banking_synthetic_data.csv --no-llm                # checks only
python dq_checker.py data/banking_synthetic_data.csv --model qwen3.5:4b      # plus plain-English summary (needs Ollama running)
```
Outputs: `findings.csv`, `report.md` (both committed here as sample output), and a SQLite file `dq.db` you can query directly (table `raw_data`). `dq.db` is regenerated on every run, so it is not committed.

Dataset: [Banking Sector Anonymised Dataset (Raw / Uncleaned)](https://www.kaggle.com/datasets/innovatehubofficial/banking-sector-anonymised-dataset-un-cleaned) by Innovate Hub Official on Kaggle, included in `data/` under its CC0 (public domain) license. It is synthetic, with defects injected on purpose, so findings describe this dataset, not real banks.

## Results on the dataset
500 records, 50 fields. **67 findings: 26 High, 14 Medium, 22 Low, plus 5 Info (structural nulls).** 6 of 7 business-rule controls failed.

Most significant findings:
- **237 records (47.4%)** have a last transaction dated before the account was opened, a logical impossibility.
- **32 Active accounts (6.4%)** have Rejected or Expired KYC, a direct compliance exposure.
- **205 records (41.0%)** hold a non-INR transaction currency (GBP, USD, EUR) in amount fields named `*_inr`, so amounts cannot be compared safely.
- **14 loans** show outstanding principal above the original loan amount; **10 records** have a loan type but no amount.
- **Negative values** where they should not exist: 12 in annual income, 9 in account balance, 6 in loan amount, among others.
- **Completeness gaps:** KYC status is missing on 21.8% of records and account status on 21.0%.

Controls and checks that passed: NPA flag matches the 90+ days-past-due rule exactly; no duplicate IDs or rows; no PII patterns found; all dates parse; ages (18-75), credit scores (300-900) and pincodes are within valid ranges.

## Design decisions
- **Structural nulls are separated from real gaps.** Columns such as `employer_name` or `savings_interest_rate_pct` are mostly empty by design. A naive completeness check flags them High; this tool detects when another column explains the emptiness and downgrades them to Info.
- **Human review of the LLM output.** The committed sample summary was written by a 4B-parameter local model and checked against the findings table. It omitted the largest finding (237 records with transactions dated before account opening), made a "nearly half of your dataset" completeness claim the table does not support, and suggested imputing missing fields, which is inappropriate for KYC and compliance data. Output also varies between runs. The summary is therefore treated as a draft for a human reviewer, not a source of truth.

## Limitations
- Severity thresholds are heuristics, not regulatory standards.
- The dataset has no "has loan" flag, so a missing loan field cannot be distinguished from "customer has no loan"; the 28-36% completeness findings on loan columns are therefore ambiguous.
- Business rules are specific to this banking schema; other datasets need their own `RULES`.
- Numeric column detection is automatic and may misclassify some ID-like columns.

## How I would extend this
- Add model-risk controls for AI use: log which model version produced each summary, validate every number the LLM states against `findings.csv`, and require human sign-off before a report is shared.
- Move severity thresholds into a config file that a compliance team can tune per data domain.
- Add data-lineage and ownership fields so each finding is routed to an accountable data owner.
- Schedule the checks and track findings over time, to show whether data quality is improving.

## License
Code: MIT (see LICENSE). Dataset: CC0 (public domain), by Innovate Hub Official.