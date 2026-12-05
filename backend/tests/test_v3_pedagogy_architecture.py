"""
Bộ kiểm thử tự động toàn diện STEM-EduAI V3.0 (test_v3_pedagogy_architecture.py — 26 Test Case):
- Kiến trúc & Độ tin cậy: /api/health/deep, SQLite WAL, X-Request-ID, X-Process-Time-Ms, 5 Security Headers,
  schema_migrations idempotent + indexes, Login Sliding Window Rate Limiter.
- Thuật toán SM-2 (Spaced Repetition) thuần Python + API review_cards + Seed 12 thẻ GDPT 2018 + chống IDOR.
- Gia sư Socratic 3 tầng (không lộ đáp án tầng 1-2, fallback có cấu trúc, ẩn hoàn toàn trong /take).
- Lộ trình 5E (Engage + Concept Check + fallback bài học mới) & Ghi chú Cornell bảo toàn LaTeX khử XSS.
- Siêu nhận thức phân tích lỗi sai (error_reflections + chống IDOR + hồ sơ Bloom 2 chiều).
- Trình sinh đề phân hóa theo Ma trận Bloom (/generate-adaptive) & Dashboard Sư phạm lớp (/pedagogy-insights).
- Phiếu báo cáo thí nghiệm Lab Report (hypothesis/conclusion + BVA + XSS) & Sao lưu JSON mở rộng.
"""

from __future__ import annotations

import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine.spaced_repetition import (  # noqa: E402
    MAX_EASE_FACTOR,
    MIN_EASE_FACTOR,
    calculate_sm2,
)
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.grading import grade_answer, parse_numeric  # noqa: E402
from app.core.middleware import login_rate_limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def v3_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v3_")
    temp_db = Path(tmp_dir.name) / "test_stem_eduai_v3.db"

    core_database.DB_FILE = temp_db
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()
    # Chạy lại lần 2 để khẳng định migration có phiên bản hoàn toàn idempotent
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [
            ("student_a", "hs_nhu"),
            ("student_b", "hs_khang"),
            ("teacher", "gv_phuc"),
            ("admin", "admin_hoang"),
        ]:
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[key] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# =========================================================================
# NHÓM 1: KIẾN TRÚC HỆ THỐNG, MIGRATIONS, WAL, OBSERVABILITY & RATE LIMIT
# =========================================================================
def test_v3_01_deep_health_check_and_wal_mode(v3_env):
    client, _ = v3_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"].startswith(("3.", "4.", "5.", "6.", "7."))
    assert body["db_integrity"] == "ok"
    assert body["journal_mode"].lower() == "wal"
    assert body["migrations_applied"] >= 3
    assert body["tables_count"] >= 16
    assert body["sklearn_ready"] is True
    assert body["ai_groq_configured"] is False
    assert "GROQ_API_KEY" not in str(body)


def test_v3_02_observability_and_five_security_headers(v3_env):
    client, _ = v3_env
    res = client.get("/api/health", headers={"X-Request-ID": "req_trace_v3_01"})
    assert res.status_code == 200
    assert res.headers.get("X-Request-ID") == "req_trace_v3_01"
    assert float(res.headers.get("X-Process-Time-Ms", "-1")) >= 0.0
    assert res.headers.get("X-Content-Type-Options") == "nosniff"
    assert res.headers.get("X-Frame-Options") == "DENY"
    assert res.headers.get("X-XSS-Protection") == "1; mode=block"
    assert res.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
    assert "camera=()" in res.headers.get("Permissions-Policy", "")


def test_v3_03_schema_migrations_idempotency_and_indexes(v3_env):
    _ = v3_env
    before = BaseRepository.fetch_all("SELECT version FROM schema_migrations ORDER BY version ASC")
    core_database.init_sqlite_db()
    after = BaseRepository.fetch_all("SELECT version FROM schema_migrations ORDER BY version ASC")
    assert before == after
    assert len(after) >= 3

    indexes = {
        r["name"]
        for r in BaseRepository.fetch_all(
            "SELECT name FROM sqlite_master WHERE type = 'index' AND name LIKE 'idx_%'"
        )
    }
    expected_indexes = {
        "idx_quiz_submissions_user_quiz",
        "idx_sim_interactions_user_sim",
        "idx_ai_recommendations_user_topic",
        "idx_review_cards_user_due",
        "idx_error_reflections_user",
    }
    assert expected_indexes.issubset(indexes)


def test_v3_04_login_rate_limiter_sliding_window(v3_env):
    client, _ = v3_env
    orig_max = login_rate_limiter.max_requests
    orig_force = login_rate_limiter.force_enabled
    try:
        login_rate_limiter.reset()
        login_rate_limiter.max_requests = 3
        login_rate_limiter.force_enabled = True
        for _ in range(3):
            r = client.post("/api/auth/login", json={"identifier": "hs_nhu", "password": "wrongpass"})
            assert r.status_code == 401
        r_blocked = client.post("/api/auth/login", json={"identifier": "hs_nhu", "password": "wrongpass"})
        assert r_blocked.status_code == 429
        assert "Retry-After" in r_blocked.headers
        assert "X-Request-ID" in r_blocked.headers
    finally:
        login_rate_limiter.max_requests = orig_max
        login_rate_limiter.force_enabled = orig_force
        login_rate_limiter.reset()


# =========================================================================
# NHÓM 2: THUẬT TOÁN SM-2 & CHẤM ĐIỂM KÝ HIỆU KHOA HỌC (UNIT TESTS)
# =========================================================================
def test_v3_05_sm2_unit_again_resets_interval_and_reduces_ef():
    anchor = datetime(2026, 12, 4, 12, 0, 0, tzinfo=timezone.utc)
    res = calculate_sm2("AGAIN", repetitions=3, interval_days=14, ease_factor=2.5, now=anchor)
    assert res.repetitions == 0
    assert res.interval_days == 1
    assert res.ease_factor == 2.3
    assert res.next_review_at == "2026-12-05 12:00:00"


def test_v3_06_sm2_unit_hard_sets_three_days_and_scales():
    anchor = datetime(2026, 12, 4, 12, 0, 0, tzinfo=timezone.utc)
    first = calculate_sm2("HARD", repetitions=0, interval_days=0, ease_factor=2.5, now=anchor)
    assert first.interval_days == 3
    assert first.repetitions == 1
    assert first.ease_factor == 2.36

    second = calculate_sm2("HARD", repetitions=2, interval_days=10, ease_factor=2.36, now=anchor)
    assert second.interval_days == 12
    assert second.ease_factor == 2.22


def test_v3_07_sm2_unit_good_progression_and_ef_bounds():
    anchor = datetime(2026, 12, 4, 12, 0, 0, tzinfo=timezone.utc)
    r1 = calculate_sm2("GOOD", repetitions=0, interval_days=0, ease_factor=2.5, now=anchor)
    assert r1.interval_days == 6
    assert r1.ease_factor == 2.5
    assert r1.repetitions == 1

    r2 = calculate_sm2("GOOD", repetitions=r1.repetitions, interval_days=r1.interval_days, ease_factor=r1.ease_factor, now=anchor)
    assert r2.interval_days == 15
    assert r2.ease_factor == 2.6

    # Chặn cận dưới MIN_EASE_FACTOR và cận trên MAX_EASE_FACTOR
    r_low = calculate_sm2("AGAIN", repetitions=0, interval_days=1, ease_factor=1.35, now=anchor)
    assert r_low.ease_factor == MIN_EASE_FACTOR
    r_high = calculate_sm2("GOOD", repetitions=5, interval_days=20, ease_factor=2.98, now=anchor)
    assert r_high.ease_factor == MAX_EASE_FACTOR


def test_v3_08_sm2_unit_invalid_quality_raises():
    with pytest.raises(ValueError):
        calculate_sm2("INVALID_GRADE")


def test_v3_09_numeric_scientific_notation_and_comma_grading():
    assert parse_numeric("1.5e3") == 1500.0
    assert parse_numeric("-2,5e-2") == pytest.approx(-0.025)
    assert parse_numeric("not_a_number") is None

    q = {"question_type": "NUMERIC", "expected_answer": "1500", "tolerance": 1.0}
    ok_sci, err_sci = grade_answer(q, "1.5e3")
    assert ok_sci is True and err_sci is None

    ok_bad, err_bad = grade_answer(q, "hai nghin")
    assert ok_bad is False and err_bad is not None


# =========================================================================
# NHÓM 3: GIA SƯ SOCRATIC 3 TẦNG & BẢO MẬT ĐÁP ÁN /TAKE
# =========================================================================
def test_v3_10_socratic_three_levels_progression_and_no_answer_leak(v3_env):
    client, tokens = v3_env
    hdr = _hdr(tokens["student_a"])

    r1 = client.post("/api/quizzes/1/socratic-hint", headers=hdr, json={"question_id": 1, "level": 1})
    r2 = client.post("/api/quizzes/1/socratic-hint", headers=hdr, json={"question_id": 1, "level": 2})
    r3 = client.post("/api/quizzes/1/socratic-hint", headers=hdr, json={"question_id": 1, "level": 3})

    assert r1.status_code == 200 and r2.status_code == 200 and r3.status_code == 200
    b1, b2, b3 = r1.json(), r2.json(), r3.json()
    assert b1["level"] == 1 and b1["has_next_level"] is True
    assert b2["level"] == 2 and b2["has_next_level"] is True
    assert b3["level"] == 3 and b3["has_next_level"] is False
    assert b3["source"] == "PEDAGOGY_FALLBACK"
    assert len({b1["hint_text"], b2["hint_text"], b3["hint_text"]}) == 3
    assert "Đáp án B" not in b1["hint_text"]
    assert "Đáp án B" not in b2["hint_text"]


def test_v3_11_socratic_fallback_synthesis_for_question_without_custom_hints(v3_env):
    client, tokens = v3_env
    q_res = client.post(
        "/api/quizzes/1/questions",
        headers=_hdr(tokens["teacher"]),
        json={
            "question_type": "NUMERIC",
            "bloom_level": "APPLY",
            "content": "Tính vận tốc rơi sau $t = 2\\text{ s}$ với $g = 10\\text{ m/s}^2$.",
            "expected_answer": "20",
            "tolerance": 0.1,
            "unit": "m/s",
            "hint": "Dùng $v = g \\cdot t$.",
            "explanation": "Thay $g = 10$ và $t = 2$ vào $v = g t = 20$ m/s.",
        },
    )
    assert q_res.status_code == 201
    qid = q_res.json()["question_id"]

    for lvl in (1, 2, 3):
        r = client.post(
            "/api/quizzes/1/socratic-hint",
            headers=_hdr(tokens["student_a"]),
            json={"question_id": qid, "level": lvl},
        )
        assert r.status_code == 200
        assert len(r.json()["hint_text"]) >= 15


def test_v3_12_socratic_invalid_level_and_wrong_quiz_validation(v3_env):
    client, tokens = v3_env
    hdr = _hdr(tokens["student_a"])
    assert client.post("/api/quizzes/1/socratic-hint", headers=hdr, json={"question_id": 1, "level": 0}).status_code == 422
    assert client.post("/api/quizzes/1/socratic-hint", headers=hdr, json={"question_id": 1, "level": 4}).status_code == 422
    assert client.post("/api/quizzes/999/socratic-hint", headers=hdr, json={"question_id": 1, "level": 1}).status_code == 404


def test_v3_13_exam_take_hides_answers_and_raw_socratic_hints(v3_env):
    client, tokens = v3_env
    rows = client.get("/api/quizzes/1/take", headers=_hdr(tokens["student_a"])).json()
    assert len(rows) >= 1
    for row in rows:
        assert row["bloom_level"] in ("REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE")
        assert "correct_option" not in row
        assert "expected_answer" not in row
        assert "explanation" not in row
        assert "socratic_hints_json" not in row


# =========================================================================
# NHÓM 4: LỘ TRÌNH 5E & GHI CHÚ CORNELL BẢO TOÀN LATEX KHỬ XSS
# =========================================================================
def test_v3_14_lesson_5e_seed_and_fallback_for_new_lesson(v3_env):
    client, tokens = v3_env
    ws1 = client.get("/api/lessons/1/workspace", headers=_hdr(tokens["student_a"])).json()
    assert "Đồng bằng sông Cửu Long" in ws1["lesson"]["engage_prompt"]
    assert isinstance(ws1["lesson"]["concept_check"], dict)
    assert len(ws1["lesson"]["concept_check"]["options"]) >= 3

    # Bài học tạo mới chưa nhập 5E -> phải tự sinh fallback không bao giờ rỗng
    created = client.post(
        "/api/lessons",
        headers=_hdr(tokens["teacher"]),
        json={
            "topic_id": 1,
            "title": "Bài mở rộng V3 chưa nhập 5E",
            "content_md": "# Khái niệm cơ bản\nNội dung kiểm thử $F = ma$.",
            "duration_min": 15,
            "status": "PUBLISHED",
        },
    ).json()
    ws_new = client.get(
        f"/api/lessons/{created['lesson_id']}/workspace",
        headers=_hdr(tokens["student_a"]),
    ).json()
    assert len(ws_new["lesson"]["engage_prompt"]) >= 20
    assert len(ws_new["lesson"]["concept_check"]["options"]) >= 2


def test_v3_15_lesson_cornell_note_xss_sanitized_latex_preserved(v3_env):
    client, tokens = v3_env
    res = client.put(
        "/api/lessons/1/note",
        headers=_hdr(tokens["student_a"]),
        json={
            "key_formulas": "$$L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$$ với $a < b$ <script>alert(1)</script>",
            "content": "Tóm tắt: tầm xa lớn nhất tại $\\alpha = 45^\\circ$ <img src=x onerror=alert(2)>",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert "$$L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$$" in body["key_formulas"]
    assert "$a < b$" in body["key_formulas"]
    assert "<script" not in body["key_formulas"].lower()
    assert "$\\alpha = 45^\\circ$" in body["content"]
    assert "onerror" not in body["content"].lower()


# =========================================================================
# NHÓM 5: ÔN TẬP NGẮT QUÃNG SM-2 (REVIEW CARDS) & CHỐNG IDOR
# =========================================================================
def test_v3_16_review_cards_auto_seed_12_gdpt_cards(v3_env):
    client, tokens = v3_env
    res = client.get("/api/student/review-cards", headers=_hdr(tokens["student_a"]))
    assert res.status_code == 200
    body = res.json()
    assert body["total_count"] == 12
    assert body["due_count"] == 12
    codes = {c["subject_code"] for c in body["cards"]}
    assert {"SCI", "TECH", "ENG", "MATH"}.issubset(codes)
    assert any("$$" in c["back_md"] for c in body["cards"])


def test_v3_17_review_card_create_grade_sm2_and_due_filtering(v3_env):
    client, tokens = v3_env
    hdr = _hdr(tokens["student_a"])

    created = client.post(
        "/api/student/review-cards",
        headers=hdr,
        json={
            "subject_id": 1,
            "source_type": "FLASHCARD",
            "front_md": "Định luật II Newton với $m > 0$ <script>evil()</script>",
            "back_md": "$$\\vec{F} = m\\vec{a}$$ <img src=x onerror=alert(3)>",
        },
    )
    assert created.status_code == 201
    card = created.json()
    assert "$m > 0$" in card["front_md"]
    assert "<script" not in card["front_md"].lower()
    assert "$$\\vec{F} = m\\vec{a}$$" in card["back_md"]
    assert "onerror" not in card["back_md"].lower()

    graded = client.post(
        f"/api/student/review-cards/{card['card_id']}/grade",
        headers=hdr,
        json={"quality": "GOOD"},
    )
    assert graded.status_code == 200
    gbody = graded.json()
    assert gbody["interval_days"] == 6
    assert gbody["ease_factor"] == 2.5
    assert gbody["repetitions"] == 1

    due_after = client.get("/api/student/review-cards", headers=hdr, params={"due_only": True}).json()
    all_after = client.get("/api/student/review-cards", headers=hdr, params={"due_only": False}).json()
    assert all(c["card_id"] != card["card_id"] for c in due_after["cards"])
    assert any(c["card_id"] == card["card_id"] for c in all_after["cards"])


def test_v3_18_review_card_mistake_import_and_deduplication(v3_env):
    client, tokens = v3_env
    hdr = _hdr(tokens["student_a"])
    r1 = client.post(
        "/api/student/review-cards",
        headers=hdr,
        json={"source_type": "MISTAKE", "source_question_id": 1},
    )
    r2 = client.post(
        "/api/student/review-cards",
        headers=hdr,
        json={"source_type": "MISTAKE", "source_question_id": 1},
    )
    assert r1.status_code == 201 and r2.status_code == 201
    assert r1.json()["card_id"] == r2.json()["card_id"]


def test_v3_19_review_card_idor_grade_and_delete_blocked_with_audit(v3_env):
    client, tokens = v3_env
    cards_a = client.get(
        "/api/student/review-cards",
        headers=_hdr(tokens["student_a"]),
        params={"due_only": False},
    ).json()["cards"]
    target_id = cards_a[0]["card_id"]

    before_blocks = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'"
    )["c"]

    r_grade = client.post(
        f"/api/student/review-cards/{target_id}/grade",
        headers=_hdr(tokens["student_b"]),
        json={"quality": "AGAIN"},
    )
    r_del = client.delete(
        f"/api/student/review-cards/{target_id}",
        headers=_hdr(tokens["student_b"]),
    )
    after_blocks = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'"
    )["c"]

    assert r_grade.status_code == 403
    assert r_del.status_code == 403
    assert after_blocks == before_blocks + 2


# =========================================================================
# NHÓM 6: SIÊU NHẬN THỨC LỖI SAI, HỒ SƠ BLOOM, SINH ĐỀ & DASHBOARD LỚP
# =========================================================================
def test_v3_20_error_reflection_create_update_and_xss_sanitization(v3_env):
    client, tokens = v3_env
    hdr = _hdr(tokens["student_a"])

    sub = client.post(
        "/api/quizzes/submit",
        headers=hdr,
        json={"quiz_id": 1, "answers": {"1": "A", "2": "B"}, "time_spent_sec": 65},
    ).json()
    sub_id = sub["submission_id"]
    assert any("bloom_level" in item for item in sub["breakdown"])

    r1 = client.post(
        "/api/student/reflections",
        headers=hdr,
        json={
            "submission_id": sub_id,
            "question_id": 1,
            "error_category": "FORMULA_ERROR",
            "note": "Quên nhân 2 trong $\\sin(2\\alpha)$ <script>x()</script>",
        },
    )
    assert r1.status_code == 201
    b1 = r1.json()
    assert b1["error_category"] == "FORMULA_ERROR"
    assert "$\\sin(2\\alpha)$" in b1["note"]
    assert "<script" not in b1["note"].lower()

    # Gắn lại cùng câu -> cập nhật idempotent không trùng dòng
    r2 = client.post(
        "/api/student/reflections",
        headers=hdr,
        json={
            "submission_id": sub_id,
            "question_id": 1,
            "error_category": "UNIT_CALC_ERROR",
            "note": "Nhầm đơn vị độ và radian",
        },
    )
    assert r2.status_code == 201
    assert r2.json()["error_category"] == "UNIT_CALC_ERROR"


def test_v3_21_error_reflection_idor_blocked_with_audit(v3_env):
    client, tokens = v3_env
    sub_row = BaseRepository.fetch_one(
        "SELECT submission_id FROM quiz_submissions WHERE user_id = 4 ORDER BY submission_id DESC LIMIT 1"
    )
    assert sub_row is not None
    before_blocks = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'"
    )["c"]

    r = client.post(
        "/api/student/reflections",
        headers=_hdr(tokens["student_b"]),
        json={
            "submission_id": sub_row["submission_id"],
            "question_id": 1,
            "error_category": "CONCEPT_GAP",
        },
    )
    after_blocks = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'"
    )["c"]
    assert r.status_code == 403
    assert after_blocks == before_blocks + 1


def test_v3_22_student_pedagogy_profile_bloom_errors_and_today_plan(v3_env):
    client, tokens = v3_env
    res = client.get("/api/student/pedagogy-profile", headers=_hdr(tokens["student_a"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["bloom_profile"]) == 4
    assert {b["level"] for b in body["bloom_profile"]} == {"REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE"}
    assert len(body["error_breakdown"]) == 4
    assert body["top_error_category"] is not None
    assert body["top_error_category"]["category"] == "UNIT_CALC_ERROR"
    assert 1 <= len(body["today_plan"]) <= 3


def test_v3_23_adaptive_quiz_generation_bloom_matrix_and_rbac(v3_env):
    client, tokens = v3_env
    payload = {
        "lesson_id": 1,
        "title": "Đề phân hóa Bloom tự động V3",
        "time_limit_min": 20,
        "pass_score": 5.5,
        "bloom_counts": {"REMEMBER": 2, "UNDERSTAND": 2, "APPLY": 1, "ANALYZE": 1},
    }
    assert client.post("/api/quizzes/generate-adaptive", headers=_hdr(tokens["student_a"]), json=payload).status_code == 403

    r_ok = client.post("/api/quizzes/generate-adaptive", headers=_hdr(tokens["teacher"]), json=payload)
    assert r_ok.status_code == 201
    body = r_ok.json()
    assert body["question_count"] == 6
    assert sum(body["bloom_distribution"].values()) == 6


def test_v3_24_simulation_lab_report_hypothesis_conclusion_xss(v3_env):
    client, tokens = v3_env
    hdr = _hdr(tokens["student_a"])

    # Giá trị biên BVA vẫn bị chặn 400 nghiêm ngặt
    bad = client.post(
        "/api/simulations/interactions",
        headers=hdr,
        json={"sim_id": 1, "params": {"v0": 500, "angle": 45, "g": 9.8}, "result_metrics": {"range_m": 100}},
    )
    assert bad.status_code == 400

    ok = client.post(
        "/api/simulations/interactions",
        headers=hdr,
        json={
            "sim_id": 1,
            "params": {"v0": 30, "angle": 45, "g": 9.8},
            "result_metrics": {"range_m": 91.84, "max_height_m": 22.96},
            "duration_sec": 42,
            "hypothesis": "Dự đoán tầm xa đạt cực đại tại $\\alpha = 45^\\circ$ <script>bad()</script>",
            "conclusion": "Đo được $L = 91,84\\text{ m}$ đúng lý thuyết <img src=x onerror=alert(1)>",
        },
    )
    assert ok.status_code == 201
    body = ok.json()
    assert "$\\alpha = 45^\\circ$" in body["hypothesis"]
    assert "<script" not in body["hypothesis"].lower()
    assert "$L = 91,84\\text{ m}$" in body["conclusion"]
    assert "onerror" not in body["conclusion"].lower()


def test_v3_25_dashboard_pedagogy_insights_bloom_errors_early_warning(v3_env):
    client, tokens = v3_env
    assert client.get("/api/dashboard/pedagogy-insights", headers=_hdr(tokens["student_a"])).status_code == 403

    res = client.get("/api/dashboard/pedagogy-insights", headers=_hdr(tokens["teacher"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["bloom_class_stats"]) == 4
    assert len(body["common_error_categories"]) == 4
    assert any(e["count"] >= 1 for e in body["common_error_categories"])
    # student_a vừa nộp bài đạt điểm thấp nên phải xuất hiện trong danh sách cảnh báo sớm
    assert any(st["username"] == "hs_nhu" for st in body["at_risk_students"])


def test_v3_26_admin_backup_preserves_11_core_tables_and_extends_v3(v3_env):
    client, tokens = v3_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    assert {"error_reflections", "review_cards", "schema_migrations"}.issubset(
        set(body["extended_data"].keys())
    )
