import pandas as pd

def load_variants(filepath):
    df = pd.read_parquet(filepath)
    print("\n[INGESTION] VARIANTS:", df.shape)
    return df