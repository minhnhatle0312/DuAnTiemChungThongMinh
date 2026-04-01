"""
staff_shifts_routes.py
---------------------
API routes cho quản lý ca làm việc của nhân viên (Staff Shifts CRUD).

Endpoints:
- GET /shifts - List staff shifts
- GET /shifts/{id} - Get shift details
- POST /shifts - Create new shift
- PUT /shifts/{id} - Update shift
- DELETE /shifts/{id} - Delete shift
- GET /shifts/staff/{staff_id} - Get shifts for staff
- GET /shifts/date/{date} - Get shifts for date
- POST /shifts/{id}/check-in - Check in to shift
- POST /shifts/{id}/check-out - Check out from shift
- GET /shifts/schedule - Get current schedule
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import date, datetime, time, timedelta
from typing import List, Optional

from db_config import get_db
from models import StaffShift, User

router = APIRouter()


# Pydantic Schemas
class StaffShiftBase(BaseModel):
    staff_id: int
    shift_date: date
    shift_type: str  # "morning", "afternoon", "night"
    role: str  # "doctor", "nurse", "receptionist"
    start_time: datetime
    end_time: datetime
    notes: Optional[str] = None


class StaffShiftCreate(StaffShiftBase):
    pass


class StaffShiftUpdate(BaseModel):
    shift_type: Optional[str] = None
    role: Optional[str] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    status: Optional[str] = None
    notes: Optional[str] = None


class StaffShiftResponse(StaffShiftBase):
    id: int
    status: str
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    staff_name: Optional[str] = None

    class Config:
        from_attributes = True


class ShiftScheduleResponse(BaseModel):
    date: str
    shifts: List[StaffShiftResponse]


# CRUD Endpoints
@router.get("/shifts", response_model=List[StaffShiftResponse])
def list_staff_shifts(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    staff_id: Optional[int] = None,
    shift_date: Optional[date] = None,
    shift_type: Optional[str] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """List staff shifts with filtering"""
    query = db.query(StaffShift).join(User, StaffShift.staff_id == User.id)

    if staff_id:
        query = query.filter(StaffShift.staff_id == staff_id)
    if shift_date:
        query = query.filter(StaffShift.shift_date == shift_date)
    if shift_type:
        query = query.filter(StaffShift.shift_type == shift_type)
    if status:
        query = query.filter(StaffShift.status == status)

    total = query.count()
    shifts = query.offset((page - 1) * limit).limit(limit).all()

    # Add staff names
    result = []
    for shift in shifts:
        shift_dict = shift.__dict__.copy()
        shift_dict["staff_name"] = shift.staff.full_name if shift.staff else None
        result.append(StaffShiftResponse(**shift_dict))

    return result


@router.get("/shifts/{shift_id}", response_model=StaffShiftResponse)
def get_staff_shift(shift_id: int, db: Session = Depends(get_db)):
    """Get staff shift by ID"""
    shift = (
        db.query(StaffShift)
        .join(User, StaffShift.staff_id == User.id)
        .filter(StaffShift.id == shift_id)
        .first()
    )

    if not shift:
        raise HTTPException(status_code=404, detail="Staff shift not found")

    shift_dict = shift.__dict__.copy()
    shift_dict["staff_name"] = shift.staff.full_name if shift.staff else None
    return StaffShiftResponse(**shift_dict)


@router.post("/shifts", response_model=StaffShiftResponse)
def create_staff_shift(shift: StaffShiftCreate, db: Session = Depends(get_db)):
    """Create new staff shift"""
    # Validate staff exists and has appropriate role
    staff = db.query(User).filter(User.id == shift.staff_id).first()
    if not staff:
        raise HTTPException(status_code=404, detail="Staff member not found")

    if staff.role not in ["doctor", "nurse", "receptionist", "admin"]:
        raise HTTPException(
            status_code=400, detail="Invalid staff role for shift assignment"
        )

    # Check for conflicting shifts on the same date
    existing_shift = (
        db.query(StaffShift)
        .filter(
            StaffShift.staff_id == shift.staff_id,
            StaffShift.shift_date == shift.shift_date,
            StaffShift.status.in_(["scheduled", "active"]),
        )
        .first()
    )

    if existing_shift:
        raise HTTPException(
            status_code=400,
            detail=f"Staff member already has a shift on {shift.shift_date}",
        )

    # Validate time range
    if shift.end_time <= shift.start_time:
        raise HTTPException(status_code=400, detail="End time must be after start time")

    db_shift = StaffShift(**shift.dict())
    db.add(db_shift)
    db.commit()
    db.refresh(db_shift)

    # Add staff name to response
    shift_dict = db_shift.__dict__.copy()
    shift_dict["staff_name"] = staff.full_name
    return StaffShiftResponse(**shift_dict)


@router.put("/shifts/{shift_id}", response_model=StaffShiftResponse)
def update_staff_shift(
    shift_id: int, shift_update: StaffShiftUpdate, db: Session = Depends(get_db)
):
    """Update staff shift"""
    db_shift = db.query(StaffShift).filter(StaffShift.id == shift_id).first()
    if not db_shift:
        raise HTTPException(status_code=404, detail="Staff shift not found")

    # Validate time range if updating times
    if shift_update.start_time and shift_update.end_time:
        if shift_update.end_time <= shift_update.start_time:
            raise HTTPException(
                status_code=400, detail="End time must be after start time"
            )
    elif shift_update.start_time and db_shift.end_time <= shift_update.start_time:
        raise HTTPException(status_code=400, detail="End time must be after start time")
    elif shift_update.end_time and shift_update.end_time <= db_shift.start_time:
        raise HTTPException(status_code=400, detail="End time must be after start time")

    for field, value in shift_update.dict(exclude_unset=True).items():
        setattr(db_shift, field, value)

    db.commit()
    db.refresh(db_shift)

    # Add staff name to response
    staff = db.query(User).filter(User.id == db_shift.staff_id).first()
    shift_dict = db_shift.__dict__.copy()
    shift_dict["staff_name"] = staff.full_name if staff else None
    return StaffShiftResponse(**shift_dict)


@router.delete("/shifts/{shift_id}")
def delete_staff_shift(shift_id: int, db: Session = Depends(get_db)):
    """Delete staff shift"""
    shift = db.query(StaffShift).filter(StaffShift.id == shift_id).first()
    if not shift:
        raise HTTPException(status_code=404, detail="Staff shift not found")

    # Don't allow deletion of active shifts
    if shift.status == "active":
        raise HTTPException(status_code=400, detail="Cannot delete active shift")

    db.delete(shift)
    db.commit()
    return {"message": "Shift deleted successfully"}


# Specialized Endpoints
@router.get("/shifts/staff/{staff_id}", response_model=List[StaffShiftResponse])
def get_staff_shifts(
    staff_id: int,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """Get shifts for a specific staff member"""
    query = db.query(StaffShift).filter(StaffShift.staff_id == staff_id)

    if start_date:
        query = query.filter(StaffShift.shift_date >= start_date)
    if end_date:
        query = query.filter(StaffShift.shift_date <= end_date)

    shifts = query.order_by(StaffShift.shift_date.desc()).all()

    # Add staff name
    result = []
    for shift in shifts:
        shift_dict = shift.__dict__.copy()
        shift_dict["staff_name"] = shift.staff.full_name if shift.staff else None
        result.append(StaffShiftResponse(**shift_dict))

    return result


@router.get("/shifts/date/{shift_date}", response_model=List[StaffShiftResponse])
def get_shifts_by_date(shift_date: date, db: Session = Depends(get_db)):
    """Get all shifts for a specific date"""
    shifts = (
        db.query(StaffShift)
        .join(User, StaffShift.staff_id == User.id)
        .filter(StaffShift.shift_date == shift_date)
        .order_by(StaffShift.start_time)
        .all()
    )

    result = []
    for shift in shifts:
        shift_dict = shift.__dict__.copy()
        shift_dict["staff_name"] = shift.staff.full_name if shift.staff else None
        result.append(StaffShiftResponse(**shift_dict))

    return result


@router.post("/shifts/{shift_id}/check-in")
def check_in_shift(shift_id: int, db: Session = Depends(get_db)):
    """Check in to a shift (mark as active)"""
    shift = db.query(StaffShift).filter(StaffShift.id == shift_id).first()
    if not shift:
        raise HTTPException(status_code=404, detail="Staff shift not found")

    if shift.status != "scheduled":
        raise HTTPException(status_code=400, detail="Shift is not in scheduled status")

    # Check if shift is for today
    if shift.shift_date != date.today():
        raise HTTPException(
            status_code=400, detail="Can only check in to today's shifts"
        )

    shift.status = "active"
    db.commit()
    return {"message": "Checked in successfully"}


@router.post("/shifts/{shift_id}/check-out")
def check_out_shift(shift_id: int, db: Session = Depends(get_db)):
    """Check out from a shift (mark as completed)"""
    shift = db.query(StaffShift).filter(StaffShift.id == shift_id).first()
    if not shift:
        raise HTTPException(status_code=404, detail="Staff shift not found")

    if shift.status != "active":
        raise HTTPException(status_code=400, detail="Shift is not active")

    shift.status = "completed"
    db.commit()
    return {"message": "Checked out successfully"}


@router.get("/shifts/schedule", response_model=List[ShiftScheduleResponse])
def get_current_schedule(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """Get schedule for date range"""
    if not start_date:
        start_date = date.today()
    if not end_date:
        end_date = start_date

    if (end_date - start_date).days > 30:
        raise HTTPException(status_code=400, detail="Date range cannot exceed 30 days")

    shifts = (
        db.query(StaffShift)
        .join(User, StaffShift.staff_id == User.id)
        .filter(StaffShift.shift_date >= start_date, StaffShift.shift_date <= end_date)
        .order_by(StaffShift.shift_date, StaffShift.start_time)
        .all()
    )

    # Group by date
    schedule = {}
    for shift in shifts:
        date_str = shift.shift_date.isoformat()
        if date_str not in schedule:
            schedule[date_str] = []

        shift_dict = shift.__dict__.copy()
        shift_dict["staff_name"] = shift.staff.full_name if shift.staff else None
        schedule[date_str].append(StaffShiftResponse(**shift_dict))

    result = [
        ShiftScheduleResponse(date=date_str, shifts=shifts_list)
        for date_str, shifts_list in schedule.items()
    ]

    return result


@router.get("/shifts/stats")
def get_shift_stats(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """Get shift statistics"""
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()

    total_shifts = (
        db.query(StaffShift)
        .filter(StaffShift.shift_date >= start_date, StaffShift.shift_date <= end_date)
        .count()
    )

    completed_shifts = (
        db.query(StaffShift)
        .filter(
            StaffShift.shift_date >= start_date,
            StaffShift.shift_date <= end_date,
            StaffShift.status == "completed",
        )
        .count()
    )

    active_shifts = (
        db.query(StaffShift)
        .filter(
            StaffShift.shift_date >= start_date,
            StaffShift.shift_date <= end_date,
            StaffShift.status == "active",
        )
        .count()
    )

    absent_shifts = (
        db.query(StaffShift)
        .filter(
            StaffShift.shift_date >= start_date,
            StaffShift.shift_date <= end_date,
            StaffShift.status == "absent",
        )
        .count()
    )

    # Staff count by role
    staff_by_role = (
        db.query(StaffShift.role, db.func.count(db.func.distinct(StaffShift.staff_id)))
        .filter(StaffShift.shift_date >= start_date, StaffShift.shift_date <= end_date)
        .group_by(StaffShift.role)
        .all()
    )

    return {
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        },
        "shifts": {
            "total": total_shifts,
            "completed": completed_shifts,
            "active": active_shifts,
            "absent": absent_shifts,
        },
        "staff_by_role": dict(staff_by_role),
    }
