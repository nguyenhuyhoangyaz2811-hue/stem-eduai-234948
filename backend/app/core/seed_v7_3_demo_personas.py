"""
Dữ liệu trình diễn V7.3 — 6 tài khoản học sinh đa học lực (STEM-EduAI).

Bao gồm 6 hồ sơ phân hóa rõ rệt theo học lực, Thông tư 22 và dự báo Machine Learning (.joblib):
1. hs_xuatsac    — Trần Minh Khôi    (Lớp 12 • THPT • KNTT) — Xuất sắc / TT22 Tốt / ML LOW_RISK
2. hs_kha        — Lê Ngọc Bảo Trâm  (Lớp 10 • THPT • CTST) — Khá / TT22 Khá / ML LOW_RISK–MEDIUM_RISK
3. hs_trungbinh  — Phạm Gia Huy      (Lớp 9  • THCS • CD)   — Trung bình / TT22 Đạt / ML MEDIUM_RISK
4. hs_yeu        — Đặng Quốc Bảo     (Lớp 11 • THPT • KNTT) — Yếu (Cảnh báo ML) / TT22 Chưa đạt / ML HIGH_RISK
5. hs_chuyencode — Võ Thanh Tùng     (Lớp 12 • THPT • CTST) — Lệch môn Chuyên Code (Giỏi Tin/Toán/Robotics, yếu Hóa/Sinh & TA mất gốc)
6. hs_lop6       — Nguyễn Minh Anh   (Lớp 6  • THCS • KNTT) — Đầu cấp Khá / TT22 Khá

Nguyên tắc:
- Tuyệt đối không sửa đổi 6 tài khoản gốc (admin_hoang, gv_phuc, gv_minhanh, hs_nhu, hs_khang, hs_khanh).
- Băm bcrypt mật khẩu "123456" đúng 1 lần duy nhất mỗi tiến trình rồi tái sử dụng cho cả 6 tài khoản.
- 100% Idempotent: chạy lặp lại nhiều lần không sinh bản ghi trùng, 0 lỗi PRAGMA foreign_key_check.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt

from app.ai_engine.speaking_evaluator import evaluate_speaking
from app.core.grading import (
    grade_answer_detailed,
    normalize_bool,
    parse_numeric,
    split_fill_blank_answers,
)
from app.services.tt22_grading_service import parse_sub_items

_CACHED_DEMO_PASSWORD_HASH: str | None = None

DEMO_PERSONAS_META: list[dict[str, Any]] = [
    {
        "username": "hs_xuatsac",
        "email": "minhkhoi.12a1@stem.edu.vn",
        "full_name": "Trần Minh Khôi",
        "grade_level": 12,
        "preferred_textbook": "KNTT",
        "tier": "EXCELLENT",
    },
    {
        "username": "hs_kha",
        "email": "baotram.10a2@stem.edu.vn",
        "full_name": "Lê Ngọc Bảo Trâm",
        "grade_level": 10,
        "preferred_textbook": "CTST",
        "tier": "GOOD",
    },
    {
        "username": "hs_trungbinh",
        "email": "giahuy.9a3@stem.edu.vn",
        "full_name": "Phạm Gia Huy",
        "grade_level": 9,
        "preferred_textbook": "CD",
        "tier": "AVERAGE",
    },
    {
        "username": "hs_yeu",
        "email": "quocbao.11a4@stem.edu.vn",
        "full_name": "Đặng Quốc Bảo",
        "grade_level": 11,
        "preferred_textbook": "KNTT",
        "tier": "WEAK",
    },
    {
        "username": "hs_chuyencode",
        "email": "thanhtung.12tin@stem.edu.vn",
        "full_name": "Võ Thanh Tùng",
        "grade_level": 12,
        "preferred_textbook": "CTST",
        "tier": "CODE_SPECIALIST",
    },
    {
        "username": "hs_lop6",
        "email": "minhanh.6a1@stem.edu.vn",
        "full_name": "Nguyễn Minh Anh",
        "grade_level": 6,
        "preferred_textbook": "KNTT",
        "tier": "GRADE6_GOOD",
    },
]


def _get_demo_password_hash(conn: sqlite3.Connection) -> str:
    """Tái sử dụng 1 chuỗi bcrypt hash duy nhất cho mật khẩu '123456' để seed luôn dưới 1 giây."""
    global _CACHED_DEMO_PASSWORD_HASH
    if _CACHED_DEMO_PASSWORD_HASH is not None:
        return _CACHED_DEMO_PASSWORD_HASH

    row = conn.execute(
        "SELECT password_hash FROM users WHERE username = 'hs_nhu' AND password_hash LIKE '$2b$%'"
    ).fetchone()
    if row and row["password_hash"] and not str(row["password_hash"]).startswith("$2b$12$demoHash"):
        try:
            if bcrypt.checkpw(b"123456", str(row["password_hash"]).encode("utf-8")):
                _CACHED_DEMO_PASSWORD_HASH = str(row["password_hash"])
                return _CACHED_DEMO_PASSWORD_HASH
        except ValueError:
            pass

    _CACHED_DEMO_PASSWORD_HASH = bcrypt.hashpw(b"123456", bcrypt.gensalt(rounds=10)).decode("utf-8")
    return _CACHED_DEMO_PASSWORD_HASH


def _ts_days_ago(days_ago: int, hour: int = 19, minute: int = 15) -> str:
    """Tạo chuỗi DATETIME SQLite rải lùi tự nhiên theo ngày (giờ địa phương/UTC nhất quán)."""
    dt = datetime.now() - timedelta(days=days_ago)
    dt = dt.replace(hour=hour % 24, minute=minute % 60, second=0, microsecond=0)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _ts_days_offset_utc(days_offset: int, hour: int = 9) -> str:
    """Tạo mốc UTC cho cột next_review_at của thẻ SM-2 (âm = quá hạn, dương = lịch tương lai)."""
    dt = datetime.now(timezone.utc) + timedelta(days=days_offset)
    dt = dt.replace(hour=hour % 24, minute=0, second=0, microsecond=0)
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _date_days_ago(days_ago: int) -> str:
    return (datetime.now() - timedelta(days=days_ago)).date().isoformat()


def _build_correct_answer(q: dict[str, Any]) -> Any:
    qtype = str(q.get("question_type") or "MCQ").upper()
    if qtype == "TRUE_FALSE_GROUP":
        items = parse_sub_items(q.get("sub_items_json"))
        return {it["key"]: bool(it["is_true"]) for it in items}
    if qtype == "NUMERIC":
        val = parse_numeric(q.get("expected_answer"))
        return str(val if val is not None else "0")
    if qtype == "FILL_BLANK":
        parts = split_fill_blank_answers(q.get("expected_answer"))
        return parts[0] if parts else "ok"
    if qtype == "TRUE_FALSE":
        return "TRUE" if normalize_bool(q.get("expected_answer")) == "TRUE" else "FALSE"
    return str(q.get("correct_option") or "A").upper()


def _build_wrong_answer(q: dict[str, Any], partial_tf_correct: int = 1) -> Any:
    qtype = str(q.get("question_type") or "MCQ").upper()
    if qtype == "TRUE_FALSE_GROUP":
        items = parse_sub_items(q.get("sub_items_json"))
        ans = {}
        for idx, it in enumerate(items):
            ans[it["key"]] = bool(it["is_true"]) if idx < partial_tf_correct else (not bool(it["is_true"]))
        return ans
    if qtype == "NUMERIC":
        val = parse_numeric(q.get("expected_answer"))
        return str(round((val or 1.0) + 17.5, 2))
    if qtype == "FILL_BLANK":
        return "chua_chinh_xac"
    if qtype == "TRUE_FALSE":
        return "FALSE" if normalize_bool(q.get("expected_answer")) == "TRUE" else "TRUE"
    correct = str(q.get("correct_option") or "A").upper()
    for opt in ("A", "B", "C", "D"):
        if opt != correct:
            return opt
    return "D"


def _seed_quiz_submission(
    conn: sqlite3.Connection,
    user_id: int,
    quiz_id: int,
    correct_mask: list[bool] | None,
    days_ago: int,
    time_spent_sec: int,
    partial_tf_correct: int = 1,
    error_categories: list[str] | None = None,
    master_wrong_questions: bool = False,
    record_reflections: bool = True,
) -> tuple[int | None, float, list[int]]:
    """
    Chấm thực tế bằng grade_answer_detailed trên câu hỏi thật trong SQLite
    để score, correct_count, Bloom profile và Sổ tay câu sai khớp 100%.
    """
    questions = [
        dict(r)
        for r in conn.execute(
            "SELECT * FROM questions WHERE quiz_id = ? ORDER BY question_id ASC",
            (quiz_id,),
        ).fetchall()
    ]
    if not questions:
        return None, 0.0, []

    answers_map: dict[str, Any] = {}
    total_weight = 0.0
    earned_weight = 0.0
    correct_count = 0
    wrong_qids: list[int] = []

    for idx, q in enumerate(questions):
        should_be_right = True if correct_mask is None else (correct_mask[idx] if idx < len(correct_mask) else True)
        ans = _build_correct_answer(q) if should_be_right else _build_wrong_answer(q, partial_tf_correct)
        answers_map[str(q["question_id"])] = ans

        detail = grade_answer_detailed(q, ans)
        w = float(q.get("weight") or 1.0)
        total_weight += w
        earned_weight += w * float(detail["score_ratio"])
        if detail["is_correct"]:
            correct_count += 1
        else:
            wrong_qids.append(int(q["question_id"]))

    score = round(min(10.0, max(0.0, (earned_weight / max(0.01, total_weight)) * 10.0)), 2)
    ts = _ts_days_ago(days_ago, hour=19 + (quiz_id % 3), minute=(quiz_id * 7) % 55)

    cur = conn.execute(
        """
        INSERT INTO quiz_submissions (
            user_id, quiz_id, score, correct_count, total_questions,
            time_spent_sec, answers_json, submitted_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            quiz_id,
            score,
            correct_count,
            len(questions),
            time_spent_sec,
            json.dumps(answers_map, ensure_ascii=False),
            ts,
        ),
    )
    sub_id = int(cur.lastrowid)

    cats = error_categories or ["FORMULA_ERROR", "CONCEPT_GAP", "UNIT_CALC_ERROR", "MISREAD_PROMPT"]
    reflection_notes = {
        "CONCEPT_GAP": "Cần ôn lại định nghĩa gốc và xem lại sơ đồ minh họa trong bài 5E.",
        "FORMULA_ERROR": "Nhầm dấu hoặc hệ số trong công thức khi biến đổi nhanh.",
        "UNIT_CALC_ERROR": "Quên đổi đơn vị chuẩn SI trước khi thay số.",
        "MISREAD_PROMPT": "Đọc lướt điều kiện ràng buộc của đề bài trắc nghiệm.",
    }
    for idx, qid in enumerate(wrong_qids):
        if record_reflections:
            cat = cats[idx % len(cats)]
            conn.execute(
                """
                INSERT OR IGNORE INTO error_reflections (
                    user_id, submission_id, question_id, error_category, note, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (user_id, sub_id, qid, cat, reflection_notes[cat], ts),
            )
        if master_wrong_questions:
            conn.execute(
                """
                INSERT OR IGNORE INTO mistake_resolutions (user_id, question_id, is_mastered, resolved_at)
                VALUES (?, ?, 1, ?)
                """,
                (user_id, qid, ts),
            )

    return sub_id, score, wrong_qids


def _seed_ai_recommendation(
    conn: sqlite3.Connection,
    user_id: int,
    topic_id: int,
    submission_id: int | None,
    competency_level: str,
    ai_source: str,
    items: list[str],
    feedback: str,
    days_ago: int,
    is_completed: int = 0,
    rating: int | None = 5,
) -> None:
    conn.execute(
        """
        INSERT INTO ai_recommendations (
            user_id, topic_id, submission_id, competency_level, ai_source,
            recommended_items, ai_feedback, is_completed, user_rating, created_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            topic_id,
            submission_id,
            competency_level,
            ai_source,
            json.dumps(items, ensure_ascii=False),
            feedback,
            is_completed,
            rating,
            _ts_days_ago(days_ago, hour=20, minute=10),
        ),
    )


def _seed_lessons_and_sims(
    conn: sqlite3.Connection,
    user_id: int,
    lesson_ids: list[int],
    lesson_days: list[int],
    sim_ids: list[int],
    sim_days: list[int],
    sim_params_map: dict[int, tuple[dict[str, Any], dict[str, Any]]],
    notes_by_lesson: dict[int, tuple[str, str]] | None = None,
) -> None:
    for idx, lid in enumerate(lesson_ids):
        d_ago = lesson_days[idx % len(lesson_days)]
        ts = _ts_days_ago(d_ago, hour=18 + (idx % 4), minute=(idx * 9) % 50)
        conn.execute(
            """
            INSERT OR IGNORE INTO lesson_progress (
                user_id, lesson_id, is_completed, last_accessed_at, completed_at
            )
            VALUES (?, ?, 1, ?, ?)
            """,
            (user_id, lid, ts, ts),
        )
        if notes_by_lesson and lid in notes_by_lesson:
            content, formulas = notes_by_lesson[lid]
            conn.execute(
                """
                INSERT OR IGNORE INTO lesson_notes (user_id, lesson_id, content, key_formulas, updated_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, lid, content, formulas, ts),
            )

    for idx, sid in enumerate(sim_ids):
        d_ago = sim_days[idx % len(sim_days)]
        ts = _ts_days_ago(d_ago, hour=19 + (idx % 3), minute=(idx * 11) % 55)
        params_obj, metrics_obj = sim_params_map.get(
            sid,
            ({"step": idx + 1, "mode": "explore"}, {"completed": True, "precision_pct": 92}),
        )
        conn.execute(
            """
            INSERT INTO sim_interactions (user_id, sim_id, params_json, result_metrics, duration_sec, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                sid,
                json.dumps(params_obj, ensure_ascii=False),
                json.dumps(metrics_obj, ensure_ascii=False),
                125 + (idx * 17) % 140,
                ts,
            ),
        )


def _seed_review_cards(
    conn: sqlite3.Connection,
    user_id: int,
    cards: list[tuple[int, str, str, float, int, int, int]],
) -> None:
    """
    cards: list of (subject_id, front_md, back_md, ease_factor, interval_days, repetitions, due_offset_days)
    """
    for sid, front_md, back_md, ef, iv, reps, due_offset in cards:
        next_at = _ts_days_offset_utc(due_offset, hour=8)
        last_at = _ts_days_ago(max(1, iv), hour=20) if reps > 0 else None
        conn.execute(
            """
            INSERT INTO review_cards (
                user_id, subject_id, source_type, front_md, back_md,
                ease_factor, interval_days, repetitions, next_review_at, last_reviewed_at
            )
            VALUES (?, ?, 'FLASHCARD', ?, ?, ?, ?, ?, ?, ?)
            """,
            (user_id, sid, front_md, back_md, ef, iv, reps, next_at, last_at),
        )


def _seed_xp_and_sprints(
    conn: sqlite3.Connection,
    user_id: int,
    username: str,
    xp_entries: list[tuple[str, int, str, int]],
    sprints: list[tuple[int, int, int, int]],
) -> None:
    """
    xp_entries: (event_type, xp_amount, description, days_ago)
    sprints:    (days_ago, score, total_questions, time_spent_sec)
    """
    qids_row = conn.execute("SELECT question_id FROM questions ORDER BY question_id ASC LIMIT 5").fetchall()
    sprint_qids = [int(r["question_id"]) for r in qids_row] or [1, 2, 3, 4, 5]

    for idx, (etype, amount, desc, d_ago) in enumerate(xp_entries):
        conn.execute(
            """
            INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (user_id, etype, amount, f"v73_demo:{username}:xp:{idx}", desc, _ts_days_ago(d_ago, hour=20)),
        )

    for d_ago, score, total_q, spent in sprints:
        sdate = _date_days_ago(d_ago)
        conn.execute(
            """
            INSERT OR IGNORE INTO daily_sprints (
                user_id, sprint_date, question_ids_json, score, total_questions,
                time_spent_sec, xp_earned, completed_at
            )
            VALUES (?, ?, ?, ?, ?, ?, 50, ?)
            """,
            (user_id, sdate, json.dumps(sprint_qids), score, total_q, spent, _ts_days_ago(d_ago, hour=21)),
        )

    # Mốc neo idempotent đánh dấu đã nạp trọn vẹn dữ liệu V7.3 cho tài khoản này
    conn.execute(
        """
        INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description, created_at)
        VALUES (?, 'PROFILE_SETUP', 10, ?, ?, ?)
        """,
        (
            user_id,
            f"v73_demo:{username}:anchor",
            "Khởi tạo hồ sơ học tập STEM-EduAI V7.3",
            _ts_days_ago(55, hour=9),
        ),
    )


def _seed_coding_progress(
    conn: sqlite3.Connection,
    user_id: int,
    completed_slugs: list[str],
    in_progress_slugs: list[str] | None = None,
) -> None:
    slug_map = {
        r["slug"]: int(r["lesson_id"])
        for r in conn.execute("SELECT lesson_id, slug FROM coding_lessons").fetchall()
    }
    ex_by_lesson: dict[int, list[int]] = {}
    for r in conn.execute("SELECT exercise_id, lesson_id FROM coding_exercises ORDER BY order_index ASC").fetchall():
        ex_by_lesson.setdefault(int(r["lesson_id"]), []).append(int(r["exercise_id"]))

    for idx, slug in enumerate(completed_slugs):
        lid = slug_map.get(slug)
        if not lid:
            continue
        solved = ex_by_lesson.get(lid, [])
        conn.execute(
            """
            INSERT OR IGNORE INTO coding_progress (user_id, lesson_id, is_completed, solved_exercises_json, updated_at)
            VALUES (?, ?, 1, ?, ?)
            """,
            (user_id, lid, json.dumps(solved), _ts_days_ago(2 + idx * 2, hour=20)),
        )

    for idx, slug in enumerate(in_progress_slugs or []):
        lid = slug_map.get(slug)
        if not lid:
            continue
        solved = ex_by_lesson.get(lid, [])[:1]
        conn.execute(
            """
            INSERT OR IGNORE INTO coding_progress (user_id, lesson_id, is_completed, solved_exercises_json, updated_at)
            VALUES (?, ?, 0, ?, ?)
            """,
            (user_id, lid, json.dumps(solved), _ts_days_ago(1 + idx * 3, hour=19)),
        )


def _seed_english_data(
    conn: sqlite3.Connection,
    user_id: int,
    prefs: tuple[str, int, str, str, str],
    completed_slugs: list[str],
    in_progress_slugs: list[str],
    speaking_pairs: list[tuple[str, str, str | None, int]],
) -> None:
    """
    prefs: (selected_category, k12_grade, comm_level, target_cert, accent)
    speaking_pairs: (target_sentence, spoken_text, lesson_slug_or_None, days_ago)
    """
    cat, grade, comm, cert, accent = prefs
    conn.execute(
        """
        INSERT OR IGNORE INTO english_user_prefs (
            user_id, selected_category, k12_grade, comm_level, target_cert, accent, updated_at
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (user_id, cat, grade, comm, cert, accent, _ts_days_ago(1, hour=18)),
    )

    slug_map = {
        r["slug"]: int(r["lesson_id"])
        for r in conn.execute("SELECT lesson_id, slug FROM english_lessons").fetchall()
    }
    ex_by_lesson: dict[int, list[int]] = {}
    for r in conn.execute("SELECT exercise_id, lesson_id FROM english_exercises ORDER BY order_index ASC").fetchall():
        ex_by_lesson.setdefault(int(r["lesson_id"]), []).append(int(r["exercise_id"]))

    for idx, slug in enumerate(completed_slugs):
        lid = slug_map.get(slug)
        if not lid:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO english_progress (user_id, lesson_id, is_completed, solved_exercises_json, updated_at)
            VALUES (?, ?, 1, ?, ?)
            """,
            (user_id, lid, json.dumps(ex_by_lesson.get(lid, [])), _ts_days_ago(2 + idx * 3, hour=19)),
        )

    for idx, slug in enumerate(in_progress_slugs):
        lid = slug_map.get(slug)
        if not lid:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO english_progress (user_id, lesson_id, is_completed, solved_exercises_json, updated_at)
            VALUES (?, ?, 0, ?, ?)
            """,
            (user_id, lid, json.dumps(ex_by_lesson.get(lid, [])[:1]), _ts_days_ago(1 + idx * 2, hour=20)),
        )

    for target_s, spoken_s, lesson_slug, d_ago in speaking_pairs:
        ev = evaluate_speaking(target_s, spoken_s)
        lid = slug_map.get(lesson_slug) if lesson_slug else None
        conn.execute(
            """
            INSERT INTO english_speaking_attempts (
                user_id, lesson_id, target_sentence, spoken_text,
                accuracy_pct, completeness_pct, word_analysis_json, accent, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                lid,
                target_s,
                spoken_s,
                ev["accuracy_pct"],
                ev["completeness_pct"],
                json.dumps(ev["word_analysis"], ensure_ascii=False),
                accent,
                _ts_days_ago(d_ago, hour=20, minute=30),
            ),
        )


def _seed_study_documents(
    conn: sqlite3.Connection,
    user_id: int,
    docs: list[dict[str, Any]],
) -> None:
    for doc in docs:
        summary_payload = {
            "summary_bullets": doc["summary_bullets"],
            "key_concepts": doc["key_concepts"],
        }
        conn.execute(
            """
            INSERT INTO study_documents (
                user_id, filename, file_type, word_count, subject_tag,
                raw_excerpt, summary_json, flashcards_json, quiz_json,
                ai_source, sm2_imported, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                doc["filename"],
                doc["file_type"],
                doc["word_count"],
                doc["subject_tag"],
                doc["raw_excerpt"],
                json.dumps(summary_payload, ensure_ascii=False),
                json.dumps(doc["flashcards"], ensure_ascii=False),
                json.dumps(doc["quiz_questions"], ensure_ascii=False),
                doc.get("ai_source", "TFIDF_LOCAL"),
                doc.get("sm2_imported", 1),
                _ts_days_ago(doc["days_ago"], hour=20, minute=45),
            ),
        )


def _seed_classroom_and_tt22(
    conn: sqlite3.Connection,
    class_id: int,
    teacher_id: int,
    user_id: int,
    assignment_statuses: list[tuple[int, str, str, int]],
    manual_grades: list[tuple[int, str, float, str, str, int]],
) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO classroom_members (class_id, user_id, joined_at)
        VALUES (?, ?, ?)
        """,
        (class_id, user_id, _ts_days_ago(52, hour=8)),
    )

    existing_asgs = {
        int(r["assignment_id"])
        for r in conn.execute("SELECT assignment_id FROM class_assignments WHERE class_id = ?", (class_id,)).fetchall()
    }
    for asg_id, status, note, d_ago in assignment_statuses:
        if asg_id not in existing_asgs:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO assignment_submissions (assignment_id, user_id, status, note, submitted_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (asg_id, user_id, status, note, _ts_days_ago(d_ago, hour=19)),
        )

    for sem, atype, score, title, note, d_ago in manual_grades:
        conn.execute(
            """
            INSERT INTO classroom_manual_grades (
                class_id, user_id, semester, assessment_type, score, title, note, graded_by, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (class_id, user_id, sem, atype, score, title, note, teacher_id, _ts_days_ago(d_ago, hour=15)),
        )


def _sim_params_catalog() -> dict[int, tuple[dict[str, Any], dict[str, Any]]]:
    return {
        1: ({"v0": 32, "angle": 45, "g": 9.8}, {"range_m": 104.49, "max_height_m": 26.12}),
        2: ({"temp_c": 65, "conc_m": 2.4}, {"effective_collisions_pct": 82.4}),
        3: ({"A": 1, "B": 0, "gate": "XOR"}, {"led_output": 1}),
        4: ({"a": 1, "b": -4, "c": 4}, {"vertex": [2.0, 0.0], "delta": 0.0}),
        5: ({"target": 42, "size": 16}, {"steps": 4, "found": True}),
        6: ({"length_m": 1.2, "angle_deg": 18, "g": 9.8}, {"period_s": 2.2}),
        7: ({"algorithm": "MERGE_SORT", "n": 20}, {"comparisons": 64}),
        8: ({"algorithm": "A_STAR", "grid": "12x12"}, {"path_len": 16, "visited": 28}),
        9: ({"voltage_v": 12, "r1": 4, "r2": 8}, {"current_a": 1.0, "v_out": 8.0}),
        10: ({"focal_cm": 15, "object_cm": 25}, {"image_cm": 37.5, "magnification": -1.5}),
        11: ({"angle_deg": 60}, {"sin": 0.866, "cos": 0.5}),
        12: ({"ax": 3, "ay": 4, "bx": -4, "by": 3}, {"dot": 0.0, "angle_deg": 90.0}),
        13: ({"parent1": "Aa", "parent2": "Aa"}, {"dominant_pct": 75.0}),
        14: ({"eccentricity": 0.25, "semi_major_au": 1.5}, {"period_yr": 1.84}),
        15: ({"acid_m": 0.1, "base_ml": 25.0}, {"ph": 7.0, "equivalence": True}),
        16: ({"l1": 80, "l2": 65, "target_x": 95, "target_y": 75}, {"reachable": True}),
        17: ({"freq_hz": 4.0, "separation_cm": 8.0}, {"maxima_count": 7}),
        18: ({"dna_seq": "TACGGACTA"}, {"mrna_seq": "AUGCCUGAU", "amino_count": 3}),
        19: ({"rows": 10, "balls": 200}, {"mean": 5.02, "std_dev": 1.56}),
        20: ({"kp": 1.8, "ki": 0.25, "kd": 0.4}, {"overshoot_pct": 4.2, "settled": True}),
    }


def _seed_persona_xuatsac(
    conn: sqlite3.Connection, uid: int, class_id: int, teacher_id: int, sim_map: dict[int, Any]
) -> None:
    """hs_xuatsac — Trần Minh Khôi (Lớp 12 THPT • KNTT): Xuất sắc, TT22 Tốt, ML LOW_RISK (~9.0–9.8đ)."""
    # 22/26 bài học (~85%) + 16 phiên Lab rải liên tiếp 18 ngày gần nhất (streak = 18) và lùi đến 58 ngày
    lesson_ids = list(range(1, 23))
    # Bảo đảm 18 ngày liên tiếp 0..17 đều có hoạt động, ngày 18 nghỉ để streak = 18 chuẩn xác
    lesson_days = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 21, 26, 33, 42]
    sim_ids = [1, 2, 3, 4, 5, 6, 8, 9, 10, 12, 14, 15, 16, 17, 18, 19, 20]
    sim_days = [0, 2, 4, 6, 8, 10, 12, 14, 16, 20, 24, 29, 34, 39, 45, 50, 55]
    notes = {
        1: ("Góc 45° cho tầm xa cực đại; hai góc phụ nhau α và 90°-α có cùng tầm xa L.", "$L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$"),
        17: ("Cực đại giao thoa khi hiệu đường đi bằng số nguyên lần bước sóng.", "$d_2 - d_1 = k\\lambda$"),
    }
    _seed_lessons_and_sims(conn, uid, lesson_ids, lesson_days, sim_ids, sim_days, sim_map, notes)

    # 7 lượt nộp đề điểm 9.0–10.0 vững cả 4 bậc Bloom (0 câu sai tồn đọng)
    quiz_plans = [
        (1, None, 1, 310),
        (4, None, 4, 420),
        (6, [True, True, True, True, True, True, True], 8, 540),
        (9, None, 13, 360),
        (10, None, 17, 390),
        (12, [True, True, True, True, True, True, True, True], 24, 640),
        (13, [True, True, True, True, True, True, True, True], 36, 680),
    ]
    last_sub_id = None
    for qid, mask, d_ago, sec in quiz_plans:
        sid, _, _ = _seed_quiz_submission(conn, uid, qid, mask, d_ago, sec)
        if d_ago == 1:
            last_sub_id = sid

    _seed_ai_recommendation(
        conn,
        uid,
        topic_id=1,
        submission_id=last_sub_id,
        competency_level="EXCELLENT",
        ai_source="GROQ_LLM",
        items=[
            "Thử thách mở rộng bộ điều khiển PID bậc cao trong Phòng Lab #20",
            "Luyện đề tổng hợp 3 Phần chuẩn Bộ GD&ĐT 2025 mức Vận dụng cao",
        ],
        feedback=(
            "Thành tích xuất sắc toàn diện ở cả 4 mức nhận thức Bloom (đạt 9.6–10.0/10). "
            "Khôi đã làm chủ công thức định lượng và kiểm chứng thực nghiệm rất chắc; khuyến nghị thử sức "
            "nhóm câu Đúng/Sai 4 ý nâng cao và dự án nghiên cứu CLB STEM."
        ),
        days_ago=1,
        is_completed=1,
        rating=5,
    )

    # 10 thẻ SM-2: 9 thẻ đã thuộc chắc (retention = 90%), 1 thẻ ôn nhẹ hôm nay
    _seed_review_cards(
        conn,
        uid,
        [
            (1, "Công thức tầm xa ném xiên $L$ theo $v_0, \\alpha, g$?", "$L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$", 2.7, 18, 4, 12),
            (1, "Điều kiện cực đại giao thoa hai nguồn cùng pha?", "$d_2 - d_1 = k\\lambda \\ (k \\in \\mathbb{Z})$", 2.6, 15, 4, 9),
            (1, "Định luật III Kepler liên hệ chu kỳ $T$ và bán trục lớn $a$?", "$\\frac{T^2}{a^3} = \\text{const}$", 2.6, 14, 3, 8),
            (1, "Biểu thức tính độ pH theo nồng độ $[H^+]$?", "$\\text{pH} = -\\log_{10}[H^+]$", 2.5, 12, 3, 7),
            (2, "Độ phức tạp thời gian tìm kiếm nhị phân Binary Search?", "$O(\\log_2 n)$ trên mảng đã sắp xếp.", 2.8, 21, 5, 14),
            (2, "Độ phức tạp trung bình của Merge Sort?", "$O(n \\log n)$ ổn định trên mọi trường hợp.", 2.7, 16, 4, 11),
            (3, "Định luật Ohm cho đoạn mạch có điện trở $R$?", "$I = \\frac{U}{R}, \\ P = U \\cdot I = I^2 R$", 2.6, 15, 4, 10),
            (3, "3 thành phần của bộ điều khiển vòng kín PID?", "Tỷ lệ ($K_p$), Tích phân ($K_i$), Vi phân ($K_d$).", 2.6, 12, 3, 6),
            (4, "Tọa độ đỉnh Parabol $y = ax^2 + bx + c$?", "$I\\left(-\\frac{b}{2a}; -\\frac{\\Delta}{4a}\\right)$", 2.7, 18, 4, 13),
            (4, "Công thức tích vô hướng hai vectơ $\\vec{a}(x_1;y_1)$ và $\\vec{b}(x_2;y_2)$?", "$\\vec{a}\\cdot\\vec{b} = x_1 x_2 + y_1 y_2$", 2.5, 0, 0, -1),
        ],
    )

    # ~1.520 XP (Cấp 6 • Tiến sĩ Tương lai) + 4 Daily Sprints
    _seed_xp_and_sprints(
        conn,
        uid,
        "hs_xuatsac",
        [
            ("LESSON_COMPLETE", 360, "Hoàn thành chuỗi 12 bài học 5E cốt lõi THPT", 42),
            ("LESSON_COMPLETE", 300, "Hoàn thành 10 bài chuyên sâu 8 môn STEM", 20),
            ("SIM_LAB", 350, "Thực hành 14+ phiên Phòng Lab Canvas 60 FPS", 14),
            ("QUIZ_HIGH_SCORE", 280, "Chuỗi 7 đề kiểm tra đạt xuất sắc ≥ 9.0/10", 8),
            ("DAILY_SPRINT", 150, "Hoàn thành 3 lượt Đấu trường 5 phút liên tiếp", 3),
            ("SM2_REVIEW", 70, "Duy trì chuỗi ôn thẻ công thức SM-2 90% nhớ chắc", 1),
        ],
        [
            (1, 5, 5, 165),
            (4, 5, 5, 178),
            (9, 4, 5, 190),
            (15, 5, 5, 172),
        ],
    )

    _seed_coding_progress(
        conn,
        uid,
        [
            "py-01-print-va-bien",
            "py-02-re-nhanh-va-vong-lap",
            "py-03-ham-va-danh-sach",
            "py-04-oop-va-de-quy",
            "cpp-01-cin-cout-va-bien",
            "cpp-02-dieu-kien-va-vong-lap-so-hoc",
            "cpp-03-stl-vector-va-sort",
            "cpp-04-class-va-tham-chieu",
            "java-01-println-va-kieu-bien",
            "java-02-dieu-kien-switch-vong-lap",
            "java-03-phuong-thuc-mang-arraylist",
            "html-01-cau-truc-trang-dau-tien",
        ],
    )

    _seed_english_data(
        conn,
        uid,
        ("K12", 12, "CONFIDENT", "IELTS", "en-GB"),
        [
            "en-k12-grade-10-present-perfect",
            "en-k12-grade-11-modals-relatives",
            "en-k12-grade-12-passive-ai-career",
            "en-comm-02-conversational-work-study",
            "en-comm-03-confident-opinion-stem",
            "en-cert-ielts-paraphrase-writing",
            "en-cert-vstep-b1-b2-letter-essay",
        ],
        [],
        [
            (
                "From my perspective, interactive simulations help students understand physics much better.",
                "From my perspective interactive simulations help students understand physics much better",
                "en-cert-ielts-paraphrase-writing",
                1,
            ),
            (
                "Artificial intelligence is transforming modern laboratories and scientific research worldwide.",
                "Artificial intelligence is transforming modern laboratories and scientific research worldwide",
                "en-k12-grade-12-passive-ai-career",
                5,
            ),
            (
                "Although technology saves time, we should still practice critical thinking daily.",
                "Although technology saves time we should still practice critical thinking daily",
                "en-comm-03-confident-opinion-stem",
                11,
            ),
        ],
    )

    _seed_study_documents(
        conn,
        uid,
        [
            {
                "filename": "Chuyen_De_Vat_Ly_12_Giao_Thoa_Song.pdf",
                "file_type": "PDF",
                "word_count": 680,
                "subject_tag": "Vật lý 12",
                "raw_excerpt": "Tổng hợp hiện tượng giao thoa sóng cơ hai nguồn kết hợp, cực đại d2-d1=k*lambda và cực tiểu d2-d1=(k+0.5)*lambda.",
                "summary_bullets": [
                    "Hai nguồn sóng kết hợp có cùng tần số và hiệu số pha không đổi theo thời gian.",
                    "Cực đại giao thoa xuất hiện tại những điểm có hiệu đường đi bằng số nguyên lần bước sóng.",
                    "Khoảng cách giữa hai cực đại liên tiếp trên đoạn nối hai nguồn bằng nửa bước sóng λ/2.",
                ],
                "key_concepts": ["Giao thoa sóng", "Nguồn kết hợp", "Cực đại giao thoa", "Bước sóng λ"],
                "flashcards": [
                    {"front": "Điều kiện cực đại giao thoa hai nguồn cùng pha?", "back": "d2 - d1 = k * lambda (k nguyên)."},
                    {"front": "Khoảng cách giữa hai vân cực đại liên tiếp trên đường nối hai nguồn?", "back": "lambda / 2."},
                ],
                "quiz_questions": [
                    {
                        "question": "Hai nguồn kết hợp cùng pha dao động với bước sóng λ = 4 cm. Khoảng cách giữa hai cực đại liên tiếp trên đoạn nối hai nguồn là:",
                        "options": ["1 cm", "2 cm", "4 cm", "8 cm"],
                        "answer": "2 cm",
                    }
                ],
                "sm2_imported": 1,
                "days_ago": 3,
            },
            {
                "filename": "On_Thi_THPT_Toan_12_Xac_Suat_Thong_Ke.docx",
                "file_type": "DOCX",
                "word_count": 540,
                "subject_tag": "Toán học 12",
                "raw_excerpt": "Phân phối nhị thức B(n, p), bảng Galton và quy tắc tính xác suất có điều kiện theo Chương trình GDPT 2018.",
                "summary_bullets": [
                    "Phân phối nhị thức hội tụ về phân phối chuẩn hình chuông khi số phép thử đủ lớn.",
                    "Công thức xác suất toàn phần và công thức Bayes hỗ trợ phân tích bài toán thực tiễn.",
                ],
                "key_concepts": ["Phân phối chuẩn", "Bảng Galton", "Xác suất có điều kiện", "Độ lệch chuẩn"],
                "flashcards": [
                    {"front": "Kỳ vọng của phân phối nhị thức B(n, p)?", "back": "E(X) = n * p."},
                ],
                "quiz_questions": [
                    {
                        "question": "Với phép thử Bernoulli lặp 100 lần và p = 0.5, kỳ vọng số lần thành công là:",
                        "options": ["25", "50", "75", "100"],
                        "answer": "50",
                    }
                ],
                "sm2_imported": 1,
                "days_ago": 10,
            },
        ],
    )

    _seed_classroom_and_tt22(
        conn,
        class_id,
        teacher_id,
        uid,
        [
            (1, "COMPLETED", "Đã hoàn thành kiểm chứng góc 30°–60° và nộp biểu đồ so sánh tầm xa.", 6),
            (2, "COMPLETED", "Đo đủ 7 vân cực đại giao thoa trên phòng thí nghiệm sóng 2 nguồn.", 2),
        ],
        [
            (1, "TX", 9.8, "Báo cáo thực nghiệm Phòng Lab Ném xiên", "Phân tích sai số chuẩn xác, trình bày khoa học.", 28),
            (1, "GK", 9.5, "Kiểm tra Giữa kỳ I — Vật lý & STEM", "Làm trọn vẹn cả 3 Phần đề chuẩn 2025.", 18),
            (1, "CK", 9.6, "Kiểm tra Cuối kỳ I — Tổng hợp STEM", "Năng lực Vận dụng cao xuất sắc (TT22: Tốt).", 5),
        ],
    )


def _seed_persona_kha(
    conn: sqlite3.Connection, uid: int, class_id: int, teacher_id: int, sim_map: dict[int, Any]
) -> None:
    """hs_kha — Lê Ngọc Bảo Trâm (Lớp 10 THPT • CTST): Khá, TT22 Khá, ML LOW_RISK/MEDIUM_RISK (~7.4–8.2đ)."""
    # 14/26 bài học (~54%), 7 phiên Lab, chuỗi 7 ngày liên tiếp (0..6, nghỉ ngày 7)
    lesson_ids = [1, 2, 4, 5, 7, 9, 12, 13, 14, 15, 17, 18, 21, 25]
    lesson_days = [0, 1, 2, 3, 4, 5, 6, 10, 14, 19, 25, 31, 38, 46]
    sim_ids = [1, 2, 4, 10, 13, 15, 18]
    sim_days = [1, 3, 5, 12, 20, 28, 37]
    notes = {
        13: ("Quy luật phân li Mendel cho tỷ lệ kiểu hình 3:1 ở F2 khi lai hai cơ thể dị hợp Aa × Aa.", "Aa × Aa → 1AA : 2Aa : 1aa"),
    }
    _seed_lessons_and_sims(conn, uid, lesson_ids, lesson_days, sim_ids, sim_days, sim_map, notes)

    # 5 lượt nộp đề điểm 7.2–8.5 (mạnh Sinh/Hóa, hơi yếu 2 câu vận dụng cao Toán/Lý -> đúng 2 câu sai đang ôn)
    quiz_plans = [
        (7, [True, True, True, True, True, False], 2, 390, True),                # Sinh học: ~8.5 (đã ôn lại)
        (9, [True, True, True, True, False], 6, 350, True),                      # Hóa học: ~8.2 (đã ôn lại)
        (1, [True, True, True, False], 11, 410, False),                          # Vật lý: sai 1 câu HARD -> pending #1
        (12, [True, True, True, True, True, True, False, False], 19, 690, True), # Giữa kỳ Lý 10 (~7.5, đã ôn xong)
        (13, [True, True, True, True, True, True, False, True], 29, 710, False), # Cuối kỳ Toán-Tin (~7.8, pending #2)
    ]
    last_sub_id = None
    for qid, mask, d_ago, sec, mastered in quiz_plans:
        sid, _, _ = _seed_quiz_submission(
            conn,
            uid,
            qid,
            mask,
            d_ago,
            sec,
            partial_tf_correct=2,
            error_categories=["FORMULA_ERROR", "CONCEPT_GAP"],
            master_wrong_questions=mastered,
        )
        if d_ago == 2:
            last_sub_id = sid

    _seed_ai_recommendation(
        conn,
        uid,
        topic_id=13 if conn.execute("SELECT 1 FROM topics WHERE topic_id = 13").fetchone() else 1,
        submission_id=last_sub_id,
        competency_level="GOOD",
        ai_source="GROQ_LLM",
        items=[
            "Ôn lại 2 câu Vận dụng cao Toán/Vật lý trong Sổ tay câu sai",
            "Phát huy thế mạnh Sinh học & Hóa học bằng phòng Lab Chuẩn độ pH",
        ],
        feedback=(
            "Trâm có nền tảng Sinh học, Hóa học và Tiếng Anh rất vững (đạt 8.0–10.0). "
            "Chỉ cần dành thêm thời gian khắc phục 2 câu Vận dụng cao ở Vật lý và Toán để bứt phá lên mức Tốt."
        ),
        days_ago=2,
        is_completed=0,
        rating=5,
    )

    # 8 thẻ SM-2: 6 đã thuộc (75% retention), 2 thẻ đến hạn ôn
    _seed_review_cards(
        conn,
        uid,
        [
            (1, "Tỷ lệ kiểu hình F2 trong phép lai một cặp tính trạng Mendel Aa × Aa?", "3 trội : 1 lặn.", 2.6, 12, 3, 7),
            (1, "Môi trường trung tính ở 25°C có giá trị pH bằng bao nhiêu?", "pH = 7 ($[H^+] = [OH^-] = 10^{-7}M$).", 2.6, 10, 3, 6),
            (1, "Công thức tính độ cao cực đại ném xiên $H$?", "$H = \\frac{v_0^2 \\sin^2\\alpha}{2g}$", 2.5, 6, 2, 4),
            (1, "Phiên mã (Transcription) tổng hợp phân tử nào từ mạch gốc DNA?", "mRNA theo nguyên tắc bổ sung A-U, T-A, G-C, C-G.", 2.5, 9, 2, 5),
            (4, "Điều kiện để Parabol $y = ax^2 + bx + c$ cắt trục hoành tại 2 điểm?", "$a \\neq 0$ và $\\Delta = b^2 - 4ac > 0$.", 2.5, 6, 2, 4),
            (2, "Khác biệt chính giữa tìm kiếm tuần tự và tìm kiếm nhị phân?", "Nhị phân yêu cầu mảng đã sắp xếp, tốc độ $O(\\log n)$.", 2.4, 5, 1, 3),
            (1, "Khi nào hai góc ném $\\alpha_1, \\alpha_2$ có cùng tầm xa $L$?", "Khi $\\alpha_1 + \\alpha_2 = 90^\\circ$ (bỏ qua sức cản).", 2.2, 0, 0, -2),
            (4, "Tích vô hướng hai vectơ vuông góc bằng bao nhiêu?", "$\\vec{a}\\cdot\\vec{b} = 0$.", 2.3, 0, 0, -1),
        ],
    )

    # ~720 XP (Cấp 4 • Nhà Thí nghiệm) + 2 Daily Sprints
    _seed_xp_and_sprints(
        conn,
        uid,
        "hs_kha",
        [
            ("LESSON_COMPLETE", 300, "Hoàn thành 10 bài học 5E Sinh – Hóa – Lý", 30),
            ("SIM_LAB", 175, "Hoàn thành 7 phiên thực nghiệm Phòng Lab Canvas", 12),
            ("QUIZ_HIGH_SCORE", 120, "Đạt điểm Giỏi trên 3 đề kiểm tra Hóa/Sinh/Lý", 6),
            ("DAILY_SPRINT", 100, "Hoàn thành 2 lượt Đấu trường 5 phút liên môn", 3),
            ("SM2_REVIEW", 15, "Ôn tập đều thẻ công thức SM-2", 1),
        ],
        [
            (3, 4, 5, 210),
            (12, 4, 5, 225),
        ],
    )

    _seed_coding_progress(
        conn,
        uid,
        [
            "py-01-print-va-bien",
            "py-02-re-nhanh-va-vong-lap",
            "html-01-cau-truc-trang-dau-tien",
            "html-02-mau-sac-va-box-model",
            "html-03-flexbox-va-css-grid",
        ],
    )

    _seed_english_data(
        conn,
        uid,
        ("K12", 10, "CONVERSATIONAL", "IELTS", "en-US"),
        [
            "en-k12-grade-09-conditionals",
            "en-k12-grade-10-present-perfect",
            "en-comm-01-basic-daily-life",
            "en-comm-02-conversational-work-study",
            "en-cert-ielts-paraphrase-writing",
            "en-cert-toeic-part5-part7",
        ],
        [],
        [
            (
                "Could we reschedule our project meeting to Thursday afternoon?",
                "Could we reschedule project meeting to Thursday afternoon",
                "en-comm-02-conversational-work-study",
                1,
            ),
            (
                "From my perspective, interactive simulations help students understand physics much better.",
                "From my perspective interactive simulation help student understand physics better",
                "en-cert-ielts-paraphrase-writing",
                5,
            ),
            (
                "I have studied chemistry and biology in our school laboratory for two years.",
                "I studied chemistry and biology in school laboratory for two year",
                "en-k12-grade-10-present-perfect",
                14,
            ),
        ],
    )

    _seed_study_documents(
        conn,
        uid,
        [
            {
                "filename": "On_Tap_Sinh_Hoa_Lop_10_Chuyen_Sau.pdf",
                "file_type": "PDF",
                "word_count": 460,
                "subject_tag": "Sinh – Hóa 10",
                "raw_excerpt": "Tóm tắt tốc độ phản ứng hóa học, thang pH chuẩn độ và quy luật di truyền Mendel cơ bản.",
                "summary_bullets": [
                    "Nhiệt độ, nồng độ, diện tích tiếp xúc và chất xúc tác làm tăng tần số va chạm hiệu quả.",
                    "Phép lai phân tích giúp kiểm tra kiểu gen của cá thể mang tính trạng trội.",
                ],
                "key_concepts": ["Tốc độ phản ứng", "Chất xúc tác", "Định luật Mendel", "Phép lai phân tích"],
                "flashcards": [
                    {"front": "Chất xúc tác ảnh hưởng thế nào đến năng lượng hoạt hóa?", "back": "Làm giảm năng lượng hoạt hóa nên tăng tốc độ phản ứng."},
                ],
                "quiz_questions": [
                    {
                        "question": "Yếu tố nào KHÔNG làm tăng tốc độ phản ứng giữa chất rắn và dung dịch?",
                        "options": ["Nghiền nhỏ chất rắn", "Tăng nhiệt độ", "Giảm nồng độ dung dịch", "Thêm xúc tác phù hợp"],
                        "answer": "Giảm nồng độ dung dịch",
                    }
                ],
                "sm2_imported": 1,
                "days_ago": 4,
            }
        ],
    )

    _seed_classroom_and_tt22(
        conn,
        class_id,
        teacher_id,
        uid,
        [
            (1, "COMPLETED", "Hoàn thành thực nghiệm ném xiên và nộp đủ bảng ghi nhận.", 11),
            (2, "COMPLETED", "Đã thực hành mô phỏng giao thoa sóng và trả lời câu hỏi định tính.", 4),
        ],
        [
            (1, "TX", 7.8, "Thực hành phòng Lab Hóa – Lý", "Ghi chép cẩn thận, còn sai nhẹ đổi đơn vị.", 24),
            (1, "GK", 7.6, "Kiểm tra Giữa kỳ I — STEM lớp 10", "Đạt mức Khá vững, mạnh câu nhận biết và thông hiểu.", 15),
            (1, "CK", 7.8, "Kiểm tra Cuối kỳ I — STEM lớp 10", "Xếp loại Khá chuẩn Thông tư 22.", 4),
        ],
    )


def _seed_persona_trungbinh(
    conn: sqlite3.Connection, uid: int, class_id: int, teacher_id: int, sim_map: dict[int, Any]
) -> None:
    """hs_trungbinh — Phạm Gia Huy (Lớp 9 THCS • CD): Trung bình, TT22 Đạt, ML MEDIUM_RISK (~5.6–6.5đ)."""
    # 10/26 bài học (~38%), 4 phiên Lab, chuỗi 3 ngày liên tiếp (0, 1, 2; nghỉ ngày 3)
    lesson_ids = [2, 4, 7, 11, 13, 21, 22, 23, 25, 26]
    lesson_days = [0, 1, 2, 7, 13, 19, 25, 32, 39, 46]
    sim_ids = [2, 4, 9, 10]
    sim_days = [1, 8, 16, 26]
    _seed_lessons_and_sims(conn, uid, lesson_ids, lesson_days, sim_ids, sim_days, sim_map)

    # 5 lượt nộp đề trung bình ~6.2–6.6 (< 7.0) vững Biết/Hiểu, hổng Vận dụng -> 5 câu sai trong Sổ tay, 2 tự phản tư -> ML MEDIUM_RISK ổn định cả trước & sau retrain!
    quiz_plans = [
        (1, [True, True, True, False], 2, 490, False, True),                              # 6.36đ — 1 câu sai (pending #1, refl #1)
        (5, [True, True, True, False, False], 9, 510, False, False),                      # 6.67đ — 2 câu sai (pending #2-3)
        (11, [True, True, True, True, True, False, False, False], 18, 760, True, False),  # ~6.25đ (3 câu sai đã ôn lại)
        (7, [True, True, True, True, False, False], 30, 520, True, False),                # 6.25đ (2 câu sai đã ôn lại)
        (10, [True, True, True, False, False], 38, 480, False, False),                    # ~6.4đ (HK2) — 2 câu sai (pending #4-5)
    ]
    last_sub_id = None
    for qid, mask, d_ago, sec, mastered, rec_refl in quiz_plans:
        sid, _, _ = _seed_quiz_submission(
            conn,
            uid,
            qid,
            mask,
            d_ago,
            sec,
            partial_tf_correct=2,
            error_categories=["FORMULA_ERROR", "UNIT_CALC_ERROR", "CONCEPT_GAP"],
            master_wrong_questions=mastered,
            record_reflections=rec_refl,
        )
        if d_ago == 2:
            last_sub_id = sid

    _seed_ai_recommendation(
        conn,
        uid,
        topic_id=1,
        submission_id=last_sub_id,
        competency_level="AVERAGE",
        ai_source="SCIKIT_FALLBACK",
        items=[
            "Xử lý 5 câu sai tồn đọng trong Sổ tay (chủ yếu mức Vận dụng)",
            "Ôn 6 thẻ công thức SM-2 đang đến hạn để củng cố trí nhớ",
        ],
        feedback=(
            "Huy đã nắm cơ bản các câu mức Biết và Hiểu (5.5–6.5/10), nhưng còn lúng túng ở bước vận dụng "
            "công thức tính toán. Nên bật Gia sư Socratic 3 tầng và thực hành thêm trên Phòng Lab ảo."
        ),
        days_ago=2,
        is_completed=0,
        rating=4,
    )

    # 15 thẻ SM-2: 9 đã ôn cơ bản (60% retention) + đúng 6 thẻ đến hạn ôn -> ML MEDIUM_RISK (~6.1–6.3đ Đạt)
    _seed_review_cards(
        conn,
        uid,
        [
            (1, "Công thức định luật Ohm cho đoạn mạch?", "$I = \\frac{U}{R}$", 2.4, 5, 1, 3),
            (1, "Đơn vị đo cường độ dòng điện trong hệ SI?", "Ampe (A).", 2.5, 6, 2, 4),
            (4, "Hệ số $a < 0$ làm Parabol quay bề lõm về đâu?", "Hướng xuống dưới.", 2.4, 4, 1, 2),
            (1, "Công thức tốc độ trung bình $v$?", "$v = \\frac{s}{t}$", 2.5, 5, 1, 3),
            (2, "Phép tìm kiếm tuần tự có độ phức tạp thời gian bao nhiêu?", "$O(n)$.", 2.4, 5, 1, 3),
            (3, "Cổng AND 2 ngõ vào xuất mức 1 khi nào?", "Khi cả A = 1 và B = 1.", 2.4, 6, 1, 4),
            (4, "Tọa độ đỉnh của Parabol $y = x^2$ là điểm nào?", "Gốc tọa độ $O(0; 0)$.", 2.5, 5, 1, 3),
            (1, "Ánh sáng truyền theo đường nào trong môi trường trong suốt đồng tính?", "Đường thẳng.", 2.5, 6, 1, 5),
            (1, "pH của dung dịch trung tính ở 25°C bằng bao nhiêu?", "pH = 7.", 2.4, 5, 1, 4),
            (1, "Công thức tính độ cao cực đại $H$ trong ném xiên?", "$H = \\frac{v_0^2 \\sin^2\\alpha}{2g}$", 2.1, 0, 0, -4),
            (1, "Công thức thấu kính hội tụ liên hệ $f, d, d'$?", "$\\frac{1}{f} = \\frac{1}{d} + \\frac{1}{d'}$", 2.0, 0, 0, -3),
            (3, "Điện trở tương đương hai điện trở mắc song song?", "$\\frac{1}{R_{td}} = \\frac{1}{R_1} + \\frac{1}{R_2}$", 2.1, 0, 0, -3),
            (3, "Bảng chân trị cổng logic XOR cho đầu ra 1 khi nào?", "Khi hai ngõ vào A và B khác nhau.", 2.2, 0, 0, -2),
            (4, "Biệt thức $\\Delta$ của phương trình bậc hai?", "$\\Delta = b^2 - 4ac$", 2.1, 0, 0, -2),
            (1, "Yếu tố nào làm tăng tốc độ phản ứng hóa học?", "Tăng nhiệt độ, tăng nồng độ, tăng diện tích tiếp xúc, dùng xúc tác.", 2.2, 0, 0, -1),
        ],
    )

    # ~320 XP (Cấp 3 • Kỹ thuật viên Trẻ) + 1 Daily Sprint
    _seed_xp_and_sprints(
        conn,
        uid,
        "hs_trungbinh",
        [
            ("LESSON_COMPLETE", 180, "Hoàn thành 6 bài học KHTN & Toán THCS", 23),
            ("SIM_LAB", 75, "Hoàn thành 3 phiên thực hành Lab cơ bản", 11),
            ("DAILY_SPRINT", 50, "Hoàn thành 1 lượt Đấu trường 5 phút", 6),
            ("SM2_REVIEW", 5, "Ôn thẻ công thức SM-2", 2),
        ],
        [
            (6, 3, 5, 255),
        ],
    )

    _seed_coding_progress(
        conn,
        uid,
        ["py-01-print-va-bien"],
        ["py-02-re-nhanh-va-vong-lap"],
    )

    _seed_english_data(
        conn,
        uid,
        ("K12", 9, "BASIC", "CAMBRIDGE", "en-US"),
        ["en-k12-grade-08-comparatives", "en-comm-01-basic-daily-life"],
        ["en-k12-grade-09-conditionals"],
        [
            (
                "If it rains tomorrow, we will stay inside and review our science notes.",
                "If rain tomorrow we stay inside review science",
                "en-k12-grade-09-conditionals",
                2,
            ),
            (
                "I study English every morning with my friends.",
                "I stady English morning with friend",
                "en-comm-01-basic-daily-life",
                10,
            ),
        ],
    )

    _seed_classroom_and_tt22(
        conn,
        class_id,
        teacher_id,
        uid,
        [
            (1, "LATE", "Đã nộp bài thực nghiệm ném xiên trễ 1 ngày, cần bổ sung công thức H.", 8),
        ],
        [
            (1, "TX", 6.0, "Kiểm tra miệng & bài tập KHTN", "Nắm được lý thuyết cơ bản.", 26),
            (1, "GK", 5.8, "Kiểm tra Giữa kỳ I — KHTN 9", "Cần luyện thêm phần bài tập vận dụng.", 16),
            (1, "CK", 6.0, "Kiểm tra Cuối kỳ I — STEM THCS", "Đạt chuẩn Thông tư 22 (mức Đạt).", 5),
        ],
    )


def _seed_persona_yeu(
    conn: sqlite3.Connection, uid: int, class_id: int, teacher_id: int, sim_map: dict[int, Any]
) -> None:
    """hs_yeu — Đặng Quốc Bảo (Lớp 11 THPT • KNTT): Yếu — Cảnh báo ML HIGH_RISK (~3.0–4.4đ), TT22 Chưa đạt."""
    # Chỉ 3/26 bài học (~11.5%), 1 phiên Lab, chuỗi 1 ngày (chỉ có 1 mốc rời rạc ngày 0, trống ngày 1..9)
    lesson_ids = [1, 2, 3]
    lesson_days = [0, 22, 35]
    sim_ids = [1]
    sim_days = [22]
    _seed_lessons_and_sims(conn, uid, lesson_ids, lesson_days, sim_ids, sim_days, sim_map)

    # 4 lượt nộp đề điểm thấp 3.5–4.8 (sai cả bậc Biết/Hiểu) -> tạo đúng 9 câu sai tồn đọng trong Sổ tay, ML HIGH_RISK ~3.2đ
    quiz_plans = [
        (1, [True, True, False, False], 11, 540),                        # ~3.6đ — 2 câu sai (1..2)
        (2, [True, False], 21, 380),                                     # ~4.0đ — 1 câu sai (3)
        (9, [True, True, False, False, False], 32, 600),                 # ~3.6đ — 3 câu sai (4..6)
        (7, [True, True, True, False, False, False], 45, 620),           # ~4.6đ — 3 câu sai (7..9)
    ]
    last_sub_id = None
    for qid, mask, d_ago, sec in quiz_plans:
        sid, _, _ = _seed_quiz_submission(
            conn,
            uid,
            qid,
            mask,
            d_ago,
            sec,
            partial_tf_correct=0,
            error_categories=["CONCEPT_GAP", "FORMULA_ERROR", "MISREAD_PROMPT", "UNIT_CALC_ERROR"],
            master_wrong_questions=False,
        )
        if d_ago == 11:
            last_sub_id = sid

    _seed_ai_recommendation(
        conn,
        uid,
        topic_id=1,
        submission_id=last_sub_id,
        competency_level="NEEDS_SUPPORT",
        ai_source="SCIKIT_FALLBACK",
        items=[
            "Cảnh báo rủi ro cao (HIGH_RISK): Bắt đầu khắc phục ngay 9 câu sai tồn đọng",
            "Ôn 8 thẻ công thức SM-2 quá hạn (tỷ lệ nhớ hiện chỉ ~25%)",
            "Mở lại Bài 1 (Chuyển động ném xiên) cùng Gia sư Socratic từ bước cơ bản",
        ],
        feedback=(
            "Cảnh báo học tập sớm: Điểm kiểm tra trung bình đang ở mức Chưa đạt (3.0–4.4/10) và tồn đọng 9 câu sai "
            "chưa ôn lại, bao gồm cả câu mức Biết/Hiểu. Giáo viên và phụ huynh cần hỗ trợ lập lịch ôn 15 phút/ngày."
        ),
        days_ago=11,
        is_completed=0,
        rating=3,
    )

    # 11 thẻ SM-2: chỉ 3 thẻ đã ôn (27% ~ 25% retention), 8 thẻ quá hạn nhiều ngày
    _seed_review_cards(
        conn,
        uid,
        [
            (1, "Đơn vị đo gia tốc trọng trường $g$?", "$m/s^2$", 2.1, 3, 1, 2),
            (3, "Cổng AND cho đầu ra 1 khi nào?", "Khi tất cả ngõ vào đều bằng 1.", 2.0, 2, 1, 1),
            (4, "Đồ thị hàm số bậc hai có tên gọi là gì?", "Đường Parabol.", 2.1, 2, 1, 1),
            (1, "Góc ném nào cho tầm xa cực đại trong chân không?", "$45^\\circ$", 1.5, 0, 0, -14),
            (1, "Công thức tính độ cao cực đại $H$?", "$H = \\frac{v_0^2 \\sin^2\\alpha}{2g}$", 1.5, 0, 0, -12),
            (1, "Thang pH của dung dịch axit ở 25°C nằm trong khoảng nào?", "$\\text{pH} < 7$", 1.6, 0, 0, -10),
            (1, "Thang pH của dung dịch bazơ ở 25°C nằm trong khoảng nào?", "$\\text{pH} > 7$", 1.6, 0, 0, -9),
            (3, "Công thức định luật Ohm cho đoạn mạch?", "$I = \\frac{U}{R}$", 1.5, 0, 0, -7),
            (3, "Cổng XOR cho ngõ ra 1 khi hai ngõ vào thế nào?", "Khác nhau (A ≠ B).", 1.6, 0, 0, -6),
            (4, "Công thức tính biệt thức $\\Delta$?", "$\\Delta = b^2 - 4ac$", 1.5, 0, 0, -4),
            (2, "Độ phức tạp của thuật toán tìm kiếm nhị phân?", "$O(\\log n)$", 1.6, 0, 0, -3),
        ],
    )

    # ~75 XP (Cấp 1 • Tập sự STEM), 0 Daily Sprints
    _seed_xp_and_sprints(
        conn,
        uid,
        "hs_yeu",
        [
            ("LESSON_COMPLETE", 30, "Hoàn thành Bài 1: Chuyển động ném xiên", 22),
            ("SIM_LAB", 25, "Trải nghiệm 1 phiên Phòng Lab Ném xiên", 22),
            ("SM2_REVIEW", 10, "Thử ôn tập thẻ công thức SM-2", 14),
        ],
        [],
    )

    _seed_coding_progress(conn, uid, [], ["py-01-print-va-bien"])

    # Tiếng Anh mức ZERO (Mất gốc) kèm lịch sử luyện nói ~45–52% (nhiều từ MISSED/CLOSE)
    _seed_english_data(
        conn,
        uid,
        ("COMMUNICATION", 11, "ZERO", "IELTS", "en-US"),
        [],
        ["en-comm-00-zero-ipa-svo"],
        [
            (
                "I study English every morning with my friends.",
                "I stady Englis morning friend",
                "en-comm-00-zero-ipa-svo",
                3,
            ),
            (
                "I see a big ship near the beach.",
                "I see big sheep bich",
                "en-comm-00-zero-ipa-svo",
                9,
            ),
            (
                "Can you help me understand this simple physics formula?",
                "Can you help understan simpel",
                "en-comm-00-zero-ipa-svo",
                18,
            ),
        ],
    )

    _seed_classroom_and_tt22(
        conn,
        class_id,
        teacher_id,
        uid,
        [],
        [
            (1, "TX", 3.5, "Bài tập cơ bản Chương 1", "Cần kèm thêm kiến thức nền và công thức.", 29),
            (1, "GK", 3.2, "Kiểm tra Giữa kỳ I — STEM lớp 11", "Hổng nhiều câu Biết/Hiểu, đề nghị phụ đạo.", 17),
            (1, "CK", 3.8, "Kiểm tra Cuối kỳ I — STEM lớp 11", "Xếp loại Chưa đạt theo Thông tư 22.", 6),
        ],
    )


def _seed_persona_chuyencode(
    conn: sqlite3.Connection, uid: int, class_id: int, teacher_id: int, sim_map: dict[int, Any]
) -> None:
    """hs_chuyencode — Võ Thanh Tùng (Lớp 12 THPT • CTST): Lệch môn — Giỏi Tin/Toán/Robotics, Yếu Hóa/Sinh & TA mất gốc."""
    # 15/26 bài học tập trung Tin/Toán/Điện/Robotics, 11 phiên Lab mạch/Robotics/Code, chuỗi 8 ngày (0..7)
    lesson_ids = [1, 3, 4, 5, 6, 8, 10, 11, 12, 16, 19, 20, 23, 24, 26]
    lesson_days = [0, 1, 2, 3, 4, 5, 6, 7, 11, 16, 22, 28, 35, 42, 49]
    sim_ids = [3, 4, 5, 7, 8, 9, 11, 12, 16, 19, 20]
    sim_days = [0, 2, 4, 6, 10, 15, 21, 27, 33, 40, 48]
    notes = {
        16: ("Động học ngược 2-DOF dùng định lý hàm cos để tìm góc khớp θ2 trước khi tính θ1.", "$\\cos\\theta_2 = \\frac{x^2+y^2-L_1^2-L_2^2}{2L_1 L_2}$"),
    }
    _seed_lessons_and_sims(conn, uid, lesson_ids, lesson_days, sim_ids, sim_days, sim_map, notes)

    # Điểm cực lệch môn: Tin/Toán/Robotics 9.5–10.0, nhưng Hóa/Sinh thấp ~4.5–5.5!
    quiz_plans = [
        (2, [True, True], 1, 160, False),                                          # Điện/Logic: 10.0
        (3, [True], 3, 85, False),                                                 # Toán Parabol: 10.0
        (4, [True, True, True, True, True, True], 6, 320, False),                  # Thuật toán (TECH): 10.0
        (10, [True, True, True, True, True], 10, 340, False),                      # Robotics (ENG): 10.0
        (13, [True, True, True, True, True, True, True, True], 16, 580, False),    # Toán & Tin CK (MATH): 10.0
        (9, [True, True, False, False, False], 23, 480, False),                    # Hóa học pH (SCI): ~4.0–4.5 (3 câu sai)
        (7, [True, True, True, False, False, False], 31, 500, False),              # Sinh học Mendel (SCI): ~4.8–5.2 (3 câu sai)
    ]
    last_sub_id = None
    for qid, mask, d_ago, sec, mastered in quiz_plans:
        sid, _, _ = _seed_quiz_submission(
            conn,
            uid,
            qid,
            mask,
            d_ago,
            sec,
            partial_tf_correct=1,
            error_categories=["CONCEPT_GAP", "MISREAD_PROMPT"],
            master_wrong_questions=mastered,
        )
        if d_ago == 23:
            last_sub_id = sid

    _seed_ai_recommendation(
        conn,
        uid,
        topic_id=15 if conn.execute("SELECT 1 FROM topics WHERE topic_id = 15").fetchone() else 2,
        submission_id=last_sub_id,
        competency_level="GOOD",
        ai_source="GROQ_LLM",
        items=[
            "Bù lỗ hổng Hóa học (Chuẩn độ pH) và Sinh học (Di truyền Mendel) trong Sổ tay câu sai",
            "Bắt đầu lộ trình Tiếng Anh Mất gốc (ZERO → IPA & S-V-O) để phục vụ đọc tài liệu lập trình",
        ],
        feedback=(
            "Tùng thể hiện năng lực vượt trội ở Tin học, Toán ứng dụng và Robotics (đạt tuyệt đối 9.5–10.0 và hoàn thành 75% Học viện Lập trình), "
            "nhưng đang học lệch khá rõ: Hóa học/Sinh học mới ở mức 4.5–5.2 và Tiếng Anh đang ở mức mất gốc."
        ),
        days_ago=3,
        is_completed=0,
        rating=5,
    )

    # 8 thẻ SM-2: 5 thẻ Tin/Toán/Robotics đã thuộc chắc, 3 thẻ Hóa/Sinh đang quá hạn (62.5% retention)
    _seed_review_cards(
        conn,
        uid,
        [
            (2, "Độ phức tạp thuật toán tìm đường ngắn nhất A* phụ thuộc gì?", "Hàm heuristic $h(n)$ chấp nhận được.", 2.8, 18, 4, 11),
            (2, "Cấu trúc dữ liệu LIFO được cài đặt bằng gì?", "Ngăn xếp (Stack).", 2.7, 15, 4, 9),
            (3, "Hàm mục tiêu của bộ điều khiển PID gồm các khâu nào?", "P (hiện tại), I (tích lũy sai số), D (tốc độ biến thiên).", 2.6, 12, 3, 7),
            (4, "Độ lớn vectơ $\\vec{u}(x; y)$ tính thế nào?", "$|\\vec{u}| = \\sqrt{x^2 + y^2}$", 2.7, 14, 3, 8),
            (3, "Bảng chân trị cổng NAND là phủ định của cổng nào?", "Phủ định của cổng AND.", 2.6, 10, 3, 6),
            (1, "Tại điểm tương đương chuẩn độ Axit mạnh – Bazơ mạnh, pH bằng?", "pH = 7.0", 1.9, 0, 0, -5),
            (1, "Kiểu gen dị hợp tử một cặp gen được ký hiệu thế nào?", "Aa (1 alen trội, 1 alen lặn).", 2.0, 0, 0, -4),
            (1, "Phản ứng trung hòa giữa HCl và NaOH tạo ra sản phẩm gì?", "Muối NaCl và nước $H_2O$.", 2.0, 0, 0, -2),
        ],
    )

    # ~1.120 XP (Cấp 5 • Học giả STEM) + 3 Daily Sprints
    _seed_xp_and_sprints(
        conn,
        uid,
        "hs_chuyencode",
        [
            ("LESSON_COMPLETE", 330, "Hoàn thành 15 bài học chuyên sâu Tin – Toán – Robotics", 35),
            ("SIM_LAB", 275, "Thực hành 11 phiên Lab Thuật toán, Mạch điện & Robotics", 18),
            ("QUIZ_HIGH_SCORE", 200, "Đạt điểm tuyệt đối 10/10 trên 5 đề Tin/Toán/Robotics", 10),
            ("CODING_TRACK", 180, "Hoàn thành 75% lộ trình Học Lập trình 5 ngôn ngữ", 5),
            ("DAILY_SPRINT", 125, "Hoàn thành 3 lượt Đấu trường 5 phút", 2),
        ],
        [
            (2, 4, 5, 195),
            (8, 4, 5, 205),
            (19, 5, 5, 180),
        ],
    )

    # >= 70% kho Học Lập trình: 15/20 bài (75%) đủ cả 5 nhánh Python, C, C++, Java, HTML/CSS!
    _seed_coding_progress(
        conn,
        uid,
        [
            "py-01-print-va-bien",
            "py-02-re-nhanh-va-vong-lap",
            "py-03-ham-va-danh-sach",
            "py-04-oop-va-de-quy",
            "c-01-main-va-printf",
            "c-02-kieu-du-lieu-va-vong-lap",
            "c-03-ham-va-mang-1-chieu",
            "cpp-01-cin-cout-va-bien",
            "cpp-02-dieu-kien-va-vong-lap-so-hoc",
            "cpp-03-stl-vector-va-sort",
            "java-01-println-va-kieu-bien",
            "java-02-dieu-kien-switch-vong-lap",
            "html-01-cau-truc-trang-dau-tien",
            "html-02-mau-sac-va-box-model",
            "html-03-flexbox-va-css-grid",
        ],
        ["c-04-con-tro-va-bo-nho", "cpp-04-class-va-tham-chieu"],
    )

    # Tiếng Anh mức ZERO (Mất gốc)
    _seed_english_data(
        conn,
        uid,
        ("COMMUNICATION", 12, "ZERO", "TOEIC", "en-US"),
        [],
        ["en-comm-00-zero-ipa-svo"],
        [
            (
                "I write clean code in Python and C++ every evening.",
                "I rait clin code Python every evning",
                "en-comm-00-zero-ipa-svo",
                4,
            ),
            (
                "I study English every morning with my friends.",
                "I stady English morning with frend",
                "en-comm-00-zero-ipa-svo",
                12,
            ),
        ],
    )

    _seed_study_documents(
        conn,
        uid,
        [
            {
                "filename": "Ghi_Chu_Thuat_Toan_STL_Va_Do_Thi.md",
                "file_type": "MD",
                "word_count": 510,
                "subject_tag": "Tin học 12",
                "raw_excerpt": "Tổng hợp STL vector, priority_queue và thuật toán tìm đường ngắn nhất BFS / Dijkstra / A* trong C++.",
                "summary_bullets": [
                    "std::sort đạt độ phức tạp O(n log n) dựa trên Introsort.",
                    "Thuật toán A* mở rộng Dijkstra bằng hàm ước lượng heuristic giúp giảm số đỉnh duyệt.",
                ],
                "key_concepts": ["Introsort", "Binary Search", "Thuật toán A*", "Priority Queue"],
                "flashcards": [
                    {"front": "Khi nào BFS tìm được đường đi ngắn nhất?", "back": "Khi đồ thị không có trọng số (hoặc mọi cạnh trọng số bằng 1)."},
                ],
                "quiz_questions": [
                    {
                        "question": "Cấu trúc dữ liệu nào phù hợp nhất để cài đặt hàng đợi ưu tiên trong Dijkstra?",
                        "options": ["Stack", "Min-Heap / priority_queue", "Linked List đơn", "Queue thường"],
                        "answer": "Min-Heap / priority_queue",
                    }
                ],
                "sm2_imported": 1,
                "days_ago": 5,
            }
        ],
    )

    _seed_classroom_and_tt22(
        conn,
        class_id,
        teacher_id,
        uid,
        [
            (1, "COMPLETED", "Tự viết script kiểm chứng tầm xa góc phụ nhau khớp mô phỏng 100%.", 7),
            (2, "COMPLETED", "Đã hoàn thành thí nghiệm giao thoa sóng.", 3),
        ],
        [
            (1, "TX", 9.5, "Dự án lập trình thuật toán & Robotics", "Tư duy thuật toán nổi bật.", 25),
            (1, "TX", 5.5, "Thực hành Hóa học – Sinh học tích hợp", "Cần chú ý hơn các môn Khoa học Tự nhiên.", 20),
            (1, "GK", 7.5, "Kiểm tra Giữa kỳ I — Liên môn STEM", "Mạnh Tin/Toán, yếu phần Hóa.", 14),
            (1, "CK", 7.8, "Kiểm tra Cuối kỳ I — Tổng hợp STEM", "Xếp loại Khá (cần cân bằng Hóa/Sinh).", 4),
        ],
    )


def _seed_persona_lop6(
    conn: sqlite3.Connection, uid: int, class_id: int, teacher_id: int, sim_map: dict[int, Any]
) -> None:
    """hs_lop6 — Nguyễn Minh Anh (Lớp 6 THCS • KNTT): Đầu cấp Khá, TT22 Khá, ML LOW_RISK/MEDIUM_RISK (~7.5–8.0đ)."""
    # 10/26 bài học tập trung KHTN/Toán cơ bản THCS, 5 phiên Lab, chuỗi 5 ngày liên tiếp (0..4, nghỉ ngày 5)
    lesson_ids = [2, 4, 7, 11, 13, 21, 22, 23, 25, 26]
    lesson_days = [0, 1, 2, 3, 4, 9, 15, 22, 30, 40]
    sim_ids = [2, 4, 9, 10, 13]
    sim_days = [1, 3, 12, 21, 32]
    _seed_lessons_and_sims(conn, uid, lesson_ids, lesson_days, sim_ids, sim_days, sim_map)

    # 4 lượt nộp đề cơ bản điểm 7.5–8.2 (vững nền tảng đầu cấp, 1 câu sai nhẹ đang ôn)
    quiz_plans = [
        (5, [True, True, True, True, False], 2, 420, True),                         # ~8.0 (đã ôn xong)
        (11, [True, True, True, True, True, True, False, False], 9, 650, True),     # ~7.5 (đã ôn xong)
        (7, [True, True, True, True, True, False], 17, 430, False),                 # ~8.0 (1 câu sai đang ôn)
        (8, [True, True, True, True, False], 27, 410, True),                        # ~7.5 (đã ôn xong)
    ]
    last_sub_id = None
    for qid, mask, d_ago, sec, mastered in quiz_plans:
        sid, _, _ = _seed_quiz_submission(
            conn,
            uid,
            qid,
            mask,
            d_ago,
            sec,
            partial_tf_correct=2,
            error_categories=["UNIT_CALC_ERROR", "MISREAD_PROMPT"],
            master_wrong_questions=mastered,
        )
        if d_ago == 2:
            last_sub_id = sid

    _seed_ai_recommendation(
        conn,
        uid,
        topic_id=5,
        submission_id=last_sub_id,
        competency_level="GOOD",
        ai_source="GROQ_LLM",
        items=[
            "Tiếp tục lộ trình Python & HTML/CSS cấp Tiểu học – THCS",
            "Khám phá thêm phòng thí nghiệm Quang học & Phản ứng hóa học cơ bản",
        ],
        feedback=(
            "Minh Anh thích nghi rất tốt với chương trình KHTN và Toán đầu cấp THCS (7.6–8.2/10), "
            "duy trì đều chuỗi học 5 ngày cùng thành tích luyện nói Tiếng Anh Cambridge tích cực."
        ),
        days_ago=2,
        is_completed=0,
        rating=5,
    )

    # 8 thẻ SM-2: 6 đã thuộc (75% retention), 2 thẻ đến hạn ôn
    _seed_review_cards(
        conn,
        uid,
        [
            (1, "Ba trạng thái cơ bản của chất trong tự nhiên?", "Rắn, Lỏng, Khí.", 2.6, 10, 3, 6),
            (1, "Đơn vị đo khối lượng chuẩn trong hệ SI?", "Kilôgam (kg).", 2.6, 10, 3, 7),
            (1, "Đơn vị đo chiều dài chuẩn trong hệ SI?", "Mét (m).", 2.6, 9, 2, 5),
            (1, "Tế bào là gì đối với mọi cơ thể sống?", "Đơn vị cấu trúc và chức năng cơ bản của sự sống.", 2.5, 7, 2, 4),
            (4, "Số nguyên tố nhỏ nhất và chẵn duy nhất là số nào?", "Số 2.", 2.6, 12, 3, 8),
            (2, "Lệnh in văn bản ra màn hình trong Python?", "`print(\"...\")`", 2.6, 8, 2, 5),
            (1, "Ánh sáng truyền đi theo đường gì trong môi trường trong suốt đồng tính?", "Đường thẳng.", 2.3, 0, 0, -2),
            (4, "Chu vi hình tròn bán kính $R$ tính thế nào?", "$C = 2\\pi R$", 2.3, 0, 0, -1),
        ],
    )

    # ~480 XP (Cấp 3 • Kỹ thuật viên Trẻ) + 2 Daily Sprints
    _seed_xp_and_sprints(
        conn,
        uid,
        "hs_lop6",
        [
            ("LESSON_COMPLETE", 210, "Hoàn thành 7 bài KHTN & Toán Lớp 6–THCS", 26),
            ("SIM_LAB", 125, "Thực hành 5 phiên Phòng Lab cơ bản", 12),
            ("DAILY_SPRINT", 100, "Hoàn thành 2 lượt Thử thách 5 phút", 4),
            ("SM2_REVIEW", 35, "Ôn đều thẻ kiến thức nền THCS", 1),
        ],
        [
            (4, 4, 5, 220),
            (14, 3, 5, 240),
        ],
    )

    # Hoàn thành các bài Lập trình cấp PRIMARY / MIDDLE (Python & HTML/CSS)
    _seed_coding_progress(
        conn,
        uid,
        [
            "py-01-print-va-bien",
            "py-02-re-nhanh-va-vong-lap",
            "html-01-cau-truc-trang-dau-tien",
            "html-02-mau-sac-va-box-model",
        ],
    )

    # Tiếng Anh Lớp 6 + Cambridge kèm lịch sử luyện nói ~80%
    _seed_english_data(
        conn,
        uid,
        ("K12", 6, "BASIC", "CAMBRIDGE", "en-GB"),
        [
            "en-k12-grade-05-weekend-plans",
            "en-k12-grade-06-present-simple",
            "en-comm-01-basic-daily-life",
            "en-cert-cambridge-ket-pet",
        ],
        [],
        [
            (
                "My sister usually goes to the science club on Saturday mornings.",
                "My sister usually go to science club on Saturday morning",
                "en-k12-grade-06-present-simple",
                1,
            ),
            (
                "I like reading books and learning simple Python programs at school.",
                "I like reading book and learning simple Python at school",
                "en-cert-cambridge-ket-pet",
                6,
            ),
        ],
    )

    _seed_study_documents(
        conn,
        uid,
        [
            {
                "filename": "So_Tay_KHTN_Lop_6_Khoi_Dau.txt",
                "file_type": "TXT",
                "word_count": 320,
                "subject_tag": "KHTN Lớp 6",
                "raw_excerpt": "Ghi chép ngắn gọn về phép đo chiều dài, khối lượng, thời gian và cấu tạo tế bào thực vật.",
                "summary_bullets": [
                    "Khi đo cần ước lượng giá trị để chọn dụng cụ có giới hạn đo và độ chia nhỏ nhất phù hợp.",
                    "Tế bào thực vật có thêm thành tế bào và lục lạp giúp quang hợp.",
                ],
                "key_concepts": ["Giới hạn đo", "Độ chia nhỏ nhất", "Tế bào thực vật", "Lục lạp"],
                "flashcards": [
                    {"front": "Bào quan nào giúp cây xanh quang hợp?", "back": "Lục lạp chứa chất diệp lục."},
                ],
                "quiz_questions": [
                    {
                        "question": "Dụng cụ dùng để đo khối lượng của một vật trong phòng thí nghiệm là:",
                        "options": ["Thước kẻ", "Cân điện tử", "Nhiệt kế", "Đồng hồ bấm giây"],
                        "answer": "Cân điện tử",
                    }
                ],
                "sm2_imported": 0,
                "days_ago": 7,
            }
        ],
    )

    _seed_classroom_and_tt22(
        conn,
        class_id,
        teacher_id,
        uid,
        [
            (1, "COMPLETED", "Con đã thử góc 30°, 45°, 60° trên mô phỏng và thấy góc 45° xa nhất!", 9),
        ],
        [
            (1, "TX", 7.8, "Thực hành đo đạc KHTN đầu cấp", "Cẩn thận, tích cực tham gia phát biểu.", 22),
            (1, "GK", 7.5, "Kiểm tra Giữa kỳ I — KHTN 6", "Nắm chắc kiến thức cơ bản (mức Khá).", 13),
            (1, "CK", 7.8, "Kiểm tra Cuối kỳ I — STEM THCS", "Xếp loại Khá chuẩn Thông tư 22.", 3),
        ],
    )


def seed_demo_personas(conn: sqlite3.Connection) -> dict[str, int]:
    """
    Nạp idempotent 6 tài khoản học sinh đa học lực V7.3 cùng dữ liệu đồng bộ toàn hệ thống.
    Trả về dict {username: user_id}.
    """
    # Chờ đầy đủ bảng học liệu lõi, lớp học, lập trình, tiếng Anh và tài liệu AI V7.0
    required_tables = (
        "users",
        "lessons",
        "simulations",
        "quizzes",
        "questions",
        "classrooms",
        "classroom_members",
        "classroom_manual_grades",
        "coding_lessons",
        "english_lessons",
        "study_documents",
        "english_speaking_attempts",
    )
    existing_tables = {
        r["name"]
        for r in conn.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    }
    if not all(t in existing_tables for t in required_tables):
        return {}

    lesson_count = int(conn.execute("SELECT COUNT(*) FROM lessons WHERE status = 'PUBLISHED'").fetchone()[0])
    cls_row = conn.execute("SELECT class_id, teacher_id FROM classrooms WHERE join_code = 'NCT-10A1'").fetchone()
    if lesson_count < 16 or not cls_row:
        return {}

    class_id = int(cls_row["class_id"])
    teacher_id = int(cls_row["teacher_id"])
    pwd_hash = _get_demo_password_hash(conn)
    sim_map = _sim_params_catalog()

    seeder_by_username = {
        "hs_xuatsac": _seed_persona_xuatsac,
        "hs_kha": _seed_persona_kha,
        "hs_trungbinh": _seed_persona_trungbinh,
        "hs_yeu": _seed_persona_yeu,
        "hs_chuyencode": _seed_persona_chuyencode,
        "hs_lop6": _seed_persona_lop6,
    }

    user_ids: dict[str, int] = {}
    for persona in DEMO_PERSONAS_META:
        uname = persona["username"]
        row = conn.execute("SELECT user_id FROM users WHERE username = ?", (uname,)).fetchone()
        if row:
            uid = int(row["user_id"])
        else:
            cur = conn.execute(
                """
                INSERT INTO users (
                    username, email, password_hash, full_name, role,
                    grade_level, preferred_textbook, status, created_at
                )
                VALUES (?, ?, ?, ?, 'STUDENT', ?, ?, 'ACTIVE', ?)
                """,
                (
                    uname,
                    persona["email"],
                    pwd_hash,
                    persona["full_name"],
                    persona["grade_level"],
                    persona["preferred_textbook"],
                    _ts_days_ago(60, hour=8),
                ),
            )
            uid = int(cur.lastrowid)

        user_ids[uname] = uid

        # Kiểm tra mốc neo idempotent — nếu đã nạp trọn bộ V7.3 cho tài khoản này thì bỏ qua
        already_seeded = conn.execute(
            "SELECT 1 FROM xp_events WHERE user_id = ? AND reference_key = ?",
            (uid, f"v73_demo:{uname}:anchor"),
        ).fetchone()
        if already_seeded:
            continue

        seeder_by_username[uname](conn, uid, class_id, teacher_id, sim_map)

    conn.commit()
    return user_ids
