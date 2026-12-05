"""
Nghiệp vụ Học tập Cá nhân hóa V2.0 -> V3.0:
- StudentHubPage (/api/student/overview)
- LessonDetailPage (/api/lessons/{id}/workspace [5E + Cornell Notes], /progress, /note)
- MistakeNotebookPage (/api/student/mistakes, /master)
- Tìm kiếm nhanh toàn cục Ctrl+K (/api/search)
"""

from __future__ import annotations

import json
from datetime import date, datetime, timedelta, timezone
from typing import Optional

from fastapi import HTTPException

from app.core.grading import answer_display, correct_answer_display, grade_answer
from app.core.sanitizer import sanitize_text
from app.core.security import education_level_of
from app.repositories.base_repo import BaseRepository


def _build_5e_fallback(lesson: dict) -> tuple[str, dict]:
    """Sinh cấu trúc 5E hợp lý từ learning_goal & title cho bài học chưa có dữ liệu 5E riêng."""
    engage = (lesson.get("engage_prompt") or "").strip()
    if not engage:
        goal = (lesson.get("learning_goal") or "").strip()
        engage = (
            f"Trong thực tiễn chủ đề **{lesson.get('topic_title', '')}**, hãy thử dự đoán cơ chế hoặc "
            f"quy luật định lượng giúp đạt mục tiêu: {goal}"
            if goal
            else f"Trước khi đọc lý thuyết bài **{lesson.get('title', '')}**, em hãy dự đoán những đại lượng chính nào tác động trực tiếp đến hiện tượng đang khảo sát?"
        )

    concept_check = None
    raw_cc = lesson.get("concept_check_json")
    if raw_cc:
        try:
            parsed = json.loads(raw_cc) if isinstance(raw_cc, str) else raw_cc
            if isinstance(parsed, dict) and parsed.get("question") and isinstance(parsed.get("options"), list):
                concept_check = parsed
        except Exception:
            concept_check = None

    if not concept_check:
        concept_check = {
            "question": f"Mục tiêu trọng tâm nhất em cần nắm vững sau khi học xong chuyên đề '{lesson.get('title', '')}' là gì?",
            "options": [
                "Hiểu bản chất khái niệm, công thức định lượng và vận dụng giải bài tập thực tế",
                "Chỉ ghi nhớ kết quả mẫu mà không cần quan tâm điều kiện áp dụng",
                "Bỏ qua phần thực nghiệm kiểm chứng trên phòng mô phỏng",
            ],
            "correct_index": 0,
            "explanation": "Học tập STEM hiệu quả đòi hỏi gắn lý thuyết, công thức định lượng với kiểm chứng thực nghiệm và vận dụng.",
        }
    return engage, concept_check


class LearningService:
    # =========================================================================
    # 1. TRANG CHỦ HỌC SINH (STUDENT HUB OVERVIEW)
    # =========================================================================
    @staticmethod
    def _compute_streak_days(user_id: int) -> int:
        rows = BaseRepository.fetch_all(
            """
            SELECT DATE(submitted_at) AS d FROM quiz_submissions WHERE user_id = ?
            UNION
            SELECT DATE(created_at) AS d FROM sim_interactions WHERE user_id = ?
            UNION
            SELECT DATE(last_accessed_at) AS d FROM lesson_progress WHERE user_id = ?
            UNION
            SELECT SUBSTR(completed_at, 1, 10) AS d FROM focus_sessions WHERE user_id = ? AND status = 'COMPLETED'
            """,
            (user_id, user_id, user_id, user_id),
        )
        active_dates: set[date] = set()
        for r in rows:
            raw_d = r.get("d")
            if not raw_d:
                continue
            try:
                active_dates.add(date.fromisoformat(str(raw_d)[:10]))
            except ValueError:
                continue
        if not active_dates:
            return 0

        latest = max(active_dates)
        today = datetime.now().date()
        anchor = latest if (today - latest).days <= 1 else latest
        streak = 0
        cursor = anchor
        while cursor in active_dates:
            streak += 1
            cursor -= timedelta(days=1)
        return streak

    @staticmethod
    def get_student_overview(current_user: dict) -> dict:
        uid = current_user["user_id"]
        profile_row = BaseRepository.fetch_one(
            "SELECT grade_level, preferred_textbook FROM users WHERE user_id = ?", (uid,)
        ) or {}
        current_grade = int(profile_row.get("grade_level") or current_user.get("grade_level") or 10)
        education_level = education_level_of(current_grade)
        preferred_textbook = profile_row.get("preferred_textbook") or "KNTT"
        # Phạm vi khối của cấp học hiện tại (THCS 6–9 / THPT 10–12) dùng cho đếm bài theo môn
        level_lo, level_hi = (6, 9) if education_level == "THCS" else (10, 12)
        subjects = BaseRepository.fetch_all(
            "SELECT subject_id, code, name, accent_color FROM stem_subjects ORDER BY subject_id ASC"
        )
        subject_progress: list[dict] = []
        for s in subjects:
            sid = s["subject_id"]
            total_lessons = BaseRepository.fetch_one(
                """
                SELECT COUNT(*) AS c FROM lessons l
                JOIN topics t ON t.topic_id = l.topic_id
                WHERE t.subject_id = ? AND l.status = 'PUBLISHED'
                """,
                (sid,),
            )["c"]
            completed_lessons = BaseRepository.fetch_one(
                """
                SELECT COUNT(*) AS c FROM lesson_progress lp
                JOIN lessons l ON l.lesson_id = lp.lesson_id
                JOIN topics t ON t.topic_id = l.topic_id
                WHERE lp.user_id = ? AND lp.is_completed = 1 AND t.subject_id = ?
                """,
                (uid, sid),
            )["c"]
            level_total = BaseRepository.fetch_one(
                """
                SELECT COUNT(*) AS c FROM lessons l
                JOIN topics t ON t.topic_id = l.topic_id
                WHERE t.subject_id = ? AND l.status = 'PUBLISHED' AND t.grade_level BETWEEN ? AND ?
                """,
                (sid, level_lo, level_hi),
            )["c"]
            level_completed = BaseRepository.fetch_one(
                """
                SELECT COUNT(*) AS c FROM lesson_progress lp
                JOIN lessons l ON l.lesson_id = lp.lesson_id
                JOIN topics t ON t.topic_id = l.topic_id
                WHERE lp.user_id = ? AND lp.is_completed = 1 AND t.subject_id = ?
                  AND t.grade_level BETWEEN ? AND ?
                """,
                (uid, sid, level_lo, level_hi),
            )["c"]
            quiz_stat = BaseRepository.fetch_one(
                """
                SELECT COALESCE(ROUND(AVG(qs.score), 2), 0) AS avg_score,
                       COUNT(DISTINCT CASE WHEN qs.score >= q.pass_score THEN q.quiz_id END) AS passed_quizzes,
                       COUNT(*) AS attempts
                FROM quiz_submissions qs
                JOIN quizzes q ON q.quiz_id = qs.quiz_id
                JOIN lessons l ON l.lesson_id = q.lesson_id
                JOIN topics t ON t.topic_id = l.topic_id
                WHERE qs.user_id = ? AND t.subject_id = ?
                """,
                (uid, sid),
            )
            subject_progress.append({
                "subject_id": sid,
                "code": s["code"],
                "name": s["name"],
                "accent_color": s["accent_color"],
                "completed_lessons": int(completed_lessons or 0),
                "total_lessons": int(total_lessons or 0),
                "level_completed_lessons": int(level_completed or 0),
                "level_total_lessons": int(level_total or 0),
                "passed_quizzes": int(quiz_stat["passed_quizzes"] or 0),
                "attempts": int(quiz_stat["attempts"] or 0),
                "avg_score": float(quiz_stat["avg_score"] or 0.0),
            })

        recent_lessons = BaseRepository.fetch_all(
            """
            SELECT l.lesson_id, l.title, l.duration_min, t.title AS topic_title, t.grade_level,
                   t.difficulty, s.code AS subject_code, s.name AS subject_name,
                   lp.is_completed, lp.last_accessed_at,
                   (SELECT sim_id FROM simulations sim WHERE sim.lesson_id = l.lesson_id LIMIT 1) AS sim_id,
                   (SELECT quiz_id FROM quizzes qz WHERE qz.lesson_id = l.lesson_id AND qz.is_active = 1 LIMIT 1) AS quiz_id
            FROM lesson_progress lp
            JOIN lessons l ON l.lesson_id = lp.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            WHERE lp.user_id = ?
            ORDER BY lp.is_completed ASC, lp.last_accessed_at DESC
            LIMIT 4
            """,
            (uid,),
        )

        starter_grade = current_grade
        starter_lessons = BaseRepository.fetch_all(
            """
            SELECT l.lesson_id, l.title, l.duration_min, COALESCE(l.semester, 1) AS semester,
                   t.title AS topic_title, t.grade_level,
                   t.difficulty, s.code AS subject_code, s.name AS subject_name,
                   COALESCE((SELECT sim_id FROM simulations sim WHERE sim.lesson_id = l.lesson_id LIMIT 1), l.linked_sim_id) AS sim_id,
                   (SELECT quiz_id FROM quizzes qz WHERE qz.lesson_id = l.lesson_id AND qz.is_active = 1 LIMIT 1) AS quiz_id
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            WHERE l.status = 'PUBLISHED'
            ORDER BY CASE WHEN t.grade_level = ? THEN 0 ELSE 1 END,
                     ABS(t.grade_level - ?) ASC,
                     COALESCE(l.semester, 1) ASC,
                     l.lesson_id ASC
            LIMIT 4
            """,
            (starter_grade, starter_grade),
        )

        mistakes = LearningService.list_student_mistakes(current_user, status_filter="pending")

        latest_ai_rec = BaseRepository.fetch_one(
            """
            SELECT ar.*, t.title AS topic_title, sub.code AS subject_code
            FROM ai_recommendations ar
            JOIN topics t ON t.topic_id = ar.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            WHERE ar.user_id = ?
            ORDER BY ar.rec_id DESC LIMIT 1
            """,
            (uid,),
        )
        if latest_ai_rec:
            try:
                latest_ai_rec["recommended_items_list"] = json.loads(latest_ai_rec["recommended_items"])
            except Exception:
                latest_ai_rec["recommended_items_list"] = []

        total_submissions = sum(item["attempts"] for item in subject_progress)
        total_sims = BaseRepository.fetch_one(
            "SELECT COUNT(*) AS c FROM sim_interactions WHERE user_id = ?", (uid,)
        )["c"]
        today_iso = date.today().isoformat()
        focus_agg = BaseRepository.fetch_one(
            """
            SELECT
                COALESCE(SUM(CASE WHEN SUBSTR(completed_at, 1, 10) = ? THEN focus_minutes ELSE 0 END), 0) AS today_minutes,
                COALESCE(SUM(focus_minutes), 0) AS total_minutes,
                COUNT(*) AS completed_sessions
            FROM focus_sessions
            WHERE user_id = ? AND status = 'COMPLETED'
            """,
            (today_iso, uid),
        ) or {}
        focus_completed_sessions = int(focus_agg.get("completed_sessions") or 0)
        has_activity = bool(
            recent_lessons or total_submissions > 0 or total_sims > 0 or focus_completed_sessions > 0
        )

        from app.services.portfolio_service import _build_activity_heatmap_84_days

        activity_heatmap = _build_activity_heatmap_84_days(uid)

        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        due_row = BaseRepository.fetch_one(
            "SELECT COUNT(*) AS c FROM review_cards WHERE user_id = ? AND next_review_at <= ?",
            (uid, now_str),
        )
        total_cards_row = BaseRepository.fetch_one(
            "SELECT COUNT(*) AS c FROM review_cards WHERE user_id = ?", (uid,)
        )
        # Nếu học sinh chưa mở SM-2 lần nào, hiển thị số lượng 12 thẻ khởi tạo sẵn sàng ôn
        due_review_count = (
            12
            if int((total_cards_row or {}).get("c") or 0) == 0
            else int((due_row or {}).get("c") or 0)
        )

        return {
            "has_activity": has_activity,
            "profile_context": {
                "grade_level": current_grade,
                "education_level": education_level,
                "preferred_textbook": preferred_textbook,
            },
            "current_grade": current_grade,
            "education_level": education_level,
            "preferred_textbook": preferred_textbook,
            "streak_days": LearningService._compute_streak_days(uid),
            "total_submissions": total_submissions,
            "total_sim_interactions": int(total_sims or 0),
            "pending_mistakes_count": len(mistakes),
            "due_review_count": due_review_count,
            "subject_progress": subject_progress,
            "recent_lessons": recent_lessons,
            "starter_lessons": starter_lessons,
            "latest_ai_rec": latest_ai_rec,
            "activity_heatmap": activity_heatmap,
            "focus_summary": {
                "today_minutes": int(focus_agg.get("today_minutes") or 0),
                "total_minutes": int(focus_agg.get("total_minutes") or 0),
                "completed_sessions": focus_completed_sessions,
            },
        }

    # =========================================================================
    # 2. KHÔNG GIAN BÀI HỌC 5E & GHI CHÚ CORNELL (LESSON WORKSPACE)
    # =========================================================================
    @staticmethod
    def get_lesson_workspace(lesson_id: int, current_user: dict) -> dict:
        uid = current_user["user_id"]
        lesson = BaseRepository.fetch_one(
            """
            SELECT l.*, t.title AS topic_title, t.grade_level, t.difficulty, t.learning_goal,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.name, s.name) AS discipline_name,
                   COALESCE(d.accent_color, s.accent_color) AS discipline_color,
                   s.subject_id, s.code AS subject_code, s.name AS subject_name, s.accent_color,
                   u.full_name AS author_name
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            JOIN users u ON u.user_id = l.author_id
            WHERE l.lesson_id = ?
            """,
            (lesson_id,),
        )
        if not lesson:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học yêu cầu.")

        from app.services.curriculum_service import enrich_lesson_gdpt_metadata

        lesson = enrich_lesson_gdpt_metadata(lesson)
        engage_prompt, concept_check = _build_5e_fallback(lesson)
        lesson["engage_prompt"] = engage_prompt
        lesson["concept_check"] = concept_check

        BaseRepository.execute(
            """
            INSERT INTO lesson_progress (user_id, lesson_id, is_completed, last_accessed_at)
            VALUES (?, ?, 0, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, lesson_id) DO UPDATE SET last_accessed_at = CURRENT_TIMESTAMP
            """,
            (uid, lesson_id),
        )

        progress = BaseRepository.fetch_one(
            "SELECT is_completed, last_accessed_at, completed_at FROM lesson_progress WHERE user_id = ? AND lesson_id = ?",
            (uid, lesson_id),
        )
        note_row = BaseRepository.fetch_one(
            "SELECT content, COALESCE(key_formulas, '') AS key_formulas, updated_at FROM lesson_notes WHERE user_id = ? AND lesson_id = ?",
            (uid, lesson_id),
        )
        simulation = BaseRepository.fetch_one(
            "SELECT sim_id, sim_type, title, guide_text FROM simulations WHERE lesson_id = ?",
            (lesson_id,),
        )
        if not simulation and lesson.get("linked_sim_id"):
            simulation = BaseRepository.fetch_one(
                "SELECT sim_id, sim_type, title, guide_text FROM simulations WHERE sim_id = ?",
                (lesson["linked_sim_id"],),
            )
        quizzes = BaseRepository.fetch_all(
            """
            SELECT q.quiz_id, q.title, q.time_limit_min, q.pass_score,
                   (SELECT COUNT(*) FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS question_count
            FROM quizzes q
            WHERE q.lesson_id = ? AND q.is_active = 1
            ORDER BY q.quiz_id ASC
            """,
            (lesson_id,),
        )
        prev_lesson = BaseRepository.fetch_one(
            "SELECT lesson_id, title FROM lessons WHERE lesson_id < ? AND status = 'PUBLISHED' ORDER BY lesson_id DESC LIMIT 1",
            (lesson_id,),
        )
        next_lesson = BaseRepository.fetch_one(
            "SELECT lesson_id, title FROM lessons WHERE lesson_id > ? AND status = 'PUBLISHED' ORDER BY lesson_id ASC LIMIT 1",
            (lesson_id,),
        )

        return {
            "lesson": lesson,
            "progress": progress or {"is_completed": 0, "last_accessed_at": None, "completed_at": None},
            "note": note_row or {"content": "", "key_formulas": "", "updated_at": None},
            "simulation": simulation,
            "quizzes": quizzes,
            "prev_lesson": prev_lesson,
            "next_lesson": next_lesson,
        }

    @staticmethod
    def update_lesson_progress(lesson_id: int, is_completed: bool, current_user: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT lesson_id FROM lessons WHERE lesson_id = ?", (lesson_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học.")
        uid = current_user["user_id"]
        flag = 1 if is_completed else 0
        BaseRepository.execute(
            """
            INSERT INTO lesson_progress (user_id, lesson_id, is_completed, last_accessed_at, completed_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP, CASE WHEN ? = 1 THEN CURRENT_TIMESTAMP ELSE NULL END)
            ON CONFLICT(user_id, lesson_id) DO UPDATE SET
                is_completed = excluded.is_completed,
                last_accessed_at = CURRENT_TIMESTAMP,
                completed_at = CASE WHEN excluded.is_completed = 1 THEN CURRENT_TIMESTAMP ELSE NULL END
            """,
            (uid, lesson_id, flag, flag),
        )
        if flag == 1:
            from app.services.gamification_service import GamificationService, XP_REWARDS

            GamificationService.award_xp(
                user_id=uid,
                event_type="LESSON_COMPLETE",
                xp_amount=XP_REWARDS["LESSON_COMPLETE"],
                description=f"Hoàn thành bài học 5E #{lesson_id}",
                reference_key=f"lesson:{lesson_id}",
            )
        return BaseRepository.fetch_one(
            "SELECT lesson_id, is_completed, completed_at FROM lesson_progress WHERE user_id = ? AND lesson_id = ?",
            (uid, lesson_id),
        )

    @staticmethod
    def upsert_lesson_note(
        lesson_id: int,
        raw_content: str,
        current_user: dict,
        raw_key_formulas: Optional[str] = None,
    ) -> dict:
        if not BaseRepository.fetch_one("SELECT lesson_id FROM lessons WHERE lesson_id = ?", (lesson_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học.")
        uid = current_user["user_id"]
        cleaned_content = "" if not (raw_content or "").strip() else sanitize_text(raw_content)
        cleaned_formulas = (
            None
            if raw_key_formulas is None
            else ("" if not raw_key_formulas.strip() else sanitize_text(raw_key_formulas))
        )

        BaseRepository.execute(
            """
            INSERT INTO lesson_notes (user_id, lesson_id, content, key_formulas, updated_at)
            VALUES (?, ?, ?, COALESCE(?, ''), CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, lesson_id) DO UPDATE SET
                content = excluded.content,
                key_formulas = CASE WHEN ? IS NOT NULL THEN excluded.key_formulas ELSE lesson_notes.key_formulas END,
                updated_at = CURRENT_TIMESTAMP
            """,
            (uid, lesson_id, cleaned_content, cleaned_formulas, cleaned_formulas),
        )
        return BaseRepository.fetch_one(
            "SELECT lesson_id, content, COALESCE(key_formulas, '') AS key_formulas, updated_at FROM lesson_notes WHERE user_id = ? AND lesson_id = ?",
            (uid, lesson_id),
        )

    # =========================================================================
    # 3. SỔ TAY CÂU SAI & ĐỀ ÔN TẬP TỰ ĐỘNG (MISTAKE NOTEBOOK)
    # =========================================================================
    @staticmethod
    def list_student_mistakes(
        current_user: dict,
        subject_id: Optional[int] = None,
        status_filter: Optional[str] = None,
    ) -> list[dict]:
        uid = current_user["user_id"]
        submissions = BaseRepository.fetch_all(
            """
            SELECT submission_id, quiz_id, answers_json, submitted_at
            FROM quiz_submissions
            WHERE user_id = ?
            ORDER BY submission_id ASC
            """,
            (uid,),
        )
        if not submissions:
            return []

        quiz_ids = sorted({int(s["quiz_id"]) for s in submissions})
        placeholders = ",".join("?" for _ in quiz_ids)
        questions = BaseRepository.fetch_all(
            f"""
            SELECT qs.*, q.title AS quiz_title, q.lesson_id, l.title AS lesson_title,
                   t.title AS topic_title, sub.subject_id, sub.code AS subject_code, sub.name AS subject_name
            FROM questions qs
            JOIN quizzes q ON q.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            WHERE qs.quiz_id IN ({placeholders})
            ORDER BY qs.question_id ASC
            """,
            tuple(quiz_ids),
        )
        by_quiz: dict[int, list[dict]] = {}
        for q in questions:
            by_quiz.setdefault(int(q["quiz_id"]), []).append(q)

        resolutions = BaseRepository.fetch_all(
            "SELECT question_id, is_mastered, resolved_at FROM mistake_resolutions WHERE user_id = ?",
            (uid,),
        )
        res_map = {int(r["question_id"]): r for r in resolutions}

        mistake_stats: dict[int, dict] = {}
        for sub in submissions:
            try:
                ans_map = json.loads(sub["answers_json"] or "{}")
            except Exception:
                ans_map = {}
            for q in by_quiz.get(int(sub["quiz_id"]), []):
                qid = int(q["question_id"])
                raw_ans = ans_map.get(str(qid))
                is_ok, _ = grade_answer(q, raw_ans)
                if not is_ok:
                    entry = mistake_stats.get(qid)
                    if not entry:
                        entry = {"question": q, "wrong_count": 0, "last_wrong_answer": None, "last_wrong_at": None}
                        mistake_stats[qid] = entry
                    entry["wrong_count"] += 1
                    entry["last_wrong_answer"] = raw_ans
                    entry["last_wrong_at"] = sub["submitted_at"]

        items: list[dict] = []
        for qid, info in mistake_stats.items():
            q = info["question"]
            if subject_id and int(q["subject_id"]) != int(subject_id):
                continue
            res_info = res_map.get(qid)
            is_mastered = int(res_info["is_mastered"]) if res_info else 0
            if status_filter == "pending" and is_mastered == 1:
                continue
            if status_filter == "mastered" and is_mastered == 0:
                continue

            from app.services.tt22_grading_service import parse_sub_items

            sub_items_safe = [
                {"key": it["key"], "text": it["text"]}
                for it in parse_sub_items(q.get("sub_items_json"))
            ]
            items.append({
                "question_id": qid,
                "quiz_id": q["quiz_id"],
                "quiz_title": q["quiz_title"],
                "lesson_id": q["lesson_id"],
                "lesson_title": q["lesson_title"],
                "topic_title": q["topic_title"],
                "subject_id": q["subject_id"],
                "subject_code": q["subject_code"],
                "subject_name": q["subject_name"],
                "question_type": q.get("question_type") or "MCQ",
                "exam_part": int(q.get("exam_part") or 1),
                "sub_items": sub_items_safe,
                "bloom_level": q.get("bloom_level") or "UNDERSTAND",
                "content": q["content"],
                "option_a": q["option_a"],
                "option_b": q["option_b"],
                "option_c": q["option_c"],
                "option_d": q["option_d"],
                "difficulty": q["difficulty"],
                "weight": q["weight"],
                "unit": q.get("unit"),
                "tolerance": q.get("tolerance"),
                "hint": q.get("hint"),
                "explanation": q["explanation"],
                "wrong_count": info["wrong_count"],
                "last_wrong_display": answer_display(q, info["last_wrong_answer"]),
                "correct_display": correct_answer_display(q),
                "last_wrong_at": info["last_wrong_at"],
                "is_mastered": is_mastered,
                "resolved_at": res_info["resolved_at"] if res_info else None,
            })

        items.sort(key=lambda x: (x["is_mastered"], -x["wrong_count"], x["question_id"]))
        return items

    @staticmethod
    def set_mistake_mastered(question_id: int, is_mastered: bool, current_user: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT question_id FROM questions WHERE question_id = ?", (question_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi.")
        uid = current_user["user_id"]
        flag = 1 if is_mastered else 0
        BaseRepository.execute(
            """
            INSERT INTO mistake_resolutions (user_id, question_id, is_mastered, resolved_at)
            VALUES (?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, question_id) DO UPDATE SET
                is_mastered = excluded.is_mastered,
                resolved_at = CURRENT_TIMESTAMP
            """,
            (uid, question_id, flag),
        )
        return {
            "question_id": question_id,
            "is_mastered": flag,
        }

    # =========================================================================
    # 4. TÌM KIẾM NHANH TOÀN CỤC (COMMAND SEARCH CTRL + K)
    # =========================================================================
    @staticmethod
    def global_search(query: str, current_user: Optional[dict] = None) -> dict:
        keyword = (query or "").strip()
        if not keyword:
            return {
                "query": "",
                "lessons": [],
                "topics": [],
                "quizzes": [],
                "simulations": [],
                "coding": [],
                "english": [],
                "documents": [],
            }
        like_q = f"%{keyword}%"

        lessons = BaseRepository.fetch_all(
            """
            SELECT l.lesson_id, l.title, t.grade_level, s.code AS subject_code
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            WHERE l.status = 'PUBLISHED'
              AND (PY_LOWER(l.title) LIKE PY_LOWER(?) OR PY_LOWER(l.content_md) LIKE PY_LOWER(?))
            ORDER BY l.lesson_id ASC LIMIT 6
            """,
            (like_q, like_q),
        )
        topics = BaseRepository.fetch_all(
            """
            SELECT t.topic_id, t.title, t.grade_level, s.subject_id, s.code AS subject_code
            FROM topics t
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            WHERE PY_LOWER(t.title) LIKE PY_LOWER(?) OR PY_LOWER(COALESCE(t.learning_goal, '')) LIKE PY_LOWER(?)
            ORDER BY t.topic_id ASC LIMIT 6
            """,
            (like_q, like_q),
        )
        quizzes = BaseRepository.fetch_all(
            """
            SELECT q.quiz_id, q.title, q.time_limit_min, s.code AS subject_code
            FROM quizzes q
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            WHERE q.is_active = 1
              AND (
                PY_LOWER(q.title) LIKE PY_LOWER(?)
                OR PY_LOWER(l.title) LIKE PY_LOWER(?)
                OR PY_LOWER(t.title) LIKE PY_LOWER(?)
              )
            ORDER BY q.quiz_id ASC LIMIT 6
            """,
            (like_q, like_q, like_q),
        )
        simulations = BaseRepository.fetch_all(
            """
            SELECT sim.sim_id, sim.lesson_id, sim.title, sim.sim_type, s.code AS subject_code
            FROM simulations sim
            JOIN lessons l ON l.lesson_id = sim.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            WHERE PY_LOWER(sim.title) LIKE PY_LOWER(?) OR PY_LOWER(COALESCE(sim.guide_text, '')) LIKE PY_LOWER(?)
            ORDER BY sim.sim_id ASC LIMIT 6
            """,
            (like_q, like_q),
        )
        coding = BaseRepository.fetch_all(
            """
            SELECT cl.lesson_id, cl.slug, cl.title, cl.level_code,
                   ct.name AS track_name, ct.slug AS track_slug
            FROM coding_lessons cl
            JOIN coding_tracks ct ON ct.track_id = cl.track_id
            WHERE PY_LOWER(cl.title) LIKE PY_LOWER(?)
               OR PY_LOWER(cl.summary) LIKE PY_LOWER(?)
               OR PY_LOWER(ct.name) LIKE PY_LOWER(?)
            ORDER BY ct.sort_order ASC, cl.order_index ASC LIMIT 6
            """,
            (like_q, like_q, like_q),
        )
        english = BaseRepository.fetch_all(
            """
            SELECT el.lesson_id, el.slug, el.title, el.cefr_level, el.grade_number,
                   el.cert_code, et.name AS track_name, et.category
            FROM english_lessons el
            JOIN english_tracks et ON et.track_id = el.track_id
            WHERE PY_LOWER(el.title) LIKE PY_LOWER(?)
               OR PY_LOWER(el.summary) LIKE PY_LOWER(?)
               OR PY_LOWER(et.name) LIKE PY_LOWER(?)
               OR PY_LOWER(COALESCE(el.cert_code, '')) LIKE PY_LOWER(?)
            ORDER BY et.sort_order ASC, el.order_index ASC LIMIT 6
            """,
            (like_q, like_q, like_q, like_q),
        )

        # Tài liệu AI cá nhân: chống IDOR tuyệt đối — CHỈ tìm trong study_documents của chính current_user
        documents: list[dict] = []
        if current_user and current_user.get("user_id") is not None:
            documents = BaseRepository.fetch_all(
                """
                SELECT doc_id, filename, file_type, subject_tag, word_count
                FROM study_documents
                WHERE user_id = ?
                  AND (
                    PY_LOWER(filename) LIKE PY_LOWER(?)
                    OR PY_LOWER(COALESCE(subject_tag, '')) LIKE PY_LOWER(?)
                    OR PY_LOWER(COALESCE(raw_excerpt, '')) LIKE PY_LOWER(?)
                  )
                ORDER BY doc_id DESC LIMIT 5
                """,
                (int(current_user["user_id"]), like_q, like_q, like_q),
            )

        return {
            "query": keyword,
            "lessons": lessons,
            "topics": topics,
            "quizzes": quizzes,
            "simulations": simulations,
            "coding": coding,
            "english": english,
            "documents": documents,
        }
