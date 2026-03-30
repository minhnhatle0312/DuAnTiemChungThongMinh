from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, DateTime, Date, ForeignKey, Enum as SQLEnum, Boolean, Text
from sqlalchemy.orm import relationship
import enum

# QUAN TRỌNG NHẤT: Import Base từ file db_config.py
from database.db_config import Base

# ==========================================
# CÁC ENUM (RÀNG BUỘC TRẠNG THÁI NGHIỆP VỤ)
# ==========================================
class UserRole(enum.Enum):
    ADMIN = "ADMIN"
    DOCTOR = "DOCTOR"
    NURSE = "NURSE"
    RECEPTIONIST = "RECEPTIONIST"
    CUSTOMER = "CUSTOMER"

class AppointmentStatus(enum.Enum):
    PENDING_PAYMENT = "PENDING_PAYMENT"
    CONFIRMED = "CONFIRMED"
    SCREENING = "SCREENING"
    WAITING_INJECTION = "WAITING_INJECTION"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"

class ScreeningResult(enum.Enum):
    ELIGIBLE = "Đủ điều kiện tiêm"
    DELAYED = "Tạm hoãn"
    CONTRAINDICATED = "Chống chỉ định (Hủy)"

# ==========================================
# 1. PHÂN HỆ NGƯỜI DÙNG & TRUNG TÂM
# ==========================================
class VaccinationCenter(Base):
    __tablename__ = 'vaccination_centers'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    address = Column(String(255), nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    phone = Column(String(50), nullable=True)
    email = Column(String(100), nullable=True)
    capacity_per_day = Column(Integer, default=100)
    operating_hours = Column(String(100), default="7:00 - 18:00")
    is_active = Column(Boolean, default=True)

class User(Base):
    __tablename__ = 'users'
    id = Column(Integer, primary_key=True, autoincrement=True)
    phone_number = Column(String(20), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=True) 
    role = Column(SQLEnum(UserRole), default=UserRole.CUSTOMER)
    avatar_url = Column(String(255), nullable=True)
    center_id = Column(Integer, ForeignKey('vaccination_centers.id'), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    center = relationship("VaccinationCenter")
    patient_profile = relationship("PatientProfile", back_populates="user", uselist=False)

class PatientProfile(Base):
    __tablename__ = 'patient_profiles'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    dob = Column(Date, nullable=False)
    gender = Column(String(10), nullable=False)
    blood_type = Column(String(5), nullable=True)
    medical_history = Column(Text, nullable=True)
    allergies = Column(Text, nullable=True)
    
    user = relationship("User", back_populates="patient_profile")

# ==========================================
# 2. PHÂN HỆ VẮC XIN & KHO (INVENTORY)
# ==========================================
class VaccineCategory(Base):
    __tablename__ = 'vaccine_categories'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    min_age_months = Column(Integer, default=0)
    max_age_months = Column(Integer, default=1200)
    priority_level = Column(Integer, default=1)

class VaccineCatalog(Base):
    __tablename__ = 'vaccine_catalog'
    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False)
    category_id = Column(Integer, ForeignKey('vaccine_categories.id'))
    description = Column(Text, nullable=True)
    manufacturer = Column(String(100), nullable=True)
    country_of_origin = Column(String(50), nullable=True)
    price = Column(Float, nullable=False)
    doses_required = Column(Integer, default=1)
    
    category = relationship("VaccineCategory")

class VaccineBatch(Base):
    __tablename__ = 'vaccine_batches'
    id = Column(Integer, primary_key=True, autoincrement=True)
    vaccine_id = Column(Integer, ForeignKey('vaccine_catalog.id'), nullable=False)
    center_id = Column(Integer, ForeignKey('vaccination_centers.id'), nullable=False)
    batch_number = Column(String(50), nullable=False, index=True)
    manufacture_date = Column(Date, nullable=False)
    expiry_date = Column(Date, nullable=False)
    total_stock = Column(Integer, nullable=False)
    available_stock = Column(Integer, nullable=False)
    min_stock_level = Column(Integer, default=10)
    status = Column(String(50), default="active")
    
    vaccine = relationship("VaccineCatalog")
    center = relationship("VaccinationCenter")

# ==========================================
# 3. PHÂN HỆ LỊCH HẸN & THANH TOÁN
# ==========================================
class Appointment(Base):
    __tablename__ = 'appointments'
    id = Column(String(50), primary_key=True)
    patient_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    center_id = Column(Integer, ForeignKey('vaccination_centers.id'), nullable=False)
    vaccine_id = Column(Integer, ForeignKey('vaccine_catalog.id'), nullable=False)
    scheduled_datetime = Column(DateTime, nullable=False)
    queue_number = Column(String(20), nullable=True)
    status = Column(SQLEnum(AppointmentStatus), default=AppointmentStatus.PENDING_PAYMENT)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    patient = relationship("User", foreign_keys=[patient_id])
    center = relationship("VaccinationCenter")
    vaccine = relationship("VaccineCatalog")
    payment = relationship("Payment", back_populates="appointment", uselist=False)
    clinical_record = relationship("ClinicalRecord", back_populates="appointment", uselist=False)

class Payment(Base):
    __tablename__ = 'payments'
    id = Column(Integer, primary_key=True, autoincrement=True)
    appointment_id = Column(String(50), ForeignKey('appointments.id'), nullable=False)
    amount = Column(Float, nullable=False)
    payment_method = Column(String(50)) 
    transaction_ref = Column(String(100), nullable=True)
    status = Column(String(50), default="completed")
    paid_at = Column(DateTime, default=datetime.utcnow)
    invoice_url = Column(String(255), nullable=True)
    
    appointment = relationship("Appointment", back_populates="payment")

class ClinicalRecord(Base):
    __tablename__ = 'clinical_records'
    id = Column(Integer, primary_key=True, autoincrement=True)
    appointment_id = Column(String(50), ForeignKey('appointments.id'), nullable=False)
    doctor_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    body_temperature = Column(Float, nullable=True)
    weight = Column(Float, nullable=True)
    screening_result = Column(SQLEnum(ScreeningResult), nullable=True)
    doctor_notes = Column(Text, nullable=True)
    nurse_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    batch_injected_id = Column(Integer, ForeignKey('vaccine_batches.id'), nullable=True)
    injection_site = Column(String(100), nullable=True)
    injected_at = Column(DateTime, nullable=True)
    post_injection_reactions = Column(Text, nullable=True)
    
    appointment = relationship("Appointment", back_populates="clinical_record")

# ==========================================
# 4. PHÂN HỆ CA LÀM VIỆC, THÔNG BÁO & BÁO CÁO
# ==========================================
class Shift(Base):
    __tablename__ = 'shifts'
    id = Column(Integer, primary_key=True, autoincrement=True)
    center_id = Column(Integer, ForeignKey('vaccination_centers.id'), nullable=False)
    name = Column(String(100), nullable=False)
    start_time = Column(String(20), nullable=False)
    end_time = Column(String(20), nullable=False)
    max_staff = Column(Integer, default=5)

class StaffSchedule(Base):
    __tablename__ = 'staff_schedules'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    shift_id = Column(Integer, ForeignKey('shifts.id'), nullable=False)
    date = Column(Date, nullable=False)
    
    # === BỔ SUNG 2 CỘT MỚI ===
    check_in_status = Column(String(50), default="OK") # Trạng thái: OK hoặc Vắng
    kpi_score = Column(Integer, default=0)             # Điểm KPI tính lương
    # =========================
    
    status = Column(String(50), default="scheduled")
    
    # Móc nối Relationship để lấy tên nhân viên và tên ca trực dễ dàng
    user = relationship("User")
    shift = relationship("Shift")

class Notification(Base):
    __tablename__ = 'notifications'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    type = Column(String(50), default="info")
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class SystemSetting(Base):
    __tablename__ = 'system_settings'
    id = Column(Integer, primary_key=True, autoincrement=True)
    system_name = Column(String(150), nullable=False)
    admin_email = Column(String(150), nullable=False)
    hotline = Column(String(50), nullable=True)
    email_notify = Column(Boolean, default=True)
    sms_notify = Column(Boolean, default=False)
    token_expire_hours = Column(Integer, default=24)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class ChatMessage(Base):
    __tablename__ = 'chat_messages'
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    message = Column(Text, nullable=False)
    reply = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class InventoryAlert(Base):
    __tablename__ = 'inventory_alerts'
    id = Column(Integer, primary_key=True, autoincrement=True)
    center_id = Column(Integer, ForeignKey('vaccination_centers.id'), nullable=False)
    vaccine_id = Column(Integer, ForeignKey('vaccine_catalog.id'), nullable=False)
    alert_type = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    is_resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class RevenueReport(Base):
    __tablename__ = 'revenue_reports'
    id = Column(Integer, primary_key=True, autoincrement=True)
    center_id = Column(Integer, ForeignKey('vaccination_centers.id'), nullable=True)
    month = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)
    total_revenue = Column(Float, default=0.0)
    total_appointments = Column(Integer, default=0)
    total_vaccines = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    center = relationship("VaccinationCenter")