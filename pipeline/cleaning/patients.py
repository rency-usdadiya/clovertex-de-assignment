import pandas as pd
import json
from datetime import datetime

# -------------------------------
# 1. CLEAN ALPHA
# -------------------------------
def clean_alpha(alpha):
    return alpha.copy()


# -------------------------------
# 2. CLEAN BETA (ROBUST FLATTEN)
# -------------------------------
def safe_get(d, key):
    if isinstance(d, dict):
        return d.get(key)
    return None


def clean_beta(beta):

    beta['first_name'] = beta['name'].apply(lambda x: safe_get(x, 'given'))
    beta['last_name'] = beta['name'].apply(lambda x: safe_get(x, 'family'))

    beta['admission_dt'] = beta['encounter'].apply(lambda x: safe_get(x, 'admissionDate'))
    beta['discharge_dt'] = beta['encounter'].apply(lambda x: safe_get(x, 'dischargeDate'))

    beta['contact_phone'] = beta['contact'].apply(lambda x: safe_get(x, 'phone'))
    beta['contact_email'] = beta['contact'].apply(lambda x: safe_get(x, 'email'))

    beta = beta.rename(columns={
        'patientID': 'patient_id',
        'birthDate': 'date_of_birth',
        'gender': 'sex',
        'bloodType': 'blood_group'
    })
    # -------------------------------
    # STANDARDIZE SEX
    # -------------------------------
    beta['sex'] = beta['sex'].str.strip().str.lower()

    beta['sex'] = beta['sex'].map({
    'male': 'M',
    'female': 'F'
    })

    beta = beta.drop(columns=['name', 'encounter', 'contact'])

    return beta


# -------------------------------
# 3. STANDARDIZE SCHEMA
# -------------------------------
def standardize_schema(alpha, beta):

    beta['site'] = 'Beta General Hospital'

    columns = [
        'patient_id', 'first_name', 'last_name', 'date_of_birth',
        'sex', 'blood_group', 'admission_dt', 'discharge_dt',
        'contact_phone', 'contact_email', 'site'
    ]

    alpha = alpha[columns]
    beta = beta[columns]

    return alpha, beta


# -------------------------------
# 4. DATE PARSING (DETERMINISTIC)
# -------------------------------
def parse_alpha_dates(alpha):
    alpha['date_of_birth'] = pd.to_datetime(alpha['date_of_birth'], format='%m/%d/%Y', errors='coerce')
    alpha['admission_dt'] = pd.to_datetime(alpha['admission_dt'], format='%m/%d/%Y', errors='coerce')
    alpha['discharge_dt'] = pd.to_datetime(alpha['discharge_dt'], format='%m/%d/%Y', errors='coerce')
    return alpha


def parse_mixed_date(x):
    if pd.isna(x):
        return pd.NaT

    x = str(x)

    # YYYY-MM-DD
    if "-" in x and len(x.split("-")[0]) == 4:
        return pd.to_datetime(x, format="%Y-%m-%d", errors="coerce")

    # DD-MM-YYYY
    return pd.to_datetime(x, format="%d-%m-%Y", errors="coerce")


def parse_beta_dates(beta):

    beta['date_of_birth'] = beta['date_of_birth'].apply(parse_mixed_date)
    beta['admission_dt'] = beta['admission_dt'].apply(parse_mixed_date)
    beta['discharge_dt'] = beta['discharge_dt'].apply(parse_mixed_date)

    return beta


# -------------------------------
# 5. MERGE + DEDUP
# -------------------------------
def merge_and_deduplicate(alpha, beta):

    merged = pd.concat([alpha, beta], ignore_index=True)

    merged['non_null_count'] = merged.notnull().sum(axis=1)

    merged = merged.sort_values(
        by=['patient_id', 'non_null_count'],
        ascending=[True, False]
    )

    deduped = merged.drop_duplicates(subset=['patient_id'], keep='first')

    deduped = deduped.drop(columns=['non_null_count'])

    return merged, deduped


# -------------------------------
# 6. MAIN PIPELINE
# -------------------------------
def clean_patients(alpha, beta):

    rows_in = len(alpha) + len(beta)

    # Step 1
    alpha_clean = clean_alpha(alpha)
    beta_clean = clean_beta(beta)

    # Step 2
    alpha_std, beta_std = standardize_schema(alpha_clean, beta_clean)

    # Step 3
    alpha_std = parse_alpha_dates(alpha_std)
    beta_std = parse_beta_dates(beta_std)

    # Step 4
    merged, patients = merge_and_deduplicate(alpha_std, beta_std)
    duplicates_removed = len(merged) - len(patients)

    # -------------------------------
    # STANDARDIZE SEX (CORRECT PLACE)
    # -------------------------------
    patients['sex'] = patients['sex'].astype(str).str.strip().str.lower()

    patients['sex'] = patients['sex'].replace({
        'male': 'M',
        'm': 'M',
        'female': 'F',
        'f': 'F'
    })

    patients.loc[~patients['sex'].isin(['M', 'F']), 'sex'] = pd.NA

    # Step 5 (IMPORTANT FIX — NOT OVER-STRICT)
    before_filter = len(patients)

    patients = patients[
        patients['date_of_birth'].notna() &
        patients['admission_dt'].notna()
    ]

    essential_removed = before_filter - len(patients)

    # Step 6 (VALIDATION)
    before_validation = len(patients)

    patients = patients[
        (patients['admission_dt'] >= patients['date_of_birth'])
    ]

    patients = patients[
        (patients['discharge_dt'].isna()) |
        (patients['discharge_dt'] >= patients['admission_dt'])
    ]

    invalid_removed = before_validation - len(patients)

    rows_out = len(patients)

    # -------------------------------
    # STATS (RETURN, NOT PRINT)
    # -------------------------------
    stats = {
        "rows_in": int(rows_in),
        "rows_out": int(rows_out),
        "issues_found": {
            "duplicates_removed": int(duplicates_removed),
            "essential_nulls_removed": int(essential_removed),
            "invalid_timeline_removed": int(invalid_removed)
        }
    }

    return patients, stats