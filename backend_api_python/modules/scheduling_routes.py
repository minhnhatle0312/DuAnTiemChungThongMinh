from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import date, time
from pydantic import BaseModel

from db_config import get_db
from modules.scheduling import SchedulingEngine, SchedulingService, TimeSlot
from models import Appointment, User

router = APIRouter()

scheduling_engine = SchedulingEngine()
scheduling_service = SchedulingService(scheduling_engine)


class ScheduleRequest(BaseModel):
    appointment_id: int
    staff_id: int
    room_id: int
    date_str: str
    start_time: str
    end_time: str


@router.post("/schedule")
def create_schedule(
    payload: ScheduleRequest,
    db: Session = Depends(get_db),
):
    try:
        appointment = (
            db.query(Appointment)
            .filter(Appointment.id == payload.appointment_id)
            .first()
        )
        staff = db.query(User).filter(User.id == payload.staff_id).first()
        if not appointment:
            raise HTTPException(status_code=404, detail="Appointment not found")
        if not staff:
            raise HTTPException(status_code=404, detail="Staff user not found")

        schedule_date = date.fromisoformat(payload.date_str)
        slot = TimeSlot(
            start=time.fromisoformat(payload.start_time),
            end=time.fromisoformat(payload.end_time),
        )

        schedule_item = scheduling_service.schedule_appointment(
            db=db,
            appointment_id=payload.appointment_id,
            staff_id=payload.staff_id,
            room_id=payload.room_id,
            date_=schedule_date,
            slot=slot,
        )

        return {"message": "Schedule created", "schedule": schedule_item}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/daily")
def get_daily_schedule(date_str: str):
    try:
        schedule_date = date.fromisoformat(date_str)
        return scheduling_engine.get_daily_schedule(schedule_date)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
