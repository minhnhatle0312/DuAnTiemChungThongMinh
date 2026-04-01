"""Alias module để giữ nguyên import hiện tại (from db_config import ...)
Để backend_python hoạt động mà không cần sửa từng module con.
"""

from database.db_config import *

__all__ = [
    "settings",
    "engine",
    "SessionLocal",
    "Base",
    "get_db",
    "test_db_connection",
    "init_db",
]
