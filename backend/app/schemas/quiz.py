from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field


class QuizCreate(BaseModel):
    lesson_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=3, max_length=200)
    time_limit_min: int = Field(15, gt=0, le=180)
    pass_score: float = Field(5.0, ge=0.0, le=10.0)
    is_active: int = Field(1, ge=0, le=1)


class QuizUpdate(QuizCreate):
    pass


class QuestionCreate(BaseModel):
    content: str = Field(..., min_length=5)
    option_a: str = Field(..., min_length=1, max_length=255)
    option_b: str = Field(..., min_length=1, max_length=255)
    option_c: str = Field(..., min_length=1, max_length=255)
    option_d: str = Field(..., min_length=1, max_length=255)
    correct_option: Literal["A", "B", "C", "D"]
    difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"
    weight: float = Field(1.0, gt=0, le=10.0)
    explanation: str = Field(..., min_length=3)


class QuestionUpdate(QuestionCreate):
    pass


class QuizSubmitRequest(BaseModel):
    quiz_id: int = Field(..., gt=0)
    answers: Dict[str, str] = Field(default_factory=dict)
    time_spent_sec: int = Field(..., ge=0)


class SimulationUpdate(BaseModel):
    sim_type: Literal["PROJECTILE_MOTION", "LOGIC_CIRCUIT", "GRAPH_FUNCTION", "CHEM_REACTION"]
    title: str = Field(..., min_length=3, max_length=150)
    default_params: Dict[str, Any]
    guide_text: Optional[str] = None


class SimInteractionCreate(BaseModel):
    sim_id: int = Field(..., gt=0)
    params: Dict[str, Any]
    result_metrics: Dict[str, Any]
    duration_sec: int = Field(0, ge=0, le=7200)


class RecommendationRateRequest(BaseModel):
    user_rating: int = Field(..., ge=1, le=5)
