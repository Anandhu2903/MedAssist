# app/services/pdf_report_service.py

import os
import re
from datetime import datetime
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib.pagesizes import A4

MODEL_VERSION = "PGX_RF_v1.0"

REPORT_FOLDER = "generated_reports"

if not os.path.exists(REPORT_FOLDER):
    os.makedirs(REPORT_FOLDER)


def sanitize_filename(name: str) -> str:
    """
    Remove unsafe filename characters.
    """
    return re.sub(r'[\\/*?:"<>|]', "", name)


def generate_clinical_pdf_report(
    patient_name: str,
    age_group: str,
    sex: str,
    drug: str,
    overall_risk_flag: str,
    clinical_summary: dict,
    gene_predictions: list,   # ✅ NEW PARAMETER
    system_disclaimer: str
) -> str:

    # ==========================
    # Safe Filename Generation
    # ==========================

    safe_name = sanitize_filename(patient_name.replace(" ", "_"))
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"{safe_name}_{timestamp}.pdf"
    file_path = os.path.join(REPORT_FOLDER, filename)

    # ==========================
    # Create PDF Document
    # ==========================

    doc = SimpleDocTemplate(file_path, pagesize=A4)
    elements = []

    styles = getSampleStyleSheet()
    title_style = styles["Heading1"]
    normal_style = styles["Normal"]

    # ==========================
    # Header
    # ==========================

    elements.append(Paragraph("MedAssist – Personalized Digital Twin", title_style))
    elements.append(Spacer(1, 0.2 * inch))
    elements.append(Paragraph("Pharmacogenomic Clinical Decision Report", styles["Heading2"]))
    elements.append(Spacer(1, 0.3 * inch))

    elements.append(Paragraph(f"Generated On: {datetime.utcnow().isoformat()}", normal_style))
    elements.append(Spacer(1, 0.3 * inch))

    # ==========================
    # Patient Section
    # ==========================

    elements.append(Paragraph("<b>Patient Information</b>", styles["Heading3"]))
    elements.append(Spacer(1, 0.2 * inch))

    patient_data = [
        ["Patient Name", patient_name],
        ["Age Group", age_group],
        ["Sex", sex],
    ]

    patient_table = Table(patient_data, colWidths=[2.2 * inch, 3.5 * inch])
    patient_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))

    elements.append(patient_table)
    elements.append(Spacer(1, 0.4 * inch))

    # ==========================
    # Drug Analysis Section
    # ==========================

    elements.append(Paragraph("<b>Drug Analysis</b>", styles["Heading3"]))
    elements.append(Spacer(1, 0.2 * inch))

    analysis_data = [
        ["Drug", drug],
        ["Overall Risk Flag", overall_risk_flag],
        ["Risk Level", clinical_summary.get("risk_level")],
        ["Primary Driver Gene", clinical_summary.get("primary_driver_gene")],
        ["Prediction", clinical_summary.get("prediction")],
        ["Confidence Score", str(clinical_summary.get("confidence"))],
    ]

    analysis_table = Table(analysis_data, colWidths=[2.2 * inch, 3.5 * inch])
    analysis_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))

    elements.append(analysis_table)
    elements.append(Spacer(1, 0.4 * inch))

    # ==========================
    # Gene-Level Prediction Table
    # ==========================

    elements.append(Paragraph("<b>Gene-Level Predictions</b>", styles["Heading3"]))
    elements.append(Spacer(1, 0.2 * inch))

    gene_table_data = [
        ["Gene", "Gene State", "Gene Type", "Prediction", "Confidence"]
    ]

    for gene_data in gene_predictions:
        gene_table_data.append([
            gene_data.get("gene"),
            gene_data.get("gene_state"),
            gene_data.get("gene_type"),
            gene_data.get("prediction"),
            str(gene_data.get("confidence"))
        ])

    gene_table = Table(gene_table_data, repeatRows=1)
    gene_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.whitesmoke),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
    ]))

    elements.append(gene_table)
    elements.append(Spacer(1, 0.4 * inch))

    # ==========================
    # Clinical Interpretation
    # ==========================

    elements.append(Paragraph("<b>Clinical Interpretation</b>", styles["Heading3"]))
    elements.append(Spacer(1, 0.2 * inch))
    elements.append(Paragraph(clinical_summary.get("interpretation"), normal_style))
    elements.append(Spacer(1, 0.4 * inch))

    # ==========================
    # Model Metadata
    # ==========================

    elements.append(Paragraph("<b>Model Information</b>", styles["Heading3"]))
    elements.append(Spacer(1, 0.2 * inch))
    elements.append(Paragraph(f"Model Version: {MODEL_VERSION}", normal_style))
    elements.append(Spacer(1, 0.4 * inch))

    # ==========================
    # Disclaimer
    # ==========================

    elements.append(Paragraph("<b>Disclaimer</b>", styles["Heading3"]))
    elements.append(Spacer(1, 0.2 * inch))
    elements.append(Paragraph(system_disclaimer, normal_style))

    # Build PDF
    doc.build(elements)

    return file_path