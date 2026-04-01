"""Seed dữ liệu cơ bản cho SVMS backend"""

from passlib.context import CryptContext
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from database.db_config import engine, SessionLocal, init_db, test_db_connection
from database.models import (
    User,
    UserRole,
    Patient,
    InventoryItem,
    InventoryBatch,
    Appointment,
    StaffShift,
    Queue,
    VaccinationHistory,
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def seed_users(db: Session):
    users = [
        ("Admin", "0901234567", "admin123", UserRole.ADMIN),
        ("Bác sĩ", "0901234568", "doctor123", UserRole.DOCTOR),
        ("Điều dưỡng", "0901234569", "nurse123", UserRole.NURSE),
        ("Khách hàng", "0123456789", "user123", UserRole.CUSTOMER),
    ]

    for full_name, phone, password, role in users:
        existing = db.query(User).filter(User.phone_number == phone).first()
        if existing:
            continue
        hashed = pwd_context.hash(password)
        db_user = User(
            full_name=full_name,
            phone_number=phone,
            password_hash=hashed,
            role=role,
            is_active=True,
        )
        db.add(db_user)
        db.commit()

    patients = [
        {"full_name": "Nguyen Van A", "phone_number": "0901234567"},
        {"full_name": "Nguyen Van B", "phone_number": "0901234568"},
    ]

    for p in patients:
        existing = (
            db.query(Patient).filter(Patient.phone_number == p["phone_number"]).first()
        )
        if existing:
            continue
        patient = Patient(
            full_name=p["full_name"],
            phone_number=p["phone_number"],
        )
        db.add(patient)
    db.commit()


def seed_inventory(db: Session):
    inventory_items = [
        {
            "name": "Vaccine Hexaxim",
            "category": "Vaccine",
            "unit": "Vial",
            "description": "Vaccine 6 trong 1",
            "min_stock": 50,
            "max_stock": 500,
        },
        {
            "name": "Bông gòn",
            "category": "Medical Supply",
            "unit": "Box",
            "description": "Bông gòn sát khuẩn",
            "min_stock": 20,
            "max_stock": 200,
        },
        {
            "name": "Kim tiêm 1ml",
            "category": "Medical Supply",
            "unit": "Box",
            "description": "Kim tiêm sử dụng 1 lần",
            "min_stock": 100,
            "max_stock": 1000,
        },
    ]

    for item_data in inventory_items:
        existing = db.query(InventoryItem).filter(InventoryItem.name == item_data["name"]).first()
        if existing:
            item = existing
        else:
            item = InventoryItem(**item_data)
            db.add(item)
            db.commit()
            db.refresh(item)

        # Tạo batch mẫu nếu chưa có
        batch_exists = (
            db.query(InventoryBatch)
            .filter(InventoryBatch.item_id == item.id)
            .first()
        )
        if not batch_exists:
            batch = InventoryBatch(
                item_id=item.id,
                batch_number=f"{item.name[:3].upper()}-{datetime.utcnow().strftime('%y%m%d')}",
                manufacturer="Nhà máy dược",
                expiry_date=(datetime.utcnow() + timedelta(days=365)).date(),
                initial_quantity=100,
                current_quantity=100,
                unit_cost=10.0,
                supplier="Nhà cung cấp A",
            )
            db.add(batch)
            db.commit()


def seed_appointments_and_queue(db: Session):
    patients = db.query(Patient).all()
    if not patients:
        return

    appointments = [
        {
            "code": "APT-001",
            "patient_id": patients[0].id,
            "vaccine_name": "Vaccine Hexaxim",
            "status": "CONFIRMED",
            "scheduled_at": datetime.utcnow() + timedelta(days=1),
        },
        {
            "code": "APT-002",
            "patient_id": patients[1].id,
            "vaccine_name": "Vaccine MMR",
            "status": "CONFIRMED",
            "scheduled_at": datetime.utcnow() + timedelta(days=2),
        },
    ]

    for appt_data in appointments:
        existing = db.query(Appointment).filter(Appointment.code == appt_data["code"]).first()
        if existing:
            appointment = existing
        else:
            appointment = Appointment(**appt_data)
            db.add(appointment)
            db.commit()
            db.refresh(appointment)

        queue_exists = (
            db.query(Queue).filter(Queue.appointment_id == appointment.id).first()
        )
        if not queue_exists:
            q = Queue(
                queue_number=f"A{appointment.id:03d}",
                appointment_id=appointment.id,
                priority=0,
                status="waiting",
                station="Station 1",
            )
            db.add(q)
            db.commit()


def seed_shifts(db: Session):
    staff_users = db.query(User).filter(User.role.in_([UserRole.DOCTOR, UserRole.NURSE, UserRole.RECEPTIONIST])).all()
    if not staff_users:
        return

    for idx, staff in enumerate(staff_users, start=1):
        shift_date = (datetime.utcnow() + timedelta(days=idx)).date()
        shift_exists = (
            db.query(StaffShift)
            .filter(StaffShift.staff_id == staff.id, StaffShift.shift_date == shift_date)
            .first()
        )
        if not shift_exists:
            shift = StaffShift(
                staff_id=staff.id,
                shift_date=shift_date,
                shift_type="morning",
                role=staff.role.value.lower() if hasattr(staff.role, 'value') else str(staff.role),
                start_time=datetime.combine(shift_date, datetime.strptime("08:00", "%H:%M").time()),
                end_time=datetime.combine(shift_date, datetime.strptime("12:00", "%H:%M").time()),
                status="scheduled",
                notes="Ca sáng mẫu",
            )
            db.add(shift)
            db.commit()


def seed_vaccination_history(db: Session):
    patients = db.query(Patient).all()
    for patient in patients:
        history_exists = db.query(VaccinationHistory).filter(VaccinationHistory.patient_id == patient.id).first()
        if not history_exists:
            vh = VaccinationHistory(
                patient_id=patient.id,
                vaccine_name="Vaccine Hexaxim",
                dose_number=1,
                injected_at=datetime.utcnow() - timedelta(days=30),
                notes="Tiêm mũi 1 hiện có"
            )
            db.add(vh)
    db.commit()


def main():
    test_db_connection()
    init_db()

    with SessionLocal() as db:
        seed_users(db)
        seed_inventory(db)
        seed_appointments_and_queue(db)
        seed_shifts(db)
        seed_vaccination_history(db)

    print("✅ Seed database completed")


if __name__ == "__main__":
    main()
