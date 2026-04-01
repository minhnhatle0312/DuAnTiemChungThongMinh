import logging
from datetime import datetime
import json

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("NotificationService")


# ==========================================
# CÁC LOẠI THÔNG BÁO (NOTIFICATION TYPES)
# ==========================================
class NotificationType:
    APPOINTMENT_REMINDER = "NHAC_LICH_TIEM"
    POST_INJECTION_FOLLOWUP = "THEO_DOI_SAU_TIEM"
    EMERGENCY_ALERT = "BAO_DONG_Y_KHOA"
    INVOICE_BILLING = "GUI_HOA_DON"


class NotificationService:
    """
    Module Giao tiếp Khách hàng Đa kênh (Zalo ZNS, SMS, Email)
    """

    def __init__(self):
        # Trong thực tế, bạn sẽ lấy các API Key này từ file biến môi trường (.env)
        self.ZALO_API_KEY = "ZALO_ZNS_SECRET_TOKEN_123"
        self.SMS_API_KEY = "TWILIO_OR_STRINGEE_API_KEY"
        self.EMAIL_SMTP_SERVER = "smtp.sendgrid.net"

    def _send_zalo_zns(self, phone: str, template_id: str, template_data: dict) -> bool:
        """
        Gửi tin nhắn qua Zalo ZNS (Zalo Notification Service).
        Đây là kênh ưu tiên số 1 tại Việt Nam vì giá rẻ, có nút bấm (Call-to-action) đẹp mắt.
        """
        logger.info(f"[ZALO ZNS] Đang gửi mẫu {template_id} tới SĐT {phone}...")
        # TƯƠNG LAI:
        # response = requests.post("https://business.openapi.zalo.me/message/template", json={...})

        # Giả lập logic: 90% khách hàng có dùng Zalo, 10% gửi xịt
        import random

        is_success = random.random() > 0.1

        if is_success:
            logger.info(
                f"✅ [ZALO ZNS] Gửi thành công! Nội dung: {json.dumps(template_data, ensure_ascii=False)}"
            )
            return True
        else:
            logger.warning(
                f"❌ [ZALO ZNS] SĐT {phone} chưa đăng ký Zalo hoặc tắt nhận tin nhắn từ OA."
            )
            return False

    def _send_sms_traditional(self, phone: str, message: str) -> bool:
        """
        Gửi SMS truyền thống (Dùng Twilio, Stringee hoặc eSMS).
        Kênh này đắt hơn Zalo, bị giới hạn ký tự (160 text), nhưng chắc chắn 100% nhận được kể cả đt cùi bắp.
        """
        logger.info(f"[SMS] Đang bắn tin nhắn văn bản tới {phone}...")
        # TƯƠNG LAI:
        # client = Client(ACCOUNT_SID, AUTH_TOKEN)
        # client.messages.create(body=message, from_="+1234567", to=phone)

        logger.info(f"✅ [SMS] Gửi thành công! Nội dung: '{message}'")
        return True

    def _send_email(self, email: str, subject: str, html_content: str) -> bool:
        """
        Gửi Email (Dùng SendGrid hoặc Gmail SMTP).
        Phù hợp để gửi các file nặng như Hóa đơn PDF hoặc Bảng kết quả khám bệnh.
        """
        if not email or "@" not in email:
            logger.error(f"[EMAIL] Địa chỉ email không hợp lệ: {email}")
            return False

        logger.info(f"[EMAIL] Đang gửi thư tới {email}. Tiêu đề: '{subject}'")
        # Logic gửi thư ở đây...
        logger.info("✅ [EMAIL] Gửi thành công!")
        return True

    def dispatch_notification(
        self, user_contact: dict, notif_type: str, data: dict
    ) -> dict:
        """
        Hàm trung tâm (Dispatcher): Tự động phân loại nghiệp vụ và chọn Kênh gửi (Channel) tối ưu nhất.
        """
        phone = user_contact.get("phone")
        email = user_contact.get("email")
        patient_name = data.get("patient_name", "Quý khách")

        logger.info(f"\n--- YÊU CẦU THÔNG BÁO MỚI: {notif_type} cho {patient_name} ---")

        # 1. NGHIỆP VỤ: NHẮC LỊCH TIÊM
        if notif_type == NotificationType.APPOINTMENT_REMINDER:
            zalo_data = {
                "name": patient_name,
                "vaccine": data.get("vaccine_name"),
                "time": data.get("time"),
                "note": "Vui lòng cho bé ăn no trước khi tiêm.",
            }
            sms_fallback_msg = f"SVMS Nhac nho: Be {patient_name} co lich tiem {data.get('vaccine_name')} vao {data.get('time')}. Vui long den dung gio!"

            # Cơ chế Fallback (Dự phòng thông minh)
            if not self._send_zalo_zns(phone, "TEMPLATE_NHAC_LICH", zalo_data):
                logger.info("Chuyển hướng sang gửi SMS dự phòng...")
                self._send_sms_traditional(phone, sms_fallback_msg)

        # 2. NGHIỆP VỤ: THEO DÕI SAU TIÊM 24H (Tương tác 2 chiều)
        elif notif_type == NotificationType.POST_INJECTION_FOLLOWUP:
            zalo_data = {
                "name": patient_name,
                "action_button": "BÁO CÁO TÌNH TRẠNG BÉ",  # Zalo cho phép gắn nút bấm để khách mở App
            }
            sms_msg = f"SVMS Cham Soc: Da 24h sau tiem. Neu be {patient_name} sot cao >38.5 do hoac quay khoc, LH ngay: 19008888"

            if not self._send_zalo_zns(phone, "TEMPLATE_CHAM_SOC", zalo_data):
                self._send_sms_traditional(phone, sms_msg)

        # 3. NGHIỆP VỤ: GỬI HÓA ĐƠN KẾT TOÁN (Gửi Email)
        elif notif_type == NotificationType.INVOICE_BILLING:
            subject = (
                f"Hóa đơn tiêm chủng - Hệ thống SVMS - Giao dịch {data.get('txn_id')}"
            )
            html = f"<h3>Cảm ơn {patient_name} đã sử dụng dịch vụ.</h3><p>Vui lòng xem hóa đơn đính kèm.</p>"

            # Ưu tiên Email để lưu trữ chứng từ
            email_sent = self._send_email(email, subject, html)

            # Vẫn bắn 1 tin Zalo báo hiệu đã xuất hóa đơn
            self._send_zalo_zns(
                phone, "TEMPLATE_HOA_DON", {"amount": data.get("amount")}
            )

        # 4. NGHIỆP VỤ: CẤP CỨU Y KHOA (Emergency - Bắn mọi kênh)
        elif notif_type == NotificationType.EMERGENCY_ALERT:
            # BỔ SUNG: Ràng buộc số điện thoại bác sĩ, nếu thiếu thì gọi số tổng đài cấp cứu
            doctor_phone = data.get("doctor_phone") or "1900_CAP_CUU (1900115)"

            urgent_msg = f"🚨 BAO DONG KHOA CAP CUU: Benh nhan {patient_name} dang co dau hieu soc phan ve. Nhom mau: {data.get('blood_type', 'Chua ro')}. Tinh trang: {data.get('symptoms')}. YEU CAU HO_TRO NGAY!"
            self._send_sms_traditional(doctor_phone, urgent_msg)

            # Đã cấp cứu thì nên bắn luôn cho cả quản lý/giám đốc (Tùy chọn thêm)
            logger.warning("ĐÃ KÍCH HOẠT QUY TRÌNH BÁO ĐỘNG ĐỎ Y KHOA!")


# ==========================================
# KHU VỰC TEST NHANH
# ==========================================
if __name__ == "__main__":
    notifier = NotificationService()

    # Giả lập thông tin liên lạc của khách
    customer_contact = {"phone": "0987654321", "email": "khachhang@example.com"}

    # Kịch bản 1: AI Cronjob quét ra ngày mai bé đi tiêm (Gọi từ scheduling.py)
    notifier.dispatch_notification(
        user_contact=customer_contact,
        notif_type=NotificationType.APPOINTMENT_REMINDER,
        data={
            "patient_name": "Bé Mộc Trà",
            "vaccine_name": "Phế cầu Synflorix",
            "time": "08:30 Ngày 20/05/2026",
        },
    )

    print("-" * 50)

    # Kịch bản 2: Khách hàng thanh toán xong, xuất file PDF (Gọi từ billing_pdf.py)
    notifier.dispatch_notification(
        user_contact=customer_contact,
        notif_type=NotificationType.INVOICE_BILLING,
        data={
            "patient_name": "Trần Thị A",
            "txn_id": "TXN-9999",
            "amount": "1,050,000đ",
        },
    )

    print("-" * 50)

    # Kịch bản 3: AI Chatbot nhận diện từ khóa "Tím tái" (Gọi từ chatbot_engine.py)
    notifier.dispatch_notification(
        user_contact={"phone": "0987654321"},  # SĐT Mẹ bé
        notif_type=NotificationType.EMERGENCY_ALERT,
        data={
            "patient_name": "Bé Mộc Trà",
            "symptoms": "Tim tai, kho tho",
            "doctor_phone": "0900111222",
            "blood_type": "O+",
        },
    )
