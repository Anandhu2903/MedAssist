# app/services/audit_log_service.py

import json
import os
from datetime import datetime, timezone
from typing import Dict

LOG_FOLDER = "logs"
LOG_FILE = os.path.join(LOG_FOLDER, "prediction_logs.json")

MODEL_VERSION = "PGX_RF_v1.0"

if not os.path.exists(LOG_FOLDER):
    os.makedirs(LOG_FOLDER)


def log_prediction_event(
    drug: str,
    overall_risk_flag: str,
    clinical_summary: Dict,
    report_filename: str,
    number_of_genes_processed: int,
    doctor_name: str,
    doctor_email: str,
    doctor_department: str,
    patient_name: str  # ✅ NEW FIELD (SAFE ADDITION)
):
    """
    Append prediction metadata to audit log file.
    """

    log_entry = {

        # ✅ Proper timezone-aware UTC timestamp
        "timestamp": datetime.now(timezone.utc).isoformat(),

        "model_version": MODEL_VERSION,

        # ✅ Doctor metadata (Admin monitoring)
        "doctor_name": doctor_name,
        "doctor_email": doctor_email,
        "doctor_department": doctor_department,

        # ✅ Patient metadata (NEW FOR AUDIT TRACEABILITY)
        "patient_name": patient_name,

        # ✅ Prediction metadata
        "report_filename": report_filename,
        "drug": drug,
        "overall_risk_flag": overall_risk_flag,
        "risk_level": overall_risk_flag,
        "primary_driver_gene": clinical_summary.get("primary_driver_gene"),
        "confidence": clinical_summary.get("confidence"),
        "number_of_genes_processed": number_of_genes_processed
    }

    # Create file if not exists
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w") as f:
            json.dump([], f)

    # Read existing logs safely
    try:
        with open(LOG_FILE, "r") as f:
            logs = json.load(f)
    except json.JSONDecodeError:
        logs = []

    logs.append(log_entry)

    # Write back
    with open(LOG_FILE, "w") as f:
        json.dump(logs, f, indent=4)