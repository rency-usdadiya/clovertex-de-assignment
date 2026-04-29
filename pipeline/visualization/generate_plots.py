import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


def generate_plots():

    base = "datalake/consumption"
    plot_dir = f"{base}/plots"
    os.makedirs(plot_dir, exist_ok=True)

    # =========================
    # LOAD DATA
    # =========================
    final = pd.read_parquet(f"{base}/final_dataset.parquet")
    patients = pd.read_parquet(f"{base}/patient_master.parquet")
    diagnosis_freq = pd.read_parquet(f"{base}/diagnosis_frequency.parquet")
    variant_hotspots = pd.read_parquet(f"{base}/variant_hotspots.parquet")
    high_risk = pd.read_parquet(f"{base}/high_risk_patients.parquet")

    # =========================
    # 1. PATIENT DEMOGRAPHICS
    # =========================
    patients["age"] = (pd.Timestamp.today() - patients["date_of_birth"]).dt.days // 365

    plt.figure()
    sns.histplot(patients["age"], bins=30)
    plt.title("Age Distribution")
    plt.xlabel("Age")
    plt.ylabel("Count")
    plt.savefig(f"{plot_dir}/age_distribution.png")
    plt.close()

    plt.figure()
    patients["sex"].value_counts().plot(kind="bar")
    plt.title("Gender Distribution")
    plt.xlabel("Gender")
    plt.ylabel("Count")
    plt.savefig(f"{plot_dir}/gender_distribution.png")
    plt.close()

    # =========================
    # 2. DIAGNOSIS FREQUENCY
    # =========================
    plt.figure()
    sns.barplot(
        data=diagnosis_freq,
        y="chapter",
        x="patient_count"
    )
    plt.title("Top 15 ICD Chapters by Patient Count")
    plt.xlabel("Patient Count")
    plt.ylabel("ICD Chapter")
    plt.savefig(f"{plot_dir}/diagnosis_frequency.png")
    plt.close()

    # =========================
    # 3. LAB DISTRIBUTION (2 TESTS)
    # =========================
    labs = final[final["event_type"] == "lab"].copy()

    for test in ["hba1c", "creatinine"]:
        subset = labs[labs["test_name"] == test]

        if len(subset) > 0:
            plt.figure()
            sns.histplot(subset["value"], bins=30)

            plt.title(f"{test.upper()} Distribution")
            plt.xlabel("Value")
            plt.ylabel("Count")

            plt.savefig(f"{plot_dir}/{test}_distribution.png")
            plt.close()

    # =========================
    # 4. GENOMICS SCATTER
    # =========================
    variants = final[final["event_type"] == "variant"].copy()

    plt.figure()
    sns.scatterplot(
        data=variants,
        x="allele_frequency",
        y="read_depth",
        hue="clinical_significance"
    )
    plt.title("Allele Frequency vs Read Depth")
    plt.xlabel("Allele Frequency")
    plt.ylabel("Read Depth")

    plt.savefig(f"{plot_dir}/genomics_scatter.png")
    plt.close()

    # =========================
    # 5. HIGH RISK SUMMARY
    # =========================
    plt.figure()
    counts = [len(high_risk), patients["patient_id"].nunique() - len(high_risk)]

    plt.bar(["High Risk", "Others"], counts)
    plt.title("High Risk Patient Summary")
    plt.ylabel("Count")

    plt.savefig(f"{plot_dir}/high_risk_summary.png")
    plt.close()

    # =========================
    # 6. DATA QUALITY OVERVIEW
    # =========================
    try:
        quality = pd.read_json("data_quality_report.json")

        plt.figure()
        quality["rows_in"].plot(kind="bar", label="rows_in")
        quality["rows_out"].plot(kind="bar", label="rows_out")

        plt.legend()
        plt.title("Data Quality Overview")

        plt.savefig(f"{plot_dir}/data_quality.png")
        plt.close()
    except:
        pass