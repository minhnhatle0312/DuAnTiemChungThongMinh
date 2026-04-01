"""
auth_service.py
-----------------
Chứa các hàm nghiệp vụ (service layer) cho xác thực & phân quyền:

- Hash / verify mật khẩu
- Tạo / giải mã JWT
- Tạo / xác thực OTP
- Đăng ký tài khoản mới
- Đăng nhập, trả về access_token + user_info
- Quên mật khẩu, reset mật khẩu
"""

from datetime import datetime, timedelta
from typing import Optional, Tuple

import os
import secrets
import logging

from jose import jwt, JWTError
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from db_config import settings
from models import (
    User,
    UserRole,
    OTPCode,
    OTPPurpose,
    AuditLog,
)

logger = logging.getLogger("svms.auth")

# ============================================================
# 1. CẤU HÌNH BCRYPT & JWT
# ============================================================

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# Có thể lấy từ .env, nếu không thì dùng default (nhưng nên set .env)
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "svms_super_secret_key_change_me")
JWT_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")
JWT_ACCESS_TOKEN_EXPIRE_MINUTES = int(
    os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "60")
)


# ============================================================
# 2. HÀM HASH / VERIFY MẬT KHẨU
# ============================================================


def hash_password(password: str) -> str:
    """
    Hash mật khẩu bằng BCrypt.
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    So sánh mật khẩu người dùng nhập với hash trong DB.
    """
    return pwd_context.verify(plain_password, hashed_password)


# ============================================================
# 3. HÀM TẠO / GIẢI MÃ JWT
# ============================================================


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """
    Tạo JWT access token.

    data: payload (ví dụ: {"sub": user_id, "role": user.role})
    expires_delta: thời gian sống của token
    """
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET_KEY, algorithm=JWT_ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[dict]:
    """
    Giải mã JWT, trả về payload nếu hợp lệ, ngược lại trả None.
    """
    try:
        payload = jwt.decode(token, JWT_SECRET_KEY, algorithms=[JWT_ALGORITHM])
        return payload
    except JWTError as e:
        logger.warning(f"JWT decode error: {e}")
        return None


# ============================================================
# 4. HÀM TẠO / LƯU / KIỂM TRA OTP
# ============================================================


def generate_otp_code(length: int = 6) -> str:
    """
    Tạo mã OTP numeric (chỉ số) với độ dài cho trước.
    """
    return "".join(secrets.choice("0123456789") for _ in range(length))


def create_otp(
    db: Session,
    phone_number: str,
    purpose: OTPPurpose,
    user: Optional[User] = None,
    expires_minutes: int = 5,
) -> OTPCode:
    """
    Tạo và lưu OTP mới vào DB.

    - Nếu có user thì gán user_id
    - Nếu chưa có user (ví dụ đăng ký), chỉ lưu phone_number
    """
    # Có thể xoá OTP cũ cùng purpose cho cùng số điện thoại (nếu muốn)
    db.query(OTPCode).filter(
        OTPCode.phone_number == phone_number,
        OTPCode.purpose == purpose,
        OTPCode.is_used == False,
    ).delete()

    code = generate_otp_code(6)
    expires_at = datetime.utcnow() + timedelta(minutes=expires_minutes)

    otp = OTPCode(
        user_id=user.id if user else None,
        phone_number=phone_number,
        code=code,
        purpose=purpose,
        is_used=False,
        expires_at=expires_at,
    )
    db.add(otp)
    db.commit()
    db.refresh(otp)

    logger.info(
        f"Tạo OTP {purpose} cho {phone_number}: {code} (demo, thực tế không log mã OTP)"
    )

    return otp


def verify_otp(
    db: Session,
    phone_number: str,
    code: str,
    purpose: OTPPurpose,
) -> bool:
    """
    Kiểm tra OTP hợp lệ:
    - Đúng số điện thoại
    - Đúng mã
    - Đúng purpose
    - Chưa dùng
    - Chưa hết hạn
    """
    otp = (
        db.query(OTPCode)
        .filter(
            OTPCode.phone_number == phone_number,
            OTPCode.code == code,
            OTPCode.purpose == purpose,
            OTPCode.is_used == False,
            OTPCode.expires_at >= datetime.utcnow(),
        )
        .order_by(OTPCode.id.desc())
        .first()
    )

    if not otp:
        return False

    # Đánh dấu đã dùng
    otp.is_used = True
    db.add(otp)
    db.commit()
    return True


# ============================================================
# 5. HÀM TIỆN ÍCH: GHI AUDIT LOG
# ============================================================


def create_audit_log(
    db: Session,
    user: Optional[User],
    action: str,
    description: Optional[str] = None,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> None:
    """
    Ghi log hoạt động vào bảng AuditLog.
    """
    from models import AuditLog  # tránh vòng import

    log = AuditLog(
        user_id=user.id if user else None,
        action=action,
        description=description,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    db.add(log)
    db.commit()


# ============================================================
# 6. NGHIỆP VỤ: ĐĂNG KÝ TÀI KHOẢN
# ============================================================


def register_user(
    db: Session,
    full_name: str,
    phone_number: str,
    password: str,
    role: UserRole = UserRole.CUSTOMER,
) -> User:
    """
    Đăng ký tài khoản mới.

    - Kiểm tra SĐT đã tồn tại chưa
    - Hash mật khẩu
    - Tạo User
    - (Tuỳ chọn) tạo Patient tương ứng
    """
    # Kiểm tra trùng SĐT
    existing = db.query(User).filter(User.phone_number == phone_number).first()
    if existing:
        raise ValueError("Số điện thoại đã tồn tại")

    hashed = hash_password(password)

    user = User(
        full_name=full_name,
        phone_number=phone_number,
        password_hash=hashed,
        role=role,
        is_active=True,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # Ghi log
    create_audit_log(
        db=db,
        user=user,
        action="REGISTER_SUCCESS",
        description=f"User {phone_number} đăng ký tài khoản mới",
    )

    return user


# ============================================================
# 7. NGHIỆP VỤ: ĐĂNG NHẬP
# ============================================================


def authenticate_user(
    db: Session,
    phone_number: str,
    password: str,
) -> Optional[User]:
    """
    Kiểm tra thông tin đăng nhập:
    - Tìm user theo phone_number
    - Verify mật khẩu
    - Kiểm tra is_active
    """
    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        return None
    if not verify_password(password, user.password_hash):
        return None
    if not user.is_active:
        return None
    return user


def login(
    db: Session,
    phone_number: str,
    password: str,
    ip_address: Optional[str] = None,
    user_agent: Optional[str] = None,
) -> Tuple[str, dict]:
    """
    Đăng nhập:
    - Xác thực user
    - Tạo access_token
    - Trả về (token, user_info)
    """
    user = authenticate_user(db, phone_number, password)
    if not user:
        # Ghi log thất bại
        create_audit_log(
            db=db,
            user=None,
            action="LOGIN_FAILED",
            description=f"Đăng nhập thất bại cho SĐT {phone_number}",
            ip_address=ip_address,
            user_agent=user_agent,
        )
        raise ValueError("Số điện thoại hoặc mật khẩu không đúng")

    # Tạo token
    access_token_expires = timedelta(minutes=JWT_ACCESS_TOKEN_EXPIRE_MINUTES)
    token = create_access_token(
        data={"sub": str(user.id), "role": user.role.value},
        expires_delta=access_token_expires,
    )

    # Ghi log thành công
    create_audit_log(
        db=db,
        user=user,
        action="LOGIN_SUCCESS",
        description=f"User {phone_number} đăng nhập thành công",
        ip_address=ip_address,
        user_agent=user_agent,
    )

    user_info = {
        "id": user.id,
        "full_name": user.full_name,
        "phone_number": user.phone_number,
        "role": user.role.value,
    }

    return token, user_info


# ============================================================
# 8. NGHIỆP VỤ: QUÊN MẬT KHẨU & RESET MẬT KHẨU
# ============================================================


def request_forgot_password(
    db: Session,
    phone_number: str,
) -> str:
    """
    Xử lý yêu cầu quên mật khẩu:

    - Kiểm tra user tồn tại
    - Tạo OTP purpose FORGOT_PASSWORD
    - (Thực tế: gửi OTP qua SMS/Zalo/email)
    - Trả về message (hoặc OTP cho môi trường demo)
    """
    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        raise ValueError("Số điện thoại không tồn tại trong hệ thống")

    otp = create_otp(
        db=db,
        phone_number=phone_number,
        purpose=OTPPurpose.FORGOT_PASSWORD,
        user=user,
        expires_minutes=5,
    )

    # DEMO: trả về OTP luôn (thực tế không nên)
    msg = f"Mã OTP của bạn là: {otp.code} (demo)."
    logger.info(f"[FORGOT_PASSWORD] OTP cho {phone_number}: {otp.code}")
    return msg


def reset_password(
    db: Session,
    phone_number: str,
    otp_code: str,
    new_password: str,
) -> str:
    """
    Reset mật khẩu:

    - Verify OTP FORGOT_PASSWORD
    - Hash mật khẩu mới
    - Cập nhật user
    """
    if not verify_otp(
        db=db,
        phone_number=phone_number,
        code=otp_code,
        purpose=OTPPurpose.FORGOT_PASSWORD,
    ):
        raise ValueError("Mã OTP không hợp lệ hoặc đã hết hạn")

    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        raise ValueError("Không tìm thấy tài khoản tương ứng")

    user.password_hash = hash_password(new_password)
    db.add(user)
    db.commit()

    create_audit_log(
        db=db,
        user=user,
        action="RESET_PASSWORD",
        description="Người dùng đã reset mật khẩu bằng OTP",
    )

    return "Đặt lại mật khẩu thành công"


# ============================================================
# 9. NGHIỆP VỤ: ĐĂNG KÝ + OTP (NẾU MUỐN FLOW 2 BƯỚC)
# ============================================================


def register_with_otp_step1(
    db: Session,
    full_name: str,
    phone_number: str,
    password: str,
) -> str:
    """
    Bước 1: Đăng ký (chưa kích hoạt), gửi OTP xác thực số điện thoại.

    - Tạo user với is_active=False
    - Tạo OTP purpose REGISTER
    """
    existing = db.query(User).filter(User.phone_number == phone_number).first()
    if existing:
        raise ValueError("Số điện thoại đã tồn tại")

    hashed = hash_password(password)

    user = User(
        full_name=full_name,
        phone_number=phone_number,
        password_hash=hashed,
        role=UserRole.CUSTOMER,
        is_active=False,  # Chưa active cho đến khi xác thực OTP
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    otp = create_otp(
        db=db,
        phone_number=phone_number,
        purpose=OTPPurpose.REGISTER,
        user=user,
        expires_minutes=10,
    )

    msg = f"Đăng ký thành công bước 1. Mã OTP xác thực: {otp.code} (demo)."
    logger.info(f"[REGISTER] OTP cho {phone_number}: {otp.code}")
    return msg


def register_with_otp_step2(
    db: Session,
    phone_number: str,
    otp_code: str,
) -> str:
    """
    Bước 2: Xác thực OTP, kích hoạt tài khoản.

    - Verify OTP purpose REGISTER
    - Set is_active=True
    """
    if not verify_otp(
        db=db,
        phone_number=phone_number,
        code=otp_code,
        purpose=OTPPurpose.REGISTER,
    ):
        raise ValueError("Mã OTP không hợp lệ hoặc đã hết hạn")

    user = db.query(User).filter(User.phone_number == phone_number).first()
    if not user:
        raise ValueError("Không tìm thấy tài khoản")

    user.is_active = True
    db.add(user)
    db.commit()

    create_audit_log(
        db=db,
        user=user,
        action="REGISTER_VERIFY_OTP",
        description="Người dùng đã xác thực OTP đăng ký",
    )

    return "Xác thực OTP thành công, tài khoản đã được kích hoạt"
