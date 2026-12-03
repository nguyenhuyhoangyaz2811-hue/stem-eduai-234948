from fastapi import APIRouter
from app.schemas.auth import LoginRequest, RegisterRequest

router = APIRouter(prefix="/api/auth", tags=["1. Xác thực & Phân quyền (FR-01)"])


@router.post("/login")
def login(payload: LoginRequest):
    return {"message": "Scaffold endpoint — sẽ hoàn thiện xác thực JWT & bcrypt tại Sprint G3.1", "user": payload.identifier}


@router.post("/register")
def register(payload: RegisterRequest):
    return {"message": "Scaffold endpoint — sẽ hoàn thiện đăng ký học sinh tại Sprint G3.1", "username": payload.username}
