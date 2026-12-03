import os
import sqlite3
from pathlib import Path
import bcrypt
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


def _upgrade_demo_password_hashes(conn: sqlite3.Connection) -> None:
    """Chuyển các chuỗi hash demo trong seed data sang bcrypt thật (mật khẩu: 123456)."""
    rows = conn.execute(
        "SELECT user_id FROM users WHERE password_hash LIKE '$2b$12$demoHash%'"
    ).fetchall()
    if not rows:
        return
    real_hash = bcrypt.hashpw("123456".encode("utf-8"), bcrypt.gensalt(rounds=10)).decode("utf-8")
    for row in rows:
        conn.execute(
            "UPDATE users SET password_hash = ? WHERE user_id = ?",
            (real_hash, row["user_id"]),
        )
    conn.commit()


def init_sqlite_db() -> None:
    """Khởi tạo tự động 11 bảng CSDL 3NF và dữ liệu mẫu nếu tệp DB chưa tồn tại."""
    need_init = not (DB_FILE.exists() and DB_FILE.stat().st_size > 0)
    conn = get_db_connection()
    try:
        if need_init and SCHEMA_SQLITE_FILE.exists():
            sql_script = SCHEMA_SQLITE_FILE.read_text(encoding="utf-8")
            conn.executescript(sql_script)
            conn.commit()
        _upgrade_demo_password_hashes(conn)
    finally:
        conn.close()
