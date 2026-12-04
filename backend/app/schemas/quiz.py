from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field, model_validator

from app.core.grading import (
    DEFAULT_TOLERANCE,
    format_number,
    normalize_bool,
    parse_numeric,
    split_fill_blank_answers,
)

QuestionTypeLiteral = Literal["MCQ", "NUMERIC", "FILL_BLANK", "TRUE_FALSE"]
BloomLevelLiteral = Literal["REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE"]


class QuizCreate(BaseModel):
    lesson_id: int = Field(..., gt=0)
    title: str = Field(..., min_length=3, max_length=200)
    time_limit_min: int = Field(15, gt=0, le=180)
    pass_score: float = Field(5.0, ge=0.0, le=10.0)
    is_active: int = Field(1, ge=0, le=1)


class QuizUpdate(QuizCreate):
    pass


class QuestionCreate(BaseModel):
    question_type: QuestionTypeLiteral = "MCQ"
    bloom_level: BloomLevelLiteral = "UNDERSTAND"
    content: str = Field(..., min_length=5)
    option_a: Optional[str] = Field(None, max_length=255)
    option_b: Optional[str] = Field(None, max_length=255)
    option_c: Optional[str] = Field(None, max_length=255)
    option_d: Optional[str] = Field(None, max_length=255)
    correct_option: Optional[Literal["A", "B", "C", "D"]] = None
    expected_answer: Optional[str] = Field(None, max_length=255)
    tolerance: Optional[float] = Field(DEFAULT_TOLERANCE, ge=0.0, le=100000.0)
    unit: Optional[str] = Field(None, max_length=40)
    hint: Optional[str] = Field(None, max_length=600)
    socratic_hints: Optional[List[str]] = Field(None, max_length=3)
    difficulty: Literal["EASY", "MEDIUM", "HARD"] = "MEDIUM"
    weight: float = Field(1.0, gt=0, le=10.0)
    explanation: str = Field(..., min_length=3)

    @model_validator(mode="after")
    def _validate_by_question_type(self) -> "QuestionCreate":
        # Bảng questions giữ NOT NULL trên option_a..d và correct_option để tương thích ngược schema 3NF gốc.
        if self.question_type == "MCQ":
            for field_name in ("option_a", "option_b", "option_c", "option_d"):
                val = getattr(self, field_name)
                if not val or not val.strip():
                    raise ValueError(f"Câu hỏi trắc nghiệm MCQ bắt buộc nhập '{field_name}'.")
            if self.correct_option not in ("A", "B", "C", "D"):
                raise ValueError("Câu hỏi MCQ bắt buộc chọn đáp án đúng A, B, C hoặc D.")
            return self

        if self.question_type == "NUMERIC":
            parsed = parse_numeric(self.expected_answer)
            if parsed is None:
                raise ValueError("Câu hỏi NUMERIC bắt buộc có expected_answer là số hợp lệ.")
            self.expected_answer = format_number(parsed)
            if self.tolerance is None:
                self.tolerance = DEFAULT_TOLERANCE
        elif self.question_type == "FILL_BLANK":
            variants = split_fill_blank_answers(self.expected_answer)
            if not variants:
                raise ValueError("Câu hỏi FILL_BLANK bắt buộc nhập ít nhất một đáp án chuẩn.")
            self.expected_answer = "|".join(variants)
        elif self.question_type == "TRUE_FALSE":
            norm = normalize_bool(self.expected_answer)
            if norm is None:
                raise ValueError("Câu hỏi TRUE_FALSE chỉ nhận expected_answer là TRUE hoặc FALSE.")
            self.expected_answer = norm
            self.option_a = self.option_a or "Đúng"
            self.option_b = self.option_b or "Sai"
            self.option_c = "-"
            self.option_d = "-"
            self.correct_option = "A" if norm == "TRUE" else "B"
            return self

        self.option_a = (self.option_a or "-").strip() or "-"
        self.option_b = (self.option_b or "-").strip() or "-"
        self.option_c = (self.option_c or "-").strip() or "-"
        self.option_d = (self.option_d or "-").strip() or "-"
        self.correct_option = self.correct_option or "A"
        return self


class QuestionUpdate(QuestionCreate):
    pass


class QuizSubmitRequest(BaseModel):
    quiz_id: int = Field(..., gt=0)
    answers: Dict[str, Any] = Field(default_factory=dict)
    time_spent_sec: int = Field(..., ge=0)


class PracticeCheckRequest(BaseModel):
    question_id: int = Field(..., gt=0)
    answer: Any = None


SimulationTypeLiteral = Literal[
    "PROJECTILE_MOTION",
    "CHEM_REACTION",
    "PENDULUM_ENERGY",
    "BINARY_SEARCH",
    "SORTING_ALGO",
    "PATHFINDING_GRID",
    "LOGIC_CIRCUIT",
    "OHM_CIRCUIT",
    "OPTICS_LENS",
    "GRAPH_FUNCTION",
    "TRIG_UNIT_CIRCLE",
    "VECTOR_2D",
    "MENDEL_GENETICS",
    "KEPLER_ORBIT",
    "PH_TITRATION",
    "ROBOT_ARM_IK",
    "WAVE_INTERFERENCE",
    "DNA_TRANSCRIPTION",
    "PROBABILITY_GALTON",
    "PID_CONTROLLER",
]


class SimulationUpdate(BaseModel):
    sim_type: SimulationTypeLiteral
    title: str = Field(..., min_length=3, max_length=150)
    default_params: Dict[str, Any]
    guide_text: Optional[str] = None


class SimInteractionCreate(BaseModel):
    sim_id: int = Field(..., gt=0)
    params: Dict[str, Any]
    result_metrics: Dict[str, Any]
    duration_sec: int = Field(0, ge=0, le=7200)
    hypothesis: Optional[str] = Field(None, max_length=1000)
    conclusion: Optional[str] = Field(None, max_length=1000)


class RecommendationRateRequest(BaseModel):
    user_rating: int = Field(..., ge=1, le=5)
