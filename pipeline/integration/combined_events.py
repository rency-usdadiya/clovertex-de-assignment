import pandas as pd
import numpy as np

def build_event_dataset(patient_master, labs, dx, meds, variants):

    # -------------------------
    # STANDARDIZE EVENT DATE
    # -------------------------
    labs_df = labs.copy()
    labs_df['event_type'] = 'lab'
    labs_df['event_date'] = labs_df['collection_date']

    dx_df = dx.copy()
    dx_df['event_type'] = 'diagnosis'
    dx_df['event_date'] = dx_df['diagnosis_date']

    meds_df = meds.copy()
    meds_df['event_type'] = 'medication'
    meds_df['event_date'] = meds_df['start_date']

    var_df = variants.copy()
    var_df['event_type'] = 'variant'
    var_df['event_date'] = var_df['sample_date']

    # -------------------------
    # CONCAT (NO JOINS!)
    # -------------------------
    combined = pd.concat(
        [labs_df, dx_df, meds_df, var_df],
        ignore_index=True,
        sort=False
    )

    # -------------------------
    # MERGE PATIENT INFO (ONLY ONCE)
    # -------------------------
    combined = combined.merge(
        patient_master,
        on='patient_id',
        how='left'
    )
    # -------------------------
    # CLEAN SITE (MERGE TWO COLUMNS)
    # -------------------------
    if 'site_name' in combined.columns:
        combined['site'] = combined['site'].combine_first(combined['site_name'])
        combined.drop(columns=['site_name'], inplace=True)

    # -------------------------
    # DROP PATIENT-LEVEL FLAGS (NOT FOR EVENT TABLE)
    # -------------------------
    cols_to_drop = [
        'has_demographics',
        'in_patients','in_labs','in_dx','in_meds','in_variants'
    ]

    combined = combined.drop(columns=[c for c in cols_to_drop if c in combined.columns])
    # -------------------------
    # CLEAN STATUS COLUMNS (if exist)
    # -------------------------
    rename_map = {}
    if 'status_x' in combined.columns:
        rename_map['status_x'] = 'diagnosis_status'
    if 'status_y' in combined.columns:
        rename_map['status_y'] = 'medication_status'

    if rename_map:
        combined = combined.rename(columns=rename_map)

    # -------------------------
    # REORDER COLUMNS (CLINICAL LOGICAL ORDER)
    # -------------------------
    final_cols = [
        # --- CORE ---
        'patient_id', 'event_type', 'event_date',

        # --- LAB ---
        'lab_result_id','test_name','value','test_unit',
        'collection_date','ordering_physician',
        'has_reference','range_flag','is_abnormal','is_critical',

        # --- DIAGNOSIS ---
        'diagnosis_id','diagnosis_code','description',
        'diagnosis_date','diagnosing_physician',
        'is_primary','severity','status','icd_chapter',

        # --- MEDICATION ---
        'medication_id','medication_name','dosage','route','frequency',
        'start_date','end_date','prescribing_physician','is_active',

        # --- VARIANT ---
        'variant_id','gene','full_name','associated_cancers',
        'chromosome_variant','chromosome_gene','chromosome_match',
        'position','ref_allele','alt_allele','variant_type',
        'allele_frequency','read_depth','clinical_significance','sample_date',

        # --- DEMOGRAPHICS ---
        'first_name','last_name','date_of_birth','sex','blood_group',
        'admission_dt','discharge_dt','contact_phone','contact_email','site'
    ]

    # keep only columns that exist (safe)
    final_cols = [c for c in final_cols if c in combined.columns]

    combined = combined[final_cols]

    return combined