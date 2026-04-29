import pandas as pd
import json

def load_medications(filepath):
    with open(filepath) as f:
        data = json.load(f)

    df = pd.DataFrame(data)
    print("\n[INGESTION] MEDICATIONS:", df.shape)
    return df