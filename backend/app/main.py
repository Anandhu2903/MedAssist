from fastapi import FastAPI
from app.routes.upload import router as upload_router
from app.routes.admin import router as admin_router
from app.routes.doctor import router as doctor_router

# ✅ Database imports
from database import engine
from models import Base

app = FastAPI(
    title="MedAssist - Personalized Digital Twin",
    description="AI-driven Precision Medicine Backend",
    version="1.0.0"
)

from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # safe for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ✅ Create database tables automatically
Base.metadata.create_all(bind=engine)

@app.get("/")
def root():
    return {"message": "MedAssist Backend Running Successfully 🚀"}

# Existing routes
app.include_router(upload_router)
app.include_router(admin_router)
app.include_router(doctor_router)