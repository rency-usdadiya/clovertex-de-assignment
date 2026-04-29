import pandas as pd


def enrich_variants(
    variants: pd.DataFrame,
    gene_ref: pd.DataFrame
) -> pd.DataFrame:

    df = variants.copy()

    # -------------------------
    # 0. Normalize keys (VERY IMPORTANT)
    # -------------------------
    df['gene'] = df['gene'].str.upper().str.strip()
    gene_ref['gene'] = gene_ref['gene'].str.upper().str.strip()

    # -------------------------
    # 1. Rename BEFORE merge to avoid collision
    # -------------------------
    gene_ref = gene_ref.rename(columns={
        'chromosome': 'chromosome_gene'
    })

    df = df.rename(columns={
        'chromosome': 'chromosome_variant'
    })

    # -------------------------
    # 2. JOIN (clean — no suffixes)
    # -------------------------
    df = df.merge(
        gene_ref,
        on='gene',
        how='left'
    )

    # -------------------------
    # 3. Derived features
    # -------------------------
    df['chromosome_match'] = (
        df['chromosome_variant'] == df['chromosome_gene']
    )

    df['is_known_gene'] = df['full_name'].notna()

    # -------------------------
    # 4. Clean schema
    # -------------------------
    columns_order = [
        'variant_id',
        'patient_id',
        'gene',
        'full_name',
        'associated_cancers',
        'chromosome_variant',
        'chromosome_gene',
        'chromosome_match',
        'position',
        'ref_allele',
        'alt_allele',
        'variant_type',
        'allele_frequency',
        'read_depth',
        'clinical_significance',
        'sample_date'
    ]

    df = df[[col for col in columns_order if col in df.columns]]

    return df