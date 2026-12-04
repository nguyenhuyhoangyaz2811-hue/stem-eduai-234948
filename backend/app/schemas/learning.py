from typing import Optional
from pydantic import BaseModel, Field


class LessonProgressUpdate(BaseModel):
    is_completed: bool = True


class LessonNoteUpdate(BaseModel):
    content: str = Field("", max_length=5000)
    key_formulas: Optional[str] = Field(None, max_length=3000)


class MistakeMasterUpdate(BaseModel):
    is_mastered: bool = True
