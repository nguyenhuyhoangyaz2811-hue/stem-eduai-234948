from typing import Dict, Literal, Optional
from pydantic import BaseModel, Field, model_validator

BloomLevelLiteral = Literal["REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE"]
ErrorCategoryLiteral = Literal[
    "CONCEPT_GAP",
    "FORMULA_ERROR",
    "UNIT_CALC_ERROR",
    "MISREAD_PROMPT",
]
ReviewQualityLiteral = Literal["AGAIN", "HARD", "GOOD"]


class SocraticHintRequest(BaseModel):
    question_id: int = Field(..., gt=0)
    level: int = Field(1, ge=1, le=3)


class ErrorReflectionCreate(BaseModel):
    submission_id: int = Field(..., gt=0)
    question_id: int = Field(..., gt=0)
    error_category: ErrorCategoryLiteral
    note: Optional[str] = Field(None, max_length=600)


class ReviewCardCreate(BaseModel):
    subject_id: Optional[int] = Field(None, gt=0)
    source_type: Literal["FLASHCARD", "MISTAKE"] = "FLASHCARD"
    source_question_id: Optional[int] = Field(None, gt=0)
    front_md: Optional[str] = Field(None, max_length=2000)
    back_md: Optional[str] = Field(None, max_length=3000)

    @model_validator(mode="after")
    def _validate_source(self) -> "ReviewCardCreate":
        if self.source_type == "MISTAKE":
            if not self.source_question_id:
                raise ValueError("Thẻ ôn tập nguồn MISTAKE bắt buộc truyền source_question_id.")
            return self
        if not self.front_md or len(self.front_md.strip()) < 3:
            raise ValueError("Mặt trước thẻ công thức (front_md) cần ít nhất 3 ký tự.")
        if not self.back_md or len(self.back_md.strip()) < 3:
            raise ValueError("Mặt sau thẻ công thức (back_md) cần ít nhất 3 ký tự.")
        return self


class ReviewCardGradeRequest(BaseModel):
    quality: ReviewQualityLiteral


class AdaptiveQuizGenerateRequest(BaseModel):
    lesson_id: int = Field(..., gt=0)
    subject_id: Optional[int] = Field(None, gt=0)
    title: str = Field(..., min_length=3, max_length=200)
    time_limit_min: int = Field(20, gt=0, le=180)
    pass_score: float = Field(5.0, ge=0.0, le=10.0)
    bloom_counts: Dict[BloomLevelLiteral, int] = Field(
        default_factory=lambda: {"REMEMBER": 2, "UNDERSTAND": 2, "APPLY": 1, "ANALYZE": 1}
    )

    @model_validator(mode="after")
    def _validate_counts(self) -> "AdaptiveQuizGenerateRequest":
        total = 0
        for level, cnt in self.bloom_counts.items():
            if cnt < 0:
                raise ValueError(f"Số câu mức {level} không được âm.")
            total += cnt
        if total < 1 or total > 40:
            raise ValueError("Tổng số câu hỏi sinh tự động phải nằm trong khoảng 1 đến 40 câu.")
        return self
