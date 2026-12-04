import json
from typing import Optional
from fastapi import HTTPException
from app.ai_engine.competency_classifier import generate_ai_recommendation
from app.core.database import get_db_connection
from app.core.grading import answer_display, correct_answer_display, grade_answer
from app.core.sanitizer import sanitize_optional, sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.quiz import (
    PracticeCheckRequest,
    QuestionCreate,
    QuestionUpdate,
    QuizCreate,
    QuizSubmitRequest,
    QuizUpdate,
)


def _serialize_socratic_hints(raw_hints: Optional[list[str]]) -> Optional[str]:
    if not raw_hints:
        return None
    cleaned = [sanitize_text(item) for item in raw_hints if item and item.strip()]
    return json.dumps(cleaned[:3], ensure_ascii=False) if cleaned else None


class QuizAIService:
    # =========================================================================
    # PHẦN 1: MASTER (quizzes) & DETAIL (questions) — FR-07, V2 & V3 BLOOM
    # =========================================================================
    @staticmethod
    def list_quizzes(only_active: bool = False) -> list[dict]:
        sql = """
            SELECT q.*, l.title AS lesson_title, t.topic_id, t.title AS topic_title, t.grade_level,
                   sub.subject_id, sub.code AS subject_code, sub.name AS subject_name,
                   (SELECT COUNT(*) FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS question_count,
                   (SELECT COALESCE(ROUND(SUM(qs.weight), 2), 0) FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS total_weight,
                   (SELECT GROUP_CONCAT(DISTINCT COALESCE(qs.question_type, 'MCQ'))
                    FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS question_types_csv
            FROM quizzes q
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
        """
        if only_active:
            sql += " WHERE q.is_active = 1"
        sql += " ORDER BY q.quiz_id ASC"
        rows = BaseRepository.fetch_all(sql)
        for r in rows:
            csv_types = r.get("question_types_csv") or ""
            r["question_types"] = [x for x in csv_types.split(",") if x]
        return rows

    @staticmethod
    def create_quiz(payload: QuizCreate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT lesson_id FROM lessons WHERE lesson_id = ?", (payload.lesson_id,)):
            raise HTTPException(status_code=404, detail="Bài học liên kết không tồn tại.")
        clean_title = sanitize_text(payload.title)
        res = BaseRepository.execute(
            """
            INSERT INTO quizzes (lesson_id, title, time_limit_min, pass_score, is_active)
            VALUES (?, ?, ?, ?, ?)
            """,
            (payload.lesson_id, clean_title, payload.time_limit_min, payload.pass_score, payload.is_active),
        )
        BaseRepository.log_audit(actor["user_id"], "CREATE_QUIZ", "quizzes", res["lastrowid"], f"Tạo đề thi: {clean_title}")
        return BaseRepository.fetch_one("SELECT * FROM quizzes WHERE quiz_id = ?", (res["lastrowid"],))

    @staticmethod
    def update_quiz(quiz_id: int, payload: QuizUpdate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT quiz_id FROM quizzes WHERE quiz_id = ?", (quiz_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy đề kiểm tra.")
        clean_title = sanitize_text(payload.title)
        BaseRepository.execute(
            """
            UPDATE quizzes
            SET lesson_id = ?, title = ?, time_limit_min = ?, pass_score = ?, is_active = ?
            WHERE quiz_id = ?
            """,
            (payload.lesson_id, clean_title, payload.time_limit_min, payload.pass_score, payload.is_active, quiz_id),
        )
        BaseRepository.log_audit(actor["user_id"], "UPDATE_QUIZ", "quizzes", quiz_id, f"Cập nhật đề thi #{quiz_id}")
        return BaseRepository.fetch_one("SELECT * FROM quizzes WHERE quiz_id = ?", (quiz_id,))

    @staticmethod
    def delete_quiz(quiz_id: int, actor: dict) -> dict:
        res = BaseRepository.execute("DELETE FROM quizzes WHERE quiz_id = ?", (quiz_id,))
        if res["rowcount"] == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy đề kiểm tra cần xóa.")
        BaseRepository.log_audit(actor["user_id"], "DELETE_QUIZ", "quizzes", quiz_id, f"Xóa đề thi #{quiz_id} (CASCADE câu hỏi)")
        return {"deleted": True, "quiz_id": quiz_id}

    @staticmethod
    def clone_quiz(quiz_id: int, actor: dict) -> dict:
        source = BaseRepository.fetch_one("SELECT * FROM quizzes WHERE quiz_id = ?", (quiz_id,))
        if not source:
            raise HTTPException(status_code=404, detail="Không tìm thấy đề kiểm tra cần nhân bản.")
        source_questions = BaseRepository.fetch_all(
            "SELECT * FROM questions WHERE quiz_id = ? ORDER BY question_id ASC",
            (quiz_id,),
        )
        clone_title = f"{source['title']} (Bản sao)"[:200]

        conn = get_db_connection()
        try:
            cur = conn.execute(
                """
                INSERT INTO quizzes (lesson_id, title, time_limit_min, pass_score, is_active)
                VALUES (?, ?, ?, ?, ?)
                """,
                (source["lesson_id"], clone_title, source["time_limit_min"], source["pass_score"], source["is_active"]),
            )
            new_quiz_id = cur.lastrowid
            for q in source_questions:
                conn.execute(
                    """
                    INSERT INTO questions (
                        quiz_id, content, option_a, option_b, option_c, option_d,
                        correct_option, difficulty, weight, explanation,
                        question_type, expected_answer, tolerance, unit, hint,
                        bloom_level, socratic_hints_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                        q.get("bloom_level") or "UNDERSTAND",
                        q.get("socratic_hints_json"),
                    ),
                )
            conn.execute(
                """
                INSERT INTO audit_logs (user_id, action_type, entity_name, entity_id, details)
                VALUES (?, 'CLONE_QUIZ', 'quizzes', ?, ?)
                """,
                (actor["user_id"], new_quiz_id, f"Nhân bản đề #{quiz_id} -> đề mới #{new_quiz_id} ({len(source_questions)} câu)"),
            )
            conn.commit()
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=500, detail=f"Không thể nhân bản đề kiểm tra: {exc}")
        finally:
            conn.close()

        created = BaseRepository.fetch_one("SELECT * FROM quizzes WHERE quiz_id = ?", (new_quiz_id,))
        created["question_count"] = len(source_questions)
        return created

    @staticmethod
    def list_questions(quiz_id: int, hide_answers: bool = False) -> list[dict]:
        # Tuyệt đối không trả correct_option, expected_answer, explanation hay socratic_hints_json thô khi đang làm bài (/take).
        cols = (
            "question_id, quiz_id, COALESCE(question_type, 'MCQ') AS question_type, "
            "COALESCE(bloom_level, 'UNDERSTAND') AS bloom_level, "
            "content, option_a, option_b, option_c, option_d, difficulty, weight, tolerance, unit, hint"
            if hide_answers
            else "*"
        )
        return BaseRepository.fetch_all(
            f"SELECT {cols} FROM questions WHERE quiz_id = ? ORDER BY question_id ASC",
            (quiz_id,),
        )

    @staticmethod
    def create_question(quiz_id: int, payload: QuestionCreate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT quiz_id FROM quizzes WHERE quiz_id = ?", (quiz_id,)):
            raise HTTPException(status_code=404, detail="Đề kiểm tra không tồn tại.")
        hints_json = _serialize_socratic_hints(payload.socratic_hints)
        res = BaseRepository.execute(
            """
            INSERT INTO questions (
                quiz_id, content, option_a, option_b, option_c, option_d,
                correct_option, difficulty, weight, explanation,
                question_type, expected_answer, tolerance, unit, hint,
                bloom_level, socratic_hints_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                quiz_id,
                sanitize_text(payload.content),
                sanitize_text(payload.option_a),
                sanitize_text(payload.option_b),
                sanitize_text(payload.option_c),
                sanitize_text(payload.option_d),
                payload.correct_option,
                payload.difficulty,
                payload.weight,
                sanitize_text(payload.explanation),
                payload.question_type,
                sanitize_optional(payload.expected_answer),
                payload.tolerance,
                sanitize_optional(payload.unit),
                sanitize_optional(payload.hint),
                payload.bloom_level,
                hints_json,
            ),
        )
        BaseRepository.log_audit(
            actor["user_id"],
            "CREATE_QUESTION",
            "questions",
            res["lastrowid"],
            f"Thêm câu hỏi ({payload.question_type}/{payload.bloom_level}) vào đề #{quiz_id}",
        )
        return BaseRepository.fetch_one("SELECT * FROM questions WHERE question_id = ?", (res["lastrowid"],))

    @staticmethod
    def update_question(question_id: int, payload: QuestionUpdate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT question_id FROM questions WHERE question_id = ?", (question_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi.")
        hints_json = _serialize_socratic_hints(payload.socratic_hints)
        BaseRepository.execute(
            """
            UPDATE questions
            SET content = ?, option_a = ?, option_b = ?, option_c = ?, option_d = ?,
                correct_option = ?, difficulty = ?, weight = ?, explanation = ?,
                question_type = ?, expected_answer = ?, tolerance = ?, unit = ?, hint = ?,
                bloom_level = ?, socratic_hints_json = COALESCE(?, socratic_hints_json)
            WHERE question_id = ?
            """,
            (
                sanitize_text(payload.content),
                sanitize_text(payload.option_a),
                sanitize_text(payload.option_b),
                sanitize_text(payload.option_c),
                sanitize_text(payload.option_d),
                payload.correct_option,
                payload.difficulty,
                payload.weight,
                sanitize_text(payload.explanation),
                payload.question_type,
                sanitize_optional(payload.expected_answer),
                payload.tolerance,
                sanitize_optional(payload.unit),
                sanitize_optional(payload.hint),
                payload.bloom_level,
                hints_json,
                question_id,
            ),
        )
        BaseRepository.log_audit(actor["user_id"], "UPDATE_QUESTION", "questions", question_id, f"Cập nhật câu hỏi #{question_id}")
        return BaseRepository.fetch_one("SELECT * FROM questions WHERE question_id = ?", (question_id,))

    @staticmethod
    def delete_question(question_id: int, actor: dict) -> dict:
        res = BaseRepository.execute("DELETE FROM questions WHERE question_id = ?", (question_id,))
        if res["rowcount"] == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi cần xóa.")
        BaseRepository.log_audit(actor["user_id"], "DELETE_QUESTION", "questions", question_id, f"Xóa câu hỏi #{question_id}")
        return {"deleted": True, "question_id": question_id}

    # =========================================================================
    # PHẦN 2: CHẾ ĐỘ LUYỆN TẬP TỨC THÌ (PRACTICE) & THI TÍNH GIỜ ACID (EXAM)
    # =========================================================================
    @staticmethod
    def practice_check(quiz_id: int, payload: PracticeCheckRequest) -> dict:
        question = BaseRepository.fetch_one(
            "SELECT * FROM questions WHERE question_id = ? AND quiz_id = ?",
            (payload.question_id, quiz_id),
        )
        if not question:
            raise HTTPException(status_code=404, detail="Câu hỏi không thuộc đề kiểm tra này.")
        is_correct, format_error = grade_answer(question, payload.answer)
        return {
            "question_id": question["question_id"],
            "question_type": question.get("question_type") or "MCQ",
            "bloom_level": question.get("bloom_level") or "UNDERSTAND",
            "is_correct": is_correct,
            "format_error": format_error,
            "chosen_display": answer_display(question, payload.answer),
            "correct_display": correct_answer_display(question),
            "explanation": question["explanation"],
        }

    @staticmethod
    def submit_quiz(payload: QuizSubmitRequest, current_user: dict, ip_address: str = "127.0.0.1") -> dict:
        quiz = BaseRepository.fetch_one(
            """
            SELECT q.*, l.topic_id, t.title AS topic_title
            FROM quizzes q
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            WHERE q.quiz_id = ?
            """,
            (payload.quiz_id,),
        )
        if not quiz:
            raise HTTPException(status_code=404, detail="Không tìm thấy đề kiểm tra.")
        if quiz["is_active"] != 1:
            raise HTTPException(status_code=400, detail="Đề kiểm tra này hiện đang tạm khóa.")

        questions = BaseRepository.fetch_all(
            "SELECT * FROM questions WHERE quiz_id = ? ORDER BY question_id ASC",
            (payload.quiz_id,),
        )
        if not questions:
            raise HTTPException(status_code=400, detail="Đề kiểm tra chưa có câu hỏi nào.")

        total_weight = sum(float(q["weight"]) for q in questions)
        earned_weight = 0.0
        correct_count = 0
        wrong_questions: list[str] = []
        breakdown: list[dict] = []
        normalized_answers: dict[str, str] = {}

        for q in questions:
            qid_str = str(q["question_id"])
            raw_ans = payload.answers.get(qid_str)
            qtype = (q.get("question_type") or "MCQ").upper()
            is_correct, _ = grade_answer(q, raw_ans)

            raw_text = "" if raw_ans is None else str(raw_ans).strip()
            if raw_text:
                normalized_answers[qid_str] = raw_text.upper() if qtype == "MCQ" else raw_text

            if is_correct:
                correct_count += 1
                earned_weight += float(q["weight"])
            else:
                wrong_questions.append(q["content"])

            breakdown.append({
                "question_id": q["question_id"],
                "question_type": qtype,
                "bloom_level": q.get("bloom_level") or "UNDERSTAND",
                "content": q["content"],
                "chosen_option": (raw_text.upper() if qtype == "MCQ" else raw_text) or None,
                "chosen_display": answer_display(q, raw_ans),
                "correct_option": q["correct_option"],
                "correct_display": correct_answer_display(q),
                "is_correct": is_correct,
                "difficulty": q["difficulty"],
                "weight": q["weight"],
                "unit": q.get("unit"),
                "explanation": q["explanation"],
            })

        score = round((earned_weight / total_weight) * 10.0, 2) if total_weight > 0 else 0.0
        passed = score >= float(quiz["pass_score"])

        sim_row = BaseRepository.fetch_one(
            """
            SELECT COUNT(*) AS cnt
            FROM sim_interactions si
            JOIN simulations s ON s.sim_id = si.sim_id
            WHERE si.user_id = ? AND s.lesson_id = ?
            """,
            (current_user["user_id"], quiz["lesson_id"]),
        )
        sim_count = int(sim_row["cnt"]) if sim_row else 0
        time_limit_sec = max(int(quiz["time_limit_min"]) * 60, 1)
        time_ratio = min(payload.time_spent_sec / time_limit_sec, 1.5)

        ai_result = generate_ai_recommendation(
            score=score,
            topic_title=quiz["topic_title"],
            wrong_questions=wrong_questions,
            sim_count=sim_count,
            time_ratio=time_ratio,
        )

        # Giao dịch ACID nguyên tử: lưu quiz_submissions + ai_recommendations + audit_logs
        conn = get_db_connection()
        try:
            cur = conn.execute(
                """
                INSERT INTO quiz_submissions
                    (user_id, quiz_id, score, correct_count, total_questions, time_spent_sec, answers_json)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    current_user["user_id"],
                    payload.quiz_id,
                    score,
                    correct_count,
                    len(questions),
                    payload.time_spent_sec,
                    json.dumps(normalized_answers, ensure_ascii=False),
                ),
            )
            submission_id = cur.lastrowid

            cur_ai = conn.execute(
                """
                INSERT INTO ai_recommendations
                    (user_id, topic_id, submission_id, competency_level, ai_source, recommended_items, ai_feedback)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    current_user["user_id"],
                    quiz["topic_id"],
                    submission_id,
                    ai_result["competency_level"],
                    ai_result["ai_source"],
                    json.dumps(ai_result["recommended_items"], ensure_ascii=False),
                    ai_result["ai_feedback"],
                ),
            )
            rec_id = cur_ai.lastrowid

            conn.execute(
                """
                INSERT INTO audit_logs (user_id, action_type, entity_name, entity_id, details, ip_address)
                VALUES (?, 'SUBMIT_QUIZ', 'quiz_submissions', ?, ?, ?)
                """,
                (
                    current_user["user_id"],
                    submission_id,
                    f"{current_user['username']} nộp đề #{payload.quiz_id}: {score}/10 ({ai_result['competency_level']} - {ai_result['ai_source']})",
                    ip_address,
                ),
            )
            conn.commit()
        except Exception as exc:
            conn.rollback()
            raise HTTPException(status_code=500, detail=f"Lỗi giao dịch chấm điểm ACID: {exc}")
        finally:
            conn.close()

        if score >= 8.0:
            from app.services.gamification_service import GamificationService, XP_REWARDS

            GamificationService.award_xp(
                user_id=current_user["user_id"],
                event_type="QUIZ_HIGH_SCORE",
                xp_amount=XP_REWARDS["QUIZ_HIGH_SCORE"],
                description=f"Đạt điểm cao ({score}/10) đề: {quiz['title']}",
                reference_key=f"quiz_high:{submission_id}",
            )

        return {
            "submission_id": submission_id,
            "quiz_id": payload.quiz_id,
            "quiz_title": quiz["title"],
            "score": score,
            "pass_score": quiz["pass_score"],
            "passed": passed,
            "correct_count": correct_count,
            "total_questions": len(questions),
            "time_spent_sec": payload.time_spent_sec,
            "breakdown": breakdown,
            "ai_recommendation": {
                "rec_id": rec_id,
                "topic_id": quiz["topic_id"],
                "topic_title": quiz["topic_title"],
                "competency_level": ai_result["competency_level"],
                "ai_source": ai_result["ai_source"],
                "ai_feedback": ai_result["ai_feedback"],
                "recommended_items": ai_result["recommended_items"],
                "is_completed": 0,
                "user_rating": None,
            },
        }
