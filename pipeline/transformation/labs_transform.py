import pandas as pd


def add_range_flags(labs: pd.DataFrame, lab_ranges: pd.DataFrame) -> pd.DataFrame:

    labs = labs.copy()

    # -------------------------
    # 1. JOIN
    # -------------------------
    df = labs.merge(
        lab_ranges,
        on='test_name',
        how='left'
    )

    # -------------------------
    # 2. Reference flag
    # -------------------------
    df['has_reference'] = df['normal_low'].notna()

    # -------------------------
    # 3. Initialize
    # -------------------------
    df['range_flag'] = 'unknown'

    # -------------------------
    # 4. Rules (FIXED → value)
    # -------------------------

    df.loc[
        df['has_reference'] &
        (df['value'] <= df['critical_low']),
        'range_flag'
    ] = 'critical_low'

    df.loc[
        df['has_reference'] &
        (df['value'] > df['critical_low']) &
        (df['value'] < df['normal_low']),
        'range_flag'
    ] = 'low'

    df.loc[
        df['has_reference'] &
        (df['value'] >= df['normal_low']) &
        (df['value'] <= df['normal_high']),
        'range_flag'
    ] = 'normal'

    df.loc[
        df['has_reference'] &
        (df['value'] > df['normal_high']) &
        (df['value'] < df['critical_high']),
        'range_flag'
    ] = 'high'

    df.loc[
        df['has_reference'] &
        (df['value'] >= df['critical_high']),
        'range_flag'
    ] = 'critical_high'

    # -------------------------
    # 5. Derived
    # -------------------------
    df['is_abnormal'] = df['range_flag'] != 'normal'
    df['is_critical'] = df['range_flag'].isin(['critical_low', 'critical_high'])

    # -------------------------
    # 6. Cleanup
    # -------------------------
    df = df.drop(columns=[
        'normal_low',
        'normal_high',
        'critical_low',
        'critical_high',
        'unit'
    ])

    return df