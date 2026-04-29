import pandas as pd

def build_patient_master(patients, labs, dx, meds, variants):
    
    # 1. Collect ALL patient_ids (NO DROP)
    all_ids = pd.concat([
        patients['patient_id'],
        labs['patient_id'],
        dx['patient_id'],
        meds['patient_id'],
        variants['patient_id']
    ]).dropna().unique()

    patient_master = pd.DataFrame({'patient_id': all_ids})

    # 2. Attach demographics
    patient_master = patient_master.merge(
        patients,
        on='patient_id',
        how='left'
    )

    # 3. Flags
    patient_master['has_demographics'] = patient_master['first_name'].notna()
    patient_master['in_patients'] = patient_master['patient_id'].isin(patients['patient_id'])
    patient_master['in_labs'] = patient_master['patient_id'].isin(labs['patient_id'])
    patient_master['in_dx'] = patient_master['patient_id'].isin(dx['patient_id'])
    patient_master['in_meds'] = patient_master['patient_id'].isin(meds['patient_id'])
    patient_master['in_variants'] = patient_master['patient_id'].isin(variants['patient_id'])

    return patient_master