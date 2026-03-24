from fastapi import APIRouter, UploadFile, File, Form, HTTPException, Depends
from fastapi.responses import FileResponse
import shutil
import os

from sqlalchemy.orm import Session

from auth import get_current_doctor, get_db
from models import Analysis

from app.services.audit_log_service import log_prediction_event
from app.services.validation_service import validate_inputs
from app.services.pdf_service import extract_text_from_pdf
from app.services.pgx_parser import parse_pgx_report
from app.services.ml_service import predict_gene_drug_interaction
from app.services.clinical_summary_service import generate_clinical_summary
from app.services.pdf_report_service import generate_clinical_pdf_report

router = APIRouter()

UPLOAD_FOLDER = "uploaded_files"

if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER)

SYSTEM_DISCLAIMER = (
    "This system provides ML-based risk predictions trained on curated "
    "pharmacogenomic data. Final treatment decisions must follow established "
    "clinical guidelines and physician judgment."
)


# ==========================================================
# ANALYZE PGX (FULL DATABASE STORAGE)
# ==========================================================

@router.post("/analyze-pgx")
async def analyze_pgx(
    file: UploadFile = File(...),
    drug: str = Form(...),
    dose: str = Form(...),
    indication: str = Form(...),
    current_doctor=Depends(get_current_doctor),
    db: Session = Depends(get_db)
):

    drug, dose, indication = validate_inputs(drug, dose, indication)

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    extracted_text = extract_text_from_pdf(file_path)
    parsed_data = parse_pgx_report(extracted_text)

    genes_data = parsed_data.get("genes")
    age_group = parsed_data.get("age_group")
    sex = parsed_data.get("sex")
    patient_name = parsed_data.get("patient_name")

    if not genes_data:
        raise HTTPException(status_code=400, detail="No valid gene data found.")
    if not age_group:
        raise HTTPException(status_code=400, detail="Age not extracted.")
    if not sex:
        raise HTTPException(status_code=400, detail="Sex not extracted.")
    if not patient_name:
        raise HTTPException(status_code=400, detail="Patient name not extracted.")

    ethnicity = "Asian"

    temp_results = []

    for gene, info in genes_data.items():

        prediction, confidence, _ = predict_gene_drug_interaction(
            gene=gene,
            gene_state=info["gene_state"],
            drug=drug,
            gene_type=info["gene_type"],
            evidence_level="A",
            age_group=age_group,
            sex=sex,
            ethnicity=ethnicity,
            dose=dose,
            indication=indication,
            compute_explanation=False
        )

        temp_results.append({
            "gene": gene,
            "gene_state": info["gene_state"],
            "gene_type": info["gene_type"],
            "prediction": prediction,
            "confidence": confidence
        })

    overall_flag = "Effective"

    risky_genes = [g for g in temp_results if g["prediction"] == "Risky"]
    not_working_genes = [g for g in temp_results if g["prediction"] == "Not_Working"]

    if risky_genes:
        overall_flag = "Risky"
        most_important_gene = max(risky_genes, key=lambda x: x["confidence"])
    elif not_working_genes:
        overall_flag = "Not_Working"
        most_important_gene = max(not_working_genes, key=lambda x: x["confidence"])
    else:
        most_important_gene = max(temp_results, key=lambda x: x["confidence"])

    final_results = []

    for result in temp_results:

        explanation = []

        if result["gene"] == most_important_gene["gene"]:
            _, _, explanation = predict_gene_drug_interaction(
                gene=result["gene"],
                gene_state=result["gene_state"],
                drug=drug,
                gene_type=result["gene_type"],
                evidence_level="A",
                age_group=age_group,
                sex=sex,
                ethnicity=ethnicity,
                dose=dose,
                indication=indication,
                compute_explanation=True
            )

        final_results.append({
            **result,
            "explanation": explanation
        })

    clinical_summary = generate_clinical_summary(
        drug=drug,
        overall_risk_flag=overall_flag,
        gene_predictions=final_results
    )

    # ======================================================
    # SAVE EVERYTHING TO DATABASE
    # ======================================================

    new_analysis = Analysis(
        doctor_id=current_doctor.id,
        patient_name=patient_name,
        age_group=age_group,
        sex=sex,
        drug=drug,
        dose=dose,
        indication=indication,
        overall_risk_flag=overall_flag,
        clinical_summary=clinical_summary,
        gene_predictions=final_results,
        status="Completed"
    )

    db.add(new_analysis)
    db.commit()
    db.refresh(new_analysis)

    analysis_id = new_analysis.id

    # ======================================================
    # LOG EVENT (UPDATED WITH PATIENT NAME FOR AUDIT TRACE)
    # ======================================================

    log_prediction_event(
        drug=drug,
        overall_risk_flag=overall_flag,
        clinical_summary=clinical_summary,
        report_filename=file.filename,
        number_of_genes_processed=len(final_results),
        doctor_name=current_doctor.doctor_master.name,
        doctor_email=current_doctor.email,
        doctor_department=current_doctor.doctor_master.department,
        patient_name=patient_name
    )

    return {
        "analysis_id": analysis_id,
        "drug_checked": drug,
        "overall_risk_flag": overall_flag,
        "clinical_summary": clinical_summary,
        "system_disclaimer": SYSTEM_DISCLAIMER
    }


# ==========================================================
# GET ANALYSIS DETAILS (READ FROM DATABASE)
# ==========================================================

@router.get("/analysis/{analysis_id}")
def get_analysis_details(
    analysis_id: int,
    current_doctor=Depends(get_current_doctor),
    db: Session = Depends(get_db)
):

    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.doctor_id == current_doctor.id
    ).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    return {
        "analysis_id": analysis.id,
        "patient_name": analysis.patient_name,
        "age_group": analysis.age_group,
        "sex": analysis.sex,
        "drug": analysis.drug,
        "overall_risk_flag": analysis.overall_risk_flag,
        "clinical_summary": analysis.clinical_summary,
        "gene_predictions": analysis.gene_predictions,
        "system_disclaimer": SYSTEM_DISCLAIMER,
        "created_at": analysis.created_at
    }


# ==========================================================
# GENERATE PDF REPORT (READ FROM DATABASE)
# ==========================================================

@router.get("/generate-report/{analysis_id}")
def generate_report(
    analysis_id: int,
    current_doctor=Depends(get_current_doctor),
    db: Session = Depends(get_db)
):

    analysis = db.query(Analysis).filter(
        Analysis.id == analysis_id,
        Analysis.doctor_id == current_doctor.id
    ).first()

    if not analysis:
        raise HTTPException(status_code=404, detail="Analysis not found")

    pdf_path = generate_clinical_pdf_report(
        patient_name=analysis.patient_name,
        age_group=analysis.age_group,
        sex=analysis.sex,
        drug=analysis.drug,
        overall_risk_flag=analysis.overall_risk_flag,
        clinical_summary=analysis.clinical_summary,
        gene_predictions=analysis.gene_predictions,
        system_disclaimer=SYSTEM_DISCLAIMER
    )

    return FileResponse(
        path=pdf_path,
        filename=os.path.basename(pdf_path),
        media_type="application/pdf"
    )