from sqlalchemy import Column, Integer, String, Boolean, ForeignKey, DateTime, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from database import Base


# ==========================================================
# DOCTOR MASTER (Created by Admin)
# ==========================================================

class DoctorMaster(Base):
    __tablename__ = "doctors_master"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    phone = Column(String)
    department = Column(String)
    status = Column(String, default="active")  # active / blocked / resigned
    is_active = Column(Boolean, default=True)

    account = relationship("DoctorAccount", back_populates="doctor_master", uselist=False)


# ==========================================================
# DOCTOR ACCOUNT (Login Credentials)
# ==========================================================

class DoctorAccount(Base):
    __tablename__ = "doctor_accounts"

    id = Column(Integer, primary_key=True, index=True)
    doctor_master_id = Column(Integer, ForeignKey("doctors_master.id"))
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    doctor_master = relationship("DoctorMaster", back_populates="account")

    analyses = relationship("Analysis", back_populates="doctor")


# ==========================================================
# ADMIN ACCOUNT
# ==========================================================

class AdminAccount(Base):
    __tablename__ = "admin_accounts"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True)
    hashed_password = Column(String)


# ==========================================================
# ANALYSIS TABLE (FULL PERSISTENT STORAGE)
# ==========================================================

class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)

    doctor_id = Column(Integer, ForeignKey("doctor_accounts.id"))

    # Basic Patient Info
    patient_name = Column(String, nullable=False)
    age_group = Column(String)
    sex = Column(String)

    # Drug & Prescription Info
    drug = Column(String, nullable=False)
    dose = Column(String)
    indication = Column(String)

    # AI Results
    overall_risk_flag = Column(String)  # Effective / Risky / Not_Working
    clinical_summary = Column(JSON)     # Full interpretation object
    gene_predictions = Column(JSON)     # Full gene-level predictions list

    status = Column(String, default="Completed")
    created_at = Column(DateTime, default=datetime.utcnow)

    doctor = relationship("DoctorAccount", back_populates="analyses")