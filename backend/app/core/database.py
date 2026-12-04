import logging
import os
import sqlite3
import unicodedata
from pathlib import Path

import bcrypt

from app.core.config import settings
from app.core.migrations import run_migrations

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parents[2]
DB_FILE = BASE_DIR / settings.SQLITE_DB_PATH
SCHEMA_SQLITE_FILE = BASE_DIR / "database" / "schema_sqlite.sql"


def _py_lower(value):
    # LOWER() của SQLite chỉ xử lý ký tự ASCII nên "Định" không khớp "định"; hàm này chuẩn hóa Unicode tiếng Việt.
    if value is None:
        return None
    return unicodedata.normalize("NFC", str(value)).lower()


def get_db_connection() -> sqlite3.Connection:
    """Tạo kết nối SQLite đã bật khóa ngoại, WAL mode, busy_timeout và hàm Unicode PY_LOWER."""
    os.makedirs(DB_FILE.parent, exist_ok=True)
    conn = sqlite3.connect(str(DB_FILE), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("PRAGMA busy_timeout = 5000;")
    conn.execute("PRAGMA journal_mode = WAL;")
    conn.create_function("PY_LOWER", 1, _py_lower, deterministic=True)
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


def run_v2_migrations(conn: sqlite3.Connection) -> None:
    """Giữ tương thích ngược cho lời gọi cũ; ủy quyền sang hệ thống migration có phiên bản."""
    run_migrations(conn)


def init_sqlite_db() -> None:
    """Khởi tạo 11 bảng 3NF (nếu DB trống), nạp dữ liệu mẫu và chạy migration có phiên bản V2/V3."""
    from app.core.seed_v2 import seed_v2_learning_content

    need_init = not (DB_FILE.exists() and DB_FILE.stat().st_size > 0)
    conn = get_db_connection()
    try:
        if need_init and SCHEMA_SQLITE_FILE.exists():
            sql_script = SCHEMA_SQLITE_FILE.read_text(encoding="utf-8")
            conn.executescript(sql_script)
            conn.commit()
        _upgrade_demo_password_hashes(conn)
        run_migrations(conn)
        try:
            seed_v2_learning_content(conn)
            # Đảm bảo câu hỏi & bài học mới nạp từ seed_v2 cũng nhận đầy đủ 5E và Bloom
            run_migrations(conn)
        except sqlite3.Error:
            conn.rollback()
            logger.exception("Không thể nạp học liệu mẫu mở rộng, hệ thống vẫn chạy với dữ liệu hiện có.")
    finally:
        conn.close()
