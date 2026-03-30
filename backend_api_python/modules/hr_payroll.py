import logging
from datetime import datetime, date
from sqlalchemy.orm import Session
from sqlalchemy import func

# Giả định import các Model từ database (Bạn sẽ cần bổ sung bảng Shift, Attendance vào models.py sau)
from database.models import User, UserRole, Appointment, AppointmentStatus

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("HRPayroll")

class HRPayrollService:
    """
    Module xử lý Chia ca, Chấm công, Tính lương và Lợi nhuận phòng khám
    """
    
    # Cấu hình mức lương (Trong thực tế sẽ lưu ở Database để Admin tự đổi)
    BASE_SALARY = 5000000  # Lương cứng 5 triệu/tháng
    SHIFT_ALLOWANCE = 200000  # Phụ cấp 200k/ca trực
    BONUS_PER_SCREENING = 15000  # Bác sĩ khám 1 ca được 15k
    BONUS_PER_INJECTION = 10000  # Điều dưỡng tiêm 1 ca được 10k

    @staticmethod
    def assign_shift(db: Session, user_id: int, shift_date: date, shift_type: str) -> dict:
        """
        Quản lý kéo thả chia ca: Gán nhân viên vào ca Sáng/Chiều
        shift_type: "MORNING" (7h-12h) hoặc "AFTERNOON" (13h-17h)
        """
        # (Giả định có bảng Shift trong DB)
        # new_shift = Shift(user_id=user_id, date=shift_date, type=shift_type)
        # db.add(new_shift)
        # db.commit()
        
        logger.info(f"Đã phân ca {shift_type} ngày {shift_date} cho Nhân viên ID: {user_id}")
        return {"status": "success", "message": "Chia ca thành công!"}

    @staticmethod
    def check_in(db: Session, user_id: int) -> dict:
        """
        Nhân viên tới phòng khám bấm nút Check-in trên hệ thống
        Hệ thống tự động ghi nhận thời gian thực
        """
        now = datetime.now()
        logger.info(f"Nhân viên {user_id} CHECK-IN lúc {now.strftime('%H:%M:%S')}")
        
        # Logic: Quét xem hôm nay nhân viên có ca trực không. 
        # Nếu đi trễ (sau 7h15 hoặc 13h15) -> Đánh dấu đi trễ để trừ lương.
        is_late = False
        if (now.hour == 7 and now.minute > 15) or (now.hour == 13 and now.minute > 15):
            is_late = True
            logger.warning(f"Nhân viên {user_id} đi trễ!")

        return {
            "status": "success", 
            "check_in_time": now.strftime('%Y-%m-%d %H:%M:%S'),
            "is_late": is_late
        }

    @staticmethod
    def calculate_salary(db: Session, user_id: int, month: int, year: int) -> dict:
        """
        Tuyệt chiêu tính lương TỰ ĐỘNG dựa trên hiệu suất làm việc thực tế
        """
        user = db.query(User).filter(User.id == user_id).first()
        if not user:
            return {"status": "error", "message": "Không tìm thấy nhân viên"}

        # 1. Tính số ca trực trong tháng (Giả lập: 22 ca)
        total_shifts = 22 
        shift_income = total_shifts * HRPayrollService.SHIFT_ALLOWANCE

        # 2. Tính tiền hoa hồng (Commission) dựa trên KPI
        commission = 0
        total_tasks_done = 0

        # Nếu là Bác sĩ -> Đếm số ca khám sàng lọc thành công
        if user.role == UserRole.DOCTOR:
            # Code thực tế: Đếm trong bảng ClinicalRecord nơi doctor_id = user_id trong tháng này
            total_tasks_done = 150 # Giả lập bác sĩ khám 150 bé
            commission = total_tasks_done * HRPayrollService.BONUS_PER_SCREENING
            
        # Nếu là Điều dưỡng -> Đếm số mũi tiêm đã thực hiện
        elif user.role == UserRole.NURSE:
            total_tasks_done = 200 # Giả lập điều dưỡng tiêm 200 mũi
            commission = total_tasks_done * HRPayrollService.BONUS_PER_INJECTION

        # 3. Tổng kết lương
        total_salary = HRPayrollService.BASE_SALARY + shift_income + commission

        logger.info(f"Đã tính lương tháng {month}/{year} cho {user.full_name}: {total_salary:,.0f} VNĐ")

        return {
            "user_id": user.id,
            "full_name": user.full_name,
            "role": user.role.value,
            "month": f"{month}/{year}",
            "breakdown": {
                "base_salary": HRPayrollService.BASE_SALARY,
                "shift_allowance": shift_income,
                f"kpi_bonus ({total_tasks_done} ca)": commission
            },
            "total_net_salary": total_salary
        }

    @staticmethod
    def calculate_clinic_profit(db: Session, month: int, year: int) -> dict:
        """
        Hàm tính Lợi nhuận (Profit) để vẽ Biểu đồ Dashboard cho Giám đốc
        Lợi nhuận = Tổng Doanh Thu (Tiền khách trả) - Tổng Chi Phí (Tiền vốn vắc-xin + Tiền lương)
        """
        logger.info(f"Đang tính toán Lợi nhuận hệ thống tháng {month}/{year}...")
        
        # 1. Tính tổng doanh thu (Query sum tiền từ bảng Payment có trạng thái SUCCESS)
        # total_revenue = db.query(func.sum(Payment.amount)).filter(...).scalar()
        total_revenue = 1500000000  # Giả lập: Thu về 1.5 tỷ
        
        # 2. Tính chi phí nhập thuốc (Vốn)
        vaccine_cost = 900000000  # Giả lập vốn thuốc: 900 triệu
        
        # 3. Tính tổng quỹ lương phải trả cho toàn bộ nhân sự
        total_payroll = 150000000  # Giả lập quỹ lương: 150 triệu
        
        # 4. LỢI NHUẬN RÒNG (Net Profit)
        net_profit = total_revenue - vaccine_cost - total_payroll

        return {
            "month": f"{month}/{year}",
            "financial_summary": {
                "total_revenue": total_revenue,
                "cost_of_goods_sold": vaccine_cost,
                "total_payroll": total_payroll,
                "net_profit": net_profit
            },
            "chart_data": { # Data chuẩn bị sẵn để Frontend (Chart.js) vẽ biểu đồ tròn (Pie Chart)
                "labels": ["Chi phí Vắc-xin", "Quỹ Lương", "Lợi Nhuận Ròng"],
                "data": [vaccine_cost, total_payroll, net_profit],
                "colors": ["#e74c3c", "#f1c40f", "#2ecc71"] # Đỏ (Vốn), Vàng (Lương), Xanh (Lãi)
            }
        }

# ==========================================
# TEST NHANH MODULE 
# ==========================================
if __name__ == "__main__":
    # Test tính lợi nhuận cho Dashboard Admin
    hr_service = HRPayrollService()
    profit_report = hr_service.calculate_clinic_profit(None, 4, 2026)
    
    print("\n--- BÁO CÁO TÀI CHÍNH THÁNG ---")
    print(f"Tổng doanh thu: {profit_report['financial_summary']['total_revenue']:,.0f} đ")
    print(f"Lợi nhuận ròng: {profit_report['financial_summary']['net_profit']:,.0f} đ")
    print(f"Dữ liệu vẽ biểu đồ: {profit_report['chart_data']}")