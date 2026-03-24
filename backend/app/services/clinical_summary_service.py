# app/services/clinical_summary_service.py

from typing import List, Dict


def generate_clinical_summary(
    drug: str,
    overall_risk_flag: str,
    gene_predictions: List[Dict]
) -> Dict:
    """
    Generate structured clinical summary from ML predictions.
    """

    # ==========================================
    # 1️⃣ Identify primary driver gene
    # ==========================================

    primary_gene = None

    for gene_data in gene_predictions:
        if gene_data.get("explanation"):
            primary_gene = gene_data
            break

    # Fallback safety (should not happen)
    if primary_gene is None and gene_predictions:
        primary_gene = max(gene_predictions, key=lambda x: x["confidence"])

    if primary_gene is None:
        return {
            "risk_level": "Low",
            "primary_driver_gene": None,
            "interpretation": "No clinically significant pharmacogenomic interactions detected."
        }

    gene_name = primary_gene["gene"]
    gene_state = primary_gene["gene_state"]
    prediction = primary_gene["prediction"]
    confidence = primary_gene["confidence"]

    # ==========================================
    # 2️⃣ Determine clinical risk level (UPDATED LOGIC)
    # ==========================================

    if prediction == "Not_Working":
        if confidence >= 0.80:
            risk_level = "High"
        else:
            risk_level = "Moderate"

    elif prediction == "Risky":
        if confidence >= 0.80:
            risk_level = "High"
        elif confidence >= 0.60:
            risk_level = "Moderate"
        else:
            risk_level = "Low"

    else:
        risk_level = "Low"

    # ==========================================
    # 3️⃣ Generate interpretation text (UNCHANGED)
    # ==========================================

    if prediction == "Not_Working":
        interpretation = (
            f"The patient carries a {gene_state} status in {gene_name}, "
            f"which strongly suggests reduced therapeutic effectiveness or treatment failure "
            f"with {drug}. Alternative therapy or major dose adjustment should be considered."
        )

    elif prediction == "Risky":
        interpretation = (
            f"The patient carries a {gene_state} status in {gene_name}, "
            f"which may increase the risk of adverse effects or altered drug response "
            f"with {drug}. Careful monitoring and potential dose modification are advised."
        )

    else:
        interpretation = (
            f"The detected {gene_state} status in {gene_name} does not indicate "
            f"clinically significant risk for {drug}. Standard therapy may be considered."
        )

    # ==========================================
    # 4️⃣ Return structured summary
    # ==========================================

    return {
        "risk_level": risk_level,
        "primary_driver_gene": gene_name,
        "prediction": prediction,
        "confidence": confidence,
        "interpretation": interpretation
    }