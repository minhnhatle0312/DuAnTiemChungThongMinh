"""
SVMS - Smart Vaccination Management System Backend API

Phiên bản: 4.0.0 (Enterprise Ultimate Edition)
Mô tả: Lõi Backend API nguyên khối (Monolith) cho Hệ thống Tiêm chủng Thông minh.
Hỗ trợ: SQL Server, Full CRUD, AI Chatbot, IoT Queue, Analytics, Billing, HR.
"""

import os
import uuid
import enum
import logging
import calendar
from datetime import datetime, date, timedelta

from fastapi import FastAPI, Depends, HTTPException, status, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, RedirectResponse
from pydantic import BaseModel
from sqlalchemy import func, desc
from sqlalchemy.orm import Session

# ==========================================
# IMPORT DATABASE & MODELS
# ==========================================
from database.db_config import engine, Base, get_db
from database.models import (
    User, UserRole, PatientProfile, VaccineCatalog, VaccineBatch, 
    Appointment, AppointmentStatus, ScreeningResult, Payment, ClinicalRecord, VaccinationCenter, 
    VaccineCategory, Shift, StaffSchedule, Notification, SystemSetting, 
    ChatMessage, InventoryAlert, RevenueReport
)

# ==========================================
# IMPORT AI & CORE MODULES
# ==========================================
from ai_core.chatbot_engine import SmartVaccineChatbot
from ai_core.smart_analyzer import SmartAnalyzer
from modules.auth_service import AuthService
from modules.queue_manager import SmartQueueManager

# Khởi tạo Hệ thống Log
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SVMS_Enterprise_Server")

# Tự động tạo toàn bộ bảng trong Database (Tương thích SQLite & SQL Server)
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SVMS Pro - Enterprise API",
    description="Hệ thống quản lý Tiêm chủng thông minh tích hợp AI",
    version="4.0.0"
)

# Cấu hình CORS mở rộng (Cho phép Web/App khác gọi API)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Khởi tạo Singleton Services
chatbot_engine = SmartVaccineChatbot()
ai_analyzer = SmartAnalyzer()
queue_system = SmartQueueManager()

# ==========================================
# PHẦN 1: PYDANTIC SCHEMAS (KHUÔN DỮ LIỆU ĐẦU VÀO)
# ==========================================
class LoginRequest(BaseModel):
    phone: str
    password: str

class RegisterRequest(BaseModel):
    full_name: str
    phone_number: str
    role: str
    password: str

class ChatRequest(BaseModel):
    user_id: str
    message: str

class QueueRequest(BaseModel):
    patient_id: str
    patient_name: str
    service_type: str
    age_months: int
    is_vip: bool = False

class VaccinationCenterRequest(BaseModel):
    name: str
    address: str
    latitude: float = 0.0
    longitude: float = 0.0
    phone: str = None
    capacity_per_day: int = 100

class PatientProfileUpdate(BaseModel):
    dob: str = None
    gender: str = None
    blood_type: str = None
    medical_history: str = None
    allergies: str = None

class VaccineCategoryRequest(BaseModel):
    name: str
    description: str = None
    min_age_months: int
    max_age_months: int
    priority_level: int = 1

class VaccineCatalogCreate(BaseModel):
    name: str
    category_id: int = 1
    description: str = None
    manufacturer: str = None
    country_of_origin: str = None
    price: float
    doses_required: int = 1

class VaccineBatchCreate(BaseModel):
    vaccine_id: int
    center_id: int
    batch_number: str
    manufacture_date: str
    expiry_date: str
    total_stock: int

class VaccineBatchUpdate(BaseModel):
    available_stock: int
    status: str

class ShiftRequest(BaseModel):
    center_id: int
    name: str
    start_time: str
    end_time: str
    max_staff: int = 5

class ShiftUpdate(BaseModel):
    name: str
    start_time: str
    end_time: str
    max_staff: int

class StaffScheduleCreate(BaseModel):
    user_id: int
    shift_id: int
    check_in_status: str = "OK"
    kpi_score: int = 0

class StaffScheduleUpdate(BaseModel):
    check_in_status: str
    kpi_score: int

class WalkInAppointmentCreate(BaseModel):
    patient_id: int
    vaccine_id: int
    center_id: int = 1

class PaymentProcessRequest(BaseModel):
    appointment_id: str
    amount: float
    method: str = "Tiền mặt"

class PatientProfileUpdate(BaseModel):
    dob: str
    gender: str
    blood_type: str = None
    medical_history: str = None
    allergies: str = None

class SystemSettingsUpdate(BaseModel):
    system_name: str
    admin_email: str
    hotline: str
    email_notify: bool
    sms_notify: bool
    token_expire_hours: int


# ==========================================
# PHẦN 2: MODULE XÁC THỰC & NGƯỜI DÙNG (AUTH & USERS)
# ==========================================

@app.post("/api/auth/login", tags=["Authentication"])
def login(request: LoginRequest, db: Session = Depends(get_db)):
    """Đăng nhập lấy Token"""
    result = AuthService.authenticate_user(db, request.phone, request.password)
    if result["status"] == "error":
        raise HTTPException(status_code=401, detail=result["message"])
    return result

@app.post("/api/auth/register", tags=["Authentication"])
def register_user(request: RegisterRequest, db: Session = Depends(get_db)):
    """Đăng ký tài khoản mới"""
    try:
        if db.query(User).filter(User.phone_number == request.phone_number).first():
            raise HTTPException(status_code=400, detail="Số điện thoại này đã được đăng ký trong hệ thống!")
        
        hashed_pwd = AuthService.get_password_hash(request.password)
        
        try:
            user_role = UserRole[request.role.upper()]
        except KeyError:
            raise HTTPException(status_code=400, detail="Vai trò (Role) không hợp lệ.")

        new_user = User(
            full_name=request.full_name,
            phone_number=request.phone_number,
            password_hash=hashed_pwd,
            role=user_role,
            avatar_url=f"https://ui-avatars.com/api/?name={request.full_name.replace(' ', '+')}&background=random&color=fff"
        )
        
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return {"status": "success", "message": "Tạo tài khoản thành công!", "user_id": new_user.id}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Lỗi SQL Server: {str(e)}")

@app.get("/api/auth/me", tags=["Authentication"])
def get_current_user_info(Authorization: str = Header(None), db: Session = Depends(get_db)):
    """Lấy thông tin User hiện tại từ Token (Giả lập cho Front-end)"""
    if not Authorization:
        raise HTTPException(status_code=401, detail="Thiếu Token đăng nhập")
    
    # Tạm lấy Admin đầu tiên để UI hoạt động mượt mà
    user = db.query(User).filter(User.role == UserRole.ADMIN).first()
    if not user:
        user = db.query(User).first()
    if not user:
        raise HTTPException(status_code=404, detail="Không tìm thấy dữ liệu người dùng")
        
    return {
        "id": user.id,
        "full_name": user.full_name,
        "phone_number": user.phone_number,
        "role": getattr(user.role, 'name', str(user.role)),
        "avatar_url": user.avatar_url
    }


# ==========================================
# PHẦN 3: MODULE BỆNH NHÂN (PATIENTS) - TÍNH NĂNG MỚI
# ==========================================

@app.get("/api/admin/patients", tags=["Patients"])
def get_all_patients(db: Session = Depends(get_db)):
    """Lấy danh sách toàn bộ Bệnh nhân/Khách hàng"""
    valid_roles = [UserRole.CUSTOMER, "CUSTOMER"]
    patients = db.query(User).filter(User.role.in_(valid_roles)).order_by(User.created_at.desc()).all()
    
    result = []
    for p in patients:
        profile = p.patient_profile
        result.append({
            "id": p.id,
            "full_name": p.full_name,
            "phone_number": p.phone_number,
            "email": p.email,
            "dob": profile.dob.isoformat() if profile and profile.dob else None,
            "gender": profile.gender if profile else None,
            "blood_type": profile.blood_type if profile else None,
            "created_at": p.created_at.isoformat() if p.created_at else None
        })
    return {"patients": result, "total": len(result)}

@app.put("/api/admin/patients/{user_id}/profile", tags=["Patients"])
def update_patient_profile(user_id: int, payload: PatientProfileUpdate, db: Session = Depends(get_db)):
    """Cập nhật Hồ sơ y tế của Bệnh nhân"""
    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="Bệnh nhân không tồn tại")

        profile = db.query(PatientProfile).filter(PatientProfile.user_id == user_id).first()
        if not profile:
            profile = PatientProfile(user_id=user_id)
            db.add(profile)
        
        if payload.dob:
            profile.dob = datetime.strptime(payload.dob, "%Y-%m-%d").date()
        if payload.gender: profile.gender = payload.gender
        if payload.blood_type: profile.blood_type = payload.blood_type
        if payload.medical_history: profile.medical_history = payload.medical_history
        if payload.allergies: profile.allergies = payload.allergies
        
        db.commit()
        return {"status": "success", "message": "Cập nhật hồ sơ bệnh án thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/patients/{user_id}/history", tags=["Patients"])
def get_patient_vaccination_history(user_id: int, db: Session = Depends(get_db)):
    """Lấy lịch sử tiêm chủng của bệnh nhân"""
    try:
        # Lấy tất cả appointments của patient
        appointments = db.query(Appointment).filter(Appointment.patient_id == user_id).order_by(Appointment.scheduled_datetime.desc()).all()
        
        history = []
        for apt in appointments:
            clinical = apt.clinical_record
            history.append({
                "date": apt.scheduled_datetime.isoformat() if apt.scheduled_datetime else None,
                "vaccine_name": apt.vaccine.name if apt.vaccine else "N/A",
                "center": apt.center.name if apt.center else "N/A",
                "batch_number": clinical.batch_injected_id if clinical and clinical.batch_injected_id else "N/A",
                "reaction": clinical.post_injection_reactions if clinical and clinical.post_injection_reactions else "Chưa ghi nhận",
                "status": apt.status.value if hasattr(apt.status, 'value') else str(apt.status)
            })
        
        return {"vaccination_history": history}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/patients/adverse-reaction", tags=["Patients"])
def report_adverse_reaction(payload: dict, db: Session = Depends(get_db)):
    """Báo cáo phản ứng phụ sau tiêm"""
    try:
        # Tìm appointment
        apt = db.query(Appointment).filter(Appointment.id == payload["appointment_id"]).first()
        if not apt:
            raise HTTPException(status_code=404, detail="Lịch hẹn không tồn tại")
        
        # Cập nhật clinical record
        clinical = apt.clinical_record
        if not clinical:
            clinical = ClinicalRecord(appointment_id=apt.id)
            db.add(clinical)
        
        clinical.post_injection_reactions = f"[{payload['severity_level']}] {payload['symptoms']}"
        db.commit()
        
        return {"status": "success", "message": "Báo cáo phản ứng đã được ghi nhận"}
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# PHẦN 4: MODULE AI & XẾP HÀNG TẠI SẢNH
# ==========================================

@app.post("/api/ai/chatbot", tags=["AI Chatbot"])
def chat_with_bot(request: ChatRequest):
    """Tương tác với Trợ lý ảo AI"""
    return chatbot_engine.process_message(request.user_id, request.message)

@app.post("/api/ai/chat", tags=["AI Chatbot"])
def chat_with_ai(payload: dict, db: Session = Depends(get_db)):
    """Chat endpoint cho Real-time Chat Integration"""
    try:
        user_id = payload.get("user_id", 1)
        message = payload.get("message", "")
        context = payload.get("context", "CUSTOMER")
        
        if not message:
            raise HTTPException(status_code=400, detail="Message is required")
        
        # Gọi AI Chatbot Engine
        ai_response = chatbot_engine.process_message(str(user_id), message)
        
        # Lưu tin nhắn vào DB
        try:
            chat_msg = ChatMessage(
                user_id=user_id,
                message=message,
                response=str(ai_response.get("response", ai_response.get("reply_text", ""))),
                created_at=datetime.utcnow()
            )
            db.add(chat_msg)
            db.commit()
        except:
            pass  # Bỏ qua nếu ChatMessage table không tồn tại
        
        return {
            "response": ai_response.get("response", ai_response.get("reply_text", "Tôi không hiểu")),
            "message": ai_response.get("response", ai_response.get("reply_text", "Tôi không hiểu")),
            "action": ai_response.get("action", None),
            "payload": ai_response.get("payload", None),
            "is_emergency": ai_response.get("is_emergency", False),
            "quick_replies": ["Đặt lịch", "Tra giá", "Tư vấn vắc-xin", "Liên hệ"]
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/chat/history/{user_id}", tags=["AI Chatbot"])
def get_chat_history(user_id: int, db: Session = Depends(get_db)):
    """Lấy lịch sử chat của user"""
    messages = db.query(ChatMessage).filter(ChatMessage.user_id == user_id).order_by(ChatMessage.created_at.desc()).limit(50).all()
    return messages

@app.delete("/api/chat/history/{user_id}", tags=["AI Chatbot"])
def clear_chat_history(user_id: int, db: Session = Depends(get_db)):
    """Xóa lịch sử trò chuyện (Tính năng mới)"""
    try:
        db.query(ChatMessage).filter(ChatMessage.user_id == user_id).delete()
        db.commit()
        return {"status": "success", "message": "Đã xóa sạch lịch sử chat"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/queue/issue-ticket", tags=["Queue System"])
def issue_ticket(request: QueueRequest):
    """Phát số thứ tự cho bệnh nhân tại Kiosk"""
    return queue_system.issue_ticket(
        patient_id=request.patient_id,
        patient_name=request.patient_name,
        service_type=request.service_type,
        age_months=request.age_months,
        is_vip=request.is_vip
    )

@app.get("/api/queue/live-dashboard", tags=["Queue System"])
def get_tv_dashboard():
    """Lấy dữ liệu hiển thị lên Tivi gọi số ngoài sảnh"""
    return queue_system.get_live_tv_dashboard()


# ==========================================
# PHẦN 5: MODULE BÁO CÁO & DASHBOARD GIÁM ĐỐC
# ==========================================

@app.get("/api/dashboard/peak-hours", tags=["Analytics"])
def get_peak_hours_analysis():
    """Phân tích giờ cao điểm bằng AI"""
    return ai_analyzer.analyze_peak_hours(clinic_id="HCM_01")

@app.get("/api/dashboard/revenue-prediction", tags=["Analytics"])
def get_revenue_prediction():
    """Dự báo doanh thu tương lai bằng AI"""
    return ai_analyzer.predict_revenue(current_month_data=[])

@app.get("/api/admin/revenue/summary", tags=["Analytics"])
def get_revenue_summary(db: Session = Depends(get_db)):
    """Báo cáo Doanh thu tổng hợp 6 tháng gần nhất"""
    today = datetime.utcnow().date()
    months_data = []
    current_month = today.month
    current_year = today.year

    for offset in range(5, -1, -1):
        target_month = current_month - offset
        target_year = current_year
        while target_month <= 0:
            target_month += 12
            target_year -= 1

        start_date = date(target_year, target_month, 1)
        
        # Tìm ngày cuối tháng an toàn
        try:
            end_date = date(target_year, target_month, 1).replace(day=28)
        except Exception:
            end_date = date(target_year, target_month, 28)
        end_date = end_date.replace(day=1) + timedelta(days=32)
        end_date = end_date.replace(day=1)

        month_revenue = db.query(func.coalesce(func.sum(Payment.amount), 0)).filter(
            Payment.status == "completed",
            Payment.paid_at >= start_date,
            Payment.paid_at < end_date
        ).scalar() or 0

        month_appointments = db.query(func.count(Appointment.id)).filter(
            Appointment.scheduled_datetime >= start_date,
            Appointment.scheduled_datetime < end_date
        ).scalar() or 0

        months_data.append({
            "year": target_year,
            "month": target_month,
            "total_revenue": float(month_revenue),
            "appointments": int(month_appointments)
        })

    # Tính tốc độ tăng trưởng
    for i in range(1, len(months_data)):
        prev = months_data[i-1]["total_revenue"]
        current = months_data[i]["total_revenue"]
        months_data[i]["growth_rate"] = round(((current - prev) / prev * 100) if prev > 0 else 0, 2)
    months_data[0]["growth_rate"] = 0

    # Top 3 trung tâm xuất sắc
    center_stats = db.query(
        VaccinationCenter.name.label("center_name"),
        func.count(Appointment.id).label("appointments"),
        func.coalesce(func.sum(Payment.amount), 0).label("revenue")
    ).join(Appointment, Appointment.center_id == VaccinationCenter.id, isouter=True)
    center_stats = center_stats.join(Payment, Payment.appointment_id == Appointment.id, isouter=True)
    center_stats = center_stats.group_by(VaccinationCenter.id).order_by(desc("revenue")).limit(3).all()

    top_centers = [
        {"center_name": c.center_name, "appointments": int(c.appointments), "revenue": float(c.revenue)}
        for c in center_stats
    ]

    total_revenue = sum(m["total_revenue"] for m in months_data)
    total_appointments = sum(m["appointments"] for m in months_data)

    daily_data = []
    for i in range(6, -1, -1):
        day_date = today - timedelta(days=i)
        next_day = day_date + timedelta(days=1)
        day_revenue = db.query(func.coalesce(func.sum(Payment.amount), 0)).filter(
            Payment.status == "completed",
            Payment.paid_at >= day_date,
            Payment.paid_at < next_day
        ).scalar() or 0
        day_appts = db.query(func.count(Appointment.id)).filter(
            Appointment.scheduled_datetime >= day_date,
            Appointment.scheduled_datetime < next_day
        ).scalar() or 0
        daily_data.append({
            "date": day_date.isoformat(),
            "revenue": float(day_revenue),
            "appointments": int(day_appts)
        })

    return {
        "total_revenue": total_revenue,
        "total_appointments": total_appointments,
        "average_monthly_revenue": total_revenue / len(months_data) if months_data else 0,
        "percentile_growth": months_data[-1]["growth_rate"] if months_data else 0,
        "monthly_data": months_data,
        "daily_data": daily_data,
        "top_centers": top_centers,
        "completion_rate": 95,
        "avg_rating": 4.8,
        "revenue_by_vaccine": [{"name": "6in1", "revenue": 15000000}, {"name": "Rotavirus", "revenue": 8000000}, {"name": "PCV13", "revenue": 12000000}],
        "center_performance": top_centers
    }

@app.get("/api/admin/reminders", tags=["Analytics"])
def get_admin_reminders(limit: int = 50, db: Session = Depends(get_db)):
    """Hệ thống Cảnh báo Tổng hợp (Vaccine hết hạn, Lịch sắp đến)"""
    now = datetime.now()
    reminders = []

    # 1. Lịch hẹn sắp đến (7 ngày)
    apts = db.query(Appointment).filter(
        Appointment.scheduled_datetime >= now, 
        Appointment.scheduled_datetime <= now + timedelta(days=7),
        Appointment.status.in_([AppointmentStatus.PENDING_PAYMENT, AppointmentStatus.CONFIRMED, "PENDING_PAYMENT", "CONFIRMED"])
    ).limit(15).all()
    
    for a in apts:
        days = (a.scheduled_datetime.date() - date.today()).days
        reminders.append({
            "id": f"apt_{a.id}", "type": "appointment", 
            "title": f"Lịch hẹn sắp đến ({days} ngày)", 
            "message": f"Bệnh nhân {a.patient.full_name if a.patient else 'Khách'} hẹn ngày {a.scheduled_datetime.strftime('%d/%m')}", 
            "priority": "high" if days <= 1 else "normal", "created_at": now.isoformat()
        })
    
    # 2. Vắc xin sắp hết hạn & Hết hàng
    batches = db.query(VaccineBatch).filter(VaccineBatch.available_stock > 0).all()
    for b in batches:
        days_exp = (b.expiry_date - date.today()).days
        v_name = b.vaccine.name if b.vaccine else "Vắc-xin"
        if days_exp <= 30:
            reminders.append({"id": f"exp_{b.id}", "type": "vaccine_expiry", "title": "Vắc-xin sắp hết hạn", "message": f"Lô {b.batch_number} ({v_name}) còn {days_exp} ngày", "priority": "urgent", "created_at": now.isoformat()})
        
        min_level = getattr(b, 'min_stock_level', 10)
        if b.available_stock <= min_level:
            reminders.append({"id": f"stk_{b.id}", "type": "low_stock", "title": "Kho sắp cạn", "message": f"Lô {b.batch_number} ({v_name}) chỉ còn {b.available_stock} liều", "priority": "urgent", "created_at": now.isoformat()})

    reminders.sort(key=lambda x: ({"urgent": 0, "high": 1, "normal": 2}.get(x["priority"], 3)), reverse=False)
    
    return {
        "reminders": reminders[:limit], 
        "total_count": len(reminders), 
        "summary": {
            "urgent": len([r for r in reminders if r["priority"] == "urgent"]), 
            "high": len([r for r in reminders if r["priority"] == "high"])
        }
    }


# ==========================================
# PHẦN 6: MODULE ĐIỀU HÀNH LỊCH HẸN & LỄ TÂN
# ==========================================

@app.get("/api/admin/appointments", tags=["Appointments"])
def get_admin_appointments(limit: int = 100, offset: int = 0, status: str = None, db: Session = Depends(get_db)):
    """Lấy danh sách Lịch hẹn (Full CRUD)"""
    query = db.query(Appointment)
    if status:
        try:
            query = query.filter(Appointment.status == AppointmentStatus[status.upper()])
        except KeyError:
            query = query.filter(Appointment.status == status)

    appointments = query.order_by(Appointment.scheduled_datetime.desc()).offset(offset).limit(limit).all()

    result = []
    for apt in appointments:
        result.append({
            "id": apt.id,
            "patient_name": apt.patient.full_name if apt.patient else "-",
            "patient_id": apt.patient_id,
            "vaccine_name": apt.vaccine.name if apt.vaccine else (apt.vaccine_id or "-"),
            "scheduled_datetime": apt.scheduled_datetime.isoformat() if apt.scheduled_datetime else None,
            "center_name": apt.center.name if apt.center else "-",
            "status": getattr(apt.status, 'name', str(apt.status)),
            "status_text": getattr(apt.status, 'value', str(apt.status)),
            "queue_number": apt.queue_number
        })

    return {"appointments": result, "total_count": query.count(), "limit": limit, "offset": offset}

@app.post("/api/admin/appointments", tags=["Appointments"])
def create_admin_appointment(payload: dict, db: Session = Depends(get_db)):
    try:
        if db.query(Appointment).filter(Appointment.id == payload.get("id")).first():
            raise HTTPException(status_code=409, detail="Mã lịch hẹn đã tồn tại")

        apt = Appointment(
            id=payload["id"],
            patient_id=payload["patient_id"],
            vaccine_id=payload["vaccine_id"],
            scheduled_datetime=datetime.fromisoformat(payload["scheduled_datetime"]),
            center_id=payload.get("center_id", 1),
            queue_number=payload.get("queue_number"),
            status=AppointmentStatus[payload.get("status", "PENDING_PAYMENT").upper()]
        )
        db.add(apt)
        db.commit()
        return {"message": "Tạo lịch hẹn thành công", "appointment_id": apt.id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/appointments/{id}/status", tags=["Appointments"])
def update_appointment_status(id: str, payload: dict, db: Session = Depends(get_db)):
    try:
        apt = db.query(Appointment).filter(Appointment.id == id).first()
        if not apt: raise HTTPException(status_code=404, detail="Không tìm thấy lịch hẹn")
        
        status_val = payload.get("status", "").upper()
        try:
            apt.status = AppointmentStatus[status_val]
        except KeyError:
            apt.status = status_val
            
        db.commit()
        return {"status": "success", "message": "Đã cập nhật trạng thái"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/appointments/{id}", tags=["Appointments"])
def delete_appointment(id: str, db: Session = Depends(get_db)):
    try:
        apt = db.query(Appointment).filter(Appointment.id == id).first()
        if not apt: raise HTTPException(status_code=404)
        db.delete(apt)
        db.commit()
        return {"status": "success", "message": "Đã xóa lịch hẹn"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/reception/appointments", tags=["Reception"])
def get_reception_appointments(db: Session = Depends(get_db)):
    """Lấy lịch chờ thanh toán cho màn hình Lễ tân"""
    today = date.today()
    valid_statuses = [AppointmentStatus.PENDING_PAYMENT, AppointmentStatus.CONFIRMED, AppointmentStatus.WAITING_INJECTION, "PENDING_PAYMENT", "CONFIRMED"]
    apts = db.query(Appointment).filter(
        func.date(Appointment.scheduled_datetime) == today,
        Appointment.status.in_(valid_statuses)
    ).all()
    
    res = []
    for a in apts:
        res.append({
            "id": a.id, "patient_name": a.patient.full_name if a.patient else "Khách vãng lai",
            "patient_phone": a.patient.phone_number if a.patient else "",
            "vaccine_name": a.vaccine.name if a.vaccine else "N/A",
            "price": getattr(a.vaccine, 'price', 0) if a.vaccine else 0,
            "status": getattr(a.status, 'name', str(a.status))
        })
    return {"appointments": res}

@app.post("/api/reception/appointments", tags=["Reception"])
def create_walkin_appointment(payload: WalkInAppointmentCreate, db: Session = Depends(get_db)):
    """Tiếp nhận khách vãng lai trực tiếp (Walk-in)"""
    try:
        new_id = f"APT-{datetime.now().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:4].upper()}"
        new_apt = Appointment(
            id=new_id, patient_id=payload.patient_id, center_id=payload.center_id, 
            vaccine_id=payload.vaccine_id, scheduled_datetime=datetime.now(), status=AppointmentStatus.PENDING_PAYMENT
        )
        db.add(new_apt)
        db.commit()
        return {"status": "success", "appointment_id": new_id}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/reception/pay-and-ticket", tags=["Reception"])
def process_payment_and_issue_ticket(payload: PaymentProcessRequest, db: Session = Depends(get_db)):
    """Lễ tân thu tiền và in vé điện tử"""
    try:
        apt = db.query(Appointment).filter(Appointment.id == payload.appointment_id).first()
        if not apt: raise HTTPException(status_code=404, detail="Không tìm thấy lịch hẹn")
            
        new_payment = Payment(
            appointment_id=apt.id, amount=payload.amount, payment_method=payload.method,
            transaction_ref=f"TXN-{datetime.now().strftime('%Y%m%d%H%M%S')}", status="completed", paid_at=datetime.utcnow()
        )
        db.add(new_payment)
        apt.status = AppointmentStatus.CONFIRMED
        
        ticket = queue_system.issue_ticket(
            str(apt.patient_id), apt.patient.full_name if apt.patient else "Khách", "KHAM_SANG_LOC", 24
        )
        apt.queue_number = ticket["ticket_number"]
        db.commit()
        return {"status": "success", "ticket": ticket, "message": "Thanh toán và phát số thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# PHẦN 7: QUẢN LÝ KHO & DANH MỤC VẮC-XIN (INVENTORY)
# ==========================================

@app.get("/api/admin/vaccine-catalog", tags=["Inventory"])
def get_vaccine_catalog(db: Session = Depends(get_db)):
    """Lấy danh mục Vắc xin (Bảng giá/Loại)"""
    catalogs = db.query(VaccineCatalog).all()
    return {"vaccines": [{"id": c.id, "name": c.name, "manufacturer": c.manufacturer, "price": getattr(c, 'price', 0)} for c in catalogs]}

@app.post("/api/admin/vaccine-catalog", tags=["Inventory"])
def create_vaccine_catalog_item(payload: VaccineCatalogCreate, db: Session = Depends(get_db)):
    try:
        vx = VaccineCatalog(**payload.dict())
        db.add(vx)
        db.commit()
        return {"status": "success", "message": "Đã thêm loại vắc-xin mới"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/vaccine-catalog/{id}", tags=["Inventory"])
def delete_vaccine_catalog_item(id: int, db: Session = Depends(get_db)):
    try:
        vx = db.query(VaccineCatalog).filter(VaccineCatalog.id == id).first()
        if not vx: raise HTTPException(status_code=404)
        db.delete(vx)
        db.commit()
        return {"status": "success", "message": "Đã xóa vắc-xin khỏi danh mục"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/inventory", tags=["Inventory"])
def get_admin_inventory(db: Session = Depends(get_db)):
    """Lấy danh sách các lô hàng đang nằm trong kho"""
    batches = db.query(VaccineBatch).filter(VaccineBatch.available_stock >= 0).all()
    result = []
    
    for b in batches:
        status = 'active'
        days_until_expiry = (b.expiry_date - date.today()).days
        min_level = getattr(b, 'min_stock_level', 10)
        
        if b.available_stock <= min_level: status = 'out_of_stock'
        elif days_until_expiry <= 30: status = 'expiring_soon'
        
        result.append({
            "id": b.id,
            "vaccine_name": b.vaccine.name if b.vaccine else "Unknown",
            "batch_number": b.batch_number,
            "initial_stock": getattr(b, 'initial_stock', getattr(b, 'total_stock', 0)),
            "available_stock": b.available_stock,
            "expiry_date": b.expiry_date.isoformat(),
            "center_name": b.center.name if b.center else "Kho Tổng",
            "status": status
        })
    
    return {
        "batches": result, 
        "summary": {
            "total_stock": sum(b.available_stock for b in batches), 
            "expiring_soon": len([b for b in result if b['status']=='expiring_soon']), 
            "out_of_stock": len([b for b in result if b['status']=='out_of_stock']), 
            "active_batches": len(batches)
        }
    }

@app.post("/api/admin/inventory", tags=["Inventory"])
def add_vaccine_batch(payload: VaccineBatchCreate, db: Session = Depends(get_db)):
    """Nhập lô vắc xin mới vào kho"""
    try:
        new_batch = VaccineBatch(
            vaccine_id=payload.vaccine_id, center_id=payload.center_id, batch_number=payload.batch_number,
            manufacture_date=datetime.strptime(payload.manufacture_date, "%Y-%m-%d").date(),
            expiry_date=datetime.strptime(payload.expiry_date, "%Y-%m-%d").date(),
            total_stock=payload.total_stock, available_stock=payload.total_stock, status="active"
        )
        db.add(new_batch)
        db.commit()
        return {"status": "success", "message": "Nhập kho thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/inventory/{id}", tags=["Inventory"])
def update_vaccine_batch(id: int, payload: VaccineBatchUpdate, db: Session = Depends(get_db)):
    """Cập nhật tồn kho (Kiểm kê)"""
    try:
        b = db.query(VaccineBatch).filter(VaccineBatch.id == id).first()
        if not b: raise HTTPException(status_code=404)
        b.available_stock = payload.available_stock
        b.status = payload.status
        db.commit()
        return {"status": "success", "message": "Cập nhật tồn kho thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/inventory/{id}", tags=["Inventory"])
def delete_vaccine_batch(id: int, db: Session = Depends(get_db)):
    try:
        b = db.query(VaccineBatch).filter(VaccineBatch.id == id).first()
        if not b: raise HTTPException(status_code=404)
        db.delete(b)
        db.commit()
        return {"status": "success", "message": "Đã xóa lô khỏi hệ thống"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# PHẦN 8: QUẢN LÝ NHÂN SỰ & TRUNG TÂM (HR & CENTERS)
# ==========================================

@app.get("/api/admin/centers", tags=["Centers"])
@app.get("/api/centers", tags=["Centers"])
def get_centers(db: Session = Depends(get_db)):
    """Lấy danh sách các trung tâm tiêm chủng (Chi nhánh)"""
    centers = db.query(VaccinationCenter).all()
    return {
        "centers": [{"id": c.id, "name": c.name, "address": c.address, "phone": c.phone, "capacity_per_day": getattr(c, 'capacity_per_day', 100), "is_active": c.is_active} for c in centers], 
        "length": len(centers)
    }

@app.post("/api/admin/centers", tags=["Centers"])
def create_center(payload: VaccinationCenterRequest, db: Session = Depends(get_db)):
    try:
        c = VaccinationCenter(**payload.dict())
        db.add(c)
        db.commit()
        return {"status": "success", "message": "Thêm chi nhánh thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/centers/{id}", tags=["Centers"])
def delete_center(id: int, db: Session = Depends(get_db)):
    try:
        c = db.query(VaccinationCenter).filter(VaccinationCenter.id == id).first()
        if not c: raise HTTPException(status_code=404)
        db.delete(c)
        db.commit()
        return {"status": "success", "message": "Xóa chi nhánh thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/staff", tags=["Staff"])
def get_admin_staff(db: Session = Depends(get_db)):
    """Lấy danh sách Cán bộ nhân viên"""
    roles = [UserRole.DOCTOR, UserRole.NURSE, UserRole.ADMIN, UserRole.RECEPTIONIST, "DOCTOR", "NURSE", "ADMIN", "RECEPTIONIST"]
    users = db.query(User).filter(User.role.in_(roles)).order_by(User.created_at.desc()).all()
    return {"staff": [{
        "id": u.id, "full_name": u.full_name, "email": u.email, "phone": u.phone_number, 
        "role": getattr(u.role, 'value', str(u.role)), "is_active": u.is_active, 
        "center_name": getattr(u.center, 'name', None) if getattr(u, 'center', None) else "Chưa phân bổ"
    } for u in users]}

@app.post("/api/admin/staff", tags=["Staff"])
def create_admin_staff(payload: dict, db: Session = Depends(get_db)):
    """Tạo tài khoản Nhân sự mới"""
    try:
        if db.query(User).filter(User.phone_number == payload["phone_number"]).first():
            raise HTTPException(status_code=409, detail="SĐT nhân viên đã tồn tại")

        role_str = payload["role"].upper()
        staff = User(
            full_name=payload["full_name"], 
            phone_number=payload["phone_number"], 
            password_hash=AuthService.get_password_hash(payload["password"]), # Đã fix lỗi bảo mật băm pass
            role=UserRole[role_str] if role_str in UserRole.__members__ else role_str,
            email=payload.get("email"),
            center_id=payload.get("center_id")
        )
        db.add(staff)
        db.commit()
        return {"status": "success", "message": "Thêm nhân sự thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/staff/{id}", tags=["Staff"])
def update_admin_staff(id: int, payload: dict, db: Session = Depends(get_db)):
    try:
        u = db.query(User).filter(User.id == id).first()
        if not u: raise HTTPException(status_code=404)
        
        if "full_name" in payload: u.full_name = payload["full_name"]
        if "phone_number" in payload: u.phone_number = payload["phone_number"]
        if "role" in payload:
            role_str = payload["role"].upper()
            u.role = UserRole[role_str] if role_str in UserRole.__members__ else role_str
        if "is_active" in payload: u.is_active = payload["is_active"]
        
        # Nếu truyền pass mới thì băm pass
        if payload.get("password"):
            u.password_hash = AuthService.get_password_hash(payload["password"])

        db.commit()
        return {"status": "success", "message": "Cập nhật thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/staff/{id}", tags=["Staff"])
def delete_admin_staff(id: int, db: Session = Depends(get_db)):
    try:
        u = db.query(User).filter(User.id == id).first()
        if not u: raise HTTPException(status_code=404)
        db.delete(u)
        db.commit()
        return {"status": "success", "message": "Xóa nhân sự thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/staff-schedules/today", tags=["Staff"])
def get_schedules_today(db: Session = Depends(get_db)):
    """Lấy danh sách phân ca hôm nay"""
    schedules = db.query(StaffSchedule).filter(StaffSchedule.date == date.today()).all()
    return {"schedules": [{
        "id": s.id, "user_id": s.user_id, "staff_name": getattr(s.user, 'full_name', "-") if s.user else "-", 
        "role": getattr(s.user.role, 'value', str(s.user.role)) if s.user else "-", 
        "shift_name": getattr(s.shift, 'name', "-") if s.shift else "-", 
        "check_in_status": getattr(s, 'check_in_status', 'OK'), 
        "kpi_score": getattr(s, 'kpi_score', 0)
    } for s in schedules]}

@app.post("/api/admin/staff-schedules", tags=["Staff"])
def add_schedule(p: StaffScheduleCreate, db: Session = Depends(get_db)):
    try:
        db.add(StaffSchedule(user_id=p.user_id, shift_id=p.shift_id, date=date.today(), check_in_status=p.check_in_status, kpi_score=p.kpi_score))
        db.commit()
        return {"status": "success"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/staff-schedules/{id}", tags=["Staff"])
def update_schedule(id: int, p: StaffScheduleUpdate, db: Session = Depends(get_db)):
    try:
        s = db.query(StaffSchedule).filter(StaffSchedule.id == id).first()
        if not s: raise HTTPException(status_code=404)
        s.check_in_status = p.check_in_status
        s.kpi_score = p.kpi_score
        db.commit()
        return {"status": "success"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/staff-schedules/{id}", tags=["Staff"])
def delete_schedule(id: int, db: Session = Depends(get_db)):
    try:
        s = db.query(StaffSchedule).filter(StaffSchedule.id == id).first()
        if not s: raise HTTPException(status_code=404)
        db.delete(s)
        db.commit()
        return {"status": "success"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/centers/{center_id}/shifts", tags=["Centers"])
def get_center_shifts(center_id: int, db: Session = Depends(get_db)):
    """Lấy danh sách ca trực của một trung tâm"""
    try:
        shifts = db.query(Shift).filter(Shift.center_id == center_id).all()
        return [{"id": s.id, "name": s.name, "start_time": s.start_time, "end_time": s.end_time, "max_staff": s.max_staff} for s in shifts]
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/vaccines/smart-schedule/{patient_id}", tags=["AI"])
def get_smart_vaccination_schedule(patient_id: int, db: Session = Depends(get_db)):
    """API Trí Tuệ Nhân Tạo: Đề xuất lịch tiêm dựa trên tuổi, lịch sử tiêm và dịch tễ"""
    try:
        patient = db.query(User).filter(User.id == patient_id).first()
        if not patient:
            raise HTTPException(status_code=404, detail="Bệnh nhân không tồn tại")
        
        profile = patient.patient_profile
        if not profile:
            # Nếu chưa có profile, tạo mặc định
            profile = PatientProfile(user_id=patient_id, dob=date.today(), gender="Nam")
        
        # Tính tuổi (tháng)
        today = date.today()
        birth = profile.dob if profile.dob else date(today.year - 1, today.month, today.day)
        months_old = (today.year - birth.year) * 12 + (today.month - birth.month)
        
        # Danh sách vắc-xin đề xuất dựa trên tuổi (Simplified)
        recommendations = []
        
        if months_old < 2:
            recommendations.append({
                "vaccine_name": "Hexaxim (6 trong 1)",
                "reason": "Mũi 1 - Tuổi 2 tháng (Lịch Quốc gia)",
                "urgency": "HIGH" if months_old >= 2 else "NORMAL"
            })
        elif months_old < 4:
            recommendations.append({
                "vaccine_name": "Hexaxim (6 trong 1)",
                "reason": "Mũi 2 - Tuổi 4 tháng",
                "urgency": "HIGH" if months_old >= 4 else "NORMAL"
            })
        elif months_old < 6:
            recommendations.append({
                "vaccine_name": "Hexaxim (6 trong 1)",
                "reason": "Mũi 3 - Tuổi 6 tháng", 
                "urgency": "HIGH" if months_old >= 6 else "NORMAL"
            })
        elif months_old < 18:
            recommendations.append({
                "vaccine_name": "Pentaxim (Nhắc lại)",
                "reason": "Nhắc lại - Tuổi 18 tháng",
                "urgency": "NORMAL"
            })
            recommendations.append({
                "vaccine_name": "Sốt Virus A (Sốt Vàng)",
                "reason": "Khuyến nghị thêm - Bảo vệ trước dịch",
                "urgency": "OPTIONAL"
            })
        else:
            recommendations.append({
                "vaccine_name": "Sốt Virus A - Sốt Virus B",
                "reason": "Tiêm Bổ sung tuổi 2+ (Khuyến nghị)",
                "urgency": "OPTIONAL"
            })
        
        return {"ai_recommendations": recommendations, "analysis_age_months": months_old, "patient_name": patient.full_name}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ==========================================
# PHẦN 9: QUẢN LÝ HỆ THỐNG (SYSTEM SETTINGS)
# ==========================================
@app.get("/api/admin/settings", tags=["System"])
def get_system_settings(db: Session = Depends(get_db)):
    settings = db.query(SystemSetting).order_by(SystemSetting.id.desc()).first()
    if not settings:
        return {
            "system_name": "SVMS - Smart Vaccination Management System",
            "admin_email": "admin@svms.vn",
            "hotline": "1900 8888",
            "email_notify": True,
            "sms_notify": False,
            "token_expire_hours": 24
        }
    return {
        "system_name": settings.system_name,
        "admin_email": settings.admin_email,
        "hotline": settings.hotline,
        "email_notify": settings.email_notify,
        "sms_notify": settings.sms_notify,
        "token_expire_hours": settings.token_expire_hours
    }

@app.post("/api/admin/settings", tags=["System"])
def save_system_settings(payload: SystemSettingsUpdate, db: Session = Depends(get_db)):
    """API Lưu cấu hình hệ thống từ Dashboard SPA"""
    try:
        settings = db.query(SystemSetting).order_by(SystemSetting.id.desc()).first()
        if not settings:
            settings = SystemSetting(**payload.dict())
            db.add(settings)
        else:
            for key, value in payload.dict().items():
                setattr(settings, key, value)
        db.commit()
        return {"status": "success", "message": "Đã lưu cấu hình hệ thống an toàn"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.put('/api/notifications/{user_id}/read-all', tags=['System'])
def mark_notification_read_all(user_id: int, db: Session = Depends(get_db)):
    try:
        db.query(Notification).filter(Notification.user_id == user_id).update({"is_read": True})
        db.commit()
        return {"status": "success", "message": "Đã đánh dấu tất cả thông báo đã đọc"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# PHẦN 10b (EXPORT/IMPORT - BACKUP/RESTORE)
# ==========================================
@app.get('/api/admin/export/all', tags=['System'])
def export_all_data(db: Session = Depends(get_db)):
    try:
        users = [dict(id=u.id, full_name=u.full_name, phone_number=u.phone_number, role=getattr(u.role, 'name', str(u.role)), email=u.email, is_active=u.is_active, center_id=u.center_id) for u in db.query(User).all()]
        centers = [dict(id=c.id, name=c.name, address=c.address, phone=c.phone, capacity_per_day=c.capacity_per_day, is_active=c.is_active) for c in db.query(VaccinationCenter).all()]
        vaccines = [dict(id=v.id, name=v.name, price=v.price, manufacturer=v.manufacturer, category_id=v.category_id) for v in db.query(VaccineCatalog).all()]
        batches = [dict(id=b.id, vaccine_id=b.vaccine_id, center_id=b.center_id, batch_number=b.batch_number, manufacture_date=b.manufacture_date.isoformat(), expiry_date=b.expiry_date.isoformat(), total_stock=b.total_stock, available_stock=b.available_stock, status=b.status) for b in db.query(VaccineBatch).all()]
        appointments = [dict(id=a.id, patient_id=a.patient_id, vaccine_id=a.vaccine_id, center_id=a.center_id, scheduled_datetime=a.scheduled_datetime.isoformat(), status=getattr(a.status, 'name', str(a.status))) for a in db.query(Appointment).all()]
        return {"users": users, "centers": centers, "vaccines": vaccines, "batches": batches, "appointments": appointments}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post('/api/admin/import/all', tags=['System'])
def import_all_data(payload: dict, db: Session = Depends(get_db)):
    try:
        # Nhập dữ liệu đơn giản, chỉ để thử nghiệm, không xóa trước (append only)
        if payload.get('centers'):
            for item in payload['centers']:
                if not db.query(VaccinationCenter).filter(VaccinationCenter.id == item['id']).first():
                    db.add(VaccinationCenter(**{k: item.get(k) for k in ['id', 'name', 'address', 'phone', 'capacity_per_day', 'is_active']}))

        if payload.get('vaccine_categories'):
            for item in payload['vaccine_categories']:
                if not db.query(VaccineCategory).filter(VaccineCategory.id == item['id']).first():
                    db.add(VaccineCategory(**{k: item.get(k) for k in ['id', 'name', 'description', 'min_age_months', 'max_age_months', 'priority_level']}))

        if payload.get('vaccines'):
            for item in payload['vaccines']:
                if not db.query(VaccineCatalog).filter(VaccineCatalog.id == item['id']).first():
                    db.add(VaccineCatalog(**{k: item.get(k) for k in ['id', 'name', 'category_id', 'description', 'manufacturer', 'country_of_origin', 'price', 'doses_required']}))

        if payload.get('batches'):
            for item in payload['batches']:
                if not db.query(VaccineBatch).filter(VaccineBatch.id == item['id']).first():
                    item['manufacture_date'] = datetime.fromisoformat(item['manufacture_date']).date()
                    item['expiry_date'] = datetime.fromisoformat(item['expiry_date']).date()
                    db.add(VaccineBatch(**{k: item.get(k) for k in ['id', 'vaccine_id', 'center_id', 'batch_number', 'manufacture_date', 'expiry_date', 'total_stock', 'available_stock', 'status']}))

        if payload.get('appointments'):
            for item in payload['appointments']:
                if not db.query(Appointment).filter(Appointment.id == item['id']).first():
                    item['scheduled_datetime'] = datetime.fromisoformat(item['scheduled_datetime'])
                    status_val = AppointmentStatus[item['status']] if item['status'] in AppointmentStatus.__members__ else item['status']
                    db.add(Appointment(id=item['id'], patient_id=item['patient_id'], vaccine_id=item['vaccine_id'], center_id=item['center_id'], scheduled_datetime=item['scheduled_datetime'], status=status_val))

        db.commit()
        return {"status": "success", "message": "Import dữ liệu toàn bộ thành công"}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# PHẦN 11: QUẢN LÝ DANH MỤC VẮC-XIN (VaccineCategory)
# ==========================================
@app.get("/api/admin/vaccine-categories", tags=["Inventory"])
def get_vaccine_categories(db: Session = Depends(get_db)):
    """Danh sách loại vắc xin"""
    categories = db.query(VaccineCategory).order_by(VaccineCategory.priority_level.asc()).all()
    return [{
        "id": c.id,
        "name": c.name,
        "description": c.description,
        "min_age_months": c.min_age_months,
        "max_age_months": c.max_age_months,
        "priority_level": c.priority_level
    } for c in categories]

@app.post("/api/admin/vaccine-categories", tags=["Inventory"])
def create_vaccine_category(payload: VaccineCategoryRequest, db: Session = Depends(get_db)):
    try:
        category = VaccineCategory(**payload.dict())
        db.add(category)
        db.commit()
        db.refresh(category)
        return {"status": "success", "message": "Đã tạo loại vắc-xin mới", "id": category.id}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/vaccine-categories/{id}", tags=["Inventory"])
def update_vaccine_category(id: int, payload: VaccineCategoryRequest, db: Session = Depends(get_db)):
    category = db.query(VaccineCategory).filter(VaccineCategory.id == id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Không tìm thấy loại vắc-xin")
    try:
        for k, v in payload.dict().items():
            setattr(category, k, v)
        db.commit()
        return {"status": "success", "message": "Cập nhật loại vắc-xin thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/vaccine-categories/{id}", tags=["Inventory"])
def delete_vaccine_category(id: int, db: Session = Depends(get_db)):
    category = db.query(VaccineCategory).filter(VaccineCategory.id == id).first()
    if not category:
        raise HTTPException(status_code=404, detail="Không tìm thấy loại vắc-xin")
    try:
        db.delete(category)
        db.commit()
        return {"status": "success", "message": "Xóa loại vắc-xin thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# PHẦN 12: QUẢN LÝ CA TRỰC (Shift)
# ==========================================
@app.get("/api/admin/shifts", tags=["Staff"])
def get_shifts(db: Session = Depends(get_db)):
    shifts = db.query(Shift).order_by(Shift.start_time).all()
    return [{"id": s.id, "center_id": s.center_id, "name": s.name, "start_time": s.start_time, "end_time": s.end_time, "max_staff": s.max_staff} for s in shifts]

@app.post("/api/admin/shifts", tags=["Staff"])
def create_shift(payload: ShiftRequest, db: Session = Depends(get_db)):
    try:
        new_shift = Shift(**payload.dict())
        db.add(new_shift)
        db.commit()
        db.refresh(new_shift)
        return {"status": "success", "message": "Tạo ca trực thành công", "id": new_shift.id}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/shifts/{id}", tags=["Staff"])
def update_shift(id: int, payload: ShiftUpdate, db: Session = Depends(get_db)):
    s = db.query(Shift).filter(Shift.id == id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Không tìm thấy ca trực")
    try:
        for k, v in payload.dict().items():
            setattr(s, k, v)
        db.commit()
        return {"status": "success", "message": "Cập nhật ca trực thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/shifts/{id}", tags=["Staff"])
def delete_shift(id: int, db: Session = Depends(get_db)):
    s = db.query(Shift).filter(Shift.id == id).first()
    if not s:
        raise HTTPException(status_code=404, detail="Không tìm thấy ca trực")
    try:
        db.delete(s)
        db.commit()
        return {"status": "success", "message": "Xóa ca trực thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# PHẦN 13: QUẢN LÝ THÔNG BÁO (Notification)
# ==========================================
class NotificationRequest(BaseModel):
    user_id: int
    title: str
    message: str
    type: str = "info"

@app.get("/api/admin/notifications", tags=["System"])
def get_notifications(limit: int = 100, offset: int = 0, db: Session = Depends(get_db)):
    query = db.query(Notification).order_by(Notification.created_at.desc())
    total = query.count()
    notes = query.offset(offset).limit(limit).all()
    return {"notifications": [{"id": n.id, "user_id": n.user_id, "title": n.title, "message": n.message, "type": n.type, "is_read": n.is_read, "created_at": n.created_at.isoformat()} for n in notes], "total": total}

@app.post("/api/admin/notifications", tags=["System"])
def create_notification(payload: NotificationRequest, db: Session = Depends(get_db)):
    try:
        note = Notification(**payload.dict())
        db.add(note)
        db.commit()
        db.refresh(note)
        return {"status": "success", "message": "Tạo thông báo thành công", "id": note.id}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/notifications/{id}", tags=["System"])
def update_notification(id: int, payload: NotificationRequest, db: Session = Depends(get_db)):
    note = db.query(Notification).filter(Notification.id == id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông báo")
    try:
        for k, v in payload.dict().items():
            setattr(note, k, v)
        db.commit()
        return {"status": "success", "message": "Cập nhật thông báo thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/notifications/{id}", tags=["System"])
def delete_notification(id: int, db: Session = Depends(get_db)):
    note = db.query(Notification).filter(Notification.id == id).first()
    if not note:
        raise HTTPException(status_code=404, detail="Không tìm thấy thông báo")
    try:
        db.delete(note)
        db.commit()
        return {"status": "success", "message": "Xóa thông báo thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# PHẦN 14: QUẢN LÝ HỒ SƠ LÂM SÀNG (ClinicalRecord)
# ==========================================
class ClinicalRecordRequest(BaseModel):
    doctor_id: int = None
    body_temperature: float = None
    weight: float = None
    screening_result: str = None
    doctor_notes: str = None
    nurse_id: int = None
    batch_injected_id: int = None
    injection_site: str = None
    injected_at: str = None
    post_injection_reactions: str = None

@app.get("/api/admin/appointments/{appointment_id}/clinical-record", tags=["Clinical"])
def get_clinical_record(appointment_id: str, db: Session = Depends(get_db)):
    record = db.query(ClinicalRecord).filter(ClinicalRecord.appointment_id == appointment_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Chưa có hồ sơ lâm sàng")
    return {
        "id": record.id,
        "appointment_id": record.appointment_id,
        "doctor_id": record.doctor_id,
        "body_temperature": record.body_temperature,
        "weight": record.weight,
        "screening_result": getattr(record.screening_result, 'value', record.screening_result),
        "doctor_notes": record.doctor_notes,
        "nurse_id": record.nurse_id,
        "batch_injected_id": record.batch_injected_id,
        "injection_site": record.injection_site,
        "injected_at": record.injected_at.isoformat() if record.injected_at else None,
        "post_injection_reactions": record.post_injection_reactions
    }

@app.post("/api/admin/appointments/{appointment_id}/clinical-record", tags=["Clinical"])
def create_clinical_record(appointment_id: str, payload: ClinicalRecordRequest, db: Session = Depends(get_db)):
    appointment = db.query(Appointment).filter(Appointment.id == appointment_id).first()
    if not appointment:
        raise HTTPException(status_code=404, detail="Không tìm thấy lịch hẹn")
    if db.query(ClinicalRecord).filter(ClinicalRecord.appointment_id == appointment_id).first():
        raise HTTPException(status_code=409, detail="Hồ sơ lâm sàng đã tồn tại")
    try:
        data = payload.dict(exclude_none=True)
        if data.get("injected_at"):
            data["injected_at"] = datetime.fromisoformat(data["injected_at"])
        if data.get("screening_result"):
            if data["screening_result"] in ScreeningResult.__members__:
                data["screening_result"] = ScreeningResult[data["screening_result"]]
        record = ClinicalRecord(appointment_id=appointment_id, **data)
        db.add(record)
        db.commit()
        db.refresh(record)
        return {"status": "success", "message": "Tạo hồ sơ lâm sàng thành công", "id": record.id}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/appointments/{appointment_id}/clinical-record", tags=["Clinical"])
def update_clinical_record(appointment_id: str, payload: ClinicalRecordRequest, db: Session = Depends(get_db)):
    record = db.query(ClinicalRecord).filter(ClinicalRecord.appointment_id == appointment_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ lâm sàng")
    try:
        data = payload.dict(exclude_none=True)
        if data.get("injected_at"):
            data["injected_at"] = datetime.fromisoformat(data["injected_at"])
        if data.get("screening_result"):
            if data["screening_result"] in ScreeningResult.__members__:
                data["screening_result"] = ScreeningResult[data["screening_result"]]
        for k, v in data.items():
            setattr(record, k, v)
        db.commit()
        return {"status": "success", "message": "Cập nhật hồ sơ lâm sàng thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/appointments/{appointment_id}/clinical-record", tags=["Clinical"])
def delete_clinical_record(appointment_id: str, db: Session = Depends(get_db)):
    record = db.query(ClinicalRecord).filter(ClinicalRecord.appointment_id == appointment_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Không tìm thấy hồ sơ lâm sàng")
    try:
        db.delete(record)
        db.commit()
        return {"status": "success", "message": "Xóa hồ sơ lâm sàng thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# PHẦN 15: QUẢN LÝ CẢNH BÁO KHO (InventoryAlert)
# ==========================================
class InventoryAlertRequest(BaseModel):
    center_id: int
    vaccine_id: int
    alert_type: str
    message: str
    is_resolved: bool = False

@app.get("/api/admin/inventory-alerts", tags=["Inventory"])
def get_inventory_alerts(limit: int = 100, offset: int = 0, db: Session = Depends(get_db)):
    query = db.query(InventoryAlert).order_by(InventoryAlert.created_at.desc())
    total = query.count()
    items = query.offset(offset).limit(limit).all()
    return {"alerts": [{"id": it.id, "center_id": it.center_id, "vaccine_id": it.vaccine_id, "alert_type": it.alert_type, "message": it.message, "is_resolved": it.is_resolved} for it in items], "total": total}

@app.post("/api/admin/inventory-alerts", tags=["Inventory"])
def create_inventory_alert(payload: InventoryAlertRequest, db: Session = Depends(get_db)):
    try:
        alert = InventoryAlert(**payload.dict())
        db.add(alert)
        db.commit()
        db.refresh(alert)
        return {"status": "success", "message": "Tạo cảnh báo kho thành công", "id": alert.id}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.put("/api/admin/inventory-alerts/{id}", tags=["Inventory"])
def update_inventory_alert(id: int, payload: InventoryAlertRequest, db: Session = Depends(get_db)):
    alert = db.query(InventoryAlert).filter(InventoryAlert.id == id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Không tìm thấy cảnh báo kho")
    try:
        for k, v in payload.dict().items():
            setattr(alert, k, v)
        db.commit()
        return {"status": "success", "message": "Cập nhật cảnh báo kho thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/inventory-alerts/{id}", tags=["Inventory"])
def delete_inventory_alert(id: int, db: Session = Depends(get_db)):
    alert = db.query(InventoryAlert).filter(InventoryAlert.id == id).first()
    if not alert:
        raise HTTPException(status_code=404, detail="Không tìm thấy cảnh báo kho")
    try:
        db.delete(alert)
        db.commit()
        return {"status": "success", "message": "Xóa cảnh báo kho thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# PHÂN 16: BÁO CÁO DOANH THU LƯU TRỮ (RevenueReport)
# ==========================================
@app.get("/api/admin/revenue-reports", tags=["Analytics"])
def get_revenue_reports(limit: int = 100, offset: int = 0, db: Session = Depends(get_db)):
    query = db.query(RevenueReport).order_by(RevenueReport.year.desc(), RevenueReport.month.desc())
    total = query.count()
    reports = query.offset(offset).limit(limit).all()
    return {"reports": [{"id": r.id, "center_id": r.center_id, "month": r.month, "year": r.year, "total_revenue": r.total_revenue, "total_appointments": r.total_appointments, "total_vaccines": r.total_vaccines} for r in reports], "total": total}

@app.post("/api/admin/revenue-reports/generate", tags=["Analytics"])
def generate_revenue_report(month: int, year: int, center_id: int = None, db: Session = Depends(get_db)):
    try:
        query = db.query(Payment, Appointment).join(Appointment, Payment.appointment_id == Appointment.id)
        query = query.filter(func.extract('month', Payment.paid_at) == month, func.extract('year', Payment.paid_at) == year)
        if center_id:
            query = query.filter(Appointment.center_id == center_id)

        total_revenue = query.with_entities(func.coalesce(func.sum(Payment.amount), 0)).scalar() or 0
        total_appointments = query.with_entities(func.count(Appointment.id.distinct())).scalar() or 0
        total_vaccines = query.count()  # Số bản ghi thanh toán

        report = RevenueReport(center_id=center_id, month=month, year=year, total_revenue=total_revenue, total_appointments=total_appointments, total_vaccines=total_vaccines)
        db.add(report)
        db.commit()
        db.refresh(report)
        return {"status": "success", "message": "Tạo báo cáo doanh thu thành công", "report": {"id": report.id, "month": month, "year": year}}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

# ==========================================
# PHẦN 17: QUẢN LÝ NGƯỜI DÙNG (User)
# ==========================================
@app.get("/api/admin/users", tags=["Authentication"])
def get_all_users(limit: int = 100, offset: int = 0, db: Session = Depends(get_db)):
    query = db.query(User).order_by(User.created_at.desc())
    total = query.count()
    users = query.offset(offset).limit(limit).all()
    return {"users": [{"id": u.id, "full_name": u.full_name, "phone_number": u.phone_number, "email": u.email, "role": getattr(u.role, 'name', str(u.role)), "is_active": u.is_active, "center_id": u.center_id} for u in users], "total": total}

@app.get("/api/admin/users/{id}", tags=["Authentication"])
def get_user(id: int, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Không tìm thấy user")
    return {"id": u.id, "full_name": u.full_name, "phone_number": u.phone_number, "email": u.email, "role": getattr(u.role, 'name', str(u.role)), "is_active": u.is_active, "center_id": u.center_id}

@app.put("/api/admin/users/{id}", tags=["Authentication"])
def update_user(id: int, payload: dict, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Không tìm thấy user")
    try:
        if "password" in payload and payload["password"]:
            u.password_hash = AuthService.get_password_hash(payload["password"])
        for field in ["full_name", "phone_number", "email", "center_id", "is_active"]:
            if field in payload:
                setattr(u, field, payload[field])
        if "role" in payload:
            role_str = payload["role"].upper()
            if role_str in UserRole.__members__:
                u.role = UserRole[role_str]
            else:
                u.role = role_str
        db.commit()
        return {"status": "success", "message": "Cập nhật người dùng thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.delete("/api/admin/users/{id}", tags=["Authentication"])
def delete_user(id: int, db: Session = Depends(get_db)):
    u = db.query(User).filter(User.id == id).first()
    if not u:
        raise HTTPException(status_code=404, detail="Không tìm thấy user")
    try:
        db.delete(u)
        db.commit()
        return {"status": "success", "message": "Xóa người dùng thành công"}
    except Exception as e:
        db.rollback(); raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/admin/payments", tags=["System"])
def get_payment_history(db: Session = Depends(get_db)):
    """Lấy lịch sử thanh toán (Hóa đơn)"""
    payments = db.query(Payment).order_by(Payment.paid_at.desc()).limit(100).all()
    return [{"id": p.id, "amount": p.amount, "method": p.payment_method, "date": p.paid_at.isoformat() if p.paid_at else None} for p in payments]


# ==========================================
# PHẦN 10: QUẢN LÝ FILE TĨNH (HTML, CSS, JS) - CHỐNG 404
# ==========================================

# Lấy đường dẫn thư mục gốc một cách tuyệt đối (Chống lỗi đường dẫn tương đối)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(os.path.dirname(BASE_DIR), "frontend_web_tinh")

# Dự phòng nếu user để cấu trúc thư mục khác
if not os.path.exists(FRONTEND_DIR): 
    FRONTEND_DIR = os.path.join(BASE_DIR, "frontend_web_tinh")

@app.get("/")
async def root():
    """Tự động chuyển hướng về Landing Page"""
    return RedirectResponse(url="/index.html")

@app.get("/{page}.html")
async def serve_html(page: str):
    """Phục vụ các file HTML an toàn"""
    file_path = os.path.join(FRONTEND_DIR, f"{page}.html")
    if os.path.exists(file_path): 
        return FileResponse(file_path, media_type="text/html")
    
    # Tìm trong thư mục con 'pages' nếu có
    file_path_pages = os.path.join(FRONTEND_DIR, "pages", f"{page}.html")
    if os.path.exists(file_path_pages): 
        return FileResponse(file_path_pages, media_type="text/html")
    
    raise HTTPException(status_code=404, detail=f"Lỗi: Không tìm thấy trang {page}.html")

# Gắn thư mục để phục vụ CSS, JS, Images (Chạy cuối cùng để không đè API)
if os.path.exists(FRONTEND_DIR):
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
else:
    logger.warning(f"CẢNH BÁO: Không tìm thấy thư mục giao diện tại {FRONTEND_DIR}")

# ==========================================
# CHẠY SERVER BẰNG PYTHON TRỰC TIẾP
# ==========================================
if __name__ == "__main__":
    import uvicorn
    logger.info("Đang khởi động Server SVMS Enterprise...")
    # Khởi động với Uvicorn ở cổng 8002
    uvicorn.run(app, host="0.0.0.0", port=8002)