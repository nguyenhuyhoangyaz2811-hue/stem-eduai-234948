"""
Bộ não Gia sư AI Agentic Toàn năng "Pando AI Tutor Pro" (STEM-EduAI V8.2).

Kết hợp 5 năng lực thực chiến:
  1. Phân loại 12 ý định tiếng Việt bằng mô hình NLP `.joblib` (`tutor_intent_trainer.py`) + Slot Extractor (`tutor_slot_extractor.py`).
  2. Trí nhớ Hội thoại Đa lượt (`resolve_conversation_memory` đọc 5 lượt chat gần nhất trong SQLite).
  3. Chuyên gia Hướng dẫn Hệ thống (`system_kb.py`) + Hybrid Dense-Sparse Chunked RAG (`rag_engine.py`, 96-dim LSA + RRF).
  4. Agentic Mini-Quiz tương tác trong chat (không lộ đáp án trước khi nộp), Bảng So sánh Markdown & Tool-Calling 1 chạm (SM-2 Flashcard, Pomodoro).
  5. Minh bạch Suy luận (`reasoning_trace`) + Hồ sơ sống SQLite cho Kế hoạch 1/3/7 ngày & Nhắc nhở chủ động.
"""

from __future__ import annotations

import difflib
import json
import logging
import re
from datetime import date, datetime, timezone
from typing import Any, Callable, Optional
from urllib.parse import quote

import httpx

from app.ai_engine import (
    ml_predictor,
    ml_recommender,
    rag_engine,
    system_kb,
    tutor_conversational_kb,
    tutor_slot_extractor,
)
from app.ai_engine.tutor_intent_trainer import strip_vi_accents
from app.ai_engine.vn_text_normalizer import normalize_vietnamese_slang
from app.core.config import settings
from app.core.security import education_level_of
from app.repositories.base_repo import BaseRepository
from app.services.gamification_service import GamificationService, compute_level_info
from app.services.learning_service import LearningService

logger = logging.getLogger(__name__)

SUBJECT_TO_STEM_ID: dict[str, int] = {
    "PHYSICS": 1,
    "CHEMISTRY": 1,
    "BIOLOGY": 1,
    "ASTRONOMY": 1,
    "COMPUTER_SCIENCE": 2,
    "CODING_PYTHON": 2,
    "CODING_C": 2,
    "CODING_CPP": 2,
    "CODING_JAVA": 2,
    "CODING_HTML_CSS": 2,
    "ENGLISH": 2,
    "ELECTRICAL_ENG": 3,
    "MECHANICS_ROBOTICS": 3,
    "APPLIED_MATH": 4,
}


def build_live_tutor_context(current_user: dict[str, Any]) -> dict[str, Any]:
    """Đọc toàn bộ hồ sơ học tập sống mới nhất của current_user từ SQLite."""
    uid = int(current_user["user_id"])
    role = str(current_user.get("role") or "STUDENT").upper()
    profile_row = BaseRepository.fetch_one(
        "SELECT full_name, grade_level, preferred_textbook FROM users WHERE user_id = ?",
        (uid,),
    ) or {}
    full_name = profile_row.get("full_name") or current_user.get("full_name") or current_user.get("username") or "Bạn"
    grade_level = int(profile_row.get("grade_level") or current_user.get("grade_level") or 10)
    preferred_textbook = str(profile_row.get("preferred_textbook") or "KNTT")
    education_level = education_level_of(grade_level)

    today_iso = date.today().isoformat()
    now_utc_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    total_xp = GamificationService.get_total_xp(uid)
    level_info = compute_level_info(total_xp)
    streak_days = LearningService._compute_streak_days(uid)

    due_sm2 = int(
        (
            BaseRepository.fetch_one(
                "SELECT COUNT(*) AS c FROM review_cards WHERE user_id = ? AND next_review_at <= ?",
                (uid, now_utc_str),
            )
            or {}
        ).get("c")
        or 0
    )

    unresolved_mistakes = len(LearningService.list_student_mistakes(current_user, status_filter="pending"))

    focus_row = BaseRepository.fetch_one(
        """
        SELECT
            COALESCE(SUM(CASE WHEN SUBSTR(completed_at, 1, 10) = ? THEN focus_minutes ELSE 0 END), 0) AS today_min,
            COALESCE(SUM(focus_minutes), 0) AS total_min,
            COUNT(*) AS completed_cnt
        FROM focus_sessions
        WHERE user_id = ? AND status = 'COMPLETED'
        """,
        (today_iso, uid),
    ) or {}
    focus_today_min = int(focus_row.get("today_min") or 0)
    focus_completed_cnt = int(focus_row.get("completed_cnt") or 0)

    sprint_row = BaseRepository.fetch_one(
        "SELECT sprint_id FROM daily_sprints WHERE user_id = ? AND sprint_date = ?",
        (uid, today_iso),
    )
    done_sprint_today = sprint_row is not None

    coding_done = int(
        (
            BaseRepository.fetch_one(
                "SELECT COUNT(*) AS c FROM coding_progress WHERE user_id = ? AND is_completed = 1",
                (uid,),
            )
            or {}
        ).get("c")
        or 0
    )
    coding_total = int((BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM coding_lessons") or {}).get("c") or 30)
    english_done = int(
        (
            BaseRepository.fetch_one(
                "SELECT COUNT(*) AS c FROM english_progress WHERE user_id = ? AND is_completed = 1",
                (uid,),
            )
            or {}
        ).get("c")
        or 0
    )
    english_total = int((BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM english_lessons") or {}).get("c") or 30)
    english_prefs = BaseRepository.fetch_one(
        "SELECT selected_category, k12_grade, comm_level, target_cert FROM english_user_prefs WHERE user_id = ?",
        (uid,),
    ) or {}

    active_plan_row = BaseRepository.fetch_one(
        """
        SELECT plan_id, title, duration_days, goal_focus, created_at
        FROM tutor_study_plans
        WHERE user_id = ? AND is_active = 1
        ORDER BY plan_id DESC
        LIMIT 1
        """,
        (uid,),
    )
    active_plan_summary: Optional[dict[str, Any]] = None
    if active_plan_row:
        items_agg = BaseRepository.fetch_one(
            """
            SELECT COUNT(*) AS total_items,
                   COALESCE(SUM(CASE WHEN is_completed = 1 THEN 1 ELSE 0 END), 0) AS done_items
            FROM tutor_plan_items
            WHERE plan_id = ?
            """,
            (active_plan_row["plan_id"],),
        ) or {}
        total_items = int(items_agg.get("total_items") or 0)
        done_items = int(items_agg.get("done_items") or 0)
        active_plan_summary = {
            "plan_id": int(active_plan_row["plan_id"]),
            "title": active_plan_row["title"],
            "duration_days": int(active_plan_row["duration_days"]),
            "total_items": total_items,
            "done_items": done_items,
            "pending_items": max(0, total_items - done_items),
            "progress_pct": int(round((done_items / total_items) * 100)) if total_items > 0 else 0,
        }

    ml_prediction: Optional[dict[str, Any]] = None
    recommendations: list[dict[str, Any]] = []
    high_risk_students: list[dict[str, Any]] = []
    classrooms_count = 0
    managed_classrooms: list[dict[str, Any]] = []
    unresolved_discussions: list[dict[str, Any]] = []
    unresolved_discussions_count = 0
    teacher_drafts_count = 0
    pending_active_samples_count = 0
    tt22_chua_dat_count = 0
    tt22_chua_dat_names: list[str] = []

    if role == "STUDENT":
        features = ml_predictor.extract_student_features(uid)
        ml_prediction = ml_predictor.predict_from_features(features)
        try:
            rec_bundle = ml_recommender.get_personalized_recommendations(
                {**current_user, "grade_level": grade_level}
            )
            recommendations = rec_bundle.get("recommendations", [])[:5]
        except Exception:
            recommendations = []
    else:
        from app.services.ml_service import MLService
        from app.services.tt22_grading_service import TT22GradingService

        managed_classrooms = BaseRepository.fetch_all(
            """
            SELECT c.class_id, c.teacher_id, c.discipline_id, c.name, c.join_code,
                   c.grade_level, c.academic_year,
                   COALESCE(d.name, 'STEM Liên môn') AS discipline_name,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   (SELECT COUNT(*) FROM classroom_members cm WHERE cm.class_id = c.class_id) AS student_count
            FROM classrooms c
            LEFT JOIN disciplines d ON d.discipline_id = c.discipline_id
            """
            + (" WHERE c.teacher_id = ? " if role == "TEACHER" else " ")
            + "ORDER BY student_count DESC, c.class_id ASC",
            (uid,) if role == "TEACHER" else (),
        )
        classrooms_count = len(managed_classrooms)
        managed_class_ids = [int(c["class_id"]) for c in managed_classrooms]

        all_students = MLService.predict_all_students()
        if role == "TEACHER" and managed_class_ids:
            ph_c = ",".join("?" for _ in managed_class_ids)
            member_rows = BaseRepository.fetch_all(
                f"SELECT DISTINCT user_id FROM classroom_members WHERE class_id IN ({ph_c})",
                tuple(managed_class_ids),
            )
            scoped_ids = {int(r["user_id"]) for r in member_rows}
            high_risk_students = [
                s for s in all_students if s.get("risk_level") == "HIGH_RISK" and int(s["user_id"]) in scoped_ids
            ]
        elif role == "ADMIN":
            high_risk_students = [s for s in all_students if s.get("risk_level") == "HIGH_RISK"]
        else:
            high_risk_students = []

        if managed_class_ids:
            ph_c = ",".join("?" for _ in managed_class_ids)
            unresolved_discussions = BaseRepository.fetch_all(
                f"""
                SELECT cd.post_id, cd.class_id, cd.title, cd.created_at,
                       c.join_code, c.name AS class_name, u.full_name AS author_name
                FROM class_discussions cd
                JOIN classrooms c ON c.class_id = cd.class_id
                JOIN users u ON u.user_id = cd.user_id
                WHERE cd.class_id IN ({ph_c}) AND cd.is_resolved = 0
                ORDER BY cd.post_id DESC
                LIMIT 5
                """,
                tuple(managed_class_ids),
            )
            unresolved_discussions_count = int(
                (
                    BaseRepository.fetch_one(
                        f"SELECT COUNT(*) AS c FROM class_discussions WHERE class_id IN ({ph_c}) AND is_resolved = 0",
                        tuple(managed_class_ids),
                    )
                    or {}
                ).get("c")
                or 0
            )
            seen_chua_dat: set[int] = set()
            for cls_item in managed_classrooms[:5]:
                try:
                    gb = TT22GradingService.get_classroom_gradebook(int(cls_item["class_id"]), 1, current_user)
                    for row in gb.get("rows") or []:
                        if row.get("rank_code") == "CHUA_DAT" and int(row["user_id"]) not in seen_chua_dat:
                            seen_chua_dat.add(int(row["user_id"]))
                            tt22_chua_dat_names.append(str(row["full_name"]))
                except Exception:
                    continue
            tt22_chua_dat_count = len(seen_chua_dat)

        try:
            teacher_drafts_count = int(
                (
                    BaseRepository.fetch_one(
                        "SELECT COUNT(*) AS c FROM tutor_teacher_drafts WHERE teacher_id = ?",
                        (uid,),
                    )
                    or {}
                ).get("c")
                or 0
            )
        except Exception:
            teacher_drafts_count = 0

        try:
            pending_active_samples_count = int(
                (
                    BaseRepository.fetch_one(
                        "SELECT COUNT(*) AS c FROM tutor_active_samples WHERE status = 'PENDING'"
                    )
                    or {}
                ).get("c")
                or 0
            )
        except Exception:
            pending_active_samples_count = 0

    return {
        "user_id": uid,
        "username": current_user.get("username") or "",
        "full_name": full_name,
        "role": role,
        "grade_level": grade_level,
        "education_level": education_level,
        "preferred_textbook": preferred_textbook,
        "total_xp": total_xp,
        "level": level_info,
        "streak_days": streak_days,
        "due_sm2": due_sm2,
        "unresolved_mistakes": unresolved_mistakes,
        "focus_today_min": focus_today_min,
        "focus_completed_cnt": focus_completed_cnt,
        "done_sprint_today": done_sprint_today,
        "coding_done": coding_done,
        "coding_total": coding_total,
        "english_done": english_done,
        "english_total": english_total,
        "english_prefs": english_prefs,
        "active_plan": active_plan_summary,
        "ml_prediction": ml_prediction,
        "recommendations": recommendations,
        "high_risk_students": high_risk_students,
        "classrooms_count": classrooms_count,
        "managed_classrooms": managed_classrooms,
        "unresolved_discussions": unresolved_discussions,
        "unresolved_discussions_count": unresolved_discussions_count,
        "teacher_drafts_count": teacher_drafts_count,
        "pending_active_samples_count": pending_active_samples_count,
        "tt22_chua_dat_count": tt22_chua_dat_count,
        "tt22_chua_dat_names": tt22_chua_dat_names,
    }


def resolve_conversation_memory(recent_history: list[dict[str, Any]]) -> dict[str, Any]:
    """
    Trí nhớ Hội thoại Đa lượt (V8.2):
    Đọc tối đa 5 lượt gần nhất (tối đa 10 tin user+assistant) để rút ra chủ đề, môn học,
    trích dẫn & công thức đang thảo luận giúp giải nghĩa các đại từ nối tiếp ("cái đó", "nó", "ví dụ thêm"...).
    """
    window = recent_history[-10:] if recent_history else []
    last_topic: Optional[str] = None
    last_subject_code: Optional[str] = None
    last_discipline_code: Optional[str] = None
    last_subject_label_vi: Optional[str] = None
    last_intent: Optional[str] = None
    last_citations: list[dict[str, Any]] = []
    last_formulas: list[str] = []
    last_snippet = ""

    for msg in reversed(window):
        role = msg.get("role")
        content = str(msg.get("content") or "")
        if role == "assistant":
            if not last_intent and msg.get("intent"):
                last_intent = str(msg["intent"])
            cits = msg.get("citations") or []
            if cits and not last_citations:
                last_citations = list(cits)
                if not last_topic and cits[0].get("title"):
                    last_topic = str(cits[0]["title"])
                if not last_snippet and cits[0].get("snippet"):
                    last_snippet = str(cits[0]["snippet"])
            if not last_formulas:
                fms = rag_engine._extract_formulas(content)
                if fms:
                    last_formulas = fms
            if not last_snippet and len(content) > 30:
                last_snippet = rag_engine._clean_snippet(content, 240)
        elif role == "user":
            u_slots = tutor_slot_extractor.extract_slots(content)
            if not last_subject_code and u_slots.get("subject_code"):
                last_subject_code = u_slots["subject_code"]
                last_discipline_code = u_slots.get("discipline_code")
                last_subject_label_vi = u_slots.get("subject_label_vi")
            if not last_topic and not u_slots.get("is_followup_pronoun") and len(content.strip()) >= 4:
                if msg.get("intent") in (
                    "LESSON_CONCEPT_QA",
                    "COMPARE_DEEP_DIVE",
                    "CODING_ENGLISH_COACH",
                    "MISTAKE_EXAM_COACH",
                    None,
                ):
                    cleaned = re.sub(r"[?!]+$", "", content.strip())
                    last_topic = cleaned[:110]

    has_memory = bool(last_topic or last_citations or last_subject_code)
    return {
        "has_memory": has_memory,
        "last_topic": last_topic,
        "last_subject_code": last_subject_code,
        "last_discipline_code": last_discipline_code,
        "last_subject_label_vi": last_subject_label_vi,
        "last_intent": last_intent,
        "last_citations": last_citations[:3],
        "last_formulas": last_formulas[:2],
        "last_snippet": last_snippet,
    }


def load_route_content_context(current_route: str) -> Optional[dict[str, Any]]:
    """Nếu người dùng đang đứng ở trang chi tiết bài học / mô phỏng / coding / english, nạp nội dung thật từ SQLite."""
    route = (current_route or "").strip()
    if not route:
        return None

    m_lesson = re.match(r"^/lessons/(\d+)(?:/simulation)?$", route)
    if m_lesson:
        lid = int(m_lesson.group(1))
        row = BaseRepository.fetch_one(
            """
            SELECT l.lesson_id, l.title, l.content_md, l.engage_prompt, l.yccd_text,
                   t.title AS topic_title, t.grade_level, COALESCE(d.name, s.name) AS category
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE l.lesson_id = ?
            """,
            (lid,),
        )
        if row:
            return {
                "source_type": "LESSON",
                "source_id": str(row["lesson_id"]),
                "title": row["title"],
                "category": row["category"],
                "snippet": rag_engine._clean_snippet(row.get("content_md") or row.get("engage_prompt") or "", 260),
                "formulas": rag_engine._extract_formulas(row.get("content_md") or ""),
                "route": f"/lessons/{row['lesson_id']}",
            }

    m_sim = re.match(r"^/simulations/(\d+)$", route)
    if m_sim:
        sid = int(m_sim.group(1))
        row = BaseRepository.fetch_one(
            """
            SELECT sim.sim_id, sim.title, sim.guide_text, l.content_md,
                   COALESCE(d.name, s.name) AS category
            FROM simulations sim
            JOIN lessons l ON l.lesson_id = sim.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE sim.sim_id = ?
            """,
            (sid,),
        )
        if row:
            return {
                "source_type": "SIMULATION",
                "source_id": str(row["sim_id"]),
                "title": row["title"],
                "category": row["category"],
                "snippet": rag_engine._clean_snippet(row.get("guide_text") or row.get("content_md") or "", 260),
                "formulas": rag_engine._extract_formulas(row.get("content_md") or ""),
                "route": f"/simulations/{row['sim_id']}",
            }

    m_code = re.match(r"^/coding/lessons/([a-zA-Z0-9_-]+)$", route)
    if m_code:
        slug = m_code.group(1)
        row = BaseRepository.fetch_one(
            """
            SELECT cl.lesson_id, cl.slug, cl.title, cl.summary, cl.theory_md, ct.name AS category
            FROM coding_lessons cl
            JOIN coding_tracks ct ON ct.track_id = cl.track_id
            WHERE cl.slug = ?
            """,
            (slug,),
        )
        if row:
            return {
                "source_type": "CODING",
                "source_id": str(row["lesson_id"]),
                "title": row["title"],
                "category": f"Lập trình {row['category']}",
                "snippet": rag_engine._clean_snippet(row.get("summary") or row.get("theory_md") or "", 260),
                "formulas": [],
                "route": f"/coding/lessons/{row['slug']}",
            }

    m_eng = re.match(r"^/english/lessons/([a-zA-Z0-9_-]+)$", route)
    if m_eng:
        slug = m_eng.group(1)
        row = BaseRepository.fetch_one(
            """
            SELECT el.lesson_id, el.slug, el.title, el.summary, el.grammar_notes, et.name AS category
            FROM english_lessons el
            JOIN english_tracks et ON et.track_id = el.track_id
            WHERE el.slug = ?
            """,
            (slug,),
        )
        if row:
            return {
                "source_type": "ENGLISH",
                "source_id": str(row["lesson_id"]),
                "title": row["title"],
                "category": f"Tiếng Anh • {row['category']}",
                "snippet": rag_engine._clean_snippet(row.get("summary") or row.get("grammar_notes") or "", 260),
                "formulas": [],
                "route": f"/english/lessons/{row['slug']}",
            }

    return None


def select_mini_quiz_question(
    ctx: dict[str, Any],
    slots: dict[str, Any],
    memory: dict[str, Any],
) -> Optional[dict[str, Any]]:
    """
    Chọn 1 câu hỏi MCQ chất lượng từ SQLite (ưu tiên khớp môn / khối lớp / mức Bloom / lỗ hổng học sinh).
    TUYỆT ĐỐI KHÔNG trả `correct_option` hay `explanation` xuống Frontend trước khi nộp!
    """
    disc_code = slots.get("discipline_code") or memory.get("last_discipline_code")
    target_grade = slots.get("grade_level") or ctx.get("grade_level") or 10
    target_bloom = slots.get("bloom_level")

    where_clauses = [
        "q.question_type = 'MCQ'",
        "q.option_a IS NOT NULL AND TRIM(q.option_a) != ''",
        "q.option_b IS NOT NULL AND TRIM(q.option_b) != ''",
        "q.option_c IS NOT NULL AND TRIM(q.option_c) != ''",
        "q.option_d IS NOT NULL AND TRIM(q.option_d) != ''",
        "UPPER(COALESCE(q.correct_option, '')) IN ('A', 'B', 'C', 'D')",
    ]
    params: list[Any] = []
    if disc_code:
        where_clauses.append("d.code = ?")
        params.append(disc_code)
    if target_bloom:
        where_clauses.append("UPPER(COALESCE(q.bloom_level, '')) = ?")
        params.append(target_bloom)

    base_sql = """
        SELECT q.question_id, q.content, q.option_a, q.option_b, q.option_c, q.option_d,
               COALESCE(q.bloom_level, 'UNDERSTAND') AS bloom_level,
               q.difficulty, l.lesson_id, l.title AS lesson_title,
               t.title AS topic_title, t.grade_level,
               COALESCE(d.code, 'PHYSICS') AS discipline_code,
               COALESCE(d.name, s.name) AS discipline_name
        FROM questions q
        JOIN quizzes qz ON qz.quiz_id = q.quiz_id
        JOIN lessons l ON l.lesson_id = qz.lesson_id
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN stem_subjects s ON s.subject_id = t.subject_id
        LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
        WHERE {cond}
        ORDER BY ABS(t.grade_level - ?) ASC, RANDOM()
        LIMIT 1
    """

    row = BaseRepository.fetch_one(
        base_sql.format(cond=" AND ".join(where_clauses)),
        tuple(params + [int(target_grade)]),
    )
    # Nới điều kiện Bloom nếu không có câu khớp chính xác cả môn lẫn Bloom
    if not row and target_bloom:
        relaxed_where = [c for c in where_clauses if "bloom_level" not in c]
        relaxed_params = [disc_code] if disc_code else []
        row = BaseRepository.fetch_one(
            base_sql.format(cond=" AND ".join(relaxed_where)),
            tuple(relaxed_params + [int(target_grade)]),
        )
    # Nới tiếp nếu vẫn rỗng -> lấy câu MCQ gần khối lớp nhất
    if not row:
        core_where = where_clauses[:6]
        row = BaseRepository.fetch_one(
            base_sql.format(cond=" AND ".join(core_where)),
            (int(target_grade),),
        )
    if not row:
        return None

    return {
        "question_id": int(row["question_id"]),
        "prompt_text": row["content"],
        "options": [
            {"key": "A", "label": row["option_a"]},
            {"key": "B", "label": row["option_b"]},
            {"key": "C", "label": row["option_c"]},
            {"key": "D", "label": row["option_d"]},
        ],
        "discipline_code": row["discipline_code"],
        "discipline_name": row["discipline_name"],
        "bloom_level": row["bloom_level"],
        "topic_title": row["topic_title"],
        "lesson_id": int(row["lesson_id"]),
        "lesson_route": f"/lessons/{row['lesson_id']}",
    }


def _build_quick_flashcard_tool(
    title: str,
    snippet: str,
    formulas: list[str],
    subject_code: Optional[str] = None,
    subject_label_vi: Optional[str] = None,
) -> dict[str, Any]:
    clean_title = (title or "Kiến thức trọng tâm STEM").strip()[:140]
    front_md = f"**Trọng tâm cần nhớ:** {clean_title}?"
    back_parts = [snippet.strip()] if snippet else ["Ôn lại bản chất và điều kiện áp dụng công thức của chuyên đề này."]
    if formulas:
        back_parts.append("\n".join(f"$${f}$$" for f in formulas[:2]))
    return {
        "type": "QUICK_FLASHCARD",
        "label": "Lưu thành thẻ ôn SM-2",
        "title": clean_title,
        "front_md": front_md,
        "back_md": "\n\n".join(back_parts)[:900],
        "subject_id": SUBJECT_TO_STEM_ID.get((subject_code or "").upper(), 1),
        "subject_label_vi": subject_label_vi or "STEM",
    }


def build_proactive_reminders(ctx: dict[str, Any]) -> dict[str, Any]:
    """Sinh 3–6 nhắc nhở chủ động thông minh sắp theo độ khẩn cấp từ dữ liệu thật SQLite."""
    reminders: list[dict[str, Any]] = []
    role = ctx["role"]

    if role in ("TEACHER", "ADMIN"):
        hr = ctx.get("high_risk_students") or []
        managed = ctx.get("managed_classrooms") or []
        primary_cls = managed[0] if managed else None
        primary_cls_route = f"/classrooms/{primary_cls['class_id']}" if primary_cls else "/classrooms"

        if hr:
            names = ", ".join(s["full_name"] for s in hr[:3])
            reminders.append(
                {
                    "id": "teacher_high_risk",
                    "priority": "HIGH",
                    "category": "Cảnh báo ML",
                    "title": f"{len(hr)} học sinh nhóm Nguy cơ cao (HIGH_RISK) cần kèm cặp sớm",
                    "detail": f"Ưu tiên phân tích hồ sơ SHAP và lập kế hoạch kèm 1-1 cho: {names}.",
                    "target_route": "/ai-lab",
                    "action_label": "Mở Phòng Lab AI",
                }
            )

        chua_dat_cnt = int(ctx.get("tt22_chua_dat_count") or 0)
        if chua_dat_cnt > 0:
            cd_names = ", ".join((ctx.get("tt22_chua_dat_names") or [])[:3])
            reminders.append(
                {
                    "id": "teacher_tt22_chua_dat",
                    "priority": "HIGH",
                    "category": "Thông tư 22",
                    "title": f"{chua_dat_cnt} học sinh đang xếp loại Chưa đạt (TT22)",
                    "detail": f"Cần giao bài củng cố hoặc phụ đạo bổ trợ cho: {cd_names or 'nhóm dưới 5.0'}.",
                    "target_route": primary_cls_route,
                    "action_label": "Xem Sổ điểm lớp",
                }
            )

        unres_cnt = int(ctx.get("unresolved_discussions_count") or 0)
        if unres_cnt > 0:
            reminders.append(
                {
                    "id": "teacher_discussions",
                    "priority": "MEDIUM",
                    "category": "Diễn đàn lớp",
                    "title": f"{unres_cnt} câu hỏi trên diễn đàn lớp chưa được giải quyết",
                    "detail": "Kiểm tra và xác nhận câu trả lời chuẩn để học sinh chốt kiến thức ngay.",
                    "target_route": primary_cls_route,
                    "action_label": "Vào Diễn đàn",
                }
            )

        if role == "ADMIN":
            pending_al = int(ctx.get("pending_active_samples_count") or 0)
            reminders.append(
                {
                    "id": "admin_active_learning",
                    "priority": "HIGH" if pending_al > 0 else "LOW",
                    "category": "Active Learning",
                    "title": (
                        f"{pending_al} mẫu câu NLP đang chờ Admin duyệt (PENDING)"
                        if pending_al > 0
                        else "Hệ thống NLP 16 ý định & 48 bảng SQLite vận hành ổn định"
                    ),
                    "detail": "Duyệt nhãn thực tế và huấn luyện lại mô hình Pando `.joblib` tại Phòng Lab AI.",
                    "target_route": "/ai-lab",
                    "action_label": "Mở Active Learning",
                }
            )

        drafts_cnt = int(ctx.get("teacher_drafts_count") or 0)
        reminders.append(
            {
                "id": "teacher_drafts_library",
                "priority": "LOW",
                "category": "Bản nháp & Giáo án",
                "title": (
                    f"Đang lưu {drafts_cnt} bản nháp giáo án 5E / đề 2025 / kế hoạch kèm cặp"
                    if drafts_cnt > 0
                    else "Kho Bản nháp Sư phạm sẵn sàng — thử nhờ Pando soạn Giáo án 5E!"
                ),
                "detail": "Mở tab Bản nháp & Giáo án để xem lại, sao chép Markdown hoặc giao nhiệm vụ 1 chạm.",
                "target_route": "#tutor:plan",
                "action_label": "Mở Kho Bản nháp",
            }
        )

        reminders.append(
            {
                "id": "teacher_classrooms",
                "priority": "MEDIUM",
                "category": "Lớp học STEM",
                "title": f"Theo dõi Sổ điểm Thông tư 22 & nhiệm vụ ({ctx.get('classrooms_count', 0)} lớp)",
                "detail": "Kiểm tra bài nộp mới, chấm điểm thực hành TX/GK/CK hoặc giao nhiệm vụ 1 chạm.",
                "target_route": primary_cls_route,
                "action_label": "Vào Lớp học",
            }
        )
        urgent = sum(1 for r in reminders if r["priority"] in ("HIGH", "MEDIUM"))
        return {"reminders": reminders[:6], "urgent_count": urgent}

    ml_pred = ctx.get("ml_prediction") or {}
    if ctx["unresolved_mistakes"] > 0:
        reminders.append(
            {
                "id": "student_mistakes",
                "priority": "HIGH",
                "category": "Sổ tay câu sai",
                "title": f"Còn {ctx['unresolved_mistakes']} câu sai tồn đọng chưa làm chủ",
                "detail": "Giải lại dứt điểm ngay trong Sổ tay để giảm trực tiếp nguy cơ hổng kiến thức trên mô hình ML.",
                "target_route": "/student/mistakes",
                "action_label": "Gỡ câu sai ngay",
            }
        )

    if ctx["due_sm2"] > 0:
        reminders.append(
            {
                "id": "student_sm2",
                "priority": "HIGH",
                "category": "Ôn tập SM-2",
                "title": f"{ctx['due_sm2']} thẻ công thức SM-2 đã đến hạn ôn hôm nay",
                "detail": "Dành 5 phút lật thẻ (Space + 1/2/3) để khóa chắc trí nhớ dài hạn và cộng +10 XP/thẻ.",
                "target_route": "/student/review",
                "action_label": "Ôn thẻ SM-2",
            }
        )

    if ml_pred.get("risk_level") == "HIGH_RISK":
        gain = ml_pred.get("actionable_gain") or {}
        reminders.append(
            {
                "id": "student_ml_risk",
                "priority": "HIGH",
                "category": "Cảnh báo ML",
                "title": f"Dự báo cuối kỳ đang ở mức {ml_pred.get('predicted_final_score', 0)}/10 (Cần ưu tiên)",
                "detail": gain.get("summary_vi")
                or "Hãy tạo kế hoạch 3 ngày khắc phục lỗ hổng để kéo điểm lên mức an toàn.",
                "target_route": "/student/mistakes",
                "action_label": "Xem lỗ hổng ngay",
            }
        )

    active_plan = ctx.get("active_plan")
    if active_plan and active_plan["pending_items"] > 0:
        reminders.append(
            {
                "id": "student_active_plan",
                "priority": "MEDIUM",
                "category": "Kế hoạch Pando",
                "title": f"Kế hoạch '{active_plan['title']}' còn {active_plan['pending_items']} việc chưa tick",
                "detail": f"Tiến độ hiện đạt {active_plan['progress_pct']}% ({active_plan['done_items']}/{active_plan['total_items']}). Tick mỗi việc hoàn thành nhận +10 XP!",
                "target_route": "#tutor:plan",
                "action_label": "Mở tab Kế hoạch",
            }
        )

    if ctx["focus_today_min"] == 0:
        reminders.append(
            {
                "id": "student_pomodoro",
                "priority": "MEDIUM",
                "category": "Phòng Tập trung",
                "title": "Chưa ghi nhận phiên Pomodoro nào hôm nay",
                "detail": "Thử 1 phiên 15/3 Nhanh hoặc 25/5 Chuẩn kèm tiếng mưa nhẹ để nhận +20 XP và sáng Bản đồ nhiệt.",
                "target_route": "/student/focus",
                "action_label": "Vào Pomodoro",
            }
        )

    if not ctx["done_sprint_today"]:
        reminders.append(
            {
                "id": "student_sprint",
                "priority": "LOW",
                "category": "Đấu trường 5 phút",
                "title": "Thử thách 5 phút hôm nay đang sẵn sàng (+50 XP)",
                "detail": f"Chuỗi hiện tại của bạn là {ctx['streak_days']} ngày — hoàn thành 5 câu nhanh để giữ vững phong độ!",
                "target_route": "/student/arena",
                "action_label": "Thử thách ngay",
            }
        )

    if not reminders:
        reminders.append(
            {
                "id": "student_explore",
                "priority": "LOW",
                "category": "Bứt phá nâng cao",
                "title": "Bạn đã hoàn thành rất gọn các mục tiêu hôm nay!",
                "detail": "Thử khám phá thêm 1 bài học 5E nâng cao hoặc luyện viết Tiếng Anh AI 4 tiêu chí.",
                "target_route": "/curriculum",
                "action_label": "Mở kho bài 5E",
            }
        )

    urgent = sum(1 for r in reminders if r["priority"] in ("HIGH", "MEDIUM"))
    return {"reminders": reminders[:6], "urgent_count": urgent}


def build_personalized_plan_items(
    ctx: dict[str, Any],
    duration_days: int = 7,
    goal_focus: str = "BALANCED",
) -> tuple[str, str, list[dict[str, Any]]]:
    """Sinh danh sách nhiệm vụ cá nhân hóa từng ngày (1 / 3 / 7 ngày) dựa trực tiếp trên dữ liệu thật SQLite."""
    uid = ctx["user_id"]
    grade = ctx["grade_level"]
    days = max(1, min(30, int(duration_days)))
    focus = (goal_focus or "BALANCED").upper()

    uncompleted_lessons = BaseRepository.fetch_all(
        """
        SELECT l.lesson_id, l.title, t.grade_level, COALESCE(d.name, s.name) AS discipline_name
        FROM lessons l
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN stem_subjects s ON s.subject_id = t.subject_id
        LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
        WHERE l.status = 'PUBLISHED'
          AND NOT EXISTS (
            SELECT 1 FROM lesson_progress lp
            WHERE lp.user_id = ? AND lp.lesson_id = l.lesson_id AND lp.is_completed = 1
          )
        ORDER BY ABS(t.grade_level - ?) ASC, l.lesson_id ASC
        LIMIT 8
        """,
        (uid, grade),
    )

    next_sims = BaseRepository.fetch_all(
        """
        SELECT sim.sim_id, sim.title, COALESCE(d.name, s.name) AS discipline_name
        FROM simulations sim
        JOIN lessons l ON l.lesson_id = sim.lesson_id
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN stem_subjects s ON s.subject_id = t.subject_id
        LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
        ORDER BY (
            SELECT COUNT(*) FROM sim_interactions si
            WHERE si.user_id = ? AND si.sim_id = sim.sim_id
        ) ASC, ABS(t.grade_level - ?) ASC
        LIMIT 4
        """,
        (uid, grade),
    )

    next_coding = BaseRepository.fetch_all(
        """
        SELECT cl.slug, cl.title, ct.name AS track_name
        FROM coding_lessons cl
        JOIN coding_tracks ct ON ct.track_id = cl.track_id
        WHERE NOT EXISTS (
            SELECT 1 FROM coding_progress cp
            WHERE cp.user_id = ? AND cp.lesson_id = cl.lesson_id AND cp.is_completed = 1
        )
        ORDER BY cl.lesson_id ASC
        LIMIT 3
        """,
        (uid,),
    )
    next_english = BaseRepository.fetch_all(
        """
        SELECT el.slug, el.title, et.name AS track_name
        FROM english_lessons el
        JOIN english_tracks et ON et.track_id = el.track_id
        WHERE NOT EXISTS (
            SELECT 1 FROM english_progress ep
            WHERE ep.user_id = ? AND ep.lesson_id = el.lesson_id AND ep.is_completed = 1
        )
        ORDER BY el.lesson_id ASC
        LIMIT 3
        """,
        (uid,),
    )

    pool: list[dict[str, Any]] = []
    if ctx["unresolved_mistakes"] > 0:
        pool.append(
            {
                "task_title": f"Gỡ {min(ctx['unresolved_mistakes'], 5)} câu sai tồn đọng trong Sổ tay",
                "task_detail": "Bật chế độ luyện lại trực tiếp các câu sai và gắn nhãn nguyên nhân để xóa lỗ hổng.",
                "estimated_minutes": 20,
                "target_route": "/student/mistakes",
            }
        )
    if ctx["due_sm2"] > 0:
        pool.append(
            {
                "task_title": f"Ôn dứt điểm {ctx['due_sm2']} thẻ công thức SM-2 đến hạn",
                "task_detail": "Lật thẻ KaTeX và chấm mức độ nhớ 1/2/3 để khóa chặt công thức cốt lõi.",
                "estimated_minutes": 10,
                "target_route": "/student/review",
            }
        )

    if focus == "CODING_ENGLISH":
        for cl in next_coding:
            pool.append(
                {
                    "task_title": f"Coding ({cl['track_name']}): {cl['title']}",
                    "task_detail": "Chạy trình mô phỏng từng bước RAM và hoàn thành bài tập thực hành cuối bài.",
                    "estimated_minutes": 25,
                    "target_route": f"/coding/lessons/{cl['slug']}",
                }
            )
        for el in next_english:
            pool.append(
                {
                    "task_title": f"Tiếng Anh: {el['title']}",
                    "task_detail": "Học từ vựng IPA, sửa lỗi người Việt hay mắc và hoàn thành bài tập tương tác.",
                    "estimated_minutes": 20,
                    "target_route": f"/english/lessons/{el['slug']}",
                }
            )
        pool.append(
            {
                "task_title": "Luyện Viết AI 4 tiêu chí (IELTS / VSTEP / THPT)",
                "task_detail": "Chọn 1 đề chuẩn trong tab Phòng Luyện Viết AI, viết tối thiểu 60 từ để AI chấm điểm (+20 XP).",
                "estimated_minutes": 25,
                "target_route": "/english",
            }
        )

    for les in uncompleted_lessons[:6]:
        pool.append(
            {
                "task_title": f"Học bài 5E ({les['discipline_name']}): {les['title']}",
                "task_detail": f"Phù hợp Lớp {les['grade_level']} • Ghi chú Cornell ngắn và hoàn thành câu hiểu nhanh (+30 XP).",
                "estimated_minutes": 25,
                "target_route": f"/lessons/{les['lesson_id']}",
            }
        )

    for sim in next_sims[:3]:
        pool.append(
            {
                "task_title": f"Thực nghiệm Lab ảo: {sim['title']}",
                "task_detail": f"Môn {sim['discipline_name']} • Kéo tham số kiểm chứng định luật và lưu phiên thực nghiệm (+25 XP).",
                "estimated_minutes": 15,
                "target_route": f"/simulations/{sim['sim_id']}",
            }
        )

    pool.append(
        {
            "task_title": "Hoàn thành 1 đề kiểm tra chuẩn 3 Phần 2025",
            "task_detail": "Luyện phân bổ thời gian cho Phần I (MCQ), Phần II (Đúng/Sai 4 ý) và Phần III (Trả lời ngắn).",
            "estimated_minutes": 25,
            "target_route": "/quizzes",
        }
    )
    pool.append(
        {
            "task_title": "Thực hiện 1 phiên Pomodoro 25/5 tập trung sâu",
            "task_detail": "Bật tiếng mưa nhẹ Web Audio API trong Phòng Tập trung và ghi nhận phiên (+20 XP).",
            "estimated_minutes": 25,
            "target_route": "/student/focus",
        }
    )
    pool.append(
        {
            "task_title": "Chinh phục Đấu trường Thử thách 5 phút",
            "task_detail": "Giữ vững chuỗi ngày học (streak) và nhận thưởng +50 XP liên môn.",
            "estimated_minutes": 5,
            "target_route": "/student/arena",
        }
    )

    if focus != "CODING_ENGLISH" and next_coding:
        cl = next_coding[0]
        pool.append(
            {
                "task_title": f"Mở rộng Coding: {cl['title']}",
                "task_detail": f"Nhánh {cl['track_name']} • Rèn tư duy thuật toán qua sơ đồ SVG và bài tập.",
                "estimated_minutes": 20,
                "target_route": f"/coding/lessons/{cl['slug']}",
            }
        )
    if focus != "CODING_ENGLISH" and next_english:
        el = next_english[0]
        pool.append(
            {
                "task_title": f"Luyện Tiếng Anh: {el['title']}",
                "task_detail": "Kết hợp nghe phát âm US/UK và luyện nói chấm từng từ.",
                "estimated_minutes": 20,
                "target_route": f"/english/lessons/{el['slug']}",
            }
        )

    tasks_per_day = 3 if days == 1 else 2
    items: list[dict[str, Any]] = []
    pool_idx = 0
    for day_num in range(1, days + 1):
        for _ in range(tasks_per_day):
            if pool_idx >= len(pool):
                items.append(
                    {
                        "day_number": day_num,
                        "task_title": f"Ôn củng cố SM-2 & phiên Pomodoro 25/5 (Ngày {day_num})",
                        "task_detail": "Ôn công thức đến hạn và hoàn thành 1 phiên tập trung sâu giữ vững nhịp học.",
                        "estimated_minutes": 25,
                        "target_route": "/student/focus",
                    }
                )
            else:
                chosen = dict(pool[pool_idx])
                chosen["day_number"] = day_num
                items.append(chosen)
                pool_idx += 1

    focus_titles = {
        "EXAM_PREP": f"Lộ trình Ôn thi Gấp {days} ngày (Lớp {grade})",
        "FIX_WEAKNESS": f"Kế hoạch Khắc phục Lỗ hổng {days} ngày (Lớp {grade})",
        "CODING_ENGLISH": f"Lộ trình Lập trình & Tiếng Anh {days} ngày",
        "BALANCED": f"Kế hoạch Học tập Cá nhân hóa {days} ngày (Lớp {grade})",
    }
    title = focus_titles.get(focus, focus_titles["BALANCED"])
    ml_pred = ctx.get("ml_prediction") or {}
    risk_txt = (
        f"mức dự báo ML {ml_pred.get('predicted_final_score', 0)}/10 ({ml_pred.get('risk_label_vi', '')})"
        if ml_pred
        else f"hồ sơ Lớp {grade} ({ctx['preferred_textbook']})"
    )
    summary_vi = (
        f"Pando đã thiết kế {len(items)} nhiệm vụ trong {days} ngày dựa trên {risk_txt}, "
        f"{ctx['unresolved_mistakes']} câu sai tồn đọng và {ctx['due_sm2']} thẻ SM-2 đến hạn."
    )
    return title, summary_vi, items


def _detect_plan_params(message: str, slots: dict[str, Any]) -> tuple[int, str]:
    plain = strip_vi_accents((message or "").lower())
    duration = int(slots["duration_days"]) if slots.get("duration_days") else 7
    if not slots.get("duration_days"):
        if any(k in plain for k in ("1 ngay", "hom nay", "buoi toi")):
            duration = 1
        elif any(k in plain for k in ("3 ngay", "on gap", "khan cap", "cap toc", "cuoi tuan")):
            duration = 3
        elif any(k in plain for k in ("7 ngay", "1 tuan", "tuan nay", "tuan toi")):
            duration = 7

    goal_focus = "BALANCED"
    if any(k in plain for k in ("on thi", "thi giua ky", "thi cuoi ky", "on gap", "cap toc")):
        goal_focus = "EXAM_PREP"
    elif any(k in plain for k in ("lo hong", "diem yeu", "cai thien", "hoc bu", "cau sai")):
        goal_focus = "FIX_WEAKNESS"
    elif any(k in plain for k in ("lap trinh", "coding", "python", "tieng anh", "ielts", "vstep")):
        goal_focus = "CODING_ENGLISH"
    return duration, goal_focus


def _polish_with_groq(
    user_message: str,
    intent_label_vi: str,
    grounded_draft: str,
    full_name: str,
    recent_history: list[dict[str, Any]],
) -> Optional[str]:
    """Tùy chọn nâng cấp văn phong tự nhiên bằng Groq LLM (< 4.0s) giữ nguyên 100% số liệu & công thức thật."""
    api_key = (settings.GROQ_API_KEY or "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return None

    system_prompt = (
        "Bạn là Pando — Gia sư AI chú gấu trúc thân thiện, khoa học của nền tảng STEM-EduAI V8.2. "
        f"Bạn đang trò chuyện với {full_name}. Ý định đã phân loại: {intent_label_vi}. "
        "NHIỆM VỤ: Viết lại câu trả lời thật tự nhiên, ngắn gọn (< 220 từ), dùng Markdown và giữ nguyên mọi công thức KaTeX ($...$ / $$...$$) cũng như bảng so sánh nếu có, "
        "tuyệt đối KHÔNG bịa đặt số liệu hay tính năng ngoài dữ liệu xác thực sau đây:\n\n"
        f"--- DỮ LIỆU XÁC THỰC TỪ HỆ THỐNG ---\n{grounded_draft[:2000]}\n--- HẾT ---"
    )
    messages = [{"role": "system", "content": system_prompt}]
    for item in recent_history[-4:]:
        messages.append({"role": item["role"], "content": str(item["content"])[:320]})
    messages.append({"role": "user", "content": user_message})

    try:
        with httpx.Client(timeout=4.0) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": messages,
                    "temperature": 0.35,
                    "max_tokens": 480,
                },
            )
            if resp.status_code == 200:
                text = resp.json()["choices"][0]["message"]["content"].strip()
                if text:
                    return text
    except Exception as exc:
        logger.warning("Pando AI Tutor fallback cục bộ do Groq: %s", exc)
    return None


TEACHER_INTENTS: frozenset[str] = frozenset(
    {
        "TEACHER_CLASS_ANALYTICS",
        "TEACHER_INTERVENTION_PLAN",
        "TEACHER_LESSON_EXAM_DRAFT",
        "TEACHER_ASSIGNMENT_TOOL",
    }
)

_NEGATION_FATIGUE_RAW_CUES: tuple[str, ...] = (
    "chán",
    "lười",
    "mệt",
    "nản",
    "ngán",
    "buồn ngủ",
    "mất tập trung",
    "áp lực",
    "động viên",
    "cổ vũ",
    "an ủi",
    "bỏ cuộc",
    "kiệt sức",
    "trì hoãn",
    "tự ti",
    "không muốn",
    "chẳng muốn",
    "chả muốn",
    "không học nổi",
    "học không vào",
)

_NEGATION_FATIGUE_PLAIN_CUES: tuple[str, ...] = (
    "khong muon",
    "ko muon",
    "k muon",
    "chang muon",
    "cha muon",
    "khong hoc noi",
    "hoc khong vao",
    "luoi",
    "buon ngu",
    "mat tap trung",
    "stress",
    "ap luc",
    "pomodoro",
    "dong vien",
    "co vu",
    "an ui",
    "ngu gat",
    "kiet suc",
    "burnout",
    "bo cuoc",
    "tri hoan",
    "tut mood",
    "tut nang luong",
    "tut hung",
    "ngan ngam",
    "kho nho",
    "quen sach",
)

_CODING_ENGLISH_PLAIN_CUES: tuple[str, ...] = (
    "python",
    "c++",
    "cpp",
    "java",
    "html",
    "css",
    "code",
    "coding",
    "lap trinh",
    "tieng anh",
    "english",
    "ielts",
    "toeic",
    "vstep",
    "cambridge",
    "luyen noi",
    "luyen viet",
    "speaking",
    "writing",
    "mat goc",
)

_LEARNING_AFFIRMATIVE_PLAIN_CUES: tuple[str, ...] = (
    "muon hoc",
    "hoc bai",
    "xem bai",
    "day tui",
    "day minh",
    "day em",
    "bat dau hoc",
    "vao hoc",
    "cho tui hoc",
    "cho minh hoc",
    "cho em hoc",
    "co bai gi",
    "bai giang",
    "tim bai",
    "on bai",
    "mo bai",
)


def _has_fatigue_or_negation(raw_message: str, plain_message: str) -> bool:
    """Kiểm tra chặt xem câu có tín hiệu phủ định muốn học / mệt mỏi / chán nản / cần động viên hay không."""
    low = (raw_message or "").lower()
    if any(c in low for c in _NEGATION_FATIGUE_RAW_CUES):
        return True
    if any(c in plain_message for c in _NEGATION_FATIGUE_PLAIN_CUES):
        return True
    # Bắt "chan" / "met" / "nan" / "ngan" không dấu theo ngữ cảnh để tránh nhầm "chân trời", "mét", "ngắn"
    if re.search(r"\b(?:chan|met|nan|ngan)\s+(?:hoc|qua|moi|roi|lam|ghe|nan|doi|mon|bai)\b", plain_message):
        return True
    if re.search(r"\b(?:hoc|mon|bai)\b.*\b(?:chan|nan|met)\s+(?:qua|roi|lam)\b", plain_message):
        return True
    return False


def disambiguate_intent_with_slots(
    message: str,
    intent_res: dict[str, Any],
    slots: dict[str, Any],
) -> dict[str, Any]:
    """
    Tầng Phân giải Ngữ nghĩa theo Slot (V8.4 — Slot-Aware + VN Slang Disambiguation):
    1. Chống nhầm `FOCUS_MOTIVATION` khi câu KHÔNG có tín hiệu mệt/chán/phủ định nhưng nêu rõ môn học hoặc muốn học.
    2. Bảo vệ câu độ tin cậy thấp (< 0.60) khi có `slots.subject_code` hoặc miền Lập trình/Tiếng Anh và ý định học rõ ràng.
    """
    from app.ai_engine import tutor_intent_trainer

    raw = (message or "").strip()
    norm = normalize_vietnamese_slang(raw)
    plain = strip_vi_accents(norm.lower())
    orig_intent = str(intent_res.get("intent") or "GREETING_META")
    conf = float(intent_res.get("confidence") or 0.0)
    subj_code = slots.get("subject_code")

    has_neg_fatigue = _has_fatigue_or_negation(norm, plain)
    is_coding_eng = bool(
        (subj_code and (subj_code.startswith("CODING_") or subj_code == "ENGLISH"))
        or any(k in plain for k in _CODING_ENGLISH_PLAIN_CUES)
    )
    has_learn_cue = any(k in plain for k in _LEARNING_AFFIRMATIVE_PLAIN_CUES) or bool(
        re.search(r"\b(?:hoc|on|day|xem|tim|bai|ngon\s+ngu)\b", plain)
    )

    new_intent: Optional[str] = None
    reason_vi = ""

    # Quy tắc 1: Chống bẫy phủ định nhầm FOCUS_MOTIVATION trên câu khẳng định muốn học
    if orig_intent == "FOCUS_MOTIVATION" and not has_neg_fatigue:
        if is_coding_eng:
            new_intent = "CODING_ENGLISH_COACH"
            reason_vi = "Không có tín hiệu mệt/phủ định, phát hiện môn Lập trình/Tiếng Anh"
        elif subj_code or has_learn_cue:
            new_intent = "LESSON_CONCEPT_QA"
            reason_vi = "Không có tín hiệu mệt/phủ định, phát hiện yêu cầu học môn STEM"

    # Quy tắc 2: Bảo vệ độ tin cậy thấp (< 0.60) khi có thực thể môn học hoặc tín hiệu Lập trình/Tiếng Anh
    elif (
        conf < 0.60
        and (subj_code or is_coding_eng)
        and not has_neg_fatigue
        and orig_intent not in TEACHER_INTENTS
        and orig_intent not in ("STUDY_PLAN_CREATE", "QUIZ_ME_PRACTICE", "COMPARE_DEEP_DIVE", "QUICK_ACTION_TOOL")
    ):
        if is_coding_eng and orig_intent != "CODING_ENGLISH_COACH":
            new_intent = "CODING_ENGLISH_COACH"
            reason_vi = "Độ tin cậy thấp (<60%), định tuyến theo thực thể Lập trình/Tiếng Anh"
        elif has_learn_cue and orig_intent != "LESSON_CONCEPT_QA":
            new_intent = "LESSON_CONCEPT_QA"
            reason_vi = "Độ tin cậy thấp (<60%), định tuyến theo thực thể môn học STEM"

    if not new_intent or new_intent == orig_intent:
        return intent_res

    meta = tutor_intent_trainer.INTENT_META_VI.get(new_intent, {"label_vi": new_intent})
    return {
        **intent_res,
        "intent": new_intent,
        "intent_label_vi": meta["label_vi"],
        "confidence": round(max(conf, 0.86), 4),
        "disambiguated_from": orig_intent,
        "disambiguation_reason": reason_vi,
    }


def _is_subject_launch_query(message: str, slots: dict[str, Any]) -> bool:
    """Phát hiện câu yêu cầu mở bài / bắt đầu học cả 1 môn STEM cụ thể (VD: 'tui muốn học toán', 'học vật lý lớp 10')."""
    if not slots.get("discipline_code"):
        return False
    plain = strip_vi_accents(normalize_vietnamese_slang((message or "").strip()).lower())
    specific_concept_cues = (
        "la gi",
        "cong thuc",
        "phat bieu",
        "giai thich",
        "quy tac",
        "dinh luat",
        "dinh ly",
        "co che",
        "phuong trinh",
        "thang do",
        "khai niem",
        "ban chat",
        "nguyen ly",
        "hien tuong",
        "bang chan tri",
        "do phuc tap",
        "tinh toan",
        "cach tinh",
    )
    launch_cues = (
        "muon hoc",
        "vao hoc",
        "bat dau hoc",
        "cho tui hoc",
        "cho minh hoc",
        "cho em hoc",
        "co bai gi",
        "co nhung bai nao",
        "xem bai",
        "danh sach bai",
        "day tui",
        "day minh",
        "day em",
        "bai giang",
        "mo bai",
        "can hoc",
    )
    if any(k in plain for k in launch_cues) and not any(c in plain for c in ("la gi", "cong thuc", "phat bieu", "giai thich")):
        return True
    words = plain.split()
    if len(words) <= 7 and not any(c in plain for c in specific_concept_cues):
        if re.search(r"\b(?:hoc|on|day|xem|mo|tim)\b", plain):
            return True
    return False


def _build_subject_launcher_payload(
    *,
    ctx: dict[str, Any],
    slots: dict[str, Any],
) -> Optional[dict[str, Any]]:
    """Truy vấn SQLite lấy 4 bài học 5E, 2 Phòng Lab Canvas & 2 Đề kiểm tra 2025 thật của đúng môn học."""
    disc_code = slots.get("discipline_code")
    if not disc_code:
        return None
    uid = int(ctx["user_id"])
    target_grade = int(slots.get("grade_level") or ctx.get("grade_level") or 10)
    subject_vi = slots.get("subject_label_vi") or disc_code

    lessons = BaseRepository.fetch_all(
        """
        SELECT l.lesson_id, l.title, t.grade_level, t.title AS topic_title,
               COALESCE(lp.is_completed, 0) AS is_completed
        FROM lessons l
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN disciplines d ON d.discipline_id = t.discipline_id
        LEFT JOIN lesson_progress lp ON lp.lesson_id = l.lesson_id AND lp.user_id = ?
        WHERE d.code = ?
        ORDER BY
            CASE WHEN t.grade_level = ? THEN 0 ELSE 1 END ASC,
            COALESCE(lp.is_completed, 0) ASC,
            ABS(COALESCE(t.grade_level, 10) - ?) ASC,
            l.lesson_id ASC
        LIMIT 4
        """,
        (uid, disc_code, target_grade, target_grade),
    )
    if not lessons:
        return None

    sims = BaseRepository.fetch_all(
        """
        SELECT sim.sim_id, sim.title
        FROM simulations sim
        JOIN lessons l ON l.lesson_id = sim.lesson_id
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN disciplines d ON d.discipline_id = t.discipline_id
        WHERE d.code = ?
        ORDER BY
            CASE WHEN t.grade_level = ? THEN 0 ELSE 1 END ASC,
            sim.sim_id ASC
        LIMIT 2
        """,
        (disc_code, target_grade),
    )
    quizzes = BaseRepository.fetch_all(
        """
        SELECT q.quiz_id, q.title, t.grade_level
        FROM quizzes q
        JOIN lessons l ON l.lesson_id = q.lesson_id
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN disciplines d ON d.discipline_id = t.discipline_id
        WHERE d.code = ?
        ORDER BY
            CASE WHEN t.grade_level = ? THEN 0 ELSE 1 END ASC,
            q.quiz_id ASC
        LIMIT 2
        """,
        (disc_code, target_grade),
    )

    lesson_lines = "\n".join(
        f"{i}. **{r['title']}** *(Lớp {r['grade_level']} · {'Đã hoàn thành' if r['is_completed'] else 'Chưa học — ưu tiên'})*"
        for i, r in enumerate(lessons, start=1)
    )
    sim_block = (
        "\n\n**Phòng Thí nghiệm Ảo Canvas 60 FPS liên kết:**\n"
        + "\n".join(f"- **{s['title']}**" for s in sims)
        if sims
        else ""
    )
    quiz_block = (
        "\n\n**Đề kiểm tra chuẩn 2025 luyện tập:**\n"
        + "\n".join(f"- **{q['title']}** *(Lớp {q['grade_level']})*" for q in quizzes)
        if quizzes
        else ""
    )

    grade_note = f" (ưu tiên Khối {target_grade})" if slots.get("grade_level") else f" (gợi ý theo Lớp {target_grade} của bạn)"
    draft = (
        f"### Tuyệt vời! Pando mở ngay lộ trình **{subject_vi}**{grade_note} cho {ctx['full_name']} nè!\n\n"
        f"**Bài học 5E gợi ý bắt đầu ngay:**\n{lesson_lines}"
        f"{sim_block}"
        f"{quiz_block}\n\n"
        "Bạn có thể bấm trực tiếp vào bài học bên dưới để vào học ngay, hoặc nhắn *\"Đố mình 1 câu "
        f"{subject_vi}\"* để khởi động Mini-Quiz (+10 XP)!"
    )

    links: list[dict[str, str]] = [
        {"label": f"Học ngay: {lessons[0]['title'][:32]}", "route": f"/lessons/{lessons[0]['lesson_id']}"},
    ]
    if sims:
        links.append({"label": f"Mở Lab: {sims[0]['title'][:28]}", "route": f"/simulations/{sims[0]['sim_id']}"})
    if quizzes:
        links.append({"label": f"Làm đề {subject_vi}", "route": "/quizzes"})
    else:
        links.append({"label": f"Xem đủ bài {subject_vi}", "route": "/curriculum"})

    return {
        "draft": draft,
        "action_links": links,
        "top_lesson_title": lessons[0]["title"],
    }


def _resolve_teacher_classroom(
    ctx: dict[str, Any],
    slots: dict[str, Any],
) -> Optional[dict[str, Any]]:
    """Chọn đúng lớp học thuộc quyền quản lý của giáo viên (khớp slots.class_code hoặc lớp chính đầu tiên)."""
    managed = ctx.get("managed_classrooms") or []
    if not managed:
        return None
    wanted = str(slots.get("class_code") or "").strip().upper()
    if wanted:
        for cls in managed:
            jc = str(cls.get("join_code") or "").upper()
            cname = strip_vi_accents(str(cls.get("name") or "")).upper()
            if wanted == jc or wanted in jc or wanted in cname:
                return cls
    return managed[0]


def _compute_classroom_bloom_weakness(member_ids: list[int]) -> list[dict[str, Any]]:
    """Tính tỷ lệ đúng theo 4 bậc Bloom thực tế trên các bài nộp của học sinh thuộc lớp."""
    if not member_ids:
        return []
    from app.services.pedagogy_service import PedagogyService

    ph = ",".join("?" for _ in member_ids)
    subs = BaseRepository.fetch_all(
        f"""
        SELECT submission_id, user_id, quiz_id, score, answers_json
        FROM quiz_submissions
        WHERE user_id IN ({ph})
        """,
        tuple(member_ids),
    )
    if not subs:
        return []
    stats = PedagogyService._compute_bloom_stats(subs)
    active_stats = [s for s in stats if int(s.get("total") or 0) > 0]
    active_stats.sort(key=lambda s: float(s.get("accuracy_pct") or 0.0))
    return active_stats


def _find_matching_content_links(
    message: str,
    slots: dict[str, Any],
    user_id: int,
) -> dict[str, Any]:
    """Tìm bài học 5E / đề kiểm tra / phòng Lab thật từ SQLite + Hybrid RAG để gắn vào nhiệm vụ giao lớp."""
    hits = rag_engine.retrieve(
        message,
        top_k=4,
        user_id=user_id,
        subject_code=slots.get("subject_code"),
    )
    lesson_id: Optional[int] = None
    sim_id: Optional[int] = None
    quiz_id: Optional[int] = None
    matched_title = ""

    for h in hits:
        st = h.get("source_type")
        sid = int(h["source_id"])
        if st == "LESSON" and lesson_id is None:
            lesson_id = sid
            matched_title = matched_title or h["title"]
        elif st == "SIMULATION" and sim_id is None:
            sim_id = sid
            matched_title = matched_title or h["title"]

    if lesson_id is not None:
        qrow = BaseRepository.fetch_one(
            "SELECT quiz_id, title FROM quizzes WHERE lesson_id = ? ORDER BY quiz_id ASC LIMIT 1",
            (lesson_id,),
        )
        if qrow:
            quiz_id = int(qrow["quiz_id"])
    else:
        disc_code = slots.get("discipline_code")
        if disc_code:
            lrow = BaseRepository.fetch_one(
                """
                SELECT l.lesson_id, l.title
                FROM lessons l
                JOIN topics t ON t.topic_id = l.topic_id
                JOIN disciplines d ON d.discipline_id = t.discipline_id
                WHERE d.code = ?
                ORDER BY l.lesson_id ASC
                LIMIT 1
                """,
                (disc_code,),
            )
            if lrow:
                lesson_id = int(lrow["lesson_id"])
                matched_title = matched_title or lrow["title"]
                qrow = BaseRepository.fetch_one(
                    "SELECT quiz_id FROM quizzes WHERE lesson_id = ? LIMIT 1",
                    (lesson_id,),
                )
                if qrow:
                    quiz_id = int(qrow["quiz_id"])

    if lesson_id is None:
        fallback_l = BaseRepository.fetch_one("SELECT lesson_id, title FROM lessons ORDER BY lesson_id ASC LIMIT 1")
        if fallback_l:
            lesson_id = int(fallback_l["lesson_id"])
            matched_title = matched_title or fallback_l["title"]

    return {
        "hits": hits,
        "linked_lesson_id": lesson_id,
        "linked_sim_id": sim_id,
        "linked_quiz_id": quiz_id,
        "matched_title": matched_title,
    }


def _build_teacher_5e_draft(
    *,
    topic_title: str,
    subject_vi: str,
    grade_level: int,
    hits: list[dict[str, Any]],
) -> dict[str, Any]:
    primary = hits[0] if hits else {}
    sim_hit = next((h for h in hits if h.get("source_type") == "SIMULATION"), None)
    formulas: list[str] = []
    for h in hits:
        if h.get("formulas"):
            formulas.extend(h["formulas"][:2])
            break
    formula_block = (
        "\n".join(f"$${f}$$" for f in formulas[:2])
        if formulas
        else f"*(Tích hợp công thức cốt lõi chủ đề {topic_title} trực tiếp trong phiếu học tập)*"
    )
    lab_line = (
        f"Thực hành trực quan trên Phòng Thí nghiệm Ảo **{sim_hit['title']}** (`{sim_hit['route']}`), thay đổi từng biến độc lập và ghi bảng đo 3 lần."
        if sim_hit
        else "Thực hành khám phá trên mô phỏng Canvas 2D tương ứng trong hệ thống STEM-EduAI, ghi nhận quan hệ định lượng giữa các đại lượng."
    )
    snippet = primary.get("snippet") or f"Hệ thống hóa khái niệm cốt lõi và ứng dụng thực tiễn của bài {topic_title}."
    title = f"Giáo án 5E (CV 3089): {topic_title} — {subject_vi} Lớp {grade_level}"
    content_md = (
        f"### {title}\n\n"
        f"- **Môn học / Khối lớp:** {subject_vi} · Lớp {grade_level} *(GDPT 2018 — Công văn 3089/BGDĐT)*\n"
        f"- **Mục tiêu YCCĐ:** Học sinh trình bày được bản chất khoa học, vận dụng công thức giải quyết tình huống thực tế và thực hiện đo đạc kiểm chứng.\n\n"
        "#### Tiến trình dạy học 5 Pha (45 phút)\n"
        f"1. **Gắn kết (Engage — 5p):** Nêu tình huống thực tiễn gắn với *{topic_title}* để kích thích tò mò và kiểm tra kiến thức nền.\n"
        f"2. **Khám phá (Explore — 12p):** {lab_line}\n"
        f"3. **Giải thích (Explain — 10p):** Tổng hợp kết quả thực nghiệm, chốt định luật/khái niệm: {snippet}\n\n"
        f"**Công thức trọng tâm (KaTeX):**\n{formula_block}\n\n"
        "4. **Áp dụng (Elaborate — 10p):** Học sinh giải 2 bài tập phân hóa (Thông hiểu → Vận dụng) và ghi chú Cornell vào hệ thống.\n"
        "5. **Đánh giá (Evaluate — 8p):** Làm nhanh 3 câu trắc nghiệm + 1 câu Đúng/Sai 4 ý chuẩn 2025; nạp 2 thẻ công thức vào hàng đợi SM-2."
    )
    return {
        "draft_type": "LESSON_5E",
        "title": title[:200],
        "subject_tag": subject_vi[:80],
        "grade_level": grade_level,
        "target_student_name": "",
        "content_markdown": content_md,
    }


def _build_teacher_exam_2025_draft(
    *,
    topic_title: str,
    subject_vi: str,
    grade_level: int,
    hits: list[dict[str, Any]],
) -> dict[str, Any]:
    primary = hits[0] if hits else {}
    formulas: list[str] = []
    for h in hits:
        if h.get("formulas"):
            formulas.extend(h["formulas"][:1])
            break
    formula_hint = f"\n\n**Công thức chuẩn kiểm tra (KaTeX):**\n$${formulas[0]}$$" if formulas else ""
    snippet = primary.get("snippet") or f"Nội dung trọng tâm chương {topic_title}."
    title = f"Ma trận Đề kiểm tra 2025 (3 Phần): {topic_title} — {subject_vi} Lớp {grade_level}"
    content_md = (
        f"### {title}\n\n"
        f"- **Chuẩn cấu trúc:** 3 Phần theo định hướng Bộ GD&ĐT 2025 · Quy đổi Thông tư 22 (thang 10.0 điểm)\n"
        f"- **Phạm vi kiến thức:** {topic_title} ({subject_vi} · Lớp {grade_level})\n\n"
        "| Phần thi | Dạng câu hỏi | Nhận biết | Thông hiểu | Vận dụng | Vận dụng cao | Điểm |\n"
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: |\n"
        "| **Phần I** | Trắc nghiệm nhiều lựa chọn (MCQ) | 5 câu | 4 câu | 2 câu | 1 câu | **3.0 đ** |\n"
        "| **Phần II** | Đúng / Sai chùm 4 ý *(0.10–0.25–0.50–1.00)* | 1 câu | 1 câu | 1 câu | 1 câu | **4.0 đ** |\n"
        "| **Phần III** | Trả lời ngắn / Tính toán số (`NUMERIC`) | 0 câu | 2 câu | 2 câu | 2 câu | **3.0 đ** |\n"
        "| **Tổng** | **22 lệnh hỏi chuẩn phân hóa** | **30%** | **30%** | **25%** | **15%** | **10.0 đ** |\n\n"
        f"**Gợi ý tình huống ra đề từ Hybrid RAG:** {snippet[:260]}{formula_hint}\n\n"
        "- **Mẹo phân hóa Phần II:** Thiết kế mệnh đề `(a), (b)` ở mức Nhận biết/Thông hiểu và `(c), (d)` kiểm tra điều kiện biên, đơn vị SI hoặc đồ thị thực nghiệm."
    )
    return {
        "draft_type": "EXAM_2025_MATRIX",
        "title": title[:200],
        "subject_tag": subject_vi[:80],
        "grade_level": grade_level,
        "target_student_name": "",
        "content_markdown": content_md,
    }


# =============================================================================
# V8.4: PHÂN TÁCH MIỀN CHUYÊN BIỆT, TRUY VẤN HỌC LIỆU THỰC & CHỐNG LẶP CÂU TRẢ LỜI
# =============================================================================

_CODING_DOMAIN_CUES: tuple[str, ...] = (
    "lap trinh",
    "coding",
    "python",
    "c++",
    "java",
    "html",
    "css",
    "ngon ngu c",
    "fix bug",
    "debug",
    "output code",
    "du doan output",
    "ngon ngu lap trinh",
    "lam web",
    "giao dien web",
    "trang web",
    "con tro",
    "thuat toan",
    "cu phap",
)

_ENGLISH_DOMAIN_CUES: tuple[str, ...] = (
    "tieng anh",
    "english",
    "ielts",
    "toeic",
    "vstep",
    "cambridge",
    "speaking",
    "writing",
    "luyen noi",
    "luyen viet",
    "phat am",
    "tu vung",
    "ngu phap",
    "ngoai ngu",
    "shadowing",
    "listening",
    "viet thu",
    "viet luan",
    "doc dien",
    "s v o",
)

_STUDY_METHOD_CUES: tuple[str, ...] = (
    "cach hoc",
    "phuong phap hoc",
    "bi quyet",
    "meo hoc",
    "hoc gioi",
    "hay quen",
    "nho cong thuc",
    "thuoc cong thuc",
    "nuoc rut",
    "so cau dung sai",
    "tri hoan",
    "bi ngop",
    "khong bi quen",
    "hoc sao cho",
    "lam sao hoc",
    "hoc mai khong",
    "khong lap lai loi",
)

_SUBJECT_TO_CODING_TRACK: dict[str, str] = {
    "CODING_PYTHON": "python",
    "CODING_C": "c",
    "CODING_CPP": "cpp",
    "CODING_JAVA": "java",
    "CODING_HTML_CSS": "html_css",
}


def detect_coach_domain(
    normalized_msg: str,
    slots: dict[str, Any],
    memory: Optional[dict[str, Any]] = None,
) -> str:
    """
    Phân tách tuyệt đối miền tư vấn cho `CODING_ENGLISH_COACH` (V8.4):
      - 'CODING_ONLY'  : chỉ hỏi Lập trình (tuyệt đối không nhồi English Studio).
      - 'ENGLISH_ONLY' : chỉ hỏi Tiếng Anh (tuyệt đối không nhồi Coding Academy).
      - 'BOTH'         : chỉ gộp cả 2 khi câu hỏi thực sự hỏi song song cả Lập trình và Tiếng Anh.
    """
    plain = strip_vi_accents((normalized_msg or "").lower())
    plain_padded = f" {re.sub(r'[^a-z0-9+]+', ' ', plain)} "
    subj_code = str(slots.get("subject_code") or "")

    has_coding = bool(
        subj_code.startswith("CODING_")
        or any(c in plain for c in _CODING_DOMAIN_CUES)
        or any(tok in plain_padded for tok in (" code ", " cpp ", " stl ", " oop "))
    )
    has_english = bool(
        subj_code == "ENGLISH"
        or any(c in plain for c in _ENGLISH_DOMAIN_CUES)
        or any(tok in plain_padded for tok in (" ipa ", " ket ", " pet "))
    )

    if has_coding and has_english:
        # Câu hỏi đặc thù về điều kiện học code ("học code có cần giỏi tiếng Anh không?", "dốt tiếng Anh học lập trình được không?")
        if re.search(
            r"(?:(?:co\s+)?can(?:\s+phai)?\s+(?:gioi\s+)?tieng\s+anh|(?:dot|yeu|khong\s+gioi|chua\s+gioi|kem)\s+tieng\s+anh).*(?:hoc\s+(?:code|lap\s+trinh)|lap\s+trinh|code)|(?:hoc\s+(?:code|lap\s+trinh)|lap\s+trinh).*(?:co\s+can(?:\s+phai)?\s+(?:gioi\s+)?tieng\s+anh|can\s+tieng\s+anh\s+khong|bao\s+nhieu\s+tu\s+vung)",
            plain,
        ):
            return "CODING_ONLY"
        return "BOTH"

    if has_coding:
        return "CODING_ONLY"
    if has_english:
        return "ENGLISH_ONLY"

    # Nếu câu nối tiếp không lặp lại từ "code"/"tiếng anh" (VD: "vậy học ngôn ngữ nào dễ nhất?"), đọc trí nhớ hội thoại
    if memory:
        last_subj = str(memory.get("last_subject_code") or "")
        last_topic_plain = strip_vi_accents(str(memory.get("last_topic") or "").lower())
        if last_subj.startswith("CODING_") or any(c in last_topic_plain for c in ("lap trinh", "code", "python", "c++", "java", "html", "css")):
            return "CODING_ONLY"
        if last_subj == "ENGLISH" or any(c in last_topic_plain for c in ("tieng anh", "english", "ielts", "toeic", "vstep")):
            return "ENGLISH_ONLY"

    if "ngon ngu" in plain:
        return "CODING_ONLY"
    return "BOTH"


def _is_study_method_query(plain_msg: str) -> bool:
    return any(c in plain_msg for c in _STUDY_METHOD_CUES)


def _fetch_coding_lessons_for_coach(
    uid: int,
    *,
    sub_track: Optional[str] = None,
    subject_code: Optional[str] = None,
    exclude_slugs: Optional[set[str]] = None,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Truy vấn trực tiếp SQLite `coding_lessons` + `coding_progress` (100% SQL `?`)."""
    excl = exclude_slugs or set()
    explicit_track = _SUBJECT_TO_CODING_TRACK.get(subject_code or "")
    target_track = explicit_track or (
        sub_track if sub_track in ("python", "c", "cpp", "java", "html_css") else None
    )

    def _query_track(track_slug: Optional[str], lim: int) -> list[dict[str, Any]]:
        if track_slug:
            rows = BaseRepository.fetch_all(
                """
                SELECT cl.lesson_id, cl.slug, cl.title, cl.level_code, cl.order_index,
                       cl.duration_min, cl.summary, cl.example_code, cl.common_pitfall,
                       cl.why_output, ct.slug AS track_slug, ct.name AS track_name,
                       COALESCE(cp.is_completed, 0) AS is_completed
                FROM coding_lessons cl
                JOIN coding_tracks ct ON ct.track_id = cl.track_id
                LEFT JOIN coding_progress cp ON cp.lesson_id = cl.lesson_id AND cp.user_id = ?
                WHERE ct.slug = ?
                ORDER BY COALESCE(cp.is_completed, 0) ASC, cl.order_index ASC, cl.lesson_id ASC
                LIMIT ?
                """,
                (uid, track_slug, lim + len(excl) + 2),
            )
        else:
            rows = BaseRepository.fetch_all(
                """
                SELECT cl.lesson_id, cl.slug, cl.title, cl.level_code, cl.order_index,
                       cl.duration_min, cl.summary, cl.example_code, cl.common_pitfall,
                       cl.why_output, ct.slug AS track_slug, ct.name AS track_name,
                       COALESCE(cp.is_completed, 0) AS is_completed
                FROM coding_lessons cl
                JOIN coding_tracks ct ON ct.track_id = cl.track_id
                LEFT JOIN coding_progress cp ON cp.lesson_id = cl.lesson_id AND cp.user_id = ?
                ORDER BY COALESCE(cp.is_completed, 0) ASC, cl.order_index ASC, ct.sort_order ASC
                LIMIT ?
                """,
                (uid, lim + len(excl) + 4),
            )
        filtered = [r for r in rows if r["slug"] not in excl]
        return (filtered if filtered else rows)[:lim]

    if target_track:
        return _query_track(target_track, limit)

    if sub_track == "beginner_compare":
        picks: list[dict[str, Any]] = []
        for tr in ("python", "html_css"):
            got = _query_track(tr, 1)
            if got:
                picks.append(got[0])
        return picks[:limit]

    # Mặc định ("general"): lấy top 1 bài chưa học ở 3 hướng tiêu biểu Python, HTML/CSS, C++
    picks = []
    for tr in ("python", "html_css", "cpp"):
        got = _query_track(tr, 1)
        if got:
            picks.append(got[0])
    if len(picks) < limit:
        seen = {p["slug"] for p in picks}
        for r in _query_track(None, limit + 2):
            if r["slug"] not in seen:
                picks.append(r)
                seen.add(r["slug"])
            if len(picks) >= limit:
                break
    return picks[:limit]


def _fetch_english_lessons_for_coach(
    uid: int,
    *,
    sub_track: Optional[str] = None,
    grade_level: int = 10,
    comm_level: str = "ZERO",
    exclude_slugs: Optional[set[str]] = None,
    limit: int = 3,
) -> list[dict[str, Any]]:
    """Truy vấn trực tiếp SQLite `english_lessons` + `english_progress` (100% SQL `?`)."""
    excl = exclude_slugs or set()
    st = (sub_track or "general").lower()

    def _pick(rows: list[dict[str, Any]], lim: int) -> list[dict[str, Any]]:
        filtered = [r for r in rows if r["slug"] not in excl]
        return (filtered if filtered else rows)[:lim]

    base_select = """
        SELECT el.lesson_id, el.slug, el.title, el.level_code, el.grade_number,
               el.cert_code, el.cefr_level, el.order_index, el.duration_min,
               el.summary, el.vocab_json, el.formula_json, el.common_mistakes_json,
               et.slug AS track_slug, et.name AS track_name,
               COALESCE(ep.is_completed, 0) AS is_completed
        FROM english_lessons el
        JOIN english_tracks et ON et.track_id = el.track_id
        LEFT JOIN english_progress ep ON ep.lesson_id = el.lesson_id AND ep.user_id = ?
    """

    if st == "zero":
        rows = BaseRepository.fetch_all(
            base_select
            + """
            WHERE et.slug = 'communication'
            ORDER BY CASE WHEN el.level_code = 'ZERO' THEN 0 ELSE 1 END ASC,
                     COALESCE(ep.is_completed, 0) ASC, el.order_index ASC, el.lesson_id ASC
            LIMIT ?
            """,
            (uid, limit + len(excl) + 3),
        )
        return _pick(rows, limit)

    if st in ("basic", "confident"):
        lvl = "CONFIDENT" if st == "confident" else "BASIC"
        rows = BaseRepository.fetch_all(
            base_select
            + """
            WHERE et.slug = 'communication'
            ORDER BY CASE WHEN el.level_code = ? THEN 0 ELSE 1 END ASC,
                     COALESCE(ep.is_completed, 0) ASC, el.order_index ASC
            LIMIT ?
            """,
            (uid, lvl, limit + len(excl) + 3),
        )
        return _pick(rows, limit)

    if st == "speaking":
        rows = BaseRepository.fetch_all(
            base_select
            + """
            WHERE et.slug = 'communication'
            ORDER BY CASE WHEN el.slug IN ('en-comm-00-zero-ipa-svo', 'en-comm-04-zero-linking-stress', 'en-comm-01-basic-daily-life') THEN 0 ELSE 1 END ASC,
                     COALESCE(ep.is_completed, 0) ASC, el.order_index ASC
            LIMIT ?
            """,
            (uid, limit + len(excl) + 3),
        )
        return _pick(rows, limit)

    if st == "writing":
        rows = BaseRepository.fetch_all(
            base_select
            + """
            WHERE et.slug = 'certificate'
            ORDER BY CASE WHEN el.slug IN ('en-cert-ielts-paraphrase-writing', 'en-cert-vstep-b1-b2-letter-essay', 'en-cert-06-vstep-b2-opinion-essay') THEN 0 ELSE 1 END ASC,
                     COALESCE(ep.is_completed, 0) ASC, el.order_index ASC
            LIMIT ?
            """,
            (uid, limit + len(excl) + 3),
        )
        return _pick(rows, limit)

    if st in ("ielts", "toeic", "vstep", "cambridge"):
        rows = BaseRepository.fetch_all(
            base_select
            + """
            WHERE el.cert_code = ?
            ORDER BY COALESCE(ep.is_completed, 0) ASC, el.order_index ASC
            LIMIT ?
            """,
            (uid, st.upper(), limit + len(excl) + 3),
        )
        return _pick(rows, limit)

    if st == "k12":
        rows = BaseRepository.fetch_all(
            base_select
            + """
            WHERE et.slug = 'k12'
            ORDER BY ABS(COALESCE(el.grade_number, 10) - ?) ASC,
                     COALESCE(ep.is_completed, 0) ASC, el.order_index ASC
            LIMIT ?
            """,
            (uid, int(grade_level), limit + len(excl) + 3),
        )
        return _pick(rows, limit)

    # Mặc định ("general"): lấy 1 bài Giao tiếp theo cấp hiện tại + 1 bài K12 đúng lớp + 1 bài Chứng chỉ
    picks: list[dict[str, Any]] = []
    comm_rows = BaseRepository.fetch_all(
        base_select
        + """
        WHERE et.slug = 'communication'
        ORDER BY CASE WHEN el.level_code = ? THEN 0 WHEN el.level_code = 'ZERO' THEN 1 ELSE 2 END ASC,
                 COALESCE(ep.is_completed, 0) ASC, el.order_index ASC
        LIMIT 3
        """,
        (uid, str(comm_level or "ZERO").upper()),
    )
    k12_rows = BaseRepository.fetch_all(
        base_select
        + """
        WHERE et.slug = 'k12'
        ORDER BY ABS(COALESCE(el.grade_number, 10) - ?) ASC, COALESCE(ep.is_completed, 0) ASC, el.order_index ASC
        LIMIT 3
        """,
        (uid, int(grade_level)),
    )
    cert_rows = BaseRepository.fetch_all(
        base_select
        + """
        WHERE et.slug = 'certificate'
        ORDER BY COALESCE(ep.is_completed, 0) ASC, el.order_index ASC
        LIMIT 3
        """,
        (uid,),
    )
    for bucket in (comm_rows, k12_rows, cert_rows):
        chosen = _pick(bucket, 1)
        if chosen:
            picks.append(chosen[0])
    return picks[:limit]


def _render_kb_template(template: str, vars_map: dict[str, Any]) -> str:
    """Thay thế an toàn các biến ngữ cảnh mà KHÔNG ảnh hưởng tới dấu ngoặc nhọn KaTeX/code."""
    out = template
    for key, val in vars_map.items():
        out = out.replace("{" + key + "}", str(val))
    return out


def _build_domain_coach_reply(
    *,
    normalized_msg: str,
    ctx: dict[str, Any],
    slots: dict[str, Any],
    memory: dict[str, Any],
) -> dict[str, Any]:
    """Xây dựng câu trả lời `CODING_ENGLISH_COACH` chuyên biệt theo miền + bài học thực SQLite (V8.4)."""
    uid = int(ctx["user_id"])
    name = ctx["full_name"]
    grade_level = int(slots.get("grade_level") or ctx.get("grade_level") or 10)
    prefs = ctx.get("english_prefs") or {}
    comm_lv = str(prefs.get("comm_level") or "ZERO")
    plain_msg = strip_vi_accents(normalized_msg.lower())

    domain = detect_coach_domain(normalized_msg, slots, memory)
    kb_match = tutor_conversational_kb.match_coaching_scenario(
        normalized_msg,
        domain=domain,
        min_score=0.24,
    )

    # Fallback có định hướng chặt trong đúng miền nếu điểm cosine dưới ngưỡng
    if kb_match:
        scenario = kb_match["scenario"]
    elif domain == "CODING_ONLY":
        subj = str(slots.get("subject_code") or "")
        fallback_id = {
            "CODING_PYTHON": "coding_python_roadmap",
            "CODING_HTML_CSS": "coding_html_css_web",
            "CODING_CPP": "coding_cpp_algorithms",
            "CODING_C": "coding_c_foundation",
            "CODING_JAVA": "coding_java_oop",
        }.get(subj, "coding_general_want_to_learn")
        scenario = tutor_conversational_kb.get_scenario_by_id(fallback_id) or tutor_conversational_kb.COACHING_SCENARIOS[1]
    elif domain == "ENGLISH_ONLY":
        fallback_id = "english_zero_beginner" if ("mat goc" in plain_msg or "tu dau" in plain_msg) else "english_general_want_to_learn"
        scenario = tutor_conversational_kb.get_scenario_by_id(fallback_id) or tutor_conversational_kb.COACHING_SCENARIOS[16]
    else:
        scenario = tutor_conversational_kb.get_scenario_by_id("both_coding_and_english_balance") or tutor_conversational_kb.COACHING_SCENARIOS[32]

    fmt_vars = {
        "name": name,
        "coding_done": ctx["coding_done"],
        "coding_total": ctx["coding_total"],
        "english_done": ctx["english_done"],
        "english_total": ctx["english_total"],
        "comm_level": comm_lv,
        "grade_level": grade_level,
    }
    body_md = _render_kb_template(scenario["body_md"], fmt_vars)
    followup_md = _render_kb_template(scenario["followup_prompt"], fmt_vars)
    sub_track = scenario.get("sub_track")
    action_links: list[dict[str, str]] = []

    if domain == "CODING_ONLY":
        lim = 2 if sub_track == "beginner_compare" else 3
        lessons = _fetch_coding_lessons_for_coach(
            uid,
            sub_track=sub_track,
            subject_code=slots.get("subject_code"),
            limit=lim,
        )
        lesson_lines = "\n".join(
            f"{i}. **[{ls['track_name']}] {ls['title']}** *({ls['level_code']} · {ls['duration_min']} phút · "
            f"{'Đã hoàn thành' if ls['is_completed'] else 'Chưa học — ưu tiên'})*"
            for i, ls in enumerate(lessons, start=1)
        )
        lessons_block = f"\n\n**Bài học thực tế gợi ý mở ngay trong Coding Academy:**\n{lesson_lines}" if lesson_lines else ""
        draft = f"### {scenario['title']}\n\n{body_md}{lessons_block}\n\n{followup_md}"

        for ls in lessons[:2]:
            action_links.append(
                {
                    "label": f"Mở bài {ls['track_name']}: {ls['title'][:24]}",
                    "route": f"/coding/lessons/{ls['slug']}",
                }
            )
        action_links.append({"label": "Mở Coding Academy", "route": "/coding"})

    elif domain == "ENGLISH_ONLY":
        lim = 2 if sub_track in ("zero", "speaking", "writing", "ielts", "toeic", "vstep", "cambridge") else 3
        lessons = _fetch_english_lessons_for_coach(
            uid,
            sub_track=sub_track,
            grade_level=grade_level,
            comm_level=comm_lv,
            limit=lim,
        )
        lesson_lines = "\n".join(
            f"{i}. **[{ls['cefr_level']}] {ls['title']}** *({ls['duration_min']} phút · "
            f"{'Đã hoàn thành' if ls['is_completed'] else 'Chưa học — ưu tiên'})*"
            for i, ls in enumerate(lessons, start=1)
        )
        lessons_block = f"\n\n**Bài học thực tế gợi ý mở ngay trong English Studio:**\n{lesson_lines}" if lesson_lines else ""
        draft = f"### {scenario['title']}\n\n{body_md}{lessons_block}\n\n{followup_md}"

        for ls in lessons[:2]:
            action_links.append(
                {
                    "label": f"Mở bài: {ls['title'][:28]}",
                    "route": f"/english/lessons/{ls['slug']}",
                }
            )
        studio_label = (
            "Mở Phòng Luyện Nói (English Studio)"
            if sub_track in ("zero", "speaking", "basic")
            else ("Mở Phòng Luyện Viết AI (English Studio)" if sub_track == "writing" else "Mở English Studio")
        )
        action_links.append({"label": studio_label, "route": "/english"})

    else:
        c_lessons = _fetch_coding_lessons_for_coach(uid, sub_track="beginner_compare", limit=1)
        e_lessons = _fetch_english_lessons_for_coach(uid, sub_track="zero", grade_level=grade_level, comm_level=comm_lv, limit=1)
        picks_md: list[str] = []
        if c_lessons:
            cl = c_lessons[0]
            picks_md.append(f"- **Coding Academy ({cl['track_name']}):** {cl['title']} *({cl['duration_min']} phút)*")
            action_links.append({"label": f"Mở bài {cl['track_name']}", "route": f"/coding/lessons/{cl['slug']}"})
        if e_lessons:
            el = e_lessons[0]
            picks_md.append(f"- **English Studio ({el['cefr_level']}):** {el['title']} *({el['duration_min']} phút)*")
        picks_block = ("\n\n**Bài học gợi ý khởi động ngay:**\n" + "\n".join(picks_md)) if picks_md else ""
        draft = f"### {scenario['title']}\n\n{body_md}{picks_block}\n\n{followup_md}"
        action_links.append({"label": "Mở Coding Academy", "route": "/coding"})
        action_links.append({"label": "Mở English Studio", "route": "/english"})

    return {
        "draft": draft,
        "action_links": action_links,
        "domain": domain,
        "scenario_id": scenario["id"],
        "sub_track": sub_track,
    }


def _compute_text_similarity(text_a: str, text_b: str) -> float:
    """Tính độ tương đồng văn bản (kết hợp Jaccard từ + SequenceMatcher) để chống lặp câu trả lời."""
    def _clean(t: str) -> str:
        s = strip_vi_accents((t or "").lower())
        s = re.sub(r"[#*`|>_~\[\]()\-.,!?:;\"']", " ", s)
        return re.sub(r"\s+", " ", s).strip()

    ca = _clean(text_a)
    cb = _clean(text_b)
    if not ca or not cb:
        return 0.0
    words_a = set(ca.split())
    words_b = set(cb.split())
    union = words_a | words_b
    jaccard = (len(words_a & words_b) / len(union)) if union else 0.0
    seq_ratio = difflib.SequenceMatcher(None, ca[:1200], cb[:1200]).ratio()
    return round(max(jaccard, seq_ratio), 4)


def _extract_mentioned_slugs(messages: list[dict[str, Any]]) -> set[str]:
    slugs: set[str] = set()
    for m in messages:
        for lnk in m.get("action_links") or []:
            rt = str(lnk.get("route") or "")
            if "/lessons/" in rt:
                slugs.add(rt.rsplit("/", 1)[-1])
    return slugs


def apply_anti_repetition_guard(
    *,
    draft: str,
    action_links: list[dict[str, str]],
    intent: str,
    ctx: dict[str, Any],
    slots: dict[str, Any],
    recent_history: list[dict[str, Any]],
    coach_domain: Optional[str] = None,
    coach_sub_track: Optional[str] = None,
    rbac_guarded: bool = False,
    similarity_threshold: float = 0.72,
) -> tuple[str, list[dict[str, str]], bool, float]:
    """
    Bộ Chống Lặp Câu Trả lời (Anti-Repetition Guard — V8.4):
    - So sánh `draft` dự kiến với 2 tin nhắn `assistant` gần nhất của chính `current_user`.
    - Nếu similarity >= 0.72 -> tự chuyển sang **Chế độ Đào sâu (Deepen Mode)**:
      không lặp mở đầu cũ, kéo thẳng bước thực hành kế tiếp / ví dụ code / từ vựng / câu sai thật từ SQLite.
    """
    if rbac_guarded or intent == "QUIZ_ME_PRACTICE" or intent in TEACHER_INTENTS:
        return draft, action_links, False, 0.0

    prev_assistant = [m for m in (recent_history or []) if m.get("role") == "assistant"][-2:]
    if not prev_assistant:
        return draft, action_links, False, 0.0

    max_sim = max(_compute_text_similarity(draft, str(m.get("content") or "")) for m in prev_assistant)
    if max_sim < similarity_threshold:
        return draft, action_links, False, max_sim

    uid = int(ctx["user_id"])
    name = ctx["full_name"]
    mentioned_slugs = _extract_mentioned_slugs(prev_assistant)
    turn_idx = len([m for m in (recent_history or []) if m.get("role") == "assistant"])

    # 1. Đào sâu miền Lập trình (CODING_ONLY): kéo bài tiếp theo + đoạn code mẫu & bẫy hay gặp từ SQLite
    if intent == "CODING_ENGLISH_COACH" and coach_domain == "CODING_ONLY":
        next_lessons = _fetch_coding_lessons_for_coach(
            uid,
            sub_track=coach_sub_track,
            subject_code=slots.get("subject_code"),
            exclude_slugs=mentioned_slugs,
            limit=2,
        )
        if next_lessons:
            ls = next_lessons[0]
            code_snip = "\n".join(str(ls.get("example_code") or "").strip().splitlines()[:8])
            lang_tag = "html" if ls["track_slug"] == "html_css" else ("cpp" if ls["track_slug"] == "cpp" else ls["track_slug"])
            pitfall = str(ls.get("common_pitfall") or "Kiểm tra kỹ dấu chấm phẩy/thụt lề và giá trị biến ở từng bước chạy.")
            deep_draft = (
                f"### Bước thực hành tiếp theo ({ls['track_name']}): {ls['title']}\n\n"
                f"Để không lặp lại phần định hướng vừa trao đổi, Pando chuyển thẳng vào **ví dụ chạy thật từ bài kế tiếp** cho {name}:\n\n"
                f"**Tóm tắt mục tiêu bài ({ls['duration_min']} phút · `{ls['level_code']}`):** {ls['summary']}\n\n"
                f"**Đoạn mã mẫu trực tiếp từ học liệu:**\n"
                f"```{lang_tag}\n{code_snip}\n```\n\n"
                f"**Lỗi kinh điển cần tránh:** {pitfall}\n\n"
                "Thử đoán nhanh kết quả chạy của đoạn mã trên trước khi bấm mở bài để đối chiếu từng bước nhé! "
                "Bạn muốn Pando mở thẳng bài này hay chuyển sang ngôn ngữ khác?"
            )
            deep_links = [
                {"label": f"Thực hành: {ls['title'][:26]}", "route": f"/coding/lessons/{ls['slug']}"},
                {"label": "Mở Coding Academy", "route": "/coding"},
            ]
            if len(next_lessons) > 1:
                ls2 = next_lessons[1]
                deep_links.insert(1, {"label": f"Bài tiếp: {ls2['title'][:24]}", "route": f"/coding/lessons/{ls2['slug']}"})
            return deep_draft, deep_links[:3], True, max_sim

    # 2. Đào sâu miền Tiếng Anh (ENGLISH_ONLY): kéo bài tiếp theo + từ vựng IPA / lỗi hay gặp thật từ SQLite
    if intent == "CODING_ENGLISH_COACH" and coach_domain == "ENGLISH_ONLY":
        prefs = ctx.get("english_prefs") or {}
        next_en = _fetch_english_lessons_for_coach(
            uid,
            sub_track=coach_sub_track,
            grade_level=int(slots.get("grade_level") or ctx.get("grade_level") or 10),
            comm_level=str(prefs.get("comm_level") or "ZERO"),
            exclude_slugs=mentioned_slugs,
            limit=2,
        )
        if next_en:
            ls = next_en[0]
            vocab_items: list[dict[str, Any]] = []
            try:
                vocab_items = json.loads(ls.get("vocab_json") or "[]")[:3]
            except Exception:
                vocab_items = []
            vocab_md = (
                "\n".join(
                    f"- **{v.get('word', '')}** `{v.get('ipa', '')}` — {v.get('meaning_vi') or v.get('meaning') or ''}"
                    for v in vocab_items
                    if isinstance(v, dict) and v.get("word")
                )
                if vocab_items
                else f"- Trọng tâm bài học: {ls['summary']}"
            )
            deep_draft = (
                f"### Thực hành ngay bài kế tiếp ({ls['cefr_level']}): {ls['title']}\n\n"
                f"Thay vì nhắc lại lộ trình tổng quan trước đó, hãy bắt tay ngay vào **3 mục thực hành cốt lõi** của bài này:\n"
                f"{vocab_md}\n\n"
                f"**Thử thách nhanh 60 giây cho {name}:** Đọc to từng từ/cụm trên 2 lần, giữ rõ âm cuối, rồi thử đặt 1 câu ngắn mô tả hoạt động hôm nay của bạn.\n\n"
                "Bạn muốn mở thẳng bài học này hay luyện đọc chấm phát âm ngay trong **English Studio**?"
            )
            deep_links = [
                {"label": f"Học bài: {ls['title'][:26]}", "route": f"/english/lessons/{ls['slug']}"},
                {"label": "Mở English Studio", "route": "/english"},
            ]
            if len(next_en) > 1:
                ls2 = next_en[1]
                deep_links.insert(1, {"label": f"Bài tiếp: {ls2['title'][:24]}", "route": f"/english/lessons/{ls2['slug']}"})
            return deep_draft, deep_links[:3], True, max_sim

    # 3. Đào sâu nhánh FOCUS_MOTIVATION (giữ nguyên mood encourage & route /student/focus, đổi hoàn toàn chiến thuật thực hành)
    if intent == "FOCUS_MOTIVATION":
        mins = int(slots.get("focus_minutes") or 15)
        due_sm2 = int(ctx.get("due_sm2") or 0)
        mistakes_cnt = int(ctx.get("unresolved_mistakes") or 0)
        next_lesson = BaseRepository.fetch_one(
            """
            SELECT l.lesson_id, l.title, d.name AS disc_name
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN disciplines d ON d.discipline_id = t.discipline_id
            LEFT JOIN lesson_progress lp ON lp.lesson_id = l.lesson_id AND lp.user_id = ?
            WHERE COALESCE(lp.is_completed, 0) = 0
            ORDER BY ABS(COALESCE(t.grade_level, 10) - ?) ASC, l.lesson_id ASC
            LIMIT 1 OFFSET ?
            """,
            (uid, int(ctx.get("grade_level") or 10), turn_idx % 4),
        )
        micro_target = (
            f"đọc đúng phần mở đầu bài **{next_lesson['title']}** ({next_lesson['disc_name']})"
            if next_lesson
            else "ôn nhẹ 3 thẻ công thức SM-2 ngắn nhất"
        )
        variants = [
            (
                f"### Thử đổi chiến thuật khởi động siêu nhẹ cho {name} (Phiên {mins} phút)\n\n"
                f"Nếu vẫn thấy nặng đầu, mình bỏ qua mục tiêu dài và thử **Kỹ thuật 5-Phút Khởi Động**:\n"
                f"- **Mục tiêu duy nhất ngay bây giờ:** {micro_target} (hiện còn **{mistakes_cnt}** câu sai và **{due_sm2}** thẻ SM-2 đến hạn).\n"
                "- **Cam kết nhỏ:** Chỉ cần bấm đồng hồ chạy đúng 5 phút đầu — hết 5 phút nếu vẫn muốn nghỉ thì dừng ngay không áp lực.\n\n"
                "Bạn muốn Pando bật ngay đồng hồ Pomodoro hay đố vui 1 câu dễ để đổi không khí?"
            ),
            (
                f"### Kỹ thuật Active Recall ngắn gọn giúp {name} lấy lại hứng thú\n\n"
                "Khi chán đọc sách dài, não thường thích **tương tác nhanh kiểu trả lời đố** hơn:\n"
                f"1. Đặt phiên **Pomodoro {mins} phút** và chọn đúng **1 việc nhỏ**: {micro_target}.\n"
                "2. Tắt thông báo điện thoại trong 15 phút và tự ghi ra giấy 2 ý chính sau khi xem xong.\n"
                "3. Hoàn thành xong là nhận ngay **+20 XP** và giữ chuỗi học tập của bạn.\n\n"
                "Thử nhắn *\"Đố mình 1 câu dễ\"* hoặc bấm mở **Phòng Tập trung Pomodoro** ngay bên dưới nhé!"
            ),
        ]
        deep_draft = variants[turn_idx % len(variants)]
        deep_links = list(action_links)
        if not any(lnk["route"] == "/student/focus" for lnk in deep_links):
            deep_links.insert(0, {"label": "Vào Phòng Tập trung Pomodoro", "route": "/student/focus"})
        if next_lesson:
            deep_links.append({"label": f"Mở nhanh: {next_lesson['title'][:24]}", "route": f"/lessons/{next_lesson['lesson_id']}"})
        return deep_draft, deep_links[:3], True, max_sim

    # 4. Đào sâu các nhánh STEM / bài học / tư vấn khác: lấy bài học chưa hoàn thành kế tiếp từ SQLite
    disc_code = slots.get("discipline_code")
    if disc_code:
        next_stem = BaseRepository.fetch_all(
            """
            SELECT l.lesson_id, l.title, t.grade_level, l.yccd_text, l.engage_prompt
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN disciplines d ON d.discipline_id = t.discipline_id
            LEFT JOIN lesson_progress lp ON lp.lesson_id = l.lesson_id AND lp.user_id = ?
            WHERE d.code = ?
            ORDER BY COALESCE(lp.is_completed, 0) ASC, l.lesson_id ASC
            LIMIT 4
            """,
            (uid, disc_code),
        )
        unseen = [r for r in next_stem if str(r["lesson_id"]) not in mentioned_slugs]
        pick = (unseen or next_stem)[0] if next_stem else None
        if pick:
            focus_desc = str(pick.get("yccd_text") or pick.get("engage_prompt") or "Vận dụng kiến thức cốt lõi gắn với thí nghiệm trực quan.").strip()
            deep_draft = (
                f"### Đào sâu thực hành: {pick['title']} *(Lớp {pick['grade_level']})*\n\n"
                f"Để đi tiếp thay vì lặp lại danh sách cũ, bạn có thể thử ngay bài kế tiếp này:\n"
                f"- **Trọng tâm bài:** {focus_desc[:220]}\n"
                "- **Bước tiếp theo hiệu quả nhất:** Đọc nhanh công thức lõi → thử trả lời 1 câu Mini-Quiz kiểm tra độ hiểu → lưu thẻ SM-2 nếu thấy hay nhầm.\n\n"
                "Bạn muốn Pando ra ngay **1 câu Mini-Quiz** cho chủ đề này hay mở thẳng bài học bên dưới?"
            )
            deep_links = [{"label": f"Học bài: {pick['title'][:28]}", "route": f"/lessons/{pick['lesson_id']}"}] + action_links
            return deep_draft, deep_links[:3], True, max_sim

    # Fallback đào sâu chung giữ nguyên toàn bộ action_links cốt lõi
    deep_draft = (
        f"### Gợi ý bước hành động cụ thể tiếp theo cho {name}\n\n"
        f"Để không lặp lại phần giải thích trước đó, bạn có thể chọn ngay **1 trong 3 thao tác thực chiến** sau:\n"
        f"1. **Kiểm tra nhanh bằng Mini-Quiz (+10 XP):** Nhắn *\"Đố mình 1 câu\"* kèm tên môn bạn muốn thử sức.\n"
        f"2. **Chuyển sang thực hành trực tiếp:** Hiện bạn có **{ctx['unresolved_mistakes']} câu sai tồn đọng** và **{ctx['due_sm2']} thẻ SM-2 đến hạn** có thể xử lý ngay trong 5 phút.\n"
        "3. **Hỏi sâu hơn một khía cạnh cụ thể:** Nêu rõ 1 bài tập, công thức hoặc lỗi bạn đang vướng để Pando phân tích từng bước.\n\n"
        "Bạn muốn mình bắt đầu từ hướng nào ngay lúc này?"
    )
    return deep_draft, action_links[:3], True, max_sim


def synthesize_tutor_reply(
    *,
    message: str,
    current_route: str,
    context_title: str,
    ctx: dict[str, Any],
    intent_res: dict[str, Any],
    slots: dict[str, Any],
    memory: dict[str, Any],
    plan_creator_fn: Callable[[int, str], dict[str, Any]],
    recent_history: list[dict[str, Any]],
    current_user: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    """Xử lý toàn diện 16 ý định Dual-Role (12 Học sinh + 4 Giáo viên Copilot) kèm Chuẩn hóa VN V8.4, Chuyên biệt miền & Chống lặp."""
    intent = intent_res["intent"]
    intent_label_vi = intent_res["intent_label_vi"]
    name = ctx["full_name"]
    role = ctx["role"]
    normalized_msg = normalize_vietnamese_slang((message or "").strip())
    plain_msg = strip_vi_accents(normalized_msg.lower())
    actor_user = current_user or {
        "user_id": ctx["user_id"],
        "username": ctx["username"],
        "full_name": name,
        "role": role,
    }

    action_links: list[dict[str, str]] = []
    citations: list[dict[str, Any]] = []
    tool_cards: list[dict[str, Any]] = []
    interactive_quiz: Optional[dict[str, Any]] = None
    teacher_draft_preview: Optional[dict[str, Any]] = None
    quick_assignment_payload: Optional[dict[str, Any]] = None
    generated_plan_id: Optional[int] = None
    rbac_guarded = False
    pando_mood = "focus" if role in ("TEACHER", "ADMIN") else "wave"
    memory_used = False
    coach_domain: Optional[str] = None
    coach_scenario_id: Optional[str] = None
    coach_sub_track: Optional[str] = None
    draft = ""

    effective_subject = slots.get("subject_code") or (
        memory.get("last_subject_code") if slots.get("is_followup_pronoun") else None
    )

    # 0. AI RBAC GUARD — CHẶN TUYỆT ĐỐI HỌC SINH TRUY VẤN DỮ LIỆU LỚP / ĐIỂM / RỦI RO CỦA BẠN KHÁC
    if role == "STUDENT" and intent in TEACHER_INTENTS:
        rbac_guarded = True
        pando_mood = "encourage"
        draft = (
            "### Bảo vệ Quyền riêng tư & Phạm vi Vai trò (AI RBAC Guard)\n\n"
            f"Chào {name}, vì quy định **bảo mật dữ liệu học tập và quyền riêng tư cá nhân**, "
            "các chức năng xem bảng điểm cả lớp, phân tích xếp loại Thông tư 22 hay hồ sơ cảnh báo ML của học sinh khác "
            "chỉ dành cho tài khoản **Giáo viên phụ trách lớp** hoặc **Quản trị viên**.\n\n"
            "Mình luôn sẵn sàng hỗ trợ **riêng cho tiến độ của bạn** ngay tại đây:\n"
            "- Hỏi *\"Hôm nay mình cần làm gì?\"* để xem nhắc nhở & tiến độ cá nhân.\n"
            "- Hỏi *\"Lập kế hoạch học 3 ngày\"* hoặc *\"Đố mình 1 câu Vật lý\"* để luyện tập ngay!\n"
            "- Mở **Học bạ & Chứng nhận** để xem điểm Thông tư 22 của chính bạn."
        )
        action_links.append({"label": "Về Góc học tập của tôi", "route": "/student/home"})
        action_links.append({"label": "Xem Học bạ cá nhân", "route": "/student/portfolio"})
        action_links.append({"label": "Mở Sổ tay câu sai", "route": "/student/mistakes"})

    # 13. TEACHER COPILOT — PHÂN TÍCH LỚP HỌC, PHỔ ĐIỂM TT22 & CẢNH BÁO ML
    elif intent == "TEACHER_CLASS_ANALYTICS":
        pando_mood = "focus"
        cls = _resolve_teacher_classroom(ctx, slots)
        if not cls:
            draft = (
                f"### Báo cáo Lớp học STEM cho {name}\n\n"
                "Hiện tài khoản của bạn chưa quản lý lớp học nào trong hệ thống. "
                "Hãy vào mục **Lớp học STEM** để tạo lớp mới và chia sẻ mã mời cho học sinh tham gia nhé!"
            )
            action_links.append({"label": "Tạo Lớp học STEM", "route": "/classrooms"})
        else:
            from app.services.ml_service import MLService
            from app.services.tt22_grading_service import TT22GradingService

            gb = TT22GradingService.get_classroom_gradebook(int(cls["class_id"]), 1, actor_user)
            summary = gb.get("summary") or {}
            rc = summary.get("rank_counts") or {}
            rows = gb.get("rows") or []
            member_ids = [int(r["user_id"]) for r in rows]
            avg_dtb = summary.get("class_avg_dtb")

            ml_by_uid = {int(s["user_id"]): s for s in MLService.predict_all_students()}
            cls_ml = [ml_by_uid[mid] for mid in member_ids if mid in ml_by_uid]
            cls_hr = [s for s in cls_ml if s.get("risk_level") == "HIGH_RISK"]
            cls_mr = [s for s in cls_ml if s.get("risk_level") == "MEDIUM_RISK"]
            cls_lr = [s for s in cls_ml if s.get("risk_level") == "LOW_RISK"]

            bloom_stats = _compute_classroom_bloom_weakness(member_ids)
            if bloom_stats:
                weak_b = bloom_stats[0]
                bloom_line = (
                    f"- **Nhóm lỗi Bloom cần chú ý nhất:** Bậc **{weak_b['label']}** "
                    f"(tỷ lệ đúng toàn lớp đạt **{weak_b['accuracy_pct']}%**, {weak_b['correct']}/{weak_b['total']} lượt)."
                )
            else:
                bloom_line = "- **Nhóm lỗi Bloom:** Chưa đủ bài nộp kiểm tra để thống kê chi tiết 4 bậc Bloom."

            if cls_hr:
                hr_lines = []
                for s in sorted(cls_hr, key=lambda x: float(x.get("predicted_final_score", 0)))[:4]:
                    neg_f = next(
                        (
                            f for f in (s.get("feature_contributions") or [])
                            if float(f.get("delta_score", f.get("score_delta", 0)) or 0) < 0
                        ),
                        None,
                    )
                    shap_note = (
                        f"yếu tố kéo giảm mạnh: *{neg_f['label_vi']}*"
                        if neg_f
                        else "tồn đọng nhiều câu sai & độ chuyên cần thấp"
                    )
                    hr_lines.append(
                        f"- **{s['full_name']}** (`{s['username']}`): dự báo **{s.get('predicted_final_score', 0)}/10** "
                        f"(`HIGH_RISK`) — {shap_note}."
                    )
                hr_block = "\n".join(hr_lines)
            else:
                hr_block = "- Hiện chưa ghi nhận học sinh nào ở mức cảnh báo đỏ `HIGH_RISK` trong lớp này."

            report_title = f"Báo cáo Lớp {cls['join_code']} ({cls['name']}) — TT22 & ML"
            draft = (
                f"### Phân tích Lớp {cls['name']} (`{cls['join_code']}` · Khối {cls.get('grade_level', 10)})\n\n"
                f"- **Sĩ số:** **{summary.get('student_count', len(rows))} học sinh** · "
                f"**ĐTBmhk HK1 toàn lớp:** **{avg_dtb if avg_dtb is not None else 'Chưa đủ cột'}** · "
                f"**Phân tầng ML:** `{len(cls_hr)} HIGH_RISK` · `{len(cls_mr)} MEDIUM_RISK` · `{len(cls_lr)} LOW_RISK`\n"
                f"{bloom_line}\n\n"
                "| Xếp loại Thông tư 22 | Tốt | Khá | Đạt | Chưa đạt | Chưa có điểm |\n"
                "| :--- | :---: | :---: | :---: | :---: | :---: |\n"
                f"| **Số lượng học sinh** | **{rc.get('TOT', 0)}** | **{rc.get('KHA', 0)}** | **{rc.get('DAT', 0)}** | **{rc.get('CHUA_DAT', 0)}** | {rc.get('CHUA_CO', 0)} |\n\n"
                f"**Cảnh báo sớm ML (`HIGH_RISK`) cần ưu tiên kèm cặp:**\n{hr_block}\n\n"
                "Bạn có thể hỏi tiếp *\"Lập kế hoạch kèm cặp cho [tên học sinh]\"* hoặc lưu báo cáo này vào **Kho Bản nháp**!"
            )
            teacher_draft_preview = {
                "draft_type": "CLASS_REPORT",
                "title": report_title[:200],
                "subject_tag": str(cls.get("discipline_name") or "STEM")[:80],
                "grade_level": int(cls.get("grade_level") or 10),
                "target_student_name": "",
                "content_markdown": draft,
            }
            action_links.append({"label": f"Mở lớp {cls['join_code']}", "route": f"/classrooms/{cls['class_id']}"})
            action_links.append({"label": "Mở Dashboard Sư phạm", "route": "/teacher/dashboard"})
            action_links.append({"label": "Xem Phòng Lab AI", "route": "/ai-lab"})

    # 14. TEACHER COPILOT — KẾ HOẠCH KÈM CẶP 1-1 CÁ NHÂN HÓA CHO HỌC SINH YẾU
    elif intent == "TEACHER_INTERVENTION_PLAN":
        pando_mood = "focus"
        managed = ctx.get("managed_classrooms") or []
        if not managed:
            draft = (
                "Hiện tài khoản chưa có lớp học nào được gắn học sinh để trích xuất hồ sơ kèm cặp 1-1. "
                "Hãy vào **Lớp học STEM** để quản lý danh sách lớp trước nhé!"
            )
            action_links.append({"label": "Mở Lớp học STEM", "route": "/classrooms"})
        else:
            from app.services.ml_service import MLService
            from app.services.tt22_grading_service import TT22GradingService

            ml_by_uid = {int(s["user_id"]): s for s in MLService.predict_all_students()}
            roster: list[dict[str, Any]] = []
            seen_u: set[int] = set()
            target_cls_map: dict[int, dict[str, Any]] = {}
            for cls_item in managed:
                gb = TT22GradingService.get_classroom_gradebook(int(cls_item["class_id"]), 1, actor_user)
                for row in gb.get("rows") or []:
                    suid = int(row["user_id"])
                    if suid in seen_u:
                        continue
                    seen_u.add(suid)
                    ml_info = ml_by_uid.get(suid) or {}
                    roster.append(
                        {
                            "user_id": suid,
                            "username": row["username"],
                            "full_name": row["full_name"],
                            "grade_level": int(row.get("grade_level") or cls_item.get("grade_level") or 10),
                            "dtb_mhk": row.get("dtb_mhk"),
                            "rank_code": row.get("rank_code") or "CHUA_CO",
                            "rank_label": row.get("rank_label") or "Chưa có điểm",
                            "predicted_final_score": float(ml_info.get("predicted_final_score", 6.0)),
                            "risk_level": ml_info.get("risk_level", "MEDIUM_RISK"),
                            "class_id": int(cls_item["class_id"]),
                            "class_code": cls_item["join_code"],
                            "class_name": cls_item["name"],
                        }
                    )
                    target_cls_map[suid] = cls_item

            if not roster:
                draft = "Các lớp học của bạn hiện chưa có học sinh tham gia để phân tích kèm cặp 1-1."
                action_links.append({"label": "Mở Lớp học STEM", "route": f"/classrooms/{managed[0]['class_id']}"})
            else:
                matched_stu = tutor_slot_extractor.match_student_in_roster(message, roster)
                auto_picked = False
                if not matched_stu:
                    roster.sort(key=lambda s: (0 if s["risk_level"] == "HIGH_RISK" else 1, s["predicted_final_score"]))
                    matched_stu = roster[0]
                    auto_picked = True

                suid = int(matched_stu["user_id"])
                stu_cls = target_cls_map[suid]
                feats = ml_predictor.extract_student_features(suid)
                ml_pred = ml_predictor.predict_from_features(feats)
                now_utc_s = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
                stu_due_sm2 = int(
                    (
                        BaseRepository.fetch_one(
                            "SELECT COUNT(*) AS c FROM review_cards WHERE user_id = ? AND next_review_at <= ?",
                            (suid, now_utc_s),
                        )
                        or {}
                    ).get("c")
                    or 0
                )
                stu_mistakes = len(
                    LearningService.list_student_mistakes({"user_id": suid, "role": "STUDENT"}, status_filter="pending")
                )

                neg_factors = sorted(
                    [
                        f for f in (ml_pred.get("feature_contributions") or [])
                        if float(f.get("delta_score", f.get("score_delta", 0)) or 0) < 0
                    ],
                    key=lambda x: float(x.get("delta_score", x.get("score_delta", 0)) or 0),
                )[:3]
                if neg_factors:
                    shap_lines = "\n".join(
                        f"- **{f['label_vi']}** (giá trị thực: `{f.get('raw_value', '—')}`, tác động SHAP: **{float(f.get('delta_score', f.get('score_delta', 0))):+.2f}đ**)"
                        for f in neg_factors
                    )
                else:
                    shap_lines = "- Chưa có yếu tố SHAP âm lớn; tập trung duy trì đà ổn định và nâng câu bậc Vận dụng cao."

                gain_vi = (ml_pred.get("actionable_gain") or {}).get("summary_vi") or (
                    "Giải quyết dứt điểm câu sai tồn đọng kết hợp 2 phiên ôn SM-2/tuần giúp cải thiện rõ điểm dự báo."
                )
                pick_note = (
                    " *(Pando tự chọn học sinh có mức rủi ro ML cao nhất trong lớp của bạn)*"
                    if auto_picked
                    else ""
                )
                plan_title = f"Kế hoạch Kèm cặp 1-1: {matched_stu['full_name']} ({stu_cls['join_code']})"
                draft = (
                    f"### {plan_title}{pick_note}\n\n"
                    f"- **Học sinh:** **{matched_stu['full_name']}** (`{matched_stu['username']}` · Lớp {matched_stu['grade_level']} · `{stu_cls['join_code']}`)\n"
                    f"- **Thông tư 22 (HK1):** ĐTB **{matched_stu['dtb_mhk'] if matched_stu['dtb_mhk'] is not None else '—'}** (**{matched_stu['rank_label']}**) · "
                    f"**Dự báo ML:** **{ml_pred.get('predicted_final_score', 0)}/10** (`{ml_pred.get('risk_level', 'MEDIUM_RISK')}`)\n"
                    f"- **Tồn đọng thực tế:** **{stu_mistakes} câu sai chưa làm chủ** · **{stu_due_sm2} thẻ SM-2 quá hạn**\n\n"
                    f"**Top 3 yếu tố SHAP kéo giảm điểm dự báo:**\n{shap_lines}\n\n"
                    "**Lộ trình Kèm cặp Cá nhân hóa 3 Bước:**\n"
                    f"1. **Bước 1 — Gỡ lỗ hổng gốc (Ngày 1–2):** Kèm 1-1 giải lại ít nhất **{min(max(stu_mistakes, 3), 5)} câu sai** trong Sổ tay câu sai, rà soát nguyên nhân sai công thức/đơn vị.\n"
                    f"2. **Bước 2 — Khóa kiến thức nền (Ngày 3–4):** Yêu cầu ôn hết **{max(stu_due_sm2, 3)} thẻ công thức SM-2** và học lại 1 bài 5E trọng tâm gắn Phòng Thí nghiệm Ảo.\n"
                    f"3. **Bước 3 — Kiểm chứng & giữ nhịp (Ngày 5–7):** Giao 1 nhiệm vụ ôn tập củng cố (hệ số TX) kết hợp 1 phiên Pomodoro 15/3 mỗi tối. *{gain_vi}*"
                )
                teacher_draft_preview = {
                    "draft_type": "INTERVENTION_PLAN",
                    "title": plan_title[:200],
                    "subject_tag": str(stu_cls.get("discipline_name") or "STEM")[:80],
                    "grade_level": int(matched_stu["grade_level"]),
                    "target_student_name": matched_stu["full_name"][:120],
                    "content_markdown": draft,
                }
                content_links = _find_matching_content_links(
                    f"{stu_cls.get('discipline_name', 'Vật lý')} củng cố kiến thức nền",
                    slots,
                    ctx["user_id"],
                )
                quick_assignment_payload = {
                    "classroom_id": int(stu_cls["class_id"]),
                    "class_code": stu_cls["join_code"],
                    "class_name": stu_cls["name"],
                    "title": f"Nhiệm vụ củng cố & gỡ câu sai (ưu tiên kèm cặp {matched_stu['full_name']})"[:190],
                    "description": (
                        f"Hoàn thành bài học củng cố '{content_links['matched_title']}', "
                        f"gỡ sạch các câu sai tồn đọng trong Sổ tay và ôn thẻ công thức SM-2 trước hạn nộp."
                    ),
                    "due_days": int(slots.get("duration_days") or 3),
                    "linked_lesson_id": content_links["linked_lesson_id"],
                    "linked_sim_id": content_links["linked_sim_id"],
                    "linked_quiz_id": content_links["linked_quiz_id"],
                    "semester": 1,
                    "assessment_type": "TX",
                }
                action_links.append({"label": f"Mở lớp {stu_cls['join_code']}", "route": f"/classrooms/{stu_cls['class_id']}"})
                action_links.append({"label": "Mở Phòng Lab AI (SHAP)", "route": "/ai-lab"})
                action_links.append({"label": "Mở Dashboard Giáo viên", "route": "/teacher/dashboard"})

    # 15. TEACHER COPILOT — SOẠN GIÁO ÁN 5E & MA TRẬN ĐỀ THI 2025 (HYBRID RAG 426 CHUNKS)
    elif intent == "TEACHER_LESSON_EXAM_DRAFT":
        pando_mood = "thinking"
        hits = rag_engine.retrieve(
            message,
            top_k=3,
            user_id=ctx["user_id"],
            subject_code=effective_subject,
        )
        citations = rag_engine.format_citations(hits)
        subject_vi = slots.get("subject_label_vi") or (hits[0]["category"] if hits else "STEM")
        grade_lvl = int(slots.get("grade_level") or 10)
        topic_title = hits[0]["title"] if hits else (slots.get("subject_label_vi") or "Chủ đề STEM trọng tâm")

        if slots.get("draft_type") == "EXAM_2025_MATRIX":
            teacher_draft_preview = _build_teacher_exam_2025_draft(
                topic_title=topic_title,
                subject_vi=subject_vi,
                grade_level=grade_lvl,
                hits=hits,
            )
            draft = teacher_draft_preview["content_markdown"]
            action_links.append({"label": "Mở Soạn đề Master-Detail", "route": "/teacher/quizzes-master-detail"})
            if hits:
                action_links.append({"label": f"Nguồn: {hits[0]['title'][:30]}", "route": hits[0]["route"]})
            action_links.append({"label": "Mở Ngân hàng Đề 2025", "route": "/quizzes"})
        else:
            teacher_draft_preview = _build_teacher_5e_draft(
                topic_title=topic_title,
                subject_vi=subject_vi,
                grade_level=grade_lvl,
                hits=hits,
            )
            draft = teacher_draft_preview["content_markdown"]
            if hits:
                action_links.append({"label": f"Mở bài: {hits[0]['title'][:30]}", "route": hits[0]["route"]})
            action_links.append({"label": "Mở 8 Môn học 5E", "route": "/curriculum"})
            action_links.append({"label": "Mở 20 Phòng Thí nghiệm", "route": "/simulations"})

    # 16. TEACHER COPILOT — GIAO NHIỆM VỤ 1 CHẠM & VẬN HÀNH LỚP / DIỄN ĐÀN / ACTIVE LEARNING
    elif intent == "TEACHER_ASSIGNMENT_TOOL":
        pando_mood = "cheer"
        cls = _resolve_teacher_classroom(ctx, slots)
        unres_cnt = int(ctx.get("unresolved_discussions_count") or 0)
        unres_list = ctx.get("unresolved_discussions") or []
        pending_al = int(ctx.get("pending_active_samples_count") or 0)

        asks_forum = any(k in plain_msg for k in ("dien dan", "thao luan", "cau hoi chua duyet", "chua tra loi"))
        asks_al = any(k in plain_msg for k in ("active learning", "hang doi", "gan nhan", "mau pending"))

        if asks_al and not any(k in plain_msg for k in ("giao bai", "giao nhiem vu", "tao nhiem vu")):
            draft = (
                "### Trạng thái Hàng đợi Active Learning NLP (16 Ý định)\n\n"
                f"- Hiện có **{pending_al} mẫu câu (`PENDING`)** đang chờ rà soát và gán nhãn chuẩn.\n"
                "- **Quy trình nâng cấp trí tuệ Pando:** Giáo viên/Admin xem danh sách mẫu tại **Phòng Lab AI** → "
                "Admin duyệt `APPROVED` + gán đúng 1 trong 16 ý định → bấm **Huấn luyện lại NLP** để nạp thẳng vào `pando_intent_bundle.joblib`."
            )
            action_links.append({"label": "Mở Active Learning (/ai-lab)", "route": "/ai-lab"})
            if cls:
                action_links.append({"label": f"Mở lớp {cls['join_code']}", "route": f"/classrooms/{cls['class_id']}"})
        elif asks_forum and not any(k in plain_msg for k in ("giao bai", "giao nhiem vu", "tao nhiem vu")):
            forum_lines = (
                "\n".join(
                    f"- **[{d['join_code']}]** {d['title']} *(bởi {d['author_name']})*"
                    for d in unres_list[:4]
                )
                if unres_list
                else "- Tuyệt vời! Không còn chủ đề thảo luận nào chưa được giải quyết trên diễn đàn lớp của bạn."
            )
            draft = (
                f"### Rà soát Diễn đàn Lớp học STEM ({unres_cnt} câu chưa giải quyết)\n\n"
                f"{forum_lines}\n\n"
                "Giáo viên có thể vào trực tiếp lớp học để trả lời bằng công thức KaTeX và bấm xác nhận đáp án chuẩn."
            )
            if cls:
                action_links.append({"label": f"Mở Diễn đàn {cls['join_code']}", "route": f"/classrooms/{cls['class_id']}"})
            action_links.append({"label": "Xem toàn bộ Lớp học", "route": "/classrooms"})
        elif cls:
            content_links = _find_matching_content_links(message, slots, ctx["user_id"])
            citations = rag_engine.format_citations(content_links["hits"][:2])
            subj_vi = slots.get("subject_label_vi") or cls.get("discipline_name") or "STEM"
            due_days = int(slots.get("duration_days") or 3)
            matched_title = content_links["matched_title"] or f"Ôn tập trọng tâm {subj_vi}"
            assign_title = f"Nhiệm vụ ôn tập {subj_vi}: {matched_title}"[:190]
            assign_desc = (
                f"Học sinh hoàn thành nội dung '{matched_title}', tự kiểm tra câu sai tồn đọng "
                f"và nộp xác nhận hoàn thành trên lớp {cls['join_code']} trong vòng {due_days} ngày."
            )
            quick_assignment_payload = {
                "classroom_id": int(cls["class_id"]),
                "class_code": cls["join_code"],
                "class_name": cls["name"],
                "title": assign_title,
                "description": assign_desc,
                "due_days": due_days,
                "linked_lesson_id": content_links["linked_lesson_id"],
                "linked_sim_id": content_links["linked_sim_id"],
                "linked_quiz_id": content_links["linked_quiz_id"],
                "semester": 1,
                "assessment_type": "TX",
            }
            draft = (
                f"### Sẵn sàng Giao Nhiệm vụ 1 chạm cho lớp `{cls['join_code']}` ({cls['name']})\n\n"
                f"- **Tiêu đề nhiệm vụ:** {assign_title}\n"
                f"- **Hạn nộp dự kiến:** **{due_days} ngày** tới · **Hệ số TT22:** `TX`\n"
                f"- **Học liệu đính kèm thật từ DB:** {matched_title}\n"
                f"- **Ghi chú vận hành lớp:** Hiện có **{unres_cnt}** câu hỏi diễn đàn chưa giải quyết"
                + (f" và **{pending_al}** mẫu Active Learning `PENDING`." if role == "ADMIN" else ".")
                + "\n\nBấm nút **Giao ngay cho lớp** ở thẻ bên dưới để tạo bản ghi thật vào `class_assignments`!"
            )
            action_links.append({"label": f"Mở lớp {cls['join_code']}", "route": f"/classrooms/{cls['class_id']}"})
            action_links.append({"label": "Mở Phòng Lab AI", "route": "/ai-lab"})
        else:
            draft = (
                "Bạn chưa có lớp học nào thuộc quyền quản lý để giao nhiệm vụ 1 chạm. "
                "Hãy vào **Lớp học STEM** tạo lớp mới trước nhé!"
            )
            action_links.append({"label": "Tạo Lớp học STEM", "route": "/classrooms"})

    # 1. HƯỚNG DẪN SỬ DỤNG HỆ THỐNG
    elif intent == "SYSTEM_HOWTO":
        pando_mood = "focus"
        matched_mods = system_kb.search_system_kb(message, current_route=current_route, role=role, top_k=2)
        top_mod = matched_mods[0]
        steps_md = "\n".join(f"{i}. {st}" for i, st in enumerate(top_mod["how_to_steps"], start=1))
        draft = (
            f"### Hướng dẫn nhanh: {top_mod['title']}\n\n"
            f"**Dùng để làm gì?** {top_mod['summary_vi']}\n\n"
            f"**Các bước thao tác:**\n{steps_md}\n\n"
            f"**Mẹo nhỏ từ Pando:** {top_mod['shortcuts_or_tips']}"
        )
        for m in matched_mods:
            action_links.append({"label": f"Mở {m['title'].split('(')[0].strip()}", "route": m["route"]})

    # 2. GIẢI ĐÁP KIẾN THỨC & BÀI HỌC (SUBJECT LAUNCHER + STEM METHOD COACHING + HYBRID DENSE-SPARSE CHUNKED RAG)
    elif intent == "LESSON_CONCEPT_QA":
        route_ctx = load_route_content_context(current_route)
        launcher = (
            _build_subject_launcher_payload(ctx=ctx, slots=slots)
            if _is_subject_launch_query(normalized_msg, slots)
            else None
        )
        stem_method_match = (
            tutor_conversational_kb.match_coaching_scenario(normalized_msg, domain="STEM_METHOD", min_score=0.28)
            if (not launcher and _is_study_method_query(plain_msg))
            else None
        )
        if launcher:
            pando_mood = "cheer"
            draft = launcher["draft"]
            action_links.extend(launcher["action_links"])
            hits = rag_engine.retrieve(
                f"{slots.get('subject_label_vi') or ''} {launcher['top_lesson_title']}",
                top_k=2,
                user_id=ctx["user_id"],
                subject_code=effective_subject,
            )
            citations = rag_engine.format_citations(hits)
        elif stem_method_match:
            pando_mood = "focus"
            sc = stem_method_match["scenario"]
            coach_domain = "STEM_METHOD"
            coach_scenario_id = sc["id"]
            fmt_v = {
                "name": name,
                "grade_level": int(slots.get("grade_level") or ctx.get("grade_level") or 10),
                "coding_done": ctx["coding_done"],
                "coding_total": ctx["coding_total"],
                "english_done": ctx["english_done"],
                "english_total": ctx["english_total"],
                "comm_level": str((ctx.get("english_prefs") or {}).get("comm_level") or "ZERO"),
            }
            draft = (
                f"### {sc['title']}\n\n"
                f"{_render_kb_template(sc['body_md'], fmt_v)}\n\n"
                f"{_render_kb_template(sc['followup_prompt'], fmt_v)}"
            )
            hits = rag_engine.retrieve(normalized_msg, top_k=2, user_id=ctx["user_id"], subject_code=effective_subject)
            citations = rag_engine.format_citations(hits)
            if hits:
                action_links.append({"label": f"Mở bài: {hits[0]['title'][:30]}", "route": hits[0]["route"]})
            action_links.append({"label": "Mở 8 Môn học 5E", "route": "/curriculum"})
            action_links.append({"label": "Mở Kho đề chuẩn 2025", "route": "/quizzes"})
        else:
            pando_mood = "thinking"
            rag_query = normalized_msg
            if route_ctx and len(normalized_msg.split()) <= 10:
                rag_query = f"{normalized_msg} {route_ctx['title']}"
            elif slots.get("is_followup_pronoun") and memory.get("has_memory") and memory.get("last_topic"):
                memory_used = True
                rag_query = f"{memory['last_topic']} {normalized_msg}"

            hits = rag_engine.retrieve(
                rag_query,
                top_k=3,
                user_id=ctx["user_id"],
                subject_code=effective_subject,
            )
            citations = rag_engine.format_citations(hits)

            formulas: list[str] = []
            if route_ctx and route_ctx.get("formulas"):
                formulas.extend(route_ctx["formulas"][:2])
            if not formulas:
                for h in hits:
                    if h.get("formulas"):
                        formulas.extend(h["formulas"][:2])
                        break

            formula_md = ""
            if formulas:
                formula_md = "\n\n**Công thức cốt lõi (KaTeX):**\n" + "\n".join(f"$${f}$$" for f in formulas[:2])

            if hits:
                primary = hits[0]
                draft = (
                    f"### Giải đáp Hybrid RAG: {primary['title']}\n\n"
                    f"**Phân hệ:** {primary['category']} *(khớp RRF {primary['similarity_pct']}%)*\n\n"
                    f"{primary['snippet']}"
                    f"{formula_md}\n\n"
                    "Bạn có thể hỏi tiếp *\"cho ví dụ thực tế đi\"*, bấm **Lưu thành thẻ SM-2** bên dưới hoặc mở thẳng bài học gốc!"
                )
                action_links.append({"label": f"Mở bài: {primary['title'][:36]}", "route": primary["route"]})
                tool_cards.append(
                    _build_quick_flashcard_tool(
                        primary["title"],
                        primary["snippet"],
                        formulas,
                        subject_code=effective_subject,
                        subject_label_vi=primary["category"],
                    )
                )
            elif route_ctx:
                draft = (
                    f"### Trọng tâm nội dung đang mở: {route_ctx['title']}\n\n"
                    f"{route_ctx['snippet']}"
                    f"{formula_md}\n\n"
                    "Nếu bạn muốn Pando cho ví dụ thực tế hoặc ra 1 câu đố kiểm tra kiến thức này, cứ nhắn ngay nhé!"
                )
                action_links.append({"label": "Mở bài học chi tiết", "route": route_ctx["route"]})
                tool_cards.append(
                    _build_quick_flashcard_tool(
                        route_ctx["title"],
                        route_ctx["snippet"],
                        formulas,
                        subject_code=effective_subject,
                        subject_label_vi=route_ctx["category"],
                    )
                )
            else:
                draft = (
                    "Pando đã tra cứu Hybrid RAG (426 đoạn tri thức) nhưng chưa thấy khái niệm trùng khớp cao với câu hỏi này. "
                    "Bạn hãy nêu rõ tên **định luật, công thức hoặc môn học** (ví dụ: *Định luật Ôm*, *Bảng Punnett*, *Con trỏ C*, *Câu điều kiện loại 2*) nhé!"
                )
                action_links.append({"label": "Khám phá 8 Môn học 5E", "route": "/curriculum"})

    # 3. ĐỐ VUI & MINI-QUIZ TƯƠNG TÁC NGAY TRONG CHAT (V8.2)
    elif intent == "QUIZ_ME_PRACTICE":
        pando_mood = "focus"
        if not slots.get("subject_code") and memory.get("has_memory") and (
            slots.get("is_followup_pronoun") or memory.get("last_discipline_code")
        ):
            memory_used = True
        quiz_obj = select_mini_quiz_question(ctx, slots, memory)
        if quiz_obj:
            interactive_quiz = quiz_obj
            draft = (
                f"### Mini-Quiz nhanh ({quiz_obj['discipline_name']} · Bậc `{quiz_obj['bloom_level']}`)\n\n"
                f"**Chủ đề:** *{quiz_obj['topic_title']}*\n\n"
                "Hãy chọn trực tiếp phương án **A, B, C hoặc D** ở thẻ câu hỏi bên dưới nhé! "
                "Trả lời đúng sẽ nhận ngay **+10 XP** (tối đa 5 câu Mini-Quiz/ngày) kèm giải thích chi tiết."
            )
            action_links.append({"label": "Mở kho Đề kiểm tra 2025", "route": "/quizzes"})
        else:
            draft = (
                "Hiện chưa tìm thấy câu hỏi trắc nghiệm phù hợp bộ lọc vừa rồi. "
                "Bạn hãy thử nói *\"đố mình 1 câu Vật lý\"* hoặc mở trực tiếp Kho đề kiểm tra 2025 nhé!"
            )
            action_links.append({"label": "Mở Kho đề 2025", "route": "/quizzes"})

    # 4. SO SÁNH & PHÂN BIỆT CHUYÊN SÂU DẠNG BẢNG MARKDOWN (V8.2)
    elif intent == "COMPARE_DEEP_DIVE":
        pando_mood = "thinking"
        comp = slots.get("compare_terms")
        term_a = comp["term_a"] if comp else ""
        term_b = comp["term_b"] if comp else ""

        # Xử lý so sánh nối tiếp ("so sánh nó với ...") dùng trí nhớ đa lượt
        if comp and strip_vi_accents(term_a.lower()) in ("no", "cai do", "phan tren", "kien thuc nay") and memory.get("last_topic"):
            term_a = memory["last_topic"]
            memory_used = True

        if term_a and term_b:
            hits_a = rag_engine.retrieve(term_a, top_k=2, user_id=ctx["user_id"], subject_code=effective_subject)
            hits_b = rag_engine.retrieve(term_b, top_k=2, user_id=ctx["user_id"], subject_code=effective_subject)
            merged: list[dict[str, Any]] = []
            seen_ids: set[str] = set()
            for h in hits_a[:2] + hits_b[:2]:
                key = f"{h['source_type']}:{h['source_id']}"
                if key not in seen_ids:
                    seen_ids.add(key)
                    merged.append(h)
            citations = rag_engine.format_citations(merged[:3])

            a_desc = (hits_a[0]["snippet"][:165] if hits_a else f"Khái niệm và cơ chế đặc trưng của **{term_a}**.").replace("|", "/")
            b_desc = (hits_b[0]["snippet"][:165] if hits_b else f"Khái niệm và cơ chế đặc trưng của **{term_b}**.").replace("|", "/")
            a_cat = (hits_a[0]["category"] if hits_a else "STEM / Lập trình").replace("|", "/")
            b_cat = (hits_b[0]["category"] if hits_b else "STEM / Lập trình").replace("|", "/")
            a_fm = f"${hits_a[0]['formulas'][0]}$" if hits_a and hits_a[0].get("formulas") else "Áp dụng theo định nghĩa & quy tắc chuẩn"
            b_fm = f"${hits_b[0]['formulas'][0]}$" if hits_b and hits_b[0].get("formulas") else "Áp dụng theo định nghĩa & quy tắc chuẩn"

            draft = (
                f"### Bảng So sánh nhanh: {term_a} vs {term_b}\n\n"
                f"| Tiêu chí | {term_a} | {term_b} |\n"
                "| :--- | :--- | :--- |\n"
                f"| **Bản chất cốt lõi** | {a_desc} | {b_desc} |\n"
                f"| **Công thức / Cú pháp** | {a_fm} | {b_fm} |\n"
                f"| **Phân hệ học liệu** | {a_cat} | {b_cat} |\n"
                "| **Lưu ý tránh nhầm** | Kiểm tra rõ điều kiện áp dụng và đơn vị đo/ngữ cảnh | Đối chiếu trực tiếp với vế trái trước khi chọn đáp án |\n\n"
                "Bạn có thể bấm **Lưu thành thẻ SM-2** để ghi nhớ bảng phân biệt này hoặc nói *\"đố mình 1 câu về cái này\"*!"
            )
            if merged:
                action_links.append({"label": f"Xem bài: {merged[0]['title'][:34]}", "route": merged[0]["route"]})
            tool_cards.append(
                _build_quick_flashcard_tool(
                    f"Phân biệt {term_a} và {term_b}",
                    f"- **{term_a}:** {a_desc}\n- **{term_b}:** {b_desc}",
                    [],
                    subject_code=effective_subject,
                    subject_label_vi=slots.get("subject_label_vi") or a_cat,
                )
            )
        else:
            hits = rag_engine.retrieve(message, top_k=3, user_id=ctx["user_id"], subject_code=effective_subject)
            citations = rag_engine.format_citations(hits)
            top_txt = hits[0]["snippet"] if hits else "Hãy nêu rõ 2 khái niệm bạn muốn đặt cạnh nhau."
            draft = (
                "### Gợi ý So sánh Chuyên sâu\n\n"
                f"{top_txt}\n\n"
                "Để Pando lập **Bảng đối chiếu 2 cột** sắc nét nhất, bạn hãy gõ theo mẫu: *\"So sánh [Khái niệm A] và [Khái niệm B]\"* (ví dụ: *\"So sánh Python và C++\"* hoặc *\"Phân biệt mạch nối tiếp và song song\"*)."
            )
            if hits:
                action_links.append({"label": f"Mở bài: {hits[0]['title'][:34]}", "route": hits[0]["route"]})

    # 5. ĐÀO SÂU & HỎI NỐI TIẾP ĐA LƯỢT (MULTI-TURN MEMORY — V8.2)
    elif intent == "FOLLOWUP_ELABORATE":
        pando_mood = "cheer"
        topic = memory.get("last_topic") or (load_route_content_context(current_route) or {}).get("title") or ""
        if memory.get("has_memory") and topic:
            memory_used = True
            hits = rag_engine.retrieve(
                f"{topic} {message}",
                top_k=3,
                user_id=ctx["user_id"],
                subject_code=effective_subject or memory.get("last_subject_code"),
            )
            citations = rag_engine.format_citations(hits)
            formulas = (hits[0].get("formulas") if hits else None) or memory.get("last_formulas") or []
            snippet = (hits[0]["snippet"] if hits else memory.get("last_snippet") or "").strip()
            formula_md = ("\n\n**Công thức nhớ nhanh:**\n" + "\n".join(f"$${f}$$" for f in formulas[:2])) if formulas else ""

            if any(k in plain_msg for k in ("vi du", "doi song", "thuc te", "ung dung", "ngoai doi")):
                draft = (
                    f"### Ví dụ thực tế gắn với *{topic}*\n\n"
                    f"- **Liên hệ đời sống:** Kiến thức về **{topic}** xuất hiện trực tiếp khi thiết kế thiết bị đo lường, tính toán an toàn kỹ thuật hoặc giải thích hiện tượng tự nhiên xung quanh chúng ta.\n"
                    f"- **Trọng tâm từ học liệu:** {snippet}\n"
                    "- **Kiểm chứng trực quan:** Bạn hãy mở phòng thí nghiệm ảo hoặc bài học tương ứng, thay đổi thử 1 đại lượng đầu vào và quan sát đại lượng đầu ra biến thiên thế nào."
                    f"{formula_md}"
                )
            elif any(k in plain_msg for k in ("ngan gon", "tom tat", "rut gon", "3 gach", "3 y")):
                draft = (
                    f"### Tóm tắt 3 ý cốt lõi: *{topic}*\n\n"
                    f"1. **Bản chất:** {snippet[:180]}\n"
                    "2. **Điều kiện áp dụng:** Luôn kiểm tra đơn vị chuẩn SI / điều kiện biên trước khi thay số.\n"
                    "3. **Cách nhớ lâu:** Lưu ngay thành thẻ SM-2 và tự thử lại bằng 1 câu Mini-Quiz!"
                    f"{formula_md}"
                )
            elif any(k in plain_msg for k in ("bai tap", "ap dung", "tinh thu", "giai bai")):
                draft = (
                    f"### 3 bước áp dụng *{topic}* vào bài tập\n\n"
                    f"1. **Tóm tắt dữ kiện:** Liệt kê các đại lượng đã cho và quy đổi đồng bộ về cùng hệ đơn vị.\n"
                    f"2. **Chọn đúng mô hình/công thức:** Dựa theo trọng tâm *{topic}* ({snippet[:140]}).\n"
                    "3. **Kiểm tra hợp lý:** Đối chiếu thứ nguyên, dấu âm/dương và sai số làm tròn trước khi chốt đáp án."
                    f"{formula_md}"
                )
            else:
                draft = (
                    f"### Giải thích dễ hiểu hơn về *{topic}*\n\n"
                    f"Hãy hình dung **{topic}** qua 2 ý đơn giản nhất:\n"
                    f"- **Hiểu nhanh:** {snippet}\n"
                    "- **Mẹo ghi nhớ:** Nắm mối quan hệ nhân – quả (*đại lượng nào tăng thì đại lượng nào tăng/giảm theo*) trước khi học thuộc ký hiệu."
                    f"{formula_md}"
                )

            if hits:
                action_links.append({"label": f"Mở bài: {hits[0]['title'][:34]}", "route": hits[0]["route"]})
            tool_cards.append(
                _build_quick_flashcard_tool(
                    topic,
                    snippet,
                    formulas,
                    subject_code=effective_subject or memory.get("last_subject_code"),
                    subject_label_vi=memory.get("last_subject_label_vi") or (hits[0]["category"] if hits else "STEM"),
                )
            )
        else:
            draft = (
                "Pando chưa thấy chủ đề trước đó trong phiên trò chuyện này để mở rộng thêm. "
                "Bạn hãy nêu tên 1 kiến thức cụ thể (ví dụ: *\"Định luật Ôm là gì?\"*), sau đó hỏi tiếp *\"cho ví dụ thực tế đi\"* hoặc *\"tóm tắt 3 ý\"* nhé!"
            )
            action_links.append({"label": "Mở 8 Môn học 5E", "route": "/curriculum"})

    # 6. THỰC THI CÔNG CỤ NHANH 1 CHẠM (QUICK_ACTION_TOOL — V8.2)
    elif intent == "QUICK_ACTION_TOOL":
        pando_mood = "cheer"
        wants_focus = any(k in plain_msg for k in ("pomodoro", "tap trung", "dong ho", "phut"))
        wants_card = any(k in plain_msg for k in ("the nho", "flashcard", "sm2", "sm-2", "luu cong thuc", "the on", "ghim"))

        if wants_focus and not wants_card:
            mins = int(slots.get("focus_minutes") or 25)
            subj = slots.get("subject_label_vi") or memory.get("last_subject_label_vi") or "Tự học STEM"
            if not slots.get("subject_label_vi") and memory.get("last_subject_label_vi"):
                memory_used = True
            focus_route = f"/student/focus?minutes={mins}&subject={quote(subj)}"
            draft = (
                f"### Sẵn sàng mở Phòng Tập trung Pomodoro ({mins} phút · {subj})\n\n"
                f"Pando đã cấu hình sẵn khung giờ **{mins} phút** cho môn **{subj}**. "
                "Bấm nút bên dưới để mở thẳng đồng hồ Pomodoro kèm âm thanh nền Web Audio API và Checklist nhé!"
            )
            action_links.append({"label": f"Mở Pomodoro {mins}p ({subj})", "route": focus_route})
            tool_cards.append(
                {
                    "type": "OPEN_FOCUS",
                    "label": f"Vào Phòng Tập trung ({mins}p • {subj})",
                    "minutes": mins,
                    "subject_tag": subj,
                    "route": focus_route,
                }
            )
        else:
            topic = ""
            if memory.get("has_memory") and memory.get("last_topic") and (
                slots.get("is_followup_pronoun") or len(plain_msg.split()) <= 11
            ):
                topic = memory["last_topic"]
                memory_used = True
            if not topic:
                # Làm sạch lời lệnh để lấy tên kiến thức nếu user nêu trực tiếp ("tạo thẻ SM-2 về định luật Ôm")
                cleaned_topic = re.sub(
                    r"(?:lưu|tạo|thêm|đẩy|ghim|nhanh|thẻ|nhớ|ôn|tập|flashcard|sm-?2|cho|về|giúp|mình|tui|em|đi|ngay|công thức này|kiến thức này)",
                    " ",
                    message,
                    flags=re.IGNORECASE,
                )
                topic = re.sub(r"\s+", " ", cleaned_topic).strip(" ,.?!:") or memory.get("last_topic") or "Công thức STEM trọng tâm"

            hits = rag_engine.retrieve(topic, top_k=2, user_id=ctx["user_id"], subject_code=effective_subject)
            citations = rag_engine.format_citations(hits)
            card_title = hits[0]["title"] if hits else topic
            card_snippet = hits[0]["snippet"] if hits else (memory.get("last_snippet") or f"Ghi nhớ trọng tâm và công thức của chủ đề {topic}.")
            card_formulas = (hits[0].get("formulas") if hits else None) or memory.get("last_formulas") or []

            card_tool = _build_quick_flashcard_tool(
                card_title,
                card_snippet,
                card_formulas,
                subject_code=effective_subject or memory.get("last_subject_code"),
                subject_label_vi=slots.get("subject_label_vi") or (hits[0]["category"] if hits else "STEM"),
            )
            tool_cards.append(card_tool)
            draft = (
                f"### Đã chuẩn bị thẻ ôn SM-2: *{card_tool['title']}*\n\n"
                "Bấm nút **Lưu thành thẻ ôn SM-2** ngay bên dưới để nạp trực tiếp vào bộ thẻ ôn tập ngắt quãng của bạn (tự chống trùng lặp)!"
            )
            action_links.append({"label": "Mở hàng đợi Ôn thẻ SM-2", "route": "/student/review"})

    # 7. LẬP KẾ HOẠCH HỌC TẬP CÁ NHÂN HÓA & LƯU SQLITE
    elif intent == "STUDY_PLAN_CREATE":
        pando_mood = "cheer"
        duration_days, goal_focus = _detect_plan_params(message, slots)
        created_plan = plan_creator_fn(duration_days, goal_focus)
        generated_plan_id = int(created_plan["plan_id"])
        preview_items = created_plan["items"][:5]
        bullets = "\n".join(
            f"- **Ngày {it['day_number']}** ({it['estimated_minutes']}p): {it['task_title']}"
            for it in preview_items
        )
        extra_note = (
            f"\n- *(...và còn {len(created_plan['items']) - len(preview_items)} nhiệm vụ khác trong tab Kế hoạch)*"
            if len(created_plan["items"]) > len(preview_items)
            else ""
        )
        draft = (
            f"### Đã tạo & lưu: {created_plan['title']}\n\n"
            f"{created_plan['summary_vi']}\n\n"
            f"**Lịch trình khởi đầu:**\n{bullets}{extra_note}\n\n"
            "Mỗi nhiệm vụ bạn tick hoàn thành trong tab **Kế hoạch** sẽ được cộng **+10 XP** (tối đa 5 lượt/ngày)!"
        )
        action_links.append({"label": "Mở tab Kế hoạch của tôi", "route": "#tutor:plan"})
        if preview_items and preview_items[0].get("target_route"):
            action_links.append({"label": "Bắt đầu nhiệm vụ đầu tiên", "route": preview_items[0]["target_route"]})

    # 8. NHẮC VIỆC & TIẾN ĐỘ HÔM NAY
    elif intent == "DAILY_REMINDER_NEXT":
        rem_bundle = build_proactive_reminders(ctx)
        top_rems = rem_bundle["reminders"][:3]
        if role in ("TEACHER", "ADMIN"):
            pando_mood = "focus"
            hr_count = len(ctx.get("high_risk_students") or [])
            lines = "\n".join(f"- **[{r['priority']}]** {r['title']} — {r['detail']}" for r in top_rems)
            draft = (
                f"### Tóm tắt sư phạm hôm nay cho {name}\n\n"
                f"- Nhóm học sinh cảnh báo sớm ML (`HIGH_RISK`): **{hr_count} em**\n"
                f"- Lớp học STEM đang quản lý: **{ctx['classrooms_count']} lớp**\n\n"
                f"**Top việc cần ưu tiên ngay:**\n{lines}"
            )
            action_links.append({"label": "Xem Cảnh báo sớm ML", "route": "/ai-lab"})
            action_links.append({"label": "Vào Lớp học STEM", "route": "/classrooms"})
        else:
            ml_pred = ctx.get("ml_prediction") or {}
            risk_level = ml_pred.get("risk_level", "MEDIUM_RISK")
            pando_mood = "encourage" if risk_level == "HIGH_RISK" else ("cheer" if risk_level == "LOW_RISK" else "focus")
            gain_txt = (ml_pred.get("actionable_gain") or {}).get("summary_vi") or ""
            lines = "\n".join(f"{i}. **{r['title']}** — {r['detail']}" for i, r in enumerate(top_rems, start=1))
            draft = (
                f"### Báo cáo tiến độ & việc cần làm ngay cho {name}\n\n"
                f"- **Dự báo ML (.joblib):** **{ml_pred.get('predicted_final_score', 0)}/10** "
                f"({ml_pred.get('predicted_tt22_label', '—')} • `{risk_level}`)\n"
                f"- **Tồn đọng hôm nay:** **{ctx['unresolved_mistakes']}** câu sai · **{ctx['due_sm2']}** thẻ SM-2 đến hạn · "
                f"**{ctx['focus_today_min']} phút** Pomodoro · Chuỗi **{ctx['streak_days']} ngày**\n"
                + (f"- **Đòn bẩy tăng điểm SHAP:** {gain_txt}\n\n" if gain_txt else "\n")
                + f"**Top 3 việc nên làm ngay:**\n{lines}"
            )
            for r in top_rems[:3]:
                if r.get("target_route"):
                    action_links.append({"label": r["action_label"], "route": r["target_route"]})

    # 9. GỠ CÂU SAI & CHIẾN THUẬT THI 2025 / THÔNG TƯ 22
    elif intent == "MISTAKE_EXAM_COACH":
        pando_mood = "focus"
        ml_pred = ctx.get("ml_prediction") or {}
        top_neg = [
            f
            for f in (ml_pred.get("feature_contributions") or [])
            if float(f.get("delta_score", f.get("score_delta", 0)) or 0) < 0
        ][:2]
        shap_hint = (
            " · ".join(
                f"**{f['label_vi']}** ({float(f.get('delta_score', f.get('score_delta', 0))):+.2f}đ)"
                for f in top_neg
            )
            if top_neg
            else "Độ chính xác bậc Vận dụng & Câu sai tồn đọng"
        )
        exam_kb = tutor_conversational_kb.match_coaching_scenario(normalized_msg, domain="STEM_METHOD", min_score=0.30)
        extra_coach = ""
        followup_exam = "Bạn muốn mở thẳng **Sổ tay câu sai** để gỡ 3 câu đầu tiên hay làm thử 1 đề chuẩn 2025?"
        if exam_kb and exam_kb["scenario_id"] in ("stem_sprint_revision", "stem_exam2025_short_answer", "stem_mistake_review_method", "stem_tt22_grade_strategy"):
            sc = exam_kb["scenario"]
            coach_domain = "STEM_METHOD"
            coach_scenario_id = sc["id"]
            extra_coach = f"\n\n**Trọng tâm cho câu hỏi của bạn ({sc['title']}):**\n{sc['body_md']}"
            followup_exam = sc["followup_prompt"]
        draft = (
            f"### Chiến thuật gỡ câu sai & nâng điểm chuẩn 2025 cho {name}\n\n"
            f"- Hiện bạn có **{ctx['unresolved_mistakes']} câu sai tồn đọng**; yếu tố SHAP cần kéo lên mạnh nhất: {shap_hint}.\n"
            "- **Phần II Đúng/Sai chùm 4 ý (2025):** Tính điểm lũy tiến `1 ý = 0.10` · `2 ý = 0.25` · `3 ý = 0.50` · `4 ý = 1.00`. "
            "Đừng đoán vội — hãy kiểm tra điều kiện áp dụng công thức và đơn vị SI cho từng mệnh đề `a, b, c, d`.\n"
            "- **Công thức Thông tư 22:** $ĐTB_{mhk} = \\frac{\\sum TX + 2\\sum GK + 3\\sum CK}{n_{TX} + 2n_{GK} + 3n_{CK}}$ — điểm Giữa kỳ (×2) & Cuối kỳ (×3) quyết định xếp loại Tốt/Khá."
            f"{extra_coach}\n\n"
            f"{followup_exam}"
        )
        action_links.append({"label": "Gỡ câu sai trong Sổ tay", "route": "/student/mistakes"})
        action_links.append({"label": "Luyện đề chuẩn 2025", "route": "/quizzes"})

    # 10. ĐỊNH HƯỚNG LẬP TRÌNH & TIẾNG ANH (V8.4 — CHUYÊN BIỆT HÓA MIỀN + 48 KỊCH BẢN NGỮ NGHĨA + SQLITE THẬT)
    elif intent == "CODING_ENGLISH_COACH":
        pando_mood = "cheer"
        coach_res = _build_domain_coach_reply(
            normalized_msg=normalized_msg,
            ctx=ctx,
            slots=slots,
            memory=memory,
        )
        draft = coach_res["draft"]
        coach_domain = coach_res["domain"]
        coach_scenario_id = coach_res["scenario_id"]
        coach_sub_track = coach_res["sub_track"]
        action_links.extend(coach_res["action_links"])

    # 11. TẬP TRUNG POMODORO & ĐỘNG LỰC HỌC
    elif intent == "FOCUS_MOTIVATION":
        pando_mood = "encourage"
        mins = int(slots.get("focus_minutes") or 15)
        subj = slots.get("subject_label_vi") or "Tự học STEM"
        focus_route = f"/student/focus?minutes={mins}&subject={quote(subj)}"
        if any(k in plain_msg for k in ("quen", "cong thuc", "kho nho")):
            draft = (
                f"### Mẹo gỡ rối khi hay quên bài cho {name}!\n\n"
                "Quên công thức sau vài ngày là cơ chế bình thường của trí nhớ ngắn hạn — đừng tự trách mình nhé:\n"
                f"1. Mở **Phòng Tập trung Pomodoro {mins} phút** để tập trung sâu không bị cắt ngang.\n"
                "2. Thay vì đọc lại nhiều lần, hãy **che đáp án và tự viết lại 3 công thức lõi** ra giấy (Active Recall).\n"
                "3. Lưu ngay các công thức hay nhầm thành **thẻ SM-2** để hệ thống nhắc ôn đúng nhịp.\n\n"
                "Bạn muốn mở ngay phiên Pomodoro ngắn hay ôn trước 3 thẻ SM-2 đến hạn?"
            )
        elif slots.get("subject_label_vi"):
            draft = (
                f"### Pando ở đây tiếp sức cho {name} với môn {subj}!\n\n"
                f"Đang ngán hay chán **{subj}** là lúc não báo hiệu khối lượng đang hơi quá tải. Hãy giảm áp lực xuống mức tối thiểu:\n"
                f"1. Bật **Phòng Tập trung Pomodoro {mins} phút** đặt sẵn chủ đề **{subj}** kèm âm thanh *Mưa nhẹ*.\n"
                f"2. Chỉ chọn đúng **1 mục nhỏ nhất** (ví dụ: xem 1 thí nghiệm trực quan hoặc làm đúng 1 câu dễ) thay vì ép học cả chương.\n"
                "3. Xong phiên ngắn này bạn đã có ngay **+20 XP** và phá vỡ hoàn toàn sức ỳ ban đầu.\n\n"
                f"Bạn muốn vào ngay phiên Pomodoro {mins} phút hay để Pando đố nhẹ 1 câu **{subj}** đổi không khí?"
            )
        else:
            draft = (
                f"### Pando ở đây cổ vũ {name} nè!\n\n"
                "Mệt hay mất tập trung là chuyện rất bình thường khi não đang xử lý nhiều bài vở. Đừng ép mình học ngay 2 tiếng — hãy áp dụng **quy tắc 2 phút + Pomodoro**:\n"
                f"1. Mở **Phòng Tập trung Pomodoro**, chọn phiên ngắn **{mins} phút**.\n"
                "2. Bật âm thanh **Mưa nhẹ** hoặc **Thư viện ấm** để chặn xao nhãng.\n"
                "3. Viết đúng **1 việc nhỏ nhất** vào Checklist (ví dụ: *ôn 3 thẻ SM-2*). Xong 15 phút bạn đã có ngay **+20 XP** và lấy lại đà cực tốt!\n\n"
                "Bạn muốn bấm vào ngay phiên Pomodoro ngắn hay ôn nhẹ 3 thẻ SM-2 trước?"
            )
        action_links.append({"label": "Vào Phòng Tập trung Pomodoro", "route": "/student/focus"})
        action_links.append({"label": "Ôn nhẹ 3 thẻ SM-2", "route": "/student/review"})
        tool_cards.append(
            {
                "type": "OPEN_FOCUS",
                "label": f"Bắt đầu nhanh Pomodoro ({mins}p • {subj})",
                "minutes": mins,
                "subject_tag": subj,
                "route": focus_route,
            }
        )

    # 12. CHÀO HỎI & GIỚI THIỆU PANDO (DUAL-ROLE V8.3)
    else:
        route_label = system_kb.get_route_display_label(current_route)
        if role in ("TEACHER", "ADMIN"):
            pando_mood = "focus"
            role_title = "Trợ lý Quản trị Pando (V8.3)" if role == "ADMIN" else "Trợ lý Sư phạm Pando (V8.3)"
            draft = (
                f"### Chào {name}! Mình là {role_title}\n\n"
                f"Mình đang đồng hành cùng bạn tại **{context_title or route_label}** với bộ não NLP **16 ý định `.joblib`** và **Hybrid Dense-Sparse RAG (426 đoạn)**:\n"
                "1. **Phân tích Lớp, TT22 & Cảnh báo ML:** Xem phổ điểm *Tốt / Khá / Đạt / Chưa đạt*, học sinh `HIGH_RISK` và nhóm lỗi Bloom.\n"
                "2. **Kế hoạch Kèm cặp 1-1:** Tự khớp tên học sinh yếu (ví dụ *Đặng Quốc Bảo*), đọc 3 yếu tố SHAP âm và xuất lộ trình 3 bước.\n"
                "3. **Soạn Giáo án 5E & Ma trận Đề 2025:** Sinh khung bài dạy Công văn 3089 hoặc ma trận 3 Phần, lưu 1 chạm vào Kho Bản nháp.\n"
                "4. **Giao Nhiệm vụ 1 chạm:** Tạo thẳng bài giao vào lớp học của bạn, rà soát diễn đàn & hàng đợi Active Learning."
            )
            action_links.append({"label": "Mở Kho Bản nháp", "route": "#tutor:plan"})
            action_links.append({"label": "Xem Cảnh báo Lớp học", "route": "#tutor:reminders"})
        else:
            pando_mood = "wave"
            draft = (
                f"### Chào {name}! Mình là Gia sư AI Pando Pro (V8.3)\n\n"
                f"Mình nhận thấy bạn đang ở **{context_title or route_label}**. Mình tích hợp mô hình NLP **16 ý định `.joblib`**, **Hybrid Dense-Sparse RAG (426 đoạn)** và **Trí nhớ hội thoại đa lượt**:\n"
                "1. **Hướng dẫn hệ thống & Giải bài + KaTeX:** Bóc tách môn học/khối lớp, lập bảng so sánh và nhớ mạch hội thoại nối tiếp.\n"
                "2. **Mini-Quiz tương tác ngay trong chat:** Nói *\"Đố mình 1 câu Vật lý\"* để chọn đáp án trực tiếp (+10 XP).\n"
                "3. **Tool-Calling 1 chạm:** Lưu nhanh thẻ SM-2 hoặc mở Pomodoro đặt sẵn môn/phút.\n"
                "4. **Lập kế hoạch 1/3/7 ngày & Nhắc nhở chủ động:** Đọc trực tiếp dữ liệu ML, SM-2 và câu sai của bạn."
            )
            action_links.append({"label": "Xem nhắc nhở hôm nay", "route": "#tutor:reminders"})
            action_links.append({"label": "Tạo kế hoạch học tập", "route": "#tutor:plan"})

    # Bộ Chống Lặp Câu Trả lời (V8.4): tự chuyển Chế độ Đào sâu nếu trùng >= 0.72 với 2 tin assistant gần nhất
    draft, action_links, anti_repetition_triggered, anti_repetition_sim = apply_anti_repetition_guard(
        draft=draft,
        action_links=action_links,
        intent=intent,
        ctx=ctx,
        slots=slots,
        recent_history=recent_history,
        coach_domain=coach_domain,
        coach_sub_track=coach_sub_track,
        rbac_guarded=rbac_guarded,
    )

    # Không gọi Groq viết lại cho Mini-Quiz, AI RBAC Guard hoặc báo cáo/bản nháp Teacher Copilot để bảo đảm 100% số liệu & cấu trúc chuẩn xác
    skip_groq = rbac_guarded or intent == "QUIZ_ME_PRACTICE" or intent in TEACHER_INTENTS
    polished = (
        None
        if skip_groq
        else _polish_with_groq(
            user_message=message,
            intent_label_vi=intent_label_vi,
            grounded_draft=draft,
            full_name=name,
            recent_history=recent_history,
        )
    )
    if polished:
        reply_markdown = polished
        ai_source = "GROQ_TUTOR"
    else:
        reply_markdown = draft
        ai_source = "TUTOR_LOCAL_TRAINED"

    dedup_links: list[dict[str, str]] = []
    seen_r: set[str] = set()
    for lnk in action_links:
        if lnk["route"] not in seen_r:
            seen_r.add(lnk["route"])
            dedup_links.append(lnk)

    reasoning_trace: dict[str, Any] = {
        "intent": intent,
        "intent_label_vi": intent_label_vi,
        "confidence": float(intent_res["confidence"]),
        "disambiguated_from": intent_res.get("disambiguated_from"),
        "disambiguation_reason": intent_res.get("disambiguation_reason"),
        "normalized_query": normalized_msg,
        "coaching_domain": coach_domain,
        "coaching_scenario_id": coach_scenario_id,
        "anti_repetition_triggered": anti_repetition_triggered,
        "anti_repetition_similarity": anti_repetition_sim,
        "extracted_slots": slots,
        "memory_used": memory_used,
        "memory_topic": memory.get("last_topic") if memory_used else None,
        "rag_chunks_hit": len(citations),
        "top_rrf_score": citations[0].get("rrf_score") if citations else None,
        "retrieval_mode": "HYBRID_SPARSE_DENSE_RRF",
        "rbac_guarded": rbac_guarded,
    }

    return {
        "reply_markdown": reply_markdown,
        "pando_mood": pando_mood,
        "ai_source": ai_source,
        "action_links": dedup_links[:3],
        "citations": citations[:3],
        "interactive_quiz": interactive_quiz,
        "tool_cards": tool_cards[:2],
        "teacher_draft_preview": teacher_draft_preview,
        "quick_assignment_payload": quick_assignment_payload,
        "rbac_guarded": rbac_guarded,
        "reasoning_trace": reasoning_trace,
        "generated_plan_id": generated_plan_id,
    }
