"""
main.py
-----------------
Entry point cho backend SVMS Pro.

Chức năng:
- Khởi tạo FastAPI app
- Kết nối database
- Load models
- Gắn middleware
- Include routers
- Startup / Shutdown hooks
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging

# =========================
# IMPORT CORE
# =========================
# Ánh xạ tới database/db_config thông qua alias ở backend_api_python/db_config.py
from database.db_config import test_db_connection, init_db

# =========================
# IMPORT ROUTERS
# =========================
# Chỉ include các router thực sự có trong modules
from modules.auth_routes import router as auth_router
from modules.inventory_routes import router as inventory_router
from modules.queue_routes import router as queue_router
from modules.appointments_routes import router as appointments_router
from modules.scheduling_routes import router as scheduling_router
from modules.billing_routes import router as billing_router
from modules.chatbot_routes import router as chatbot_router
from modules.patients_routes import router as patients_router
from modules.staff_shifts_routes import router as staff_shifts_router

# =========================
# LOGGING
# =========================
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(message)s",
)
logger = logging.getLogger("svms.main")


# =========================
# APP LIFESPAN
# =========================
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🚀 SVMS Pro backend starting...")

    # Kiểm tra DB
    test_db_connection()

    # Tạo bảng nếu chưa có
    init_db()

    logger.info("✅ Database ready")

    yield

    logger.info("🛑 SVMS Pro backend shutting down...")


# =========================
# FASTAPI APP
# =========================
app = FastAPI(
    title="SVMS Pro Backend",
    description="Smart Vaccination Management System",
    version="1.0.0",
    lifespan=lifespan,
)

# =========================
# CORS
# =========================
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost",
        "http://localhost:5500",
        "http://127.0.0.1:5500",
        "http://localhost:3000",
        "*",  # Allow all for testing
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =========================
# GLOBAL EXCEPTION HANDLER
# =========================
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal Server Error"},
    )


# =========================
# ROUTERS
# =========================
app.include_router(auth_router, prefix="/api/auth", tags=["Auth"])
app.include_router(inventory_router, prefix="/api/inventory", tags=["Inventory"])
app.include_router(queue_router, prefix="/api/queue", tags=["Queue"])
app.include_router(
    appointments_router, prefix="/api/appointments", tags=["Appointments"]
)
app.include_router(scheduling_router, prefix="/api/scheduling", tags=["Scheduling"])
app.include_router(billing_router, prefix="/api/billing", tags=["Billing"])
app.include_router(chatbot_router, prefix="/api/chatbot", tags=["Chatbot"])
app.include_router(patients_router, prefix="/api/patients", tags=["Patients"])
app.include_router(
    staff_shifts_router, prefix="/api/staff-shifts", tags=["Staff Shifts"]
)


# =========================
# HEALTH CHECK
# =========================
@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "SVMS Pro Backend",
    }


# =========================
# ROOT
# =========================
@app.get("/")
def root():
    return {
        "message": "SVMS Pro Backend is running",
        "docs": "/docs",
        "redoc": "/redoc",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8002,
        reload=True,
    )
