"""Pydantic schemas cho Gia sư AI Agentic & Pando Teacher Copilot (STEM-EduAI V8.3)."""

from __future__ import annotations

from typing import Literal, Optional
from pydantic import BaseModel, Field

PlanGoalFocus = Literal["BALANCED", "EXAM_PREP", "FIX_WEAKNESS", "CODING_ENGLISH"]
TeacherDraftType = Literal["LESSON_5E", "EXAM_2025_MATRIX", "INTERVENTION_PLAN", "CLASS_REPORT"]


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


class TutorTeacherDraftCreateRequest(BaseModel):
    draft_type: TeacherDraftType
    title: str = Field(..., min_length=3, max_length=220)
    subject_tag: Optional[str] = Field(default="", max_length=80)
    grade_level: Optional[int] = Field(default=None, ge=6, le=12)
    target_student_name: Optional[str] = Field(default="", max_length=120)
    content_markdown: str = Field(..., min_length=10, max_length=12000)


class TutorTeacherQuickAssignmentRequest(BaseModel):
    classroom_id: int = Field(..., ge=1)
    title: str = Field(..., min_length=3, max_length=200)
    description: Optional[str] = Field(default="", max_length=2000)
    due_days: int = Field(default=3, ge=1, le=30)
    linked_lesson_id: Optional[int] = Field(default=None, ge=1)
    linked_sim_id: Optional[int] = Field(default=None, ge=1)
    linked_quiz_id: Optional[int] = Field(default=None, ge=1)
    semester: int = Field(default=1, ge=1, le=2)
    assessment_type: Literal["TX", "GK", "CK", "PRACTICE"] = Field(default="TX")
