"""
chatbot_engine.py
-----------------
Conversational AI Engine cho hệ thống SVMS Pro.

Chức năng:
- Nhận tin nhắn người dùng
- Phân tích intent
- Gọi nghiệp vụ tương ứng
- Trả về phản hồi phù hợp theo vai trò
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime

# ============================================================
# 1. DATA STRUCTURE
# ============================================================


@dataclass
class ChatMessage:
    sender_id: Optional[int]
    sender_role: str  # CUSTOMER / STAFF / ADMIN
    text: str
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ChatContext:
    user_id: Optional[int]
    role: str
    session_id: str
    last_intent: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ChatResponse:
    text: str
    actions: List[Dict[str, Any]] = field(default_factory=list)
    confidence: float = 1.0


# ============================================================
# 2. INTENT ENUM
# ============================================================


class ChatIntent:
    GREETING = "GREETING"
    BOOK_APPOINTMENT = "BOOK_APPOINTMENT"
    CHECK_APPOINTMENT = "CHECK_APPOINTMENT"
    QUEUE_STATUS = "QUEUE_STATUS"
    INVENTORY_CHECK = "INVENTORY_CHECK"
    BILLING_INFO = "BILLING_INFO"
    HR_INFO = "HR_INFO"
    HELP = "HELP"
    UNKNOWN = "UNKNOWN"


# ============================================================
# 3. INTENT DETECTOR (RULE-BASED – CÓ THỂ THAY BẰNG AI)
# ============================================================


class IntentDetector:

    def detect(self, message: str) -> str:
        msg = message.lower()

        if any(k in msg for k in ["xin chào", "hello", "hi"]):
            return ChatIntent.GREETING
        if "đặt lịch" in msg or "đăng ký tiêm" in msg:
            return ChatIntent.BOOK_APPOINTMENT
        if "lịch hẹn" in msg:
            return ChatIntent.CHECK_APPOINTMENT
        if "hàng đợi" in msg or "tới lượt" in msg:
            return ChatIntent.QUEUE_STATUS
        if "tồn kho" in msg or "vắc xin còn" in msg:
            return ChatIntent.INVENTORY_CHECK
        if "hóa đơn" in msg or "thanh toán" in msg:
            return ChatIntent.BILLING_INFO
        if "lương" in msg or "nhân sự" in msg:
            return ChatIntent.HR_INFO
        if "giúp" in msg or "hướng dẫn" in msg:
            return ChatIntent.HELP

        return ChatIntent.UNKNOWN


# ============================================================
# 4. HANDLER CƠ BẢN
# ============================================================


class BaseHandler:
    def handle(self, message: ChatMessage, context: ChatContext) -> ChatResponse:
        raise NotImplementedError


class GreetingHandler(BaseHandler):
    def handle(self, message, context):
        return ChatResponse(
            text="Xin chào! Tôi là trợ lý SVMS Pro. Tôi có thể hỗ trợ bạn đặt lịch, kiểm tra hàng đợi, hóa đơn và nhiều hơn nữa."
        )


class HelpHandler(BaseHandler):
    def handle(self, message, context):
        return ChatResponse(
            text=(
                "Bạn có thể hỏi tôi về:\n"
                "- Đặt lịch tiêm\n"
                "- Kiểm tra lịch hẹn\n"
                "- Trạng thái hàng đợi\n"
                "- Hóa đơn & thanh toán\n"
                "- Thông tin nhân sự"
            )
        )


class FallbackHandler(BaseHandler):
    def handle(self, message, context):
        return ChatResponse(
            text="Xin lỗi, tôi chưa hiểu yêu cầu của bạn. Bạn có thể diễn đạt lại hoặc gõ 'giúp' để xem các chức năng."
        )


# ============================================================
# 5. CHATBOT ENGINE
# ============================================================


class ChatbotEngine:

    def __init__(self):
        self.detector = IntentDetector()
        self.handlers: Dict[str, BaseHandler] = {
            ChatIntent.GREETING: GreetingHandler(),
            ChatIntent.HELP: HelpHandler(),
            ChatIntent.UNKNOWN: FallbackHandler(),
        }

    def register_handler(self, intent: str, handler: BaseHandler):
        self.handlers[intent] = handler

    def process(self, message: ChatMessage, context: ChatContext) -> ChatResponse:

        intent = self.detector.detect(message.text)
        context.last_intent = intent

        handler = self.handlers.get(intent, self.handlers[ChatIntent.UNKNOWN])
        response = handler.handle(message, context)

        return response
