from typing import Literal, Optional
from pydantic import BaseModel, Field


class LoginRequest(BaseModel):
    identifier: str = Field(..., min_length=3, description="Email hoặc tên đăng nhập")
    password: str = Field(..., min_length=6, description="Mật khẩu người dùng")


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=100)
    password: str = Field(..., min_length=6, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=100)
    grade_level: int = Field(10, ge=6, le=12)


class AdminCreateUserRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=100)
    password: str = Field(..., min_length=6, max_length=100)
    full_name: str = Field(..., min_length=2, max_length=100)
    role: Literal["STUDENT", "TEACHER", "ADMIN"] = "TEACHER"
    grade_level: Optional[int] = Field(None, ge=6, le=12)


class UserStatusUpdate(BaseModel):
    status: Literal["ACTIVE", "LOCKED"]


class UserRoleUpdate(BaseModel):
    role: Literal["STUDENT", "TEACHER", "ADMIN"]


class UserOut(BaseModel):
    user_id: int
    username: str
    email: str
    full_name: str
    role: str
    grade_level: Optional[int] = None
    status: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
