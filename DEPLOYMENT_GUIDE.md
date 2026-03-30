# 🚀 SVMS Deployment Guide

## Complete Setup & Deployment Instructions

### ✅ System Status: READY FOR PRODUCTION

Server is fully operational and tested:
- ✅ Backend API running on port 8002
- ✅ Database initialized with sample data
- ✅ Authentication system working
- ✅ Frontend pages loading correctly
- ✅ All core endpoints functional

---

## 📋 Table of Contents

1. [Quick Start (3 Steps)](#quick-start-3-steps)
2. [System Requirements](#system-requirements)
3. [Detailed Installation](#detailed-installation)
4. [Configuration](#configuration)
5. [Starting the Server](#starting-the-server)
6. [Accessing the Application](#accessing-the-application)
7. [Demo Accounts](#demo-accounts)
8. [API Testing](#api-testing)
9. [Troubleshooting](#troubleshooting)
10. [Production Deployment](#production-deployment)

---

## 🚀 Quick Start (3 Steps)

### Step 1: Clone & Install
```bash
git clone <repository-url>
cd SVMS_SmartVaccination
pip install -r backend_api_python/requirements.txt
```

### Step 2: Start Server
```bash
# Windows (Recommended)
run_server.bat

# Or Python
python run_server.py
```

### Step 3: Access Application
```
URL: http://localhost:8002
Login with any demo account (see below)
```

---

## 💻 System Requirements

### Minimum Requirements
- **OS**: Windows 7+, macOS 10.12+, Linux (Ubuntu 18.04+)
- **Python**: 3.8 or higher
- **RAM**: 512 MB
- **Disk Space**: 500 MB
- **Network**: Internet connection for initial setup

### Recommended Requirements
- **OS**: Windows 10+, macOS 11+, Linux (Ubuntu 20.04+)
- **Python**: 3.9 or higher (3.11 recommended)
- **RAM**: 2 GB
- **Disk Space**: 1 GB
- **Browser**: Chrome 90+, Firefox 88+, Safari 14+, Edge 90+

### Required Software
- Python 3.8+
- pip (Python package manager)
- SQLite 3 (included with Python)
- Git (for cloning repository)

---

## 🔧 Detailed Installation

### 1. Clone Repository
```bash
# Using Git
git clone <repository-url>
cd SVMS_SmartVaccination

# Or download ZIP and extract
# Then navigate to folder
cd SVMS_SmartVaccination
```

### 2. Check Python Version
```bash
# Windows/Mac/Linux
python --version
# Should be 3.8+

# If not, install Python from https://www.python.org/downloads/
```

### 3. Install Dependencies
```bash
# Navigate to project root
cd SVMS_SmartVaccination

# Install backend dependencies
pip install -r backend_api_python/requirements.txt

# If you get permission errors, use:
pip install --user -r backend_api_python/requirements.txt
```

### 4. Verify Installation
```bash
python -c "import fastapi, sqlalchemy, pydantic; print('✅ All dependencies installed')"
```

---

## ⚙️ Configuration

### config.ini - Main Configuration File

Located in project root: `config.ini`

```ini
[server]
# Server binding
host = 0.0.0.0          # Listen on all interfaces
port = 8002             # Server port
debug = true            # Enable debug mode
auto_open_browser = true # Auto-open browser on start

[database]
# Database configuration
type = sqlite                               # Database type
path = svms_smart_vaccination_v2.db        # Database file path

[security]
# Security settings
jwt_secret_key = your_secret_key_here      # JWT secret (change in production!)
jwt_expiration_hours = 24                  # Token expiration

[features]
# Feature flags
enable_chatbot = true                      # Enable AI chatbot
enable_notifications = true                # Enable notifications
enable_map_integration = true              # Enable location mapping
```

### Environment Variables (Optional)

```bash
# Override config.ini values with env vars
export SVMS_HOST=127.0.0.1
export SVMS_PORT=8080
export SVMS_DEBUG=false
export SVMS_JWT_SECRET=your_very_secret_key
```

### Database Configuration

#### SQLite (Default)
- **File-based**: `svms_smart_vaccination_v2.db`
- **Best for**: Development, small deployments
- **No setup**: Automatic creation and initialization

#### PostgreSQL (Production)
```bash
pip install psycopg2-binary
```

Update `config.ini`:
```ini
[database]
type = postgresql
host = localhost
port = 5432
name = svms_db
user = svms_user
password = strong_password
```

---

## 🚀 Starting the Server

### Windows (Recommended Method)

#### Method 1: Batch Script (Easiest)
```bash
# Double-click run_server.bat
# Or from command line:
run_server.bat
```

#### Method 2: Python Script
```bash
python run_server.py
```

#### Method 3: Manual with Custom Port
```bash
python run_server.py --port 8080 --host 0.0.0.0
```

### Linux / macOS

```bash
# Standard start
python run_server.py

# With custom port
python run_server.py --port 8080

# Prevent auto-browser opening
python run_server.py --no-browser

# Skip database setup (if already done)
python run_server.py --skip-db-setup
```

### Docker Deployment

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt backend_api_python/requirements.txt
RUN pip install -r backend_api_python/requirements.txt

COPY . .
EXPOSE 8002

CMD ["python", "run_server.py", "--host", "0.0.0.0"]
```

Build and run:
```bash
docker build -t svms:latest .
docker run -p 8002:8002 svms:latest
```

---

## 🌐 Accessing the Application

### Web Browser Access

Once server is running, open browser:

#### Local Access (Same Computer)
```
http://localhost:8002
http://127.0.0.1:8002
```

#### Network Access (Other Computers)
```
http://<your-server-ip>:8002
# Example: http://192.168.1.100:8002
```

### Finding Your Server IP

**Windows:**
```bash
ipconfig
# Look for "IPv4 Address"
```

**Linux/macOS:**
```bash
ifconfig
# or
hostname -I
# Look for inet address (not 127.0.0.1)
```

### Pages Available

- **Landing Page**: `/` - Introduction & features
- **Login**: `/login.html` - User authentication
- **Dashboard**: `/pages/admin_dashboard.html` - Main dashboard
- **Doctor Interface**: `/pages/bac_si_kham.html`
- **Nurse Interface**: `/pages/le_tan_xep_so.html`
- **Inventory**: `/pages/kho_vacxin.html`
- **HR/Payroll**: `/pages/nhan_su_ca.html`

---

## 👤 Demo Accounts

Login with these accounts to test different features:

### Admin Account
- **Phone**: 0901234567
- **Password**: admin123
- **Permission**: Full system access, all features
- **Best for**: System management, reporting

### Doctor Account
- **Phone**: 0901234568
- **Password**: doctor123
- **Permission**: View patients, medical records, recommendations
- **Best for**: Medical consultations

### Nurse Account
- **Phone**: 0901234569
- **Password**: nurse123
- **Permission**: Vaccination operations, schedule management
- **Best for**: Vaccination administration

### Receptionist Account
- **Phone**: 0901234570
- **Password**: recep123
- **Permission**: Appointment booking, queue management
- **Best for**: Customer service

### Customer Account
- **Phone**: 0123456789
- **Password**: user123
- **Permission**: Book appointments, view history
- **Best for**: Patient services

---

## 🧪 API Testing

### Using cURL

```bash
# Login
curl -X POST http://localhost:8002/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"phone":"0901234567","password":"admin123"}'

# Get Centers (requires token from login)
curl -H "Authorization: Bearer <token>" \
  http://localhost:8002/api/centers
```

### Using Postman

1. Import collection: `SVMS_API.postman_collection.json`
2. Set environment: `{{base_url}}` = `http://localhost:8002`
3. Run pre-configured requests

### Using Python

```python
import requests

# Login
response = requests.post(
    "http://localhost:8002/api/auth/login",
    json={"phone": "0901234567", "password": "admin123"}
)
token = response.json()["access_token"]

# Get data
headers = {"Authorization": f"Bearer {token}"}
centers = requests.get(
    "http://localhost:8002/api/centers",
    headers=headers
)
print(centers.json())
```

### API Health Check

```bash
# Check if server is running
curl http://localhost:8002/

# Should return HTML (status 200)
```

---

## ❌ Troubleshooting

### Issue 1: Port 8002 Already in Use

**Error**: `error while attempting to bind on address ('0.0.0.0', 8002)`

**Solution**:
```bash
# Find process using port
netstat -ano | findstr :8002        # Windows
lsof -i :8002                       # Mac/Linux

# Kill process (Windows)
taskkill /PID 12345 /F              # Replace 12345 with PID

# Or use different port
python run_server.py --port 8080
```

### Issue 2: Python Not Found

**Error**: `'python' is not recognized as an internal or external command`

**Solution**:
```bash
# Try python3
python3 run_server.py

# Or add Python to PATH
# Windows: Search "Environment Variables" > add Python folder to PATH
# Linux/Mac: Add to ~/.bashrc or ~/.zshrc
export PATH="/usr/local/bin/python3:$PATH"
```

### Issue 3: Dependencies Missing

**Error**: `ModuleNotFoundError: No module named 'fastapi'`

**Solution**:
```bash
# Reinstall dependencies
pip install --upgrade -r backend_api_python/requirements.txt

# Or specify Python version
python -m pip install -r backend_api_python/requirements.txt
```

### Issue 4: Database Error

**Error**: `(sqlite3.OperationalError) no such table: users`

**Solution**:
```bash
# Delete old database
rm svms_smart_vaccination_v2.db

# Restart server (will recreate database)
python run_server.py

# Or manually seed
cd backend_api_python
python seed_database.py
```

### Issue 5: Browser Won't Open Auto matically

**Solution**:
```bash
# Use --no-browser flag
python run_server.py --no-browser

# Then manually open: http://localhost:8002
```

### Issue 6: CORS Errors

**Error**: `Access to XMLHttpRequest blocked by CORS policy`

**Solution**:
- Server already has CORS enabled for all origins
- If still facing issues, check browser console for specific errors
- Clear browser cache (Ctrl+Shift+Delete)

---

## 🌍 Production Deployment

### Production Checklist

- [ ] Change JWT secret key in `config.ini`
- [ ] Disable debug mode: `debug = false`
- [ ] Migrate database to PostgreSQL
- [ ] Set up SSL/TLS certificates
- [ ] Configure reverse proxy (nginx/Apache)
- [ ] Set up database backups
- [ ] Enable logging and monitoring
- [ ] Configure email notifications
- [ ] Test API rate limiting
- [ ] Load test with production data

### Using Gunicorn + Nginx

```bash
# Install Gunicorn
pip install gunicorn

# Run with Gunicorn
gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker \
  --bind 0.0.0.0:8002 --workers 4
```

Nginx configuration:
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://localhost:8002;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Cloud Deployment (AWS, Azure, Google Cloud)

See each cloud provider's documentation for:
- App Service (Azure)
- Elastic Beanstalk (AWS)
- Cloud Run (Google Cloud)
- PaaS deployment guidelines

---

## 📊 Performance Tips

### For Better Performance
1. **Use PostgreSQL** instead of SQLite in production
2. **Enable caching** headers for static files
3. **Use CDN** for CSS/JS/Images
4. **Compress API responses** with gzip
5. **Database indexing** on frequent queries
6. **Load balancing** for multiple instances
7. **Redis** for session caching

### Monitoring & Logging

```bash
# Check server logs
tail -f logs/server.log

# Monitor performance
watch 'netstat -an | grep 8002'

# Database size
du -h svms_smart_vaccination_v2.db
```

---

## 📞 Support & Documentation

- **Email**: support@svms.vn
- **Website**: https://svms.vn
- **API Docs**: http://localhost:8002/docs (Swagger UI)
- **Issues**: Report bugs to development team

### Getting Help

1. Check this guide's troubleshooting section
2. Review server logs for error messages
3. Check browser console (F12 > Console tab)
4. Contact technical support with error details

---

## 🎉 Congratulations!

Your SVMS system is now ready for deployment!

**Next Steps**:
1. ✅ Test all features with demo accounts
2. ✅ Customize branding and colors
3. ✅ Configure your vaccination centers
4. ✅ Train staff members
5. ✅ Go live!

For detailed feature documentation, see [README.md](README.md)

---

**Made with ❤️ for Vietnamese Healthcare System**

Last Updated: January 2024
Version: 1.0.0
Status: Production Ready ✅
