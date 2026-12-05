from datetime import datetime, timedelta, timezone
import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from app.core.config import settings
from app.repositories.base_repo import BaseRepository

bearer_scheme = HTTPBearer(auto_error=False)
ALLOWED_JWT_ALGORITHMS = ("HS256", "HS384", "HS512")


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


def _get_safe_jwt_algorithm() -> str:
    alg = (settings.JWT_ALGORITHM or "HS256").strip().upper()
    if alg not in ALLOWED_JWT_ALGORITHMS:
        raise HTTPException(status_code=401, detail="Thuật toán ký JWT không được phép.")
    return alg


def create_access_token(user_id: int, username: str, role: str) -> str:
    """Sinh JWT Access Token kèm vai trò RBAC (STUDENT / TEACHER / ADMIN)."""
    alg = _get_safe_jwt_algorithm()
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "username": username,
        "role": role,
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=alg)


def decode_access_token(token: str) -> dict:
    """Giải mã JWT với danh sách thuật toán tường minh (chặn tuyệt đối alg='none')."""
    alg = _get_safe_jwt_algorithm()
    return jwt.decode(
        token,
        settings.JWT_SECRET_KEY,
        algorithms=[alg],
        options={"require": ["exp", "sub"]},
    )


THCS_MAX_GRADE = 9


def education_level_of(grade_level: int | None) -> str | None:
    """Cấp học theo GDPT 2018: THCS (6–9), THPT (10–12)."""
    if grade_level is None:
        return None
    return "THCS" if int(grade_level) <= THCS_MAX_GRADE else "THPT"


def attach_profile_fields(user: dict) -> dict:
    """Bổ sung education_level (suy ra từ grade_level) và mặc định bộ SGK vào payload người dùng."""
    user["education_level"] = education_level_of(user.get("grade_level"))
    user.setdefault("preferred_textbook", "KNTT")
    return user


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
        if user_id <= 0:
            raise ValueError("Invalid subject")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.")
    except (jwt.InvalidTokenError, ValueError, TypeError):
        raise HTTPException(status_code=401, detail="JWT Token không hợp lệ.")

    user = BaseRepository.fetch_one(
        """
        SELECT user_id, username, email, full_name, role, grade_level, preferred_textbook,
               status, created_at
        FROM users WHERE user_id = ?
        """,
        (user_id,),
    )
    if not user:
        raise HTTPException(status_code=401, detail="Tài khoản không tồn tại.")
    if user["status"] == "LOCKED":
        raise HTTPException(status_code=403, detail="Tài khoản đã bị khóa (LOCKED). Liên hệ Quản trị viên.")
    return attach_profile_fields(user)


def get_optional_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
) -> dict | None:
    """Trả thông tin người dùng nếu có Bearer token hợp lệ, ngược lại trả None cho API công khai."""
    if not credentials or not credentials.credentials:
        return None
    try:
        return get_current_user(credentials)
    except HTTPException:
        return None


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
