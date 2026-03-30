# 🚀 Hướng dẫn Chạy SVMS - Smart Vaccination Management System

## ⚡ Chạy Nhanh (Khuyến nghị)

### Windows
```cmd
# Double-click file này hoặc chạy lệnh:
run_server.bat
```

### Linux/Mac
```bash
python run_server.py
```

## 🔧 Chạy Thủ Công

### 1. Cài đặt Dependencies
```bash
pip install -r backend_api_python/requirements.txt
```

### 2. Khởi tạo Database
```bash
cd backend_api_python
python -c "from database.db_config import Base, engine; Base.metadata.create_all(bind=engine)"
python seed_database.py
```

### 3. Chạy Server
```bash
cd backend_api_python
python main.py
```

## 🌐 Truy cập Hệ thống

- **URL**: http://localhost:8002
- **Landing Page**: http://localhost:8002/
- **Login Page**: http://localhost:8002/login.html
- **Dashboard**: http://localhost:8002/pages/admin_dashboard.html

## 👤 Tài khoản Demo

| Role | Phone | Password | Quyền hạn |
|------|-------|----------|-----------|
| 👑 Admin | 0901234567 | admin123 | Toàn quyền |
| 👨‍⚕️ Doctor | 0901234568 | doctor123 | Xem bệnh nhân |
| 👩‍⚕️ Nurse | 0901234569 | nurse123 | Tiêm chủng |
| 👤 Customer | 0123456789 | user123 | Đặt lịch |

## ⚙️ Tùy chỉnh Cấu hình

Chỉnh sửa file `config.ini` để thay đổi:
- Port, host
- Database settings
- Security settings
- Feature toggles

## 📊 API Documentation

Truy cập: http://localhost:8002/docs

## 🛠️ Troubleshooting

### Lỗi "Port already in use"
```bash
# Kill process using port 8002
netstat -ano | findstr :8002
taskkill /PID <PID> /F
```

### Lỗi Database
```bash
# Reset database
cd backend_api_python
rm svms_smart_vaccination_v2.db
python -c "from database.db_config import Base, engine; Base.metadata.create_all(bind=engine)"
python seed_database.py
```

### Lỗi Dependencies
```bash
pip install --upgrade pip
pip install -r backend_api_python/requirements.txt --force-reinstall
```

## 🎯 Tính năng Chính

- ✅ **Authentication**: JWT-based login với role-based access
- ✅ **Dashboard**: Modern UI với charts và statistics
- ✅ **Appointment Management**: Đặt lịch, quản lý hẹn
- ✅ **Inventory**: Quản lý vaccine và kho lạnh
- ✅ **Centers**: Quản lý trung tâm tiêm chủng
- ✅ **Staff Management**: Phân công ca, chấm công
- ✅ **Reports**: Analytics và báo cáo doanh thu
- ✅ **AI Chatbot**: Tư vấn vaccine thông minh
- ✅ **Mobile Responsive**: Hoạt động trên mọi thiết bị

## 📞 Hỗ trợ

- **Issues**: Tạo issue trên GitHub
- **Email**: support@svms.vn
- **Docs**: Xem file README.md

---

**🎉 Chúc mừng! SVMS đã sẵn sàng phục vụ!**