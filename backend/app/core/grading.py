"""
Chấm điểm thuần (không truy cập CSDL) cho 4 định dạng câu hỏi v2: MCQ, NUMERIC, FILL_BLANK, TRUE_FALSE.
Dùng chung cho schema (validate đầu vào), chấm bài thi ACID, chế độ luyện tập và sổ tay câu sai.
"""

from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Mapping, Optional, Tuple

QUESTION_TYPES = ("MCQ", "NUMERIC", "FILL_BLANK", "TRUE_FALSE")
MCQ_OPTIONS = ("A", "B", "C", "D")
DEFAULT_TOLERANCE = 0.01
FILL_BLANK_SEPARATOR = "|"
# Sai số dấu phẩy động: 0.1 + 0.2 != 0.3 nên cộng thêm epsilon khi so với tolerance.
FLOAT_EPSILON = 1e-9

_TRUE_TOKENS = {"TRUE", "T", "ĐÚNG", "DUNG", "Đ", "1", "YES"}
_FALSE_TOKENS = {"FALSE", "F", "SAI", "S", "0", "NO"}
_WHITESPACE_RE = re.compile(r"\s+")


def parse_numeric(raw: Any) -> Optional[float]:
    """Đổi chuỗi người dùng nhập thành số; chấp nhận dấu phẩy thập phân kiểu Việt Nam (9,8 -> 9.8)."""
    if raw is None:
        return None
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        value = float(raw)
    else:
        text = str(raw).strip().replace(" ", "").replace(",", ".")
        if not text or text.count(".") > 1:
            return None
        try:
            value = float(text)
        except ValueError:
            return None
    if math.isnan(value) or math.isinf(value):
        return None
    return value


def format_number(value: float) -> str:
    text = f"{value:.6f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def normalize_text(raw: Any) -> str:
    text = unicodedata.normalize("NFC", str(raw or ""))
    return _WHITESPACE_RE.sub(" ", text).strip().lower()


def normalize_bool(raw: Any) -> Optional[str]:
    token = unicodedata.normalize("NFC", str(raw or "")).strip().upper()
    if token in _TRUE_TOKENS:
        return "TRUE"
    if token in _FALSE_TOKENS:
        return "FALSE"
    return None


def split_fill_blank_answers(expected: Any) -> list[str]:
    return [part.strip() for part in str(expected or "").split(FILL_BLANK_SEPARATOR) if part.strip()]


def grade_answer(question: Mapping[str, Any], raw_answer: Any) -> Tuple[bool, Optional[str]]:
    """Trả về (đúng/sai, thông báo lỗi định dạng). Không bao giờ ném ngoại lệ để tránh HTTP 500 khi chấm."""
    qtype = (question.get("question_type") or "MCQ").upper()
    if raw_answer is None or str(raw_answer).strip() == "":
        return False, None

    if qtype == "NUMERIC":
        value = parse_numeric(raw_answer)
        if value is None:
            return False, "Đáp số phải là một số hợp lệ (ví dụ 9.8 hoặc 9,8)."
        expected = parse_numeric(question.get("expected_answer"))
        if expected is None:
            return False, None
        tolerance = question.get("tolerance")
        tolerance = DEFAULT_TOLERANCE if tolerance is None else max(float(tolerance), 0.0)
        return abs(value - expected) <= tolerance + FLOAT_EPSILON, None

    if qtype == "FILL_BLANK":
        given = normalize_text(raw_answer)
        accepted = {normalize_text(item) for item in split_fill_blank_answers(question.get("expected_answer"))}
        return given in accepted, None

    if qtype == "TRUE_FALSE":
        given = normalize_bool(raw_answer)
        if given is None:
            return False, "Chỉ chọn Đúng hoặc Sai."
        return given == normalize_bool(question.get("expected_answer")), None

    chosen = str(raw_answer).strip().upper()
    return chosen == str(question.get("correct_option") or "").upper(), None


def correct_answer_display(question: Mapping[str, Any]) -> str:
    """Chuỗi đáp án đúng thân thiện để hiển thị sau khi chấm."""
    qtype = (question.get("question_type") or "MCQ").upper()
    if qtype == "NUMERIC":
        expected = parse_numeric(question.get("expected_answer"))
        if expected is None:
            return str(question.get("expected_answer") or "")
        unit = (question.get("unit") or "").strip()
        tolerance = question.get("tolerance")
        tolerance = DEFAULT_TOLERANCE if tolerance is None else float(tolerance)
        unit_part = f" {unit}" if unit else ""
        return f"{format_number(expected)}{unit_part} (±{format_number(tolerance)})"
    if qtype == "FILL_BLANK":
        return " hoặc ".join(split_fill_blank_answers(question.get("expected_answer")))
    if qtype == "TRUE_FALSE":
        return "Đúng" if normalize_bool(question.get("expected_answer")) == "TRUE" else "Sai"
    option = str(question.get("correct_option") or "").upper()
    option_text = question.get(f"option_{option.lower()}") if option else None
    return f"{option}. {option_text}" if option_text else option


def answer_display(question: Mapping[str, Any], raw_answer: Any) -> Optional[str]:
    """Hiển thị lại câu trả lời của học sinh (None nếu bỏ trống)."""
    if raw_answer is None or str(raw_answer).strip() == "":
        return None
    qtype = (question.get("question_type") or "MCQ").upper()
    if qtype == "TRUE_FALSE":
        token = normalize_bool(raw_answer)
        if token is None:
            return str(raw_answer).strip()
        return "Đúng" if token == "TRUE" else "Sai"
    if qtype == "MCQ":
        option = str(raw_answer).strip().upper()
        option_text = question.get(f"option_{option.lower()}") if option in MCQ_OPTIONS else None
        return f"{option}. {option_text}" if option_text else option
    if qtype == "NUMERIC":
        unit = (question.get("unit") or "").strip()
        return f"{str(raw_answer).strip()} {unit}".strip()
    return str(raw_answer).strip()
