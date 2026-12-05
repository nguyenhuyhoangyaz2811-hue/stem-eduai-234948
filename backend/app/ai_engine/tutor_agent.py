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

import logging
import re
from datetime import date, datetime, timezone
from typing import Any, Callable, Optional
from urllib.parse import quote

import httpx

from app.ai_engine import ml_predictor, ml_recommender, rag_engine, system_kb, tutor_slot_extractor
from app.ai_engine.tutor_intent_trainer import strip_vi_accents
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

        all_students = MLService.predict_all_students()
        high_risk_students = [s for s in all_students if s.get("risk_level") == "HIGH_RISK"]
        classrooms_count = int(
            (
                BaseRepository.fetch_one(
                    "SELECT COUNT(*) AS c FROM classrooms WHERE teacher_id = ?"
                    if role == "TEACHER"
                    else "SELECT COUNT(*) AS c FROM classrooms",
                    (uid,) if role == "TEACHER" else (),
                )
                or {}
            ).get("c")
            or 0
        )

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
        if hr:
            names = ", ".join(s["full_name"] for s in hr[:3])
            reminders.append(
                {
                    "id": "teacher_high_risk",
                    "priority": "HIGH",
                    "category": "Cảnh báo ML",
                    "title": f"{len(hr)} học sinh nhóm Nguy cơ cao (HIGH_RISK) cần hỗ trợ sớm",
                    "detail": f"Ưu tiên kiểm tra hồ sơ SHAP và giao bài củng cố cho: {names}.",
                    "target_route": "/ai-lab",
                    "action_label": "Mở Phòng Lab AI",
                }
            )
        reminders.append(
            {
                "id": "teacher_classrooms",
                "priority": "MEDIUM",
                "category": "Lớp học STEM",
                "title": f"Theo dõi Sổ điểm Thông tư 22 & nhiệm vụ ({ctx.get('classrooms_count', 0)} lớp)",
                "detail": "Kiểm tra bài nộp mới, chấm điểm thực hành TX/GK/CK hoặc phản hồi diễn đàn KaTeX.",
                "target_route": "/classrooms",
                "action_label": "Vào Lớp học",
            }
        )
        reminders.append(
            {
                "id": "teacher_exam_matrix",
                "priority": "LOW",
                "category": "Soạn đề 2025",
                "title": "Rà soát ngân hàng 21 đề thi chuẩn 2025 & hàng đợi Active Learning NLP",
                "detail": "Có thể sinh đề thích ứng theo Bloom hoặc duyệt mẫu NLP thực tế trên Phòng Lab AI.",
                "target_route": "/ai-lab",
                "action_label": "Mở Active Learning",
            }
        )
        urgent = sum(1 for r in reminders if r["priority"] in ("HIGH", "MEDIUM"))
        return {"reminders": reminders, "urgent_count": urgent}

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
) -> dict[str, Any]:
    """Xử lý toàn diện 12 ý định Agentic của Pando AI Tutor Pro kèm bộ nhớ đa lượt, Mini-Quiz, Tool-Calling & Reasoning Trace."""
    intent = intent_res["intent"]
    intent_label_vi = intent_res["intent_label_vi"]
    name = ctx["full_name"]
    role = ctx["role"]
    plain_msg = strip_vi_accents((message or "").lower())

    action_links: list[dict[str, str]] = []
    citations: list[dict[str, Any]] = []
    tool_cards: list[dict[str, Any]] = []
    interactive_quiz: Optional[dict[str, Any]] = None
    generated_plan_id: Optional[int] = None
    pando_mood = "wave"
    memory_used = False
    draft = ""

    effective_subject = slots.get("subject_code") or (
        memory.get("last_subject_code") if slots.get("is_followup_pronoun") else None
    )

    # 1. HƯỚNG DẪN SỬ DỤNG HỆ THỐNG
    if intent == "SYSTEM_HOWTO":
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

    # 2. GIẢI ĐÁP KIẾN THỨC & BÀI HỌC (HYBRID DENSE-SPARSE CHUNKED RAG)
    elif intent == "LESSON_CONCEPT_QA":
        pando_mood = "thinking"
        route_ctx = load_route_content_context(current_route)
        rag_query = message
        if route_ctx and len(message.split()) <= 10:
            rag_query = f"{message} {route_ctx['title']}"
        elif slots.get("is_followup_pronoun") and memory.get("has_memory") and memory.get("last_topic"):
            memory_used = True
            rag_query = f"{memory['last_topic']} {message}"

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
        draft = (
            f"### Chiến thuật gỡ câu sai & nâng điểm chuẩn 2025 cho {name}\n\n"
            f"- Hiện bạn có **{ctx['unresolved_mistakes']} câu sai tồn đọng**; yếu tố SHAP cần kéo lên mạnh nhất: {shap_hint}.\n"
            "- **Phần II Đúng/Sai chùm 4 ý (2025):** Tính điểm lũy tiến `1 ý = 0.10` · `2 ý = 0.25` · `3 ý = 0.50` · `4 ý = 1.00`. "
            "Đừng đoán vội — hãy kiểm tra điều kiện áp dụng công thức và đơn vị SI cho từng mệnh đề `a, b, c, d`.\n"
            "- **Công thức Thông tư 22:** $ĐTB_{mhk} = \\frac{\\sum TX + 2\\sum GK + 3\\sum CK}{n_{TX} + 2n_{GK} + 3n_{CK}}$ — điểm Giữa kỳ (×2) & Cuối kỳ (×3) quyết định xếp loại Tốt/Khá.\n"
            "- **Hành động nhanh:** Luyện lại toàn bộ câu sai trong Sổ tay rồi kiểm chứng bằng 1 đề thi 3 Phần."
        )
        action_links.append({"label": "Gỡ câu sai trong Sổ tay", "route": "/student/mistakes"})
        action_links.append({"label": "Luyện đề chuẩn 2025", "route": "/quizzes"})

    # 10. ĐỊNH HƯỚNG LẬP TRÌNH & TIẾNG ANH
    elif intent == "CODING_ENGLISH_COACH":
        pando_mood = "cheer"
        prefs = ctx.get("english_prefs") or {}
        comm_lv = prefs.get("comm_level") or "BASIC"
        draft = (
            f"### Tư vấn lộ trình Lập trình & Tiếng Anh cho {name}\n\n"
            f"- **Coding Academy:** Bạn đã hoàn thành **{ctx['coding_done']}/{ctx['coding_total']} bài**. "
            "Nếu mới bắt đầu hãy đi từ **Python** (cú pháp gọn) hoặc **HTML/CSS** (thấy giao diện ngay); nếu ôn thi Tin học/thuật toán hãy chọn **C/C++** hoặc **Java**.\n"
            f"- **English Studio:** Bạn đã hoàn thành **{ctx['english_done']}/{ctx['english_total']} bài** (mức giao tiếp hiện tại: `{comm_lv}`). "
            "Nếu mất gốc, chọn lộ trình **Giao tiếp từ ZERO (Pre-A1)** để nắm phát âm IPA & ghép câu `S–V–O`, sau đó tập mỗi ngày 5 câu trên **Phòng Luyện Nói** và 1 đoạn ngắn trên **Phòng Luyện Viết AI 4 tiêu chí**."
        )
        action_links.append({"label": "Mở Coding Academy", "route": "/coding"})
        action_links.append({"label": "Mở English Studio", "route": "/english"})

    # 11. TẬP TRUNG POMODORO & ĐỘNG LỰC HỌC
    elif intent == "FOCUS_MOTIVATION":
        pando_mood = "encourage"
        mins = int(slots.get("focus_minutes") or 15)
        subj = slots.get("subject_label_vi") or "Tự học STEM"
        focus_route = f"/student/focus?minutes={mins}&subject={quote(subj)}"
        draft = (
            f"### Pando ở đây cổ vũ {name} nè!\n\n"
            "Mệt hay mất tập trung là chuyện rất bình thường khi não đang xử lý nhiều bài vở. Đừng ép mình học ngay 2 tiếng — hãy áp dụng **quy tắc 2 phút + Pomodoro**:\n"
            f"1. Mở **Phòng Tập trung Pomodoro**, chọn phiên ngắn **{mins} phút**.\n"
            "2. Bật âm thanh **Mưa nhẹ** hoặc **Thư viện ấm** để chặn xao nhãng.\n"
            "3. Viết đúng **1 việc nhỏ nhất** vào Checklist (ví dụ: *ôn 3 thẻ SM-2*). Xong 15 phút bạn đã có ngay **+20 XP** và lấy lại đà cực tốt!"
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

    # 12. CHÀO HỎI & GIỚI THIỆU PANDO
    else:
        pando_mood = "wave"
        route_label = system_kb.get_route_display_label(current_route)
        draft = (
            f"### Chào {name}! Mình là Gia sư AI Pando Pro (V8.2)\n\n"
            f"Mình nhận thấy bạn đang ở **{context_title or route_label}**. Mình tích hợp mô hình NLP **12 ý định `.joblib`**, **Hybrid Dense-Sparse RAG (426 đoạn)** và **Trí nhớ hội thoại đa lượt**:\n"
            "1. **Hướng dẫn hệ thống & Giải bài + KaTeX:** Bóc tách môn học/khối lớp, lập bảng so sánh và nhớ mạch hội thoại nối tiếp.\n"
            "2. **Mini-Quiz tương tác ngay trong chat:** Nói *\"Đố mình 1 câu Vật lý\"* để chọn đáp án trực tiếp (+10 XP).\n"
            "3. **Tool-Calling 1 chạm:** Lưu nhanh thẻ SM-2 hoặc mở Pomodoro đặt sẵn môn/phút.\n"
            "4. **Lập kế hoạch 1/3/7 ngày & Nhắc nhở chủ động:** Đọc trực tiếp dữ liệu ML, SM-2 và câu sai của bạn."
        )
        action_links.append({"label": "Xem nhắc nhở hôm nay", "route": "#tutor:reminders"})
        action_links.append({"label": "Tạo kế hoạch học tập", "route": "#tutor:plan"})

    # Không gọi Groq viết lại cho Mini-Quiz để bảo đảm tuyệt đối không lộ đáp án hay làm rối đề
    polished = (
        None
        if intent == "QUIZ_ME_PRACTICE"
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
        "extracted_slots": slots,
        "memory_used": memory_used,
        "memory_topic": memory.get("last_topic") if memory_used else None,
        "rag_chunks_hit": len(citations),
        "top_rrf_score": citations[0].get("rrf_score") if citations else None,
        "retrieval_mode": "HYBRID_SPARSE_DENSE_RRF",
    }

    return {
        "reply_markdown": reply_markdown,
        "pando_mood": pando_mood,
        "ai_source": ai_source,
        "action_links": dedup_links[:3],
        "citations": citations[:3],
        "interactive_quiz": interactive_quiz,
        "tool_cards": tool_cards[:2],
        "reasoning_trace": reasoning_trace,
        "generated_plan_id": generated_plan_id,
    }
