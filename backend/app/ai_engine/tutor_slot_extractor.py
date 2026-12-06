"""
Bộ Trích xuất Thực thể & Tham số Tiếng Việt (Slot Extractor — STEM-EduAI V8.2).

Hỗ trợ tiếng Việt có dấu, không dấu và teencode/văn nói học sinh phổ thông:
- Môn học (8 môn STEM + 5 nhánh Coding + Tiếng Anh/IELTS/VSTEP/TOEIC)
- Khối lớp (6–12)
- Thời lượng kế hoạch (1–30 ngày) & Pomodoro (5–180 phút)
- Mức độ nhận thức Bloom (REMEMBER / UNDERSTAND / APPLY / ANALYZE)
- Cặp khái niệm so sánh (compare_terms: term_a, term_b)
- Đại từ / ngữ cảnh nối tiếp đa lượt (is_followup_pronoun)
"""

from __future__ import annotations

import re
from typing import Any, Optional

from app.ai_engine.tutor_intent_trainer import strip_vi_accents
from app.ai_engine.vn_text_normalizer import normalize_vietnamese_slang

SUBJECT_PATTERNS: list[tuple[str, Optional[str], str, list[str]]] = [
    # (subject_code, stem_discipline_code, label_vi, plain_keywords)
    ("PHYSICS", "PHYSICS", "Vật lý", ["vat ly", "mon ly", "quang hoc", "co hoc", "dien hoc", "con lac", "nem xien", "dinh luat om", "thau kinh", "newton"]),
    ("CHEMISTRY", "CHEMISTRY", "Hóa học", ["hoa hoc", "mon hoa", "axit", "bazo", "chuan do", "phan ung hoa", "thang ph", "can bang hoa", "este", "oxi hoa"]),
    ("BIOLOGY", "BIOLOGY", "Sinh học", ["sinh hoc", "mon sinh", "di truyen", "mendel", "punnett", "quang hop", "nguyen phan", "giam phan", "te bao", "adn"]),
    ("ASTRONOMY", "ASTRONOMY", "Thiên văn & KHTĐ", ["thien van", "kepler", "quy dao", "hanh tinh", "mat troi", "trai dat", "kinh thien van", "he mat troi"]),
    ("COMPUTER_SCIENCE", "COMPUTER_SCIENCE", "Tin học & Thuật toán", ["tin hoc", "thuat toan", "tim kiem nhi phan", "do thi bfs", "dfs", "stack", "queue", "do phuc tap"]),
    ("ELECTRICAL_ENG", "ELECTRICAL_ENG", "Kỹ thuật Điện – Điện tử", ["dien tu", "cong logic", "dai so boole", "cau phan ap", "mach dien", "transistor", "diot", "kirchhoff"]),
    ("MECHANICS_ROBOTICS", "MECHANICS_ROBOTICS", "Cơ khí & Robotics", ["robotics", "robot", "co khi", "dong hoc nguoc", "dong hoc thuan", "bo dieu khien pid", "momen"]),
    ("APPLIED_MATH", "APPLIED_MATH", "Toán học Ứng dụng", ["toan hoc", "mon toan", "parabol", "ham bac hai", "luong giac", "vecto", "tich phan", "dao ham", "xac suat", "nhi thuc"]),
    ("CODING_CPP", None, "Lập trình C++", ["c++", "cpp", "cplusplus"]),
    ("CODING_PYTHON", None, "Lập trình Python", ["python"]),
    ("CODING_JAVA", None, "Lập trình Java", ["java"]),
    ("CODING_HTML_CSS", None, "HTML & CSS", ["html", "css", "box model", "giao dien web"]),
    ("CODING_C", None, "Ngôn ngữ C", ["ngon ngu c", "trong c", "lap trinh c", "con tro c"]),
    ("ENGLISH", None, "Tiếng Anh", ["tieng anh", "english", "ielts", "toeic", "vstep", "cambridge", "speaking", "writing", "ngu phap", "phat am", "tu vung", "passive voice", "dieu kien loai"]),
]

BLOOM_PATTERNS: list[tuple[str, str, list[str]]] = [
    ("ANALYZE", "Vận dụng cao", ["van dung cao", "nang cao", "muc kho", "cau kho", "hard", "phan tich"]),
    ("APPLY", "Vận dụng", ["van dung", "tinh toan", "bai tap ap dung", "apply"]),
    ("UNDERSTAND", "Thông hiểu", ["thong hieu", "muc hieu", "trung binh", "medium", "understand"]),
    ("REMEMBER", "Nhận biết", ["nhan biet", "muc biet", "co ban", "muc de", "cau de", "easy", "remember"]),
]

FOLLOWUP_CUES = [
    "cai do",
    "dieu do",
    "phan tren",
    "o tren",
    "vua roi",
    "vua noi",
    "them vi du",
    "cho vi du",
    "vi du thuc te",
    "vi du doi song",
    "de hieu hon",
    "don gian hon",
    "ngan gon lai",
    "tom tat lai",
    "noi ky hon",
    "giai thich ky hon",
    "giai thich lai",
    "chi tiet hon",
    "so sanh no",
    "cau hoi ve cai do",
    "ap dung no",
    "cong thuc nay",
    "kien thuc nay",
    "chu de nay",
    "bai nay",
]


def _extract_compare_terms(raw_text: str) -> Optional[dict[str, str]]:
    """Tách cặp 2 khái niệm (term_a, term_b) từ câu hỏi so sánh / phân biệt."""
    cleaned = re.sub(r"[?!.]+$", "", (raw_text or "").strip())
    patterns = [
        r"(?:so\s*s[aá]nh|ph[aâ]n\s*bi[eệ]t|kh[aá]c\s*nhau\s*gi[uữ]a|s[uự]\s*kh[aá]c\s*nhau\s*gi[uữ]a)\s+(.+?)\s+(?:v[aà]|v[oớ]i|vs\.?|hay)\s+(.+)$",
        r"(.+?)\s+(?:kh[aá]c\s*g[iì]|kh[aá]c\s*nhau\s*(?:th[eế]\s*n[aà]o|ra\s*sao)?\s*(?:v[oớ]i|so\s*v[oớ]i))\s+(.+)$",
        r"(.+?)\s+\bvs\.?\b\s+(.+)$",
    ]
    for pat in patterns:
        m = re.search(pat, cleaned, flags=re.IGNORECASE)
        if m:
            a = re.sub(r"^(?:gi[uữ]a|hai|2|c[aá]c|nh[uữ]ng|th[iì]|m[aạ]ch)\s+", "", m.group(1).strip(), flags=re.IGNORECASE)
            b = re.sub(r"\s+(?:nh[uư]\s*th[eế]\s*n[aà]o|ra\s*sao|l[aà]\s*g[iì]|[oở]\s*[đd][aâ]u|[đd]i|nh[eé]|v[aậ]y|gi[uú]p\s*m[iì]nh).*$", "", m.group(2).strip(), flags=re.IGNORECASE)
            a = a.strip(" ,;:-")
            b = b.strip(" ,;:-")
            if 1 <= len(a) <= 70 and 1 <= len(b) <= 70 and a.lower() != b.lower():
                return {"term_a": a, "term_b": b}
    return None


def extract_slots(message: str) -> dict[str, Any]:
    """Trích xuất đầy đủ thực thể từ câu tiếng Việt (có dấu, không dấu, phương ngữ & văn nói V8.4)."""
    raw = (message or "").strip()
    norm = normalize_vietnamese_slang(raw)
    low = norm.lower()
    plain = strip_vi_accents(low)
    plain_padded = f" {re.sub(r'[^a-z0-9+]+', ' ', plain)} "

    # 1. Môn học
    subject_code: Optional[str] = None
    discipline_code: Optional[str] = None
    subject_label_vi: Optional[str] = None

    for s_code, d_code, s_label, kws in SUBJECT_PATTERNS:
        for kw in kws:
            if kw in ("c++", "cpp"):
                if "c++" in low or " cpp " in plain_padded:
                    subject_code, discipline_code, subject_label_vi = s_code, d_code, s_label
                    break
            elif f" {kw} " in plain_padded or kw in plain:
                subject_code, discipline_code, subject_label_vi = s_code, d_code, s_label
                break
        if subject_code:
            break

    # Xử lý ngắn gọn "lý" / "hóa" / "sinh" / "toán" / "điện" / "tin" khi có ngữ cảnh môn học
    if not subject_code:
        if re.search(r"\b(?:mon|cau|de|bai|hoc|on|day(?:\s+\w+){0,2}|thi\s+thu|test(?:\s+nhanh)?)\s+ly\b", plain):
            subject_code, discipline_code, subject_label_vi = "PHYSICS", "PHYSICS", "Vật lý"
        elif re.search(r"\b(?:mon|cau|de|bai|hoc|on|day(?:\s+\w+){0,2}|thi\s+thu|test(?:\s+nhanh)?)\s+hoa\b", plain):
            subject_code, discipline_code, subject_label_vi = "CHEMISTRY", "CHEMISTRY", "Hóa học"
        elif re.search(r"\b(?:mon|cau|de|bai|hoc|on|day(?:\s+\w+){0,2}|thi\s+thu|test(?:\s+nhanh)?)\s+sinh\b", plain):
            subject_code, discipline_code, subject_label_vi = "BIOLOGY", "BIOLOGY", "Sinh học"
        elif re.search(r"\b(?:mon|cau|de|bai|hoc|on|day(?:\s+\w+){0,2}|thi\s+thu|test(?:\s+nhanh)?)\s+toan\b", plain):
            subject_code, discipline_code, subject_label_vi = "APPLIED_MATH", "APPLIED_MATH", "Toán học Ứng dụng"
        elif re.search(r"\b(?:mon|cau|de|bai|hoc|on|day(?:\s+\w+){0,2})\s+dien\b", plain):
            subject_code, discipline_code, subject_label_vi = "ELECTRICAL_ENG", "ELECTRICAL_ENG", "Kỹ thuật Điện – Điện tử"
        elif re.search(r"\b(?:mon|cau|de|bai|hoc|on|day(?:\s+\w+){0,2})\s+tin\b", plain):
            subject_code, discipline_code, subject_label_vi = "COMPUTER_SCIENCE", "COMPUTER_SCIENCE", "Tin học & Thuật toán"

    # 2. Khối lớp (6..12)
    grade_level: Optional[int] = None
    m_grade = re.search(r"\b(?:lop|khoi|grade)\s*(1[0-2]|[6-9])\b", plain)
    if m_grade:
        grade_level = int(m_grade.group(1))

    # 3. Thời lượng kế hoạch (ngày)
    duration_days: Optional[int] = None
    m_days = re.search(r"\b(\d{1,2})\s*ngay\b", plain)
    if m_days:
        val = int(m_days.group(1))
        if 1 <= val <= 30:
            duration_days = val
    elif any(k in plain for k in ("1 tuan", "mot tuan", "tuan nay", "tuan toi")):
        duration_days = 7
    elif any(k in plain for k in ("hom nay", "buoi toi nay")):
        duration_days = 1

    # 4. Thời lượng Pomodoro (phút)
    focus_minutes: Optional[int] = None
    m_min = re.search(r"\b(\d{1,3})\s*(?:phut|p)\b", plain)
    if m_min:
        val = int(m_min.group(1))
        if 5 <= val <= 180:
            focus_minutes = val
    elif "50/10" in low:
        focus_minutes = 50
    elif "25/5" in low:
        focus_minutes = 25
    elif "15/3" in low:
        focus_minutes = 15

    # 5. Mức tư duy Bloom
    bloom_level: Optional[str] = None
    bloom_label_vi: Optional[str] = None
    for b_code, b_label, kws in BLOOM_PATTERNS:
        if any(kw in plain for kw in kws):
            bloom_level, bloom_label_vi = b_code, b_label
            break

    # 6. Cặp khái niệm so sánh (ưu tiên raw để giữ nguyên "vs", dự phòng norm để bắt "khác dì" -> "khác gì")
    compare_terms = _extract_compare_terms(raw) or _extract_compare_terms(norm)

    # 7. Đại từ / tín hiệu nối tiếp đa lượt
    is_followup_pronoun = any(cue in plain for cue in FOLLOWUP_CUES) or bool(
        re.search(r"\b(?:no|cai do|phan do)\b", plain) and len(plain.split()) <= 12
    )

    # 8. Mã lớp học (V8.3: NCT-10A1, STEM-11B2, hoặc "lớp 10A1")
    class_code: Optional[str] = None
    _IGNORED_PREFIXES = {"SM", "PRE", "CEFR", "TT", "CV", "GDPT", "V8", "V7", "V6", "V5"}
    for m_code in re.finditer(r"\b([A-Za-z]{2,6}-[A-Za-z0-9]{2,8})\b", raw):
        cand = m_code.group(1).upper()
        prefix, suffix = cand.split("-", 1)
        if prefix not in _IGNORED_PREFIXES and any(ch.isdigit() for ch in suffix):
            class_code = cand
            break
    if not class_code:
        m_short_cls = re.search(r"\blop\s+((?:1[0-2]|[6-9])[a-z]\d{0,2})\b", plain)
        if m_short_cls:
            class_code = m_short_cls.group(1).upper()

    # 9. Loại bản nháp Sư phạm Giáo viên (V8.3: LESSON_5E | EXAM_2025_MATRIX | INTERVENTION)
    draft_type: Optional[str] = None
    if any(
        k in plain
        for k in (
            "ma tran",
            "de thi",
            "de kiem tra",
            "de giua ky",
            "de cuoi ky",
            "de 2025",
            "3 phan",
            "dung sai 4 y",
            "cau hoi van dung",
            "cau hoi mau",
            "ngan hang cau",
        )
    ):
        draft_type = "EXAM_2025_MATRIX"
    elif any(
        k in plain
        for k in (
            "giao an",
            "5e",
            "bai giang",
            "ke hoach bai day",
            "cong van 3089",
            "cv 3089",
            "khung bai hoc",
            "tiet day",
        )
    ):
        draft_type = "LESSON_5E"
    elif any(
        k in plain
        for k in (
            "kem cap",
            "phu dao",
            "ho tro hoc sinh",
            "hoc sinh yeu",
            "chua dat",
            "canh bao do",
            "nguy co cao",
            "can thiep",
        )
    ):
        draft_type = "INTERVENTION"

    # Tóm tắt thực thể dạng chip ngắn gọn cho Reasoning Trace
    summary_chips: list[str] = []
    if class_code:
        summary_chips.append(f"Lớp: {class_code}")
    if draft_type:
        draft_vi = {
            "LESSON_5E": "Giáo án 5E",
            "EXAM_2025_MATRIX": "Ma trận Đề 2025",
            "INTERVENTION": "Kèm cặp 1-1",
        }.get(draft_type, draft_type)
        summary_chips.append(f"Bản nháp: {draft_vi}")
    if subject_label_vi:
        summary_chips.append(f"Môn: {subject_label_vi}")
    if grade_level is not None:
        summary_chips.append(f"Lớp {grade_level}")
    if duration_days is not None:
        summary_chips.append(f"{duration_days} ngày")
    if focus_minutes is not None:
        summary_chips.append(f"{focus_minutes} phút")
    if bloom_label_vi:
        summary_chips.append(f"Bậc: {bloom_label_vi}")
    if compare_terms:
        summary_chips.append(f"So sánh: {compare_terms['term_a']} ↔ {compare_terms['term_b']}")
    if is_followup_pronoun:
        summary_chips.append("Ngữ cảnh nối tiếp")

    return {
        "subject_code": subject_code,
        "discipline_code": discipline_code,
        "subject_label_vi": subject_label_vi,
        "grade_level": grade_level,
        "duration_days": duration_days,
        "focus_minutes": focus_minutes,
        "bloom_level": bloom_level,
        "bloom_label_vi": bloom_label_vi,
        "compare_terms": compare_terms,
        "is_followup_pronoun": is_followup_pronoun,
        "class_code": class_code,
        "draft_type": draft_type,
        "summary_chips": summary_chips,
    }


def match_student_in_roster(
    message: str,
    roster_students: list[dict[str, Any]],
) -> Optional[dict[str, Any]]:
    """
    So khớp tên học sinh (có dấu / không dấu / họ tên đầy đủ / 2 từ cuối / username)
    trực tiếp trên danh sách học sinh thuộc lớp giáo viên đang quản lý (V8.3).
    """
    if not message or not roster_students:
        return None
    raw_low = message.strip().lower()
    plain = strip_vi_accents(raw_low)
    plain_padded = f" {re.sub(r'[^a-z0-9_]+', ' ', plain)} "

    # 1. Khớp chính xác username (ưu tiên tuyệt đối: hs_yeu, hs_trungbinh, ...)
    for stu in roster_students:
        uname = str(stu.get("username") or "").strip().lower()
        if uname and f" {uname} " in plain_padded:
            return stu

    # 2. Khớp trọn họ tên đầy đủ (không dấu)
    for stu in roster_students:
        fname_plain = strip_vi_accents(str(stu.get("full_name") or "").strip().lower())
        fname_norm = re.sub(r"\s+", " ", fname_plain).strip()
        if fname_norm and f" {fname_norm} " in plain_padded:
            return stu

    # 3. Khớp 2 từ cuối của họ tên (ví dụ "Quốc Bảo", "Gia Huy", "Bảo Trâm", "Minh Khôi")
    for stu in roster_students:
        parts = [p for p in strip_vi_accents(str(stu.get("full_name") or "").lower()).split() if p]
        if len(parts) >= 2:
            tail2 = f"{parts[-2]} {parts[-1]}"
            if f" {tail2} " in plain_padded:
                return stu

    # 4. Khớp tên gọi 1 từ khi đi kèm từ định danh ("em Bảo", "bạn Huy", "học sinh Trâm", "cho Bảo")
    candidates: list[dict[str, Any]] = []
    for stu in roster_students:
        parts = [p for p in strip_vi_accents(str(stu.get("full_name") or "").lower()).split() if p]
        if not parts:
            continue
        given = parts[-1]
        if len(given) < 2:
            continue
        if re.search(rf"\b(?:em|ban|hoc\s+sinh|hs|cho|cua)\s+{re.escape(given)}\b", plain):
            candidates.append(stu)
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        candidates.sort(key=lambda s: float(s.get("predicted_final_score", 10.0)))
        return candidates[0]
    return None
