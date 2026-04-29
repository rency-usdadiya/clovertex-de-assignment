import pandas as pd


def clean_labs(labs: pd.DataFrame):

    labs = labs.copy()
    rows_in = len(labs)
    issues = {}

    # -------------------------------
    # 1. Fix duplicate lab_result_id
    # -------------------------------
    dup_mask = labs['lab_result_id'].duplicated(keep=False)
    dup_count = int(dup_mask.sum())

    if dup_count > 0:
        dup_df = labs[dup_mask].copy()

        labs.loc[dup_df.index, 'lab_result_id'] = (
            dup_df
            .groupby('lab_result_id')
            .cumcount()
            .astype(str)
            .radd(dup_df['lab_result_id'] + "_")
        )

    issues["duplicate_ids_fixed"] = dup_count

    # -------------------------------
    # 2. Rename patient_ref FIRST
    # -------------------------------
    if 'patient_ref' in labs.columns:
        labs = labs.rename(columns={'patient_ref': 'patient_id'})

    # -------------------------------
    # 3. Remove negative values
    # -------------------------------
    before = len(labs)
    labs = labs[labs['test_value'] >= 0]
    issues["negative_values_removed"] = int(before - len(labs))

    # -------------------------------
    # 4. Remove placeholder (99999)
    # -------------------------------
    before = len(labs)
    labs = labs[labs['test_value'] != 99999]
    issues["placeholder_removed"] = int(before - len(labs))

    # -------------------------------
    # 5. Drop missing critical fields
    # -------------------------------
    before = len(labs)
    labs = labs.dropna(subset=[
        'test_value',
        'collection_date',
        'patient_id'
    ])
    issues["critical_nulls_removed"] = int(before - len(labs))

    # -------------------------------
    # 6. Date parsing
    # -------------------------------
    labs['collection_date'] = pd.to_datetime(
        labs['collection_date'],
        errors='coerce'
    )

    before = len(labs)
    labs = labs.dropna(subset=['collection_date'])
    issues["invalid_dates_removed"] = int(before - len(labs))

    # -------------------------------
    # 7. Standardization
    # -------------------------------
    labs['test_name'] = labs['test_name'].str.strip().str.lower()
    labs['ordering_physician'] = labs['ordering_physician'].astype(str).str.strip()
    labs['site_name'] = labs['site_name'].astype(str).str.strip()

    # -------------------------------
    # 8. FINAL SCHEMA FIX
    # -------------------------------
    labs = labs.rename(columns={
        'test_value': 'value'
    })

    # -------------------------------
    # FINAL
    # -------------------------------
    labs = labs.reset_index(drop=True)
    rows_out = len(labs)

    stats = {
        "rows_in": int(rows_in),
        "rows_out": int(rows_out),
        "issues_found": issues
    }

    return labs, stats