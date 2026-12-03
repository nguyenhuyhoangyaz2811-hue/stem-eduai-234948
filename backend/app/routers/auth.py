from fastapi import APIRouter, Depends, Request
from app.core.security import get_current_user
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services.auth_service import AuthService

router = APIRouter(prefix="/api/auth", tags=["1. Xác thực & Phân quyền (FR-01)"])


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request):
    ip = request.client.host if request.client else "127.0.0.1"
    return AuthService.login(payload, ip)


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(payload: RegisterRequest, request: Request):
    ip = request.client.host if request.client else "127.0.0.1"
    return AuthService.register_student(payload, ip)


@router.get("/me", response_model=UserOut)
def get_me(current_user: dict = Depends(get_current_user)):
    return current_user
