from typing import Dict, Literal
from pydantic import BaseModel, Field


class QuestionCreate(BaseModel):
    content: str = Field(..., min_length=5)
    option_a: str = Field(..., min_length=1)
    option_b: str = Field(..., min_length=1)
    option_c: str = Field(..., min_length=1)
    option_d: str = Field(..., min_length=1)
    correct_option: Literal["A", "B", "C", "D"]
    difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"
    weight: float = Field(1.0, gt=0)
    explanation: str = Field(..., min_length=3)


class QuizSubmitRequest(BaseModel):
    quiz_id: int = Field(..., gt=0)
    answers: Dict[str, str]
    time_spent_sec: int = Field(..., ge=0)
