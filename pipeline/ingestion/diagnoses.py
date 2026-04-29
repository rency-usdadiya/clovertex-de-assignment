import pandas as pd

def load_diagnoses(filepath):
    df = pd.read_csv(filepath)
    print("\n[INGESTION] DIAGNOSES:", df.shape)
    return df