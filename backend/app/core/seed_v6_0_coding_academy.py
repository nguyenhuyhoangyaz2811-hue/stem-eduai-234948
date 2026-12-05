"""
Seed idempotent kho Coding Academy V6.0:
- 5 nhánh học (Python, C, C++, Java, HTML & CSS)
- 20 bài học phủ đều 4 cấp độ (PRIMARY, MIDDLE, HIGH, UNIVERSITY)
- 41 bài tập thực hành có giải thích sâu why_solution & why_result.
"""

from __future__ import annotations

import json
import sqlite3

from app.core.seed_v6_0_coding_tracks_a import TRACKS_A_LESSONS
from app.core.seed_v6_0_coding_tracks_b import TRACKS_B_LESSONS

CODING_TRACKS_SEED = [
    (
        "python",
        "Python",
        "LANGUAGE",
        "Dễ tiếp cận từ con số 0: tư duy tuần tự, rẽ nhánh, dữ liệu và OOP.",
        "#0284C7",
        1,
    ),
    (
        "c",
        "Ngôn ngữ C",
        "LANGUAGE",
        "Hiểu sâu cách máy tính hoạt động, bộ nhớ RAM, mảng và con trỏ.",
        "#0F766E",
        2,
    ),
    (
        "cpp",
        "Ngôn ngữ C++",
        "LANGUAGE",
        "Thuật toán thi học sinh giỏi, thư viện STL vector/sort và OOP.",
        "#1D4ED8",
        3,
    ),
    (
        "java",
        "Java",
        "LANGUAGE",
        "Hướng đối tượng chuẩn mực, Class/Interface, Collections & kiến trúc ứng dụng.",
        "#EA580C",
        4,
    ),
    (
        "html_css",
        "HTML & CSS",
        "WEB_UI",
        "Thiết kế giao diện web từ cấu trúc thẻ DOM đến Box Model, Flexbox, Grid & Responsive.",
        "#BE123C",
        5,
    ),
]


def seed_v6_0_coding_academy(conn: sqlite3.Connection) -> None:
    """Nạp idempotent 5 nhánh lập trình, 20 bài học và toàn bộ bài tập thực hành."""
    for slug, name, category, tagline, accent_color, sort_order in CODING_TRACKS_SEED:
        conn.execute(
            """
            INSERT OR IGNORE INTO coding_tracks (slug, name, category, tagline, accent_color, sort_order)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (slug, name, category, tagline, accent_color, sort_order),
        )

    track_id_map = {
        row["slug"]: row["track_id"]
        for row in conn.execute("SELECT track_id, slug FROM coding_tracks").fetchall()
    }

    all_lessons = TRACKS_A_LESSONS + TRACKS_B_LESSONS
    for item in all_lessons:
        track_id = track_id_map.get(item["track_slug"])
        if not track_id:
            continue
        conn.execute(
            """
            INSERT OR IGNORE INTO coding_lessons (
                track_id, slug, level_code, order_index, title, duration_min, summary,
                diagram_type, theory_md, example_code, trace_steps_json,
                why_written, why_output, common_pitfall, starter_html, starter_css
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                track_id,
                item["slug"],
                item["level_code"],
                item["order_index"],
                item["title"],
                item["duration_min"],
                item["summary"],
                item["diagram_type"],
                item["theory_md"],
                item["example_code"],
                json.dumps(item["trace_steps"], ensure_ascii=False),
                item["why_written"],
                item["why_output"],
                item["common_pitfall"],
                item.get("starter_html", ""),
                item.get("starter_css", ""),
            ),
        )

        lesson_row = conn.execute(
            "SELECT lesson_id FROM coding_lessons WHERE slug = ?",
            (item["slug"],),
        ).fetchone()
        if not lesson_row:
            continue
        lesson_id = lesson_row["lesson_id"]

        for ex in item["exercises"]:
            existing = conn.execute(
                "SELECT 1 FROM coding_exercises WHERE lesson_id = ? AND order_index = ?",
                (lesson_id, ex["order_index"]),
            ).fetchone()
            if existing:
                continue
            conn.execute(
                """
                INSERT INTO coding_exercises (
                    lesson_id, order_index, exercise_type, prompt_md, starter_code,
                    expected_answers_json, validation_rules_json, hint_text,
                    solution_code, why_solution, why_result
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    lesson_id,
                    ex["order_index"],
                    ex["exercise_type"],
                    ex["prompt_md"],
                    ex["starter_code"],
                    json.dumps(ex.get("expected_answers", []), ensure_ascii=False),
                    json.dumps(ex.get("validation_rules", {}), ensure_ascii=False),
                    ex["hint_text"],
                    ex["solution_code"],
                    ex["why_solution"],
                    ex["why_result"],
                ),
            )
