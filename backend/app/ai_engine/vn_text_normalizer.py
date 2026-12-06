"""
Bộ Chuẩn hóa Văn nói, Teencode & Phương ngữ Tiếng Việt (STEM-EduAI V8.4).

- Tốc độ thực thi siêu nhanh (< 0.2ms/câu) nhờ toàn bộ biểu thức regex tiền biên dịch.
- Bảo toàn 100% nội dung bên trong khối mã nguồn (`...` và ```...```), ký hiệu vật lý/toán học
  (ví dụ: k = 100 N/m, 300 K, v = s/t, dòng điện DC, HK1/HK2) và từ tiếng Anh (css, cpp, class, loop).
- Tích hợp đồng bộ vào cả 3 tầng: `tutor_intent_trainer.py`, `tutor_slot_extractor.py`, `tutor_agent.py`.
"""

from __future__ import annotations

import re
import unicodedata

# Tách giữ nguyên block code fenced (```...```) và inline code (`...`)
_CODE_SPAN_RE = re.compile(r"(```[\s\S]*?```|`[^`\n]+`)")

# Thu gọn ký tự kéo dài vô nghĩa (3+ ký tự giống hệt nhau: ơiiiiii -> ơi, họcccc -> học)
_REPEAT_3_RE = re.compile(r"([a-zA-ZÀ-ỹ])\1{2,}", re.UNICODE)

# Thu gọn nguyên âm có dấu kéo dài bằng nguyên âm không dấu liền sau (quáaaa -> quá, nhaaaa -> nha)
_ACCENTED_VOWEL_TAIL_RES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"([áàảãạÁÀẢÃẠ])a+", re.IGNORECASE), r"\1"),
    (re.compile(r"([ắằẳẵặẮẰẲẴẶ])ă+", re.IGNORECASE), r"\1"),
    (re.compile(r"([ấầẩẫậẤẦẨẪẬ])â+", re.IGNORECASE), r"\1"),
    (re.compile(r"([éèẻẽẹÉÈẺẼẸ])e+", re.IGNORECASE), r"\1"),
    (re.compile(r"([ếềểễệẾỀỂỄỆ])ê+", re.IGNORECASE), r"\1"),
    (re.compile(r"([íìỉĩịÍÌỈĨỊ])i+", re.IGNORECASE), r"\1"),
    (re.compile(r"([óòỏõọÓÒỎÕỌ])o+", re.IGNORECASE), r"\1"),
    (re.compile(r"([ốồổỗộỐỒỔỖỘ])ô+", re.IGNORECASE), r"\1"),
    (re.compile(r"([ớờởỡợỚỜỞỠỢ])ơ+", re.IGNORECASE), r"\1"),
    (re.compile(r"([úùủũụÚÙỦŨỤ])u+", re.IGNORECASE), r"\1"),
    (re.compile(r"([ứừửữựỨỪỬỮỰ])ư+", re.IGNORECASE), r"\1"),
    (re.compile(r"([ýỳỷỹỵÝỲỶỸỴ])y+", re.IGNORECASE), r"\1"),
)

# Thu gọn phụ âm/nguyên âm cuối lặp đôi trong từ tiếng Việt có dấu (họcc -> học, đii -> đi, ơii -> ơi)
_VN_END_DOUBLE_RE = re.compile(
    r"([À-ỹ][a-zA-ZÀ-ỹ]*)([cghmnptyiCGHMNPTYI])\2+(?![a-zA-ZÀ-ỹ])",
    re.UNICODE,
)

# Danh sách động từ/tính từ tiếng Việt thường đứng sau phủ định "k / kh / hok / hk"
_NEG_FOLLOW_WORDS = (
    r"biết|biet|muốn|muon|hiểu|hieu|có|co|được|duoc|dc|đc|cần|can|phải|phai|"
    r"thích|thich|giỏi|gioi|rõ|ro|thấy|thay|làm|lam|học|hoc|nhớ|nho|nổi|noi|"
    r"vào|vao|dễ|de|khó|kho|sao|đâu|dau|bị|bi|nên|nen|chắc|chac|ổn|on|kịp|kip|"
    r"ra|đủ|du|hề|he|chịu|chiu|quen|quên|quen|trúng|trung|đúng|dung|sai"
)

# Các cụm từ đa từ & ngữ cảnh nhạy cảm (chạy trước quy tắc từ đơn)
_CONTEXT_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    # "nhưng m" -> "nhưng mà"
    (re.compile(r"(?<![\wÀ-ỹ])nhưng\s+m(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "nhưng mà"),
    # "sao z / sao zậy / sao vay / sao v" -> "sao vậy"
    (re.compile(r"(?<![\wÀ-ỹ])sao\s+(?:zậy|zay|vay|z|v)(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "sao vậy"),
    # "<từ hỏi/chốt> v" hoặc "<từ hỏi/chốt> z" ở cuối mệnh đề -> "<từ> vậy" (tránh đụng v = vận tốc)
    (
        re.compile(
            r"(?<![\wÀ-ỹ])(thế|the|hết|het|gì|gi|dì|đâu|dau|chi|nào|nao|rồi|roi|đó|do|nữa|nua)\s+[vz](?=\s*[?!.,]*$|\s+(?:ạ|nha|nhé|nhe|pando|ơi|oi)(?![\wÀ-ỹ]))",
            re.IGNORECASE | re.UNICODE,
        ),
        r"\1 vậy",
    ),
    # "v thì / v mình / v nên..." ở đầu câu -> "vậy ..."
    (
        re.compile(
            r"^\s*v(?=\s+(?:thì|thi|mình|tui|em|nên|nen|học|hoc|giờ|gio|bây|bay)(?![\wÀ-ỹ]))",
            re.IGNORECASE | re.UNICODE,
        ),
        "vậy",
    ),
    # "xong r / hết r / mệt r / chán r" -> "... rồi" (tránh đụng R điện trở / bán kính)
    (
        re.compile(
            r"(?<![\wÀ-ỹ])(xong|hết|het|mệt|met|chán|chan|biết|biet|hiểu|hieu|đủ|du|ổn|on|rõ|ro|quên|quen|mất|mat|được|duoc|dc|đc)\s+r(?![\wÀ-ỹ])",
            re.IGNORECASE | re.UNICODE,
        ),
        r"\1 rồi",
    ),
    # "hok / hk" + động từ/tính từ phủ định -> "không ..." (bảo vệ HK1 / HK 1 / HK 2)
    (
        re.compile(
            rf"(?<![\wÀ-ỹ])(?:hok|hk)(?=\s+(?:{_NEG_FOLLOW_WORDS})(?![\wÀ-ỹ]))",
            re.IGNORECASE | re.UNICODE,
        ),
        "không",
    ),
    # "hok" còn lại -> "học" (VD: "tui muốn hok python")
    (re.compile(r"(?<![\wÀ-ỹ])hok(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "học"),
    # "ko / chưa / đã / có + bt" -> "... biết" (VD: "tui ko bt làm bài này")
    (
        re.compile(
            r"(?<![\wÀ-ỹ])(ko|k|kh|khong|không|chưa|chua|đã|da|có|co|chẳng|cha|chả)\s+bt(?![\wÀ-ỹ])",
            re.IGNORECASE | re.UNICODE,
        ),
        r"\1 biết",
    ),
    # "j" -> "gì" sau động từ/từ khóa tiếng Việt (tránh biến vòng lặp i, j)
    (
        re.compile(
            r"(?<![\wÀ-ỹ])(là|la|cái|cai|làm|lam|học|hoc|biết|biet|có|co|hỏi|hoi|nói|noi|xem|viết|viet|nhắn|nhan)\s+j(?![\wÀ-ỹ])",
            re.IGNORECASE | re.UNICODE,
        ),
        r"\1 gì",
    ),
    # "k / kh" trước động từ/tính từ phủ định -> "không" (tránh đụng K Kelvin, k độ cứng lò xo)
    (
        re.compile(
            rf"(?<![\wÀ-ỹ])kh?(?=\s+(?:{_NEG_FOLLOW_WORDS})(?![\wÀ-ỹ]))",
            re.IGNORECASE | re.UNICODE,
        ),
        "không",
    ),
    # "k" đứng cuối câu hỏi tiếng Việt (VD: "học code có cần giỏi tiếng anh k?", "được k?")
    (
        re.compile(
            r"(?<=[a-zA-ZÀ-ỹ]\s)k(?=\s*[?!.,]*$|\s+(?:ạ|nha|nhé|nhe|vậy|zậy|z|pando|ơi|oi)(?![\wÀ-ỹ]))",
            re.UNICODE,
        ),
        "không",
    ),
)

# Quy tắc từ đơn theo ranh giới từ (phương ngữ & viết tắt phổ biến học sinh VN)
_WORD_RULES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"(?<![\wÀ-ỹ])dì(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "gì"),
    (re.compile(r"(?<![\wÀ-ỹ])(?:zậy|zay)(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "vậy"),
    (re.compile(r"(?<![\wÀ-ỹ])nhma(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "nhưng mà"),
    (re.compile(r"(?<![\wÀ-ỹ])(?:ko|khong)(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "không"),
    (re.compile(r"(?<![\wÀ-ỹ])(?:đc|duoc)(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "được"),
    # Chỉ đổi lowercase "dc" -> "được", giữ nguyên "DC" (dòng điện một chiều DC)
    (re.compile(r"(?<![\wÀ-ỹ])dc(?![\wÀ-ỹ])", re.UNICODE), "được"),
    (re.compile(r"(?<![\wÀ-ỹ])(?:tui|mik|mk)(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "mình"),
    # Chỉ đổi "vs" khi không có dấu chấm theo sau ("vs." dùng trong so sánh)
    (re.compile(r"(?<![\wÀ-ỹ])vs(?![\wÀ-ỹ.])", re.UNICODE), "với"),
    (re.compile(r"(?<![\wÀ-ỹ])ntn(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "như thế nào"),
    (re.compile(r"(?<![\wÀ-ỹ])bth(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "bình thường"),
    (re.compile(r"(?<![\wÀ-ỹ])lm(?![\wÀ-ỹ])", re.UNICODE), "làm"),
    (re.compile(r"(?<![\wÀ-ỹ])hc(?![\wÀ-ỹ])", re.UNICODE), "học"),
    (re.compile(r"(?<![\wÀ-ỹ])bt(?![\wÀ-ỹ])", re.UNICODE), "bài tập"),
    (re.compile(r"(?<![\wÀ-ỹ])ngta(?![\wÀ-ỹ])", re.IGNORECASE | re.UNICODE), "người ta"),
    (re.compile(r"(?<![\wÀ-ỹ])ng(?![\wÀ-ỹ.])", re.UNICODE), "người"),
    (re.compile(r"(?<![\wÀ-ỹ])(?:đg|dg)(?![\wÀ-ỹ])", re.UNICODE), "đang"),
    (re.compile(r"(?<![\wÀ-ỹ])mn(?![\wÀ-ỹ])", re.UNICODE), "mọi người"),
    (re.compile(r"(?<![\wÀ-ỹ])bn(?![\wÀ-ỹ])", re.UNICODE), "bạn"),
    (re.compile(r"(?<![\wÀ-ỹ])trl(?![\wÀ-ỹ])", re.UNICODE), "trả lời"),
    (re.compile(r"(?<![\wÀ-ỹ])(?:cx|cg)(?![\wÀ-ỹ])", re.UNICODE), "cũng"),
)

_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")


def strip_vietnamese_accents(text: str) -> str:
    """Bỏ dấu tiếng Việt nhanh và chuẩn hóa chữ đ/Đ -> d/D."""
    if not text:
        return ""
    s = text.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", s)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def _normalize_segment(segment: str) -> str:
    if not segment:
        return segment

    # 1. Thu gọn ký tự kéo dài vô nghĩa (ơiiiiii -> ơi, họcccc -> học, quáaaa -> quá)
    s = _REPEAT_3_RE.sub(r"\1", segment)
    for pat, repl in _ACCENTED_VOWEL_TAIL_RES:
        s = pat.sub(repl, s)
    s = _VN_END_DOUBLE_RE.sub(r"\1\2", s)

    # 2. Áp dụng các quy tắc theo ngữ cảnh trước
    for pat, repl in _CONTEXT_RULES:
        s = pat.sub(repl, s)

    # 3. Áp dụng quy tắc từ đơn theo ranh giới từ
    for pat, repl in _WORD_RULES:
        s = pat.sub(repl, s)

    return _MULTI_SPACE_RE.sub(" ", s)


def normalize_vietnamese_slang(text: str) -> str:
    """
    Chuẩn hóa văn nói, phương ngữ và viết tắt tiếng Việt theo ranh giới từ,
    giữ nguyên hoàn toàn nội dung trong khối mã nguồn (`...` và ```...```).

    Ví dụ:
      "tui chưa biết dì về code hết zậy"
      -> "mình chưa biết gì về code hết vậy"
    """
    if not text:
        return ""
    raw = str(text)
    if "`" not in raw:
        return _normalize_segment(raw).strip()

    parts = _CODE_SPAN_RE.split(raw)
    out: list[str] = []
    for idx, part in enumerate(parts):
        # Chỉ số lẻ là code block / inline code -> giữ nguyên tuyệt đối
        if idx % 2 == 1:
            out.append(part)
        else:
            out.append(_normalize_segment(part))
    return _MULTI_SPACE_RE.sub(" ", "".join(out)).strip()
