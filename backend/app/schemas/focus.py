"""Pydantic schemas cho Phòng Tập trung Tự học Pomodoro (V8.0-C)."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

FocusModeLabel = Literal["POMODORO_25", "DEEP_50", "SPRINT_15", "CUSTOM"]
FocusSessionStatus = Literal["COMPLETED", "ABANDONED"]


class FocusSessionCreate(BaseModel):
    mode_label: FocusModeLabel = Field(default="POMODORO_25")
    focus_minutes: int = Field(..., ge=5, le=180, description="Thời lượng tập trung tính bằng phút (5–180)")
    subject_tag: Optional[str] = Field(default="Tự học STEM", max_length=80)
    goal_text: Optional[str] = Field(default="", max_length=240)
    tasks_completed: int = Field(default=0, ge=0, le=50)
    status: FocusSessionStatus = Field(default="COMPLETED")
