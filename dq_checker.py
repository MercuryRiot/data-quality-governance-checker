"""Data Quality & Governance Checker (v2)
Loads a CSV into SQLite, runs SQL-based quality/governance checks, rates each
finding by severity, and (optionally) asks a local Ollama model to summarise
the results in plain English for non-technical readers.

Usage:
    python dq_checker.py data/banking.csv
    python dq_checker.py data/banking.csv --model llama3.2
    python dq_checker.py data/banking.csv --no-llm
"""
import argparse, json, re, sqlite3, urllib.request
import pandas as pd

MISSING = ("", "na", "n/a", "null", "none", "nan", "?", "-")
PII = {
    "email": r"[\w.+-]+@[\w-]+\.[\w.]+",
    "phone (IN)": r"(?<!\d)[6-9]\d{9}(?!\d)",
    "PAN": r"[A-Z]{5}\d{4}[A-Z]",
    "Aadhaar-like": r"(?<!\d)\d{12}(?!\d)",
}
NON_NEGATIVE_HINTS = ("amount", "balance", "age", "income", "salary", "score", "limit", "tenure")
SKIP_OUTLIER_HINTS = ("id", "code")
ORDER = {"High": 0, "Medium": 1, "Low": 2, "Info": 3}

# Business-rule (control) tests. Each is a SQL WHERE clause that selects VIOLATING rows.
# A rule whose columns do not exist in the dataset is skipped automatically.
RULES = [
    ("Last transaction dated before account opening", "High", "Validity",
     "last_transaction_date <> '' AND account_open_date <> '' AND last_transaction_date < account_open_date"),
    ("Active account with Rejected/Expired KYC", "High", "Compliance",
     "account_status = 'Active' AND kyc_status IN ('Rejected', 'Expired')"),
    ("NPA flag inconsistent with 90+ days past due", "High", "Consistency",
     "days_past_due <> '' AND is_npa <> '' AND ((CAST(days_past_due AS REAL) >= 90) <> (CAST(is_npa AS REAL) = 1))"),
    ("Outstanding principal exceeds original loan amount", "Medium", "Accuracy",
     "loan_amount_inr GLOB '*[0-9]*' AND outstanding_principal_inr GLOB '*[0-9]*' "
     "AND CAST(outstanding_principal_inr AS REAL) > CAST(loan_amount_inr AS REAL)"),
    ("Loan type recorded but loan amount missing", "Medium", "Completeness",
     "loan_type <> '' AND TRIM(loan_amount_inr) = ''"),
    ("Non-INR transaction currency in an *_inr amount field", "Medium", "Consistency",
     "transaction_currency NOT IN ('INR', '') AND last_transaction_amount_inr <> ''"),
    ("Closed account with login in the last 30 days", "Low", "Consistency",
     "account_status = 'Closed' AND last_login_days_ago <> '' AND CAST(last_login_days_ago AS REAL) < 30"),
]


def sev(pct):
    return "High" if pct >= 20 else "Medium" if pct >= 5 else "Low"


def q(col):
    return '"' + col.replace('"', '""') + '"'


def is_missing(series):
    return series.isna() | series.str.strip().str.lower().isin(MISSING)


def structural_reason(df, target, cat_cols):
    """If a column's missingness is fully explained by another categorical column
    (populated for some categories, empty for all others), return an explanation."""
    miss = is_missing(df[target])
    for cat in cat_cols:
        rate = miss.groupby(df[cat].where(~is_missing(df[cat]))).mean()
        if rate.max() >= 0.9 and rate.min() <= 0.1 and ((rate <= 0.1) | (rate >= 0.9)).all():
            return cat, list(rate[rate <= 0.1].index)
    return None


def run_rules(con, df):
    findings, passed = [], []
    for name, severity, dimension, where in RULES:
        try:
            k = con.execute(f"SELECT COUNT(*) FROM raw_data WHERE {where}").fetchone()[0]
        except sqlite3.OperationalError:
            continue  # required columns not present in this dataset
        if k:
            findings.append((severity, dimension, "(rule)", f"{name}: {k} rows ({100*k/len(df):.1f}%)"))
        else:
            passed.append(name)
    return findings, passed


def load(csv, db):
    df = pd.read_csv(csv, dtype=str, keep_default_na=False)
    con = sqlite3.connect(db)
    con.create_function("REGEXP", 2, lambda p, v: bool(v is not None and re.search(p, str(v))))
    df.to_sql("raw_data", con, if_exists="replace", index=False)
    return con, df


def run_checks(con, df):
    n, out = len(df), []
    cols = list(df.columns)
    one = lambda sql, *a: con.execute(sql, a).fetchone()[0]
    miss = ",".join(f"'{m}'" for m in MISSING)

    # 1. Missing values (completeness), separating structural nulls from real gaps
    cat_cols = [c for c in cols if 2 <= df.loc[~is_missing(df[c]), c].nunique() <= 10
                and pd.to_numeric(df[c], errors="coerce").notna().mean() < 0.8]
    for c in cols:
        k = one(f"SELECT COUNT(*) FROM raw_data WHERE {q(c)} IS NULL OR LOWER(TRIM({q(c)})) IN ({miss})")
        if not k:
            continue
        why = structural_reason(df, c, cat_cols) if k / n >= 0.05 else None
        if why:
            out.append(("Info", "Completeness", c,
                        f"{k} missing ({100*k/n:.1f}%) but structural: only populated when {why[0]} = {why[1]}"))
        else:
            out.append((sev(100 * k / n), "Completeness", c, f"{k} missing values ({100*k/n:.1f}%)"))

    # 2. Duplicate rows (uniqueness)
    grp = ",".join(q(c) for c in cols)
    d = one(f"SELECT COALESCE(SUM(cnt-1),0) FROM (SELECT COUNT(*) cnt FROM raw_data GROUP BY {grp} HAVING cnt>1)")
    if d:
        out.append((sev(100 * d / n), "Uniqueness", "(all columns)", f"{d} fully duplicated rows"))

    for c in cols:
        has_value = ~is_missing(df[c])
        vals = pd.to_numeric(df[c].where(has_value), errors="coerce")
        present = has_value.sum()
        numeric_share = vals.notna().sum() / present if present else 0

        if numeric_share >= 0.8:  # treat as numeric column
            bad = present - vals.notna().sum()
            if bad:  # 3. Type conformity
                out.append((sev(100 * bad / n), "Validity", c, f"{bad} non-numeric entries in a numeric column"))
            if any(h in c.lower() for h in NON_NEGATIVE_HINTS):  # 4. Impossible values
                neg = one(f"SELECT COUNT(*) FROM raw_data WHERE CAST({q(c)} AS REAL) < 0 AND {q(c)} GLOB '*[0-9]*'")
                if neg:
                    out.append(("High", "Validity", c, f"{neg} negative values where negatives look impossible"))
            if vals.nunique() <= 3 or any(h in c.lower() for h in SKIP_OUTLIER_HINTS):
                continue  # binary flags / identifiers: IQR outliers are meaningless
            q1, q3 = vals.quantile(0.25), vals.quantile(0.75)  # 5. Outliers (IQR rule)
            lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
            o = one(f"SELECT COUNT(*) FROM raw_data WHERE {q(c)} GLOB '*[0-9]*' "
                    f"AND (CAST({q(c)} AS REAL) < ? OR CAST({q(c)} AS REAL) > ?)", lo, hi)
            if o:
                out.append(("Low" if o / n < 0.05 else "Medium", "Accuracy", c, f"{o} outliers outside [{lo:.1f}, {hi:.1f}]"))
        else:
            # 6. Inconsistent categories (same value, different spelling/case/spacing)
            if df[c].nunique() <= 50:
                inc = one(f"SELECT COUNT(*) FROM (SELECT LOWER(TRIM({q(c)})) k FROM raw_data "
                          f"GROUP BY k HAVING COUNT(DISTINCT {q(c)}) > 1)")
                if inc:
                    out.append(("Medium", "Consistency", c, f"{inc} categories appear in multiple spellings/cases"))
            # 7. PII patterns (governance)
            for name, pat in PII.items():
                p = one(f"SELECT COUNT(*) FROM raw_data WHERE {q(c)} REGEXP ?", pat)
                if p:
                    out.append(("High", "Governance/PII", c, f"{p} values match {name} pattern"))

        # 8. Date columns that don't parse
        if "date" in c.lower():
            parsed = pd.to_datetime(df[c].where(has_value), errors="coerce")
            badd = present - parsed.notna().sum()
            if badd:
                out.append((sev(100 * badd / n), "Validity", c, f"{badd} unparseable dates"))

    return out


def llm_summary(findings, model):
    prompt = ("You are a risk consultant. Summarise these data-quality findings for a non-technical "
              "manager in under 150 words: top risks, why they matter, and 3 recommended actions.\n\n"
              + "\n".join(f"[{s}] {cat} | {col}: {msg}" for s, cat, col, msg in findings))
    req = urllib.request.Request("http://localhost:11434/api/generate",
                                 json.dumps({"model": model, "prompt": prompt, "stream": False,
                                             "think": False}).encode(),
                                 {"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=300))["response"].strip()
    except Exception as e:
        return f"(LLM summary skipped: {e})"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("csv")
    ap.add_argument("--db", default="dq.db")
    ap.add_argument("--model", default="llama3.2")
    ap.add_argument("--no-llm", action="store_true")
    a = ap.parse_args()

    con, df = load(a.csv, a.db)
    findings = run_checks(con, df)
    rule_findings, passed = run_rules(con, df)
    findings = sorted(rule_findings + findings, key=lambda r: ORDER[r[0]])
    pd.DataFrame(findings, columns=["severity", "dimension", "column", "finding"]).to_csv("findings.csv", index=False)

    counts = {s: sum(1 for f in findings if f[0] == s) for s in ORDER}
    lines = [f"# Data Quality Report\n\nRows: {len(df)} | Columns: {len(df.columns)} | Findings: {len(findings)} "
             f"(High {counts['High']}, Medium {counts['Medium']}, Low {counts['Low']}, Info/structural {counts['Info']})\n",
             "| Severity | Dimension | Column | Finding |", "|---|---|---|---|"]
    lines += [f"| {s} | {c} | {col} | {m} |" for s, c, col, m in findings]
    if passed:
        lines += ["", "## Controls tested with no exceptions", ""] + [f"- {p}: 0 exceptions" for p in passed]
    if not a.no_llm:
        lines += ["", "## Plain-English Summary", "", llm_summary(findings, a.model)]
    open("report.md", "w", encoding="utf-8").write("\n".join(lines))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
