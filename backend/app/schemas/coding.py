from typing import Optional
from pydantic import BaseModel, Field


class CodingExerciseCheckRequest(BaseModel):
    """Dữ liệu nộp kiểm tra bài tập lập trình (chỉ xác thực quy tắc, không thực thi mã nguồn)."""

    answer: Optional[str] = Field(default="", max_length=2000)
    html_code: Optional[str] = Field(default="", max_length=8000)
    css_code: Optional[str] = Field(default="", max_length=8000)
