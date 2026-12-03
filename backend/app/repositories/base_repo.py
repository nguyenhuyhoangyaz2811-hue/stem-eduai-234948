from typing import Any, List, Optional
from app.core.database import get_db_connection


class BaseRepository:
    """Layer 3 (DAL): Tập trung truy vấn SQL tham số hóa (Parameterized Query) chống SQLi."""

    @staticmethod
    def fetch_all(query: str, params: tuple = ()) -> List[dict[str, Any]]:
        conn = get_db_connection()
        try:
            rows = conn.execute(query, params).fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    @staticmethod
    def fetch_one(query: str, params: tuple = ()) -> Optional[dict[str, Any]]:
        conn = get_db_connection()
        try:
            row = conn.execute(query, params).fetchone()
            return dict(row) if row else None
        finally:
            conn.close()
