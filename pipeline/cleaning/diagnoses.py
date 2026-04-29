import pandas as pd
from datetime import datetime
import json

# -------------------------------
# ICD FIX FUNCTION
# -------------------------------
def fix_icd(code):
    if pd.isna(code):
        return code

    code = str(code).strip().upper()

    # insert dot if missing (e.g., E119 → E11.9)
    if '.' not in code and len(code) > 3:
        return code[:3] + '.' + code[3:]

    return code


# -------------------------------
# MAIN CLEAN FUNCTION
# -------------------------------
def clean_diagnoses(df: pd.DataFrame) -> pd.DataFrame:

    df = df.copy()
    rows_in = len(df)
    issues = {}

    # -------------------------------
    # RULE 1 — Drop useless column
    # -------------------------------
    if 'notes' in df.columns:
        df = df.drop(columns=['notes'])

    # -------------------------------
    # RULE 2 — Normalize ICD
    # -------------------------------
    df['icd10_code'] = df['icd10_code'].astype(str).str.strip().str.upper()
    df['icd10_code'] = df['icd10_code'].apply(fix_icd)

    # -------------------------------
    # DATE PARSING (DETERMINISTIC)
    # -------------------------------
    df['diagnosis_date_raw'] = df['diagnosis_date']
    df['diagnosis_date_parsed'] = pd.NaT

    # Rule 1 — ISO
    mask = df['diagnosis_date_raw'].str.match(r'^\d{4}-\d{2}-\d{2}$', na=False)
    df.loc[mask, 'diagnosis_date_parsed'] = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'], format='%Y-%m-%d'
    )

    # Rule 2 — ISO timestamp
    mask = df['diagnosis_date_raw'].str.match(r'^\d{4}-\d{2}-\d{2}T', na=False)
    df.loc[mask, 'diagnosis_date_parsed'] = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'], format='%Y-%m-%dT%H:%M:%S'
    )

    # Rule 3 — ISO slash
    mask = df['diagnosis_date_raw'].str.match(r'^\d{4}/\d{2}/\d{2}$', na=False)
    df.loc[mask, 'diagnosis_date_parsed'] = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'], format='%Y/%m/%d'
    )

    # Rule 4 — Slash dual
    mask = df['diagnosis_date_raw'].str.match(r'^\d{1,2}/\d{1,2}/\d{4}$', na=False)

    mmdd = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'],
        format='%m/%d/%Y',
        errors='coerce'
    )

    ddmm = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'],
        format='%d/%m/%Y',
        errors='coerce'
    )

    df.loc[mask, 'diagnosis_date_parsed'] = mmdd.fillna(ddmm)

    # Rule 5 — Dash
    mask = df['diagnosis_date_raw'].str.match(r'^\d{2}-\d{2}-\d{4}$', na=False)
    df.loc[mask, 'diagnosis_date_parsed'] = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'], format='%d-%m-%Y'
    )

    # Rule 6 — Short month
    mask = df['diagnosis_date_raw'].str.match(r'^\d{2} [A-Za-z]{3} \d{4}$', na=False)
    df.loc[mask, 'diagnosis_date_parsed'] = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'], format='%d %b %Y'
    )

    # Rule 7 — Full month
    mask = df['diagnosis_date_raw'].str.match(r'^[A-Za-z]+ \d{2}, \d{4}$', na=False)
    df.loc[mask, 'diagnosis_date_parsed'] = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'], format='%B %d, %Y'
    )

    # Final fallback
    mask = df['diagnosis_date_parsed'].isna()
    df.loc[mask, 'diagnosis_date_parsed'] = pd.to_datetime(
        df.loc[mask, 'diagnosis_date_raw'], errors='coerce'
    )

    # -------------------------------
    # VALIDATION
    # -------------------------------
    invalid_dates = int(df['diagnosis_date_parsed'].isna().sum())
    issues["invalid_dates_remaining"] = invalid_dates

    # -------------------------------
    # FINALIZE
    # -------------------------------
    df['diagnosis_date'] = df['diagnosis_date_parsed']
    df = df.drop(columns=['diagnosis_date_parsed',
    'diagnosis_date_raw'])
    df = df.rename(columns={'icd10_code': 'diagnosis_code'})

    df = df.reset_index(drop=True)
    rows_out = len(df)

    # -------------------------------
    # STATS (RETURN)
    # -------------------------------
    stats = {
        "rows_in": int(rows_in),
        "rows_out": int(rows_out),
        "issues_found": issues
    }

    return df, stats