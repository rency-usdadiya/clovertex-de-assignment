import pandas as pd


# -----------------------------------------
# ICD (NO CLEANING)
# -----------------------------------------
def clean_icd(df):
    """
    ICD reference — pass through
    """
    return df.copy()


# -----------------------------------------
# GENE REFERENCE (TRANSFORM ONLY)
# -----------------------------------------
def clean_gene_reference(df):
    """
    Convert wide gene JSON → long format
    """

    df = df.copy()

    # wide → long
    df = df.T.reset_index().rename(columns={'index': 'gene'})

    return df


# -----------------------------------------
# LAB RANGES (STRUCTURE FIX)
# -----------------------------------------
import pandas as pd


def clean_lab_ranges(df: pd.DataFrame) -> pd.DataFrame:
    """
    Reshape lab_ranges into joinable format
    """

    df = df.copy()

    # -------------------------
    # Step 1: move index → column
    # -------------------------
    df = df.reset_index().rename(columns={'index': 'metric'})

    # -------------------------
    # Step 2: wide → long
    # -------------------------
    df = df.melt(
        id_vars='metric',
        var_name='test_name',
        value_name='value'
    )

    # -------------------------
    # Step 3: long → structured
    # -------------------------
    df = df.pivot(
        index='test_name',
        columns='metric',
        values='value'
    ).reset_index()
    df.columns.name = None

    # -------------------------
    # Step 4: normalize test_name
    # -------------------------
    df['test_name'] = df['test_name'].str.strip().str.lower()

    # -------------------------
    # Step 5: ensure numeric columns
    # -------------------------
    numeric_cols = ['normal_low', 'normal_high', 'critical_low', 'critical_high']

    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')

    # -------------------------
    # Step 6: ensure unit is string
    # -------------------------
    if 'unit' in df.columns:
        df['unit'] = df['unit'].astype(str)

    # -------------------------
    # Step 7: reorder columns (clean schema)
    # -------------------------
    desired_order = [
        'test_name', 'unit',
        'normal_low', 'normal_high',
        'critical_low', 'critical_high'
    ]

    df = df[[col for col in desired_order if col in df.columns]]

    return df
# -----------------------------------------
# WRAPPER FUNCTION (FOR PIPELINE USE)
# -----------------------------------------
def clean_reference(icd, gene_ref, lab_ranges):
    icd = clean_icd(icd)
    gene_ref = clean_gene_reference(gene_ref)
    lab_ranges = clean_lab_ranges(lab_ranges)
    return icd, gene_ref, lab_ranges