from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional

from db_config import get_db
from models import Appointment, Patient, AppointmentStatus

router = APIRouter()


@router.get("/")
def list_appointments(
    page: int = 1,
    limit: int = 20,
    search: Optional[str] = None,
    date: Optional[str] = None,
    clinic: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(Appointment)
    if search:
        query = query.filter(Appointment.code.contains(search))
    if date:
        try:
            parsed_date = datetime.fromisoformat(date)
            query = query.filter(Appointment.scheduled_at == parsed_date)
        except ValueError:
            pass
    total = query.count()
    appts = query.offset((page - 1) * limit).limit(limit).all()

    # Enrich appointment response with patient display fields for frontend
    items = []
    for appt in appts:
        items.append({
            "id": appt.id,
            "code": appt.code,
            "patient_id": appt.patient_id,
            "patient_name": appt.patient.full_name if appt.patient else None,
            "vaccine_name": appt.vaccine_name,
            "status": appt.status.value if hasattr(appt.status, 'value') else appt.status,
            "scheduled_at": appt.scheduled_at.isoformat() if appt.scheduled_at else None,
            "screening_started_at": appt.screening_started_at.isoformat() if appt.screening_started_at else None,
            "completed_at": appt.completed_at.isoformat() if appt.completed_at else None,
            "clinical_notes": appt.clinical_notes,
            "screening_result": appt.screening_result.value if appt.screening_result else None,
            "vital_temp": appt.vital_temp,
            "vital_weight": appt.vital_weight,
            "created_at": appt.created_at.isoformat() if appt.created_at else None,
            "updated_at": appt.updated_at.isoformat() if appt.updated_at else None,
        })

    return {"total": total, "page": page, "limit": limit, "items": items}


class AppointmentCreateRequest(BaseModel):
    code: str
    patient_id: int
    vaccine_name: str
    scheduled_at: Optional[datetime] = None


class AppointmentUpdateRequest(BaseModel):
    code: Optional[str] = None
    vaccine_name: Optional[str] = None
    status: Optional[AppointmentStatus] = None


@router.get("/{appointment_id}")
def get_appointment(appointment_id: int, db: Session = Depends(get_db)):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    return appt


@router.post("/")
def create_appointment(
    payload: AppointmentCreateRequest,
    db: Session = Depends(get_db),
):
    patient = db.query(Patient).filter(Patient.id == payload.patient_id).first()
    if not patient:
        raise HTTPException(status_code=404, detail="Patient not found")

    appt = Appointment(
        code=payload.code,
        patient_id=payload.patient_id,
        vaccine_name=payload.vaccine_name,
        status=AppointmentStatus.CONFIRMED,
        scheduled_at=payload.scheduled_at,
    )
    db.add(appt)
    db.commit()
    db.refresh(appt)
    return appt


@router.put("/{appointment_id}")
def update_appointment(
    appointment_id: int,
    payload: AppointmentUpdateRequest,
    db: Session = Depends(get_db),
):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    if payload.code is not None:
        appt.code = payload.code
    if payload.vaccine_name is not None:
        appt.vaccine_name = payload.vaccine_name
    if payload.status is not None:
        appt.status = payload.status

    db.commit()
    db.refresh(appt)
    return appt


@router.delete("/{appointment_id}")
def delete_appointment(appointment_id: int, db: Session = Depends(get_db)):
    appt = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")
    db.delete(appt)
    db.commit()
    return {"detail": "Deleted"}
