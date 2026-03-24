import pandas as pd
from fastapi import HTTPException

# Load dataset once at startup
DATASET_PATH = "dataset/pgx_dataset.csv"

df = pd.read_csv(DATASET_PATH)

df.columns = df.columns.str.strip().str.lower()

# Canonical allowed values
ALLOWED_DRUGS = sorted(df["drug"].astype(str).str.strip().unique())
ALLOWED_DOSES = sorted(df["dose"].astype(str).str.strip().unique())
ALLOWED_INDICATIONS = sorted(df["indication"].astype(str).str.strip().unique())

# Lowercase mapping dictionaries
DRUG_MAP = {d.lower(): d for d in ALLOWED_DRUGS}
DOSE_MAP = {d.lower(): d for d in ALLOWED_DOSES}
INDICATION_MAP = {i.lower(): i for i in ALLOWED_INDICATIONS}


def validate_inputs(drug: str, dose: str, indication: str):

    drug_input = drug.strip().lower()
    dose_input = dose.strip().lower()
    indication_input = indication.strip().lower()

    if drug_input not in DRUG_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid drug name. Allowed values: {ALLOWED_DRUGS}"
        )

    if dose_input not in DOSE_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid dose. Allowed values: {ALLOWED_DOSES}"
        )

    if indication_input not in INDICATION_MAP:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid indication. Allowed values: {ALLOWED_INDICATIONS}"
        )

    # Return normalized canonical values
    return (
        DRUG_MAP[drug_input],
        DOSE_MAP[dose_input],
        INDICATION_MAP[indication_input]
    )