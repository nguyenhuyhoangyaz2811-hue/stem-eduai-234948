from typing import Any, Dict, Literal, Optional
from pydantic import BaseModel, Field


class DailySprintSubmitRequest(BaseModel):
    answers: Dict[str, Any] = Field(default_factory=dict)
    time_spent_sec: int = Field(0, ge=0, le=3600)


class CompanionAskRequest(BaseModel):
    context_type: Literal["GENERAL", "LESSON", "SIMULATION"] = "GENERAL"
    context_id: Optional[int] = Field(None, gt=0)
    message: str = Field(..., min_length=2, max_length=1200)
