"""
Động cơ Gia sư Socratic 3 Tầng (Socratic Scaffolding Tutor) cho STEM-EduAI V3.0.
Nguyên tắc sư phạm:
- Tầng 1 (Định hướng tư duy): Gọi tên định luật, khái niệm hoặc dữ kiện trọng tâm (tuyệt đối không lộ đáp án).
- Tầng 2 (Khung công thức / Chiến lược): Trình bày công thức KaTeX hoặc chiến lược thiết lập bài toán (không lộ đáp án cuối).
- Tầng 3 (Dẫn giải từng bước): Hướng dẫn chi tiết các bước biến đổi gần tới kết quả cuối (dùng Groq < 3s nếu có API Key, tự rơi về PEDAGOGY_FALLBACK).
"""

from __future__ import annotations

import json
import re
from typing import Any, List, Mapping

import httpx

from app.core.config import settings

MAX_SOCRATIC_LEVEL = 3

_BLOOM_GUIDANCE = {
    "REMEMBER": "Hãy nhớ lại định nghĩa, ký hiệu chuẩn hoặc tính chất cơ bản nhất của chủ đề này.",
    "UNDERSTAND": "Hãy giải thích mối quan hệ nhân quả giữa các đại lượng thay vì chỉ nhớ máy móc.",
    "APPLY": "Hãy liệt kê các đại lượng đã biết kèm đơn vị chuẩn SI, sau đó chọn đúng công thức liên hệ.",
    "ANALYZE": "Hãy tách bài toán thành 2 bước nhỏ, kiểm tra điều kiện biên hoặc so sánh hai trường hợp.",
}

_QTYPE_STRATEGY = {
    "MCQ": "Thử loại trừ trước 2 phương án sai về đơn vị hoặc chiều biến thiên trước khi tính chính xác.",
    "NUMERIC": "Chuyển toàn bộ dữ kiện về cùng hệ đơn vị rồi thay số từng bước; kiểm tra lại chữ số thập phân.",
    "FILL_BLANK": "Xác định từ khóa chuyên môn hoặc ký hiệu chuẩn ngắn gọn gắn liền với định luật đang học.",
    "TRUE_FALSE": "Kiểm tra xem mệnh đề có ngoại lệ hay ngược chiều với công thức gốc hay không.",
    "TRUE_FALSE_GROUP": "Đọc kỹ dữ kiện thực nghiệm và kiểm chứng độc lập từng mệnh đề a, b, c, d bằng công thức hoặc định luật tương ứng.",
}


def _extract_custom_hints(question: Mapping[str, Any]) -> List[str]:
    raw = question.get("socratic_hints_json")
    if not raw:
        return []
    try:
        parsed = json.loads(raw) if isinstance(raw, str) else raw
        if isinstance(parsed, list):
            return [str(item).strip() for item in parsed if str(item).strip()]
    except Exception:
        return []
    return []


def _strip_final_answer_from_explanation(explanation: str, question: Mapping[str, Any]) -> str:
    """Rút gọn lời giải thành bước dẫn gần tới kết quả cuối (tránh đọc thẳng chữ Đáp án A/B/C/D)."""
    text = str(explanation or "").strip()
    if not text:
        return "Thay trực tiếp các giá trị đã cho vào công thức ở Tầng 2 và kiểm tra lại đơn vị đo cuối cùng."
    # Gỡ tiền tố khẳng định đáp án thô nếu có
    cleaned = re.sub(r"^(Đúng|Sai|Đáp án\s*[A-D])\s*[.:!]\s*", "", text, flags=re.IGNORECASE).strip()
    expected = str(question.get("expected_answer") or "").strip()
    if expected and len(expected) >= 2:
        first_variant = expected.split("|")[0].strip()
        if first_variant and first_variant in cleaned:
            cleaned = cleaned.replace(first_variant, "[kết quả cuối]")
    return cleaned or "Thay các đại lượng đã chuẩn hóa đơn vị vào công thức bước trước để thu kết quả."


def _build_fallback_hints(question: Mapping[str, Any], topic_title: str = "") -> List[str]:
    custom = _extract_custom_hints(question)
    if len(custom) >= 3:
        return custom[:3]

    bloom = str(question.get("bloom_level") or "UNDERSTAND").upper()
    qtype = str(question.get("question_type") or "MCQ").upper()
    base_hint = str(question.get("hint") or "").strip()
    topic_label = f"trong chủ đề '{topic_title}'" if topic_title else "trong bài học này"

    level_1 = (
        custom[0]
        if len(custom) >= 1
        else f"Định hướng tư duy ({topic_label}): {_BLOOM_GUIDANCE.get(bloom, _BLOOM_GUIDANCE['UNDERSTAND'])}"
    )
    level_2 = (
        custom[1]
        if len(custom) >= 2
        else (
            f"Khung công thức / chiến lược: {base_hint}"
            if base_hint
            else f"Chiến lược phân tích: {_QTYPE_STRATEGY.get(qtype, _QTYPE_STRATEGY['MCQ'])}"
        )
    )
    level_3 = (
        custom[2]
        if len(custom) >= 3
        else f"Dẫn giải từng bước: {_strip_final_answer_from_explanation(str(question.get('explanation') or ''), question)}"
    )
    return [level_1, level_2, level_3]


def _call_groq_socratic_level3(question: Mapping[str, Any], topic_title: str) -> str | None:
    api_key = (settings.GROQ_API_KEY or "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return None

    prompt = (
        "Bạn là Giáo sư Sư phạm STEM hướng dẫn học sinh theo phương pháp Socratic (KHÔNG mớm trực tiếp đáp án cuối). "
        f"Chủ đề: '{topic_title}'. Câu hỏi: {question.get('content', '')}. "
        f"Gợi ý nền tảng: {question.get('hint') or 'Không có'}. "
        "Hãy viết 1 gợi ý Tầng 3 bằng tiếng Việt (tối đa 55 từ, dùng LaTeX $...$ nếu có công thức) "
        "dẫn dắt học sinh tới ngay trước bước tính kết quả cuối cùng, tuyệt đối không nêu chữ đáp án A/B/C/D hay con số đáp án cuối."
    )
    try:
        with httpx.Client(timeout=float(settings.GROQ_TIMEOUT_SECONDS)) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.25,
                    "max_tokens": 180,
                },
            )
            resp.raise_for_status()
            content = str(resp.json()["choices"][0]["message"]["content"] or "").strip()
            return content if len(content) >= 12 else None
    except Exception:
        return None


def generate_socratic_hint(
    question: Mapping[str, Any],
    level: int,
    topic_title: str = "",
) -> dict:
    """Trả gợi ý Socratic đúng tầng 1..3 (không lộ đáp án ở tầng 1-2, có Groq fallback < 3s ở tầng 3)."""
    clamped_level = max(1, min(MAX_SOCRATIC_LEVEL, int(level)))
    hints = _build_fallback_hints(question, topic_title=topic_title)
    source = "PEDAGOGY_FALLBACK"
    hint_text = hints[clamped_level - 1]

    if clamped_level == MAX_SOCRATIC_LEVEL:
        llm_hint = _call_groq_socratic_level3(question, topic_title=topic_title)
        if llm_hint:
            hint_text = llm_hint
            source = "GROQ_LLM"

    level_labels = {
        1: "Tầng 1 — Định hướng tư duy",
        2: "Tầng 2 — Khung công thức & Chiến lược",
        3: "Tầng 3 — Dẫn giải từng bước",
    }

    return {
        "question_id": int(question["question_id"]),
        "level": clamped_level,
        "level_label": level_labels[clamped_level],
        "hint_text": hint_text,
        "source": source,
        "has_next_level": clamped_level < MAX_SOCRATIC_LEVEL,
    }
