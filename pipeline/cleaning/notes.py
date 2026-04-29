import pandas as pd


def clean_notes(df):
    """
    Clean notes dataset + return audit report
    """

    report = {
        "dataset": "notes",
        "rows_in": len(df),
        "rows_out": None,
        "issues_found": {},
        "actions_taken": {}
    }

    df = df.copy()

    # -------------------------
    # 1. patient_id
    # -------------------------
    null_patient = df['patient_id'].isna().sum()
    report["issues_found"]["null_patient_id"] = int(null_patient)

    df['patient_id'] = df['patient_id'].astype(str).str.strip()

    # -------------------------
    # 2. category normalization
    # -------------------------
    before_unique = df['note_category'].nunique()

    df['note_category'] = df['note_category'].str.strip().str.lower()
    df['expected_category'] = df['expected_category'].str.strip().str.lower()

    after_unique = df['note_category'].nunique()

    report["issues_found"]["note_category_unique_before"] = int(before_unique)
    report["issues_found"]["note_category_unique_after"] = int(after_unique)

    # final category
    df['final_category'] = df['expected_category']

    # -------------------------
    # 3. date parsing
    # -------------------------
    df, date_report = _parse_note_date(df)

    report["issues_found"].update(date_report["issues_found"])
    report["actions_taken"].update(date_report["actions_taken"])

    # -------------------------
    # 4. word_count numeric
    # -------------------------
    invalid_wc = pd.to_numeric(df['word_count'], errors='coerce').isna().sum()

    report["issues_found"]["invalid_word_count"] = int(invalid_wc)

    df['word_count'] = pd.to_numeric(df['word_count'], errors='coerce')

    # -------------------------
    # FINAL
    # -------------------------
    report["rows_out"] = len(df)

    print(report)
    return df


# -----------------------------------------
# DATE PARSER + REPORT
# -----------------------------------------
def _parse_note_date(df, raw_col='note_date', parsed_col='_parsed_date'):

    df = df.copy()
    df[parsed_col] = pd.NaT

    issues = {}
    actions = {}

    total = len(df)

    # Rule tracking
    rule_counts = {}

    # -------------------------------
    # Rule 1 — ISO
    # -------------------------------
    mask = df[raw_col].str.match(r'^\d{4}-\d{2}-\d{2}$', na=False)
    rule_counts["iso_format"] = int(mask.sum())
    df.loc[mask, parsed_col] = pd.to_datetime(df.loc[mask, raw_col], format='%Y-%m-%d')

    # -------------------------------
    # Rule 2 — ISO timestamp
    # -------------------------------
    mask = df[raw_col].str.match(r'^\d{4}-\d{2}-\d{2}T', na=False)
    rule_counts["iso_timestamp"] = int(mask.sum())
    df.loc[mask, parsed_col] = pd.to_datetime(df.loc[mask, raw_col], format='%Y-%m-%dT%H:%M:%S')

    # -------------------------------
    # Rule 3 — YYYY/MM/DD
    # -------------------------------
    mask = df[raw_col].str.match(r'^\d{4}/\d{2}/\d{2}$', na=False)
    rule_counts["slash_format"] = int(mask.sum())
    df.loc[mask, parsed_col] = pd.to_datetime(df.loc[mask, raw_col], format='%Y/%m/%d')

    # -------------------------------
    # Rule 4 — ambiguous
    # -------------------------------
    mask = df[raw_col].str.match(r'^\d{1,2}/\d{1,2}/\d{4}$', na=False)

    mmdd = pd.to_datetime(df.loc[mask, raw_col], format='%m/%d/%Y', errors='coerce')
    ddmm = pd.to_datetime(df.loc[mask, raw_col], format='%d/%m/%Y', errors='coerce')

    parsed = mmdd.fillna(ddmm)
    df.loc[mask, parsed_col] = parsed

    rule_counts["ambiguous_slash"] = int(mask.sum())

    # -------------------------------
    # Rule 5 — DD-MM-YYYY
    # -------------------------------
    mask = df[raw_col].str.match(r'^\d{2}-\d{2}-\d{4}$', na=False)
    rule_counts["dash_format"] = int(mask.sum())
    df.loc[mask, parsed_col] = pd.to_datetime(df.loc[mask, raw_col], format='%d-%m-%Y')

    # -------------------------------
    # Rule 6 — DD Mon YYYY
    # -------------------------------
    mask = df[raw_col].str.match(r'^\d{1,2} [A-Za-z]{3} \d{4}$', na=False)
    rule_counts["text_short_month"] = int(mask.sum())
    df.loc[mask, parsed_col] = pd.to_datetime(df.loc[mask, raw_col], format='%d %b %Y')

    # -------------------------------
    # Rule 7 — Month DD, YYYY
    # -------------------------------
    mask = df[raw_col].str.match(r'^[A-Za-z]+ \d{1,2}, \d{4}$', na=False)
    rule_counts["text_full_month"] = int(mask.sum())
    df.loc[mask, parsed_col] = pd.to_datetime(df.loc[mask, raw_col], format='%B %d, %Y')

    # -------------------------------
    # FINAL CHECK
    # -------------------------------
    failed = df[parsed_col].isna().sum()

    issues["invalid_dates_after_parsing"] = int(failed)
    issues["total_rows"] = int(total)

    actions["rule_application_counts"] = rule_counts

    # finalize
    df['note_date'] = df[parsed_col]
    df = df.drop(columns=[parsed_col])

    return df, {
        "issues_found": issues,
        "actions_taken": actions
    }