from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel, EmailStr
from datetime import date

from auth import (
    get_db,
    hash_password,
    verify_password,
    create_access_token,
    get_current_doctor
)

from models import DoctorMaster, DoctorAccount, Analysis


router = APIRouter(prefix="/doctor", tags=["Doctor"])


# ==========================================================
# REQUEST SCHEMAS
# ==========================================================

class DoctorSignupRequest(BaseModel):
    email: EmailStr
    password: str
    confirm_password: str


class DoctorLoginRequest(BaseModel):
    email: EmailStr
    password: str


# ==========================================================
# DOCTOR SIGNUP
# ==========================================================

@router.post("/signup", status_code=status.HTTP_201_CREATED)
def doctor_signup(request: DoctorSignupRequest, db: Session = Depends(get_db)):

    if request.password != request.confirm_password:
        raise HTTPException(status_code=400, detail="Passwords do not match")

    doctor_master = db.query(DoctorMaster).filter(
        DoctorMaster.email == request.email
    ).first()

    if not doctor_master:
        raise HTTPException(status_code=403, detail="Not authorized")

    if not doctor_master.is_active or doctor_master.status != "active":
        raise HTTPException(status_code=403, detail="Account blocked")

    existing_account = db.query(DoctorAccount).filter(
        DoctorAccount.email == request.email
    ).first()

    if existing_account:
        raise HTTPException(status_code=400, detail="Account already exists")

    new_account = DoctorAccount(
        doctor_master_id=doctor_master.id,
        email=request.email,
        hashed_password=hash_password(request.password)
    )

    db.add(new_account)
    db.commit()
    db.refresh(new_account)

    return {"message": "Doctor account created successfully"}


# ==========================================================
# DOCTOR LOGIN
# ==========================================================

@router.post("/login")
async def doctor_login(
    request: Request,
    db: Session = Depends(get_db)
):

    content_type = request.headers.get("content-type", "")

    if "application/json" in content_type:
        body = await request.json()
        email = body.get("email")
        password = body.get("password")

    elif "application/x-www-form-urlencoded" in content_type:
        form = await request.form()
        email = form.get("username")
        password = form.get("password")

    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported login format"
        )

    if not email or not password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email and password required"
        )

    doctor = db.query(DoctorAccount).filter(
        DoctorAccount.email == email
    ).first()

    if not doctor or not verify_password(password, doctor.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    access_token = create_access_token(
        data={"sub": doctor.email, "role": "doctor"}
    )

    return {
        "access_token": access_token,
        "token_type": "bearer"
    }


# ==========================================================
# DOCTOR DASHBOARD DATA
# ==========================================================

@router.get("/dashboard")
def get_dashboard_data(
    current_doctor=Depends(get_current_doctor),
    db: Session = Depends(get_db)
):

    today = date.today()
    start_of_month = date(today.year, today.month, 1)

    # Total analyses this month
    total_this_month = db.query(Analysis).filter(
        Analysis.doctor_id == current_doctor.id,
        Analysis.created_at >= start_of_month
    ).count()

    # High risk TODAY (used by dashboard)
    high_risk_today = db.query(Analysis).filter(
        Analysis.doctor_id == current_doctor.id,
        func.date(Analysis.created_at) == today,
        Analysis.overall_risk_flag == "Risky"
    ).count()

    # ✅ TOTAL HIGH RISK (used by profile page)
    high_risk_total = db.query(Analysis).filter(
        Analysis.doctor_id == current_doctor.id,
        Analysis.overall_risk_flag == "Risky"
    ).count()

    completed_today = db.query(Analysis).filter(
        Analysis.doctor_id == current_doctor.id,
        func.date(Analysis.created_at) == today,
        Analysis.status == "Completed"
    ).count()

    total_patients = db.query(
        func.count(func.distinct(Analysis.patient_name))
    ).filter(
        Analysis.doctor_id == current_doctor.id
    ).scalar()

    recent = db.query(Analysis).filter(
        Analysis.doctor_id == current_doctor.id
    ).order_by(
        Analysis.created_at.desc()
    ).limit(5).all()

    recent_list = [
        {
            "analysis_id": r.id,
            "patient_name": r.patient_name,
            "drug": r.drug,
            "risk_flag": r.overall_risk_flag,
            "created_at": r.created_at
        }
        for r in recent
    ]

    return {
        "doctor": {
            "name": current_doctor.doctor_master.name,
            "department": current_doctor.doctor_master.department,
            "email": current_doctor.doctor_master.email,
            "phone": current_doctor.doctor_master.phone,
            "created_at": current_doctor.created_at
        },
        "stats": {
            "total_this_month": total_this_month,
            "high_risk_today": high_risk_today,
            "high_risk_total": high_risk_total,
            "completed_today": completed_today,
            "total_patients": total_patients
        },
        "recent_analyses": recent_list
    }


# ==========================================================
# DOCTOR HISTORY (Paginated)
# ==========================================================

@router.get("/history")
def get_doctor_history(
    page: int = 1,
    limit: int = 10,
    current_doctor=Depends(get_current_doctor),
    db: Session = Depends(get_db)
):

    if page < 1:
        page = 1

    if limit < 1 or limit > 50:
        limit = 10

    offset = (page - 1) * limit

    total_records = db.query(Analysis).filter(
        Analysis.doctor_id == current_doctor.id
    ).count()

    analyses = db.query(Analysis).filter(
        Analysis.doctor_id == current_doctor.id
    ).order_by(
        Analysis.created_at.desc()
    ).offset(offset).limit(limit).all()

    history_list = [
        {
            "analysis_id": a.id,
            "patient_name": a.patient_name,
            "drug": a.drug,
            "risk_flag": a.overall_risk_flag,
            "status": a.status,
            "created_at": a.created_at
        }
        for a in analyses
    ]

    total_pages = (total_records + limit - 1) // limit

    return {
        "page": page,
        "limit": limit,
        "total_records": total_records,
        "total_pages": total_pages,
        "data": history_list
    }