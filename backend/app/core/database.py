import os
import sqlite3
from pathlib import Path
from app.core.config import settings

BASE_DIR = Path(__file__).resolve().parents[2]
DB_FILE = BASE_DIR / settings.SQLITE_DB_PATH
SCHEMA_SQLITE_FILE = BASE_DIR / "database" / "schema_sqlite.sql"


def get_db_connection() -> sqlite3.Connection:
    """Tạo kết nối SQLite đã bật kiểm tra khóa ngoại và trả về dạng Row dict."""
    os.makedirs(DB_FILE.parent, exist_ok=True)
    conn = sqlite3.connect(str(DB_FILE))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_sqlite_db() -> None:
    """Khởi tạo tự động 11 bảng CSDL 3NF và dữ liệu mẫu nếu tệp DB chưa tồn tại."""
    if DB_FILE.exists() and DB_FILE.stat().st_size > 0:
        return
    if SCHEMA_SQLITE_FILE.exists():
        conn = get_db_connection()
        try:
            sql_script = SCHEMA_SQLITE_FILE.read_text(encoding="utf-8")
            conn.executescript(sql_script)
            conn.commit()
        finally:
            conn.close()
