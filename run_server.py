#!/usr/bin/env python3
"""
SVMS - Smart Vaccination Management System
Server Runner Script

Chạy lệnh này để khởi động server:
python run_server.py

Hoặc với tùy chọn:
python run_server.py --port 8080 --host 0.0.0.0
"""

import argparse
import configparser
import os
import subprocess
import sys
import webbrowser
import time
from pathlib import Path

def get_backend_dir():
    """Hàm helper để tự động tìm thư mục chứa main.py"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # Ưu tiên thư mục backend_api_python nếu có
    if os.path.exists(os.path.join(current_dir, 'backend_api_python', 'main.py')):
        return os.path.join(current_dir, 'backend_api_python')
    # Nếu không, mặc định là thư mục hiện tại
    return current_dir

def load_config():
    """Load configuration from config.ini"""
    config = configparser.ConfigParser()
    config_path = os.path.join(os.path.dirname(__file__), 'config.ini')

    # Default values
    defaults = {
        'host': '0.0.0.0',
        'port': '8002',
        'debug': 'true',
        'auto_open_browser': 'true'
    }

    if os.path.exists(config_path):
        config.read(config_path)
        server_config = config['server'] if config.has_section('server') else {}
    else:
        server_config = defaults
        print("⚠️  Không tìm thấy config.ini, sử dụng cấu hình mặc định")

    return {
        'host': server_config.get('host', defaults['host']),
        'port': int(server_config.get('port', defaults['port'])),
        'debug': server_config.get('debug', defaults['debug']).lower() == 'true',
        'auto_open_browser': server_config.get('auto_open_browser', defaults['auto_open_browser']).lower() == 'true'
    }

def check_dependencies():
    """Kiểm tra các dependencies cần thiết"""
    print("🔍 Đang kiểm tra dependencies...")

    required_packages = {
        'fastapi': 'fastapi',
        'uvicorn': 'uvicorn',
        'sqlalchemy': 'sqlalchemy',
        'pydantic': 'pydantic',
        'python-multipart': 'multipart',
        'passlib': 'passlib',
        'python-jose': 'jose'
    }

    missing_packages = []

    for pip_name, import_name in required_packages.items():
        try:
            __import__(import_name)
        except ImportError:
            missing_packages.append(pip_name)

    if missing_packages:
        print(f"⚠️  Thiếu các package: {', '.join(missing_packages)}")
        print("📦 Đang cài đặt...")

        backend_dir = get_backend_dir()
        req_file = os.path.join(backend_dir, 'requirements.txt')
        
        try:
            if os.path.exists(req_file):
                subprocess.check_call([sys.executable, '-m', 'pip', 'install', '-r', req_file])
            else:
                subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing_packages)
            print("✅ Đã cài đặt thành công!")
        except subprocess.CalledProcessError:
            print("❌ Lỗi khi cài đặt dependencies. Vui lòng kiểm tra lại mạng hoặc cài thủ công.")
            return False

    return True

def setup_database():
    """Thiết lập database và seed dữ liệu"""
    print("🗄️  Đang thiết lập database...")

    try:
        backend_dir = get_backend_dir()
        
        # ĐỔI THƯ MỤC TRƯỚC KHI IMPORT ĐỂ ĐẢM BẢO SQLITE LƯU ĐÚNG CHỖ
        os.chdir(backend_dir)
        sys.path.insert(0, backend_dir)

        from database.db_config import Base, engine
        from seed_database import seed_database

        # Tạo tất cả các bảng nếu chưa có
        Base.metadata.create_all(bind=engine)
        print("✅ Các bảng database đã được tạo/kiểm tra!")

        seed_database()
        print("✅ Database đã sẵn sàng!")
        return True

    except Exception as e:
        print(f"❌ Lỗi khi thiết lập database: {e}")
        return False

def start_server(host='0.0.0.0', port=8002, open_browser=True):
    """Khởi động server"""
    print(f"""
🚀 Khởi động SVMS Server...
📍 Host: {host}
🔌 Port: {port}
🌐 URL: http://localhost:{port}
==================================================""")

    try:
        backend_dir = get_backend_dir()
        os.chdir(backend_dir)

        # Mở browser sau 2 giây
        if open_browser:
            def open_browser_delayed():
                time.sleep(2)
                webbrowser.open(f'http://localhost:{port}/admin_dashboard.html')
            import threading
            threading.Thread(target=open_browser_delayed, daemon=True).start()

        # FIX LỖI PORT: Gọi uvicorn trực tiếp để ép port thay vì gọi main.py
        cmd = [
            sys.executable, '-m', 'uvicorn', 
            'main:app', 
            '--host', str(host), 
            '--port', str(port),
            '--reload'  # Hỗ trợ tự động reload khi sửa code
        ]

        subprocess.run(cmd, check=True)

    except KeyboardInterrupt:
        print("\n👋 Server đã dừng an toàn!")
    except subprocess.CalledProcessError as e:
        print(f"❌ Lỗi khi chạy server: {e}")
        return False

    return True

def main():
    parser = argparse.ArgumentParser(description='SVMS Server Runner')
    parser.add_argument('--host', help='Host để bind server (mặc định từ config.ini)')
    parser.add_argument('--port', type=int, help='Port để chạy server (mặc định từ config.ini)')
    parser.add_argument('--no-browser', action='store_true', help='Không tự động mở browser')
    parser.add_argument('--skip-db-setup', action='store_true', help='Bỏ qua việc thiết lập database')

    args = parser.parse_args()

    print("🏥 SVMS - Smart Vaccination Management System")
    print("=" * 50)

    # Load config
    config = load_config()

    # Override with command line args
    host = args.host or config['host']
    port = args.port or config['port']
    open_browser = config['auto_open_browser'] and not args.no_browser

    # Kiểm tra dependencies
    if not check_dependencies():
        return 1

    # Thiết lập database
    if not args.skip_db_setup:
        if not setup_database():
            return 1

    # Khởi động server
    success = start_server(host=host, port=port, open_browser=open_browser)

    return 0 if success else 1

if __name__ == '__main__':
    exit(main())