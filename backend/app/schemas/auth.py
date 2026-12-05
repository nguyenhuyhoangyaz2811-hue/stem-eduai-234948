from typing import Literal, Optional
from pydantic import BaseModel, Field, model_validator

TextbookCode = Literal["KNTT", "CTST", "CD"]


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


class ProfileUpdateRequest(BaseModel):
    """Hồ sơ học tập tự cập nhật. Không nhận user_id: luôn lấy từ JWT để loại bỏ IDOR."""

    grade_level: Optional[int] = Field(None, ge=6, le=12, description="Khối lớp 6–12")
    preferred_textbook: Optional[TextbookCode] = Field(None, description="KNTT | CTST | CD")
    full_name: Optional[str] = Field(None, min_length=2, max_length=80)

    @model_validator(mode="after")
    def _require_any_field(self):
        if self.grade_level is None and self.preferred_textbook is None and self.full_name is None:
            raise ValueError("Cần cung cấp ít nhất một trường: grade_level, preferred_textbook hoặc full_name.")
        return self


class ProfileOut(BaseModel):
    user_id: int
    username: str
    email: str
    full_name: str
    role: str
    grade_level: Optional[int] = None
    education_level: Optional[str] = None
    preferred_textbook: str = "KNTT"


class UserOut(BaseModel):
    user_id: int
    username: str
    email: str
    full_name: str
    role: str
    grade_level: Optional[int] = None
    education_level: Optional[str] = None
    preferred_textbook: str = "KNTT"
    status: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
