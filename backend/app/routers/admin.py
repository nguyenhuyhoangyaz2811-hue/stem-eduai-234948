import json
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from app.core.security import require_roles
from app.repositories.base_repo import BaseRepository
from app.schemas.auth import AdminCreateUserRequest, UserRoleUpdate, UserStatusUpdate
from app.services.analytics_service import AnalyticsService
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/admin", tags=["7. Quản trị RBAC, Nhật ký & Sao lưu (FR-02, FR-14)"])


@router.get("/users")
def list_users_admin(_: dict = Depends(require_roles("ADMIN"))):
    return BaseRepository.fetch_all(
        "SELECT user_id, username, email, full_name, role, grade_level, status, created_at FROM users ORDER BY user_id ASC"
    )


@router.post("/users", status_code=201)
def create_user_admin(
    payload: AdminCreateUserRequest,
    request: Request,
    admin_user: dict = Depends(require_roles("ADMIN")),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return AuthService.admin_create_user(payload, admin_user, ip)


@router.patch("/users/{user_id}/status")
def update_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    admin_user: dict = Depends(require_roles("ADMIN")),
):
    if user_id == admin_user["user_id"] and payload.status == "LOCKED":
        raise HTTPException(status_code=400, detail="Không thể tự khóa tài khoản Quản trị viên đang đăng nhập.")
    res = BaseRepository.execute("UPDATE users SET status = ? WHERE user_id = ?", (payload.status, user_id))
    if res["rowcount"] == 0:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng.")
    BaseRepository.log_audit(
        admin_user["user_id"], "UPDATE_USER_STATUS", "users", user_id,
        f"Đổi trạng thái user #{user_id} sang {payload.status}",
    )
    return {"user_id": user_id, "status": payload.status}


@router.patch("/users/{user_id}/role")
def update_user_role(
    user_id: int,
    payload: UserRoleUpdate,
    admin_user: dict = Depends(require_roles("ADMIN")),
):
    if user_id == admin_user["user_id"] and payload.role != "ADMIN":
        raise HTTPException(status_code=400, detail="Không thể tự hạ quyền tài khoản Quản trị viên đang đăng nhập.")
    res = BaseRepository.execute("UPDATE users SET role = ? WHERE user_id = ?", (payload.role, user_id))
    if res["rowcount"] == 0:
        raise HTTPException(status_code=404, detail="Không tìm thấy người dùng.")
    BaseRepository.log_audit(
        admin_user["user_id"], "UPDATE_USER_ROLE", "users", user_id,
        f"Phân quyền user #{user_id} thành {payload.role}",
    )
    return {"user_id": user_id, "role": payload.role}


@router.get("/audit-logs")
def list_audit_logs(_: dict = Depends(require_roles("ADMIN"))):
    return BaseRepository.fetch_all("SELECT * FROM audit_logs ORDER BY log_id DESC LIMIT 60")


@router.get("/backup")
def backup_database_json(admin_user: dict = Depends(require_roles("ADMIN"))):
    payload = AnalyticsService.build_database_backup(admin_user)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    content = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
    return Response(
        content=content,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="stem_eduai_backup_{stamp}.json"'},
    )
