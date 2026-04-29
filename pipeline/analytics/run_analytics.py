import pandas as pd


def run_analytics(final, patients):

    outputs = {}

    # =========================
    # 3a PATIENT SUMMARY
    # =========================
    df = patients.copy()
    df["age"] = (pd.Timestamp.today() - df["date_of_birth"]).dt.days // 365

    patient_summary = pd.DataFrame({
        "total_patients": [df["patient_id"].nunique()],
        "age_mean": [df["age"].mean()],
        "age_median": [df["age"].median()],
    })

    outputs["patient_summary"] = patient_summary

    # =========================
    # 3c DIAGNOSIS FREQUENCY
    # =========================
    dx = final[final["event_type"] == "diagnosis"].copy()

    if "chapter" not in dx.columns:
        dx["chapter"] = dx["diagnosis_code"].str[0]

    dx_freq = (
        dx.groupby("chapter")["patient_id"]
        .nunique()
        .sort_values(ascending=False)
        .head(15)
        .reset_index(name="patient_count")
    )

    outputs["diagnosis_frequency"] = dx_freq

    # =========================
    # 3d VARIANT HOTSPOTS
    # =========================
    variants = final[final["event_type"] == "variant"].copy()

    variants["clinical_significance"] = variants["clinical_significance"].str.lower().str.strip()

    variants = variants[
        variants["clinical_significance"].isin(["pathogenic", "likely pathogenic"])
    ]

    top_genes = variants["gene"].value_counts().head(5).index

    hotspots = variants[variants["gene"].isin(top_genes)]

    variant_hotspots = hotspots.groupby("gene")["allele_frequency"].agg(
        mean="mean",
        q25=lambda x: x.quantile(0.25),
        q75=lambda x: x.quantile(0.75)
    ).reset_index()

    outputs["variant_hotspots"] = variant_hotspots

    # =========================
    # 3e HIGH RISK (STRICT)
    # =========================
    labs = final[final["event_type"] == "lab"].copy()
    labs["test_name"] = labs["test_name"].str.lower().str.strip()

    high_hba1c = labs[
        (labs["test_name"] == "hba1c") &
        (labs["value"] > 7.0)
    ]["patient_id"].unique()

    pathogenic = variants["patient_id"].unique()

    high_risk = set(high_hba1c) & set(pathogenic)

    outputs["high_risk_patients"] = pd.DataFrame({
        "patient_id": list(high_risk)
    })

    # =========================
    # 3f ANOMALIES
    # =========================
    anomalies = []

    patients["age"] = (pd.Timestamp.today() - patients["date_of_birth"]).dt.days // 365

    bad_age = patients[(patients["age"] < 0) | (patients["age"] > 120)]

    for pid in bad_age["patient_id"]:
        anomalies.append({"patient_id": pid, "issue": "invalid_age"})

    extreme = labs[labs["value"] > labs["value"].quantile(0.99)]

    for pid in extreme["patient_id"]:
        anomalies.append({"patient_id": pid, "issue": "extreme_lab_value"})

    outputs["anomaly_flags"] = pd.DataFrame(anomalies)

    return outputs