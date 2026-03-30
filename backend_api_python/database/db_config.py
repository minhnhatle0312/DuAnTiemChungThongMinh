import os
import logging
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.declarative import declarative_base

# Thiết lập ghi log
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("DB_Config")

# ==========================================
# 1. CẤU HÌNH ĐƯỜNG DẪN KẾT NỐI (SQL SERVER)
# ==========================================

# CÁCH 1: Dùng Windows Authentication (Đăng nhập không cần Pass - Khuyên dùng nếu chạy trên máy cá nhân)
SQLALCHEMY_DATABASE_URL = "mssql+pyodbc://localhost/svms_db?driver=ODBC+Driver+17+for+SQL+Server&Trusted_Connection=yes"

# CÁCH 2: Dùng tài khoản 'sa' (Nếu bạn đã cấu hình mật khẩu cho tài khoản sa)
# Thay "MatKhauCuaBan" bằng mật khẩu thực tế
# SQLALCHEMY_DATABASE_URL = "mssql+pyodbc://sa:MatKhauCuaBan@localhost/svms_db?driver=ODBC+Driver+17+for+SQL+Server"

# ==========================================
# 2. KHỞI TẠO ENGINE
# ==========================================
try:
    engine = create_engine(SQLALCHEMY_DATABASE_URL, echo=False)
    logger.info("Đã kết nối thành công tới SQL Server!")
except Exception as e:
    logger.error(f"Lỗi kết nối SQL Server. Vui lòng kiểm tra lại Driver hoặc cấu hình: {e}")

# ==========================================
# 3. KHỞI TẠO SESSION FACTORY VÀ BASE
# ==========================================
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ==========================================
# 4. HÀM CUNG CẤP KẾT NỐI
# ==========================================
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()