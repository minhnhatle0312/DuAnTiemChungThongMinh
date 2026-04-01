@echo off
REM SVMS Server Runner for Windows
REM Chạy file này để khởi động server: run_server.bat

echo ========================================
echo   SVMS - Smart Vaccination Management System
echo ========================================
echo.

cd /d "%~dp0"

REM Kiểm tra Python
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python không được cài đặt hoặc không có trong PATH
    echo Vui lòng cài đặt Python 3.8+ từ https://python.org
    pause
    exit /b 1
)

echo [INFO] Đang kiểm tra và cài đặt dependencies...
python -m pip install -r backend_api_python\requirements.txt
if errorlevel 1 (
    echo [ERROR] Lỗi khi cài đặt dependencies
    pause
    exit /b 1
)

echo.
echo [INFO] Đang thiết lập database...
python backend_api_python\seed_database.py
if errorlevel 1 (
    echo [WARNING] Lỗi khi seed database, nhưng server vẫn có thể chạy
)

echo.
echo ========================================
echo   🚀 Khởi động SVMS Server...
echo   📍 URL: http://localhost:8002
echo   🔑 Tài khoản demo:
echo      Admin: 0901234567 / admin123
echo      Doctor: 0901234568 / doctor123
echo      Nurse: 0901234569 / nurse123
echo      Customer: 0123456789 / user123
echo ========================================
echo.
echo Nhấn Ctrl+C để dừng server
echo.

cd backend_api_python
python -m uvicorn main:app --host 0.0.0.0 --port 8002 --reload

pause