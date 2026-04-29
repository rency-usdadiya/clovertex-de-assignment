import pandas as pd

def load_labs(filepath):
    df = pd.read_parquet(filepath)
    print("\n[INGESTION] LABS:", df.shape)
    return df