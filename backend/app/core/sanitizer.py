"""
Bộ lọc làm sạch dữ liệu đầu vào chống Stored XSS & CSV Formula Injection (G4.2, nâng cấp v2.0).

Điểm tinh tế: nội dung STEM chứa nhiều ký tự < > trong công thức ($a<b$, x < 5, \\frac{a}{b}).
Vì vậy bộ lọc chỉ gỡ thẻ HTML thật (tên thẻ nằm trong danh sách và đứng ngay sau '<'),
còn bên trong đoạn công thức $...$ / $$...$$ chỉ gỡ các thẻ có khả năng thực thi.
"""

from __future__ import annotations

import re
from typing import Any, Optional

_DANGEROUS_TAGS = (
    "script|iframe|object|embed|style|svg|applet|meta|link|form|math|img|video|audio|"
    "source|base|frame|frameset|input|button|textarea|select|details|marquee|body|html|a"
)
_HTML_TAGS = (
    _DANGEROUS_TAGS
    + "|abbr|address|area|article|aside|b|bdi|bdo|blockquote|br|canvas|caption|center|cite|code|col|"
    "colgroup|data|datalist|dd|del|dfn|dialog|div|dl|dt|em|fieldset|figcaption|figure|font|footer|h1|h2|"
    "h3|h4|h5|h6|head|header|hr|i|ins|kbd|label|legend|li|main|map|mark|menu|meter|nav|noscript|ol|"
    "optgroup|option|output|p|param|picture|pre|progress|q|rp|rt|ruby|s|samp|section|small|span|strike|"
    "strong|sub|summary|sup|table|tbody|td|template|tfoot|th|thead|time|title|tr|track|tt|u|ul|var|wbr"
)

# 1. Cặp thẻ thực thi/nhúng nguy hiểm kèm toàn bộ nội dung bên trong
_DANGEROUS_BLOCK_RE = re.compile(
    r"<\s*(script|iframe|object|embed|style|svg|applet|form|math|noscript|template)\b[^>]*>.*?<\s*/\s*\1\s*>",
    flags=re.IGNORECASE | re.DOTALL,
)

# 2. Thẻ HTML: tên thẻ phải được theo sau bởi khoảng trắng, '/', hoặc '>' (vd "<b>" là thẻ, "<b$" thì không)
_HTML_TAG_RE = re.compile(
    rf"</?\s*(?:{_HTML_TAGS})(?=[\s/>])[^>]*>|<!--.*?-->|<!\s*doctype[^>]*>",
    flags=re.IGNORECASE | re.DOTALL,
)
_DANGEROUS_TAG_RE = re.compile(
    rf"</?\s*(?:{_DANGEROUS_TAGS})(?=[\s/>])[^>]*>",
    flags=re.IGNORECASE | re.DOTALL,
)

# 3. Thuộc tính sự kiện inline (onerror=, onload=, onclick=...)
_EVENT_ATTR_RE = re.compile(
    r"\bon[a-zA-Z]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)",
    flags=re.IGNORECASE,
)

# 4. Giao thức thực thi mã javascript:, vbscript:, data:text/html
_DANGEROUS_URI_RE = re.compile(
    r"(?:javascript|vbscript)\s*:[^\s<>\"']*|data\s*:\s*text/html[^\s<>\"']*",
    flags=re.IGNORECASE,
)

# Đoạn công thức LaTeX: $$...$$ (nhiều dòng) hoặc $...$ (một dòng)
_MATH_SEGMENT_RE = re.compile(r"(\$\$.+?\$\$|\$[^$\n]+?\$)", flags=re.DOTALL)

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def _clean_plain(segment: str) -> str:
    cleaned = _DANGEROUS_BLOCK_RE.sub("", segment)
    cleaned = _HTML_TAG_RE.sub("", cleaned)
    cleaned = _EVENT_ATTR_RE.sub("", cleaned)
    return _DANGEROUS_URI_RE.sub("", cleaned)


def _clean_math(segment: str) -> str:
    cleaned = _DANGEROUS_BLOCK_RE.sub("", segment)
    cleaned = _DANGEROUS_TAG_RE.sub("", cleaned)
    cleaned = _EVENT_ATTR_RE.sub("", cleaned)
    return _DANGEROUS_URI_RE.sub("", cleaned)


def sanitize_text(value: Optional[str], fallback: str = "[sanitized]") -> Optional[str]:
    """Làm sạch chuỗi người dùng nhập, loại bỏ vector Stored XSS nhưng giữ nguyên công thức LaTeX."""
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return ""

    # Gỡ các khối nguy hiểm trước khi tách công thức để "<script>$x$</script>" không lọt qua nhánh math
    raw = _DANGEROUS_BLOCK_RE.sub("", raw)
    parts = _MATH_SEGMENT_RE.split(raw)
    cleaned_parts = [
        _clean_math(part) if index % 2 == 1 else _clean_plain(part)
        for index, part in enumerate(parts)
    ]
    cleaned = "".join(cleaned_parts).strip()

    # Chuỗi ban đầu có nội dung nhưng toàn bộ là mã độc -> trả nhãn an toàn thay vì chuỗi rỗng
    if not cleaned:
        return fallback
    return cleaned


def sanitize_optional(value: Optional[str]) -> Optional[str]:
    """Làm sạch trường tùy chọn: chuỗi rỗng sau khi cắt khoảng trắng được lưu là NULL."""
    if value is None or not value.strip():
        return None
    return sanitize_text(value)


def sanitize_csv_cell(value: Any) -> Any:
    """Chống CSV Formula Injection (DDE / Macro Injection) khi mở bằng Microsoft Excel."""
    if value is None:
        return ""
    if isinstance(value, (int, float, bool)):
        return value
    text = str(value)
    if not text:
        return ""
    stripped_leading = text.lstrip(" ")
    if text.startswith(_CSV_FORMULA_PREFIXES) or stripped_leading.startswith(("=", "+", "-", "@")):
        return f"'{text}"
    return text
