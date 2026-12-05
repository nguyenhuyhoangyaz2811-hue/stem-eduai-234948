"""
Service Phân hệ Học Tiếng Anh Toàn diện (English Studio V6.1).

Hỗ trợ 3 phân hệ lớn:
- K12 (Phổ thông Lớp 1–12 chuẩn GDPT 2018)
- COMMUNICATION (4 cấp điều chỉnh: ZERO -> BASIC -> CONVERSATIONAL -> CONFIDENT)
- CERTIFICATE (IELTS, TOEIC, VSTEP, CAMBRIDGE)

Bảo mật & toàn vẹn:
- 100% SQL Parameterized Query (`?`), chống IDOR tuyệt đối (user_id chỉ lấy từ JWT).
- Ẩn hoàn toàn expected_answers & why_correct trước khi nộp bài tập.
- Chuẩn hóa biến thể viết tắt Tiếng Anh (don't <-> do not, I'm <-> I am, can't <-> cannot...).
- Cộng XP idempotent (+15 XP/bài tập, +25 XP/bài học).
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Optional

from fastapi import HTTPException

from app.ai_engine.speaking_evaluator import evaluate_speaking
from app.ai_engine.writing_evaluator import evaluate_english_writing, list_writing_prompts
from app.core.sanitizer import sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.english import (
    EnglishExerciseCheckRequest,
    EnglishPreferencesUpdate,
    PlacementSubmitRequest,
    SpeakingEvaluateRequest,
    WritingEvaluateRequest,
)
from app.services.gamification_service import GamificationService

VALID_CATEGORIES = frozenset({"K12", "COMMUNICATION", "CERTIFICATE"})
VALID_COMM_LEVELS = frozenset({"ZERO", "BASIC", "CONVERSATIONAL", "CONFIDENT"})
VALID_CERTS = frozenset({"IELTS", "TOEIC", "VSTEP", "CAMBRIDGE"})

# Các cặp viết tắt tương đương phổ biến trong Tiếng Anh cho chấm FILL_BLANK công bằng
_CONTRACTIONS = {
    "don't": "do not",
    "doesn't": "does not",
    "didn't": "did not",
    "isn't": "is not",
    "aren't": "are not",
    "wasn't": "was not",
    "weren't": "were not",
    "haven't": "have not",
    "hasn't": "has not",
    "can't": "cannot",
    "won't": "will not",
    "shouldn't": "should not",
    "mustn't": "must not",
    "i'm": "i am",
    "i'd": "i would",
    "it's": "it is",
    "let's": "let us",
}

# Bộ 5 câu kiểm tra xếp trình độ nhanh (tăng dần từ Pre-A1 -> B1+)
PLACEMENT_QUESTIONS = [
    {
        "qid": "p1",
        "cefr": "Pre-A1",
        "prompt": "Câu 1 (Pre-A1): Chọn câu giới thiệu bản thân đúng ngữ pháp:",
        "options": ["I student.", "I am a student.", "My am student.", "I is student."],
        "correct": "I am a student.",
        "explain": "Sau `I` dùng động từ `am` + mạo từ `a` trước danh từ nghề nghiệp số ít (`a student`).",
    },
    {
        "qid": "p2",
        "cefr": "A1",
        "prompt": "Câu 2 (A1): Chọn câu Hiện tại đơn đúng (tránh lỗi dùng thừa 'am'):",
        "options": [
            "She go to school by bus.",
            "She is go to school by bus.",
            "She goes to school by bus.",
            "She going to school by bus.",
        ],
        "correct": "She goes to school by bus.",
        "explain": "Chủ ngữ ngôi 3 số ít `She` ở Hiện tại đơn thêm `-es` vào `go` → `goes`.",
    },
    {
        "qid": "p3",
        "cefr": "A2",
        "prompt": "Câu 3 (A2): Hoàn thành câu Quá khứ đơn: `Did you ___ the robotics lab yesterday?`",
        "options": ["visited", "visit", "visiting", "visits"],
        "correct": "visit",
        "explain": "Khi câu hỏi quá khứ đã mượn trợ động từ `Did`, động từ chính trả về nguyên mẫu `visit`.",
    },
    {
        "qid": "p4",
        "cefr": "B1",
        "prompt": "Câu 4 (B1): Chọn từ nối đúng cho lời đề nghị lịch sự: `Would you mind ___ me the report?`",
        "options": ["send", "to send", "sending", "sent"],
        "correct": "sending",
        "explain": "Cấu trúc chuẩn `Would you mind + V-ing` → `sending`.",
    },
    {
        "qid": "p5",
        "cefr": "B1+",
        "prompt": "Câu 5 (B1+ / Chứng chỉ): Chọn đáp án đúng: `___ the heavy rain, the science fair attracted over 500 students.`",
        "options": ["Although", "Despite", "Because", "However"],
        "correct": "Despite",
        "explain": "`the heavy rain` là cụm danh từ nên phải dùng `Despite` (còn `Although` đi với mệnh đề `S + V`).",
    },
]


def _safe_json(raw: Optional[str], default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def _normalize_english_answer(raw: str, strip_terminal_punct: bool = True) -> str:
    """Chuẩn hóa câu trả lời Tiếng Anh: bỏ khoảng trắng thừa, chuẩn nháy cong và mở rộng viết tắt."""
    text = (raw or "").replace("’", "'").replace("‘", "'").strip().lower()
    text = re.sub(r"\s+", " ", text)
    if strip_terminal_punct:
        text = text.rstrip(".!?").strip()
    # Chuẩn hóa từng token viết tắt để "don't" và "do not" khớp nhau hoàn toàn
    tokens = text.split(" ")
    expanded = []
    for tok in tokens:
        expanded.append(_CONTRACTIONS.get(tok, tok))
    return re.sub(r"\s+", " ", " ".join(expanded)).strip()


def _ensure_user_prefs(current_user: dict) -> dict:
    """Lấy hoặc khởi tạo cấu hình trình độ Tiếng Anh riêng cho current_user (mặc định khớp grade_level 6–12)."""
    uid = current_user["user_id"]
    row = BaseRepository.fetch_one(
        "SELECT * FROM english_user_prefs WHERE user_id = ?",
        (uid,),
    )
    if row:
        return row

    user_grade = current_user.get("grade_level")
    default_grade = int(user_grade) if user_grade and 1 <= int(user_grade) <= 12 else 8
    BaseRepository.execute(
        """
        INSERT OR IGNORE INTO english_user_prefs (
            user_id, selected_category, k12_grade, comm_level, target_cert, accent
        )
        VALUES (?, 'K12', ?, 'ZERO', 'IELTS', 'en-US')
        """,
        (uid, default_grade),
    )
    return BaseRepository.fetch_one(
        "SELECT * FROM english_user_prefs WHERE user_id = ?",
        (uid,),
    )


def _load_progress(user_id: int, lesson_id: int) -> tuple[bool, list[int]]:
    row = BaseRepository.fetch_one(
        "SELECT is_completed, solved_exercises_json FROM english_progress WHERE user_id = ? AND lesson_id = ?",
        (user_id, lesson_id),
    )
    if not row:
        return False, []
    raw_list = _safe_json(row.get("solved_exercises_json"), [])
    solved = sorted({int(x) for x in raw_list if str(x).isdigit()})
    return bool(row.get("is_completed")), solved


class EnglishService:
    @staticmethod
    def get_overview(current_user: dict) -> dict:
        uid = current_user["user_id"]
        prefs = _ensure_user_prefs(current_user)
        rows = BaseRepository.fetch_all(
            """
            SELECT t.track_id, t.slug, t.name, t.category, t.tagline, t.accent_color, t.sort_order,
                   COUNT(DISTINCT l.lesson_id) AS total_lessons,
                   COUNT(DISTINCT CASE WHEN ep.is_completed = 1 THEN l.lesson_id END) AS completed_lessons,
                   COUNT(DISTINCT e.exercise_id) AS total_exercises
            FROM english_tracks t
            LEFT JOIN english_lessons l ON l.track_id = t.track_id
            LEFT JOIN english_exercises e ON e.lesson_id = l.lesson_id
            LEFT JOIN english_progress ep ON ep.lesson_id = l.lesson_id AND ep.user_id = ?
            GROUP BY t.track_id
            ORDER BY t.sort_order ASC
            """,
            (uid,),
        )
        tracks = []
        total_lessons_all = 0
        completed_lessons_all = 0
        for r in rows:
            tot = int(r["total_lessons"] or 0)
            done = int(r["completed_lessons"] or 0)
            total_lessons_all += tot
            completed_lessons_all += done
            tracks.append(
                {
                    "track_id": r["track_id"],
                    "slug": r["slug"],
                    "name": r["name"],
                    "category": r["category"],
                    "tagline": r["tagline"],
                    "accent_color": r["accent_color"],
                    "sort_order": r["sort_order"],
                    "total_lessons": tot,
                    "completed_lessons": done,
                    "total_exercises": int(r["total_exercises"] or 0),
                    "progress_pct": int(round((done / tot) * 100)) if tot > 0 else 0,
                }
            )

        return {
            "prefs": {
                "user_id": prefs["user_id"],
                "selected_category": prefs["selected_category"],
                "k12_grade": int(prefs["k12_grade"]),
                "comm_level": prefs["comm_level"],
                "target_cert": prefs["target_cert"],
                "accent": prefs["accent"],
            },
            "tracks": tracks,
            "summary": {
                "total_lessons": total_lessons_all,
                "completed_lessons": completed_lessons_all,
                "progress_pct": int(round((completed_lessons_all / total_lessons_all) * 100))
                if total_lessons_all > 0
                else 0,
            },
        }

    @staticmethod
    def update_preferences(
        current_user: dict,
        payload: EnglishPreferencesUpdate,
        ip_address: str = "127.0.0.1",
    ) -> dict:
        uid = current_user["user_id"]
        _ensure_user_prefs(current_user)

        sets: list[str] = []
        params: list[Any] = []
        changed: list[str] = []
        for col in ("selected_category", "k12_grade", "comm_level", "target_cert", "accent"):
            val = getattr(payload, col)
            if val is not None:
                sets.append(f"{col} = ?")
                params.append(val)
                changed.append(f"{col}={val}")

        sets.append("updated_at = CURRENT_TIMESTAMP")
        params.append(uid)
        BaseRepository.execute(
            f"UPDATE english_user_prefs SET {', '.join(sets)} WHERE user_id = ?",
            tuple(params),
        )
        BaseRepository.log_audit(
            uid,
            "UPDATE_ENGLISH_PREFS",
            "english_user_prefs",
            uid,
            f"{current_user['username']} cập nhật trình độ Tiếng Anh: {', '.join(changed)}",
            ip_address,
        )
        fresh = BaseRepository.fetch_one(
            "SELECT user_id, selected_category, k12_grade, comm_level, target_cert, accent FROM english_user_prefs WHERE user_id = ?",
            (uid,),
        )
        return fresh

    @staticmethod
    def list_lessons(
        current_user: dict,
        category: Optional[str] = None,
        grade_number: Optional[int] = None,
        level_code: Optional[str] = None,
        cert_code: Optional[str] = None,
        q: Optional[str] = None,
    ) -> list[dict]:
        uid = current_user["user_id"]
        clauses = ["1 = 1"]
        params: list[Any] = [uid]

        clean_cat = (category or "").strip().upper()
        if clean_cat:
            if clean_cat not in VALID_CATEGORIES:
                raise HTTPException(status_code=422, detail="category phải thuộc: K12, COMMUNICATION, CERTIFICATE.")
            clauses.append("t.category = ?")
            params.append(clean_cat)

        if grade_number is not None:
            if grade_number < 1 or grade_number > 12:
                raise HTTPException(status_code=422, detail="grade_number phải nằm trong khoảng 1 đến 12.")
            clauses.append("l.grade_number = ?")
            params.append(grade_number)

        clean_level = (level_code or "").strip().upper()
        if clean_level:
            clauses.append("l.level_code = ?")
            params.append(clean_level)

        clean_cert = (cert_code or "").strip().upper()
        if clean_cert:
            if clean_cert not in VALID_CERTS:
                raise HTTPException(status_code=422, detail="cert_code phải thuộc: IELTS, TOEIC, VSTEP, CAMBRIDGE.")
            clauses.append("l.cert_code = ?")
            params.append(clean_cert)

        clean_q = (q or "").strip()
        if clean_q:
            like = f"%{clean_q.lower()}%"
            clauses.append("(PY_LOWER(l.title) LIKE ? OR PY_LOWER(l.summary) LIKE ? OR PY_LOWER(l.cefr_level) LIKE ?)")
            params.extend([like, like, like])

        rows = BaseRepository.fetch_all(
            f"""
            SELECT l.lesson_id, l.slug, l.level_code, l.grade_number, l.cert_code, l.cefr_level,
                   l.order_index, l.title, l.duration_min, l.summary, l.vocab_json,
                   t.slug AS track_slug, t.name AS track_name, t.category, t.accent_color AS track_color,
                   COALESCE(ep.is_completed, 0) AS is_completed,
                   COALESCE(ep.solved_exercises_json, '[]') AS solved_exercises_json,
                   (SELECT COUNT(*) FROM english_exercises e WHERE e.lesson_id = l.lesson_id) AS exercise_count
            FROM english_lessons l
            JOIN english_tracks t ON t.track_id = l.track_id
            LEFT JOIN english_progress ep ON ep.lesson_id = l.lesson_id AND ep.user_id = ?
            WHERE {' AND '.join(clauses)}
            ORDER BY t.sort_order ASC, l.order_index ASC
            """,
            tuple(params),
        )

        lessons = []
        for r in rows:
            solved_raw = _safe_json(r["solved_exercises_json"], [])
            solved_count = len({int(x) for x in solved_raw if str(x).isdigit()})
            vocab_list = _safe_json(r["vocab_json"], [])
            lessons.append(
                {
                    "lesson_id": r["lesson_id"],
                    "slug": r["slug"],
                    "track_slug": r["track_slug"],
                    "track_name": r["track_name"],
                    "category": r["category"],
                    "track_color": r["track_color"],
                    "level_code": r["level_code"],
                    "grade_number": r["grade_number"],
                    "cert_code": r["cert_code"],
                    "cefr_level": r["cefr_level"],
                    "order_index": r["order_index"],
                    "title": r["title"],
                    "duration_min": r["duration_min"],
                    "summary": r["summary"],
                    "vocab_count": len(vocab_list),
                    "exercise_count": int(r["exercise_count"] or 0),
                    "solved_count": solved_count,
                    "is_completed": bool(r["is_completed"]),
                }
            )
        return lessons

    @staticmethod
    def get_lesson_detail(slug: str, current_user: dict) -> dict:
        uid = current_user["user_id"]
        prefs = _ensure_user_prefs(current_user)
        row = BaseRepository.fetch_one(
            """
            SELECT l.*, t.slug AS track_slug, t.name AS track_name,
                   t.category, t.accent_color AS track_color
            FROM english_lessons l
            JOIN english_tracks t ON t.track_id = l.track_id
            WHERE l.slug = ?
            """,
            (slug.strip(),),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học Tiếng Anh này.")

        is_completed, solved_ids = _load_progress(uid, row["lesson_id"])
        solved_set = set(solved_ids)

        ex_rows = BaseRepository.fetch_all(
            """
            SELECT exercise_id, order_index, exercise_type, prompt_text, audio_text,
                   options_json, hint_text
            FROM english_exercises
            WHERE lesson_id = ?
            ORDER BY order_index ASC
            """,
            (row["lesson_id"],),
        )

        # Tuyệt đối KHÔNG lộ expected_answers, why_correct hay grammar_tip trước khi chấm!
        exercises = []
        for ex in ex_rows:
            item = {
                "exercise_id": ex["exercise_id"],
                "order_index": ex["order_index"],
                "exercise_type": ex["exercise_type"],
                "prompt_text": ex["prompt_text"],
                "options": _safe_json(ex.get("options_json"), []),
                "hint_text": ex.get("hint_text") or "",
                "is_solved": ex["exercise_id"] in solved_set,
            }
            # Với bài nghe LISTEN_PICK, truyền tts_payload chỉ để Web Speech API đọc audio (UI ẩn transcript)
            if ex["exercise_type"] == "LISTEN_PICK":
                item["tts_payload"] = ex.get("audio_text") or ""
            exercises.append(item)

        siblings = BaseRepository.fetch_all(
            "SELECT slug, title, order_index, cefr_level FROM english_lessons WHERE track_id = ? ORDER BY order_index ASC",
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

        return {
            "lesson_id": row["lesson_id"],
            "slug": row["slug"],
            "track_slug": row["track_slug"],
            "track_name": row["track_name"],
            "category": row["category"],
            "track_color": row["track_color"],
            "level_code": row["level_code"],
            "grade_number": row["grade_number"],
            "cert_code": row["cert_code"],
            "cefr_level": row["cefr_level"],
            "order_index": row["order_index"],
            "title": row["title"],
            "duration_min": row["duration_min"],
            "summary": row["summary"],
            "vocab": _safe_json(row.get("vocab_json"), []),
            "grammar_md": row["grammar_md"],
            "formula": _safe_json(row.get("formula_json"), []),
            "dialogue": _safe_json(row.get("dialogue_json"), []),
            "common_mistakes": _safe_json(row.get("common_mistakes_json"), []),
            "is_completed": is_completed,
            "solved_exercise_ids": solved_ids,
            "accent": prefs["accent"],
            "exercises": exercises,
            "prev_lesson": prev_lesson,
            "next_lesson": next_lesson,
        }

    @staticmethod
    def check_exercise(
        exercise_id: int,
        payload: EnglishExerciseCheckRequest,
        current_user: dict,
    ) -> dict:
        uid = current_user["user_id"]
        ex = BaseRepository.fetch_one(
            """
            SELECT e.*, l.slug AS lesson_slug, l.title AS lesson_title
            FROM english_exercises e
            JOIN english_lessons l ON l.lesson_id = e.lesson_id
            WHERE e.exercise_id = ?
            """,
            (exercise_id,),
        )
        if not ex:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài tập Tiếng Anh.")

        if isinstance(payload.answer, list):
            raw_joined = " ".join(str(w).strip() for w in payload.answer if str(w).strip())
        else:
            raw_joined = str(payload.answer or "")

        clean_answer = sanitize_text(raw_joined) or ""
        expected_list = _safe_json(ex.get("expected_answers_json"), [])
        user_norm = _normalize_english_answer(clean_answer)
        expected_norms = [_normalize_english_answer(str(ans)) for ans in expected_list]

        is_correct = bool(user_norm) and (user_norm in expected_norms)
        correct_display = str(expected_list[0]) if expected_list else ""

        if is_correct:
            feedback = "Chính xác! Bạn đã vận dụng đúng ngữ pháp và nghĩa câu."
        elif not user_norm:
            feedback = "Bạn chưa nhập hoặc chọn đáp án. Hãy thử làm hoặc mở gợi ý trước."
        else:
            feedback = "Chưa chính xác. Xem đáp án chuẩn và giải thích chi tiết bên dưới để nhớ lâu hơn."

        xp_earned = 0
        is_completed, solved_ids = _load_progress(uid, ex["lesson_id"])
        if is_correct:
            if exercise_id not in solved_ids:
                solved_ids = sorted(set(solved_ids + [exercise_id]))
            BaseRepository.execute(
                """
                INSERT INTO english_progress (user_id, lesson_id, is_completed, solved_exercises_json, updated_at)
                VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(user_id, lesson_id)
                DO UPDATE SET solved_exercises_json = excluded.solved_exercises_json,
                              updated_at = CURRENT_TIMESTAMP
                """,
                (uid, ex["lesson_id"], 1 if is_completed else 0, json.dumps(solved_ids)),
            )
            xp_earned = GamificationService.award_xp(
                user_id=uid,
                event_type="ENGLISH_EXERCISE",
                xp_amount=15,
                description=f"Làm đúng bài tập Tiếng Anh ({ex['lesson_title']})",
                reference_key=f"english_ex_{exercise_id}",
            )

        res = {
            "exercise_id": exercise_id,
            "is_correct": is_correct,
            "feedback": feedback,
            "correct_answer": correct_display,
            "why_correct": ex["why_correct"],
            "grammar_tip": ex["grammar_tip"],
            "xp_earned": xp_earned,
            "solved_exercise_ids": solved_ids,
        }
        # Sau khi nộp bài nghe, hiển thị transcript để người học đối chiếu nghe lại
        if ex["exercise_type"] == "LISTEN_PICK" and ex.get("audio_text"):
            res["audio_transcript"] = ex["audio_text"]
        return res

    @staticmethod
    def complete_lesson(slug: str, current_user: dict) -> dict:
        uid = current_user["user_id"]
        row = BaseRepository.fetch_one(
            "SELECT lesson_id, slug, title FROM english_lessons WHERE slug = ?",
            (slug.strip(),),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học Tiếng Anh.")

        _, solved_ids = _load_progress(uid, row["lesson_id"])
        BaseRepository.execute(
            """
            INSERT INTO english_progress (user_id, lesson_id, is_completed, solved_exercises_json, updated_at)
            VALUES (?, ?, 1, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(user_id, lesson_id)
            DO UPDATE SET is_completed = 1, updated_at = CURRENT_TIMESTAMP
            """,
            (uid, row["lesson_id"], json.dumps(solved_ids)),
        )
        xp_earned = GamificationService.award_xp(
            user_id=uid,
            event_type="ENGLISH_LESSON",
            xp_amount=25,
            description=f"Hoàn thành bài học Tiếng Anh: {row['title']}",
            reference_key=f"english_lesson_{row['lesson_id']}",
        )
        return {
            "lesson_id": row["lesson_id"],
            "slug": row["slug"],
            "is_completed": True,
            "xp_earned": xp_earned,
        }

    @staticmethod
    def get_placement_quiz() -> list[dict]:
        """Trả 5 câu kiểm tra trình độ nhanh (ẩn đáp án đúng)."""
        return [
            {
                "qid": q["qid"],
                "cefr": q["cefr"],
                "prompt": q["prompt"],
                "options": q["options"],
            }
            for q in PLACEMENT_QUESTIONS
        ]

    @staticmethod
    def submit_placement(
        payload: PlacementSubmitRequest,
        current_user: dict,
        ip_address: str = "127.0.0.1",
    ) -> dict:
        correct_count = 0
        details = []
        for q in PLACEMENT_QUESTIONS:
            user_choice = sanitize_text(str(payload.answers.get(q["qid"], ""))) or ""
            ok = _normalize_english_answer(user_choice) == _normalize_english_answer(q["correct"])
            if ok:
                correct_count += 1
            details.append(
                {
                    "qid": q["qid"],
                    "cefr": q["cefr"],
                    "is_correct": ok,
                    "correct_answer": q["correct"],
                    "explain": q["explain"],
                }
            )

        if correct_count <= 1:
            cefr = "Pre-A1"
            comm_level = "ZERO"
            rec_cat = "COMMUNICATION"
            summary = "Bạn nên bắt đầu từ Cấp 0 (Mất gốc hoàn toàn): nắm chắc phiên âm IPA và ghép câu S–V–O trước."
        elif correct_count == 2:
            cefr = "A1"
            comm_level = "BASIC"
            rec_cat = "COMMUNICATION"
            summary = "Bạn đã có nền cơ bản! Khuyên bắt đầu ở Cấp 1 (Giao tiếp Sơ cấp A1) để phản xạ tình huống hằng ngày."
        elif correct_count in (3, 4):
            cefr = "A2"
            comm_level = "CONVERSATIONAL"
            rec_cat = "COMMUNICATION"
            summary = "Nền tảng khá vững! Khuyên học Cấp 2 (Giao tiếp Ổn áp A2) hoặc kết hợp ôn Cambridge/TOEIC."
        else:
            cefr = "B1+"
            comm_level = "CONFIDENT"
            rec_cat = "CERTIFICATE"
            summary = "Xuất sắc (5/5)! Bạn đủ nền để học Cấp 3 (Tự tin & Học thuật) và chinh phục IELTS / TOEIC / VSTEP B1–B2."

        applied_prefs = None
        if payload.apply_preferences:
            applied_prefs = EnglishService.update_preferences(
                current_user=current_user,
                payload=EnglishPreferencesUpdate(
                    selected_category=rec_cat,
                    comm_level=comm_level,
                ),
                ip_address=ip_address,
            )

        return {
            "score": correct_count,
            "total": len(PLACEMENT_QUESTIONS),
            "cefr_level": cefr,
            "recommended_comm_level": comm_level,
            "recommended_category": rec_cat,
            "summary_vi": summary,
            "details": details,
            "applied_prefs": applied_prefs,
        }

    @staticmethod
    def evaluate_speaking_attempt(payload: SpeakingEvaluateRequest, current_user: dict) -> dict:
        """Chấm phát âm từng từ, lưu lịch sử vào english_speaking_attempts và cộng +15 XP lần đầu đạt >=75%."""
        uid = current_user["user_id"]
        clean_target = (sanitize_text(payload.target_sentence) or "").strip()
        clean_spoken = (sanitize_text(payload.spoken_text) or "").strip()
        if len(clean_target) < 2:
            raise HTTPException(status_code=422, detail="Câu mẫu luyện nói không hợp lệ.")

        valid_lesson_id = None
        if payload.lesson_id is not None:
            found = BaseRepository.fetch_one(
                "SELECT lesson_id FROM english_lessons WHERE lesson_id = ?",
                (payload.lesson_id,),
            )
            if found:
                valid_lesson_id = found["lesson_id"]

        evaluation = evaluate_speaking(clean_target, clean_spoken)
        res = BaseRepository.execute(
            """
            INSERT INTO english_speaking_attempts (
                user_id, lesson_id, target_sentence, spoken_text,
                accuracy_pct, completeness_pct, word_analysis_json, accent
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                valid_lesson_id,
                clean_target,
                clean_spoken,
                evaluation["accuracy_pct"],
                evaluation["completeness_pct"],
                json.dumps(evaluation["word_analysis"], ensure_ascii=False),
                payload.accent,
            ),
        )

        xp_earned = 0
        if evaluation["accuracy_pct"] >= 75.0:
            sent_hash = hashlib.sha1(clean_target.lower().encode("utf-8")).hexdigest()[:12]
            xp_earned = GamificationService.award_xp(
                user_id=uid,
                event_type="ENGLISH_SPEAKING",
                xp_amount=15,
                description=f"Luyện nói Tiếng Anh đạt {evaluation['accuracy_pct']}%",
                reference_key=f"eng_speak_{sent_hash}",
            )

        return {
            "attempt_id": int(res["lastrowid"] or 0),
            "lesson_id": valid_lesson_id,
            "target_sentence": clean_target,
            "spoken_text": clean_spoken,
            "accent": payload.accent,
            "xp_earned": xp_earned,
            **evaluation,
        }

    @staticmethod
    def list_speaking_history(current_user: dict, limit: int = 15) -> list[dict]:
        rows = BaseRepository.fetch_all(
            """
            SELECT a.attempt_id, a.lesson_id, a.target_sentence, a.spoken_text,
                   a.accuracy_pct, a.completeness_pct, a.word_analysis_json, a.accent, a.created_at,
                   l.title AS lesson_title, l.slug AS lesson_slug
            FROM english_speaking_attempts a
            LEFT JOIN english_lessons l ON l.lesson_id = a.lesson_id
            WHERE a.user_id = ?
            ORDER BY a.attempt_id DESC
            LIMIT ?
            """,
            (current_user["user_id"], max(1, min(limit, 50))),
        )
        return [
            {
                "attempt_id": r["attempt_id"],
                "lesson_id": r["lesson_id"],
                "lesson_title": r.get("lesson_title"),
                "lesson_slug": r.get("lesson_slug"),
                "target_sentence": r["target_sentence"],
                "spoken_text": r["spoken_text"],
                "accuracy_pct": float(r["accuracy_pct"]),
                "completeness_pct": float(r["completeness_pct"]),
                "word_analysis": _safe_json(r.get("word_analysis_json"), []),
                "accent": r["accent"],
                "created_at": r["created_at"],
            }
            for r in rows
        ]

    # =========================================================================
    # LUYỆN VIẾT TIẾNG ANH AI 4 TIÊU CHÍ (ENGLISH WRITING COACH V8.0-B)
    # =========================================================================
    @staticmethod
    def list_writing_prompts() -> list[dict]:
        return list_writing_prompts()

    @staticmethod
    def evaluate_writing_submission(payload: WritingEvaluateRequest, current_user: dict) -> dict:
        uid = int(current_user["user_id"])
        clean_title = (sanitize_text(payload.prompt_title) or "English Writing Practice").strip()[:200]
        clean_essay = (sanitize_text(payload.essay_text) or "").strip()

        result = evaluate_english_writing(
            exam_type=payload.exam_type,
            prompt_title=clean_title,
            essay_text=clean_essay,
            prompt_id=payload.prompt_id,
        )

        feedback_payload = {
            "band_label": result["band_label"],
            "scale_max": result["scale_max"],
            "strengths_vi": result["strengths_vi"],
            "improvements_vi": result["improvements_vi"],
            "inline_corrections": result["inline_corrections"],
            "upgraded_sample": result["upgraded_sample"],
        }

        res = BaseRepository.execute(
            """
            INSERT INTO english_writing_submissions (
                user_id, exam_type, prompt_title, essay_text, word_count,
                overall_score, criteria_json, feedback_json, ai_source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                payload.exam_type,
                clean_title,
                clean_essay,
                result["word_count"],
                result["overall_score"],
                json.dumps(result["criteria_scores"], ensure_ascii=False),
                json.dumps(feedback_payload, ensure_ascii=False),
                result["ai_source"],
            ),
        )
        submission_id = int(res["lastrowid"] or 0)

        # Cộng +20 XP khi bài viết >= 60 từ (tối đa 3 lần nhận XP/ngày chống spam XP)
        xp_earned = 0
        if result["word_count"] >= 60:
            today_cnt_row = BaseRepository.fetch_one(
                """
                SELECT COUNT(*) AS c FROM xp_events
                WHERE user_id = ? AND event_type = 'ENGLISH_WRITING'
                  AND DATE(created_at) = DATE('now')
                """,
                (uid,),
            ) or {}
            if int(today_cnt_row.get("c") or 0) < 3:
                xp_earned = GamificationService.award_xp(
                    user_id=uid,
                    event_type="ENGLISH_WRITING",
                    xp_amount=20,
                    description=f"Luyện viết Tiếng Anh ({payload.exam_type}) đạt {result['overall_score']}",
                    reference_key=f"eng_write_{submission_id}",
                )

        return {
            "submission_id": submission_id,
            "exam_type": payload.exam_type,
            "prompt_title": clean_title,
            "essay_text": clean_essay,
            "xp_earned": xp_earned,
            **result,
        }

    @staticmethod
    def list_writing_history(current_user: dict, limit: int = 15) -> list[dict]:
        rows = BaseRepository.fetch_all(
            """
            SELECT submission_id, exam_type, prompt_title, essay_text, word_count,
                   overall_score, criteria_json, feedback_json, ai_source, created_at
            FROM english_writing_submissions
            WHERE user_id = ?
            ORDER BY submission_id DESC
            LIMIT ?
            """,
            (current_user["user_id"], max(1, min(limit, 50))),
        )
        items = []
        for r in rows:
            fb = _safe_json(r.get("feedback_json"), {})
            items.append(
                {
                    "submission_id": r["submission_id"],
                    "exam_type": r["exam_type"],
                    "prompt_title": r["prompt_title"],
                    "essay_text": r["essay_text"],
                    "word_count": int(r["word_count"] or 0),
                    "overall_score": float(r["overall_score"]),
                    "scale_max": float(fb.get("scale_max") or (9.0 if r["exam_type"] == "IELTS_TASK2" else 10.0)),
                    "band_label": fb.get("band_label") or str(r["overall_score"]),
                    "criteria_scores": _safe_json(r.get("criteria_json"), {}),
                    "strengths_vi": fb.get("strengths_vi") or [],
                    "improvements_vi": fb.get("improvements_vi") or [],
                    "inline_corrections": fb.get("inline_corrections") or [],
                    "upgraded_sample": fb.get("upgraded_sample") or "",
                    "ai_source": r["ai_source"],
                    "created_at": r["created_at"],
                }
            )
        return items
