import json

def save_quality_report(report, path="data_quality_report.json"):
    with open(path, "w") as f:
        json.dump(report, f, indent=2)