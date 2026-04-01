"""
scheduling.py
-----------------
Module điều phối lịch hẹn & ca làm cho SVMS Pro.

Bao gồm:
- Khung giờ làm việc (TimeSlot)
- Ca làm việc (Shift)
- Phòng / bàn tiêm (Room)
- Lịch hẹn (Schedule)
- Kiểm tra trùng lịch
- Gợi ý slot trống
"""

from dataclasses import dataclass, field
from datetime import datetime, date, time, timedelta
from typing import List, Dict, Optional

from sqlalchemy.orm import Session
from models import Appointment, AppointmentStatus, User, UserRole

# ============================================================
# 1. DATA CLASS CƠ BẢN
# ============================================================


@dataclass
class TimeSlot:
    start: time
    end: time

    def duration_minutes(self) -> int:
        dt_start = datetime.combine(date.today(), self.start)
        dt_end = datetime.combine(date.today(), self.end)
        return int((dt_end - dt_start).total_seconds() / 60)


@dataclass
class Room:
    id: int
    name: str
    room_type: str  # "SCREENING", "VACCINATION"
    capacity: int = 1


@dataclass
class Shift:
    staff_id: int
    staff_name: str
    role: UserRole
    date: date
    slot: TimeSlot


@dataclass
class ScheduleItem:
    appointment_id: int
    patient_name: str
    staff_id: int
    room_id: int
    date: date
    slot: TimeSlot
    status: AppointmentStatus
    created_at: datetime = field(default_factory=datetime.utcnow)


# ============================================================
# 2. SCHEDULING ENGINE
# ============================================================


class SchedulingEngine:

    def __init__(self):
        self.rooms: Dict[int, Room] = {}
        self.shifts: List[Shift] = []
        self.schedules: List[ScheduleItem] = []

    # -------------------------------
    # Quản lý phòng
    # -------------------------------
    def add_room(self, room: Room):
        self.rooms[room.id] = room

    # -------------------------------
    # Thêm ca làm việc
    # -------------------------------
    def add_shift(self, shift: Shift):
        self.shifts.append(shift)

    # -------------------------------
    # Kiểm tra trùng slot
    # -------------------------------
    def _is_overlap(self, slot1: TimeSlot, slot2: TimeSlot) -> bool:
        return not (slot1.end <= slot2.start or slot2.end <= slot1.start)

    # -------------------------------
    # Kiểm tra staff rảnh
    # -------------------------------
    def is_staff_available(self, staff_id: int, date_: date, slot: TimeSlot) -> bool:
        for s in self.schedules:
            if s.staff_id == staff_id and s.date == date_:
                if self._is_overlap(s.slot, slot):
                    return False
        return True

    # -------------------------------
    # Kiểm tra phòng rảnh
    # -------------------------------
    def is_room_available(self, room_id: int, date_: date, slot: TimeSlot) -> bool:
        for s in self.schedules:
            if s.room_id == room_id and s.date == date_:
                if self._is_overlap(s.slot, slot):
                    return False
        return True

    # -------------------------------
    # Tạo lịch hẹn
    # -------------------------------
    def create_schedule(
        self,
        appointment: Appointment,
        staff: User,
        room_id: int,
        date_: date,
        slot: TimeSlot,
    ) -> ScheduleItem:

        if not self.is_staff_available(staff.id, date_, slot):
            raise ValueError("Nhân viên không rảnh trong khung giờ này")

        if not self.is_room_available(room_id, date_, slot):
            raise ValueError("Phòng đã được sử dụng trong khung giờ này")

        schedule = ScheduleItem(
            appointment_id=appointment.id,
            patient_name=appointment.patient.full_name,
            staff_id=staff.id,
            room_id=room_id,
            date=date_,
            slot=slot,
            status=appointment.status,
        )

        self.schedules.append(schedule)
        return schedule

    # -------------------------------
    # Hủy lịch
    # -------------------------------
    def cancel_schedule(self, appointment_id: int):
        self.schedules = [
            s for s in self.schedules if s.appointment_id != appointment_id
        ]

    # -------------------------------
    # Lấy lịch theo ngày
    # -------------------------------
    def get_daily_schedule(self, date_: date) -> List[ScheduleItem]:
        return [s for s in self.schedules if s.date == date_]

    # -------------------------------
    # Gợi ý slot trống
    # -------------------------------
    def suggest_slots(
        self, staff_id: int, room_id: int, date_: date, slot_length_minutes: int = 15
    ) -> List[TimeSlot]:

        suggestions: List[TimeSlot] = []

        # Giả sử giờ làm việc 08:00 – 17:00
        start_time = time(8, 0)
        end_time = time(17, 0)

        current = datetime.combine(date_, start_time)
        end_dt = datetime.combine(date_, end_time)

        while current + timedelta(minutes=slot_length_minutes) <= end_dt:
            slot = TimeSlot(
                start=current.time(),
                end=(current + timedelta(minutes=slot_length_minutes)).time(),
            )

            if self.is_staff_available(
                staff_id, date_, slot
            ) and self.is_room_available(room_id, date_, slot):
                suggestions.append(slot)

            current += timedelta(minutes=slot_length_minutes)

        return suggestions


# ============================================================
# 3. SERVICE TÍCH HỢP DATABASE
# ============================================================


class SchedulingService:

    def __init__(self, engine: SchedulingEngine):
        self.engine = engine

    def schedule_appointment(
        self,
        db: Session,
        appointment_id: int,
        staff_id: int,
        room_id: int,
        date_: date,
        slot: TimeSlot,
    ) -> ScheduleItem:

        appointment = db.query(Appointment).get(appointment_id)
        staff = db.query(User).get(staff_id)

        if not appointment or not staff:
            raise ValueError("Không tìm thấy lịch hẹn hoặc nhân viên")

        appointment.status = AppointmentStatus.SCREENING
        db.commit()

        return self.engine.create_schedule(
            appointment=appointment,
            staff=staff,
            room_id=room_id,
            date_=date_,
            slot=slot,
        )
