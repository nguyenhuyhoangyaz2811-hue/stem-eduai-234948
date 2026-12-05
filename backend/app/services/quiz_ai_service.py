import json
from typing import Any, Dict, List, Optional
from fastapi import HTTPException
from app.ai_engine.competency_classifier import generate_ai_recommendation
from app.core.database import get_db_connection
from app.core.grading import (
    answer_display,
    correct_answer_display,
    grade_answer_detailed,
    infer_exam_part,
)
from app.core.sanitizer import sanitize_optional, sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.quiz import (
    PracticeCheckRequest,
    QuestionCreate,
    QuestionUpdate,
    QuizCreate,
    QuizSubmitRequest,
    QuizUpdate,
    TrueFalseSubItem,
)
from app.services.tt22_grading_service import parse_sub_items, parse_tf_group_answer

BLOOM_VN_LABELS = (
    ("REMEMBER", "Biết"),
    ("UNDERSTAND", "Hiểu"),
    ("APPLY", "Vận dụng"),
    ("ANALYZE", "Vận dụng cao"),
)

EXAM_PART_TITLES = {
    1: "Phần I — Trắc nghiệm nhiều phương án lựa chọn",
    2: "Phần II — Trắc nghiệm Đúng/Sai chùm 4 ý (a, b, c, d)",
    3: "Phần III — Trắc nghiệm Trả lời ngắn",
}


def _serialize_socratic_hints(raw_hints: Optional[list[str]]) -> Optional[str]:
    if not raw_hints:
        return None
    cleaned = [sanitize_text(item) for item in raw_hints if item and item.strip()]
    return json.dumps(cleaned[:3], ensure_ascii=False) if cleaned else None


def _serialize_sub_items(sub_items: Optional[List[TrueFalseSubItem]]) -> Optional[str]:
    if not sub_items:
        return None
    cleaned = []
    for item in sub_items:
        cleaned.append(
            {
                "key": item.key,
                "text": sanitize_text(item.text),
                "is_true": bool(item.is_true),
                "explanation": sanitize_text(item.explanation),
            }
        )
    return json.dumps(cleaned, ensure_ascii=False)


def _format_question_row(row: dict, hide_answers: bool = False) -> dict:
    """Chuẩn hóa trường sub_items & exam_part; tuyệt đối không lộ is_true/explanation khi hide_answers=True."""
    out = dict(row)
    qtype = (out.get("question_type") or "MCQ").upper()
    out["question_type"] = qtype
    out["exam_part"] = int(out.get("exam_part") or infer_exam_part(qtype))
    raw_sub = out.pop("sub_items_json", None) if hide_answers else out.get("sub_items_json")
    parsed_items = parse_sub_items(raw_sub)

    if hide_answers:
        # Bảo mật đáp án tuyệt đối cho /api/quizzes/{id}/take: chỉ trả key + text, loại sạch is_true & explanation
        if qtype == "TRUE_FALSE_GROUP":
            out["sub_items"] = [{"key": it["key"], "text": it["text"]} for it in parsed_items]
        else:
            out["sub_items"] = []
        for secret_key in ("correct_option", "expected_answer", "explanation", "socratic_hints_json", "sub_items_json"):
            out.pop(secret_key, None)
    else:
        out["sub_items"] = parsed_items
    return out


class QuizAIService:
    # =========================================================================
    # PHẦN 1: MASTER (quizzes) & DETAIL (questions) — FR-07, V2, V3 & V5.1 (2025)
    # =========================================================================
    @staticmethod
    def list_quizzes(only_active: bool = False) -> list[dict]:
        sql = """
            SELECT q.*, l.title AS lesson_title, t.topic_id, t.title AS topic_title,
                   COALESCE(q.grade_level, t.grade_level) AS grade_level,
                   COALESCE(q.semester, 1) AS semester,
                   COALESCE(q.assessment_type, 'TX') AS assessment_type,
                   COALESCE(q.exam_format, 'STANDARD_2025') AS exam_format,
                   sub.subject_id, sub.code AS subject_code, sub.name AS subject_name,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.name, sub.name) AS discipline_name,
                   (SELECT COUNT(*) FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS question_count,
                   (SELECT COALESCE(ROUND(SUM(qs.weight), 2), 0) FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS total_weight,
                   (SELECT GROUP_CONCAT(DISTINCT COALESCE(qs.question_type, 'MCQ'))
                    FROM questions qs WHERE qs.quiz_id = q.quiz_id) AS question_types_csv
            FROM quizzes q
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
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
            INSERT INTO quizzes (
                lesson_id, title, time_limit_min, pass_score, is_active,
                grade_level, semester, assessment_type, exam_format
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.lesson_id,
                clean_title,
                payload.time_limit_min,
                payload.pass_score,
                payload.is_active,
                payload.grade_level,
                payload.semester,
                payload.assessment_type,
                payload.exam_format,
            ),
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
            SET lesson_id = ?, title = ?, time_limit_min = ?, pass_score = ?, is_active = ?,
                grade_level = ?, semester = ?, assessment_type = ?, exam_format = ?
            WHERE quiz_id = ?
            """,
            (
                payload.lesson_id,
                clean_title,
                payload.time_limit_min,
                payload.pass_score,
                payload.is_active,
                payload.grade_level,
                payload.semester,
                payload.assessment_type,
                payload.exam_format,
                quiz_id,
            ),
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
                INSERT INTO quizzes (
                    lesson_id, title, time_limit_min, pass_score, is_active,
                    grade_level, semester, assessment_type, exam_format
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source["lesson_id"],
                    clone_title,
                    source["time_limit_min"],
                    source["pass_score"],
                    source["is_active"],
                    source.get("grade_level") or 10,
                    source.get("semester") or 1,
                    source.get("assessment_type") or "TX",
                    source.get("exam_format") or "STANDARD_2025",
                ),
            )
            new_quiz_id = cur.lastrowid
            for q in source_questions:
                qtype = q.get("question_type") or "MCQ"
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
                        qtype,
                        q.get("expected_answer"),
                        q.get("tolerance"),
                        q.get("unit"),
                        q.get("hint"),
                        q.get("bloom_level") or "UNDERSTAND",
                        q.get("socratic_hints_json"),
                        q.get("exam_part") or infer_exam_part(qtype),
                        q.get("sub_items_json"),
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
        # Tuyệt đối không trả correct_option, expected_answer, explanation, socratic_hints_json hay is_true khi đang làm bài (/take).
        cols = (
            "question_id, quiz_id, COALESCE(question_type, 'MCQ') AS question_type, "
            "COALESCE(bloom_level, 'UNDERSTAND') AS bloom_level, "
            "COALESCE(exam_part, 1) AS exam_part, sub_items_json, "
            "content, option_a, option_b, option_c, option_d, difficulty, weight, tolerance, unit, hint"
            if hide_answers
            else "*"
        )
        rows = BaseRepository.fetch_all(
            f"SELECT {cols} FROM questions WHERE quiz_id = ? ORDER BY question_id ASC",
            (quiz_id,),
        )
        return [_format_question_row(r, hide_answers=hide_answers) for r in rows]

    @staticmethod
    def create_question(quiz_id: int, payload: QuestionCreate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT quiz_id FROM quizzes WHERE quiz_id = ?", (quiz_id,)):
            raise HTTPException(status_code=404, detail="Đề kiểm tra không tồn tại.")
        hints_json = _serialize_socratic_hints(payload.socratic_hints)
        sub_items_json = (
            _serialize_sub_items(payload.sub_items)
            if payload.question_type == "TRUE_FALSE_GROUP"
            else None
        )
        exam_part = int(payload.exam_part or infer_exam_part(payload.question_type))
        res = BaseRepository.execute(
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
                exam_part,
                sub_items_json,
            ),
        )
        BaseRepository.log_audit(
            actor["user_id"],
            "CREATE_QUESTION",
            "questions",
            res["lastrowid"],
            f"Thêm câu hỏi ({payload.question_type}/{payload.bloom_level}/Phần {exam_part}) vào đề #{quiz_id}",
        )
        row = BaseRepository.fetch_one("SELECT * FROM questions WHERE question_id = ?", (res["lastrowid"],))
        return _format_question_row(row, hide_answers=False)

    @staticmethod
    def update_question(question_id: int, payload: QuestionUpdate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT question_id FROM questions WHERE question_id = ?", (question_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi.")
        hints_json = _serialize_socratic_hints(payload.socratic_hints)
        sub_items_json = (
            _serialize_sub_items(payload.sub_items)
            if payload.question_type == "TRUE_FALSE_GROUP"
            else None
        )
        exam_part = int(payload.exam_part or infer_exam_part(payload.question_type))
        BaseRepository.execute(
            """
            UPDATE questions
            SET content = ?, option_a = ?, option_b = ?, option_c = ?, option_d = ?,
                correct_option = ?, difficulty = ?, weight = ?, explanation = ?,
                question_type = ?, expected_answer = ?, tolerance = ?, unit = ?, hint = ?,
                bloom_level = ?, socratic_hints_json = COALESCE(?, socratic_hints_json),
                exam_part = ?, sub_items_json = ?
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
                exam_part,
                sub_items_json,
                question_id,
            ),
        )
        BaseRepository.log_audit(actor["user_id"], "UPDATE_QUESTION", "questions", question_id, f"Cập nhật câu hỏi #{question_id}")
        row = BaseRepository.fetch_one("SELECT * FROM questions WHERE question_id = ?", (question_id,))
        return _format_question_row(row, hide_answers=False)

    @staticmethod
    def delete_question(question_id: int, actor: dict) -> dict:
        res = BaseRepository.execute("DELETE FROM questions WHERE question_id = ?", (question_id,))
        if res["rowcount"] == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi cần xóa.")
        BaseRepository.log_audit(actor["user_id"], "DELETE_QUESTION", "questions", question_id, f"Xóa câu hỏi #{question_id}")
        return {"deleted": True, "question_id": question_id}

    # =========================================================================
    # PHẦN 1B: MA TRẬN & BẢN ĐẶC TẢ ĐỀ KIỂM TRA CHUẨN 2025 CHO BẢN IN A4
    # =========================================================================
    @staticmethod
    def get_quiz_matrix(quiz_id: int) -> dict:
        quiz = BaseRepository.fetch_one(
            """
            SELECT q.*, l.title AS lesson_title, l.yccd_code, l.yccd_text,
                   t.title AS topic_title,
                   COALESCE(q.grade_level, t.grade_level) AS grade_level,
                   COALESCE(q.semester, l.semester, 1) AS semester,
                   COALESCE(q.assessment_type, 'TX') AS assessment_type,
                   COALESCE(q.exam_format, 'STANDARD_2025') AS exam_format,
                   sub.code AS subject_code, sub.name AS subject_name,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.name, sub.name) AS discipline_name
            FROM quizzes q
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE q.quiz_id = ?
            """,
            (quiz_id,),
        )
        if not quiz:
            raise HTTPException(status_code=404, detail="Không tìm thấy đề kiểm tra yêu cầu.")

        questions = QuizAIService.list_questions(quiz_id, hide_answers=False)
        total_q = len(questions)
        total_weight = round(sum(float(q["weight"]) for q in questions), 2)

        parts_map: Dict[int, List[dict]] = {1: [], 2: [], 3: []}
        for q in questions:
            part_no = int(q.get("exam_part") or infer_exam_part(q["question_type"]))
            parts_map.setdefault(part_no, []).append(
                {
                    **q,
                    "correct_display": correct_answer_display(q),
                }
            )

        matrix_rows = []
        bloom_totals = {code: {"count": 0, "weight": 0.0} for code, _ in BLOOM_VN_LABELS}

        for part_no in (1, 2, 3):
            p_questions = parts_map[part_no]
            p_blooms: Dict[str, Dict[str, Any]] = {}
            for code, label in BLOOM_VN_LABELS:
                matched = [q for q in p_questions if (q.get("bloom_level") or "UNDERSTAND").upper() == code]
                cnt = len(matched)
                w = round(sum(float(q["weight"]) for q in matched), 2)
                p_blooms[code] = {"label": label, "count": cnt, "weight": w}
                bloom_totals[code]["count"] += cnt
                bloom_totals[code]["weight"] = round(bloom_totals[code]["weight"] + w, 2)

            p_weight = round(sum(float(q["weight"]) for q in p_questions), 2)
            p_pct = round((p_weight / total_weight) * 100.0, 1) if total_weight > 0 else 0.0
            matrix_rows.append(
                {
                    "part": part_no,
                    "title": EXAM_PART_TITLES[part_no],
                    "question_count": len(p_questions),
                    "weight_sum": p_weight,
                    "score_share_pct": p_pct,
                    "points_on_10": round((p_weight / total_weight) * 10.0, 2) if total_weight > 0 else 0.0,
                    "by_bloom": p_blooms,
                }
            )

        bloom_summary = []
        for code, label in BLOOM_VN_LABELS:
            b_cnt = bloom_totals[code]["count"]
            b_w = bloom_totals[code]["weight"]
            bloom_summary.append(
                {
                    "code": code,
                    "label": label,
                    "count": b_cnt,
                    "weight": b_w,
                    "pct_by_count": round((b_cnt / total_q) * 100.0, 1) if total_q > 0 else 0.0,
                    "pct_by_weight": round((b_w / total_weight) * 100.0, 1) if total_weight > 0 else 0.0,
                }
            )

        return {
            "quiz": quiz,
            "total_questions": total_q,
            "total_weight": total_weight,
            "parts": [
                {
                    "part": part_no,
                    "title": EXAM_PART_TITLES[part_no],
                    "questions": parts_map[part_no],
                }
                for part_no in (1, 2, 3)
            ],
            "matrix_rows": matrix_rows,
            "bloom_summary": bloom_summary,
        }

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

        qtype = (question.get("question_type") or "MCQ").upper()
        detail = grade_answer_detailed(question, payload.answer)

        resp: Dict[str, Any] = {
            "question_id": question["question_id"],
            "question_type": qtype,
            "exam_part": int(question.get("exam_part") or infer_exam_part(qtype)),
            "bloom_level": question.get("bloom_level") or "UNDERSTAND",
            "is_correct": detail["is_correct"],
            "score_ratio": detail["score_ratio"],
            "format_error": detail["format_error"],
            "chosen_display": answer_display(question, payload.answer),
            "correct_display": correct_answer_display(question),
            "explanation": question["explanation"],
        }
        if qtype == "TRUE_FALSE_GROUP":
            resp["correct_count"] = detail["correct_sub_count"]
            resp["total_sub_items"] = detail["total_sub_items"]
            resp["sub_results"] = detail["sub_results"]
        return resp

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
        normalized_answers: dict[str, Any] = {}

        for q in questions:
            qid_str = str(q["question_id"])
            raw_ans = payload.answers.get(qid_str)
            qtype = (q.get("question_type") or "MCQ").upper()
            exam_part = int(q.get("exam_part") or infer_exam_part(qtype))
            detail = grade_answer_detailed(q, raw_ans)

            is_correct = bool(detail["is_correct"])
            score_ratio = float(detail["score_ratio"])
            q_earned_weight = round(float(q["weight"]) * score_ratio, 4)
            earned_weight += q_earned_weight

            if qtype == "TRUE_FALSE_GROUP":
                ans_map = parse_tf_group_answer(raw_ans)
                cleaned_map = {k: v for k, v in ans_map.items() if v is not None}
                if cleaned_map:
                    normalized_answers[qid_str] = cleaned_map
                chosen_opt_val: Any = cleaned_map if cleaned_map else None
            else:
                raw_text = "" if raw_ans is None else str(raw_ans).strip()
                if raw_text:
                    normalized_answers[qid_str] = raw_text.upper() if qtype == "MCQ" else raw_text
                chosen_opt_val = (raw_text.upper() if qtype == "MCQ" else raw_text) or None

            if is_correct:
                correct_count += 1
            else:
                wrong_questions.append(q["content"])

            item_breakdown: Dict[str, Any] = {
                "question_id": q["question_id"],
                "question_type": qtype,
                "exam_part": exam_part,
                "bloom_level": q.get("bloom_level") or "UNDERSTAND",
                "content": q["content"],
                "chosen_option": chosen_opt_val,
                "chosen_display": answer_display(q, raw_ans),
                "correct_option": q["correct_option"],
                "correct_display": correct_answer_display(q),
                "is_correct": is_correct,
                "score_ratio": score_ratio,
                "earned_weight": round(q_earned_weight, 3),
                "difficulty": q["difficulty"],
                "weight": q["weight"],
                "unit": q.get("unit"),
                "explanation": q["explanation"],
            }
            if qtype == "TRUE_FALSE_GROUP":
                item_breakdown["correct_sub_count"] = detail["correct_sub_count"]
                item_breakdown["total_sub_items"] = detail["total_sub_items"]
                item_breakdown["sub_results"] = detail["sub_results"]
            breakdown.append(item_breakdown)

        score = round((earned_weight / total_weight) * 10.0, 2) if total_weight > 0 else 0.0
        score = min(10.0, max(0.0, score))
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
            "assessment_type": quiz.get("assessment_type") or "TX",
            "exam_format": quiz.get("exam_format") or "STANDARD_2025",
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
