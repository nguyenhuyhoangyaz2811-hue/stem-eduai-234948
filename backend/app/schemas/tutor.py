"""Pydantic schemas cho Gia sư AI Agentic Pro Pando AI Tutor (STEM-EduAI V8.2)."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

PlanGoalFocus = Literal["BALANCED", "EXAM_PREP", "FIX_WEAKNESS", "CODING_ENGLISH"]


class TutorChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=1000, description="Câu hỏi gửi tới Gia sư AI Pando")
    current_route: Optional[str] = Field(default="/student/home", max_length=160)
    context_title: Optional[str] = Field(default="", max_length=160)


class TutorPlanGenerateRequest(BaseModel):
    duration_days: int = Field(default=7, ge=1, le=30, description="Số ngày kế hoạch (1–30)")
    goal_focus: PlanGoalFocus = Field(default="BALANCED")


class TutorPlanItemToggleRequest(BaseModel):
    is_completed: bool


class TutorRetrainRequest(BaseModel):
    seed: int = Field(default=42, ge=1, le=99999)


class TutorQuizAnswerRequest(BaseModel):
    question_id: int = Field(..., ge=1)
    selected_option: Literal["A", "B", "C", "D"]


class TutorQuickFlashcardRequest(BaseModel):
    front_md: str = Field(..., min_length=3, max_length=600)
    back_md: str = Field(..., min_length=3, max_length=1400)
    subject_id: int = Field(default=1, ge=1, le=4)


class TutorFeedbackRequest(BaseModel):
    msg_id: int = Field(..., ge=1)
    rating: Literal[-1, 1]
    comment: Optional[str] = Field(default="", max_length=300)


class TutorActiveSampleReviewRequest(BaseModel):
    status: Literal["APPROVED", "IGNORED"]
    corrected_intent: Optional[str] = Field(default=None, max_length=64)
