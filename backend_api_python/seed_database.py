"""
SVMS Database Seeder - Tạo dữ liệu mẫu cho hệ thống
"""

import logging
from datetime import datetime, date
from sqlalchemy.exc import IntegrityError
from database.db_config import SessionLocal, Base, engine
from database.models import *
from modules.auth_service import AuthService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DB_Seeder")

def seed_database():
    logger.info("Đang kiểm tra và tạo các bảng CSDL...")
    # Quét toàn bộ models.py và tạo bảng nếu chưa có
    Base.metadata.create_all(bind=engine)
    
    db = SessionLocal()
    
    try:
        # 1. Tạo Trung tâm (Kiểm tra trước khi tạo)
        center_name = "SVMS Hồ Chí Minh"
        center = db.query(VaccinationCenter).filter_by(name=center_name).first()
        if not center:
            center = VaccinationCenter(
                name=center_name, 
                address="123 Lê Duẩn, Q.1, TP.HCM", 
                phone="19008881", 
                capacity_per_day=500
            )
            db.add(center)
            db.commit()
            db.refresh(center)
            logger.info("Đã tạo Trung tâm mẫu.")

        # 2. Tạo Tài khoản Người dùng an toàn
        users_data = [
            {"phone": "0901234567", "password": "password123", "name": "Quản Trị Viên", "role": UserRole.ADMIN, "center_id": center.id},
            {"phone": "0987654321", "password": "password123", "name": "BS. Nguyễn Văn A", "role": UserRole.DOCTOR, "center_id": center.id},
            {"phone": "0911223344", "password": "password123", "name": "Điều Dưỡng Lê B", "role": UserRole.NURSE, "center_id": center.id},
            {"phone": "0999888777", "password": "password123", "name": "Bệnh Nhân Trần C", "role": UserRole.CUSTOMER, "center_id": None}
        ]

        for u_data in users_data:
            # Kiểm tra xem SĐT này đã có trong DB chưa
            existing_user = db.query(User).filter_by(phone_number=u_data["phone"]).first()
            if not existing_user:
                new_user = User(
                    phone_number=u_data["phone"],
                    password_hash=AuthService.get_password_hash(u_data["password"]),
                    full_name=u_data["name"],
                    role=u_data["role"],
                    center_id=u_data["center_id"],
                    avatar_url=f"https://ui-avatars.com/api/?name={u_data['name'].replace(' ', '+')}&background=random&color=fff"
                )
                db.add(new_user)
                try:
                    db.commit() # Commit từng user để tránh chết chùm
                    logger.info(f"Đã tạo tài khoản: {u_data['phone']}")
                except IntegrityError:
                    db.rollback()

        # 3. Tạo Danh mục Vắc xin
        cat_name = "Vắc xin cơ bản 0-12 tháng"
        cat = db.query(VaccineCategory).filter_by(name=cat_name).first()
        if not cat:
            cat = VaccineCategory(name=cat_name, description="Thiết yếu cho trẻ", min_age_months=0, max_age_months=12, priority_level=5)
            db.add(cat)
            db.commit()
            db.refresh(cat)

        # 4. Tạo Vắc xin và Nhập Kho
        if cat:
            catalog1 = db.query(VaccineCatalog).filter_by(name="Hexaxim (6 trong 1)").first()
            if not catalog1:
                catalog1 = VaccineCatalog(name="Hexaxim (6 trong 1)", category_id=cat.id, price=1050000.0, doses_required=3)
                db.add(catalog1)
                db.commit()
                db.refresh(catalog1)

                batch1 = VaccineBatch(
                    vaccine_id=catalog1.id, center_id=center.id, batch_number="HEXA-2024-001",
                    manufacture_date=date(2023, 1, 1), expiry_date=date(2026, 12, 31),
                    total_stock=1000, available_stock=1000, min_stock_level=50, status="active"
                )
                db.add(batch1)
                db.commit()

        # 5. Tạo Ca làm việc (Shifts)
        shifts = [
            {"center_id": center.id, "name": "Ca sáng", "start_time": "07:00", "end_time": "12:00", "max_staff": 8},
            {"center_id": center.id, "name": "Ca chiều", "start_time": "13:00", "end_time": "18:00", "max_staff": 6}
        ]
        for shift_data in shifts:
            existing_shift = db.query(Shift).filter_by(center_id=shift_data["center_id"], name=shift_data["name"]).first()
            if not existing_shift:
                db.add(Shift(**shift_data))
        db.commit()

        # 6. Tạo Phân ca mẫu cho hôm nay
        doctor = db.query(User).filter(User.role == UserRole.DOCTOR).first()
        nurse = db.query(User).filter(User.role == UserRole.NURSE).first()
        morning_shift = db.query(Shift).filter(Shift.name == "Ca sáng").first()
        afternoon_shift = db.query(Shift).filter(Shift.name == "Ca chiều").first()
        
        if doctor and nurse and morning_shift and afternoon_shift:
            # Phân ca cho bác sĩ sáng
            schedule1 = StaffSchedule(
                user_id=doctor.id, shift_id=morning_shift.id, date=date.today(),
                check_in_status="OK", kpi_score=5
            )
            # Phân ca cho điều dưỡng chiều
            schedule2 = StaffSchedule(
                user_id=nurse.id, shift_id=afternoon_shift.id, date=date.today(),
                check_in_status="OK", kpi_score=8
            )
            db.add(schedule1)
            db.add(schedule2)
            db.commit()
            logger.info("Đã tạo phân ca mẫu cho hôm nay.")

        logger.info("✅ Quét dữ liệu mồi thành công! Bỏ qua các dữ liệu đã tồn tại. Sẵn sàng khởi chạy.")

    except Exception as e:
        logger.error(f"❌ Lỗi khi Seed DB: {e}")
        db.rollback()
    finally:
        db.close()

if __name__ == "__main__":
    seed_database()