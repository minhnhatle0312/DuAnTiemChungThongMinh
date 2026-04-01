import argparse
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Run SVMS FastAPI backend")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", default="8002", type=int)
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--no-seed", action="store_true", help="Không seed dữ liệu mẫu khi khởi động")
    args = parser.parse_args()

    root = Path(__file__).resolve().parent
    backend = root / "backend_api_python"

    # cài dependencies nếu cần
    subprocess.run([sys.executable, "-m", "pip", "install", "-r", str(backend / "requirements.txt")], check=False)

    # tạo db + seed (mặc định)
    if not args.no_seed:
        subprocess.run([sys.executable, str(root / "backend_api_python" / "seed_database.py")], check=False)

    # chạy uvicorn
    uvicorn_cmd = [
        sys.executable,
        "-m",
        "uvicorn",
        "main:app",
        "--host",
        args.host,
        "--port",
        str(args.port),
        "--reload",
    ]

    subprocess.run(uvicorn_cmd, cwd=str(backend))


if __name__ == "__main__":
    main()
