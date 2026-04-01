"""
chatbot_routes.py
-----------------
API routes cho quản lý chatbot và hội thoại (Chatbot CRUD).

Endpoints:
- POST /chat - Send message to chatbot
- GET /conversations - List conversations
- GET /conversations/{session_id} - Get conversation history
- DELETE /conversations/{session_id} - Delete conversation
- GET /conversations/stats - Get chatbot statistics
- POST /chat/train - Train chatbot (admin)
- GET /intents - Get available intents
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session
from datetime import datetime, date, timedelta
from typing import List, Optional
import uuid
import random

from db_config import get_db
from models import ChatbotConversation, User

router = APIRouter()


# Pydantic Schemas
class ChatMessage(BaseModel):
    message: str
    session_id: Optional[str] = None
    user_id: Optional[int] = None


class ChatResponse(BaseModel):
    response: str
    session_id: str
    intent: Optional[str] = None
    confidence: Optional[float] = None
    suggestions: List[str] = []


class ConversationResponse(BaseModel):
    id: int
    session_id: str
    user_message: str
    bot_response: str
    intent: Optional[str]
    confidence: Optional[float]
    created_at: str
    user_name: Optional[str] = None

    class Config:
        from_attributes = True


# Mock chatbot responses (in production, this would integrate with AI services)
MOCK_RESPONSES = {
    "greeting": [
        "Xin chào! Tôi là trợ lý ảo của hệ thống tiêm chủng thông minh. Tôi có thể giúp gì cho bạn?",
        "Chào bạn! Rất vui được hỗ trợ bạn về các dịch vụ tiêm chủng.",
        "Hello! Tôi là chatbot của SVMS. Bạn cần hỗ trợ gì về tiêm chủng?",
    ],
    "appointment": [
        "Để đặt lịch tiêm chủng, bạn có thể truy cập trang 'Đặt lịch online' hoặc gọi hotline 1900-xxxx.",
        "Bạn muốn đặt lịch tiêm? Vui lòng cung cấp thông tin cá nhân và loại vắc xin bạn muốn.",
        "Đặt lịch tiêm chủng rất đơn giản! Hãy cho tôi biết ngày bạn muốn tiêm và loại vắc xin.",
    ],
    "vaccine_info": [
        "Chúng tôi cung cấp các loại vắc xin: vắc xin COVID-19, vắc xin sởi, vắc xin thủy đậu, vắc xin cúm, v.v.",
        "Thông tin về vắc xin: Tất cả vắc xin đều được nhập khẩu chính hãng và bảo quản theo tiêu chuẩn WHO.",
        "Bạn cần tư vấn về loại vắc xin nào? Tôi có thể cung cấp thông tin chi tiết về liều lượng, tác dụng phụ và giá cả.",
    ],
    "schedule": [
        "Trung tâm hoạt động từ 7:00 - 17:00 các ngày trong tuần, trừ Chủ nhật.",
        "Giờ làm việc: Thứ 2-7: 7:00-17:00, Chủ nhật nghỉ.",
        "Chúng tôi phục vụ tiêm chủng ngoài giờ theo yêu cầu đặc biệt.",
    ],
    "price": [
        "Giá vắc xin dao động từ 200.000đ - 1.500.000đ tùy loại. Vui lòng liên hệ để biết chi tiết.",
        "Chi phí tiêm chủng bao gồm: phí vắc xin, phí khám, phí dịch vụ. Tổng cộng khoảng 300.000đ - 2.000.000đ.",
        "Chúng tôi có chương trình ưu đãi cho tiêm chủng combo và tiêm cho trẻ em.",
    ],
    "location": [
        "Trung tâm tiêm chủng tại: 123 Đường ABC, Quận XYZ, TP.HCM",
        "Địa chỉ: 123 Đường Tiêm Chủng, Phường Vaccine, Quận Health, TP.HCM",
        "Chúng tôi có nhiều cơ sở trên toàn quốc. Bạn ở khu vực nào?",
    ],
    "emergency": [
        "Trong trường hợp khẩn cấp, vui lòng gọi ngay 115 hoặc đến bệnh viện gần nhất.",
        "Nếu có phản ứng phụ nghiêm trọng sau tiêm, hãy đến cơ sở y tế gần nhất ngay lập tức.",
        "Số điện thoại khẩn cấp: 115. Đừng tự ý dùng thuốc khi chưa có chỉ định của bác sĩ.",
    ],
}

DEFAULT_RESPONSES = [
    "Tôi không hiểu rõ câu hỏi của bạn. Bạn có thể mô tả chi tiết hơn không?",
    "Xin lỗi, tôi chưa được lập trình để trả lời câu hỏi này. Vui lòng liên hệ nhân viên hỗ trợ.",
    "Bạn có thể cung cấp thêm thông tin để tôi hỗ trợ tốt hơn không?",
]


def detect_intent(message: str) -> tuple[str, float]:
    """Simple intent detection (in production, use NLP models)"""
    message_lower = message.lower()

    intents = {
        "greeting": ["chào", "hello", "hi", "xin chào", "chào bạn"],
        "appointment": ["đặt lịch", "hẹn tiêm", "lịch tiêm", "appointment", "booking"],
        "vaccine_info": ["vắc xin", "vaccine", "tiêm", "tiêm chủng", "loại vaccine"],
        "schedule": [
            "giờ làm việc",
            "thời gian",
            "schedule",
            "giờ mở cửa",
            "hoạt động",
        ],
        "price": ["giá", "phí", "chi phí", "tiền", "cost", "price"],
        "location": ["địa chỉ", "địa điểm", "ở đâu", "location", "address"],
        "emergency": ["khẩn cấp", "nguy hiểm", "phản ứng", "sốc", "emergency", "sốt"],
    }

    for intent, keywords in intents.items():
        if any(keyword in message_lower for keyword in keywords):
            return intent, 0.8

    return "unknown", 0.3


def generate_response(intent: str, message: str) -> tuple[str, List[str]]:
    """Generate chatbot response based on intent"""
    if intent in MOCK_RESPONSES:
        response = random.choice(MOCK_RESPONSES[intent])
    else:
        response = random.choice(DEFAULT_RESPONSES)

    # Generate suggestions based on intent
    suggestions = []
    if intent == "greeting":
        suggestions = ["Đặt lịch tiêm", "Thông tin vắc xin", "Giờ làm việc"]
    elif intent == "appointment":
        suggestions = ["Xem lịch trống", "Hủy lịch", "Thay đổi lịch"]
    elif intent == "vaccine_info":
        suggestions = ["Vắc xin COVID-19", "Vắc xin trẻ em", "Lịch tiêm cơ bản"]
    elif intent == "schedule":
        suggestions = ["Đặt lịch ngoài giờ", "Lịch nghỉ lễ", "Liên hệ trực tiếp"]
    elif intent == "price":
        suggestions = ["Bảng giá chi tiết", "Chương trình ưu đãi", "Thanh toán online"]
    elif intent == "location":
        suggestions = ["Bản đồ đường đi", "Giờ mở cửa", "Thông tin liên hệ"]
    elif intent == "emergency":
        suggestions = ["Số điện thoại khẩn cấp", "Hướng dẫn sơ cứu", "Liên hệ bác sĩ"]

    return response, suggestions


# Chat Endpoints
@router.post("/chat", response_model=ChatResponse)
def send_message(chat_message: ChatMessage, db: Session = Depends(get_db)):
    """Send message to chatbot and get response"""
    # Generate session ID if not provided
    session_id = chat_message.session_id or str(uuid.uuid4())

    # Detect intent
    intent, confidence = detect_intent(chat_message.message)

    # Generate response
    response, suggestions = generate_response(intent, chat_message.message)

    # Save conversation to database
    conversation = ChatbotConversation(
        session_id=session_id,
        user_id=chat_message.user_id,
        user_message=chat_message.message,
        bot_response=response,
        intent=intent if intent != "unknown" else None,
        confidence=confidence,
    )

    db.add(conversation)
    db.commit()

    return ChatResponse(
        response=response,
        session_id=session_id,
        intent=intent if intent != "unknown" else None,
        confidence=confidence,
        suggestions=suggestions,
    )


# Conversation Management
@router.get("/conversations", response_model=List[ConversationResponse])
def list_conversations(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    session_id: Optional[str] = None,
    user_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """List chatbot conversations"""
    query = db.query(ChatbotConversation).outerjoin(User)

    if session_id:
        query = query.filter(ChatbotConversation.session_id == session_id)
    if user_id:
        query = query.filter(ChatbotConversation.user_id == user_id)
    if start_date:
        query = query.filter(ChatbotConversation.created_at >= start_date)
    if end_date:
        query = query.filter(ChatbotConversation.created_at <= end_date)

    query = query.order_by(ChatbotConversation.created_at.desc())

    conversations = query.offset((page - 1) * limit).limit(limit).all()

    # Add user names
    result = []
    for conv in conversations:
        conv_dict = conv.__dict__.copy()
        conv_dict["user_name"] = conv.user.full_name if conv.user else None
        result.append(ConversationResponse(**conv_dict))

    return result


@router.get("/conversations/{session_id}", response_model=List[ConversationResponse])
def get_conversation_history(session_id: str, db: Session = Depends(get_db)):
    """Get conversation history for a session"""
    conversations = (
        db.query(ChatbotConversation)
        .outerjoin(User)
        .filter(ChatbotConversation.session_id == session_id)
        .order_by(ChatbotConversation.created_at.asc())
        .all()
    )

    result = []
    for conv in conversations:
        conv_dict = conv.__dict__.copy()
        conv_dict["user_name"] = conv.user.full_name if conv.user else None
        result.append(ConversationResponse(**conv_dict))

    return result


@router.delete("/conversations/{session_id}")
def delete_conversation(session_id: str, db: Session = Depends(get_db)):
    """Delete all conversations for a session"""
    deleted_count = (
        db.query(ChatbotConversation)
        .filter(ChatbotConversation.session_id == session_id)
        .delete()
    )

    db.commit()
    return {"message": f"Deleted {deleted_count} conversation(s)"}


# Statistics and Analytics
@router.get("/conversations/stats")
def get_chatbot_stats(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """Get chatbot usage statistics"""
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()

    # Basic stats
    total_conversations = (
        db.query(ChatbotConversation)
        .filter(
            ChatbotConversation.created_at >= start_date,
            ChatbotConversation.created_at <= end_date,
        )
        .count()
    )

    unique_sessions = (
        db.query(ChatbotConversation.session_id)
        .filter(
            ChatbotConversation.created_at >= start_date,
            ChatbotConversation.created_at <= end_date,
        )
        .distinct()
        .count()
    )

    # Intent breakdown
    intent_stats = (
        db.query(ChatbotConversation.intent, db.func.count(ChatbotConversation.id))
        .filter(
            ChatbotConversation.created_at >= start_date,
            ChatbotConversation.created_at <= end_date,
            ChatbotConversation.intent.isnot(None),
        )
        .group_by(ChatbotConversation.intent)
        .all()
    )

    intent_breakdown = {intent: count for intent, count in intent_stats}

    # Daily conversation count
    daily_stats = (
        db.query(
            db.func.date(ChatbotConversation.created_at),
            db.func.count(ChatbotConversation.id),
        )
        .filter(
            ChatbotConversation.created_at >= start_date,
            ChatbotConversation.created_at <= end_date,
        )
        .group_by(db.func.date(ChatbotConversation.created_at))
        .all()
    )

    daily_conversations = {str(date): count for date, count in daily_stats}

    # Average confidence
    avg_confidence = (
        db.query(db.func.avg(ChatbotConversation.confidence))
        .filter(
            ChatbotConversation.created_at >= start_date,
            ChatbotConversation.created_at <= end_date,
            ChatbotConversation.confidence.isnot(None),
        )
        .scalar()
        or 0
    )

    return {
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        },
        "conversations": {
            "total": total_conversations,
            "unique_sessions": unique_sessions,
            "average_per_session": (
                total_conversations / unique_sessions if unique_sessions > 0 else 0
            ),
        },
        "intent_breakdown": intent_breakdown,
        "daily_conversations": daily_conversations,
        "average_confidence": round(avg_confidence, 2),
    }


@router.get("/intents")
def get_available_intents():
    """Get list of available intents"""
    intents = list(MOCK_RESPONSES.keys()) + ["unknown"]
    return {"intents": intents}


# Admin endpoints (would require authentication in production)
@router.post("/chat/train")
def train_chatbot(training_data: dict):
    """Train chatbot with new data (admin only)"""
    # This would integrate with ML training pipelines
    # For now, return a placeholder response
    return {
        "message": "Training initiated",
        "training_data": training_data,
        "status": "pending",
    }


@router.get("/conversations/export")
def export_conversations(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    db: Session = Depends(get_db),
):
    """Export conversations for analysis (admin only)"""
    if not start_date:
        start_date = date.today() - timedelta(days=30)
    if not end_date:
        end_date = date.today()

    conversations = (
        db.query(ChatbotConversation)
        .filter(
            ChatbotConversation.created_at >= start_date,
            ChatbotConversation.created_at <= end_date,
        )
        .order_by(ChatbotConversation.created_at.asc())
        .all()
    )

    # Convert to export format
    export_data = []
    for conv in conversations:
        export_data.append(
            {
                "session_id": conv.session_id,
                "user_id": conv.user_id,
                "timestamp": conv.created_at.isoformat(),
                "user_message": conv.user_message,
                "bot_response": conv.bot_response,
                "intent": conv.intent,
                "confidence": conv.confidence,
            }
        )

    return {
        "export_data": export_data,
        "count": len(export_data),
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
        },
    }
