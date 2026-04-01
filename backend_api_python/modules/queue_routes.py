"""
queue_routes.py
---------------
API routes cho quản lý hàng đợi tiêm chủng (Queue Management CRUD).

Endpoints:
- GET /queue - List queue entries
- GET /queue/{id} - Get queue entry details
- POST /queue - Add to queue
- PUT /queue/{id} - Update queue entry
- DELETE /queue/{id} - Remove from queue
- POST /queue/{id}/call - Call next patient
- POST /queue/{id}/start - Start vaccination
- POST /queue/{id}/complete - Complete vaccination
- GET /queue/active - Get active queue
- GET /queue/station/{station} - Get queue for station
- POST /queue/reorder - Reorder queue
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime
from typing import List, Optional

from db_config import get_db
from models import Queue, Appointment, Patient

router = APIRouter()


# Pydantic Schemas
class QueueBase(BaseModel):
    appointment_id: int
    priority: int = 0
    station: Optional[str] = None
    notes: Optional[str] = None


class QueueCreate(QueueBase):
    pass


class QueueUpdate(BaseModel):
    priority: Optional[int] = None
    status: Optional[str] = None
    station: Optional[str] = None
    notes: Optional[str] = None


class QueueResponse(QueueBase):
    id: int
    queue_number: str
    status: str
    called_at: Optional[datetime]
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: Optional[datetime]
    updated_at: Optional[datetime]
    patient_name: Optional[str] = None
    patient_phone: Optional[str] = None
    appointment_date: Optional[str] = None

    class Config:
        from_attributes = True


class QueueReorderRequest(BaseModel):
    queue_ids: List[int]  # New order of queue IDs


# CRUD Endpoints
@router.get("/queue", response_model=List[QueueResponse])
def list_queue_entries(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    station: Optional[str] = None,
    priority: Optional[int] = None,
    db: Session = Depends(get_db),
):
    """List queue entries with filtering"""
    query = db.query(Queue).join(Appointment).join(Patient)

    if status:
        query = query.filter(Queue.status == status)
    if station:
        query = query.filter(Queue.station == station)
    if priority is not None:
        query = query.filter(Queue.priority == priority)

    # Order by priority (high first), then creation time
    query = query.order_by(Queue.priority.desc(), Queue.created_at.asc())

    total = query.count()
    entries = query.offset((page - 1) * limit).limit(limit).all()

    # Add patient info
    result = []
    for entry in entries:
        entry_dict = entry.__dict__.copy()
        entry_dict["patient_name"] = (
            entry.appointment.patient.full_name
            if entry.appointment and entry.appointment.patient
            else None
        )
        entry_dict["patient_phone"] = (
            entry.appointment.patient.phone_number
            if entry.appointment and entry.appointment.patient
            else None
        )
        entry_dict["appointment_date"] = (
            entry.appointment.scheduled_at.isoformat()
            if entry.appointment and entry.appointment.scheduled_at
            else None
        )
        result.append(QueueResponse(**entry_dict))

    return result


@router.get("/queue/{queue_id}", response_model=QueueResponse)
def get_queue_entry(queue_id: int, db: Session = Depends(get_db)):
    """Get queue entry by ID"""
    entry = (
        db.query(Queue)
        .join(Appointment)
        .join(Patient)
        .filter(Queue.id == queue_id)
        .first()
    )
    if not entry:
        raise HTTPException(status_code=404, detail="Queue entry not found")

    entry_dict = entry.__dict__.copy()
    entry_dict["patient_name"] = (
        entry.appointment.patient.full_name
        if entry.appointment and entry.appointment.patient
        else None
    )
    entry_dict["patient_phone"] = (
        entry.appointment.patient.phone_number
        if entry.appointment and entry.appointment.patient
        else None
    )
    entry_dict["appointment_date"] = (
        entry.appointment.appointment_date.isoformat() if entry.appointment else None
    )
    return QueueResponse(**entry_dict)


@router.post("/queue", response_model=QueueResponse)
def add_to_queue(queue: QueueCreate, db: Session = Depends(get_db)):
    """Add appointment to queue"""
    # Validate appointment exists
    appointment = (
        db.query(Appointment).filter(Appointment.id == queue.appointment_id).first()
    )
    if not appointment:
        raise HTTPException(status_code=404, detail="Appointment not found")

    # Check if appointment is already in queue
    existing = (
        db.query(Queue).filter(Queue.appointment_id == queue.appointment_id).first()
    )
    if existing:
        raise HTTPException(status_code=400, detail="Appointment is already in queue")

    # Generate queue number
    # Get the last queue number for today
    today = datetime.utcnow().date()
    last_queue = (
        db.query(Queue)
        .filter(
            Queue.created_at >= today,
            Queue.created_at < today.replace(day=today.day + 1),
        )
        .order_by(Queue.id.desc())
        .first()
    )

    if last_queue:
        # Extract number from queue_number (e.g., "A001" -> 1)
        try:
            num = int(last_queue.queue_number[1:]) + 1
        except (ValueError, IndexError):
            num = 1
    else:
        num = 1

    queue_number = f"A{num:03d}"  # A001, A002, etc.

    db_entry = Queue(
        queue_number=queue_number,
        appointment_id=queue.appointment_id,
        priority=queue.priority,
        station=queue.station,
        notes=queue.notes,
    )

    db.add(db_entry)
    db.commit()
    db.refresh(db_entry)

    # Add patient info to response
    entry_dict = db_entry.__dict__.copy()
    entry_dict["patient_name"] = (
        appointment.patient.full_name if appointment.patient else None
    )
    entry_dict["patient_phone"] = (
        appointment.patient.phone_number if appointment.patient else None
    )
    entry_dict["appointment_date"] = appointment.appointment_date.isoformat()
    return QueueResponse(**entry_dict)


@router.put("/queue/{queue_id}", response_model=QueueResponse)
def update_queue_entry(
    queue_id: int, queue_update: QueueUpdate, db: Session = Depends(get_db)
):
    """Update queue entry"""
    entry = db.query(Queue).filter(Queue.id == queue_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Queue entry not found")

    for field, value in queue_update.dict(exclude_unset=True).items():
        setattr(entry, field, value)

    db.commit()
    db.refresh(entry)

    # Add patient info to response
    appointment = (
        db.query(Appointment).filter(Appointment.id == entry.appointment_id).first()
    )
    entry_dict = entry.__dict__.copy()
    entry_dict["patient_name"] = (
        appointment.patient.full_name if appointment and appointment.patient else None
    )
    entry_dict["patient_phone"] = (
        appointment.patient.phone_number
        if appointment and appointment.patient
        else None
    )
    entry_dict["appointment_date"] = (
        appointment.appointment_date.isoformat() if appointment else None
    )
    return QueueResponse(**entry_dict)


@router.delete("/queue/{queue_id}")
def remove_from_queue(queue_id: int, db: Session = Depends(get_db)):
    """Remove entry from queue"""
    entry = db.query(Queue).filter(Queue.id == queue_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Queue entry not found")

    # Don't allow deletion of in-progress entries
    if entry.status in ["called", "in-progress"]:
        raise HTTPException(status_code=400, detail="Cannot remove active queue entry")

    db.delete(entry)
    db.commit()
    return {"message": "Queue entry removed successfully"}


# Queue Management Endpoints
@router.post("/queue/{queue_id}/call")
def call_next_patient(queue_id: int, db: Session = Depends(get_db)):
    """Call next patient in queue"""
    entry = db.query(Queue).filter(Queue.id == queue_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Queue entry not found")

    if entry.status != "waiting":
        raise HTTPException(status_code=400, detail="Entry is not in waiting status")

    entry.status = "called"
    entry.called_at = datetime.utcnow()
    db.commit()
    return {"message": "Patient called successfully"}


@router.post("/queue/{queue_id}/start")
def start_vaccination(queue_id: int, db: Session = Depends(get_db)):
    """Start vaccination process"""
    entry = db.query(Queue).filter(Queue.id == queue_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Queue entry not found")

    if entry.status != "called":
        raise HTTPException(status_code=400, detail="Entry must be called first")

    entry.status = "in-progress"
    entry.started_at = datetime.utcnow()
    db.commit()
    return {"message": "Vaccination started successfully"}


@router.post("/queue/{queue_id}/complete")
def complete_vaccination(queue_id: int, db: Session = Depends(get_db)):
    """Complete vaccination process"""
    entry = db.query(Queue).filter(Queue.id == queue_id).first()
    if not entry:
        raise HTTPException(status_code=404, detail="Queue entry not found")

    if entry.status != "in-progress":
        raise HTTPException(status_code=400, detail="Entry must be in progress")

    entry.status = "completed"
    entry.completed_at = datetime.utcnow()
    db.commit()
    return {"message": "Vaccination completed successfully"}


@router.get("/queue/active", response_model=List[QueueResponse])
def get_active_queue(station: Optional[str] = None, db: Session = Depends(get_db)):
    """Get active queue entries (waiting and called)"""
    query = (
        db.query(Queue)
        .join(Appointment)
        .join(Patient)
        .filter(Queue.status.in_(["waiting", "called", "in-progress"]))
    )

    if station:
        query = query.filter(Queue.station == station)

    # Order by priority, then creation time
    entries = query.order_by(Queue.priority.desc(), Queue.created_at.asc()).all()

    result = []
    for entry in entries:
        entry_dict = entry.__dict__.copy()
        entry_dict["patient_name"] = (
            entry.appointment.patient.full_name
            if entry.appointment and entry.appointment.patient
            else None
        )
        entry_dict["patient_phone"] = (
            entry.appointment.patient.phone_number
            if entry.appointment and entry.appointment.patient
            else None
        )
        entry_dict["appointment_date"] = (
            entry.appointment.scheduled_at.isoformat()
            if entry.appointment and entry.appointment.scheduled_at
            else None
        )
        result.append(QueueResponse(**entry_dict))

    return result


@router.get("/queue/station/{station}", response_model=List[QueueResponse])
def get_station_queue(station: str, db: Session = Depends(get_db)):
    """Get queue entries for a specific station"""
    entries = (
        db.query(Queue)
        .join(Appointment)
        .join(Patient)
        .filter(
            Queue.station == station,
            Queue.status.in_(["waiting", "called", "in-progress"]),
        )
        .order_by(Queue.priority.desc(), Queue.created_at.asc())
        .all()
    )

    result = []
    for entry in entries:
        entry_dict = entry.__dict__.copy()
        entry_dict["patient_name"] = (
            entry.appointment.patient.full_name
            if entry.appointment and entry.appointment.patient
            else None
        )
        entry_dict["patient_phone"] = (
            entry.appointment.patient.phone_number
            if entry.appointment and entry.appointment.patient
            else None
        )
        entry_dict["appointment_date"] = (
            entry.appointment.scheduled_at.isoformat()
            if entry.appointment and entry.appointment.scheduled_at
            else None
        )
        result.append(QueueResponse(**entry_dict))

    return result


@router.post("/queue/reorder")
def reorder_queue(reorder_request: QueueReorderRequest, db: Session = Depends(get_db)):
    """Reorder queue entries (admin function)"""
    # This is a simplified reorder - in practice, you might want to update priorities or positions
    # For now, we'll just validate that all IDs exist
    entries = db.query(Queue).filter(Queue.id.in_(reorder_request.queue_ids)).all()

    if len(entries) != len(reorder_request.queue_ids):
        raise HTTPException(status_code=400, detail="Some queue IDs not found")

    # Update priorities based on new order (higher priority = lower number)
    for i, queue_id in enumerate(reorder_request.queue_ids):
        entry = db.query(Queue).filter(Queue.id == queue_id).first()
        entry.priority = (
            len(reorder_request.queue_ids) - i
        )  # Reverse order for priority

    db.commit()
    return {"message": "Queue reordered successfully"}


@router.get("/queue/stats")
def get_queue_stats(db: Session = Depends(get_db)):
    """Get queue statistics"""
    total_waiting = db.query(Queue).filter(Queue.status == "waiting").count()
    total_called = db.query(Queue).filter(Queue.status == "called").count()
    total_in_progress = db.query(Queue).filter(Queue.status == "in-progress").count()
    total_completed = db.query(Queue).filter(Queue.status == "completed").count()

    # Average wait times (simplified)
    completed_entries = (
        db.query(Queue)
        .filter(
            Queue.status == "completed",
            Queue.called_at.isnot(None),
            Queue.completed_at.isnot(None),
        )
        .all()
    )

    avg_wait_time = 0
    if completed_entries:
        total_wait_minutes = sum(
            (entry.completed_at - entry.called_at).total_seconds() / 60
            for entry in completed_entries
        )
        avg_wait_time = total_wait_minutes / len(completed_entries)

    # Station stats
    station_stats = (
        db.query(Queue.station, Queue.status, db.func.count(Queue.id))
        .filter(Queue.station.isnot(None))
        .group_by(Queue.station, Queue.status)
        .all()
    )

    stations = {}
    for station, status, count in station_stats:
        if station not in stations:
            stations[station] = {}
        stations[station][status] = count

    return {
        "summary": {
            "waiting": total_waiting,
            "called": total_called,
            "in_progress": total_in_progress,
            "completed": total_completed,
            "total_active": total_waiting + total_called + total_in_progress,
        },
        "average_wait_time_minutes": round(avg_wait_time, 1),
        "stations": stations,
    }
