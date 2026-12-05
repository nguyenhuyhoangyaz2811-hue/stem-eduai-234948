"""
Service Phân hệ Học Lập trình Từ Số 0 Đến Thành Thạo (Coding Academy V6.0).

Bảo mật tuyệt đối:
- 100% SQL Parameterized Query (`?`).
- 0 eval(), 0 exec(), 0 subprocess — chấm bài hoàn toàn bằng chuẩn hóa chuỗi & quy tắc regex khai báo.
- Sanitize HTML/CSS (gỡ <script>, sự kiện on* và javascript: URI) trước khi đối chiếu tiêu chí.
- Không lộ expected_answers / solution_code trong GET /api/coding/lessons/{slug}.
"""

from __future__ import annotations

import json
import re
from typing import Any, Optional

from fastapi import HTTPException

from app.core.sanitizer import sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.coding import CodingExerciseCheckRequest
from app.services.gamification_service import GamificationService

VALID_LEVEL_CODES = frozenset({"PRIMARY", "MIDDLE", "HIGH", "UNIVERSITY"})

LEVEL_META = {
    "PRIMARY": {"code": "PRIMARY", "label": "Tiểu học", "stage": "Chặng 1 • Nhập môn"},
    "MIDDLE": {"code": "MIDDLE", "label": "THCS", "stage": "Chặng 2 • Nền tảng"},
    "HIGH": {"code": "HIGH", "label": "THPT", "stage": "Chặng 3 • Thuật toán & Bố cục"},
    "UNIVERSITY": {"code": "UNIVERSITY", "label": "Đại học", "stage": "Chặng 4 • Kiến trúc & Chuyên sâu"},
}

# Gỡ các vector thực thi JS nguy hiểm trong HTML/CSS bài làm học sinh nhưng vẫn giữ nguyên thẻ HTML/CSS hợp lệ
_SCRIPT_BLOCK_RE = re.compile(r"<\s*script\b[^>]*>[\s\S]*?<\s*/\s*script\s*>", re.IGNORECASE)
_UNSAFE_TAG_RE = re.compile(r"<\s*/?\s*(script|iframe|object|embed|form)\b[^>]*>", re.IGNORECASE)
_EVENT_HANDLER_RE = re.compile(r"\bon[a-z]+\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)", re.IGNORECASE)
_JS_URI_RE = re.compile(r"(?:javascript|vbscript)\s*:", re.IGNORECASE)


def _safe_json_loads(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def _sanitize_html_css_code(text: str) -> str:
    """Làm sạch mã HTML/CSS khỏi vector XSS (script/event/javascript:) mà không phá hỏng thẻ học tập."""
    cleaned = _SCRIPT_BLOCK_RE.sub("", text or "")
    cleaned = _UNSAFE_TAG_RE.sub("", cleaned)
    cleaned = _EVENT_HANDLER_RE.sub("", cleaned)
    cleaned = _JS_URI_RE.sub("", cleaned)
    return cleaned.strip()


def _normalize_answer(raw: str, mode: str) -> str:
    """Chuẩn hóa đáp án người học để chấp nhận các biến thể khoảng trắng/dấu nháy hợp lệ."""
    text = (raw or "").replace("\r\n", "\n").strip()
    if mode == "trim_lower":
        return text.lower()
    if mode == "code_compact":
        # Chuẩn hóa chuỗi nháy đơn về nháy kép cho Python và rút gọn khoảng trắng quanh toán tử
        compact = re.sub(r"\s+", " ", text)
        compact = re.sub(r"\s*([(),;:\[\]{}=+\-*/<>!&|])\s*", r"\1", compact)
        return compact.replace("'", '"')
    # Mặc định "trim": giữ từng dòng gọn sạch, loại khoảng trắng thừa cuối mỗi dòng
    return "\n".join(line.strip() for line in text.split("\n")).strip()


def _load_solved_ids(user_id: int, lesson_id: int) -> tuple[bool, list[int]]:
    row = BaseRepository.fetch_one(
        "SELECT is_completed, solved_exercises_json FROM coding_progress WHERE user_id = ? AND lesson_id = ?",
        (user_id, lesson_id),
    )
    if not row:
        return False, []
    raw_list = _safe_json_loads(row.get("solved_exercises_json"), [])
    solved = sorted({int(x) for x in raw_list if str(x).isdigit()})
    return bool(row.get("is_completed")), solved


class CodingService:
    @staticmethod
    def list_tracks(current_user: dict) -> list[dict]:
        uid = current_user["user_id"]
        rows = BaseRepository.fetch_all(
            """
            SELECT t.track_id, t.slug, t.name, t.category, t.tagline, t.accent_color, t.sort_order,
                   COUNT(DISTINCT l.lesson_id) AS total_lessons,
                   COUNT(DISTINCT CASE WHEN cp.is_completed = 1 THEN l.lesson_id END) AS completed_lessons,
                   COUNT(DISTINCT e.exercise_id) AS total_exercises
            FROM coding_tracks t
            LEFT JOIN coding_lessons l ON l.track_id = t.track_id
            LEFT JOIN coding_exercises e ON e.lesson_id = l.lesson_id
            LEFT JOIN coding_progress cp ON cp.lesson_id = l.lesson_id AND cp.user_id = ?
            GROUP BY t.track_id
            ORDER BY t.sort_order ASC
            """,
            (uid,),
        )
        result = []
        for r in rows:
            total = int(r["total_lessons"] or 0)
            done = int(r["completed_lessons"] or 0)
            result.append(
                {
                    "track_id": r["track_id"],
                    "slug": r["slug"],
                    "name": r["name"],
                    "category": r["category"],
                    "tagline": r["tagline"],
                    "accent_color": r["accent_color"],
                    "sort_order": r["sort_order"],
                    "total_lessons": total,
                    "completed_lessons": done,
                    "total_exercises": int(r["total_exercises"] or 0),
                    "progress_pct": int(round((done / total) * 100)) if total > 0 else 0,
                }
            )
        return result

    @staticmethod
    def list_lessons(
        current_user: dict,
        track_slug: Optional[str] = None,
        level_code: Optional[str] = None,
        q: Optional[str] = None,
    ) -> list[dict]:
        uid = current_user["user_id"]
        clauses = ["1 = 1"]
        params: list[Any] = [uid]

        clean_track = (track_slug or "").strip().lower()
        if clean_track:
            clauses.append("t.slug = ?")
            params.append(clean_track)

        clean_level = (level_code or "").strip().upper()
        if clean_level:
            if clean_level not in VALID_LEVEL_CODES:
                raise HTTPException(
                    status_code=422,
                    detail="level_code không hợp lệ. Chỉ chấp nhận: PRIMARY, MIDDLE, HIGH, UNIVERSITY.",
                )
            clauses.append("l.level_code = ?")
            params.append(clean_level)

        clean_q = (q or "").strip()
        if clean_q:
            like = f"%{clean_q.lower()}%"
            clauses.append("(PY_LOWER(l.title) LIKE ? OR PY_LOWER(l.summary) LIKE ? OR PY_LOWER(t.name) LIKE ?)")
            params.extend([like, like, like])

        rows = BaseRepository.fetch_all(
            f"""
            SELECT l.lesson_id, l.slug, l.level_code, l.order_index, l.title, l.duration_min,
                   l.summary, l.diagram_type,
                   t.track_id, t.slug AS track_slug, t.name AS track_name,
                   t.category AS track_category, t.accent_color AS track_color, t.sort_order,
                   COALESCE(cp.is_completed, 0) AS is_completed,
                   COALESCE(cp.solved_exercises_json, '[]') AS solved_exercises_json,
                   (SELECT COUNT(*) FROM coding_exercises e WHERE e.lesson_id = l.lesson_id) AS exercise_count
            FROM coding_lessons l
            JOIN coding_tracks t ON t.track_id = l.track_id
            LEFT JOIN coding_progress cp ON cp.lesson_id = l.lesson_id AND cp.user_id = ?
            WHERE {' AND '.join(clauses)}
            ORDER BY t.sort_order ASC, l.order_index ASC
            """,
            tuple(params),
        )

        # Gắn trạng thái lộ trình cho từng nhánh: COMPLETED -> IN_PROGRESS -> NEXT -> UPCOMING
        next_assigned_by_track: set[str] = set()
        lessons = []
        for r in rows:
            solved_list = _safe_json_loads(r["solved_exercises_json"], [])
            solved_count = len({int(x) for x in solved_list if str(x).isdigit()})
            is_done = bool(r["is_completed"])
            tslug = r["track_slug"]

            if is_done:
                roadmap_status = "COMPLETED"
            elif solved_count > 0:
                roadmap_status = "IN_PROGRESS"
                next_assigned_by_track.add(tslug)
            elif tslug not in next_assigned_by_track:
                roadmap_status = "NEXT"
                next_assigned_by_track.add(tslug)
            else:
                roadmap_status = "UPCOMING"

            lv_info = LEVEL_META.get(r["level_code"], LEVEL_META["PRIMARY"])
            lessons.append(
                {
                    "lesson_id": r["lesson_id"],
                    "slug": r["slug"],
                    "track_id": r["track_id"],
                    "track_slug": tslug,
                    "track_name": r["track_name"],
                    "track_category": r["track_category"],
                    "track_color": r["track_color"],
                    "level_code": r["level_code"],
                    "level_label": lv_info["label"],
                    "stage_label": lv_info["stage"],
                    "order_index": r["order_index"],
                    "title": r["title"],
                    "duration_min": r["duration_min"],
                    "summary": r["summary"],
                    "diagram_type": r["diagram_type"],
                    "is_completed": is_done,
                    "solved_count": solved_count,
                    "exercise_count": int(r["exercise_count"] or 0),
                    "roadmap_status": roadmap_status,
                }
            )
        return lessons

    @staticmethod
    def get_lesson_detail(slug: str, current_user: dict) -> dict:
        uid = current_user["user_id"]
        row = BaseRepository.fetch_one(
            """
            SELECT l.*, t.slug AS track_slug, t.name AS track_name,
                   t.category AS track_category, t.accent_color AS track_color
            FROM coding_lessons l
            JOIN coding_tracks t ON t.track_id = l.track_id
            WHERE l.slug = ?
            """,
            (slug.strip(),),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học lập trình này.")

        is_completed, solved_ids = _load_solved_ids(uid, row["lesson_id"])
        solved_set = set(solved_ids)

        ex_rows = BaseRepository.fetch_all(
            """
            SELECT exercise_id, order_index, exercise_type, prompt_md, starter_code,
                   validation_rules_json, hint_text
            FROM coding_exercises
            WHERE lesson_id = ?
            ORDER BY order_index ASC
            """,
            (row["lesson_id"],),
        )

        # Tuyệt đối KHÔNG trả expected_answers / solution_code trước khi học sinh nộp chấm
        exercises = []
        for ex in ex_rows:
            rules = _safe_json_loads(ex.get("validation_rules_json"), {})
            check_labels = [
                c.get("label", "") for c in (rules.get("checks") or []) if isinstance(c, dict) and c.get("label")
            ]
            exercises.append(
                {
                    "exercise_id": ex["exercise_id"],
                    "order_index": ex["order_index"],
                    "exercise_type": ex["exercise_type"],
                    "prompt_md": ex["prompt_md"],
                    "starter_code": ex["starter_code"],
                    "hint_text": ex["hint_text"],
                    "check_labels": check_labels,
                    "is_solved": ex["exercise_id"] in solved_set,
                }
            )

        # Lấy bài trước & bài kế tiếp trong cùng nhánh để điều hướng liền mạch
        siblings = BaseRepository.fetch_all(
            """
            SELECT slug, title, order_index, level_code
            FROM coding_lessons
            WHERE track_id = ?
            ORDER BY order_index ASC
            """,
            (row["track_id"],),
        )
        prev_lesson = None
        next_lesson = None
        for idx, sib in enumerate(siblings):
            if sib["slug"] == row["slug"]:
                if idx > 0:
                    prev_lesson = siblings[idx - 1]
                if idx + 1 < len(siblings):
                    next_lesson = siblings[idx + 1]
                break

        lv_info = LEVEL_META.get(row["level_code"], LEVEL_META["PRIMARY"])
        return {
            "lesson_id": row["lesson_id"],
            "slug": row["slug"],
            "track_slug": row["track_slug"],
            "track_name": row["track_name"],
            "track_category": row["track_category"],
            "track_color": row["track_color"],
            "level_code": row["level_code"],
            "level_label": lv_info["label"],
            "stage_label": lv_info["stage"],
            "order_index": row["order_index"],
            "title": row["title"],
            "duration_min": row["duration_min"],
            "summary": row["summary"],
            "diagram_type": row["diagram_type"],
            "theory_md": row["theory_md"],
            "example_code": row["example_code"],
            "trace_steps": _safe_json_loads(row.get("trace_steps_json"), []),
            "why_written": row["why_written"],
            "why_output": row["why_output"],
            "common_pitfall": row["common_pitfall"],
            "starter_html": row.get("starter_html") or "",
            "starter_css": row.get("starter_css") or "",
            "is_completed": is_completed,
            "solved_exercise_ids": solved_ids,
            "exercises": exercises,
            "prev_lesson": prev_lesson,
            "next_lesson": next_lesson,
        }

    @staticmethod
    def check_exercise(
        exercise_id: int,
        payload: CodingExerciseCheckRequest,
        current_user: dict,
        ip_address: str = "127.0.0.1",
    ) -> dict:
        uid = current_user["user_id"]
        ex = BaseRepository.fetch_one(
            """
            SELECT e.*, l.slug AS lesson_slug, l.title AS lesson_title, t.slug AS track_slug
            FROM coding_exercises e
            JOIN coding_lessons l ON l.lesson_id = e.lesson_id
            JOIN coding_tracks t ON t.track_id = l.track_id
            WHERE e.exercise_id = ?
            """,
            (exercise_id,),
        )
        if not ex:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài tập lập trình.")

        ex_type = ex["exercise_type"]
        rules = _safe_json_loads(ex.get("validation_rules_json"), {})
        expected_list = _safe_json_loads(ex.get("expected_answers_json"), [])
        matched_checks: list[dict] = []

        if ex_type == "HTML_CSS_LIVE":
            raw_html = payload.html_code or ""
            raw_css = payload.css_code or ""
            # Khử mọi thẻ <script>/event handler nhưng giữ nguyên thẻ cấu trúc và CSS hợp lệ
            safe_html = _sanitize_html_css_code(raw_html)
            safe_css = _sanitize_html_css_code(raw_css)
            had_script = bool(_SCRIPT_BLOCK_RE.search(raw_html) or _JS_URI_RE.search(raw_html) or _EVENT_HANDLER_RE.search(raw_html))

            checks = rules.get("checks") or []
            if not checks:
                is_correct = bool(safe_html or safe_css)
            else:
                all_passed = True
                for chk in checks:
                    target = (chk.get("target") or "html").lower()
                    haystack = safe_css if target == "css" else (safe_html + "\n" + safe_css if target == "both" else safe_html)
                    pattern = chk.get("regex") or ""
                    passed = bool(re.search(pattern, haystack, re.IGNORECASE)) if pattern else False
                    matched_checks.append({"label": chk.get("label", "Tiêu chí"), "passed": passed})
                    if not passed:
                        all_passed = False
                is_correct = all_passed and not had_script

            if had_script:
                BaseRepository.log_audit(
                    uid,
                    "CODING_XSS_BLOCKED",
                    "coding_exercises",
                    exercise_id,
                    f"Chặn mã script trong bài HTML/CSS #{exercise_id}",
                    ip_address,
                )
                feedback = "Hệ thống đã chặn mã <script> hoặc sự kiện JavaScript không hợp lệ trong bài thực hành HTML & CSS. Chỉ sử dụng thẻ HTML và thuộc tính CSS thuần."
            elif is_correct:
                feedback = "Chính xác! Giao diện HTML & CSS của bạn đã đạt đủ toàn bộ tiêu chí thiết kế."
            else:
                failed_cnt = sum(1 for c in matched_checks if not c["passed"])
                feedback = f"Chưa đạt hết tiêu chí (còn {failed_cnt} mục chưa khớp). Xem danh sách kiểm tra bên dưới và thử chỉnh lại."
        else:
            raw_ans = payload.answer or ""
            # Sanitize văn bản đầu vào chống lưu/phản chiếu XSS, đồng thời cho phép toán tử <, > hợp lệ trong code
            if _SCRIPT_BLOCK_RE.search(raw_ans) or _JS_URI_RE.search(raw_ans):
                sanitized_ans = sanitize_text(raw_ans) or ""
            else:
                sanitized_ans = raw_ans

            norm_mode = rules.get("normalize") or ("code_compact" if ex_type in ("FILL_CODE", "FIX_BUG") else "trim")
            user_norm = _normalize_answer(sanitized_ans, norm_mode)
            expected_norms = [_normalize_answer(str(ans), norm_mode) for ans in expected_list]

            is_correct = bool(user_norm) and (user_norm in expected_norms)
            matched_checks.append(
                {
                    "label": "Khớp đáp án chuẩn" if ex_type == "PREDICT_OUTPUT" else "Đúng cú pháp và logic yêu cầu",
                    "passed": is_correct,
                }
            )
            if is_correct:
                feedback = "Chính xác! Bạn đã nắm đúng bản chất hoạt động của đoạn mã."
            elif not user_norm:
                feedback = "Bạn chưa nhập câu trả lời. Hãy thử điền đáp án hoặc mở gợi ý từng bước."
            else:
                feedback = "Chưa chính xác. Hãy xem phần giải thích bản chất bên dưới để biết tại sao."

        xp_earned = 0
        is_completed, solved_ids = _load_solved_ids(uid, ex["lesson_id"])
        if is_correct:
            if exercise_id not in solved_ids:
                solved_ids = sorted(set(solved_ids + [exercise_id]))
            BaseRepository.execute(
                """
                INSERT INTO coding_progress (user_id, lesson_id, is_completed, solved_exercises_json, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, lesson_id)
                DO UPDATE SET solved_exercises_json = excluded.solved_exercises_json,
                              updated_at = CURRENT_TIMESTAMP
                """,
                (uid, ex["lesson_id"], 1 if is_completed else 0, json.dumps(solved_ids)),
            )
            xp_earned = GamificationService.award_xp(
                user_id=uid,
                event_type="CODING_EXERCISE",
                xp_amount=15,
                description=f"Giải đúng bài tập lập trình ({ex['lesson_title']})",
                reference_key=f"coding_ex_{exercise_id}",
            )

        return {
            "exercise_id": exercise_id,
            "is_correct": is_correct,
            "feedback": feedback,
            "matched_checks": matched_checks,
            "solution_code": ex["solution_code"],
            "why_solution": ex["why_solution"],
            "why_result": ex["why_result"],
            "xp_earned": xp_earned,
            "solved_exercise_ids": solved_ids,
        }

    @staticmethod
    def complete_lesson(slug: str, current_user: dict) -> dict:
        uid = current_user["user_id"]
        row = BaseRepository.fetch_one(
            "SELECT lesson_id, slug, title FROM coding_lessons WHERE slug = ?",
            (slug.strip(),),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học lập trình.")

        _, solved_ids = _load_solved_ids(uid, row["lesson_id"])
        BaseRepository.execute(
            """
            INSERT INTO coding_progress (user_id, lesson_id, is_completed, solved_exercises_json, updated_at)
            VALUES (?, ?, 1, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, lesson_id)
            DO UPDATE SET is_completed = 1, updated_at = CURRENT_TIMESTAMP
            """,
            (uid, row["lesson_id"], json.dumps(solved_ids)),
        )
        xp_earned = GamificationService.award_xp(
            user_id=uid,
            event_type="CODING_LESSON",
            xp_amount=25,
            description=f"Hoàn thành bài học lập trình: {row['title']}",
            reference_key=f"coding_lesson_{row['lesson_id']}",
        )
        return {
            "lesson_id": row["lesson_id"],
            "slug": row["slug"],
            "is_completed": True,
            "xp_earned": xp_earned,
        }
