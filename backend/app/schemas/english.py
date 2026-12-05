from typing import Dict, List, Literal, Optional, Union
from pydantic import BaseModel, Field, model_validator

EnglishCategory = Literal["K12", "COMMUNICATION", "CERTIFICATE"]
CommLevelCode = Literal["ZERO", "BASIC", "CONVERSATIONAL", "CONFIDENT"]
CertCode = Literal["IELTS", "TOEIC", "VSTEP", "CAMBRIDGE"]
AccentCode = Literal["en-US", "en-GB"]
WritingExamType = Literal["IELTS_TASK2", "VSTEP_LETTER", "VSTEP_ESSAY", "THPT_PARAGRAPH", "CUSTOM"]


class EnglishPreferencesUpdate(BaseModel):
    """Cấu hình trình độ Tiếng Anh cá nhân — luôn áp dụng cho user_id từ JWT (chống IDOR)."""

    selected_category: Optional[EnglishCategory] = None
    k12_grade: Optional[int] = Field(None, ge=1, le=12, description="Khối lớp phổ thông từ 1 đến 12")
    comm_level: Optional[CommLevelCode] = None
    target_cert: Optional[CertCode] = None
    accent: Optional[AccentCode] = None

    @model_validator(mode="after")
    def _require_at_least_one(self):
        if (
            self.selected_category is None
            and self.k12_grade is None
            and self.comm_level is None
            and self.target_cert is None
            and self.accent is None
        ):
            raise ValueError("Cần cung cấp ít nhất một trường cấu hình Tiếng Anh.")
        return self


class EnglishExerciseCheckRequest(BaseModel):
    """Đáp án nộp kiểm tra bài tập Tiếng Anh (chuỗi hoặc mảng từ cho SENTENCE_ORDER)."""

    answer: Union[str, List[str]] = Field(default="")


class PlacementSubmitRequest(BaseModel):
    """Nộp bài trắc nghiệm xếp trình độ nhanh 5 câu."""

    answers: Dict[str, str] = Field(default_factory=dict)
    apply_preferences: bool = Field(default=False, description="True để tự lưu lộ trình gợi ý vào hồ sơ")


class SpeakingEvaluateRequest(BaseModel):
    """Dữ liệu luyện nói Tiếng Anh chấm phát âm từng từ (Speaking Coach V7.0)."""

    lesson_id: Optional[int] = Field(None, ge=1)
    target_sentence: str = Field(..., min_length=2, max_length=500)
    spoken_text: str = Field(default="", max_length=500)
    accent: AccentCode = Field(default="en-US")


class WritingEvaluateRequest(BaseModel):
    """Dữ liệu nộp bài viết Tiếng Anh chấm 4 tiêu chí IELTS / VSTEP / THPT (V8.0-B)."""

    exam_type: WritingExamType = Field(default="IELTS_TASK2")
    prompt_id: Optional[str] = Field(default=None, max_length=80)
    prompt_title: str = Field(..., min_length=3, max_length=200)
    essay_text: str = Field(..., min_length=10, max_length=15000)
