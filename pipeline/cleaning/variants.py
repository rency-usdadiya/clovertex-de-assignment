import pandas as pd
import json
from datetime import datetime


# -------------------------------
# LOGGING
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
# MAIN CLEAN FUNCTION
# -------------------------------
def clean_variants(df: pd.DataFrame) -> pd.DataFrame:

    df = df.copy()
    rows_in = len(df)
    issues = {}

    # -------------------------------
    # 1. patient_ref → patient_id
    # -------------------------------
    if 'patient_ref' in df.columns:
        df = df.rename(columns={'patient_ref': 'patient_id'})
        issues["patient_ref_renamed"] = True
    else:
        issues["patient_ref_renamed"] = False

    # -------------------------------
    # 2. Gene normalization
    # -------------------------------
    before_unique = df['gene'].nunique()

    df['gene'] = df['gene'].str.strip().str.upper()

    after_unique = df['gene'].nunique()

    issues["gene_unique_before"] = int(before_unique)
    issues["gene_unique_after"] = int(after_unique)

    # -------------------------------
    # 3. Date conversion
    # -------------------------------
    df['sample_date'] = pd.to_datetime(df['sample_date'], errors='coerce')

    invalid_dates = df['sample_date'].isna().sum()
    issues["invalid_sample_dates"] = int(invalid_dates)

    # -------------------------------
    # FINAL
    # -------------------------------
    df = df.reset_index(drop=True)
    rows_out = len(df)

    log_stats(
        dataset_name="variants",
        rows_in=rows_in,
        rows_out=rows_out,
        issues=issues
    )

    return df