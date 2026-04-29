import json
from datetime import datetime

def log_stats(dataset, rows_in, rows_out, issues):
    log = {
        "dataset": dataset,
        "rows_in": int(rows_in),
        "rows_out": int(rows_out),
        "issues_found": issues,
        "processing_timestamp": datetime.utcnow().isoformat()
    }

    print(json.dumps(log, indent=2))
    return log   # ⚠️ IMPORTANT (needed for report)