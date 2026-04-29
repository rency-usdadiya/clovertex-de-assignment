import pandas as pd
import json
from datetime import datetime


# -------------------------------
# LOGGING (same as others)
# -------------------------------
def log_stats(dataset_name, rows_in, rows_out, issues):
    log = {
        "dataset": dataset_name,
        "rows_in": int(rows_in),
        "rows_out": int(rows_out),
        "issues_found": issues,
        "processing_timestamp": datetime.utcnow().isoformat()
    }
    print(json.dumps(log, indent=2))


# -------------------------------
# DATE PARSER (DETERMINISTIC)
# -------------------------------
def parse_med_date(df, col):

    raw_col = f"{col}_raw"
    parsed_col = f"{col}_parsed"

    df[raw_col] = df[col]
    df[parsed_col] = pd.NaT

    # Rule 1 — ISO
    mask = df[raw_col].str.match(r'^\d{4}-\d{2}-\d{2}$', na=False)
    df.loc[mask, parsed_col] = pd.to_datetime(
        df.loc[mask, raw_col], format='%Y-%m-%d'
    )

    # Rule 2 — ISO timestamp
    mask = df[raw_col].str.match(r'^\d{4}-\d{2}-\d{2}T', na=False)
    df.loc[mask, parsed_col] = pd.to_datetime(
        df.loc[mask, raw_col], format='%Y-%m-%dT%H:%M:%S'
    )

    # Rule 3 — YYYY/MM/DD
    mask = df[raw_col].str.match(r'^\d{4}/\d{2}/\d{2}$', na=False)
    df.loc[mask, parsed_col] = pd.to_datetime(
        df.loc[mask, raw_col], format='%Y/%m/%d'
    )

    # Rule 4 — MM/DD/YYYY vs DD/MM/YYYY
    mask = df[raw_col].str.match(r'^\d{1,2}/\d{1,2}/\d{4}$', na=False)

    mmdd = pd.to_datetime(
        df.loc[mask, raw_col],
        format='%m/%d/%Y',
        errors='coerce'
    )

    ddmm = pd.to_datetime(
        df.loc[mask, raw_col],
        format='%d/%m/%Y',
        errors='coerce'
    )

    df.loc[mask, parsed_col] = mmdd.fillna(ddmm)

    # Rule 5 — DD-MM-YYYY
    mask = df[raw_col].str.match(r'^\d{2}-\d{2}-\d{4}$', na=False)
    df.loc[mask, parsed_col] = pd.to_datetime(
        df.loc[mask, raw_col], format='%d-%m-%Y'
    )

    # Rule 6 — DD Mon YYYY
    mask = df[raw_col].str.match(r'^\d{2} [A-Za-z]{3} \d{4}$', na=False)
    df.loc[mask, parsed_col] = pd.to_datetime(
        df.loc[mask, raw_col], format='%d %b %Y'
    )

    # Rule 7 — Month DD, YYYY
    mask = df[raw_col].str.match(r'^[A-Za-z]+ \d{1,2}, \d{4}$', na=False)
    df.loc[mask, parsed_col] = pd.to_datetime(
        df.loc[mask, raw_col], format='%B %d, %Y'
    )

    # Final fallback
    mask = df[parsed_col].isna()
    df.loc[mask, parsed_col] = pd.to_datetime(
        df.loc[mask, raw_col], errors='coerce'
    )

    return df


# -------------------------------
# MAIN CLEAN FUNCTION
# -------------------------------
def clean_medications(df: pd.DataFrame) -> pd.DataFrame:

    df = df.copy()
    rows_in = len(df)
    issues = {}
    # -------------------------------
    # 0. Rename patient_ref
    # -------------------------------
    if 'patient_ref' in df.columns:
        df = df.rename(columns={'patient_ref': 'patient_id'})

    # -------------------------------
    # 1. Frequency normalization
    # -------------------------------
    df['frequency'] = df['frequency'].str.strip().str.lower()

    freq_map = {
    'once daily': 'daily',
    'qd': 'daily',
    'twice daily': 'twice_daily',
    'bid': 'twice_daily',
    'three times daily': 'three_times_daily',
    'tid': 'three_times_daily',
    'prn': 'as_needed',
    'as needed': 'as_needed'}

    df['frequency'] = df['frequency'].replace(freq_map)

    freq_nulls = int(df['frequency'].isna().sum())
    issues["frequency_nulls_after_mapping"] = freq_nulls

    # -------------------------------
    # 2. Dosage normalization
    # -------------------------------
    df['dosage'] = (
        df['dosage']
        .str.lower()
        .str.replace(' ', '', regex=False)
    )

    # -------------------------------
    # 3. Medication name standardization
    # -------------------------------
    df['medication_name'] = df['medication_name'].str.strip().str.title()

    # -------------------------------
    # 4. Date parsing
    # -------------------------------
    df = parse_med_date(df, 'start_date')
    df = parse_med_date(df, 'end_date')

    start_invalid = int(df['start_date_parsed'].isna().sum())
    end_invalid = int(df['end_date_parsed'].isna().sum())

    issues["invalid_start_dates"] = start_invalid
    issues["invalid_end_dates"] = end_invalid

    # -------------------------------
    # 5. Finalize dates
    # -------------------------------
    df['start_date'] = df['start_date_parsed']
    df['end_date'] = df['end_date_parsed']

    df = df.drop(columns=[
        'start_date_raw', 'start_date_parsed',
        'end_date_raw', 'end_date_parsed'
    ])

    # -------------------------------
    # 6. Derived feature (optional but strong)
    # -------------------------------
    df['is_active'] = df['end_date'].isna()

    # -------------------------------
    # FINAL
    # -------------------------------
    df = df.reset_index(drop=True)
    rows_out = len(df)

    # -------------------------------
    # LOG
    # -------------------------------
    log_stats(
        dataset_name="medications",
        rows_in=rows_in,
        rows_out=rows_out,
        issues=issues
    )

    return df