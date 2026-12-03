import sqlite3
from fastapi import HTTPException
from app.core.sanitizer import sanitize_text
from app.core.security import create_access_token, hash_password, verify_password
from app.repositories.base_repo import BaseRepository
from app.schemas.auth import AdminCreateUserRequest, LoginRequest, RegisterRequest


class AuthService:
    @staticmethod
    def login(payload: LoginRequest, ip_address: str = "127.0.0.1") -> dict:
        user = BaseRepository.fetch_one(
            """
            SELECT user_id, username, email, password_hash, full_name, role, grade_level, status
            FROM users
            WHERE LOWER(username) = LOWER(?) OR LOWER(email) = LOWER(?)
            """,
            (payload.identifier.strip(), payload.identifier.strip()),
        )
        if not user or not verify_password(payload.password, user["password_hash"]):
            raise HTTPException(status_code=401, detail="Sai tên đăng nhập/email hoặc mật khẩu.")

        if user["status"] == "LOCKED":
            BaseRepository.log_audit(
                user["user_id"], "LOGIN_BLOCKED", "users", user["user_id"],
                f"Chặn đăng nhập tài khoản bị khóa: {user['username']}", ip_address,
            )
            raise HTTPException(status_code=403, detail="Tài khoản của bạn đang bị khóa (LOCKED).")

        token = create_access_token(user["user_id"], user["username"], user["role"])
        BaseRepository.log_audit(
            user["user_id"], "LOGIN", "users", user["user_id"],
            f"Đăng nhập thành công ({user['role']}): {user['username']}", ip_address,
        )
        user_out = {k: v for k, v in user.items() if k != "password_hash"}
        return {"access_token": token, "token_type": "bearer", "user": user_out}

    @staticmethod
    def register_student(payload: RegisterRequest, ip_address: str = "127.0.0.1") -> dict:
        clean_username = sanitize_text(payload.username)
        clean_fullname = sanitize_text(payload.full_name)
        pwd_hash = hash_password(payload.password)
        try:
            res = BaseRepository.execute(
                """
                INSERT INTO users (username, email, password_hash, full_name, role, grade_level, status)
                VALUES (?, ?, ?, ?, 'STUDENT', ?, 'ACTIVE')
                """,
                (
                    clean_username,
                    payload.email.strip().lower(),
                    pwd_hash,
                    clean_fullname,
                    payload.grade_level,
                ),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Tên đăng nhập hoặc email đã tồn tại trên hệ thống.")

        user_id = res["lastrowid"]
        BaseRepository.log_audit(
            user_id, "REGISTER", "users", user_id,
            f"Học sinh đăng ký mới: {clean_username}", ip_address,
        )
        token = create_access_token(user_id, clean_username, "STUDENT")
        user_out = BaseRepository.fetch_one(
            "SELECT user_id, username, email, full_name, role, grade_level, status FROM users WHERE user_id = ?",
            (user_id,),
        )
        return {"access_token": token, "token_type": "bearer", "user": user_out}

    @staticmethod
    def admin_create_user(payload: AdminCreateUserRequest, admin_user: dict, ip_address: str) -> dict:
        clean_username = sanitize_text(payload.username)
        clean_fullname = sanitize_text(payload.full_name)
        grade = payload.grade_level if payload.role == "STUDENT" else None
        pwd_hash = hash_password(payload.password)
        try:
            res = BaseRepository.execute(
                """
                INSERT INTO users (username, email, password_hash, full_name, role, grade_level, status)
                VALUES (?, ?, ?, ?, ?, ?, 'ACTIVE')
                """,
                (
                    clean_username,
                    payload.email.strip().lower(),
                    pwd_hash,
                    clean_fullname,
                    payload.role,
                    grade,
                ),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Tên đăng nhập hoặc email đã được sử dụng.")

        new_id = res["lastrowid"]
        BaseRepository.log_audit(
            admin_user["user_id"], "CREATE_USER", "users", new_id,
            f"Admin {admin_user['username']} tạo tài khoản {clean_username} ({payload.role})", ip_address,
        )
        return BaseRepository.fetch_one(
            "SELECT user_id, username, email, full_name, role, grade_level, status, created_at FROM users WHERE user_id = ?",
            (new_id,),
        )
