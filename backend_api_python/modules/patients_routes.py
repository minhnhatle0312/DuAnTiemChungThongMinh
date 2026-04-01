"""
patients_routes.py
-----------------
API routes cho quản lý hồ sơ bệnh nhân (Patient CRUD).

Endpoints:
- GET /patients - List patients with filtering
- GET /patients/{id} - Get patient details
- POST /patients - Create new patient
- PUT /patients/{id} - Update patient
- DELETE /patients/{id} - Delete patient
- GET /patients/{id}/appointments - Get patient's appointments
- GET /patients/{id}/vaccinations - Get patient's vaccination history
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel, validator
from sqlalchemy.orm import Session
from datetime import date
from typing import List, Optional

from db_config import get_db
from models import Patient, User, Appointment, VaccinationHistory

router = APIRouter()


# Pydantic Schemas
class PatientBase(BaseModel):
    full_name: str
    phone_number: Optional[str] = None
    dob: Optional[date] = None
    gender: Optional[str] = None
    blood_type: Optional[str] = None
    allergies: Optional[str] = None
    medical_history: Optional[str] = None

    @validator("gender")
    def validate_gender(cls, v):
        if v and v not in ["Nam", "Nữ", "Khác"]:
            raise ValueError("Gender must be Nam, Nữ, or Khác")
        return v

    @validator("blood_type")
    def validate_blood_type(cls, v):
        if v and v not in ["A", "B", "AB", "O"]:
            raise ValueError("Blood type must be A, B, AB, or O")
        return v


class PatientCreate(PatientBase):
    user_id: Optional[int] = None


class PatientUpdate(PatientBase):
    pass


class PatientResponse(PatientBase):
    id: int
    user_id: Optional[int]
    created_at: Optional[str]
    updated_at: Optional[str]

    class Config:
        from_attributes = True


# CRUD Endpoints
@router.get("/")
def list_patients(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    phone: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List patients with pagination and filtering"""
    try:
        query = db.query(Patient)

        if search:
            query = query.filter(Patient.full_name.contains(search))
        if phone:
            query = query.filter(Patient.phone_number == phone)

        total = query.count()
        patients = query.offset((page - 1) * limit).limit(limit).all()

        items = []
        for p in patients:
            items.append({
                "id": p.id,
                "full_name": p.full_name,
                "phone_number": p.phone_number,
                "dob": p.dob.isoformat() if p.dob else None,
                "gender": p.gender,
                "blood_type": p.blood_type,
                "allergies": p.allergies,
                "medical_history": p.medical_history,
                "user_id": p.user_id,
                "created_at": p.created_at.isoformat() if p.created_at else None,
                "updated_at": p.updated_at.isoformat() if p.updated_at else None,
            })

        return {"total": total, "page": page, "limit": limit, "items": items}
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise


@router.get("/{patient_id}", response_model=PatientResponse)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    """Get patient by ID"""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient


@router.post("/")
def create_patient(patient: PatientCreate, db: Session = Depends(get_db)):
    """Create new patient"""
    # Check if user_id exists if provided
    if patient.user_id:
        user = db.query(User).filter(User.id == patient.user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

    # Check if phone number already exists
    if patient.phone_number:
        existing = (
            db.query(Patient)
            .filter(Patient.phone_number == patient.phone_number)
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400, detail="Phone number already registered"
            )

    db_patient = Patient(**patient.dict())
    db.add(db_patient)
    db.commit()
    db.refresh(db_patient)
    return {
        "id": db_patient.id,
        "full_name": db_patient.full_name,
        "phone_number": db_patient.phone_number,
        "dob": db_patient.dob.isoformat() if db_patient.dob else None,
        "gender": db_patient.gender,
        "blood_type": db_patient.blood_type,
        "allergies": db_patient.allergies,
        "medical_history": db_patient.medical_history,
        "user_id": db_patient.user_id,
        "created_at": db_patient.created_at.isoformat() if db_patient.created_at else None,
        "updated_at": db_patient.updated_at.isoformat() if db_patient.updated_at else None,
    }


@router.put("/{patient_id}", response_model=PatientResponse)
def update_patient(
    patient_id: int, patient: PatientUpdate, db: Session = Depends(get_db)
):
    """Update patient information"""
    db_patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not db_patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Check phone number uniqueness if updating
    if patient.phone_number and patient.phone_number != db_patient.phone_number:
        existing = (
            db.query(Patient)
            .filter(
                Patient.phone_number == patient.phone_number, Patient.id != patient_id
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400, detail="Phone number already registered"
            )

    for field, value in patient.dict(exclude_unset=True).items():
        setattr(db_patient, field, value)

    db.commit()
    db.refresh(db_patient)
    return db_patient


@router.delete("/{patient_id}")
def delete_patient(patient_id: int, db: Session = Depends(get_db)):
    """Delete patient"""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    # Check if patient has active appointments
    active_appointments = (
        db.query(Appointment)
        .filter(
            Appointment.patient_id == patient_id,
            Appointment.status.in_(["PENDING", "CONFIRMED", "SCREENING", "ELIGIBLE"]),
        )
        .count()
    )

    if active_appointments > 0:
        raise HTTPException(
            status_code=400, detail="Cannot delete patient with active appointments"
        )

    db.delete(patient)
    db.commit()
    return {"message": "Patient deleted successfully"}


@router.get("/{patient_id}/appointments")
def get_patient_appointments(
    patient_id: int, status: Optional[str] = None, db: Session = Depends(get_db)
):
    """Get patient's appointment history"""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    query = db.query(Appointment).filter(Appointment.patient_id == patient_id)
    if status:
        query = query.filter(Appointment.status == status)

    appointments = query.order_by(Appointment.created_at.desc()).all()
    return {"patient_id": patient_id, "appointments": appointments}


@router.get("/{patient_id}/vaccinations")
def get_patient_vaccinations(patient_id: int, db: Session = Depends(get_db)):
    """Get patient's vaccination history"""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    vaccinations = (
        db.query(VaccinationHistory)
        .filter(VaccinationHistory.patient_id == patient_id)
        .order_by(VaccinationHistory.injected_at.desc())
        .all()
    )

    return {"patient_id": patient_id, "vaccinations": vaccinations}


@router.get("/{patient_id}/stats")
def get_patient_stats(patient_id: int, db: Session = Depends(get_db)):
    """Get patient statistics"""
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    total_appointments = (
        db.query(Appointment).filter(Appointment.patient_id == patient_id).count()
    )
    completed_appointments = (
        db.query(Appointment)
        .filter(Appointment.patient_id == patient_id, Appointment.status == "COMPLETED")
        .count()
    )
    total_vaccinations = (
        db.query(VaccinationHistory)
        .filter(VaccinationHistory.patient_id == patient_id)
        .count()
    )

    return {
        "patient_id": patient_id,
        "total_appointments": total_appointments,
        "completed_appointments": completed_appointments,
        "total_vaccinations": total_vaccinations,
        "completion_rate": (
            (completed_appointments / total_appointments * 100)
            if total_appointments > 0
            else 0
        ),
    }
