@echo off
echo ========================================
echo   SVMS Pro - Smart Vaccination System
echo ========================================
echo.

echo Starting SVMS Backend Server...
echo URL: http://localhost:8000
echo Docs: http://localhost:8000/docs
echo.

cd backend_api_python
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --log-level info

pause