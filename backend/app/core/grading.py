"""
Chấm điểm thuần (không truy cập CSDL) cho 5 định dạng câu hỏi:
MCQ, NUMERIC, FILL_BLANK, TRUE_FALSE và TRUE_FALSE_GROUP (chùm 4 ý a, b, c, d chuẩn Bộ GD&ĐT 2025).
Dùng chung cho schema (validate đầu vào), chấm bài thi ACID, chế độ luyện tập và sổ tay câu sai.
"""

from __future__ import annotations

import math
import re
import unicodedata
from typing import Any, Dict, Mapping, Optional, Tuple

from app.services.tt22_grading_service import (
    grade_tf_group,
    parse_sub_items,
    parse_tf_group_answer,
)

QUESTION_TYPES = ("MCQ", "NUMERIC", "FILL_BLANK", "TRUE_FALSE", "TRUE_FALSE_GROUP")
MCQ_OPTIONS = ("A", "B", "C", "D")
DEFAULT_TOLERANCE = 0.01
FILL_BLANK_SEPARATOR = "|"
# Sai số dấu phẩy động: 0.1 + 0.2 != 0.3 nên cộng thêm epsilon khi so với tolerance.
FLOAT_EPSILON = 1e-9

_TRUE_TOKENS = {"TRUE", "T", "ĐÚNG", "DUNG", "Đ", "1", "YES"}
_FALSE_TOKENS = {"FALSE", "F", "SAI", "S", "0", "NO"}
_WHITESPACE_RE = re.compile(r"\s+")


def infer_exam_part(question_type: str) -> int:
    """Suy luận Phần đề thi chuẩn Cấu trúc 2025 của Bộ GD&ĐT từ loại câu hỏi."""
    qtype = (question_type or "MCQ").upper()
    if qtype == "MCQ":
        return 1
    if qtype in ("TRUE_FALSE", "TRUE_FALSE_GROUP"):
        return 2
    return 3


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
    if isinstance(raw, bool):
        return "TRUE" if raw else "FALSE"
    token = unicodedata.normalize("NFC", str(raw or "")).strip().upper()
    if token in _TRUE_TOKENS:
        return "TRUE"
    if token in _FALSE_TOKENS:
        return "FALSE"
    return None


def split_fill_blank_answers(expected: Any) -> list[str]:
    return [part.strip() for part in str(expected or "").split(FILL_BLANK_SEPARATOR) if part.strip()]


def grade_answer_detailed(question: Mapping[str, Any], raw_answer: Any) -> Dict[str, Any]:
    """
    Chấm điểm chi tiết cho cả 5 định dạng câu hỏi (hỗ trợ điểm lũy tiến 0.1/0.25/0.5/1.0 cho TRUE_FALSE_GROUP).
    Không bao giờ ném ngoại lệ để tránh HTTP 500 khi chấm bài.
    """
    qtype = (question.get("question_type") or "MCQ").upper()

    if qtype == "TRUE_FALSE_GROUP":
        sub_items = parse_sub_items(question.get("sub_items") or question.get("sub_items_json"))
        tf_res = grade_tf_group(sub_items, raw_answer)
        return {
            "is_correct": tf_res["is_full_correct"],
            "score_ratio": tf_res["score_ratio"],
            "format_error": None,
            "correct_sub_count": tf_res["correct_sub_count"],
            "total_sub_items": tf_res["total_sub_items"],
            "sub_results": tf_res["sub_results"],
        }

    if raw_answer is None or str(raw_answer).strip() == "":
        return {
            "is_correct": False,
            "score_ratio": 0.0,
            "format_error": None,
            "correct_sub_count": None,
            "total_sub_items": None,
            "sub_results": None,
        }

    if qtype == "NUMERIC":
        value = parse_numeric(raw_answer)
        if value is None:
            return {
                "is_correct": False,
                "score_ratio": 0.0,
                "format_error": "Đáp số phải là một số hợp lệ (ví dụ 9.8 hoặc 9,8).",
                "correct_sub_count": None,
                "total_sub_items": None,
                "sub_results": None,
            }
        expected = parse_numeric(question.get("expected_answer"))
        if expected is None:
            ok = False
        else:
            tolerance = question.get("tolerance")
            tolerance = DEFAULT_TOLERANCE if tolerance is None else max(float(tolerance), 0.0)
            ok = abs(value - expected) <= tolerance + FLOAT_EPSILON
        return {
            "is_correct": ok,
            "score_ratio": 1.0 if ok else 0.0,
            "format_error": None,
            "correct_sub_count": None,
            "total_sub_items": None,
            "sub_results": None,
        }

    if qtype == "FILL_BLANK":
        given = normalize_text(raw_answer)
        accepted = {normalize_text(item) for item in split_fill_blank_answers(question.get("expected_answer"))}
        ok = given in accepted
        return {
            "is_correct": ok,
            "score_ratio": 1.0 if ok else 0.0,
            "format_error": None,
            "correct_sub_count": None,
            "total_sub_items": None,
            "sub_results": None,
        }

    if qtype == "TRUE_FALSE":
        given = normalize_bool(raw_answer)
        if given is None:
            return {
                "is_correct": False,
                "score_ratio": 0.0,
                "format_error": "Chỉ chọn Đúng hoặc Sai.",
                "correct_sub_count": None,
                "total_sub_items": None,
                "sub_results": None,
            }
        ok = given == normalize_bool(question.get("expected_answer"))
        return {
            "is_correct": ok,
            "score_ratio": 1.0 if ok else 0.0,
            "format_error": None,
            "correct_sub_count": None,
            "total_sub_items": None,
            "sub_results": None,
        }

    chosen = str(raw_answer).strip().upper()
    ok = chosen == str(question.get("correct_option") or "").upper()
    return {
        "is_correct": ok,
        "score_ratio": 1.0 if ok else 0.0,
        "format_error": None,
        "correct_sub_count": None,
        "total_sub_items": None,
        "sub_results": None,
    }


def grade_answer(question: Mapping[str, Any], raw_answer: Any) -> Tuple[bool, Optional[str]]:
    """Trả về (đúng hoàn toàn/sai, thông báo lỗi định dạng). Tương thích ngược toàn bộ caller V2–V5."""
    detail = grade_answer_detailed(question, raw_answer)
    return bool(detail["is_correct"]), detail["format_error"]


def correct_answer_display(question: Mapping[str, Any]) -> str:
    """Chuỗi đáp án đúng thân thiện để hiển thị sau khi chấm."""
    qtype = (question.get("question_type") or "MCQ").upper()
    if qtype == "TRUE_FALSE_GROUP":
        items = parse_sub_items(question.get("sub_items") or question.get("sub_items_json"))
        if not items:
            return "a–d (Đúng/Sai)"
        return " · ".join(f"{it['key']}) {'Đúng' if it['is_true'] else 'Sai'}" for it in items)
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
    qtype = (question.get("question_type") or "MCQ").upper()
    if qtype == "TRUE_FALSE_GROUP":
        ans_map = parse_tf_group_answer(raw_answer)
        if not any(v is not None for v in ans_map.values()):
            return None
        parts = []
        for key in ("a", "b", "c", "d"):
            val = ans_map.get(key)
            label = "Đúng" if val is True else ("Sai" if val is False else "—")
            parts.append(f"{key}) {label}")
        return " · ".join(parts)

    if raw_answer is None or str(raw_answer).strip() == "":
        return None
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
