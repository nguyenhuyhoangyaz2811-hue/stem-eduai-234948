from typing import Literal, Optional
from pydantic import BaseModel, Field


class ClassroomCreate(BaseModel):
    name: str = Field(..., min_length=3, max_length=150)
    discipline_id: Optional[int] = Field(None, gt=0)
    grade_level: int = Field(10, ge=6, le=12)
    academic_year: str = Field("2026-2027", min_length=4, max_length=20)
    description: Optional[str] = Field(None, max_length=600)


class ClassroomJoinRequest(BaseModel):
    join_code: str = Field(..., min_length=4, max_length=24)


class AssignmentCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    instructions: Optional[str] = Field(None, max_length=1500)
    lesson_id: Optional[int] = Field(None, gt=0)
    sim_id: Optional[int] = Field(None, gt=0)
    quiz_id: Optional[int] = Field(None, gt=0)
    due_at: str = Field(..., min_length=10, max_length=40)
    semester: int = Field(1, ge=1, le=2)
    assessment_type: Literal["TX", "GK", "CK", "PRACTICE"] = "TX"


class AssignmentCompleteRequest(BaseModel):
    note: Optional[str] = Field(None, max_length=600)


class DiscussionCreate(BaseModel):
    title: str = Field(..., min_length=4, max_length=200)
    content_md: str = Field(..., min_length=5, max_length=4000)


class DiscussionReplyCreate(BaseModel):
    content_md: str = Field(..., min_length=2, max_length=3000)


class ManualGradeCreate(BaseModel):
    user_id: int = Field(..., gt=0)
    semester: int = Field(1, ge=1, le=2)
    assessment_type: Literal["TX", "GK", "CK"] = "TX"
    score: float = Field(..., ge=0.0, le=10.0)
    title: str = Field(..., min_length=2, max_length=200)
    note: Optional[str] = Field(None, max_length=500)
