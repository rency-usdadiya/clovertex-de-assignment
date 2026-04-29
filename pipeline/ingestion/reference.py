import pandas as pd

def load_icd(filepath):
    df = pd.read_csv(filepath)
    print("\n[INGESTION] ICD:", df.shape)
    return df

def load_gene_reference(filepath):
    df = pd.read_json(filepath)
    print("\n[INGESTION] GENE REF:", df.shape)
    return df

def load_lab_ranges(filepath):
    df = pd.read_json(filepath)
    print("\n[INGESTION] LAB RANGES:", df.shape)
    return df