# Data Quality Report

Rows: 500 | Columns: 50 | Findings: 67 (High 26, Medium 14, Low 22, Info/structural 5)

| Severity | Dimension | Column | Finding |
|---|---|---|---|
| High | Validity | (rule) | Last transaction dated before account opening: 237 rows (47.4%) |
| High | Compliance | (rule) | Active account with Rejected/Expired KYC: 32 rows (6.4%) |
| High | Completeness | account_status | 105 missing values (21.0%) |
| High | Completeness | kyc_status | 109 missing values (21.8%) |
| High | Completeness | nominee_added | 145 missing values (29.0%) |
| High | Completeness | mobile_banking_enabled | 166 missing values (33.2%) |
| High | Completeness | net_banking_enabled | 175 missing values (35.0%) |
| High | Completeness | credit_card_linked | 166 missing values (33.2%) |
| High | Completeness | demat_account | 152 missing values (30.4%) |
| High | Completeness | is_dormant | 100 missing values (20.0%) |
| High | Completeness | churn_flag | 116 missing values (23.2%) |
| High | Completeness | loan_type | 144 missing values (28.8%) |
| High | Completeness | loan_amount_inr | 154 missing values (30.8%) |
| High | Completeness | loan_tenure_months | 182 missing values (36.4%) |
| High | Completeness | outstanding_principal_inr | 168 missing values (33.6%) |
| High | Completeness | emi_amount_inr | 154 missing values (30.8%) |
| High | Completeness | credit_bureau | 125 missing values (25.0%) |
| High | Completeness | risk_rating | 113 missing values (22.6%) |
| High | Validity | annual_income_inr | 12 negative values where negatives look impossible |
| High | Validity | account_balance_inr | 9 negative values where negatives look impossible |
| High | Validity | loan_amount_inr | 6 negative values where negatives look impossible |
| High | Validity | emi_amount_inr | 6 negative values where negatives look impossible |
| High | Validity | penalty_amount_inr | 3 negative values where negatives look impossible |
| High | Validity | overdraft_limit_inr | 2 negative values where negatives look impossible |
| High | Validity | monthly_interest_income_inr | 8 negative values where negatives look impossible |
| High | Validity | last_transaction_amount_inr | 7 negative values where negatives look impossible |
| Medium | Accuracy | (rule) | Outstanding principal exceeds original loan amount: 14 rows (2.8%) |
| Medium | Completeness | (rule) | Loan type recorded but loan amount missing: 10 rows (2.0%) |
| Medium | Consistency | (rule) | Non-INR transaction currency in an *_inr amount field: 205 rows (41.0%) |
| Medium | Completeness | gender | 98 missing values (19.6%) |
| Medium | Completeness | state | 40 missing values (8.0%) |
| Medium | Completeness | customer_segment | 98 missing values (19.6%) |
| Medium | Completeness | employment_status | 96 missing values (19.2%) |
| Medium | Completeness | branch_name | 45 missing values (9.0%) |
| Medium | Completeness | last_login_days_ago | 25 missing values (5.0%) |
| Medium | Completeness | fraud_flag | 70 missing values (14.0%) |
| Medium | Completeness | days_past_due | 48 missing values (9.6%) |
| Medium | Completeness | is_npa | 48 missing values (9.6%) |
| Medium | Completeness | credit_score | 30 missing values (6.0%) |
| Medium | Completeness | num_transactions_last_month | 26 missing values (5.2%) |
| Low | Consistency | (rule) | Closed account with login in the last 30 days: 3 rows (0.6%) |
| Low | Completeness | age | 23 missing values (4.6%) |
| Low | Completeness | pincode | 16 missing values (3.2%) |
| Low | Completeness | annual_income_inr | 17 missing values (3.4%) |
| Low | Completeness | account_balance_inr | 18 missing values (3.6%) |
| Low | Completeness | num_products_held | 9 missing values (1.8%) |
| Low | Completeness | penalty_amount_inr | 8 missing values (1.6%) |
| Low | Completeness | monthly_interest_income_inr | 13 missing values (2.6%) |
| Low | Completeness | monthly_service_charges_inr | 14 missing values (2.8%) |
| Low | Completeness | avg_transaction_value_inr | 16 missing values (3.2%) |
| Low | Completeness | last_transaction_amount_inr | 17 missing values (3.4%) |
| Low | Accuracy | annual_income_inr | 10 outliers outside [-2829669.5, 7902797.0] |
| Low | Accuracy | account_balance_inr | 12 outliers outside [-1150395.8, 3161787.3] |
| Low | Accuracy | loan_amount_inr | 9 outliers outside [-2823689.5, 7890222.8] |
| Low | Accuracy | outstanding_principal_inr | 17 outliers outside [-2168563.9, 4636724.6] |
| Low | Accuracy | emi_amount_inr | 9 outliers outside [-56473.8, 157804.5] |
| Low | Accuracy | penalty_amount_inr | 10 outliers outside [-3722.8, 6204.6] |
| Low | Accuracy | overdraft_limit_inr | 5 outliers outside [-238600.2, 781529.2] |
| Low | Accuracy | monthly_interest_income_inr | 15 outliers outside [-7051.8, 22123.6] |
| Low | Accuracy | monthly_service_charges_inr | 8 outliers outside [-1254.9, 3194.7] |
| Low | Accuracy | avg_transaction_value_inr | 12 outliers outside [-41204.9, 122179.2] |
| Low | Accuracy | last_transaction_amount_inr | 13 outliers outside [-297051.0, 813676.2] |
| Info | Completeness | employer_name | 427 missing (85.4%) but structural: only populated when employment_status = ['Salaried'] |
| Info | Completeness | relationship_manager_id | 320 missing (64.0%) but structural: only populated when customer_segment = ['Corporate', 'HNI'] |
| Info | Completeness | savings_interest_rate_pct | 400 missing (80.0%) but structural: only populated when account_type = ['Savings'] |
| Info | Completeness | fd_interest_rate_pct | 398 missing (79.6%) but structural: only populated when account_type = ['Fixed Deposit'] |
| Info | Completeness | overdraft_limit_inr | 397 missing (79.4%) but structural: only populated when account_type = ['Checking'] |

## Controls tested with no exceptions

- NPA flag inconsistent with 90+ days past due: 0 exceptions

## Plain-English Summary

**Top Risks:**  
Nearly half of your dataset lacks critical completeness, with fields like `mobile_banking_enabled` and `loan_tenure_months` at over 30% missing. High-risk validity errors include negative account balances or incomes, and significant gaps in KYC data that pose regulatory compliance threats.

**Why It Matters:**  
Missing values prevent accurate risk modeling and customer segmentation, while negative financial figures could indicate system errors or data corruption. Unresolved KYC issues expose the bank to fines and legal liability. Inaccurate loan data leads to flawed credit decisions and potential overdrafts.

**Recommended Actions:**  
1. **Prioritize Data Cleaning**: Fix invalid records (e.g., negative balances) immediately; impute missing completeness fields based on customer segments where statistically safe.  
2. **Enforce Pre-Validation Rules**: Implement automated checks during data entry to block impossible values and ensure KYC/Compliance is fully populated before ingestion.  
3. **Audit Loan Discrepancies**: Investigate the 14 cases where outstanding principal exceeds original loan amounts and verify transaction currencies against account fields.