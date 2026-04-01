"""
db_config.py
-----------------
Module cấu hình kết nối Database cho hệ thống SVMS Pro.

- Hỗ trợ nhiều loại DB (PostgreSQL / MySQL / SQLite)
- Đọc cấu hình từ biến môi trường hoặc file .env
- Cung cấp:
    + engine
    + SessionLocal
    + Base
    + get_db() (dependency cho FastAPI)
"""

import os
import time
import logging
from typing import Generator, Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy.exc import OperationalError

from pydantic import AnyUrl, validator, root_validator

try:
    from pydantic_settings import BaseSettings
except ImportError:
    from pydantic import BaseSettings


# ============================================================
# 1. LOGGING CƠ BẢN
# ============================================================

logger = logging.getLogger("svms.db")
logger.setLevel(logging.INFO)

# Nếu chưa có handler nào thì thêm (tránh add trùng khi import nhiều lần)
if not logger.handlers:
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    formatter = logging.Formatter(
        "[%(asctime)s] [%(levelname)s] [%(name)s] %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)


# ============================================================
# 2. CẤU HÌNH DB BẰNG Pydantic Settings
# ============================================================


class DatabaseURL(AnyUrl):
    """
    Kiểu riêng cho DATABASE_URL, cho phép:
    - postgresql://
    - mysql://
    - sqlite://
    """

    allowed_schemes = {
        "postgresql",
        "postgresql+psycopg2",
        "mysql",
        "mysql+pymysql",
        "sqlite",
        "mssql",
        "mssql+pyodbc",
    }
    user_required = False


class Settings(BaseSettings):
    """
    Lớp cấu hình toàn cục cho DB.
    Có thể mở rộng thêm các config khác (JWT, Redis, v.v.)
    """

    # Ví dụ: postgresql+psycopg2://user:pass@localhost:5432/svms_db
    DATABASE_URL: Optional[DatabaseURL] = None

    # Cho phép cấu hình từng phần nếu không dùng DATABASE_URL trực tiếp
    DB_ENGINE: str = "sqlite"  # "postgresql", "mysql", "sqlite"
    DB_HOST: str = "localhost"
    DB_PORT: str = "5432"
    DB_USER: str = "svms_user"
    DB_PASSWORD: str = "svms_password"
    DB_NAME: str = "svms_db"
    DB_DRIVER: str = "ODBC Driver 18 for SQL Server"
    DB_TRUSTED_CONNECTION: bool = False

    # Số lần retry khi kết nối DB thất bại lúc khởi động
    DB_CONNECT_RETRY: int = 5
    DB_CONNECT_RETRY_DELAY: float = 2.0  # giây

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    @root_validator(pre=True)
    def generate_database_url(cls, values):
        # Nếu DATABASE_URL đã được đặt (bao gồm trực tiếp hoặc từ env), giữ nguyên
        if values.get("DATABASE_URL"):
            return values

        engine = (
            values.get("DB_ENGINE")
            or os.getenv("DB_ENGINE")
            or "sqlite"
        )
        host = (
            values.get("DB_HOST")
            or os.getenv("DB_HOST")
            or "localhost"
        )
        port = (
            values.get("DB_PORT")
            or os.getenv("DB_PORT")
            or "5432"
        )
        user = (
            values.get("DB_USER")
            or os.getenv("DB_USER")
            or "svms_user"
        )
        password = (
            values.get("DB_PASSWORD")
            or os.getenv("DB_PASSWORD")
            or "svms_password"
        )
        name = (
            values.get("DB_NAME")
            or os.getenv("DB_NAME")
            or "svms_db"
        )
        driver = (
            values.get("DB_DRIVER")
            or os.getenv("DB_DRIVER")
            or "ODBC Driver 18 for SQL Server"
        )
        trusted = (
            values.get("DB_TRUSTED_CONNECTION")
            or os.getenv("DB_TRUSTED_CONNECTION")
            or False
        )

        if isinstance(trusted, str):
            trusted = trusted.lower() in ("1", "true", "yes", "on")

        if engine == "sqlite":
            url = f"sqlite:///./{name}.db"
        elif engine in ("postgresql", "postgresql+psycopg2"):
            url = f"postgresql+psycopg2://{user}:{password}@{host}:{port}/{name}"
        elif engine in ("mysql", "mysql+pymysql"):
            url = f"mysql+pymysql://{user}:{password}@{host}:{port}/{name}"
        elif engine in ("mssql", "mssql+pyodbc"):
            if trusted:
                url = (
                    f"mssql+pyodbc://{host}:{port}/{name}"
                    f"?driver={driver.replace(' ', '+')}&trusted_connection=yes"
                )
            else:
                if not user or not password:
                    raise ValueError("DB_USER and DB_PASSWORD are required for SQL Server authentication")
                url = (
                    f"mssql+pyodbc://{user}:{password}@{host}:{port}/{name}"
                    f"?driver={driver.replace(' ', '+')}"
                )
        else:
            raise ValueError(f"DB_ENGINE không hỗ trợ: {engine}")

        logger.info(f"Tự build DATABASE_URL: {url}")
        values["DATABASE_URL"] = url
        return values


settings = Settings()


# ============================================================
# 3. TẠO ENGINE & SESSION
# ============================================================

# Các option cho engine
engine_kwargs = {}

# Với SQLite, cần thêm connect_args
if str(settings.DATABASE_URL).startswith("sqlite"):
    engine_kwargs["connect_args"] = {"check_same_thread": False}

# Tạo engine
engine = create_engine(
    str(settings.DATABASE_URL),
    pool_pre_ping=True,  # ping trước khi dùng connection, tránh connection chết
    future=True,
    **engine_kwargs,
)

# Tạo SessionLocal (session factory)
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    future=True,
)

# Base cho các model kế thừa
Base = declarative_base()


# ============================================================
# 4. HÀM KIỂM TRA KẾT NỐI DB (KHI STARTUP)
# ============================================================


def test_db_connection(
    max_retry: Optional[int] = None,
    delay: Optional[float] = None,
) -> None:
    """
    Thử kết nối DB khi khởi động server.
    Nếu thất bại sẽ retry vài lần trước khi chịu thua.

    max_retry: số lần thử (mặc định lấy từ settings.DB_CONNECT_RETRY)
    delay: thời gian chờ giữa các lần thử (mặc định từ settings.DB_CONNECT_RETRY_DELAY)
    """
    if max_retry is None:
        max_retry = settings.DB_CONNECT_RETRY
    if delay is None:
        delay = settings.DB_CONNECT_RETRY_DELAY

    attempt = 0
    while attempt <= max_retry:
        try:
            logger.info("Đang kiểm tra kết nối Database...")
            from sqlalchemy import text

            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))

            logger.info("✅ Kết nối Database thành công.")
            return
        except OperationalError as e:
            attempt += 1
            logger.error(
                f"❌ Không kết nối được DB (lần {attempt}/{max_retry}). Lỗi: {e}"
            )
            if attempt > max_retry:
                logger.critical("Dừng lại vì không thể kết nối DB sau nhiều lần thử.")
                raise
            logger.info(f"Thử lại sau {delay} giây...")
            time.sleep(delay)


# ============================================================
# 5. DEPENDENCY CHO FASTAPI: get_db()
# ============================================================


def get_db() -> Generator:
    """
    Dependency dùng trong FastAPI:

    Ví dụ:
        @router.get("/users")
        def list_users(db: Session = Depends(get_db)):
            return db.query(User).all()
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# ============================================================
# 6. HÀM TIỆN ÍCH: INIT DB (TẠO BẢNG)
# ============================================================


def init_db() -> None:
    """
    Hàm này sẽ được gọi ở main.py khi khởi động server lần đầu
    để tạo các bảng trong DB dựa trên Base.metadata.

    Ví dụ trong main.py:

        from db_config import init_db

        @app.on_event("startup")
        async def on_startup():
            test_db_connection()
            init_db()
    """
    # Import models ở đây để tránh vòng lặp import
    # from app.models import user, appointment, vaccination, ...

    logger.info("Đang tạo bảng (nếu chưa tồn tại)...")
    try:
        Base.metadata.create_all(bind=engine, checkfirst=True)
    except OperationalError as e:
        msg = str(e).lower()
        if "already exists" in msg:
            logger.warning("Một số index đã tồn tại, bỏ qua lỗi tạo index")
        else:
            raise
    logger.info("✅ Hoàn tất tạo bảng.")
