"""
Bộ lọc làm sạch dữ liệu đầu vào chống Stored XSS & CSV Formula Injection (Mốc G4.2).
"""

from __future__ import annotations

import re
from typing import Any, Optional

# 1. Cặp thẻ thực thi/nhúng nguy hiểm kèm nội dung bên trong
_DANGEROUS_BLOCK_RE = re.compile(
    r"<\s*(script|iframe|object|embed|style|svg|applet|meta|link|form|math)\b[^>]*>.*?<\s*/\s*\1\s*>",
    flags=re.IGNORECASE | re.DOTALL,
)

# 2. Thẻ HTML thực sự (theo chuẩn HTML5: ký tự ngay sau '<' hoặc '</' là chữ cái ASCII)
#    Không ảnh hưởng các biểu thức toán học STEM như "a > 0", "x < 5", "delta < 0"
_HTML_TAG_RE = re.compile(
    r"</?[a-zA-Z][a-zA-Z0-9:-]*(?:[\s/][^>]*)?>|<!(?:--.*?--|[a-zA-Z][^>]*)>",
    flags=re.DOTALL,
)

# 3. Thuộc tính sự kiện inline (onerror=, onload=, onclick=, onmouseover=...)
_EVENT_ATTR_RE = re.compile(
    r"\bon[a-zA-Z]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)",
    flags=re.IGNORECASE,
)

# 4. Giao thức thực thi mã độc javascript:, vbscript:, data:text/html
_DANGEROUS_URI_RE = re.compile(
    r"(?:javascript|vbscript)\s*:[^\s<>\"']*|data\s*:\s*text/html[^\s<>\"']*",
    flags=re.IGNORECASE,
)

_CSV_FORMULA_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def sanitize_text(value: Optional[str], fallback: str = "[sanitized]") -> Optional[str]:
    """Làm sạch chuỗi văn bản người dùng nhập vào, loại bỏ hoàn toàn vector Stored XSS."""
    if value is None:
        return None
    raw = value.strip()
    if not raw:
        return ""

    cleaned = _DANGEROUS_BLOCK_RE.sub("", raw)
    cleaned = _HTML_TAG_RE.sub("", cleaned)
    cleaned = _EVENT_ATTR_RE.sub("", cleaned)
    cleaned = _DANGEROUS_URI_RE.sub("", cleaned)
    cleaned = cleaned.strip()

    # Nếu chuỗi ban đầu có nội dung nhưng toàn bộ là mã độc XSS bị lọc sạch -> trả nhãn an toàn
    if not cleaned:
        return fallback
    return cleaned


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
