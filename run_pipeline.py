import os
import shutil

# =========================
# IMPORTS (ALL AT TOP - FIXES RUFF)
# =========================
from pipeline.ingestion.main import load_all_data

from pipeline.cleaning.patients import clean_patients
from pipeline.cleaning.labs import clean_labs
from pipeline.cleaning.diagnoses import clean_diagnoses
from pipeline.cleaning.medications import clean_medications
from pipeline.cleaning.variants import clean_variants
from pipeline.cleaning.reference import clean_reference

from pipeline.transformation.diagnoses_transform import enrich_diagnoses
from pipeline.transformation.labs_transform import add_range_flags
from pipeline.transformation.variants_transform import enrich_variants

from pipeline.integration.patient_master import build_patient_master
from pipeline.integration.combined_events import build_event_dataset

from pipeline.utils.logger import log_stats
from pipeline.utils.quality import save_quality_report
from pipeline.utils.manifest import generate_manifest

from pipeline.analytics.run_analytics import run_analytics
from pipeline.visualization.generate_plots import generate_plots


# =========================
# PATHS (RELATIVE ONLY)
# =========================
BASE = "data"
REF = os.path.join(BASE, "reference")

paths = {
    "alpha": os.path.join(BASE, "site_alpha_patients.csv"),
    "beta": os.path.join(BASE, "site_beta_patients.json"),
    "labs": os.path.join(BASE, "site_gamma_lab_results.parquet"),
    "diagnoses": os.path.join(BASE, "diagnoses_icd10.csv"),
    "medications": os.path.join(BASE, "medications_log.json"),
    "variants": os.path.join(BASE, "genomics_variants.parquet"),
    "icd": os.path.join(REF, "icd10_chapters.csv"),
    "gene_ref": os.path.join(REF, "gene_reference.json"),
    "lab_ranges": os.path.join(REF, "lab_test_ranges.json"),
    "notes": os.path.join(BASE, "clinical_notes_metadata.csv"),
}


# =========================
# PIPELINE
# =========================
def run():

    quality_report = {}

    # =========================
    # DATA LAKE SETUP
    # =========================
    print("\n========== DATA LAKE SETUP ==========")
    for layer in ["raw", "refined", "consumption"]:
        os.makedirs(f"datalake/{layer}", exist_ok=True)

    # =========================
    # INGESTION
    # =========================
    print("\n========== INGESTION ==========")
    data = load_all_data(paths)

    # =========================
    # SAVE RAW DATA
    # =========================
    print("\n========== SAVING RAW DATA ==========")
    for path in paths.values():
        if os.path.exists(path):
            shutil.copy(path, f"datalake/raw/{os.path.basename(path)}")

    # SAFE unpack
    alpha = data.get("patients_alpha") or data.get("alpha")
    beta = data.get("patients_beta") or data.get("beta")

    labs = data["labs"]
    dx = data["diagnoses"]
    meds = data["medications"]
    variants = data["variants"]

    icd = data["icd"]
    gene_ref = data["gene_ref"]
    lab_ranges = data["lab_ranges"]

    # =========================
    # CLEANING
    # =========================
    print("\n========== CLEANING ==========")

    patients, stats = clean_patients(alpha, beta)
    quality_report["patients"] = log_stats(
        "patients", stats["rows_in"], stats["rows_out"], stats["issues_found"]
    )

    labs_in = len(labs)
    labs, stats = clean_labs(labs)
    quality_report["labs"] = log_stats(
        "labs", labs_in, stats["rows_out"], stats["issues_found"]
    )

    dx_in = len(dx)
    dx, stats = clean_diagnoses(dx)
    quality_report["diagnoses"] = log_stats(
        "diagnoses", dx_in, stats["rows_out"], stats["issues_found"]
    )

    meds = clean_medications(meds)
    variants = clean_variants(variants)

    icd, gene_ref, lab_ranges = clean_reference(icd, gene_ref, lab_ranges)

    # =========================
    # SAVE REFINED DATA
    # =========================
    print("\n========== SAVING REFINED DATA ==========")

    patients.to_parquet("datalake/refined/patients.parquet", index=False)
    labs.to_parquet("datalake/refined/labs.parquet", index=False)
    dx.to_parquet("datalake/refined/diagnoses.parquet", index=False)
    meds.to_parquet("datalake/refined/medications.parquet", index=False)
    variants.to_parquet("datalake/refined/variants.parquet", index=False)

    # =========================
    # PARTITION LABS
    # =========================
    print("\n========== PARTITIONING LABS ==========")

    labs["year"] = labs["collection_date"].dt.year

    labs.to_parquet(
        "datalake/refined/labs_partitioned",
        partition_cols=["year"],
        index=False,
    )

    # =========================
    # TRANSFORMATION
    # =========================
    print("\n========== TRANSFORMATION ==========")

    dx = enrich_diagnoses(dx, icd)
    labs = add_range_flags(labs, lab_ranges)
    variants = enrich_variants(variants, gene_ref)

    # =========================
    # INTEGRATION
    # =========================
    print("\n========== INTEGRATION ==========")

    patient_master = build_patient_master(patients, labs, dx, meds, variants)
    combined = build_event_dataset(patient_master, labs, dx, meds, variants)

    # =========================
    # FINAL FIX
    # =========================
    combined = combined[
        ~combined[
            ["lab_result_id", "diagnosis_id", "medication_id", "variant_id"]
        ]
        .isna()
        .all(axis=1)
    ]

    # =========================
    # ANALYTICS
    # =========================
    print("\n========== ANALYTICS ==========")
    analytics_outputs = run_analytics(combined, patient_master)

    # =========================
    # SAVE CONSUMPTION DATA
    # =========================
    print("\n========== SAVING CONSUMPTION DATA ==========")

    combined.to_parquet("datalake/consumption/final_dataset.parquet", index=False)
    patient_master.to_parquet("datalake/consumption/patient_master.parquet", index=False)

    for name, df in analytics_outputs.items():
        df.to_parquet(f"datalake/consumption/{name}.parquet", index=False)

    # =========================
    # VISUALIZATION
    # =========================
    print("\n========== GENERATING PLOTS ==========")
    generate_plots()

    # =========================
    # QUALITY REPORT
    # =========================
    print("\n========== QUALITY REPORT ==========")
    save_quality_report(quality_report)

    # =========================
    # MANIFESTS
    # =========================
    print("\n========== GENERATING MANIFESTS ==========")

    generate_manifest("datalake/refined/labs.parquet")
    generate_manifest("datalake/refined/patients.parquet")
    generate_manifest("datalake/consumption/final_dataset.parquet")

    print("\n PIPELINE COMPLETED SUCCESSFULLY")


# =========================
# ENTRY
# =========================
if __name__ == "__main__":
    run()