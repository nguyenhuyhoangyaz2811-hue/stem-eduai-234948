"""
Dịch vụ Sư phạm Chuyên sâu V3.0 (PedagogyService):
- Gia sư Socratic 3 tầng (/api/quizzes/{id}/socratic-hint)
- Siêu nhận thức phân tích lỗi sai (/api/student/reflections)
- Hồ sơ năng lực 2 chiều Bloom + Lỗi sai + Kế hoạch hôm nay (/api/student/pedagogy-profile)
- Kho Thẻ Công thức & Câu sai Ôn tập Ngắt quãng SM-2 (/api/student/review-cards)
- Trình sinh đề thi phân hóa theo Ma trận Bloom (/api/quizzes/generate-adaptive)
- Phân tích sư phạm toàn lớp & Cảnh báo học sinh cần hỗ trợ (/api/dashboard/pedagogy-insights)
"""

from __future__ import annotations

import json
import random
from datetime import datetime, timezone
from typing import Dict, List, Optional

from fastapi import HTTPException

from app.ai_engine.socratic_tutor import generate_socratic_hint
from app.ai_engine.spaced_repetition import calculate_sm2
from app.core.database import get_db_connection
from app.core.grading import correct_answer_display, grade_answer
from app.core.migrations import DEFAULT_STEM_FLASHCARDS
from app.core.sanitizer import sanitize_optional, sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.pedagogy import (
    AdaptiveQuizGenerateRequest,
    ErrorReflectionCreate,
    ReviewCardCreate,
)

BLOOM_LEVELS = (
    ("REMEMBER", "Biết"),
    ("UNDERSTAND", "Hiểu"),
    ("APPLY", "Vận dụng"),
    ("ANALYZE", "Vận dụng cao"),
)

ERROR_CATEGORIES = (
    ("CONCEPT_GAP", "Chưa nắm vững khái niệm"),
    ("FORMULA_ERROR", "Nhầm công thức / phép biến đổi"),
    ("UNIT_CALC_ERROR", "Sai tính toán / đổi đơn vị"),
    ("MISREAD_PROMPT", "Đọc sót điều kiện đề bài"),
)


def _block_idor(
    current_user: dict, entity_name: str, entity_id: int, details: str, ip_address: str = "127.0.0.1"
) -> None:
    BaseRepository.log_audit(
        user_id=current_user["user_id"],
        action_type="BLOCK_403",
        entity_name=entity_name,
        entity_id=entity_id,
        details=details,
        ip_address=ip_address,
    )
    raise HTTPException(
        status_code=403,
        detail="Không được phép truy cập hoặc sửa đổi dữ liệu học tập của tài khoản khác.",
    )


class PedagogyService:
    # =========================================================================
    # 1. GIA SƯ SOCRATIC 3 TẦNG
    # =========================================================================
    @staticmethod
    def get_socratic_hint(quiz_id: int, question_id: int, level: int) -> dict:
        row = BaseRepository.fetch_one(
            """
            SELECT qs.*, t.title AS topic_title
            FROM questions qs
            JOIN quizzes q ON q.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            WHERE qs.question_id = ? AND qs.quiz_id = ?
            """,
            (question_id, quiz_id),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Câu hỏi không thuộc đề kiểm tra này.")
        return generate_socratic_hint(row, level=level, topic_title=row.get("topic_title") or "")

    # =========================================================================
    # 2. SIÊU NHẬN THỨC PHÂN TÍCH NGUYÊN NHÂN LỖI SAI (ERROR REFLECTIONS)
    # =========================================================================
    @staticmethod
    def upsert_error_reflection(
        payload: ErrorReflectionCreate,
        current_user: dict,
        ip_address: str = "127.0.0.1",
    ) -> dict:
        sub = BaseRepository.fetch_one(
            "SELECT submission_id, user_id, quiz_id FROM quiz_submissions WHERE submission_id = ?",
            (payload.submission_id,),
        )
        if not sub:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài nộp cần gắn thẻ lỗi.")
        if int(sub["user_id"]) != int(current_user["user_id"]):
            _block_idor(
                current_user,
                "IDOR_REFLECTION",
                payload.submission_id,
                f"Chặn IDOR: {current_user['username']} cố gắn thẻ lỗi cho bài nộp #{payload.submission_id} của user #{sub['user_id']}",
                ip_address=ip_address,
            )

        q = BaseRepository.fetch_one(
            "SELECT question_id FROM questions WHERE question_id = ? AND quiz_id = ?",
            (payload.question_id, sub["quiz_id"]),
        )
        if not q:
            raise HTTPException(status_code=404, detail="Câu hỏi không thuộc bài nộp này.")

        clean_note = sanitize_optional(payload.note)
        BaseRepository.execute(
            """
            INSERT INTO error_reflections (user_id, submission_id, question_id, error_category, note)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(user_id, submission_id, question_id) DO UPDATE SET
                error_category = excluded.error_category,
                note = excluded.note,
                created_at = CURRENT_TIMESTAMP
            """,
            (
                current_user["user_id"],
                payload.submission_id,
                payload.question_id,
                payload.error_category,
                clean_note,
            ),
        )
        return BaseRepository.fetch_one(
            """
            SELECT * FROM error_reflections
            WHERE user_id = ? AND submission_id = ? AND question_id = ?
            """,
            (current_user["user_id"], payload.submission_id, payload.question_id),
        )

    # =========================================================================
    # 3. ÔN TẬP NGẮT QUÃNG SM-2 & THẺ CÔNG THỨC STEM (REVIEW CARDS)
    # =========================================================================
    @staticmethod
    def ensure_default_flashcards(user_id: int) -> None:
        """Tự động nạp 12 thẻ công thức chuẩn GDPT 2018 cho tài khoản trong lần đầu truy cập SM-2."""
        existing = BaseRepository.fetch_one(
            "SELECT COUNT(*) AS cnt FROM review_cards WHERE user_id = ?",
            (user_id,),
        )
        if existing and int(existing["cnt"]) > 0:
            return

        subjects = BaseRepository.fetch_all("SELECT subject_id, code FROM stem_subjects")
        sub_map = {s["code"]: s["subject_id"] for s in subjects}

        conn = get_db_connection()
        try:
            for code, front_md, back_md in DEFAULT_STEM_FLASHCARDS:
                conn.execute(
                    """
                    INSERT INTO review_cards (
                        user_id, subject_id, source_type, front_md, back_md,
                        ease_factor, interval_days, repetitions, next_review_at
                    )
                    VALUES (?, ?, 'FLASHCARD', ?, ?, 2.5, 0, 0, CURRENT_TIMESTAMP)
                    """,
                    (user_id, sub_map.get(code), front_md, back_md),
                )
            conn.commit()
        finally:
            conn.close()

    @staticmethod
    def list_review_cards(
        current_user: dict,
        due_only: bool = True,
        subject_id: Optional[int] = None,
    ) -> dict:
        uid = current_user["user_id"]
        PedagogyService.ensure_default_flashcards(uid)

        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        where = ["rc.user_id = ?"]
        params: list = [uid]
        if subject_id:
            where.append("rc.subject_id = ?")
            params.append(subject_id)
        if due_only:
            where.append("rc.next_review_at <= ?")
            params.append(now_str)

        cards = BaseRepository.fetch_all(
            f"""
            SELECT rc.*, COALESCE(s.code, 'STEM') AS subject_code,
                   COALESCE(s.name, 'Liên môn STEM') AS subject_name
            FROM review_cards rc
            LEFT JOIN stem_subjects s ON s.subject_id = rc.subject_id
            WHERE {" AND ".join(where)}
            ORDER BY rc.next_review_at ASC, rc.card_id ASC
            """,
            tuple(params),
        )

        counts = BaseRepository.fetch_one(
            """
            SELECT COUNT(*) AS total_count,
                   SUM(CASE WHEN next_review_at <= ? THEN 1 ELSE 0 END) AS due_count,
                   MIN(CASE WHEN next_review_at > ? THEN next_review_at END) AS next_upcoming_at
            FROM review_cards
            WHERE user_id = ?
            """,
            (now_str, now_str, uid),
        )
        return {
            "due_count": int((counts or {}).get("due_count") or 0),
            "total_count": int((counts or {}).get("total_count") or 0),
            "next_upcoming_at": (counts or {}).get("next_upcoming_at"),
            "cards": cards,
        }

    @staticmethod
    def create_review_card(payload: ReviewCardCreate, current_user: dict) -> dict:
        uid = current_user["user_id"]
        PedagogyService.ensure_default_flashcards(uid)

        if payload.source_type == "MISTAKE":
            q = BaseRepository.fetch_one(
                """
                SELECT qs.*, t.subject_id
                FROM questions qs
                JOIN quizzes qz ON qz.quiz_id = qs.quiz_id
                JOIN lessons l ON l.lesson_id = qz.lesson_id
                JOIN topics t ON t.topic_id = l.topic_id
                WHERE qs.question_id = ?
                """,
                (payload.source_question_id,),
            )
            if not q:
                raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi cần đưa vào hàng đợi ôn tập.")

            existing = BaseRepository.fetch_one(
                "SELECT card_id FROM review_cards WHERE user_id = ? AND source_question_id = ?",
                (uid, payload.source_question_id),
            )
            if existing:
                BaseRepository.execute(
                    "UPDATE review_cards SET next_review_at = CURRENT_TIMESTAMP WHERE card_id = ?",
                    (existing["card_id"],),
                )
                return BaseRepository.fetch_one(
                    """
                    SELECT rc.*, COALESCE(s.code, 'STEM') AS subject_code
                    FROM review_cards rc
                    LEFT JOIN stem_subjects s ON s.subject_id = rc.subject_id
                    WHERE rc.card_id = ?
                    """,
                    (existing["card_id"],),
                )

            front_md = sanitize_text(payload.front_md) if payload.front_md else q["content"]
            default_back = (
                f"**Đáp án chuẩn:** {correct_answer_display(q)}\n\n"
                f"**Lời giải chi tiết:** {q['explanation']}"
            )
            back_md = sanitize_text(payload.back_md) if payload.back_md else default_back
            subject_id = payload.subject_id or q["subject_id"]
            res = BaseRepository.execute(
                """
                INSERT INTO review_cards (
                    user_id, subject_id, source_type, source_question_id,
                    front_md, back_md, ease_factor, interval_days, repetitions, next_review_at
                )
                VALUES (?, ?, 'MISTAKE', ?, ?, ?, 2.5, 0, 0, CURRENT_TIMESTAMP)
                """,
                (uid, subject_id, payload.source_question_id, front_md, back_md),
            )
        else:
            front_md = sanitize_text(payload.front_md)
            back_md = sanitize_text(payload.back_md)
            res = BaseRepository.execute(
                """
                INSERT INTO review_cards (
                    user_id, subject_id, source_type, front_md, back_md,
                    ease_factor, interval_days, repetitions, next_review_at
                )
                VALUES (?, ?, 'FLASHCARD', ?, ?, 2.5, 0, 0, CURRENT_TIMESTAMP)
                """,
                (uid, payload.subject_id, front_md, back_md),
            )

        return BaseRepository.fetch_one(
            """
            SELECT rc.*, COALESCE(s.code, 'STEM') AS subject_code
            FROM review_cards rc
            LEFT JOIN stem_subjects s ON s.subject_id = rc.subject_id
            WHERE rc.card_id = ?
            """,
            (res["lastrowid"],),
        )

    @staticmethod
    def grade_review_card(
        card_id: int,
        quality: str,
        current_user: dict,
        ip_address: str = "127.0.0.1",
    ) -> dict:
        card = BaseRepository.fetch_one("SELECT * FROM review_cards WHERE card_id = ?", (card_id,))
        if not card:
            raise HTTPException(status_code=404, detail="Không tìm thấy thẻ ôn tập.")
        if int(card["user_id"]) != int(current_user["user_id"]):
            _block_idor(
                current_user,
                "IDOR_REVIEW_CARD",
                card_id,
                f"Chặn IDOR: {current_user['username']} cố chấm thẻ ôn tập #{card_id} của user #{card['user_id']}",
                ip_address=ip_address,
            )

        sm2 = calculate_sm2(
            quality=quality,
            repetitions=int(card["repetitions"]),
            interval_days=int(card["interval_days"]),
            ease_factor=float(card["ease_factor"]),
        )
        BaseRepository.execute(
            """
            UPDATE review_cards
            SET repetitions = ?, interval_days = ?, ease_factor = ?,
                next_review_at = ?, last_reviewed_at = ?
            WHERE card_id = ?
            """,
            (
                sm2.repetitions,
                sm2.interval_days,
                sm2.ease_factor,
                sm2.next_review_at,
                sm2.last_reviewed_at,
                card_id,
            ),
        )
        from app.services.gamification_service import GamificationService, XP_REWARDS

        today_ref = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        GamificationService.award_xp(
            user_id=current_user["user_id"],
            event_type="SM2_REVIEW",
            xp_amount=XP_REWARDS["SM2_REVIEW"],
            description=f"Ôn tập thẻ công thức SM-2 #{card_id}",
            reference_key=f"sm2:{card_id}:{today_ref}",
        )
        return {
            "card_id": card_id,
            "quality": quality,
            "repetitions": sm2.repetitions,
            "interval_days": sm2.interval_days,
            "ease_factor": sm2.ease_factor,
            "next_review_at": sm2.next_review_at,
            "last_reviewed_at": sm2.last_reviewed_at,
        }

    @staticmethod
    def delete_review_card(
        card_id: int,
        current_user: dict,
        ip_address: str = "127.0.0.1",
    ) -> dict:
        card = BaseRepository.fetch_one("SELECT card_id, user_id FROM review_cards WHERE card_id = ?", (card_id,))
        if not card:
            raise HTTPException(status_code=404, detail="Không tìm thấy thẻ ôn tập.")
        if int(card["user_id"]) != int(current_user["user_id"]):
            _block_idor(
                current_user,
                "IDOR_REVIEW_CARD",
                card_id,
                f"Chặn IDOR: {current_user['username']} cố xóa thẻ ôn tập #{card_id} của user #{card['user_id']}",
                ip_address=ip_address,
            )
        BaseRepository.execute("DELETE FROM review_cards WHERE card_id = ?", (card_id,))
        return {"deleted": True, "card_id": card_id}

    # =========================================================================
    # 4. HỒ SƠ NĂNG LỰC 2 CHIỀU BLOOM & KẾ HOẠCH HÔM NAY CỦA HỌC SINH
    # =========================================================================
    @staticmethod
    def _compute_bloom_stats(submissions: List[dict]) -> List[dict]:
        totals: Dict[str, List[int]] = {code: [0, 0] for code, _ in BLOOM_LEVELS}
        if not submissions:
            return [
                {"level": code, "label": label, "correct": 0, "total": 0, "accuracy_pct": 0.0}
                for code, label in BLOOM_LEVELS
            ]

        quiz_ids = sorted({int(s["quiz_id"]) for s in submissions})
        placeholders = ",".join("?" for _ in quiz_ids)
        questions = BaseRepository.fetch_all(
            f"SELECT * FROM questions WHERE quiz_id IN ({placeholders})",
            tuple(quiz_ids),
        )
        by_quiz: Dict[int, List[dict]] = {}
        for q in questions:
            by_quiz.setdefault(int(q["quiz_id"]), []).append(q)

        for sub in submissions:
            try:
                ans_map = json.loads(sub.get("answers_json") or "{}")
            except Exception:
                ans_map = {}
            for q in by_quiz.get(int(sub["quiz_id"]), []):
                bloom = str(q.get("bloom_level") or "UNDERSTAND").upper()
                if bloom not in totals:
                    bloom = "UNDERSTAND"
                totals[bloom][1] += 1
                is_ok, _ = grade_answer(q, ans_map.get(str(q["question_id"])))
                if is_ok:
                    totals[bloom][0] += 1

        result = []
        for code, label in BLOOM_LEVELS:
            correct_cnt, total_cnt = totals[code]
            pct = round((correct_cnt / total_cnt) * 100.0, 1) if total_cnt > 0 else 0.0
            result.append(
                {
                    "level": code,
                    "label": label,
                    "correct": correct_cnt,
                    "total": total_cnt,
                    "accuracy_pct": pct,
                }
            )
        return result

    @staticmethod
    def get_student_pedagogy_profile(current_user: dict) -> dict:
        uid = current_user["user_id"]
        PedagogyService.ensure_default_flashcards(uid)

        submissions = BaseRepository.fetch_all(
            "SELECT submission_id, quiz_id, answers_json FROM quiz_submissions WHERE user_id = ?",
            (uid,),
        )
        bloom_profile = PedagogyService._compute_bloom_stats(submissions)

        err_rows = BaseRepository.fetch_all(
            """
            SELECT error_category, COUNT(*) AS cnt
            FROM error_reflections
            WHERE user_id = ?
            GROUP BY error_category
            """,
            (uid,),
        )
        err_map = {r["error_category"]: int(r["cnt"]) for r in err_rows}
        total_err = sum(err_map.values())
        error_breakdown = [
            {
                "category": code,
                "label": label,
                "count": err_map.get(code, 0),
                "pct": round((err_map.get(code, 0) / total_err) * 100.0, 1) if total_err > 0 else 0.0,
            }
            for code, label in ERROR_CATEGORIES
        ]
        top_err = max(error_breakdown, key=lambda x: x["count"]) if total_err > 0 else None

        now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        due_row = BaseRepository.fetch_one(
            "SELECT COUNT(*) AS cnt FROM review_cards WHERE user_id = ? AND next_review_at <= ?",
            (uid, now_str),
        )
        due_review_count = int((due_row or {}).get("cnt") or 0)

        # Kế hoạch ưu tiên tối đa 3 việc hôm nay tính từ dữ liệu thực
        today_plan: List[dict] = []
        if due_review_count > 0:
            today_plan.append(
                {
                    "id": "review-sm2",
                    "priority": 1,
                    "title": f"Ôn nhanh {due_review_count} thẻ công thức & câu sai đến hạn (SM-2)",
                    "subtitle": "Củng cố trí nhớ dài hạn trong 2–3 phút trước khi học bài mới",
                    "path": "/student/review",
                    "action_label": "Ôn tập ngay",
                }
            )

        student_grade = int(current_user.get("grade_level") or 10)
        unfinished_lesson = BaseRepository.fetch_one(
            """
            SELECT l.lesson_id, l.title, s.code AS subject_code
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN lesson_progress lp ON lp.lesson_id = l.lesson_id AND lp.user_id = ?
            WHERE l.status = 'PUBLISHED' AND COALESCE(lp.is_completed, 0) = 0
            ORDER BY CASE WHEN lp.last_accessed_at IS NOT NULL THEN 0 ELSE 1 END,
                     CASE WHEN t.grade_level = ? THEN 0 ELSE 1 END,
                     COALESCE(l.semester, 1) ASC,
                     lp.last_accessed_at DESC, l.lesson_id ASC
            LIMIT 1
            """,
            (uid, student_grade),
        )
        if unfinished_lesson:
            today_plan.append(
                {
                    "id": f"lesson-{unfinished_lesson['lesson_id']}",
                    "priority": 2,
                    "title": f"Hoàn thành lộ trình 5E: [{unfinished_lesson['subject_code']}] {unfinished_lesson['title']}",
                    "subtitle": "Đọc lý thuyết KaTeX, kiểm tra hiểu nhanh và lưu ghi chú Cornell",
                    "path": f"/lessons/{unfinished_lesson['lesson_id']}",
                    "action_label": "Mở bài học",
                }
            )

        latest_ai = BaseRepository.fetch_one(
            """
            SELECT ar.rec_id, ar.competency_level, t.title AS topic_title
            FROM ai_recommendations ar
            JOIN topics t ON t.topic_id = ar.topic_id
            WHERE ar.user_id = ? AND ar.is_completed = 0
            ORDER BY ar.rec_id DESC LIMIT 1
            """,
            (uid,),
        )
        if latest_ai:
            today_plan.append(
                {
                    "id": f"ai-rec-{latest_ai['rec_id']}",
                    "priority": 3,
                    "title": f"Thực hiện gợi ý AI cho chủ đề: {latest_ai['topic_title']}",
                    "subtitle": "Làm chế độ Luyện tập có Gia sư Socratic 3 tầng để nâng mức Bloom",
                    "path": "/quizzes",
                    "action_label": "Vào luyện tập",
                }
            )
        elif len(today_plan) < 3:
            today_plan.append(
                {
                    "id": "lab-practice",
                    "priority": 3,
                    "title": "Thực nghiệm đo số liệu & vẽ đồ thị tại Phòng Lab Ảo",
                    "subtitle": "Thay đổi tham số, ghi nhận bảng điểm đo và rút ra kết luận khoa học",
                    "path": "/lessons/1/simulation",
                    "action_label": "Mở Phòng Lab",
                }
            )

        total_bloom_q = sum(item["total"] for item in bloom_profile)
        total_bloom_ok = sum(item["correct"] for item in bloom_profile)
        overall_mastery_pct = (
            round((total_bloom_ok / total_bloom_q) * 100.0, 1) if total_bloom_q > 0 else 0.0
        )

        return {
            "bloom_profile": bloom_profile,
            "overall_mastery_pct": overall_mastery_pct,
            "error_breakdown": error_breakdown,
            "top_error_category": top_err,
            "due_review_count": due_review_count,
            "today_plan": today_plan[:3],
        }

    # =========================================================================
    # 5. TRÌNH SINH ĐỀ THI PHÂN HÓA THEO MA TRẬN BLOOM (TEACHER / ADMIN)
    # =========================================================================
    @staticmethod
    def generate_adaptive_quiz(payload: AdaptiveQuizGenerateRequest, actor: dict) -> dict:
        lesson = BaseRepository.fetch_one(
            """
            SELECT l.lesson_id, t.subject_id
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            WHERE l.lesson_id = ?
            """,
            (payload.lesson_id,),
        )
        if not lesson:
            raise HTTPException(status_code=404, detail="Bài học liên kết không tồn tại.")

        target_subject_id = payload.subject_id or lesson["subject_id"]
        subject_pool = BaseRepository.fetch_all(
            """
            SELECT qs.*
            FROM questions qs
            JOIN quizzes qz ON qz.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = qz.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            WHERE t.subject_id = ?
            ORDER BY qs.question_id ASC
            """,
            (target_subject_id,),
        )
        all_pool = BaseRepository.fetch_all("SELECT * FROM questions ORDER BY question_id ASC")

        selected: List[dict] = []
        used_contents: set[str] = set()

        for bloom_code, _ in BLOOM_LEVELS:
            needed = int(payload.bloom_counts.get(bloom_code, 0))
            if needed <= 0:
                continue
            primary = [
                q
                for q in subject_pool
                if str(q.get("bloom_level") or "UNDERSTAND").upper() == bloom_code
                and q["content"] not in used_contents
            ]
            fallback_same_bloom = [
                q
                for q in all_pool
                if str(q.get("bloom_level") or "UNDERSTAND").upper() == bloom_code
                and q["content"] not in used_contents
                and q not in primary
            ]
            fallback_any = [
                q
                for q in subject_pool + all_pool
                if q["content"] not in used_contents and q not in primary and q not in fallback_same_bloom
            ]
            candidates = primary + fallback_same_bloom + fallback_any
            random.shuffle(primary)
            picked = (primary + fallback_same_bloom + fallback_any)[:needed]
            for q in picked:
                selected.append((q, bloom_code))
                used_contents.add(q["content"])

        if not selected:
            raise HTTPException(status_code=400, detail="Ngân hàng câu hỏi hiện tại chưa đủ dữ liệu để sinh đề.")

        clean_title = sanitize_text(payload.title)
        conn = get_db_connection()
        try:
            cur = conn.execute(
                """
                INSERT INTO quizzes (lesson_id, title, time_limit_min, pass_score, is_active)
                VALUES (?, ?, ?, ?, 1)
                """,
                (payload.lesson_id, clean_title, payload.time_limit_min, payload.pass_score),
            )
            new_quiz_id = cur.lastrowid
            bloom_dist: Dict[str, int] = {code: 0 for code, _ in BLOOM_LEVELS}

            for q, requested_bloom in selected:
                final_bloom = str(q.get("bloom_level") or requested_bloom).upper()
                bloom_dist[final_bloom] = bloom_dist.get(final_bloom, 0) + 1
                conn.execute(
                    """
                    INSERT INTO questions (
                        quiz_id, content, option_a, option_b, option_c, option_d,
                        correct_option, difficulty, weight, explanation,
                        question_type, expected_answer, tolerance, unit, hint,
                        bloom_level, socratic_hints_json, exam_part, sub_items_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        new_quiz_id,
                        q["content"],
                        q["option_a"],
                        q["option_b"],
                        q["option_c"],
                        q["option_d"],
                        q["correct_option"],
                        q["difficulty"],
                        q["weight"],
                        q["explanation"],
                        q.get("question_type") or "MCQ",
                        q.get("expected_answer"),
                        q.get("tolerance"),
                        q.get("unit"),
                        q.get("hint"),
                        final_bloom,
                        q.get("socratic_hints_json"),
                        q.get("exam_part") or 1,
                        q.get("sub_items_json"),
                    ),
                )

            conn.execute(
                """
                INSERT INTO audit_logs (user_id, action_type, entity_name, entity_id, details)
                VALUES (?, 'GENERATE_ADAPTIVE_QUIZ', 'quizzes', ?, ?)
                """,
                (
                    actor["user_id"],
                    new_quiz_id,
                    f"Sinh đề phân hóa theo ma trận Bloom: {clean_title} ({len(selected)} câu)",
                ),
            )
            conn.commit()
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=500, detail=f"Không thể sinh đề phân hóa: {exc}")
        finally:
            conn.close()

        created = BaseRepository.fetch_one("SELECT * FROM quizzes WHERE quiz_id = ?", (new_quiz_id,))
        created["question_count"] = len(selected)
        created["bloom_distribution"] = bloom_dist
        return created

    # =========================================================================
    # 6. PHÂN TÍCH SƯ PHẠM TOÀN LỚP & CẢNH BÁO SỚM (TEACHER / ADMIN DASHBOARD)
    # =========================================================================
    @staticmethod
    def get_class_pedagogy_insights(
        subject_id: Optional[int] = None,
        grade_level: Optional[int] = None,
    ) -> dict:
        where = ["1=1"]
        params: list = []
        if subject_id:
            where.append("t.subject_id = ?")
            params.append(subject_id)
        if grade_level:
            where.append("u.grade_level = ?")
            params.append(grade_level)
        cond = " AND ".join(where)

        submissions = BaseRepository.fetch_all(
            f"""
            SELECT qs.submission_id, qs.user_id, qs.quiz_id, qs.score, qs.answers_json
            FROM quiz_submissions qs
            JOIN users u ON u.user_id = qs.user_id
            JOIN quizzes q ON q.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            WHERE {cond}
            """,
            tuple(params),
        )
        bloom_class_stats = PedagogyService._compute_bloom_stats(submissions)

        err_rows = BaseRepository.fetch_all(
            f"""
            SELECT er.error_category, COUNT(*) AS cnt
            FROM error_reflections er
            JOIN users u ON u.user_id = er.user_id
            JOIN quiz_submissions qs ON qs.submission_id = er.submission_id
            JOIN quizzes q ON q.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            WHERE {cond}
            GROUP BY er.error_category
            """,
            tuple(params),
        )
        err_map = {r["error_category"]: int(r["cnt"]) for r in err_rows}
        total_err = sum(err_map.values())
        common_error_categories = [
            {
                "category": code,
                "label": label,
                "count": err_map.get(code, 0),
                "pct": round((err_map.get(code, 0) / total_err) * 100.0, 1) if total_err > 0 else 0.0,
            }
            for code, label in ERROR_CATEGORIES
        ]

        # Danh sách cảnh báo học sinh cần hỗ trợ sớm (avg_score < 5.0 hoặc >= 3 câu sai chưa khắc phục)
        student_where = ["u.role = 'STUDENT'"]
        student_params: list = []
        if grade_level:
            student_where.append("u.grade_level = ?")
            student_params.append(grade_level)

        students = BaseRepository.fetch_all(
            f"SELECT user_id, username, full_name, grade_level FROM users u WHERE {' AND '.join(student_where)}",
            tuple(student_params),
        )
        subs_by_user: Dict[int, List[dict]] = {}
        for sub in submissions:
            subs_by_user.setdefault(int(sub["user_id"]), []).append(sub)

        # Tải sẵn câu hỏi + trạng thái nắm vững để đếm câu sai tồn đọng không phát sinh N+1 query lớn
        quiz_ids = sorted({int(s["quiz_id"]) for s in submissions})
        q_by_quiz: Dict[int, List[dict]] = {}
        if quiz_ids:
            ph = ",".join("?" for _ in quiz_ids)
            for q in BaseRepository.fetch_all(f"SELECT * FROM questions WHERE quiz_id IN ({ph})", tuple(quiz_ids)):
                q_by_quiz.setdefault(int(q["quiz_id"]), []).append(q)

        mastered_pairs = {
            (int(r["user_id"]), int(r["question_id"]))
            for r in BaseRepository.fetch_all(
                "SELECT user_id, question_id FROM mistake_resolutions WHERE is_mastered = 1"
            )
        }

        at_risk_students: List[dict] = []
        for st in students:
            uid = int(st["user_id"])
            u_subs = subs_by_user.get(uid, [])
            if not u_subs:
                continue
            avg_score = round(sum(float(s["score"]) for s in u_subs) / len(u_subs), 2)
            wrong_qids: set[int] = set()
            for sub in u_subs:
                try:
                    ans_map = json.loads(sub.get("answers_json") or "{}")
                except Exception:
                    ans_map = {}
                for q in q_by_quiz.get(int(sub["quiz_id"]), []):
                    qid = int(q["question_id"])
                    ok, _ = grade_answer(q, ans_map.get(str(qid)))
                    if not ok and (uid, qid) not in mastered_pairs:
                        wrong_qids.add(qid)

            reasons: List[str] = []
            if avg_score < 5.0:
                reasons.append(f"Điểm trung bình thấp ({avg_score}/10)")
            if len(wrong_qids) >= 3:
                reasons.append(f"Tồn đọng {len(wrong_qids)} câu sai chưa khắc phục")

            if reasons:
                at_risk_students.append(
                    {
                        "user_id": uid,
                        "username": st["username"],
                        "full_name": st["full_name"],
                        "grade_level": st["grade_level"],
                        "quiz_count": len(u_subs),
                        "avg_score": avg_score,
                        "pending_mistakes_count": len(wrong_qids),
                        "risk_reasons": reasons,
                    }
                )

        at_risk_students.sort(key=lambda x: (x["avg_score"], -x["pending_mistakes_count"]))
        return {
            "bloom_class_stats": bloom_class_stats,
            "common_error_categories": common_error_categories,
            "at_risk_students": at_risk_students,
        }
