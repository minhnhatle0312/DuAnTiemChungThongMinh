# 🏥 SVMS - Smart Vaccination Management System

Hệ thống Quản lý Tiêm chủng Thông minh cho Việt Nam

[![Version](https://img.shields.io/badge/version-1.0.0-blue.svg)](https://github.com/svms/vn)
[![Python](https://img.shields.io/badge/python-3.8+-green.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-orange.svg)](https://fastapi.tiangolo.com)
[![License](https://img.shields.io/badge/license-MIT-red.svg)](LICENSE)

## ✨ Tính năng chính

- 🔐 **Xác thực & Phân quyền**: Đăng nhập với vai trò (Admin, Doctor, Nurse, Customer)
- 📅 **Quản lý Lịch hẹn**: Đặt lịch, theo dõi và nhắc nhở tự động
- 💉 **Kho Vaccine**: Quản lý tồn kho, nhập xuất, cảnh báo hết hạn
- 🏥 **Trung tâm Tiêm chủng**: Quản lý nhiều chi nhánh, vị trí GPS
- 👥 **Quản lý Nhân sự**: Phân công ca, chấm công, lương thưởng
- 📊 **Báo cáo & Thống kê**: Dashboard với biểu đồ, báo cáo doanh thu
- 🤖 **AI Chatbot**: Tư vấn vaccine 24/7, hỗ trợ khách hàng
- 📱 **Responsive Design**: Hoạt động tốt trên mọi thiết bị
- 🌐 **Modern UI**: Giao diện đẹp với Bootstrap 5, animations
- ⚡ **High Performance**: FastAPI backend, optimized queries

## 🚀 Chạy Nhanh (2 bước)

### 1. Khởi động Backend
```bash
cd backend_api_python
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --log-level info
```

### 2. Mở Frontend
Mở file HTML trực tiếp trong trình duyệt:
- `frontend_web_tinh/pages/login.html`
- `frontend_web_tinh/pages/dat_lich_online.html`
- `frontend_web_tinh/pages/khach_hang_dashboard.html`

**URL Backend**: `http://localhost:8000`

## 👤 Tài khoản Demo

| Vai trò | Số điện thoại | Mật khẩu | Quyền hạn |
|---------|---------------|----------|-----------|
| 👑 **Admin** | 0901234567 | admin123 | Toàn quyền quản lý hệ thống |
| 👨‍⚕️ **Bác sĩ** | 0901234568 | doctor123 | Xem bệnh nhân, cập nhật hồ sơ |
| 👩‍⚕️ **Điều dưỡng** | 0901234569 | nurse123 | Quản lý hàng đợi, tiêm chủng |
| 👤 **Khách hàng** | 0123456789 | user123 | Đặt lịch, xem hồ sơ cá nhân |
| 👩‍⚕️ **Điều dưỡng** | 0901234569 | nurse123 | Tiêm chủng, quản lý lịch |
| 👤 **Khách hàng** | 0123456789 | user123 | Đặt lịch, xem lịch sử |

## 📁 Cấu trúc Project

```
SVMS_SmartVaccination/
├── backend_api_python/          # 🏗️ Backend FastAPI
│   ├── main.py                 # 🚀 Server chính
│   ├── requirements.txt        # 📦 Dependencies
│   ├── database/              # 💾 Database models & config
│   ├── ai_core/               # 🤖 AI chatbot & analyzer
│   ├── modules/               # 🔧 Business logic
│   └── utils/                 # 🛠️ Utilities
├── frontend_web_tinh/          # 🌐 Frontend Web
│   ├── index.html             # 🏠 Landing page
│   ├── login.html             # 🔐 Login page
│   ├── pages/                 # 📄 Dashboard & modules
│   └── assets/                # 🎨 CSS, JS, Images
├── run_server.py             # ⚡ Python runner script
├── run_server.bat            # 🪟 Windows batch runner
├── config.ini                 # ⚙️ Configuration file
└── QUICK_START.md             # 📖 Quick start guide
```

## 🔧 Cài đặt Chi tiết

### Yêu cầu hệ thống
- **Python**: 3.8+
- **Database**: SQLite (tích hợp)
- **Browser**: Chrome, Firefox, Safari, Edge

### Cài đặt Dependencies
```bash
pip install -r backend_api_python/requirements.txt
```

### Khởi tạo Database
```bash
cd backend_api_python
python -c "from database.db_config import Base, engine; Base.metadata.create_all(bind=engine)"
python seed_database.py
```

### Chạy Server
```bash
# Development mode
python run_server.py --port 8002 --host 0.0.0.0

# Production mode (recommended)
python run_server.py
```

## 🌐 API Endpoints

### Authentication
- `POST /api/auth/login` - Đăng nhập
- `POST /api/auth/logout` - Đăng xuất

### Centers Management
- `GET /api/centers` - Lấy danh sách trung tâm
- `POST /api/centers` - Thêm trung tâm mới
- `PUT /api/centers/{id}` - Cập nhật trung tâm
- `DELETE /api/centers/{id}` - Xóa trung tâm

### Appointments
- `GET /api/appointments` - Lịch hẹn
- `POST /api/appointments` - Đặt lịch mới
- `PUT /api/appointments/{id}` - Cập nhật lịch hẹn

### Inventory
- `GET /api/inventory` - Tồn kho vaccine
- `POST /api/inventory` - Nhập vaccine
- `PUT /api/inventory/{id}` - Xuất vaccine

### Reports & Analytics
- `GET /api/reports/revenue` - Báo cáo doanh thu
- `GET /api/reports/vaccinations` - Thống kê tiêm chủng
- `GET /api/analytics/dashboard` - Dữ liệu dashboard

### AI Features
- `POST /api/chatbot/message` - Chat với AI
- `GET /api/ai/recommendations` - Gợi ý vaccine

## 🎨 Giao diện

### Landing Page (`/`)
- **Hero Section**: Giới thiệu hệ thống với animations
- **Features**: Tính năng nổi bật với icons
- **Statistics**: Số liệu thống kê
- **Call-to-action**: Nút truy cập nhanh

### Login Page (`/login.html`)
- **Modern Design**: Gradient background, glassmorphism
- **Demo Accounts**: Tài khoản test nhanh
- **Error Handling**: Thông báo lỗi thân thiện
- **Responsive**: Hoạt động trên mobile

### Dashboard (`/pages/admin_dashboard.html`)
- **Modern Sidebar**: Collapsible navigation
- **Statistics Cards**: Metrics với animations
- **Interactive Charts**: Chart.js integration
- **Activity Feed**: Timeline hoạt động
- **Quick Actions**: Truy cập nhanh các chức năng

## ⚙️ Tùy chỉnh

### File cấu hình (`config.ini`)
```ini
[server]
host = 0.0.0.0
port = 8002
debug = true
auto_open_browser = true

[database]
type = sqlite
path = svms_smart_vaccination_v2.db

[security]
jwt_secret_key = your_secret_key
jwt_expiration_hours = 24

[features]
enable_chatbot = true
enable_notifications = true
enable_map_integration = true
```

### Environment Variables
```bash
export SVMS_ENV=production
export SVMS_DATABASE_URL=sqlite:///./production.db
export SVMS_JWT_SECRET=your_super_secret_key
```

## 🚀 Deployment

### Development
```bash
python run_server.py --port 8000 --host 127.0.0.0
```

### Production với Docker
```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
EXPOSE 8002

CMD ["python", "run_server.py"]
```

### Production với Nginx + Gunicorn
```bash
pip install gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8002
```

## 🧪 Testing

### Chạy Tests
```bash
cd backend_api_python
python -m pytest tests/
```

### API Testing với Postman
Import file `SVMS_API.postman_collection.json`

### Load Testing
```bash
ab -n 1000 -c 10 http://localhost:8002/
```

## 📊 Monitoring

### Health Check
```bash
curl http://localhost:8002/api/health
```

### Metrics
- **Response Time**: < 200ms average
- **Uptime**: 99.9% SLA
- **Error Rate**: < 0.1%

## 🔒 Bảo mật

- **JWT Authentication**: Token-based auth
- **Password Hashing**: PBKDF2 với salt
- **CORS Protection**: Bảo vệ cross-origin
- **Input Validation**: Pydantic models
- **Rate Limiting**: API rate limiting
- **HTTPS**: SSL/TLS encryption

## 🤝 Contributing

1. Fork repository
2. Tạo feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Tạo Pull Request

### Coding Standards
- **PEP 8**: Python style guide
- **Type Hints**: Sử dụng type annotations
- **Docstrings**: Google style docstrings
- **Tests**: Unit tests cho tất cả functions

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 📞 Support & Contact

- **📧 Email**: support@svms.vn
- **🌐 Website**: https://svms.vn
- **📱 Hotline**: 1900-xxxx
- **🐛 Issues**: [GitHub Issues](https://github.com/svms/vn/issues)
- **📖 Docs**: [Documentation](https://docs.svms.vn)

## 🙏 Acknowledgments

- **FastAPI**: Modern Python web framework
- **SQLAlchemy**: Python SQL toolkit
- **Chart.js**: Simple yet flexible charts
- **Bootstrap**: CSS framework
- **Font Awesome**: Vector icons

---

<div align="center">

**Made with ❤️ for Vietnamese healthcare system**

⭐ Star us on GitHub | 📧 Contact us | 🌐 Visit website

</div>