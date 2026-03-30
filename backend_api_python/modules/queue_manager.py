import logging
from datetime import datetime
from typing import List, Dict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("QueueManager")

class QueueStatus:
    WAITING = "Đang chờ"
    CALLED = "Đang phục vụ"
    COMPLETED = "Đã xong"
    SKIPPED = "Bỏ qua"

class QueueServiceType:
    SCREENING = "KHAM_SANG_LOC"    
    INJECTION = "TIEM_CHUNG"       
    OBSERVATION = "THEO_DOI_30P"   

class SmartQueueManager:
    """Thuật toán Xếp số và Điều phối luồng bệnh nhân tự động (Singleton Pattern)"""
    
    _instance = None
    
    # Thiết kế Singleton để đảm bảo không bị loạn số thứ tự khi chạy nhiều luồng
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SmartQueueManager, cls).__new__(cls)
            cls._instance.daily_counters = {
                QueueServiceType.SCREENING: 0,
                QueueServiceType.INJECTION: 0
            }
            cls._instance.waiting_list = []
            logger.info("Đã khởi tạo Hàng đợi Hệ thống (In-memory Queue)")
        return cls._instance

    def issue_ticket(self, patient_id: str, patient_name: str, service_type: str, age_months: int, is_vip: bool = False) -> dict:
        """Cấp số thứ tự ưu tiên (Trẻ < 6 tháng hoặc VIP được chen ngang)"""
        self.daily_counters[service_type] += 1
        
        prefix = "A" if service_type == QueueServiceType.SCREENING else "B"
        ticket_number = f"{prefix}{self.daily_counters[service_type]:03d}"
        
        priority_score = 0
        if is_vip: priority_score += 100
        if age_months <= 6: priority_score += 50
        
        ticket_info = {
            "ticket_number": ticket_number,
            "patient_id": patient_id,
            "patient_name": patient_name,
            "service_type": service_type,
            "status": QueueStatus.WAITING,
            "priority_score": priority_score,
            "issued_at": datetime.now().strftime("%H:%M:%S")
        }
        
        self.waiting_list.append(ticket_info)
        self.waiting_list.sort(key=lambda x: x["priority_score"], reverse=True)
        
        logger.info(f"Đã cấp vé {ticket_number} cho {patient_name} (Điểm ưu tiên: {priority_score})")
        return ticket_info

    def get_live_tv_dashboard(self) -> dict:
        """API cấp dữ liệu cho Màn hình Tivi tại sảnh"""
        called = [q for q in self.waiting_list if q["status"] == QueueStatus.CALLED]
        waiting = [q for q in self.waiting_list if q["status"] == QueueStatus.WAITING]
        
        return {
            "now_serving": called[:4],
            "waiting_list_screening": [q["ticket_number"] for q in waiting if q["service_type"] == QueueServiceType.SCREENING][:5],
            "waiting_list_injection": [q["ticket_number"] for q in waiting if q["service_type"] == QueueServiceType.INJECTION][:5]
        }