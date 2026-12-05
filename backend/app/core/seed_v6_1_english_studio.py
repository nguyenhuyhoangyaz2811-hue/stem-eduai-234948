"""
Seed idempotent kho English Studio V6.1:
- 3 phân hệ lớn: K12 (Lớp 1–12 VN), COMMUNICATION (4 cấp Mất gốc → Tự tin), CERTIFICATE (IELTS, TOEIC, VSTEP, Cambridge)
- 20 bài học (12 K12 + 4 Giao tiếp + 4 Chứng chỉ) và 60 bài tập đa dạng (MCQ, FILL_BLANK, SENTENCE_ORDER, LISTEN_PICK).
"""

from __future__ import annotations

import json
import sqlite3

from app.core.seed_v6_1_english_comm_cert import COMM_AND_CERT_LESSONS
from app.core.seed_v6_1_english_k12_a import K12_LESSONS_PART_A
from app.core.seed_v6_1_english_k12_b import K12_LESSONS_PART_B

ENGLISH_TRACKS_SEED = [
    (
        "k12",
        "Phổ thông Lớp 1–12",
        "K12",
        "Bám sát chương trình GDPT 2018 (Tiểu học → THCS → THPT) và chuẩn CEFR Pre-A1 đến B1+.",
        "#1D4ED8",
        1,
    ),
    (
        "communication",
        "Mất gốc → Giao tiếp",
        "COMMUNICATION",
        "Điều chỉnh linh hoạt 4 nấc trình độ: từ bảng phiên âm IPA, ghép câu S–V–O đến phản xạ tự tin.",
        "#059669",
        2,
    ),
    (
        "certificate",
        "Chứng chỉ & Bằng cấp",
        "CERTIFICATE",
        "Chiến thuật thực chiến cho 4 chứng chỉ phổ biến nhất tại Việt Nam: IELTS, TOEIC, VSTEP và Cambridge.",
        "#EA580C",
        3,
    ),
]


def seed_v6_1_english_studio(conn: sqlite3.Connection) -> None:
    """Nạp idempotent 3 phân hệ, 20 bài học Tiếng Anh và 60 bài tập thực hành."""
    for slug, name, category, tagline, accent_color, sort_order in ENGLISH_TRACKS_SEED:
        conn.execute(
            """
            INSERT OR IGNORE INTO english_tracks (slug, name, category, tagline, accent_color, sort_order)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (slug, name, category, tagline, accent_color, sort_order),
        )

    track_id_map = {
        row["slug"]: row["track_id"]
        for row in conn.execute("SELECT track_id, slug FROM english_tracks").fetchall()
    }

    all_lessons = K12_LESSONS_PART_A + K12_LESSONS_PART_B + COMM_AND_CERT_LESSONS
    for item in all_lessons:
        track_id = track_id_map.get(item["track_slug"])
        if not track_id:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO english_lessons (
                track_id, slug, level_code, grade_number, cert_code, cefr_level,
                order_index, title, duration_min, summary,
                vocab_json, grammar_md, formula_json, dialogue_json, common_mistakes_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                track_id,
                item["slug"],
                item["level_code"],
                item.get("grade_number"),
                item.get("cert_code"),
                item["cefr_level"],
                item["order_index"],
                item["title"],
                item["duration_min"],
                item["summary"],
                json.dumps(item.get("vocab", []), ensure_ascii=False),
                item["grammar_md"],
                json.dumps(item.get("formula", []), ensure_ascii=False),
                json.dumps(item.get("dialogue", []), ensure_ascii=False),
                json.dumps(item.get("common_mistakes", []), ensure_ascii=False),
            ),
        )

        lesson_row = conn.execute(
            "SELECT lesson_id FROM english_lessons WHERE slug = ?",
            (item["slug"],),
        ).fetchone()
        if not lesson_row:
            continue
        lesson_id = lesson_row["lesson_id"]

        for ex in item["exercises"]:
            existing = conn.execute(
                "SELECT 1 FROM english_exercises WHERE lesson_id = ? AND order_index = ?",
                (lesson_id, ex["order_index"]),
            ).fetchone()
            if existing:
                continue
            conn.execute(
                """
                INSERT INTO english_exercises (
                    lesson_id, order_index, exercise_type, prompt_text, audio_text,
                    options_json, expected_answers_json, hint_text, why_correct, grammar_tip
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lesson_id,
                    ex["order_index"],
                    ex["exercise_type"],
                    ex["prompt_text"],
                    ex.get("audio_text", ""),
                    json.dumps(ex.get("options", []), ensure_ascii=False),
                    json.dumps(ex.get("expected_answers", []), ensure_ascii=False),
                    ex.get("hint_text", ""),
                    ex["why_correct"],
                    ex["grammar_tip"],
                ),
            )
