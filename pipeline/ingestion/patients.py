import pandas as pd
import json


def inspect(name, df):
    print(f"\n[INGESTION] {name}")
    print("Shape:", df.shape)
    print("Columns:", df.columns.tolist())
    return df


def load_alpha(filepath):
    df = pd.read_csv(filepath)
    return inspect("ALPHA PATIENTS", df)


def load_beta(filepath):
    with open(filepath) as f:
        data = json.load(f)

    df = pd.DataFrame(data)
    return inspect("BETA PATIENTS", df)


def load_patients(alpha_path, beta_path):
    alpha = load_alpha(alpha_path)
    beta = load_beta(beta_path)
    return alpha, beta