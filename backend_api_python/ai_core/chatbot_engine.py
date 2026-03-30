import re
import json
from datetime import datetime
import logging

# Thiết lập logging để theo dõi lỗi hoặc lịch sử chat
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ChatbotEngine")

class SmartVaccineChatbot:
    def __init__(self):
        """
        Khởi tạo Bộ não Chatbot.
        Trong thực tế, bạn có thể load model AI (NLP transformers) ở đây.
        """
        self.bot_name = "SVMS Assistant"
        
        # 1. TỪ KHÓA CẤP CỨU (Emergency Keywords) - Ưu tiên cao nhất trong y tế
        self.emergency_keywords = [
            "khó thở", "tím tái", "co giật", "sốt cao", "sốc", 
            "phát ban toàn thân", "ngất", "không thở được"
        ]

        # 2. TẬP LUẬT NHẬN DIỆN Ý ĐỊNH (Intent Regex Patterns)
        # Tương lai có thể thay bằng Model AI phân loại văn bản (Text Classification)
        self.intents = {
            "hoi_gia_vacxin": r"(giá|bao nhiêu tiền|chi phí).*(vắc xin|mũi tiêm|thuốc)",
            "hoi_lich_tiem": r"(lịch tiêm|bao giờ tiêm|nhắc lịch|khi nào tiêm)",
            "hoi_dia_diem": r"(địa chỉ|ở đâu|chỉ đường|gần nhất|cơ sở)",
            "bao_cao_phan_ung": r"(sốt|đau|sưng|nhức|quấy khóc).*(sau tiêm|mới tiêm|hôm qua)",
            "chao_hoi": r"^(hello|chào|hi|xin chào)",
            "dat_lich": r"(đặt lịch|đăng ký|book lịch|muốn tiêm)"
        }

        # 3. KỊCH BẢN TRẢ LỜI MẪU (Fallback & Static Responses)
        self.static_responses = {
            "chao_hoi": "Chào bạn, tôi là Trợ lý ảo của Hệ thống Tiêm chủng Thông minh. Tôi có thể giúp gì cho bạn? (Ví dụ: Tra cứu giá, Xem lịch tiêm, Báo cáo phản ứng sau tiêm...)",
            "khong_hieu": "Xin lỗi, tôi chưa hiểu ý bạn. Bạn có thể nói rõ hơn được không, hoặc gõ 'Gặp nhân viên' để tôi kết nối bạn với trực ban y tế nhé."
        }

    def _check_emergency(self, text: str) -> bool:
        """Kiểm tra xem tin nhắn có chứa dấu hiệu nguy hiểm tính mạng không"""
        text_lower = text.lower()
        for word in self.emergency_keywords:
            if word in text_lower:
                return True
        return False

    def _predict_intent(self, text: str) -> str:
        """Dự đoán ý định người dùng (Tương lai thay bằng AI Model)"""
        text_lower = text.lower()
        for intent, pattern in self.intents.items():
            if re.search(pattern, text_lower):
                return intent
        return "unknown"

    def process_message(self, user_id: str, message: str) -> dict:
        """
        Hàm chính (Main Entry Point) để xử lý tin nhắn từ Frontend/Mobile App gửi lên.
        Trả về Dictionary chuẩn để chuyển thành JSON.
        """
        logger.info(f"Received message from {user_id}: {message}")
        
        # BƯỚC 1: XÉT DUYỆT CẤP CỨU Y TẾ
        if self._check_emergency(message):
            return self._build_response(
                text="CẢNH BÁO: Hệ thống nhận thấy dấu hiệu nguy hiểm. Xin hãy đưa bệnh nhân đến cơ sở y tế gần nhất hoặc gọi ngay Cấp cứu 115. Bác sĩ trực đã được thông báo!",
                action="TRIGGER_EMERGENCY_ALARM", # Gửi lệnh này về Frontend để chớp màn hình đỏ
                urgent=True
            )

        # BƯỚC 2: NHẬN DIỆN Ý ĐỊNH NGƯỜI DÙNG
        intent = self._predict_intent(message)
        logger.info(f"Predicted Intent: {intent}")

        # BƯỚC 3: XỬ LÝ THEO Ý ĐỊNH VÀ GỌI MODULE KHÁC (Integration Points)
        if intent == "chao_hoi":
            return self._build_response(text=self.static_responses["chao_hoi"])
            
        elif intent == "hoi_gia_vacxin":
            # TƯƠNG LAI: Lấy mã vắc xin từ message và gọi module inventory.py
            # vd: price = inventory.get_price("phế cầu")
            return self._build_response(
                text="Để xem bảng giá chi tiết, vui lòng truy cập mục 'Danh mục Vắc-xin' hoặc cho tôi biết tên loại Vắc-xin bạn muốn hỏi (Ví dụ: Giá vắc xin Phế cầu).",
                action="OPEN_PRICE_LIST_MODAL" # Gửi lệnh mở Popup bảng giá trên Web/App
            )

        elif intent == "hoi_lich_tiem":
            # TƯƠNG LAI: Gọi module scheduling.py để check database
            # vd: schedule = scheduling.get_user_schedule(user_id)
            return self._build_response(
                text="Tôi đang tra cứu hồ sơ của bạn... Mũi tiêm tiếp theo của bé là Vắc-xin 6 trong 1, dự kiến vào ngày 15/04/2026.",
                data={"next_vaccine": "Hexaxim 6in1", "date": "15/04/2026"},
                action="SHOW_SCHEDULE_WIDGET"
            )

        elif intent == "hoi_dia_diem":
            # TƯƠNG LAI: Gọi module utils/map_helper.py kết hợp GPS user
            return self._build_response(
                text="Hệ thống có 5 cơ sở. Dựa trên vị trí của bạn, cơ sở gần nhất là: 123 Đường Y Tế, Quận 1. Bạn có muốn xem bản đồ không?",
                action="OPEN_MAP_DIRECTIONS"
            )
            
        elif intent == "bao_cao_phan_ung":
            return self._build_response(
                text="Tôi đã ghi nhận triệu chứng. Vui lòng theo dõi nhiệt độ của bé thường xuyên. Nếu bé sốt trên 38.5 độ hoặc quấy khóc kéo dài, hãy báo lại ngay cho tôi nhé.",
                action="LOG_SIDE_EFFECT_TO_DB" # Gọi API lưu vào hồ sơ y tế
            )
            
        elif intent == "dat_lich":
            return self._build_response(
                text="Dạ vâng, để đặt lịch, bạn vui lòng chọn ngày và loại vắc-xin ở biểu mẫu bên dưới nhé.",
                action="OPEN_BOOKING_FORM"
            )

        # BƯỚC 4: FALLBACK (Không hiểu)
        return self._build_response(text=self.static_responses["khong_hieu"])

    def _build_response(self, text: str, action: str = "NONE", data: dict = None, urgent: bool = False) -> dict:
        """Hàm Helper để đóng gói dữ liệu trả về Frontend theo chuẩn nhất quán"""
        return {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "reply_text": text,
            "system_action": action, # Lệnh cho Frontend (vd: Mở popup, mở Map, kêu còi)
            "payload_data": data if data else {}, # Dữ liệu đính kèm (vd: giá tiền, ngày tháng)
            "is_emergency": urgent
        }

# ==========================================
# KHU VỰC TEST NHANH (Chỉ chạy khi test trực tiếp file này)
# ==========================================
if __name__ == "__main__":
    chatbot = SmartVaccineChatbot()
    
    # Giả lập ID người dùng đang đăng nhập App
    test_user_id = "USER_001_MOM"
    
    print("--- TEST CASE 1: Chào hỏi ---")
    res1 = chatbot.process_message(test_user_id, "Xin chào chatbot")
    print(json.dumps(res1, indent=2, ensure_ascii=False))
    
    print("\n--- TEST CASE 2: Hỏi lịch tiêm (Kích hoạt Widget) ---")
    res2 = chatbot.process_message(test_user_id, "Bao giờ con tôi phải tiêm mũi tiếp theo?")
    print(json.dumps(res2, indent=2, ensure_ascii=False))

    print("\n--- TEST CASE 3: TÌNH HUỐNG CẤP CỨU Y TẾ ---")
    res3 = chatbot.process_message(test_user_id, "Trời ơi bé nhà mình tiêm xong về bị tím tái khó thở quá!!!")
    print(json.dumps(res3, indent=2, ensure_ascii=False))