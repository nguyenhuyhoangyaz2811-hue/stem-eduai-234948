"""Router API cho Phòng Tập trung Tự học Pomodoro (V8.0-C)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, status

from app.core.security import get_current_user
from app.schemas.focus import FocusSessionCreate
from app.services.focus_service import FocusService

router = APIRouter(prefix="/api/focus", tags=["14. Phòng Tập trung Pomodoro (V8.0-C)"])


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
def create_focus_session(
    payload: FocusSessionCreate,
    current_user: dict = Depends(get_current_user),
):
    return FocusService.create_session(payload, current_user)


@router.get("/stats")
def get_focus_stats(
    current_user: dict = Depends(get_current_user),
):
    return FocusService.get_stats(current_user)
