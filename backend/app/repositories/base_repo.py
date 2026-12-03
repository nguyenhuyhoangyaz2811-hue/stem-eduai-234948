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

    @staticmethod
    def execute(query: str, params: tuple = ()) -> dict[str, int]:
        conn = get_db_connection()
        try:
            cur = conn.execute(query, params)
            conn.commit()
            return {"lastrowid": cur.lastrowid, "rowcount": cur.rowcount}
        finally:
            conn.close()

    @staticmethod
    def log_audit(
        user_id: Optional[int],
        action_type: str,
        entity_name: str,
        entity_id: Optional[int],
        details: str,
        ip_address: str = "127.0.0.1",
    ) -> None:
        BaseRepository.execute(
            """
            INSERT INTO audit_logs (user_id, action_type, entity_name, entity_id, details, ip_address)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, action_type, entity_name, entity_id, details, ip_address),
        )
