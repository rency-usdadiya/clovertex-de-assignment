import pandas as pd


def enrich_diagnoses(
    diagnoses: pd.DataFrame,
    icd_ref: pd.DataFrame
) -> pd.DataFrame:
    """
    Enrich diagnoses with ICD chapter information.

    Handles:
    - ICD codes with/without dots (E119 → E11.9)
    - alphanumeric endings (O9A)
    - same-letter ranges (H00–H59)
    - cross-letter ranges (C00–D49, V00–Y99)

    Adds:
    - icd_chapter
    """

    df = diagnoses.copy()
    icd = icd_ref.copy()

    # -------------------------
    # 1. Normalize ICD codes
    # -------------------------
    def normalize_icd(code):
        code = str(code).strip().upper()

        if pd.isna(code) or code == '':
            return None

        if '.' in code:
            return code

        letter = code[0]
        digits = code[1:]

        if len(digits) > 2:
            return letter + digits[:2] + '.' + digits[2:]
        else:
            return code

    df['diagnosis_code'] = df['diagnosis_code'].apply(normalize_icd)

    # -------------------------
    # 2. Extract ICD components
    # -------------------------
    df['icd_letter'] = df['diagnosis_code'].str[0]

    df['icd_number'] = (
        df['diagnosis_code']
        .str.extract(r'(\d+)')[0]
        .astype(float)
    )

    # -------------------------
    # 3. Parse ICD ranges
    # -------------------------
    icd[['start', 'end']] = icd['code_range'].str.split('-', expand=True)

    icd['start_letter'] = icd['start'].str[0]
    icd['end_letter'] = icd['end'].str[0]

    icd['start_num'] = (
        icd['start']
        .str.extract(r'(\d+)')[0]
        .astype(float)
    )

    icd['end_num'] = (
        icd['end']
        .str.extract(r'(\d+)')[0]
        .astype(float)
    )

    # 🔴 IMPORTANT: sort ranges (prevents wrong early matches)
    icd = icd.sort_values(['start_letter', 'start_num']).reset_index(drop=True)

    # -------------------------
    # 4. Mapping logic (FINAL)
    # -------------------------
    def map_icd(row):
        letter = row['icd_letter']
        num = row['icd_number']

        if pd.isna(letter) or pd.isna(num):
            return None

        for _, r in icd.iterrows():

            # Case 1: same-letter range (H00–H59)
            if r['start_letter'] == r['end_letter']:
                if letter == r['start_letter']:
                    if r['start_num'] <= num <= r['end_num']:
                        return r['chapter_name']

            # Case 2: cross-letter range (C00–D49, V00–Y99)
            else:
                # start letter boundary
                if letter == r['start_letter']:
                    if num >= r['start_num']:
                        return r['chapter_name']

                # end letter boundary
                elif letter == r['end_letter']:
                    if num <= r['end_num']:
                        return r['chapter_name']

                # middle letters (fully covered)
                elif r['start_letter'] < letter < r['end_letter']:
                    return r['chapter_name']

        return None

    # -------------------------
    # 5. Apply mapping
    # -------------------------
    df['icd_chapter'] = df.apply(map_icd, axis=1)

    # -------------------------
    # 6. Cleanup
    # -------------------------
    df = df.drop(columns=['icd_letter', 'icd_number'])

    return df