"""
Động cơ tính điểm chuẩn Cấu trúc Đề thi 2025 Bộ GD&ĐT và Thông tư 22/2021/TT-BGDĐT (STEM-EduAI V5.1).

Bao gồm:
1. Các hàm thuần (Pure Functions) dễ kiểm thử đơn vị ở mọi điểm biên:
   - compute_tf_group_ratio(correct_sub_count): thang điểm lũy tiến 0.0 / 0.1 / 0.25 / 0.5 / 1.0.
   - calculate_dtb_mhk(tx_scores, gk_scores, ck_scores): công thức ĐTBmhk hệ số TX ×1, GK ×2, CK ×3.
   - classify_tt22_rank(dtb): xếp loại 4 mức Tốt / Khá / Đạt / Chưa đạt.
2. Dịch vụ nghiệp vụ TT22GradingService:
   - Sổ điểm lớp học kỳ chuẩn Thông tư 22 (chống IDOR cho học sinh).
   - Nhập điểm thường xuyên / giữa kỳ / cuối kỳ cho sản phẩm thực hành STEM.
   - Xuất Sổ điểm Thông tư 22 dạng CSV UTF-8 BOM chống CSV Formula Injection.
   - Học bạ Điện tử Thông tư 22 cá nhân phân cấp chuẩn THCS (gom KHTN) / THPT (tách môn).
"""

from __future__ import annotations

import csv
import io
import json
from typing import Any, Dict, Iterable, List, Optional, Sequence

from fastapi import HTTPException

from app.core.sanitizer import sanitize_csv_cell, sanitize_optional, sanitize_text
from app.repositories.base_repo import BaseRepository

# Hệ số điểm lũy tiến chuẩn Cấu trúc Đề thi 2025 của Bộ GD&ĐT cho câu Đúng/Sai chùm 4 ý a, b, c, d
PROGRESSIVE_TF_GROUP_RATIOS: Dict[int, float] = {
    0: 0.0,
    1: 0.1,
    2: 0.25,
    3: 0.5,
    4: 1.0,
}

TT22_RANK_LABELS: Dict[str, str] = {
    "TOT": "Tốt",
    "KHA": "Khá",
    "DAT": "Đạt",
    "CHUA_DAT": "Chưa đạt",
    "CHUA_CO": "Chưa xếp loại",
}

_TRUE_TOKENS = {"TRUE", "T", "ĐÚNG", "DUNG", "Đ", "1", "YES"}
_FALSE_TOKENS = {"FALSE", "F", "SAI", "S", "0", "NO"}


def compute_tf_group_ratio(correct_sub_count: int) -> float:
    """Tính hệ số điểm lũy tiến chuẩn Bộ GD&ĐT 2025 theo số ý đúng k trong {0..4}."""
    try:
        k = int(correct_sub_count)
    except (TypeError, ValueError):
        k = 0
    k = max(0, min(4, k))
    return PROGRESSIVE_TF_GROUP_RATIOS[k]


def _coerce_bool_choice(raw: Any) -> Optional[bool]:
    """Chuẩn hóa lựa chọn Đúng/Sai của từng mệnh đề (None nếu bỏ trống hoặc không hợp lệ)."""
    if raw is None:
        return None
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, (int, float)):
        if raw == 1:
            return True
        if raw == 0:
            return False
        return None
    token = str(raw).strip().upper()
    if not token:
        return None
    if token in _TRUE_TOKENS:
        return True
    if token in _FALSE_TOKENS:
        return False
    return None


def parse_sub_items(raw_sub_items: Any) -> List[Dict[str, Any]]:
    """Phân tích JSON mảng 4 mệnh đề a, b, c, d của câu TRUE_FALSE_GROUP."""
    if not raw_sub_items:
        return []
    parsed = raw_sub_items
    if isinstance(raw_sub_items, str):
        try:
            parsed = json.loads(raw_sub_items)
        except Exception:
            return []
    if not isinstance(parsed, list):
        return []
    result: List[Dict[str, Any]] = []
    for item in parsed:
        if not isinstance(item, dict):
            continue
        key = str(item.get("key") or "").strip().lower()
        if key not in ("a", "b", "c", "d"):
            continue
        result.append(
            {
                "key": key,
                "text": str(item.get("text") or ""),
                "is_true": bool(item.get("is_true")),
                "explanation": str(item.get("explanation") or ""),
            }
        )
    order = {"a": 0, "b": 1, "c": 2, "d": 3}
    result.sort(key=lambda x: order.get(x["key"], 9))
    return result


def parse_tf_group_answer(raw_answer: Any) -> Dict[str, Optional[bool]]:
    """Đọc đáp án học sinh gửi lên cho câu TRUE_FALSE_GROUP thành dict {'a': True|False|None, ...}."""
    mapping: Dict[str, Any] = {}
    if isinstance(raw_answer, dict):
        mapping = raw_answer
    elif isinstance(raw_answer, str) and raw_answer.strip():
        try:
            parsed = json.loads(raw_answer)
            if isinstance(parsed, dict):
                mapping = parsed
        except Exception:
            mapping = {}

    normalized: Dict[str, Optional[bool]] = {}
    for k, v in mapping.items():
        key = str(k or "").strip().lower()
        if key in ("a", "b", "c", "d"):
            normalized[key] = _coerce_bool_choice(v)
    return normalized


def grade_tf_group(sub_items: Sequence[Dict[str, Any]], raw_answer: Any) -> Dict[str, Any]:
    """Chấm điểm lũy tiến câu hỏi Đúng/Sai chùm 4 ý a, b, c, d (bỏ trống ý nào tính sai ý đó)."""
    items = parse_sub_items(list(sub_items))
    ans_map = parse_tf_group_answer(raw_answer)

    correct_sub_count = 0
    sub_results: List[Dict[str, Any]] = []
    for item in items:
        key = item["key"]
        expected = bool(item["is_true"])
        chosen = ans_map.get(key)
        is_ok = chosen is not None and chosen == expected
        if is_ok:
            correct_sub_count += 1
        sub_results.append(
            {
                "key": key,
                "text": item["text"],
                "chosen": chosen,
                "chosen_label": "Đúng" if chosen is True else ("Sai" if chosen is False else "Bỏ trống"),
                "expected": expected,
                "expected_label": "Đúng" if expected else "Sai",
                "is_correct": is_ok,
                "explanation": item.get("explanation") or "",
            }
        )

    score_ratio = compute_tf_group_ratio(correct_sub_count)
    return {
        "correct_sub_count": correct_sub_count,
        "total_sub_items": len(items) or 4,
        "score_ratio": score_ratio,
        "is_full_correct": len(items) == 4 and correct_sub_count == 4,
        "sub_results": sub_results,
    }


def classify_tt22_rank(dtb: Optional[float]) -> Dict[str, str]:
    """Xếp loại kết quả học tập môn học chuẩn 4 mức Thông tư 22/2021/TT-BGDĐT."""
    if dtb is None:
        return {"rank_code": "CHUA_CO", "rank_label": TT22_RANK_LABELS["CHUA_CO"]}
    val = float(dtb)
    if val >= 8.0:
        return {"rank_code": "TOT", "rank_label": TT22_RANK_LABELS["TOT"]}
    if val >= 6.5:
        return {"rank_code": "KHA", "rank_label": TT22_RANK_LABELS["KHA"]}
    if val >= 5.0:
        return {"rank_code": "DAT", "rank_label": TT22_RANK_LABELS["DAT"]}
    return {"rank_code": "CHUA_DAT", "rank_label": TT22_RANK_LABELS["CHUA_DAT"]}


def _clean_score_list(scores: Iterable[Any]) -> List[float]:
    cleaned: List[float] = []
    for s in scores or []:
        if s is None:
            continue
        try:
            val = float(s)
        except (TypeError, ValueError):
            continue
        if 0.0 <= val <= 10.0:
            cleaned.append(round(val, 2))
    return cleaned


def build_tt22_comment(dtb: Optional[float], rank_code: str, is_provisional: bool) -> str:
    """Sinh nhận xét ngắn chuẩn mực sư phạm theo Thông tư 22."""
    if dtb is None or rank_code == "CHUA_CO":
        return "Chưa có cột điểm đánh giá trong học kỳ này."
    suffix = " (ĐTB tạm tính — chưa đủ cột GK/CK)" if is_provisional else ""
    if rank_code == "TOT":
        return f"Nắm chắc kiến thức cốt lõi, vận dụng tốt thí nghiệm STEM và bài tập phân tích.{suffix}"
    if rank_code == "KHA":
        return f"Hoàn thành tốt các yêu cầu cần đạt, cần rèn thêm câu vận dụng cao.{suffix}"
    if rank_code == "DAT":
        return f"Đạt yêu cầu cơ bản chương trình, nên củng cố thêm lý thuyết nền và thẻ SM-2.{suffix}"
    return f"Cần hỗ trợ ôn tập lại khái niệm nền tảng và làm lại câu sai trong Sổ tay.{suffix}"


def calculate_dtb_mhk(
    tx_scores: Sequence[float],
    gk_scores: Sequence[float],
    ck_scores: Sequence[float],
) -> Dict[str, Any]:
    """
    Tính điểm trung bình môn học kỳ ĐTBmhk theo đúng Thông tư 22/2021/TT-BGDĐT:
        ĐTBmhk = (sum(TX) + 2 * sum(GK) + 3 * sum(CK)) / (n_TX + 2 * n_GK + 3 * n_CK)
    Làm tròn 1 chữ số thập phân (round(val, 1)). Nếu thiếu cột GK hoặc CK gắn cờ is_provisional=True.
    """
    tx = _clean_score_list(tx_scores)
    gk = _clean_score_list(gk_scores)
    ck = _clean_score_list(ck_scores)

    total_weight = len(tx) + 2 * len(gk) + 3 * len(ck)
    if total_weight == 0:
        rank = classify_tt22_rank(None)
        return {
            "tx_scores": tx,
            "gk_scores": gk,
            "ck_scores": ck,
            "total_weight": 0,
            "dtb_mhk": None,
            "is_provisional": True,
            "provisional_note": "Chưa có cột điểm nào trong học kỳ",
            "rank_code": rank["rank_code"],
            "rank_label": rank["rank_label"],
            "comment": build_tt22_comment(None, rank["rank_code"], True),
        }

    weighted_sum = sum(tx) + 2.0 * sum(gk) + 3.0 * sum(ck)
    dtb = round(weighted_sum / total_weight, 1)
    is_provisional = (len(gk) == 0) or (len(ck) == 0)
    rank = classify_tt22_rank(dtb)

    missing_parts: List[str] = []
    if len(gk) == 0:
        missing_parts.append("GK")
    if len(ck) == 0:
        missing_parts.append("CK")
    provisional_note = (
        f"ĐTB tạm tính — chưa đủ cột {'/'.join(missing_parts)}" if is_provisional else "Đủ cột điểm học kỳ (TX, GK, CK)"
    )

    return {
        "tx_scores": tx,
        "gk_scores": gk,
        "ck_scores": ck,
        "total_weight": total_weight,
        "dtb_mhk": dtb,
        "is_provisional": is_provisional,
        "provisional_note": provisional_note,
        "rank_code": rank["rank_code"],
        "rank_label": rank["rank_label"],
        "comment": build_tt22_comment(dtb, rank["rank_code"], is_provisional),
    }


def _map_discipline_to_school_subject(discipline_code: Optional[str], is_thcs: bool) -> Dict[str, str]:
    """Ánh xạ 8 môn chuyên sâu về danh mục môn học chuẩn GDPT 2018 theo cấp THCS (gom KHTN) hoặc THPT."""
    code = (discipline_code or "PHYSICS").upper()
    if is_thcs:
        if code in ("PHYSICS", "CHEMISTRY", "BIOLOGY", "ASTRONOMY"):
            return {"subject_key": "KHTN", "subject_name": "Khoa học Tự nhiên (KHTN)", "accent_color": "#0284C7"}
        if code == "APPLIED_MATH":
            return {"subject_key": "TOAN", "subject_name": "Toán học", "accent_color": "#BE123C"}
        if code == "COMPUTER_SCIENCE":
            return {"subject_key": "TIN", "subject_name": "Tin học", "accent_color": "#0F766E"}
        return {"subject_key": "CONG_NGHE", "subject_name": "Công nghệ", "accent_color": "#EA580C"}

    mapping = {
        "APPLIED_MATH": ("TOAN", "Toán học", "#BE123C"),
        "PHYSICS": ("VAT_LY", "Vật lý", "#0284C7"),
        "ASTRONOMY": ("VAT_LY", "Vật lý", "#0284C7"),
        "CHEMISTRY": ("HOA_HOC", "Hóa học", "#059669"),
        "BIOLOGY": ("SINH_HOC", "Sinh học", "#16A34A"),
        "COMPUTER_SCIENCE": ("TIN_HOC", "Tin học", "#0F766E"),
        "ELECTRICAL_ENG": ("CONG_NGHE", "Công nghệ", "#D97706"),
        "MECHANICS_ROBOTICS": ("CONG_NGHE", "Công nghệ", "#EA580C"),
    }
    key, name, color = mapping.get(code, ("VAT_LY", "Vật lý", "#0284C7"))
    return {"subject_key": key, "subject_name": name, "accent_color": color}


def _default_school_subjects(is_thcs: bool) -> List[Dict[str, str]]:
    if is_thcs:
        return [
            {"subject_key": "KHTN", "subject_name": "Khoa học Tự nhiên (KHTN)", "accent_color": "#0284C7"},
            {"subject_key": "TOAN", "subject_name": "Toán học", "accent_color": "#BE123C"},
            {"subject_key": "TIN", "subject_name": "Tin học", "accent_color": "#0F766E"},
            {"subject_key": "CONG_NGHE", "subject_name": "Công nghệ", "accent_color": "#EA580C"},
        ]
    return [
        {"subject_key": "TOAN", "subject_name": "Toán học", "accent_color": "#BE123C"},
        {"subject_key": "VAT_LY", "subject_name": "Vật lý", "accent_color": "#0284C7"},
        {"subject_key": "HOA_HOC", "subject_name": "Hóa học", "accent_color": "#059669"},
        {"subject_key": "SINH_HOC", "subject_name": "Sinh học", "accent_color": "#16A34A"},
        {"subject_key": "TIN_HOC", "subject_name": "Tin học", "accent_color": "#0F766E"},
        {"subject_key": "CONG_NGHE", "subject_name": "Công nghệ", "accent_color": "#EA580C"},
    ]


class TT22GradingService:
    """Dịch vụ Sổ điểm Lớp học & Học bạ Điện tử Thông tư 22/2021/TT-BGDĐT."""

    @staticmethod
    def _assert_gradebook_access(class_id: int, current_user: dict, require_owner: bool = False) -> dict:
        from app.services.classroom_service import _assert_class_access

        return _assert_class_access(class_id, current_user, require_owner=require_owner)

    @staticmethod
    def get_classroom_gradebook(class_id: int, semester: int, current_user: dict) -> dict:
        sem = 2 if int(semester) == 2 else 1
        cls = TT22GradingService._assert_gradebook_access(class_id, current_user, require_owner=False)

        uid = int(current_user["user_id"])
        is_teacher_view = current_user["role"] == "ADMIN" or int(cls["teacher_id"]) == uid

        if is_teacher_view:
            members = BaseRepository.fetch_all(
                """
                SELECT u.user_id, u.username, u.full_name, u.grade_level
                FROM classroom_members cm
                JOIN users u ON u.user_id = cm.user_id
                WHERE cm.class_id = ?
                ORDER BY u.full_name ASC
                """,
                (class_id,),
            )
        else:
            # Chống IDOR tuyệt đối: học sinh chỉ xem được duy nhất dòng điểm của chính mình
            members = BaseRepository.fetch_all(
                """
                SELECT u.user_id, u.username, u.full_name, u.grade_level
                FROM classroom_members cm
                JOIN users u ON u.user_id = cm.user_id
                WHERE cm.class_id = ? AND u.user_id = ?
                """,
                (class_id, uid),
            )

        member_ids = [int(m["user_id"]) for m in members]
        manual_by_user: Dict[int, List[dict]] = {mid: [] for mid in member_ids}
        quiz_by_user: Dict[int, List[dict]] = {mid: [] for mid in member_ids}

        if member_ids:
            ph = ",".join("?" for _ in member_ids)
            manual_rows = BaseRepository.fetch_all(
                f"""
                SELECT grade_id, user_id, semester, assessment_type, score, title, note, created_at
                FROM classroom_manual_grades
                WHERE class_id = ? AND semester = ? AND user_id IN ({ph})
                ORDER BY grade_id ASC
                """,
                (class_id, sem, *member_ids),
            )
            for mr in manual_rows:
                manual_by_user.setdefault(int(mr["user_id"]), []).append(mr)

            # Tổng hợp các bài thi có loại cột điểm TX/GK/CK trong học kỳ gắn với lớp hoặc đúng môn lớp
            assigned_quiz_rows = BaseRepository.fetch_all(
                "SELECT DISTINCT quiz_id FROM class_assignments WHERE class_id = ? AND quiz_id IS NOT NULL",
                (class_id,),
            )
            assigned_quiz_ids = {int(r["quiz_id"]) for r in assigned_quiz_rows}
            cls_disc_id = cls.get("discipline_id")

            sub_rows = BaseRepository.fetch_all(
                f"""
                SELECT qs.submission_id, qs.user_id, qs.quiz_id, qs.score, qs.submitted_at,
                       q.title AS quiz_title, COALESCE(q.semester, 1) AS semester,
                       COALESCE(q.assessment_type, 'TX') AS assessment_type,
                       t.discipline_id
                FROM quiz_submissions qs
                JOIN quizzes q ON q.quiz_id = qs.quiz_id
                JOIN lessons l ON l.lesson_id = q.lesson_id
                JOIN topics t ON t.topic_id = l.topic_id
                WHERE qs.user_id IN ({ph})
                  AND COALESCE(q.semester, 1) = ?
                  AND COALESCE(q.assessment_type, 'TX') IN ('TX', 'GK', 'CK')
                ORDER BY qs.submission_id DESC
                """,
                (*member_ids, sem),
            )
            # Giữ điểm lần nộp gần nhất cho mỗi cặp (user_id, quiz_id) phù hợp với lớp
            seen_user_quiz: set[tuple[int, int]] = set()
            for sr in sub_rows:
                qid = int(sr["quiz_id"])
                u_id = int(sr["user_id"])
                matches_class = (
                    qid in assigned_quiz_ids
                    or cls_disc_id is None
                    or sr.get("discipline_id") == cls_disc_id
                )
                if not matches_class:
                    continue
                pair = (u_id, qid)
                if pair in seen_user_quiz:
                    continue
                seen_user_quiz.add(pair)
                quiz_by_user.setdefault(u_id, []).append(sr)

        students_rows: List[dict] = []
        rank_counts = {"TOT": 0, "KHA": 0, "DAT": 0, "CHUA_DAT": 0, "CHUA_CO": 0}
        dtb_values: List[float] = []

        for idx, m in enumerate(members, start=1):
            mid = int(m["user_id"])
            tx_vals: List[float] = []
            gk_vals: List[float] = []
            ck_vals: List[float] = []
            score_items: List[dict] = []

            for mr in manual_by_user.get(mid, []):
                atype = str(mr["assessment_type"]).upper()
                sc = round(float(mr["score"]), 2)
                if atype == "TX":
                    tx_vals.append(sc)
                elif atype == "GK":
                    gk_vals.append(sc)
                elif atype == "CK":
                    ck_vals.append(sc)
                score_items.append(
                    {
                        "source": "MANUAL",
                        "grade_id": mr["grade_id"],
                        "assessment_type": atype,
                        "score": sc,
                        "title": mr["title"],
                        "note": mr.get("note"),
                        "recorded_at": mr.get("created_at"),
                    }
                )

            for sr in quiz_by_user.get(mid, []):
                atype = str(sr["assessment_type"]).upper()
                sc = round(float(sr["score"]), 2)
                if atype == "TX":
                    tx_vals.append(sc)
                elif atype == "GK":
                    gk_vals.append(sc)
                elif atype == "CK":
                    ck_vals.append(sc)
                score_items.append(
                    {
                        "source": "QUIZ",
                        "submission_id": sr["submission_id"],
                        "quiz_id": sr["quiz_id"],
                        "assessment_type": atype,
                        "score": sc,
                        "title": sr["quiz_title"],
                        "note": None,
                        "recorded_at": sr.get("submitted_at"),
                    }
                )

            calc = calculate_dtb_mhk(tx_vals, gk_vals, ck_vals)
            rank_counts[calc["rank_code"]] = rank_counts.get(calc["rank_code"], 0) + 1
            if calc["dtb_mhk"] is not None:
                dtb_values.append(calc["dtb_mhk"])

            students_rows.append(
                {
                    "stt": idx,
                    "user_id": mid,
                    "username": m["username"],
                    "full_name": m["full_name"],
                    "grade_level": m["grade_level"],
                    "tx_scores": calc["tx_scores"],
                    "gk_scores": calc["gk_scores"],
                    "ck_scores": calc["ck_scores"],
                    "dtb_mhk": calc["dtb_mhk"],
                    "is_provisional": calc["is_provisional"],
                    "provisional_note": calc["provisional_note"],
                    "rank_code": calc["rank_code"],
                    "rank_label": calc["rank_label"],
                    "comment": calc["comment"],
                    "score_items": score_items,
                }
            )

        class_avg = round(sum(dtb_values) / len(dtb_values), 1) if dtb_values else None
        return {
            "classroom": {
                "class_id": cls["class_id"],
                "name": cls["name"],
                "join_code": cls["join_code"],
                "grade_level": cls["grade_level"],
                "academic_year": cls["academic_year"],
                "discipline_name": cls["discipline_name"],
                "teacher_name": cls["teacher_name"],
            },
            "semester": sem,
            "is_teacher_view": is_teacher_view,
            "summary": {
                "student_count": len(students_rows),
                "class_avg_dtb": class_avg,
                "rank_counts": rank_counts,
            },
            "rows": students_rows,
        }

    @staticmethod
    def add_manual_grade(class_id: int, payload: Any, actor: dict) -> dict:
        TT22GradingService._assert_gradebook_access(class_id, actor, require_owner=True)

        member = BaseRepository.fetch_one(
            """
            SELECT u.user_id, u.full_name
            FROM classroom_members cm
            JOIN users u ON u.user_id = cm.user_id
            WHERE cm.class_id = ? AND cm.user_id = ?
            """,
            (class_id, payload.user_id),
        )
        if not member:
            raise HTTPException(
                status_code=404,
                detail="Học sinh không thuộc danh sách thành viên của lớp học này.",
            )

        clean_title = sanitize_text(payload.title)
        clean_note = sanitize_optional(payload.note)
        score_val = round(float(payload.score), 2)

        res = BaseRepository.execute(
            """
            INSERT INTO classroom_manual_grades
                (class_id, user_id, semester, assessment_type, score, title, note, graded_by)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                class_id,
                payload.user_id,
                int(payload.semester),
                payload.assessment_type,
                score_val,
                clean_title,
                clean_note,
                actor["user_id"],
            ),
        )
        BaseRepository.log_audit(
            actor["user_id"],
            "ADD_MANUAL_GRADE",
            "classroom_manual_grades",
            res["lastrowid"],
            f"Nhập điểm {payload.assessment_type} ({score_val}/10) cho {member['full_name']} lớp #{class_id} HK{payload.semester}",
        )
        return BaseRepository.fetch_one(
            "SELECT * FROM classroom_manual_grades WHERE grade_id = ?", (res["lastrowid"],)
        )

    @staticmethod
    def build_gradebook_csv(class_id: int, semester: int, actor: dict) -> bytes:
        TT22GradingService._assert_gradebook_access(class_id, actor, require_owner=True)
        gb = TT22GradingService.get_classroom_gradebook(class_id, semester, actor)
        cls = gb["classroom"]

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "STT",
                "Lớp học",
                "Mã lớp",
                "Học kỳ",
                "Họ và tên",
                "Tài khoản",
                "ĐĐGtx (x1)",
                "ĐĐGgk (x2)",
                "ĐĐGck (x3)",
                "ĐTBmhk",
                "Tình trạng",
                "Xếp loại TT22",
                "Nhận xét",
            ]
        )
        for row in gb["rows"]:
            tx_str = "; ".join(f"{s:g}" for s in row["tx_scores"])
            gk_str = "; ".join(f"{s:g}" for s in row["gk_scores"])
            ck_str = "; ".join(f"{s:g}" for s in row["ck_scores"])
            writer.writerow(
                [
                    row["stt"],
                    sanitize_csv_cell(cls["name"]),
                    sanitize_csv_cell(cls["join_code"]),
                    f"Học kỳ {'I' if gb['semester'] == 1 else 'II'}",
                    sanitize_csv_cell(row["full_name"]),
                    sanitize_csv_cell(row["username"]),
                    sanitize_csv_cell(tx_str),
                    sanitize_csv_cell(gk_str),
                    sanitize_csv_cell(ck_str),
                    row["dtb_mhk"] if row["dtb_mhk"] is not None else "",
                    sanitize_csv_cell(row["provisional_note"]),
                    sanitize_csv_cell(row["rank_label"]),
                    sanitize_csv_cell(row["comment"]),
                ]
            )

        BaseRepository.log_audit(
            actor["user_id"],
            "EXPORT_GRADEBOOK_CSV",
            "classroom_manual_grades",
            class_id,
            f"Xuất Sổ điểm Thông tư 22 lớp #{class_id} HK{gb['semester']} ({len(gb['rows'])} học sinh)",
        )
        return ("\ufeff" + buf.getvalue()).encode("utf-8")

    @staticmethod
    def get_student_tt22_transcript(current_user: dict, semester: str = "all") -> dict:
        """Tổng hợp Học bạ Điện tử Thông tư 22 của học sinh đang đăng nhập theo HK I / HK II / Cả năm."""
        uid = int(current_user["user_id"])
        grade_level = current_user.get("grade_level")
        is_thcs = bool(grade_level and int(grade_level) <= 9)
        sem_mode = str(semester or "all").strip().lower()
        if sem_mode not in ("1", "2", "all"):
            sem_mode = "all"

        # Khởi tạo khung môn chuẩn theo cấp học THCS (KHTN, Toán, Tin, Công nghệ) hoặc THPT (6 môn tách)
        buckets: Dict[str, Dict[str, Any]] = {}
        for item in _default_school_subjects(is_thcs):
            buckets[item["subject_key"]] = {
                **item,
                "sem1": {"TX": [], "GK": [], "CK": []},
                "sem2": {"TX": [], "GK": [], "CK": []},
            }

        # 1. Điểm từ bài kiểm tra (giữ lần nộp mới nhất cho mỗi quiz có assessment_type TX/GK/CK)
        quiz_rows = BaseRepository.fetch_all(
            """
            SELECT qs.submission_id, qs.quiz_id, qs.score,
                   COALESCE(q.semester, 1) AS semester,
                   COALESCE(q.assessment_type, 'TX') AS assessment_type,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code
            FROM quiz_submissions qs
            JOIN quizzes q ON q.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE qs.user_id = ?
              AND COALESCE(q.assessment_type, 'TX') IN ('TX', 'GK', 'CK')
            ORDER BY qs.submission_id DESC
            """,
            (uid,),
        )
        seen_quizzes: set[int] = set()
        for qr in quiz_rows:
            qid = int(qr["quiz_id"])
            if qid in seen_quizzes:
                continue
            seen_quizzes.add(qid)
            subj = _map_discipline_to_school_subject(qr.get("discipline_code"), is_thcs)
            b = buckets.setdefault(
                subj["subject_key"],
                {**subj, "sem1": {"TX": [], "GK": [], "CK": []}, "sem2": {"TX": [], "GK": [], "CK": []}},
            )
            sem_key = "sem2" if int(qr["semester"]) == 2 else "sem1"
            atype = str(qr["assessment_type"]).upper()
            if atype in b[sem_key]:
                b[sem_key][atype].append(round(float(qr["score"]), 2))

        # 2. Điểm sản phẩm thực hành / chấm tay trong các lớp học sinh tham gia
        manual_rows = BaseRepository.fetch_all(
            """
            SELECT g.semester, g.assessment_type, g.score,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code
            FROM classroom_manual_grades g
            JOIN classrooms c ON c.class_id = g.class_id
            LEFT JOIN disciplines d ON d.discipline_id = c.discipline_id
            WHERE g.user_id = ?
            ORDER BY g.grade_id ASC
            """,
            (uid,),
        )
        for mr in manual_rows:
            subj = _map_discipline_to_school_subject(mr.get("discipline_code"), is_thcs)
            b = buckets.setdefault(
                subj["subject_key"],
                {**subj, "sem1": {"TX": [], "GK": [], "CK": []}, "sem2": {"TX": [], "GK": [], "CK": []}},
            )
            sem_key = "sem2" if int(mr["semester"]) == 2 else "sem1"
            atype = str(mr["assessment_type"]).upper()
            if atype in b[sem_key]:
                b[sem_key][atype].append(round(float(mr["score"]), 2))

        subjects_out: List[dict] = []
        valid_dtbs: List[float] = []

        for b in buckets.values():
            c1 = calculate_dtb_mhk(b["sem1"]["TX"], b["sem1"]["GK"], b["sem1"]["CK"])
            c2 = calculate_dtb_mhk(b["sem2"]["TX"], b["sem2"]["GK"], b["sem2"]["CK"])

            if sem_mode == "1":
                active = c1
            elif sem_mode == "2":
                active = c2
            else:
                # Cả năm theo Thông tư 22: ĐTBmcn = (ĐTBmhk1 + 2 * ĐTBmhk2) / 3
                if c1["dtb_mhk"] is not None and c2["dtb_mhk"] is not None:
                    cn_dtb = round((c1["dtb_mhk"] + 2.0 * c2["dtb_mhk"]) / 3.0, 1)
                    cn_prov = c1["is_provisional"] or c2["is_provisional"]
                    cn_rank = classify_tt22_rank(cn_dtb)
                    active = {
                        "tx_scores": c1["tx_scores"] + c2["tx_scores"],
                        "gk_scores": c1["gk_scores"] + c2["gk_scores"],
                        "ck_scores": c1["ck_scores"] + c2["ck_scores"],
                        "dtb_mhk": cn_dtb,
                        "is_provisional": cn_prov,
                        "provisional_note": "ĐTB cả năm (HK I ×1 + HK II ×2) / 3",
                        "rank_code": cn_rank["rank_code"],
                        "rank_label": cn_rank["rank_label"],
                        "comment": build_tt22_comment(cn_dtb, cn_rank["rank_code"], cn_prov),
                    }
                elif c1["dtb_mhk"] is not None:
                    active = {**c1, "is_provisional": True, "provisional_note": "ĐTB cả năm tạm tính (mới có HK I)"}
                elif c2["dtb_mhk"] is not None:
                    active = {**c2, "is_provisional": True, "provisional_note": "ĐTB cả năm tạm tính (mới có HK II)"}
                else:
                    active = c1

            if active["dtb_mhk"] is not None:
                valid_dtbs.append(active["dtb_mhk"])

            subjects_out.append(
                {
                    "subject_key": b["subject_key"],
                    "subject_name": b["subject_name"],
                    "accent_color": b["accent_color"],
                    "tx_scores": active["tx_scores"],
                    "gk_scores": active["gk_scores"],
                    "ck_scores": active["ck_scores"],
                    "dtb_hk1": c1["dtb_mhk"],
                    "dtb_hk2": c2["dtb_mhk"],
                    "dtb_mhk": active["dtb_mhk"],
                    "is_provisional": active["is_provisional"],
                    "provisional_note": active["provisional_note"],
                    "rank_code": active["rank_code"],
                    "rank_label": active["rank_label"],
                    "comment": active["comment"],
                }
            )

        overall_dtb = round(sum(valid_dtbs) / len(valid_dtbs), 1) if valid_dtbs else None
        overall_rank = classify_tt22_rank(overall_dtb)
        any_provisional = any(s["is_provisional"] for s in subjects_out if s["dtb_mhk"] is not None)

        return {
            "student": {
                "user_id": uid,
                "username": current_user["username"],
                "full_name": current_user["full_name"],
                "grade_level": grade_level,
                "education_level": "THCS" if is_thcs else "THPT",
            },
            "semester": sem_mode,
            "semester_label": "Học kỳ I" if sem_mode == "1" else ("Học kỳ II" if sem_mode == "2" else "Cả năm học"),
            "overall_dtb": overall_dtb,
            "overall_rank_code": overall_rank["rank_code"],
            "overall_rank_label": overall_rank["rank_label"],
            "is_provisional": any_provisional or overall_dtb is None,
            "summary_comment": build_tt22_comment(overall_dtb, overall_rank["rank_code"], any_provisional),
            "subjects": subjects_out,
        }
