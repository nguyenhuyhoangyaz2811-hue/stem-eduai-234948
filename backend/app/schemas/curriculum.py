from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field


class SubjectCreate(BaseModel):
    code: Literal["SCI", "TECH", "ENG", "MATH"]
    name: str = Field(..., min_length=3, max_length=100)
    description: Optional[str] = None
    accent_color: str = Field("#1F4E79", min_length=4, max_length=20)


class SubjectUpdate(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    description: Optional[str] = None
    accent_color: str = Field("#1F4E79", min_length=4, max_length=20)


class TopicCreate(BaseModel):
    title: str = Field(..., min_length=3, max_length=150)
    grade_level: int = Field(..., ge=6, le=12)
    difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"
    learning_goal: Optional[str] = None
    display_order: int = Field(1, ge=1)
    discipline_id: Optional[int] = Field(None, gt=0)


class TopicUpdate(TopicCreate):
    pass


class LessonCreate(BaseModel):
    topic_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=3, max_length=200)
    content_md: str = Field(..., min_length=5)
    duration_min: int = Field(20, gt=0, le=180)
    status: Literal["DRAFT", "PUBLISHED", "ARCHIVED"] = "PUBLISHED"
    engage_prompt: Optional[str] = Field(None, max_length=2000)
    concept_check: Optional[Dict[str, Any]] = None
    semester: int = Field(1, ge=1, le=2)
    curriculum_track: Literal["CORE", "ELECTIVE_TOPIC", "STEM_CLUB"] = "CORE"
    yccd_code: Optional[str] = Field(None, max_length=60)
    yccd_text: Optional[str] = Field(None, max_length=1200)
    textbook_map: Optional[Dict[str, str]] = None
    periods_count: int = Field(2, ge=1, le=10)
    linked_sim_id: Optional[int] = Field(None, gt=0)


class LessonUpdate(LessonCreate):
    pass
