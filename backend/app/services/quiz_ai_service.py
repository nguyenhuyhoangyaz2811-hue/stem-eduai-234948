import json
from fastapi import HTTPException
from app.ai_engine.competency_classifier import generate_ai_recommendation
from app.core.database import get_db_connection
from app.core.sanitizer import sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.quiz import QuestionCreate, QuestionUpdate, QuizCreate, QuizSubmitRequest, QuizUpdate


class QuizAIService:
    # =========================================================================
    # PHẦN 1: MASTER (quizzes) & DETAIL (questions) — FR-07
    # =========================================================================
    @staticmethod
    def list_quizzes(only_active: bool = False) -> list[dict]:
        sql = """
            SELECT q.*, l.title AS lesson_title, t.topic_id, t.title AS topic_title,
                   sub.code AS subject_code,
                   (SELECT COUNT(*) FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS question_count,
                   (SELECT COALESCE(ROUND(SUM(qs.weight), 2), 0) FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS total_weight
            FROM quizzes q
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
        """
        if only_active:
            sql += " WHERE q.is_active = 1"
        sql += " ORDER BY q.quiz_id ASC"
        return BaseRepository.fetch_all(sql)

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
    def list_questions(quiz_id: int, hide_answers: bool = False) -> list[dict]:
        cols = (
            "question_id, quiz_id, content, option_a, option_b, option_c, option_d, difficulty, weight"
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
        res = BaseRepository.execute(
            """
            INSERT INTO questions
                (quiz_id, content, option_a, option_b, option_c, option_d, correct_option, difficulty, weight, explanation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
            ),
        )
        BaseRepository.log_audit(actor["user_id"], "CREATE_QUESTION", "questions", res["lastrowid"], f"Thêm câu hỏi vào đề #{quiz_id}")
        return BaseRepository.fetch_one("SELECT * FROM questions WHERE question_id = ?", (res["lastrowid"],))

    @staticmethod
    def update_question(question_id: int, payload: QuestionUpdate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT question_id FROM questions WHERE question_id = ?", (question_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi.")
        BaseRepository.execute(
            """
            UPDATE questions
            SET content = ?, option_a = ?, option_b = ?, option_c = ?, option_d = ?,
                correct_option = ?, difficulty = ?, weight = ?, explanation = ?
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
    # PHẦN 2: NỘP BÀI CHẤM ĐIỂM TỰ ĐỘNG (ACID TRANSACTION) & AI — FR-10, FR-11
    # =========================================================================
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

        for q in questions:
            qid_str = str(q["question_id"])
            chosen = str(payload.answers.get(qid_str, "")).strip().upper()
            is_correct = chosen == q["correct_option"]
            if is_correct:
                correct_count += 1
                earned_weight += float(q["weight"])
            else:
                wrong_questions.append(q["content"])

            breakdown.append({
                "question_id": q["question_id"],
                "content": q["content"],
                "chosen_option": chosen or None,
                "correct_option": q["correct_option"],
                "is_correct": is_correct,
                "difficulty": q["difficulty"],
                "weight": q["weight"],
                "explanation": q["explanation"],
            })

        score = round((earned_weight / total_weight) * 10.0, 2) if total_weight > 0 else 0.0
        passed = score >= float(quiz["pass_score"])

        # Đếm số lượt thực hành mô phỏng của học sinh trong bài học này để làm feature cho AI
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
                    json.dumps(payload.answers, ensure_ascii=False),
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
