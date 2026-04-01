from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from db_config import get_db
from auth_service import (
    login,
    register_user,
    request_forgot_password,
    reset_password,
)
from models import UserRole

router = APIRouter()


class LoginRequest(BaseModel):
    phone: str
    password: str


class RegisterRequest(BaseModel):
    full_name: str
    phone: str
    password: str


class ForgotPasswordRequest(BaseModel):
    phone: str


class ResetPasswordRequest(BaseModel):
    phone: str
    otp_code: str
    new_password: str


@router.post("/login")
def login_api(
    body: LoginRequest,
    db: Session = Depends(get_db),
):
    try:
        token, user_info = login(
            db=db,
            phone_number=body.phone,
            password=body.password,
            ip_address="",
            user_agent="",
        )
        return {
            "access_token": token,
            "token_type": "bearer",
            "user_info": user_info,
        }
    except Exception as e:
        raise HTTPException(status_code=401, detail=str(e))


@router.post("/register")
def register_api(
    body: RegisterRequest,
    db: Session = Depends(get_db),
):
    user = register_user(
        db=db,
        full_name=body.full_name,
        phone_number=body.phone,
        password=body.password,
        role=UserRole.CUSTOMER,
    )
    return {
        "message": "Đăng ký thành công",
        "user_id": user.id,
    }


@router.post("/forgot-password")
def forgot_password_api(
    body: ForgotPasswordRequest,
    db: Session = Depends(get_db),
):
    message = request_forgot_password(db=db, phone_number=body.phone)
    return {"message": message}


@router.post("/reset-password")
def reset_password_api(
    body: ResetPasswordRequest,
    db: Session = Depends(get_db),
):
    message = reset_password(
        db=db,
        phone_number=body.phone,
        otp_code=body.otp_code,
        new_password=body.new_password,
    )
    return {"message": message}



