from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime
import json
import os

from auth import (
    get_db,
    hash_password,
    verify_password,
    create_access_token,
    get_current_admin
)

from models import AdminAccount, DoctorMaster, Analysis

router = APIRouter(prefix="/admin", tags=["Admin"])


# ==========================================================
# CREATE DEFAULT ADMIN (RUN ONLY ONCE)
# ==========================================================

@router.post("/create-default-admin", status_code=status.HTTP_201_CREATED)
def create_default_admin(db: Session = Depends(get_db)):

    existing_admin = db.query(AdminAccount).first()
    if existing_admin:
        return {"message": "Admin already exists"}

    admin = AdminAccount(
        email="admin@medassist.com",
        hashed_password=hash_password("admin123")
    )

    db.add(admin)
    db.commit()
    db.refresh(admin)

    return {"message": "Default admin created successfully"}


# ==========================================================
# ADMIN LOGIN (OAuth2 PASSWORD FLOW - Swagger Compatible)
# ==========================================================

@router.post("/login")
def admin_login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db)
):

    admin = db.query(AdminAccount).filter(
        AdminAccount.email == form_data.username
    ).first()

    if not admin or not verify_password(
        form_data.password,
        admin.hashed_password
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    access_token = create_access_token(
        data={"sub": admin.email, "role": "admin"}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# ==========================================================
# ADD DOCTOR (ADMIN PROTECTED)
# ==========================================================

@router.post("/add-doctor", status_code=status.HTTP_201_CREATED)
def add_doctor(
    name: str,
    email: str,
    phone: str,
    department: str,
    db: Session = Depends(get_db),
    current_admin: AdminAccount = Depends(get_current_admin)
):

    existing = db.query(DoctorMaster).filter(
        DoctorMaster.email == email
    ).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Doctor already exists"
        )

    doctor = DoctorMaster(
        name=name,
        email=email,
        phone=phone,
        department=department,
        status="active",
        is_active=True
    )

    db.add(doctor)
    db.commit()
    db.refresh(doctor)

    return {
        "message": "Doctor added successfully",
        "doctor_id": doctor.id
    }


# ==========================================================
# BLOCK DOCTOR (ADMIN PROTECTED)
# ==========================================================

@router.put("/block-doctor/{doctor_id}")
def block_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_admin: AdminAccount = Depends(get_current_admin)
):

    doctor = db.query(DoctorMaster).filter(
        DoctorMaster.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found"
        )

    doctor.status = "blocked"
    doctor.is_active = False

    db.commit()

    return {"message": "Doctor blocked successfully"}


# ==========================================================
# UNBLOCK DOCTOR (ACTIVATE)
# ==========================================================

@router.put("/unblock-doctor/{doctor_id}")
def unblock_doctor(
    doctor_id: int,
    db: Session = Depends(get_db),
    current_admin: AdminAccount = Depends(get_current_admin)
):

    doctor = db.query(DoctorMaster).filter(
        DoctorMaster.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found"
        )

    doctor.status = "active"
    doctor.is_active = True

    db.commit()

    return {"message": "Doctor activated successfully"}


# ==========================================================
# UPDATE DOCTOR DETAILS
# ==========================================================

@router.put("/update-doctor/{doctor_id}")
def update_doctor(
    doctor_id: int,
    name: str,
    email: str,
    department: str,
    db: Session = Depends(get_db),
    current_admin: AdminAccount = Depends(get_current_admin)
):

    doctor = db.query(DoctorMaster).filter(
        DoctorMaster.id == doctor_id
    ).first()

    if not doctor:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Doctor not found"
        )

    doctor.name = name
    doctor.email = email
    doctor.department = department

    db.commit()

    return {"message": "Doctor updated successfully"}


# ==========================================================
# GET ALL DOCTORS (FOR DOCTOR MANAGEMENT PAGE)
# ==========================================================

@router.get("/doctors")
def get_doctors(
    db: Session = Depends(get_db),
    current_admin: AdminAccount = Depends(get_current_admin)
):

    doctors = db.query(DoctorMaster).all()

    result = []

    for d in doctors:

        analysis_count = db.query(Analysis).filter(
            Analysis.doctor_id == d.id
        ).count()

        result.append({
            "id": d.id,
            "name": d.name,
            "email": d.email,
            "phone": d.phone,
            "department": d.department,
            "status": d.status,
            "analyses": analysis_count
        })

    return result


# ==========================================================
# ADMIN DASHBOARD DATA (PROTECTED)
# ==========================================================

@router.get("/dashboard")
def get_admin_dashboard(
    db: Session = Depends(get_db),
    current_admin: AdminAccount = Depends(get_current_admin)
):

    total_doctors = db.query(DoctorMaster).count()
    total_analyses = db.query(Analysis).count()

    total_patients = db.query(
        func.count(func.distinct(Analysis.patient_name))
    ).scalar()

    return {
        "total_doctors": total_doctors,
        "total_analyses": total_analyses,
        "total_patients": total_patients,
        "model_version": "PGX_RF_v1.0"
    }


# ==========================================================
# ADMIN RECENT ACTIVITY (FROM JSON LOG FILE)
# ==========================================================

@router.get("/recent-activity")
def get_recent_activity(
    limit: int = 5,
    current_admin: AdminAccount = Depends(get_current_admin)
):

    LOG_FILE = os.path.join("logs", "prediction_logs.json")

    if not os.path.exists(LOG_FILE):
        return []

    with open(LOG_FILE, "r") as f:
        logs = json.load(f)

    logs_sorted = sorted(
        logs,
        key=lambda x: x.get("timestamp", ""),
        reverse=True
    )

    return logs_sorted[:limit]


# ==========================================================
# FULL AUDIT LOGS (FOR LOGS & AUDIT PAGE)
# ==========================================================

@router.get("/audit-logs")
def get_audit_logs(
    current_admin: AdminAccount = Depends(get_current_admin)
):

    LOG_FILE = os.path.join("logs", "prediction_logs.json")

    if not os.path.exists(LOG_FILE):
        return []

    with open(LOG_FILE, "r") as f:
        logs = json.load(f)

    logs_sorted = sorted(
        logs,
        key=lambda x: x.get("timestamp", ""),
        reverse=True
    )

    return logs_sorted