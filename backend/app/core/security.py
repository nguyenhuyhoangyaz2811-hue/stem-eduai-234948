from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.config import settings
from app.repositories.base_repo import BaseRepository

bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(plain_password: str) -> str:
    """Băm mật khẩu một chiều bằng bcrypt (NFR-02)."""
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Đối chiếu mật khẩu nhập vào với chuỗi băm bcrypt trong CSDL."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, username: str, role: str) -> str:
    """Sinh JWT Access Token kèm vai trò RBAC (STUDENT / TEACHER / ADMIN)."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_access_token(token: str) -> dict:
    return jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Vui lòng đăng nhập (thiếu Bearer JWT Token).",
        )
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = int(payload.get("sub", 0))
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.")
    except (jwt.InvalidTokenError, ValueError):
        raise HTTPException(status_code=401, detail="JWT Token không hợp lệ.")

    user = BaseRepository.fetch_one(
        """
        SELECT user_id, username, email, full_name, role, grade_level, status, created_at
        FROM users WHERE user_id = ?
        """,
        (user_id,),
    )
    if not user:
        raise HTTPException(status_code=401, detail="Tài khoản không tồn tại.")
    if user["status"] == "LOCKED":
        raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa (LOCKED). Liên hệ Quản trị viên.")
    return user


def require_roles(*allowed_roles: str):
    """Dependency kiểm tra vai trò RBAC và ghi vết truy cập trái phép (HTTP 403)."""
    def _checker(request: Request, current_user: dict = Depends(get_current_user)) -> dict:
        if current_user["role"] not in allowed_roles:
            client_ip = request.client.host if request.client else "127.0.0.1"
            BaseRepository.log_audit(
                user_id=current_user["user_id"],
                action_type="BLOCK_403",
                entity_name="RBAC",
                entity_id=None,
                details=f"Chặn {current_user['username']} ({current_user['role']}) truy cập {request.method} {request.url.path}",
                ip_address=client_ip,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Bạn không có quyền thực hiện thao tác này (yêu cầu: {', '.join(allowed_roles)}).",
            )
        return current_user

    return _checker
