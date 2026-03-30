import os
import logging
from datetime import datetime, timedelta
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

# Import Models từ database
from database.models import User

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AuthService")

# ==========================================
# CẤU HÌNH BẢO MẬT (SECURITY CONFIG)
# ==========================================
SECRET_KEY = "SVMS_SUPER_SECRET_KEY_CHONG_HACKER_2026"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24  # Hạn JWT: 1 ngày

# Công cụ băm mật khẩu chuẩn
pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")

class AuthService:
    """Module lõi xử lý Đăng nhập, Phân quyền và Bảo mật"""

    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        return pwd_context.verify(plain_password, hashed_password)

    @staticmethod
    def get_password_hash(password: str) -> str:
        return pwd_context.hash(password)

    @staticmethod
    def create_access_token(data: dict, expires_delta: timedelta = None):
        to_encode = data.copy()
        if expires_delta:
            expire = datetime.utcnow() + expires_delta
        else:
            expire = datetime.utcnow() + timedelta(minutes=15)
        to_encode.update({"exp": expire})
        
        # Đóng gói JWT
        encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
        return encoded_jwt

    @staticmethod
    def authenticate_user(db: Session, phone: str, password: str) -> dict:
        """Kiểm tra DB, xác thực mật khẩu và trả về Token"""
        user = db.query(User).filter(User.phone_number == phone).first()
        
        # 1. Sai số điện thoại hoặc mật khẩu
        if not user or not AuthService.verify_password(password, user.password_hash):
            logger.warning(f"Đăng nhập thất bại cho SĐT: {phone}")
            return {"status": "error", "message": "Số điện thoại hoặc mật khẩu không chính xác!"}
            
        # 2. Tài khoản bị khóa
        if not user.is_active:
            return {"status": "error", "message": "Tài khoản của bạn đã bị khóa. Vui lòng liên hệ Admin!"}

        # 3. Ép kiểu Role thành dạng chuỗi (String) để tránh lỗi Crash JSON Enum
        user_role_str = user.role.value if hasattr(user.role, 'value') else str(user.role)

        # 4. Tạo Token
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        token_payload = {
            "sub": user.phone_number,
            "user_id": user.id,
            "role": user_role_str
        }
        
        access_token = AuthService.create_access_token(
            data=token_payload, expires_delta=access_token_expires
        )
        
        logger.info(f"Đăng nhập THÀNH CÔNG: {user.full_name} ({user_role_str})")
        
        # 5. Trả dữ liệu về Frontend
        return {
            "status": "success",
            "access_token": access_token,
            "user_info": {
                "id": user.id,
                "full_name": user.full_name,
                "role": user_role_str,
                "avatar_url": user.avatar_url
            }
        }