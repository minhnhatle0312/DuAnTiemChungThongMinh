"""
models.py
-----------------
Chứa các model SQLAlchemy chính cho hệ thống SVMS Pro:

- User: tài khoản đăng nhập (Admin, Bác sĩ, Lễ tân, Khách hàng)
- Patient: hồ sơ bệnh nhân (có thể trùng với User nếu role = CUSTOMER)
- Appointment: lịch hẹn tiêm / khám sàng lọc
- VaccinationHistory: lịch sử tiêm chủng
- OTPCode: mã OTP xác thực / quên mật khẩu
- AuditLog: log hoạt động hệ thống

Lưu ý:
- Kế thừa Base từ db_config.py
- Dùng kiểu Enum cho role, status để code rõ ràng hơn
"""

import enum
from datetime import datetime, date
from typing import Optional, List

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Date,
    Boolean,
    Enum,
    ForeignKey,
    Text,
    Index,
)
from sqlalchemy.orm import relationship, Mapped, mapped_column

from db_config import Base

# ============================================================
# 1. ENUMS CHO ROLE, STATUS, VACCINE, V.V.
# ============================================================


class UserRole(str, enum.Enum):
    ADMIN = "ADMIN"
    DOCTOR = "DOCTOR"
    NURSE = "NURSE"
    RECEPTIONIST = "RECEPTIONIST"
    CUSTOMER = "CUSTOMER"  # Bệnh nhân / khách hàng
    PATIENT = "Bệnh nhân"  # Cho khớp với UI nếu bạn dùng tiếng Việt


class AppointmentStatus(str, enum.Enum):
    PENDING = "PENDING"  # Đặt lịch nhưng chưa xác nhận
    CONFIRMED = "CONFIRMED"  # Đã xác nhận, chờ khám sàng lọc
    SCREENING = "SCREENING"  # Đang khám sàng lọc
    ELIGIBLE = "ELIGIBLE"  # Đủ điều kiện tiêm
    DELAYED = "DELAYED"  # Hoãn tiêm
    CONTRAINDICATED = "CONTRAINDICATED"  # Chống chỉ định
    COMPLETED = "COMPLETED"  # Đã tiêm xong
    CANCELED = "CANCELED"  # Hủy lịch


class OTPPurpose(str, enum.Enum):
    REGISTER = "REGISTER"
    LOGIN = "LOGIN"
    FORGOT_PASSWORD = "FORGOT_PASSWORD"


# ============================================================
# 2. MODEL USER
# ============================================================


class User(Base):
    """
    Bảng User: tài khoản đăng nhập hệ thống.

    - Một User có thể là:
        + ADMIN
        + DOCTOR
        + NURSE
        + RECEPTIONIST
        + CUSTOMER / Bệnh nhân
    """

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[str] = mapped_column(
        String(20), unique=True, index=True, nullable=False
    )
    email: Mapped[Optional[str]] = mapped_column(
        String(255), unique=True, index=True, nullable=True
    )

    # Mật khẩu đã hash (BCrypt, Argon2, v.v.)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole), default=UserRole.CUSTOMER, nullable=False
    )

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    is_superuser: Mapped[bool] = mapped_column(Boolean, default=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Quan hệ với Patient (nếu bạn muốn 1-1 giữa User & Patient)
    patient_profile: Mapped["Patient"] = relationship(
        "Patient",
        back_populates="user",
        uselist=False,
    )

    # Quan hệ với OTP
    otps: Mapped[List["OTPCode"]] = relationship(
        "OTPCode",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    # Quan hệ với AuditLog
    audit_logs: Mapped[List["AuditLog"]] = relationship(
        "AuditLog",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<User id={self.id} phone={self.phone_number} role={self.role}>"


# Index thêm cho phone_number
Index("ix_users_phone_number", User.phone_number)


# ============================================================
# 3. MODEL PATIENT
# ============================================================


class Patient(Base):
    """
    Bảng Patient: hồ sơ bệnh nhân.

    - Có thể liên kết với User (nếu bệnh nhân có tài khoản)
    - Lưu thông tin y khoa cơ bản: ngày sinh, nhóm máu, dị ứng, tiền sử bệnh
    """

    __tablename__ = "patients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Nếu bệnh nhân có tài khoản đăng nhập
    user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone_number: Mapped[Optional[str]] = mapped_column(
        String(20), nullable=True, index=True
    )

    dob: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    gender: Mapped[Optional[str]] = mapped_column(
        String(10), nullable=True
    )  # "Nam", "Nữ", "Khác"
    blood_type: Mapped[Optional[str]] = mapped_column(
        String(5), nullable=True
    )  # A, B, AB, O

    allergies: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )  # Dị ứng thuốc, thức ăn...
    medical_history: Mapped[Optional[str]] = mapped_column(
        Text, nullable=True
    )  # Tiền sử bệnh

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Quan hệ ngược với User
    user: Mapped[Optional[User]] = relationship(
        "User",
        back_populates="patient_profile",
    )

    # Quan hệ với Appointment
    appointments: Mapped[List["Appointment"]] = relationship(
        "Appointment",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    # Quan hệ với VaccinationHistory
    vaccination_history: Mapped[List["VaccinationHistory"]] = relationship(
        "VaccinationHistory",
        back_populates="patient",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Patient id={self.id} name={self.full_name}>"


Index("ix_patients_phone_number", Patient.phone_number)


# ============================================================
# 4. MODEL APPOINTMENT (LỊCH HẸN / HÀNG ĐỢI)
# ============================================================


class Appointment(Base):
    """
    Bảng Appointment: lịch hẹn tiêm chủng / khám sàng lọc.

    - Liên kết với Patient
    - Có trạng thái (CONFIRMED, SCREENING, COMPLETED, ...)
    - Lưu tên vắc-xin yêu cầu (vaccine_name) để khớp với UI
    """

    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    # Mã hiển thị như "APT-3001"
    code: Mapped[str] = mapped_column(String(50), unique=True, index=True)

    patient_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    # Tên vắc-xin yêu cầu (ví dụ: "6 trong 1 Hexaxim")
    vaccine_name: Mapped[str] = mapped_column(String(255), nullable=False)

    # Trạng thái lịch hẹn
    status: Mapped[AppointmentStatus] = mapped_column(
        Enum(AppointmentStatus),
        default=AppointmentStatus.CONFIRMED,
        nullable=False,
        index=True,
    )

    # Thời gian hẹn
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Thời gian bắt đầu khám sàng lọc
    screening_started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )

    # Thời gian hoàn tất (tiêm xong hoặc hủy)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    # Ghi chú lâm sàng từ bác sĩ (screening)
    clinical_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Kết luận sàng lọc cuối cùng (ELIGIBLE / DELAYED / CONTRAINDICATED)
    screening_result: Mapped[Optional[AppointmentStatus]] = mapped_column(
        Enum(AppointmentStatus),
        nullable=True,
    )

    # Sinh hiệu đo được
    vital_temp: Mapped[Optional[float]] = mapped_column()
    vital_weight: Mapped[Optional[float]] = mapped_column()

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Quan hệ với Patient
    patient: Mapped["Patient"] = relationship(
        "Patient",
        back_populates="appointments",
    )

    def __repr__(self) -> str:
        return f"<Appointment code={self.code} patient_id={self.patient_id} status={self.status}>"


Index("ix_appointments_status", Appointment.status)
Index("ix_appointments_patient_id_status", Appointment.patient_id, Appointment.status)


# ============================================================
# 5. MODEL VACCINATION HISTORY (LỊCH SỬ TIÊM)
# ============================================================


class VaccinationHistory(Base):
    """
    Bảng VaccinationHistory: lưu lịch sử tiêm chủng của bệnh nhân.

    - Mỗi record là 1 mũi tiêm đã thực hiện
    - Có thể liên kết với Appointment (nếu mũi tiêm đó đến từ lịch hẹn)
    """

    __tablename__ = "vaccination_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    patient_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    appointment_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("appointments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    vaccine_name: Mapped[str] = mapped_column(String(255), nullable=False)
    dose_number: Mapped[Optional[int]] = mapped_column(
        Integer, nullable=True
    )  # Mũi thứ mấy
    injected_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Quan hệ với Patient
    patient: Mapped["Patient"] = relationship(
        "Patient",
        back_populates="vaccination_history",
    )

    # Quan hệ với Appointment (nếu có)
    appointment: Mapped[Optional["Appointment"]] = relationship(
        "Appointment",
        lazy="joined",
    )

    def __repr__(self) -> str:
        return f"<VaccinationHistory id={self.id} patient_id={self.patient_id} vaccine={self.vaccine_name}>"


Index("ix_vaccination_history_patient_id", VaccinationHistory.patient_id)


# ============================================================
# 6. MODEL OTP CODE (XÁC THỰC / QUÊN MẬT KHẨU)
# ============================================================


class OTPCode(Base):
    """
    Bảng OTPCode: lưu mã OTP gửi cho người dùng.

    - Dùng cho:
        + Đăng ký
        + Đăng nhập 2FA (nếu muốn)
        + Quên mật khẩu
    """

    __tablename__ = "otp_codes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    phone_number: Mapped[str] = mapped_column(String(20), index=True, nullable=False)

    code: Mapped[str] = mapped_column(String(10), nullable=False)
    purpose: Mapped[OTPPurpose] = mapped_column(Enum(OTPPurpose), nullable=False)

    is_used: Mapped[bool] = mapped_column(Boolean, default=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Quan hệ với User
    user: Mapped[Optional[User]] = relationship(
        "User",
        back_populates="otps",
    )

    def __repr__(self) -> str:
        return f"<OTPCode phone={self.phone_number} purpose={self.purpose} used={self.is_used}>"


Index("ix_otp_codes_phone_purpose", OTPCode.phone_number, OTPCode.purpose)


# ============================================================
# 7. MODEL AUDIT LOG (THEO DÕI HOẠT ĐỘNG)
# ============================================================


class AuditLog(Base):
    """
    Bảng AuditLog: ghi lại các hành động quan trọng trong hệ thống.

    Ví dụ:
    - User đăng nhập
    - User đăng ký
    - Admin tạo tài khoản bác sĩ
    - Bác sĩ chốt hồ sơ sàng lọc
    - Lễ tân hủy lịch hẹn
    """

    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)

    user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    action: Mapped[str] = mapped_column(
        String(255), nullable=False
    )  # "LOGIN_SUCCESS", "CREATE_APPOINTMENT", ...
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    ip_address: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    user_agent: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Quan hệ với User
    user: Mapped[Optional[User]] = relationship(
        "User",
        back_populates="audit_logs",
    )

    def __repr__(self) -> str:
        return f"<AuditLog id={self.id} user_id={self.user_id} action={self.action}>"


# ============================================================
# 8. MODEL INVENTORY (KHO VẮC XIN VÀ VẬT TƯ)
# ============================================================


class InventoryItem(Base):
    """
    Bảng InventoryItem: danh mục vật tư/vắc xin trong kho.

    - Vaccine, syringes, alcohol swabs, etc.
    """

    __tablename__ = "inventory_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # "Vaccine", "Medical Supply", etc.
    unit: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # "Vial", "Box", "Piece", etc.
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    min_stock: Mapped[int] = mapped_column(Integer, default=0)
    max_stock: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Quan hệ với InventoryBatch
    batches: Mapped[List["InventoryBatch"]] = relationship(
        "InventoryBatch",
        back_populates="item",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<InventoryItem id={self.id} name={self.name} category={self.category}>"


class InventoryBatch(Base):
    """
    Bảng InventoryBatch: lô nhập kho của từng item.

    - Mỗi lô có hạn sử dụng, số lượng, giá nhập, etc.
    """

    __tablename__ = "inventory_batches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    item_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("inventory_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    batch_number: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    manufacturer: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    expiry_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    initial_quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    current_quantity: Mapped[int] = mapped_column(Integer, nullable=False)

    unit_cost: Mapped[Optional[float]] = mapped_column(nullable=True)
    supplier: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)

    imported_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Quan hệ với InventoryItem
    item: Mapped["InventoryItem"] = relationship(
        "InventoryItem",
        back_populates="batches",
    )

    def __repr__(self) -> str:
        return f"<InventoryBatch id={self.id} batch={self.batch_number} qty={self.current_quantity}>"


Index("ix_inventory_batches_expiry", InventoryBatch.expiry_date)
Index(
    "ix_inventory_batches_item_batch",
    InventoryBatch.item_id,
    InventoryBatch.batch_number,
)


# ============================================================
# 9. MODEL STAFF SHIFT (CA LÀM VIỆC)
# ============================================================


class StaffShift(Base):
    """
    Bảng StaffShift: phân công ca làm việc cho nhân viên.
    """

    __tablename__ = "staff_shifts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    staff_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    shift_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    shift_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # "morning", "afternoon", "night"
    role: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # "doctor", "nurse", "receptionist"

    start_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    end_time: Mapped[datetime] = mapped_column(DateTime, nullable=False)

    status: Mapped[str] = mapped_column(
        String(50), default="scheduled"
    )  # "scheduled", "active", "completed", "absent"
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Quan hệ với User (staff)
    staff: Mapped["User"] = relationship(
        "User",
        backref="staff_shifts",
    )

    def __repr__(self) -> str:
        return f"<StaffShift id={self.id} staff_id={self.staff_id} date={self.shift_date} type={self.shift_type}>"


Index("ix_staff_shifts_date_type", StaffShift.shift_date, StaffShift.shift_type)
Index("ix_staff_shifts_staff_date", StaffShift.staff_id, StaffShift.shift_date)


# ============================================================
# 10. MODEL QUEUE (HÀNG ĐỢI TIÊM)
# ============================================================


class Queue(Base):
    """
    Bảng Queue: quản lý hàng đợi tiêm chủng.
    """

    __tablename__ = "queue"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    queue_number: Mapped[str] = mapped_column(
        String(20), unique=True, index=True
    )  # "A001", "B005", etc.

    appointment_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("appointments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    priority: Mapped[int] = mapped_column(
        Integer, default=0
    )  # 0=normal, 1=urgent, 2=emergency
    status: Mapped[str] = mapped_column(
        String(50), default="waiting"
    )  # "waiting", "called", "in-progress", "completed", "cancelled"

    called_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    started_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    station: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )  # "Station 1", "Station 2", etc.
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Quan hệ với Appointment
    appointment: Mapped["Appointment"] = relationship(
        "Appointment",
        backref="queue_entries",
    )

    def __repr__(self) -> str:
        return f"<Queue id={self.id} number={self.queue_number} status={self.status}>"


Index("ix_queue_status", Queue.status)
Index("ix_queue_appointment", Queue.appointment_id)


# ============================================================
# 11. MODEL BILLING / INVOICE (HÓA ĐƠN)
# ============================================================


class Invoice(Base):
    """
    Bảng Invoice: hóa đơn thanh toán dịch vụ tiêm chủng.
    """

    __tablename__ = "invoices"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_number: Mapped[str] = mapped_column(
        String(50), unique=True, index=True
    )  # "INV-2026-0001"

    appointment_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("appointments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    patient_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("patients.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    total_amount: Mapped[float] = mapped_column(nullable=False)
    paid_amount: Mapped[float] = mapped_column(default=0.0)
    discount_amount: Mapped[float] = mapped_column(default=0.0)

    status: Mapped[str] = mapped_column(
        String(50), default="pending"
    )  # "pending", "paid", "cancelled", "refunded"
    payment_method: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )  # "cash", "card", "transfer", etc.

    issued_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    paid_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)
    due_date: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)

    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    # Quan hệ với Patient
    patient: Mapped["Patient"] = relationship(
        "Patient",
        backref="invoices",
    )

    # Quan hệ với Appointment
    appointment: Mapped[Optional["Appointment"]] = relationship(
        "Appointment",
        backref="invoices",
    )

    # Quan hệ với InvoiceItem
    items: Mapped[List["InvoiceItem"]] = relationship(
        "InvoiceItem",
        back_populates="invoice",
        cascade="all, delete-orphan",
    )

    def __repr__(self) -> str:
        return f"<Invoice id={self.id} number={self.invoice_number} amount={self.total_amount} status={self.status}>"


class InvoiceItem(Base):
    """
    Bảng InvoiceItem: chi tiết các dịch vụ trong hóa đơn.
    """

    __tablename__ = "invoice_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    invoice_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("invoices.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    item_name: Mapped[str] = mapped_column(String(255), nullable=False)
    item_type: Mapped[str] = mapped_column(
        String(100), nullable=False
    )  # "vaccine", "consultation", "service"
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    unit_price: Mapped[float] = mapped_column(nullable=False)
    total_price: Mapped[float] = mapped_column(nullable=False)

    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Quan hệ với Invoice
    invoice: Mapped["Invoice"] = relationship(
        "Invoice",
        back_populates="items",
    )

    def __repr__(self) -> str:
        return (
            f"<InvoiceItem id={self.id} name={self.item_name} price={self.total_price}>"
        )


Index("ix_invoices_status", Invoice.status)
Index("ix_invoices_patient", Invoice.patient_id)


# ============================================================
# 12. MODEL CHATBOT CONVERSATION (CHATBOT)
# ============================================================


class ChatbotConversation(Base):
    """
    Bảng ChatbotConversation: lưu trữ các cuộc hội thoại với chatbot.
    """

    __tablename__ = "chatbot_conversations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    session_id: Mapped[str] = mapped_column(
        String(100), index=True
    )  # Unique session identifier

    user_id: Mapped[Optional[int]] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    user_message: Mapped[str] = mapped_column(Text, nullable=False)
    bot_response: Mapped[str] = mapped_column(Text, nullable=False)

    intent: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )  # Detected intent
    confidence: Mapped[Optional[float]] = mapped_column(
        nullable=True
    )  # AI confidence score

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Quan hệ với User
    user: Mapped[Optional["User"]] = relationship(
        "User",
        backref="chatbot_conversations",
    )

    def __repr__(self) -> str:
        return f"<ChatbotConversation id={self.id} session={self.session_id} intent={self.intent}>"


Index("ix_chatbot_conversations_session", ChatbotConversation.session_id)
Index("ix_chatbot_conversations_user", ChatbotConversation.user_id)
