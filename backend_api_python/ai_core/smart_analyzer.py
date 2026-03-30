import random
from datetime import datetime, timedelta
import logging

# Trong dự án thực tế, bạn sẽ import thư viện AI/Data thực thụ ở đây:
# import pandas as pd
# import numpy as np
# from sklearn.linear_model import LinearRegression

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("SmartAnalyzer")

class SmartAnalyzer:
    def __init__(self):
        """
        Khởi tạo Bộ phân tích thông minh.
        Nơi đây sẽ load các mô hình Machine Learning đã được huấn luyện (pre-trained models).
        """
        self.system_name = "SVMS AI Analytics"
        logger.info("Smart Analyzer Initialized. Ready for data crunching.")

    def analyze_peak_hours(self, clinic_id: str, days_back: int = 30) -> dict:
        """
        AI Phân tích giờ cao điểm dựa trên lịch sử check-in của bệnh nhân.
        Phục vụ cho module hr_payroll.py (Chia ca trực tự động).
        """
        logger.info(f"Analyzing peak hours for clinic {clinic_id} over the last {days_back} days.")
        
        # GIẢ LẬP THUẬT TOÁN AI (Thực tế sẽ query từ Database bảng LichHen)
        # Giờ mở cửa: 7h sáng đến 17h chiều (10 tiếng)
        hours = [f"{h}:00" for h in range(7, 18)]
        
        # AI nhận diện quy luật: Sáng sớm (8h-10h) và đầu giờ chiều (14h) thường đông nhất do tâm lý đưa con đi tiêm.
        patient_traffic = [15, 45, 60, 50, 20, 10, 15, 40, 35, 20, 5] 

        # Đóng gói dữ liệu chuẩn format của Chart.js cho Frontend vẽ biểu đồ Đường (Line Chart)
        return {
            "chart_type": "line",
            "title": "Biểu đồ phân bổ bệnh nhân theo khung giờ",
            "labels": hours,
            "datasets": [
                {
                    "label": "Số lượng bệnh nhân trung bình",
                    "data": patient_traffic,
                    "borderColor": "#3498db", # Màu xanh dương y tế
                    "backgroundColor": "rgba(52, 152, 219, 0.2)"
                }
            ],
            "ai_insight": "Phát hiện quá tải vào khung giờ 08:00 - 10:00. Đề xuất tăng cường thêm 2 Điều dưỡng và 1 Bác sĩ khám sàng lọc vào ca sáng."
        }

    def predict_revenue(self, current_month_data: list) -> dict:
        """
        AI Dự báo doanh thu tháng tới dựa trên hồi quy tuyến tính (Linear Regression).
        """
        logger.info("Running Revenue Prediction Model...")
        
        # TƯƠNG LAI: 
        # df = pd.DataFrame(current_month_data)
        # model = LinearRegression().fit(df[['day']], df['revenue'])
        # predicted_revenue = model.predict([[next_month_days]])

        # Giả lập dữ liệu trả về cho Frontend vẽ biểu đồ Cột (Bar Chart)
        months = ["Tháng 1", "Tháng 2", "Tháng 3", "Tháng 4 (Dự kiến)"]
        historical_revenue = [1200000000, 1500000000, 1350000000] # VNĐ
        
        # Thuật toán dự báo đơn giản: Lấy trung bình + Yếu tố tăng trưởng 10%
        predicted_value = int((sum(historical_revenue) / len(historical_revenue)) * 1.1)
        full_data = historical_revenue + [predicted_value]

        return {
            "chart_type": "bar",
            "title": "Doanh thu Tiêm chủng (VNĐ)",
            "labels": months,
            "datasets": [
                {
                    "label": "Doanh thu thực tế",
                    "data": full_data,
                    "predicted_index": 3 # Đánh dấu cột thứ 4 là dữ liệu ảo để Frontend tô màu khác (VD: màu xám gạch chéo)
                }
            ],
            "ai_insight": f"Dự báo doanh thu tháng 4 đạt khoảng {predicted_value:,.0f} VNĐ, tăng trưởng nhẹ do bắt đầu vào đợt chích nhắc lại Phế cầu."
        }

    def forecast_vaccine_demand(self, current_month: int) -> dict:
        """
        AI Phân tích chu kỳ dịch tễ học và thời tiết để đề xuất nhập kho.
        Phục vụ cho module inventory.py.
        """
        logger.info("Forecasting vaccine demand based on seasonality...")
        
        # Bộ quy tắc dịch tễ học cơ bản (Expert System Rules)
        seasonal_risks = {
            # Mùa mưa/Hè (Tháng 5-8): Sốt xuất huyết, Cúm, Viêm não Nhật Bản
            "rainy_season": ["Vắc-xin Cúm Vaxigrip", "Viêm não Nhật Bản Imojev"],
            # Mùa lạnh/Đông Xuân (Tháng 10-2): Sởi, Thủy đậu, Phế cầu
            "cold_season": ["Vắc-xin Sởi-Quai bị-Rubella (MMR)", "Phế cầu Synflorix", "Thủy đậu Varivax"]
        }

        recommended_restock = []
        warning_msg = ""

        if 5 <= current_month <= 8:
            recommended_restock = seasonal_risks["rainy_season"]
            warning_msg = "Chuẩn bị bước vào mùa mưa. Nguy cơ bùng phát bệnh lây qua muỗi và hô hấp."
        elif 10 <= current_month <= 12 or 1 <= current_month <= 2:
            recommended_restock = seasonal_risks["cold_season"]
            warning_msg = "Thời tiết chuyển lạnh. Trẻ em dễ mắc các bệnh hô hấp và bệnh truyền nhiễm mùa Đông Xuân."
        else:
            recommended_restock = ["Vắc-xin Rota (Tiêu chảy)", "6 trong 1 Hexaxim"] # Nhập đều đặn các mũi cơ bản
            warning_msg = "Thời tiết ổn định, tập trung đảm bảo tồn kho các mũi tiêm cơ bản cho trẻ sơ sinh."

        return {
            "alert_level": "WARNING" if current_month in [11, 12, 1, 6, 7] else "NORMAL",
            "current_month": current_month,
            "epidemiology_context": warning_msg,
            "ai_recommendation": {
                "action": "RESTOCK_URGENT",
                "items": recommended_restock,
                "suggested_quantity_increase": "25%" # Khuyên tăng 25% lượng nhập so với tháng trước
            }
        }

# ==========================================
# KHU VỰC TEST NHANH 
# ==========================================
if __name__ == "__main__":
    analyzer = SmartAnalyzer()
    
    print("--- 1. TEST PHÂN TÍCH GIỜ CAO ĐIỂM ---")
    peak_data = analyzer.analyze_peak_hours("CLINIC_HCM_01")
    print(f"Insight từ AI: {peak_data['ai_insight']}\n")
    
    print("--- 2. TEST DỰ BÁO DOANH THU ---")
    revenue_data = analyzer.predict_revenue([])
    print(f"Insight từ AI: {revenue_data['ai_insight']}\n")
    
    print("--- 3. TEST DỰ BÁO NHU CẦU VẮC XIN THEO MÙA ---")
    current_m = datetime.now().month
    demand_data = analyzer.forecast_vaccine_demand(current_m)
    print(f"Bối cảnh dịch tễ: {demand_data['epidemiology_context']}")
    print(f"AI Khuyên nhập ngay: {', '.join(demand_data['ai_recommendation']['items'])}")
    print(f"Tăng số lượng nhập: {demand_data['ai_recommendation']['suggested_quantity_increase']}")