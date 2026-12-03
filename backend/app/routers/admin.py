from fastapi import APIRouter
from app.repositories.base_repo import BaseRepository

router = APIRouter(prefix="/api/admin", tags=["7. Quản trị RBAC, Nhật ký & Sao lưu (FR-02, FR-14)"])


@router.get("/users")
def list_users_admin():
    return BaseRepository.fetch_all(
        "SELECT user_id, username, email, full_name, role, grade_level, status, created_at FROM users ORDER BY user_id ASC"
    )


@router.get("/audit-logs")
def list_audit_logs():
    return BaseRepository.fetch_all("SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 50")
