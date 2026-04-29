import json
import hashlib
import pandas as pd
from datetime import datetime

def generate_manifest(file_path):

    df = pd.read_parquet(file_path)

    checksum = hashlib.sha256(open(file_path, "rb").read()).hexdigest()

    manifest = {
        "file": file_path,
        "rows": len(df),
        "columns": list(df.columns),
        "timestamp": datetime.utcnow().isoformat(),
        "checksum": checksum
    }

    with open(file_path.replace(".parquet", "_manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)