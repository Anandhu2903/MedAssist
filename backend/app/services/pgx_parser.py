import re


# Allowed values from dataset (STRICT VALIDATION)
VALID_GENE_STATES = {
    "Absent",
    "Deficient",
    "Mutated",
    "Normal",
    "Poor",
    "Present",
    "Reduced",
    "Wild-type"
}

VALID_GENE_TYPES = {
    "Activation",
    "Immune",
    "Metabolism",
    "Sensitivity",
    "Target",
    "Toxicity",
    "Transport"
}


# ==============================
# Age → Age Group Converter
# ==============================

def convert_age_to_group(age: int) -> str:
    if age <= 17:
        return "Child"
    elif age <= 59:
        return "Adult"
    else:
        return "Senior"


def parse_pgx_report(text: str) -> dict:
    """
    Extract:
    - gene_state
    - gene_type
    - patient age
    - patient sex
    - patient name
    - derived age_group

    Keeps original gene parsing logic unchanged.
    """

    pgx_data = {}
    patient_age = None
    patient_sex = None
    patient_name = None

    lines = text.split("\n")

    inside_genetic_section = False

    # ==========================
    # 1️⃣ Extract Age & Sex
    # ==========================

    age_sex_match = re.search(
        r"Age/Sex:\s*(\d+)\s*/\s*(Male|Female)",
        text,
        re.IGNORECASE
    )

    if age_sex_match:
        patient_age = int(age_sex_match.group(1))
        patient_sex = age_sex_match.group(2).capitalize()

    # ==========================
    # 2️⃣ Extract Patient Name
    # ==========================

    name_match = re.search(
        r"Patient Name:\s*(.*?)\s+Ref Doctor:",
        text,
        re.IGNORECASE
    )

    if name_match:
        patient_name = name_match.group(1).strip()

    # ==========================
    # 3️⃣ Extract Genetic Findings
    # ==========================

    for line in lines:
        line = line.strip()

        if not line:
            continue

        # Detect start of genetic findings section
        if "GENETIC FINDINGS" in line.upper():
            inside_genetic_section = True
            continue

        # Stop parsing if we reach another section
        if inside_genetic_section and (
            "METHODOLOGY" in line.upper()
            or "INTERPRETATION" in line.upper()
            or "LIMITATIONS" in line.upper()
        ):
            break

        if not inside_genetic_section:
            continue

        # Skip header row
        if line.upper().startswith("GENE "):
            continue

        parts = line.split()

        # Expect at least:
        # gene genotype gene_state gene_type
        if len(parts) < 3:
            continue

        gene = parts[0]
        gene_state = parts[-2]
        gene_type = parts[-1]

        # Strict validation
        if gene_state not in VALID_GENE_STATES:
            continue

        if gene_type not in VALID_GENE_TYPES:
            continue

        pgx_data[gene] = {
            "gene_state": gene_state,
            "gene_type": gene_type
        }

    # ==========================
    # 4️⃣ Derive Age Group
    # ==========================

    age_group = None
    if patient_age is not None:
        age_group = convert_age_to_group(patient_age)

    return {
        "genes": pgx_data,
        "age": patient_age,
        "sex": patient_sex,
        "age_group": age_group,
        "patient_name": patient_name
    }