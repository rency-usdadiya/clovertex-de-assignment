from .patients import load_patients
from .labs import load_labs
from .diagnoses import load_diagnoses
from .medications import load_medications
from .genomics import load_variants
from .reference import load_icd, load_gene_reference, load_lab_ranges
from .notes import load_notes

def load_all_data(paths):
    alpha, beta = load_patients(paths['alpha'], paths['beta'])

    return {
        "alpha": alpha,
        "beta": beta,
        "labs": load_labs(paths['labs']),
        "diagnoses": load_diagnoses(paths['diagnoses']),
        "medications": load_medications(paths['medications']),
        "variants": load_variants(paths['variants']),
        "icd": load_icd(paths['icd']),
        "gene_ref": load_gene_reference(paths['gene_ref']),
        "lab_ranges": load_lab_ranges(paths['lab_ranges']),
        "notes": load_notes(paths['notes'])
    }