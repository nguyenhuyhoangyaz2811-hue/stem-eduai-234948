import json
import sqlite3
from typing import Dict, Optional
from fastapi import HTTPException
from app.core.sanitizer import sanitize_optional, sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.curriculum import (
    LessonCreate, LessonUpdate, SubjectCreate, SubjectUpdate, TopicCreate, TopicUpdate
)

KHTN_DISCIPLINE_CODES = ("PHYSICS", "CHEMISTRY", "BIOLOGY", "ASTRONOMY")
KHTN_STRAND_MAP = {
    "PHYSICS": "Năng lượng & Biến đổi",
    "ASTRONOMY": "Năng lượng & Biến đổi",
    "CHEMISTRY": "Chất & Biến đổi",
    "BIOLOGY": "Vật sống",
}


def _sanitize_concept_check(concept_check: Optional[dict]) -> Optional[str]:
    if not concept_check or not isinstance(concept_check, dict):
        return None
    q = sanitize_optional(str(concept_check.get("question") or ""))
    opts = [sanitize_text(str(o)) for o in (concept_check.get("options") or []) if str(o).strip()]
    if not q or len(opts) < 2:
        return None
    idx = int(concept_check.get("correct_index") or 0)
    idx = max(0, min(len(opts) - 1, idx))
    exp = sanitize_optional(str(concept_check.get("explanation") or "")) or ""
    return json.dumps(
        {"question": q, "options": opts, "correct_index": idx, "explanation": exp},
        ensure_ascii=False,
    )


def _sanitize_textbook_map(raw_map: Optional[Dict[str, str]]) -> Optional[str]:
    if not raw_map or not isinstance(raw_map, dict):
        return None
    cleaned: Dict[str, str] = {}
    for key in ("KNTT", "CTST", "CD"):
        val = raw_map.get(key)
        if val is not None and str(val).strip():
            cleaned[key] = sanitize_text(str(val))
    return json.dumps(cleaned, ensure_ascii=False) if cleaned else None


def _parse_textbook_map(raw_json: Optional[str], curriculum_track: str) -> Dict[str, str]:
    default_label = (
        "Tài liệu Chủ đề STEM (CV 3089)"
        if curriculum_track == "STEM_CLUB"
        else ""
    )
    if not raw_json:
        return {"KNTT": default_label, "CTST": default_label, "CD": default_label}
    try:
        parsed = json.loads(raw_json) if isinstance(raw_json, str) else raw_json
        if not isinstance(parsed, dict):
            return {"KNTT": default_label, "CTST": default_label, "CD": default_label}
        return {
            "KNTT": str(parsed.get("KNTT") or default_label),
            "CTST": str(parsed.get("CTST") or default_label),
            "CD": str(parsed.get("CD") or default_label),
        }
    except Exception:
        return {"KNTT": default_label, "CTST": default_label, "CD": default_label}


def enrich_lesson_gdpt_metadata(row: dict, textbook: Optional[str] = None) -> dict:
    """Bổ sung thông tin chuẩn hóa Chương trình GDPT 2018 (cấp học, phân mạch KHTN, ánh xạ 3 bộ SGK)."""
    out = dict(row)
    grade = int(out.get("grade_level") or 10)
    track = (out.get("curriculum_track") or "CORE").upper()
    disc_code = (out.get("discipline_code") or "PHYSICS").upper()
    is_thcs = grade <= 9
    tb_map = _parse_textbook_map(out.get("textbook_map_json"), track)
    tb_key = (textbook or "KNTT").strip().upper()
    if tb_key not in ("KNTT", "CTST", "CD"):
        tb_key = "KNTT"

    out["semester"] = int(out.get("semester") or 1)
    out["curriculum_track"] = track
    out["periods_count"] = int(out.get("periods_count") or 2)
    out["education_level"] = "THCS" if is_thcs else "THPT"
    out["is_khtn"] = bool(is_thcs and disc_code in KHTN_DISCIPLINE_CODES)
    out["khtn_strand"] = KHTN_STRAND_MAP.get(disc_code) if out["is_khtn"] else None
    out["textbook_map"] = tb_map
    out["selected_textbook_ref"] = tb_map.get(tb_key) or (
        "Tài liệu Chủ đề STEM (CV 3089)" if track == "STEM_CLUB" else ""
    )
    return out


class CurriculumService:
    # --- PHÂN MÔN STEM (stem_subjects) ---
    @staticmethod
    def list_subjects() -> list[dict]:
        return BaseRepository.fetch_all(
            """
            SELECT s.*,
                   (SELECT COUNT(*) FROM topics t WHERE t.subject_id = s.subject_id) AS topic_count,
                   (SELECT COUNT(*) FROM lessons l JOIN topics t ON l.topic_id = t.topic_id
                    WHERE t.subject_id = s.subject_id) AS lesson_count,
                   (SELECT COUNT(*) FROM quizzes q
                    JOIN lessons l ON l.lesson_id = q.lesson_id
                    JOIN topics t ON t.topic_id = l.topic_id
                    WHERE t.subject_id = s.subject_id AND q.is_active = 1) AS quiz_count
            FROM stem_subjects s
            ORDER BY s.subject_id ASC
            """
        )

    @staticmethod
    def create_subject(payload: SubjectCreate, actor: dict) -> dict:
        clean_name = sanitize_text(payload.name)
        clean_desc = sanitize_text(payload.description)
        try:
            res = BaseRepository.execute(
                "INSERT INTO stem_subjects (code, name, description, accent_color) VALUES (?, ?, ?, ?)",
                (payload.code, clean_name, clean_desc, payload.accent_color),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Mã hoặc tên phân môn STEM đã tồn tại.")
        BaseRepository.log_audit(actor["user_id"], "CREATE_SUBJECT", "stem_subjects", res["lastrowid"], f"Tạo phân môn {payload.code}")
        return BaseRepository.fetch_one("SELECT * FROM stem_subjects WHERE subject_id = ?", (res["lastrowid"],))

    @staticmethod
    def update_subject(subject_id: int, payload: SubjectUpdate, actor: dict) -> dict:
        exists = BaseRepository.fetch_one("SELECT subject_id FROM stem_subjects WHERE subject_id = ?", (subject_id,))
        if not exists:
            raise HTTPException(status_code=404, detail="Không tìm thấy phân môn STEM.")
        clean_name = sanitize_text(payload.name)
        clean_desc = sanitize_text(payload.description)
        try:
            BaseRepository.execute(
                "UPDATE stem_subjects SET name = ?, description = ?, accent_color = ? WHERE subject_id = ?",
                (clean_name, clean_desc, payload.accent_color, subject_id),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Tên phân môn bị trùng lặp.")
        BaseRepository.log_audit(actor["user_id"], "UPDATE_SUBJECT", "stem_subjects", subject_id, f"Cập nhật phân môn #{subject_id}")
        return BaseRepository.fetch_one("SELECT * FROM stem_subjects WHERE subject_id = ?", (subject_id,))

    # --- CHỦ ĐỀ HỌC TẬP (topics) ---
    @staticmethod
    def list_topics(subject_id: Optional[int] = None, grade_level: Optional[int] = None) -> list[dict]:
        sql = """
            SELECT t.*, s.code AS subject_code, s.name AS subject_name, s.accent_color,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.name, s.name) AS discipline_name,
                   COALESCE(d.accent_color, s.accent_color) AS discipline_color
            FROM topics t
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE 1=1
        """
        params: list = []
        if subject_id:
            sql += " AND t.subject_id = ?"
            params.append(subject_id)
        if grade_level:
            sql += " AND t.grade_level = ?"
            params.append(grade_level)
        sql += " ORDER BY t.subject_id ASC, t.display_order ASC"
        return BaseRepository.fetch_all(sql, tuple(params))

    @staticmethod
    def create_topic(subject_id: int, payload: TopicCreate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT subject_id FROM stem_subjects WHERE subject_id = ?", (subject_id,)):
            raise HTTPException(status_code=404, detail="Phân môn STEM không tồn tại.")
        clean_title = sanitize_text(payload.title)
        clean_goal = sanitize_text(payload.learning_goal)
        disc_id = payload.discipline_id
        if disc_id is None:
            fallback_disc = BaseRepository.fetch_one(
                "SELECT discipline_id FROM disciplines WHERE subject_id = ? ORDER BY discipline_id ASC LIMIT 1",
                (subject_id,),
            )
            disc_id = fallback_disc["discipline_id"] if fallback_disc else None
        try:
            res = BaseRepository.execute(
                """
                INSERT INTO topics (subject_id, title, grade_level, difficulty, learning_goal, display_order, discipline_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (subject_id, clean_title, payload.grade_level, payload.difficulty, clean_goal, payload.display_order, disc_id),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Chủ đề này đã tồn tại trong phân môn.")
        BaseRepository.log_audit(actor["user_id"], "CREATE_TOPIC", "topics", res["lastrowid"], f"Tạo chủ đề: {clean_title}")
        return BaseRepository.fetch_one("SELECT * FROM topics WHERE topic_id = ?", (res["lastrowid"],))

    @staticmethod
    def update_topic(topic_id: int, payload: TopicUpdate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT topic_id FROM topics WHERE topic_id = ?", (topic_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy chủ đề.")
        clean_title = sanitize_text(payload.title)
        clean_goal = sanitize_text(payload.learning_goal)
        try:
            BaseRepository.execute(
                """
                UPDATE topics
                SET title = ?, grade_level = ?, difficulty = ?, learning_goal = ?, display_order = ?,
                    discipline_id = COALESCE(?, discipline_id)
                WHERE topic_id = ?
                """,
                (clean_title, payload.grade_level, payload.difficulty, clean_goal, payload.display_order, payload.discipline_id, topic_id),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Tên chủ đề bị trùng trong cùng phân môn.")
        BaseRepository.log_audit(actor["user_id"], "UPDATE_TOPIC", "topics", topic_id, f"Cập nhật chủ đề #{topic_id}")
        return BaseRepository.fetch_one("SELECT * FROM topics WHERE topic_id = ?", (topic_id,))

    @staticmethod
    def delete_topic(topic_id: int, actor: dict) -> dict:
        try:
            res = BaseRepository.execute("DELETE FROM topics WHERE topic_id = ?", (topic_id,))
        except sqlite3.IntegrityError:
            raise HTTPException(status_code=409, detail="Không thể xóa chủ đề đang có bài học hoặc gợi ý AI tham chiếu (ON DELETE RESTRICT).")
        if res["rowcount"] == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy chủ đề cần xóa.")
        BaseRepository.log_audit(actor["user_id"], "DELETE_TOPIC", "topics", topic_id, f"Xóa chủ đề #{topic_id}")
        return {"deleted": True, "topic_id": topic_id}

    # --- BÀI HỌC STEM (lessons) ---
    @staticmethod
    def list_lessons(
        subject_id: Optional[int] = None,
        discipline_code: Optional[str] = None,
        topic_id: Optional[int] = None,
        status_filter: Optional[str] = None,
        q: Optional[str] = None,
        grade_level: Optional[int] = None,
        education_level: Optional[str] = None,
        semester: Optional[int] = None,
        curriculum_track: Optional[str] = None,
        textbook: Optional[str] = None,
        difficulty: Optional[str] = None,
        user_id: Optional[int] = None,
    ) -> list[dict]:
        completed_expr = (
            "COALESCE((SELECT lp.is_completed FROM lesson_progress lp WHERE lp.user_id = ? AND lp.lesson_id = l.lesson_id), 0)"
            if user_id
            else "0"
        )
        params: list = [user_id] if user_id else []
        sql = f"""
            SELECT l.*, t.title AS topic_title, t.grade_level, t.difficulty, t.learning_goal,
                   t.discipline_id,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.name, s.name) AS discipline_name,
                   COALESCE(d.accent_color, s.accent_color) AS discipline_color,
                   s.subject_id, s.code AS subject_code, s.name AS subject_name, u.full_name AS author_name,
                   {completed_expr} AS is_completed,
                   COALESCE((SELECT sim_id FROM simulations sim WHERE sim.lesson_id = l.lesson_id LIMIT 1), l.linked_sim_id) AS sim_id,
                   (SELECT COUNT(*) FROM quizzes qz WHERE qz.lesson_id = l.lesson_id AND qz.is_active = 1) AS quiz_count
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            JOIN users u ON u.user_id = l.author_id
            WHERE 1=1
        """
        if subject_id:
            sql += " AND s.subject_id = ?"
            params.append(subject_id)
        if discipline_code and discipline_code.strip():
            dc = discipline_code.strip().upper()
            if dc == "KHTN":
                sql += " AND COALESCE(d.code, 'PHYSICS') IN ('PHYSICS', 'CHEMISTRY', 'BIOLOGY', 'ASTRONOMY')"
            else:
                sql += " AND d.code = ?"
                params.append(dc)
        if topic_id:
            sql += " AND l.topic_id = ?"
            params.append(topic_id)
        if status_filter:
            sql += " AND l.status = ?"
            params.append(status_filter)
        if grade_level:
            sql += " AND t.grade_level = ?"
            params.append(grade_level)
        if education_level and education_level.strip():
            edu = education_level.strip().upper()
            if edu == "THCS":
                sql += " AND t.grade_level BETWEEN 6 AND 9"
            elif edu == "THPT":
                sql += " AND t.grade_level BETWEEN 10 AND 12"
        if semester in (1, 2):
            sql += " AND COALESCE(l.semester, 1) = ?"
            params.append(semester)
        if curriculum_track and curriculum_track.strip():
            ct = curriculum_track.strip().upper()
            if ct in ("CORE", "ELECTIVE_TOPIC", "STEM_CLUB"):
                sql += " AND COALESCE(l.curriculum_track, 'CORE') = ?"
                params.append(ct)
        if difficulty:
            sql += " AND t.difficulty = ?"
            params.append(difficulty)
        if q:
            sql += (
                " AND (PY_LOWER(l.title) LIKE PY_LOWER(?) OR PY_LOWER(t.title) LIKE PY_LOWER(?) "
                "OR PY_LOWER(l.content_md) LIKE PY_LOWER(?) OR PY_LOWER(COALESCE(d.name, '')) LIKE PY_LOWER(?) "
                "OR PY_LOWER(COALESCE(l.yccd_text, '')) LIKE PY_LOWER(?) "
                "OR PY_LOWER(COALESCE(l.textbook_map_json, '')) LIKE PY_LOWER(?))"
            )
            like_q = f"%{q.strip()}%"
            params.extend([like_q, like_q, like_q, like_q, like_q, like_q])
        sql += " ORDER BY l.lesson_id ASC"
        rows = BaseRepository.fetch_all(sql, tuple(params))
        return [enrich_lesson_gdpt_metadata(r, textbook=textbook) for r in rows]

    @staticmethod
    def create_lesson(payload: LessonCreate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT topic_id FROM topics WHERE topic_id = ?", (payload.topic_id,)):
            raise HTTPException(status_code=404, detail="Chủ đề học tập không tồn tại.")
        clean_title = sanitize_text(payload.title)
        clean_md = sanitize_text(payload.content_md)
        clean_engage = sanitize_optional(payload.engage_prompt)
        clean_cc = _sanitize_concept_check(payload.concept_check)
        clean_yccd_code = sanitize_optional(payload.yccd_code)
        clean_yccd_text = sanitize_optional(payload.yccd_text)
        clean_tb_json = _sanitize_textbook_map(payload.textbook_map)
        res = BaseRepository.execute(
            """
            INSERT INTO lessons (
                topic_id, author_id, title, content_md, duration_min, status,
                engage_prompt, concept_check_json,
                semester, curriculum_track, yccd_code, yccd_text, textbook_map_json,
                periods_count, linked_sim_id
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.topic_id,
                actor["user_id"],
                clean_title,
                clean_md,
                payload.duration_min,
                payload.status,
                clean_engage,
                clean_cc,
                payload.semester,
                payload.curriculum_track,
                clean_yccd_code,
                clean_yccd_text,
                clean_tb_json,
                payload.periods_count,
                payload.linked_sim_id,
            ),
        )
        BaseRepository.log_audit(actor["user_id"], "CREATE_LESSON", "lessons", res["lastrowid"], f"Tạo bài học: {clean_title}")
        return BaseRepository.fetch_one("SELECT * FROM lessons WHERE lesson_id = ?", (res["lastrowid"],))

    @staticmethod
    def update_lesson(lesson_id: int, payload: LessonUpdate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT lesson_id FROM lessons WHERE lesson_id = ?", (lesson_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học.")
        clean_title = sanitize_text(payload.title)
        clean_md = sanitize_text(payload.content_md)
        clean_engage = sanitize_optional(payload.engage_prompt)
        clean_cc = _sanitize_concept_check(payload.concept_check)
        clean_yccd_code = sanitize_optional(payload.yccd_code)
        clean_yccd_text = sanitize_optional(payload.yccd_text)
        clean_tb_json = _sanitize_textbook_map(payload.textbook_map)
        BaseRepository.execute(
            """
            UPDATE lessons
            SET topic_id = ?, title = ?, content_md = ?, duration_min = ?, status = ?,
                engage_prompt = COALESCE(?, engage_prompt),
                concept_check_json = COALESCE(?, concept_check_json),
                semester = ?, curriculum_track = ?,
                yccd_code = COALESCE(?, yccd_code),
                yccd_text = COALESCE(?, yccd_text),
                textbook_map_json = COALESCE(?, textbook_map_json),
                periods_count = ?,
                linked_sim_id = COALESCE(?, linked_sim_id),
                updated_at = CURRENT_TIMESTAMP
            WHERE lesson_id = ?
            """,
            (
                payload.topic_id,
                clean_title,
                clean_md,
                payload.duration_min,
                payload.status,
                clean_engage,
                clean_cc,
                payload.semester,
                payload.curriculum_track,
                clean_yccd_code,
                clean_yccd_text,
                clean_tb_json,
                payload.periods_count,
                payload.linked_sim_id,
                lesson_id,
            ),
        )
        BaseRepository.log_audit(actor["user_id"], "UPDATE_LESSON", "lessons", lesson_id, f"Cập nhật bài học #{lesson_id}")
        return BaseRepository.fetch_one("SELECT * FROM lessons WHERE lesson_id = ?", (lesson_id,))

    @staticmethod
    def delete_lesson(lesson_id: int, actor: dict) -> dict:
        res = BaseRepository.execute("DELETE FROM lessons WHERE lesson_id = ?", (lesson_id,))
        if res["rowcount"] == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học cần xóa.")
        BaseRepository.log_audit(actor["user_id"], "DELETE_LESSON", "lessons", lesson_id, f"Xóa bài học #{lesson_id}")
        return {"deleted": True, "lesson_id": lesson_id}
