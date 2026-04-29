import pandas as pd

def load_notes(filepath):
    df = pd.read_csv(filepath)
    print("\n[INGESTION] NOTES:", df.shape)
    return df