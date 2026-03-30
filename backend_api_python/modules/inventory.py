import logging
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import asc

# Import Models từ thư mục database
from database.models import VaccineBatch, VaccineCatalog

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("InventoryService")

class InventoryService:
    """
    Module Lõi Quản lý Kho Vắc-xin & Dây chuyền lạnh (Cold Chain)
    """

    @staticmethod
    def get_fefo_batch(db: Session, vaccine_id: int) -> VaccineBatch:
        """
        Thuật toán FEFO (Hết hạn trước - Xuất trước):
        Tìm lô thuốc của loại vắc-xin này đang còn hàng (available_stock > 0)
        và ưu tiên chọn Lô có Hạn sử dụng (expiry_date) gần nhất.
        """
        batch = db.query(VaccineBatch)\
            .filter(VaccineBatch.vaccine_id == vaccine_id, VaccineBatch.available_stock > 0)\
            .order_by(asc(VaccineBatch.expiry_date))\
            .first()
        return batch

    @staticmethod
    def lock_stock_temporarily(db: Session, vaccine_id: int, quantity: int = 1) -> dict:
        """
        Nghiệp vụ "Giữ chỗ" (Pending): 
        Khi bệnh nhân bấm "Đặt lịch", hệ thống khóa tạm 1 liều thuốc.
        Chưa trừ hẳn khỏi kho, để lỡ khách không thanh toán thì trả lại.
        """
        logger.info(f"Đang tìm {quantity} liều cho Vắc-xin {vaccine_id}...")
        
        # 1. Tìm lô thuốc theo chuẩn FEFO
        batch = InventoryService.get_fefo_batch(db, vaccine_id)
        
        if not batch:
            logger.error(f"HẾT HÀNG: Không tìm thấy lô nào khả dụng cho {vaccine_id}")
            return {"status": "error", "message": "Rất tiếc, vắc-xin này hiện đang tạm hết hàng!"}
            
        if batch.available_stock < quantity:
            return {"status": "error", "message": f"Số lượng trong kho không đủ. Chỉ còn {batch.available_stock} liều."}

        # 2. Thực hiện "Khóa" (Locking)
        batch.available_stock -= quantity
        batch.pending_stock += quantity
        
        db.commit()
        logger.info(f"Đã KHÓA TẠM {quantity} liều từ Lô {batch.batch_number} (Còn khả dụng: {batch.available_stock})")
        
        return {
            "status": "success", 
            "message": "Đã giữ chỗ thành công", 
            "locked_batch_id": batch.id,
            "locked_batch_number": batch.batch_number
        }

    @staticmethod
    def confirm_stock_deduction(db: Session, batch_id: int, quantity: int = 1) -> dict:
        """
        Khách đã thanh toán thành công (hoặc bác sĩ đã tiêm xong) -> Trừ hẳn khỏi kho vật lý
        """
        batch = db.query(VaccineBatch).filter(VaccineBatch.id == batch_id).first()
        if not batch or batch.pending_stock < quantity:
            return {"status": "error", "message": "Lỗi đồng bộ tồn kho!"}
            
        # Trừ số lượng đang chờ (pending) và trừ số lượng vật lý thực tế (total)
        batch.pending_stock -= quantity
        batch.total_stock -= quantity
        
        db.commit()
        logger.info(f"Đã TRỪ HẲN {quantity} liều khỏi Lô {batch.batch_number}. Tồn thực tế: {batch.total_stock}")
        return {"status": "success", "message": "Đã trừ kho thành công."}

    @staticmethod
    def release_locked_stock(db: Session, batch_id: int, quantity: int = 1) -> dict:
        """
        Khách hủy lịch hoặc quá 15 phút không thanh toán -> Trả lại thuốc lên kệ cho người khác mua
        """
        batch = db.query(VaccineBatch).filter(VaccineBatch.id == batch_id).first()
        if batch and batch.pending_stock >= quantity:
            batch.pending_stock -= quantity
            batch.available_stock += quantity
            db.commit()
            logger.info(f"Đã HOÀN TRẢ {quantity} liều về Lô {batch.batch_number}.")
            return {"status": "success"}
        return {"status": "error"}

    @staticmethod
    def check_inventory_health(db: Session) -> dict:
        """
        Quét toàn bộ kho để tìm "bom nổ chậm": Lô sắp hết hạn hoặc Lô sắp hết hàng.
        Phục vụ cho tính năng Dashboard Cảnh báo của Quản lý.
        """
        logger.info("Đang quét sức khỏe toàn bộ Kho Vắc-xin...")
        alerts = []
        today = datetime.now().date()
        warning_date = today + timedelta(days=30) # Ngưỡng cảnh báo: Còn 30 ngày nữa hết hạn

        # Quét 1: Cảnh báo Cận Date (Sắp hết hạn)
        expiring_batches = db.query(VaccineBatch).filter(
            VaccineBatch.expiry_date <= warning_date,
            VaccineBatch.total_stock > 0
        ).all()
        
        for batch in expiring_batches:
            days_left = (batch.expiry_date - today).days
            alerts.append({
                "type": "DANGER" if days_left <= 7 else "WARNING",
                "message": f"Lô {batch.batch_number} sắp hết hạn trong {days_left} ngày nữa! Tồn: {batch.total_stock} liều.",
                "action": "PROMOTION" # Gợi ý AI: Chạy chiến dịch giảm giá để đẩy hàng nhanh
            })

        # Quét 2: Cảnh báo Sắp Hết Hàng (Cần nhập gấp)
        low_stock_threshold = 20 # Dưới 20 liều là báo động
        low_stock_batches = db.query(VaccineBatch).filter(VaccineBatch.available_stock <= low_stock_threshold).all()
        
        for batch in low_stock_batches:
            alerts.append({
                "type": "URGENT_RESTOCK",
                "message": f"Lô {batch.batch_number} chỉ còn {batch.available_stock} liều. Nguy cơ cháy hàng!",
                "action": "ORDER_SUPPLIER"
            })

        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "total_alerts": len(alerts),
            "alerts": alerts
        }

    @staticmethod
    def simulate_cold_chain_sensor(batch_number: str, current_temp: float) -> dict:
        """
        Giả lập nhận tín hiệu từ Cảm biến nhiệt độ IoT gắn trong tủ lạnh.
        Nếu nhiệt độ > 8°C hoặc < 2°C, hệ thống phải phát còi báo động ngay.
        """
        logger.info(f"Tín hiệu cảm biến Lô {batch_number}: Nhiệt độ hiện tại {current_temp}°C")
        
        if current_temp < 2.0 or current_temp > 8.0:
            logger.error(f"🚨 BÁO ĐỘNG DÂY CHUYỀN LẠNH: Lô {batch_number} vượt ngưỡng nhiệt độ an toàn!")
            # TƯƠNG LAI: Đoạn này sẽ gọi hệ thống SMS nhắn tin gọi Giám đốc dậy giữa đêm
            return {
                "status": "CRITICAL",
                "message": f"Nhiệt độ {current_temp}°C nằm ngoài phổ 2-8°C. Yêu cầu kiểm tra tủ lạnh ngay lập tức!",
                "action": "LOCK_BATCH" # AI khuyên: Khóa Lô này lại không cho tiêm để chờ kiểm định chất lượng
            }
        
        return {"status": "NORMAL", "message": "Nhiệt độ ổn định."}

# ==========================================
# KHU VỰC TEST NHANH 
# ==========================================
if __name__ == "__main__":
    inventory = InventoryService()
    
    print("\n--- TEST CẢNH BÁO NHIỆT ĐỘ KHO LẠNH ---")
    res_temp_ok = inventory.simulate_cold_chain_sensor("HEXA-A1", 5.5)
    print(res_temp_ok['message'])
    
    res_temp_bad = inventory.simulate_cold_chain_sensor("ROTA-B2", 9.2) # Mất điện, tủ nóng lên 9 độ
    print(f"Cảnh báo: {res_temp_bad['status']} - {res_temp_bad['message']}")
    
    # (Để test các hàm giữ chỗ, bạn cần có DB đã tạo mẫu dữ liệu)