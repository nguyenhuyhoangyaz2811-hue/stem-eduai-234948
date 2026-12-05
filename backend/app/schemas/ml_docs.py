from typing import Optional
from pydantic import BaseModel, Field


class MLSimulateRequest(BaseModel):
    """8 đặc trưng đầu vào cho mô phỏng kịch bản What-If chạy qua mô hình .joblib."""

    avg_quiz_score: float = Field(..., ge=0.0, le=10.0)
    quiz_attempts: int = Field(5, ge=0, le=30)
    lesson_completion_rate: float = Field(0.5, ge=0.0, le=1.0)
    sim_sessions: int = Field(4, ge=0, le=40)
    mistake_unresolved: int = Field(2, ge=0, le=20)
    sm2_retention_rate: float = Field(0.6, ge=0.0, le=1.0)
    study_streak_days: int = Field(5, ge=0, le=60)
    bloom_apply_accuracy: float = Field(0.6, ge=0.0, le=1.0)


class MLRetrainRequest(BaseModel):
    seed: int = Field(42, ge=1, le=99999)
    include_db_records: bool = Field(True)


class MLRagAskRequest(BaseModel):
    """Truy vấn hỏi-đáp xuyên toàn hệ thống qua động cơ Local Vector RAG (TF-IDF + Cosine)."""

    query: str = Field(..., min_length=2, max_length=600)
    top_k: int = Field(3, ge=1, le=5)


class AnalyzeTextDocumentRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    content: str = Field(..., min_length=20, max_length=40000)
    subject_tag: Optional[str] = Field(default="", max_length=60)
