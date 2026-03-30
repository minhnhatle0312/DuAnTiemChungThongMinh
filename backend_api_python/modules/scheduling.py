import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func

# Import Models
from database.models import Appointment, AppointmentStatus, PatientProfile, VaccineCatalog
# Import Inventory để giữ chỗ thuốc khi đặt lịch
from modules.inventory import InventoryService

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SchedulingService")

class SchedulingService:
    """
    Module Cốt lõi: Xếp lịch hẹn, Chống Overbooking và Tính toán phác đồ
    """
    
    # Cấu hình giới hạn: Mỗi khung giờ (ví dụ 8:00 - 9:00) chỉ nhận tối đa 15 ca để tránh quá tải
    MAX_PATIENTS_PER_HOUR = 15

    @staticmethod
    def get_available_slots(db: Session, target_date: str) -> dict:
        """
        Tìm các khung giờ còn trống trong ngày để hiển thị lên App cho Khách chọn.
        """
        logger.info(f"Đang kiểm tra công suất phòng khám ngày {target_date}...")
        
        # Giờ làm việc: 7:00 đến 17:00
        working_hours = [f"{h:02d}:00" for h in range(7, 18)]
        available_slots = []

        # TƯƠNG LAI: Quét DB đếm số lượng Lịch hẹn (Appointments) trong từng khung giờ
        # booked_counts = db.query(...).group_by(hour).all()
        
        # Giả lập data đếm số lượng đã đặt
        mock_booked_data = {"07:00": 5, "08:00": 15, "09:00": 14, "10:00": 2}

        for time_slot in working_hours:
            booked = mock_booked_data.get(time_slot, 0)
            remaining = SchedulingService.MAX_PATIENTS_PER_HOUR - booked
            
            if remaining > 0:
                available_slots.append({
                    "time": time_slot,
                    "remaining_spots": remaining,
                    "status": "AVAILABLE" if remaining > 3 else "FILLING_FAST" # Báo đỏ nếu sắp hết chỗ
                })
            else:
                available_slots.append({
                    "time": time_slot,
                    "remaining_spots": 0,
                    "status": "FULL" # Khóa khung giờ này trên App
                })

        return {"date": target_date, "slots": available_slots}

    @staticmethod
    def book_appointment(db: Session, patient_id: int, vaccine_id: str, scheduled_datetime: datetime) -> dict:
        """
        Logic Đặt lịch cốt lõi (Giao dịch 2 bước: Ràng buộc Giờ + Ràng buộc Kho)
        """
        logger.info(f"Yêu cầu đặt lịch: Bệnh nhân {patient_id} tiêm {vaccine_id} lúc {scheduled_datetime}")

        # Bước 1: Kiểm tra xem bệnh nhân có bị trùng lịch trong ngày đó không
        # existing_appt = db.query(Appointment).filter(patient_id=patient_id, date=scheduled_datetime.date()).first()
        # if existing_appt: return {"status": "error", "message": "Bạn đã có lịch hẹn trong ngày này rồi!"}

        # Bước 2: Kiểm tra KHO THUỐC (Gọi chéo sang module inventory.py)
        # Bắt buộc phải còn thuốc thì mới cho đặt lịch!
        inventory_check = InventoryService.lock_stock_temporarily(db, vaccine_id, quantity=1)
        
        if inventory_check["status"] == "error":
            return inventory_check # Trả về lỗi hết thuốc
            
        locked_batch_id = inventory_check["locked_batch_id"]

        # Bước 3: Tạo Lịch hẹn mới lưu vào Database
        appointment_id = f"BK-{datetime.now().strftime('%y%m%d%H%M%S')}"
        
        # new_appt = Appointment(id=appointment_id, patient_id=patient_id, vaccine_id=vaccine_id, ...)
        # db.add(new_appt)
        # db.commit()
        
        logger.info(f"✅ ĐẶT LỊCH THÀNH CÔNG: Mã {appointment_id}. Đã giữ chỗ thuốc từ Lô {locked_batch_id}.")
        
        return {
            "status": "success",
            "appointment_id": appointment_id,
            "locked_batch_id": locked_batch_id,
            "message": "Vui lòng thanh toán trong vòng 15 phút để chốt lịch hẹn."
        }

    @staticmethod
    def calculate_next_regimen_date(db: Session, vaccine_id: int, current_injection_date: datetime, current_dose: int) -> dict:
        """
        Tính toán phác đồ y khoa: Bao giờ tiêm mũi tiếp theo?
        """
        # Tra cứu thông tin vắc-xin trong danh mục (Catalog)
        # vaccine_info = db.query(VaccineCatalog).filter(VaccineCatalog.id == vaccine_id).first()
        
        # Giả lập dữ liệu Phác đồ (Ví dụ: Vắc-xin Hexaxim cần tiêm 3 mũi, cách nhau 30 ngày)
        mock_regimen = {
            "total_doses": 3,
            "interval_days": 30 
        }
        
        if current_dose >= mock_regimen["total_doses"]:
            return {"status": "completed", "message": "Đã hoàn thành phác đồ cho Vắc-xin này."}
            
        # Tính toán ngày tiêm mũi tiếp theo
        next_date = current_injection_date + timedelta(days=mock_regimen["interval_days"])
        
        logger.info(f"Phác đồ: Đã tiêm mũi {current_dose}. Mũi {current_dose + 1} dự kiến vào {next_date.strftime('%d/%m/%Y')}")
        
        return {
            "status": "pending_next_dose",
            "next_dose_number": current_dose + 1,
            "suggested_date": next_date.strftime('%Y-%m-%d'),
            "action": "AUTO_CREATE_PENDING_APPOINTMENT" # Hệ thống sẽ tạo một lịch hẹn ảo, đến gần ngày sẽ nhắc
        }

    @staticmethod
    def generate_daily_reminders(db: Session) -> dict:
        """
        Hàm này sẽ được chạy ngầm tự động (Cronjob) vào lúc 8h sáng mỗi ngày.
        Quét database để tìm những người cần nhắc nhở.
        """
        logger.info("Bắt đầu quét dữ liệu để tạo danh sách gửi SMS/Zalo nhắc lịch...")
        
        today = datetime.now().date()
        tomorrow = today + timedelta(days=1)
        overdue_date = today - timedelta(days=7) # Quá hạn 7 ngày
        
        # 1. Tìm những người ngày mai có lịch hẹn (Nhắc đi tiêm)
        # upcoming_appts = db.query(Appointment).filter(date == tomorrow, status == CONFIRMED).all()
        upcoming_count = 45 # Giả lập tìm thấy 45 người
        
        # 2. Tìm những người đã quá hẹn 7 ngày mà chưa thấy tới (Nhắc nhở nguy cơ lỡ phác đồ)
        # overdue_appts = db.query(Appointment).filter(date == overdue_date, status == CONFIRMED).all()
        overdue_count = 12 # Giả lập tìm thấy 12 người lười đi tiêm
        
        # TƯƠNG LAI: Đoạn này sẽ gọi vòng lặp for gọi API của Zalo ZNS hoặc Twilio SMS để bắn tin nhắn
        # for appt in upcoming_appts:
        #    send_sms(phone, f"Nhắc nhở: Ngày mai bạn có lịch tiêm lúc {appt.time}. Vui lòng đến đúng giờ.")

        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "messages_queued": {
                "reminder_tomorrow": upcoming_count,
                "warning_overdue": overdue_count
            },
            "status": "READY_TO_SEND"
        }

# ==========================================
# KHU VỰC TEST NHANH 
# ==========================================
if __name__ == "__main__":
    scheduler = SchedulingService()
    
    print("\n--- 1. KIỂM TRA KHUNG GIỜ ĐẶT LỊCH ---")
    slots = scheduler.get_available_slots(None, "2026-05-20")
    for s in slots['slots']:
        print(f"Giờ: {s['time']} | Chỗ trống: {s['remaining_spots']} | Trạng thái: {s['status']}")
        
    print("\n--- 2. TÍNH TOÁN PHÁC ĐỒ TỰ ĐỘNG ---")
    # Khách vừa tiêm xong mũi 1 hôm nay
    regimen = scheduler.calculate_next_regimen_date(None, "HEXA-6IN1", datetime.now(), current_dose=1)
    print(f"Hệ thống báo: Mũi tiếp theo là mũi {regimen.get('next_dose_number')} vào ngày {regimen.get('suggested_date')}")
    
    print("\n--- 3. CHẠY TRÌNH QUÉT NHẮC LỊCH (CRONJOB) ---")
    reminders = scheduler.generate_daily_reminders(None)
    print(f"Chuẩn bị gửi SMS cho: {reminders['messages_queued']['reminder_tomorrow']} khách ngày mai đi tiêm.")
    print(f"Báo động quá hạn cho: {reminders['messages_queued']['warning_overdue']} khách lỡ hẹn.")