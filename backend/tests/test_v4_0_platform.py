"""
Bộ kiểm thử tự động toàn diện STEM-EduAI V4.0 (test_v4_0_platform.py — 26 Test Case):
- Migration v4.0.0_disciplines_gamification_companion idempotent + PRAGMA foreign_key_check sạch.
- 4 trụ cột stem_subjects bảo toàn + 8 môn học chuyên sâu (disciplines) + ≥16 bài 5E + ≥8 đề + ≥45 câu hỏi.
- 16 phòng mô phỏng 60 FPS + kiểm tra biên BVA hai lớp cho 4 mô phỏng mới (MENDEL_GENETICS, KEPLER_ORBIT, PH_TITRATION, ROBOT_ARM_IK).
- Cây Lộ trình Kỹ năng (/api/student/learning-path) + thưởng +30 XP khi hoàn thành bài 5E.
- Đấu trường Thử thách 5 phút (/api/arena/daily-sprint, submit +50 XP, chống nộp trùng 409).
- Hệ thống XP, 6 cấp bậc, 10 huy hiệu khoa học, Bảng Xếp hạng (toàn trường / khối lớp).
- Trợ lý AI Hỏi–Đáp ngữ cảnh (/api/companion/ask & /history), KaTeX fallback, sanitize XSS & chống IDOR 403.
- Sao lưu JSON mở rộng bảo toàn 11 bảng gốc + bổ sung 4 bảng V4.0 vào extended_data.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402

EXPECTED_8_DISCIPLINES = {
    "PHYSICS",
    "CHEMISTRY",
    "BIOLOGY",
    "ASTRONOMY",
    "COMPUTER_SCIENCE",
    "ELECTRICAL_ENG",
    "MECHANICS_ROBOTICS",
    "APPLIED_MATH",
}

NEW_4_SIM_TYPES = {
    "MENDEL_GENETICS",
    "KEPLER_ORBIT",
    "PH_TITRATION",
    "ROBOT_ARM_IK",
}


@pytest.fixture(scope="module")
def v4_env() -> Tuple[TestClient, Dict[str, str], Dict[str, dict]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v4_")
    temp_db = Path(tmp_dir.name) / "test_stem_eduai_v4.db"

    core_database.DB_FILE = temp_db
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()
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

        sims = client.get("/api/simulations").json()
        sim_by_type = {s["sim_type"]: s for s in sims}
        yield client, tokens, sim_by_type

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_v4_01_deep_health_version_4_and_five_migrations(v4_env):
    client, _, _ = v4_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"].startswith(("4.", "5.", "6.", "7."))
    assert body["db_integrity"] == "ok"
    assert body["migrations_applied"] >= 5
    assert "v4.0.0_disciplines_gamification_companion" in body["migration_versions"]


def test_v4_02_four_stem_subjects_preserved_and_eight_disciplines_seeded(v4_env):
    client, _, _ = v4_env
    subs = client.get("/api/subjects").json()
    assert len(subs) == 4
    assert {s["code"] for s in subs} == {"SCI", "TECH", "ENG", "MATH"}

    discs = client.get("/api/disciplines").json()
    assert len(discs) == 8
    assert {d["code"] for d in discs} == EXPECTED_8_DISCIPLINES
    for d in discs:
        assert d["lesson_count"] >= 1
        assert d["sim_count"] >= 1


def test_v4_03_topics_and_lessons_linked_to_eight_disciplines(v4_env):
    client, _, _ = v4_env
    topics = client.get("/api/subjects/topics/all").json()
    assert len(topics) >= 10
    assert all(t.get("discipline_code") in EXPECTED_8_DISCIPLINES for t in topics)


def test_v4_04_filter_lessons_by_discipline_code(v4_env):
    client, _, _ = v4_env
    for code in ("BIOLOGY", "ASTRONOMY", "MECHANICS_ROBOTICS", "CHEMISTRY"):
        res = client.get("/api/lessons", params={"discipline_code": code})
        assert res.status_code == 200
        rows = res.json()
        assert len(rows) >= 1
        assert all(r["discipline_code"] == code for r in rows)


def test_v4_05_sixteen_simulations_seeded_and_legacy_1_to_12_preserved(v4_env):
    client, _, sim_by_type = v4_env
    sims = client.get("/api/simulations").json()
    assert len(sims) >= 16
    assert NEW_4_SIM_TYPES.issubset(set(sim_by_type.keys()))
    by_id = {s["sim_id"]: s for s in sims}
    assert by_id[1]["sim_type"] == "PROJECTILE_MOTION"
    assert by_id[2]["sim_type"] == "CHEM_REACTION"
    assert by_id[3]["sim_type"] == "LOGIC_CIRCUIT"
    assert by_id[4]["sim_type"] == "GRAPH_FUNCTION"


def test_v4_06_filter_simulations_by_discipline_code(v4_env):
    client, _, _ = v4_env
    res = client.get("/api/simulations", params={"discipline_code": "BIOLOGY"})
    assert res.status_code == 200
    rows = res.json()
    assert len(rows) >= 1
    assert "MENDEL_GENETICS" in {r["sim_type"] for r in rows}


def test_v4_07_at_least_16_lessons_8_quizzes_45_questions(v4_env):
    _ = v4_env
    l_cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM lessons WHERE status = 'PUBLISHED'")["c"]
    q_cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM quizzes WHERE is_active = 1")["c"]
    qs_cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM questions")["c"]
    assert l_cnt >= 16
    assert q_cnt >= 8
    assert qs_cnt >= 45


def test_v4_08_mendel_genetics_valid_and_bva_fail(v4_env):
    client, tokens, sim_by_type = v4_env
    sid = sim_by_type["MENDEL_GENETICS"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"parent1_geno": "Aa", "parent2_geno": "Aa", "sample_size": 200},
            "result_metrics": {"theo_dom_pct": 75.0, "obs_dom_pct": 74.5, "chi_square": 0.02},
            "duration_sec": 30,
        },
    )
    assert ok.status_code == 201

    bad_geno = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"parent1_geno": "AB", "parent2_geno": "Aa", "sample_size": 100},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_geno.status_code == 400

    bad_size = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"parent1_geno": "Aa", "parent2_geno": "aa", "sample_size": 999},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_size.status_code == 400


def test_v4_09_kepler_orbit_valid_circle_and_bva_fail(v4_env):
    client, tokens, sim_by_type = v4_env
    sid = sim_by_type["KEPLER_ORBIT"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"semi_major_au": 4.0, "eccentricity": 0.0, "time_scale": 1.5},
            "result_metrics": {"period_yr": 8.0, "radius_au": 4.0},
            "duration_sec": 25,
        },
    )
    assert ok.status_code == 201

    bad_e = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"semi_major_au": 1.5, "eccentricity": 0.95, "time_scale": 1.0},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_e.status_code == 400


def test_v4_10_ph_titration_valid_and_bva_fail(v4_env):
    client, tokens, sim_by_type = v4_env
    sid = sim_by_type["PH_TITRATION"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"naoh_ml": 25.0, "acid_molarity": 0.1, "indicator": "PHENOLPHTHALEIN"},
            "result_metrics": {"ph_value": 7.0, "v_eq_ml": 25.0},
            "duration_sec": 35,
        },
    )
    assert ok.status_code == 201

    bad_ind = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"naoh_ml": 10.0, "acid_molarity": 0.1, "indicator": "FAKE_DYE"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_ind.status_code == 400

    bad_ml = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"naoh_ml": 85.0, "acid_molarity": 0.1, "indicator": "LITMUS"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_ml.status_code == 400


def test_v4_11_robot_arm_ik_valid_and_bva_fail(v4_env):
    client, tokens, sim_by_type = v4_env
    sid = sim_by_type["ROBOT_ARM_IK"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"l1_cm": 90, "l2_cm": 70, "theta1_deg": 30, "theta2_deg": -45},
            "result_metrics": {"end_x_cm": 145.6, "end_y_cm": 26.9, "reachable": True},
            "duration_sec": 40,
        },
    )
    assert ok.status_code == 201

    bad_angle = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"l1_cm": 90, "l2_cm": 70, "theta1_deg": 200, "theta2_deg": 0},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_angle.status_code == 400


def test_v4_12_learning_path_all_and_filtered_by_discipline(v4_env):
    client, tokens, _ = v4_env
    all_res = client.get("/api/student/learning-path", headers=_hdr(tokens["student_a"]))
    assert all_res.status_code == 200
    body = all_res.json()
    assert len(body["disciplines"]) == 8
    assert body["total_count"] >= 16
    assert any(n["status"] == "RECOMMENDED" for n in body["nodes"])

    bio_res = client.get(
        "/api/student/learning-path",
        params={"discipline_code": "BIOLOGY"},
        headers=_hdr(tokens["student_a"]),
    )
    assert bio_res.status_code == 200
    assert bio_res.json()["total_count"] >= 1
    assert all(n["discipline_code"] == "BIOLOGY" for n in bio_res.json()["nodes"])


def test_v4_13_learning_path_marks_completed_and_awards_30_xp(v4_env):
    client, tokens, _ = v4_env
    before_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_a"])).json()["total_xp"]
    r = client.post("/api/lessons/13/progress", headers=_hdr(tokens["student_a"]), json={"is_completed": True})
    assert r.status_code == 200
    after_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_a"])).json()["total_xp"]
    assert after_xp == before_xp + 30

    # Đánh dấu lại lần 2 phải idempotent, không cộng trùng XP
    client.post("/api/lessons/13/progress", headers=_hdr(tokens["student_a"]), json={"is_completed": True})
    again_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_a"])).json()["total_xp"]
    assert again_xp == after_xp


def test_v4_14_daily_sprint_returns_5_questions_hiding_answers(v4_env):
    client, tokens, _ = v4_env
    res = client.get("/api/arena/daily-sprint", headers=_hdr(tokens["student_a"]))
    assert res.status_code == 200
    body = res.json()
    assert body["already_completed_today"] is False
    assert len(body["questions"]) == 5
    for q in body["questions"]:
        assert "correct_option" not in q
        assert "expected_answer" not in q
        assert "explanation" not in q


def test_v4_15_daily_sprint_submit_grades_awards_50_xp_and_blocks_duplicate(v4_env):
    client, tokens, _ = v4_env
    sprint = client.get("/api/arena/daily-sprint", headers=_hdr(tokens["student_a"])).json()
    answers = {str(q["question_id"]): "A" for q in sprint["questions"]}

    before_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_a"])).json()["total_xp"]
    sub = client.post(
        "/api/arena/daily-sprint/submit",
        headers=_hdr(tokens["student_a"]),
        json={"answers": answers, "time_spent_sec": 95},
    )
    assert sub.status_code == 200
    res_body = sub.json()
    assert res_body["xp_earned"] == 50
    assert res_body["total_xp"] == before_xp + 50
    assert len(res_body["breakdown"]) == 5

    # Chống nộp trùng trong cùng một ngày -> HTTP 409
    dup = client.post(
        "/api/arena/daily-sprint/submit",
        headers=_hdr(tokens["student_a"]),
        json={"answers": answers, "time_spent_sec": 30},
    )
    assert dup.status_code == 409


def test_v4_16_gamification_profile_levels_10_badges_and_leaderboard(v4_env):
    client, tokens, _ = v4_env
    res = client.get("/api/student/gamification", headers=_hdr(tokens["student_a"]))
    assert res.status_code == 200
    body = res.json()
    assert body["total_xp"] > 0
    assert body["level"]["level_num"] >= 1
    assert len(body["badges"]) == 10
    unlocked_codes = {b["code"] for b in body["badges"] if b["unlocked"]}
    # Đã làm Mendel, Kepler, Robotics & Daily Sprint ở các test trước
    assert "LIFE_COSMOS_EXPLORER" in unlocked_codes
    assert "ROBOTICS_MAKER" in unlocked_codes
    assert "SPRINT_CHALLENGER" in unlocked_codes
    assert len(body["leaderboard"]) >= 3


def test_v4_17_gamification_leaderboard_grade_filter(v4_env):
    client, tokens, _ = v4_env
    res = client.get("/api/student/gamification", params={"grade_level": 10}, headers=_hdr(tokens["student_a"]))
    assert res.status_code == 200
    board = res.json()["leaderboard"]
    assert all(row["grade_level"] == 10 for row in board)


def test_v4_18_sim_practice_awards_25_xp_idempotently(v4_env):
    client, tokens, sim_by_type = v4_env
    sid = sim_by_type["OPTICS_LENS"]["sim_id"]
    before_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_b"])).json()["total_xp"]
    r1 = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_b"]),
        json={
            "sim_id": sid,
            "params": {"focal_cm": 12, "object_dist_cm": 24, "object_height_cm": 5},
            "result_metrics": {"d_prime_cm": 24},
            "duration_sec": 15,
        },
    )
    assert r1.status_code == 201
    after_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_b"])).json()["total_xp"]
    assert after_xp == before_xp + 25


def test_v4_19_sm2_review_awards_10_xp(v4_env):
    client, tokens, _ = v4_env
    cards = client.get("/api/student/review-cards", headers=_hdr(tokens["student_b"])).json()["cards"]
    assert len(cards) >= 1
    card_id = cards[0]["card_id"]
    before_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_b"])).json()["total_xp"]
    g = client.post(
        f"/api/student/review-cards/{card_id}/grade",
        headers=_hdr(tokens["student_b"]),
        json={"quality": "GOOD"},
    )
    assert g.status_code == 200
    after_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_b"])).json()["total_xp"]
    assert after_xp == before_xp + 10


def test_v4_20_companion_ask_lesson_context_fallback_with_katex(v4_env):
    client, tokens, _ = v4_env
    res = client.post(
        "/api/companion/ask",
        headers=_hdr(tokens["student_a"]),
        json={
            "context_type": "LESSON",
            "context_id": 1,
            "message": "Giải thích công thức bài này bằng ví dụ đời sống",
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "KNOWLEDGE_FALLBACK"
    assert "$" in body["reply_md"]
    assert len(body["reply_md"]) > 60


def test_v4_21_companion_ask_simulation_context_fallback(v4_env):
    client, tokens, sim_by_type = v4_env
    sid = sim_by_type["PH_TITRATION"]["sim_id"]
    res = client.post(
        "/api/companion/ask",
        headers=_hdr(tokens["student_a"]),
        json={
            "context_type": "SIMULATION",
            "context_id": sid,
            "message": "Sai lầm hay gặp ở chủ đề này là gì?",
        },
    )
    assert res.status_code == 200
    assert "Chuẩn độ" in res.json()["context_title"]


def test_v4_22_companion_sanitizes_xss_in_message_and_stores_history(v4_env):
    client, tokens, _ = v4_env
    ask = client.post(
        "/api/companion/ask",
        headers=_hdr(tokens["student_a"]),
        json={
            "context_type": "LESSON",
            "context_id": 13,
            "message": "<script>alert('xss')</script>Cho em 1 câu hỏi vận dụng nhanh về Mendel",
        },
    )
    assert ask.status_code == 200

    hist = client.get(
        "/api/companion/history",
        params={"context_type": "LESSON", "context_id": 13},
        headers=_hdr(tokens["student_a"]),
    )
    assert hist.status_code == 200
    msgs = hist.json()
    assert len(msgs) >= 2
    user_msg = next(m for m in msgs if m["role"] == "user")
    assert "<script" not in user_msg["content"].lower()
    assert "Mendel" in user_msg["content"]


def test_v4_23_companion_history_blocks_idor_with_403_and_audit(v4_env):
    client, tokens, _ = v4_env
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    forbid = client.get(
        "/api/companion/history",
        params={"context_type": "LESSON", "context_id": 1, "user_id": 1},
        headers=_hdr(tokens["student_b"]),
    )
    assert forbid.status_code == 403
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    assert after == before + 1


def test_v4_24_teacher_can_create_topic_with_explicit_discipline_id(v4_env):
    client, tokens, _ = v4_env
    discs = {d["code"]: d for d in client.get("/api/disciplines").json()}
    bio = discs["BIOLOGY"]
    res = client.post(
        f"/api/subjects/{bio['subject_id']}/topics",
        headers=_hdr(tokens["teacher"]),
        json={
            "title": "Sinh thái học quần thể Đồng bằng sông Cửu Long",
            "grade_level": 12,
            "difficulty": "MEDIUM",
            "learning_goal": "Phân tích biến động mật độ quần thể tự nhiên.",
            "display_order": 9,
            "discipline_id": bio["discipline_id"],
        },
    )
    assert res.status_code == 201
    assert res.json()["discipline_id"] == bio["discipline_id"]


def test_v4_25_admin_backup_preserves_11_core_tables_and_includes_v4_tables(v4_env):
    client, tokens, _ = v4_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    for tbl in ("disciplines", "xp_events", "daily_sprints", "ai_chat_messages"):
        assert tbl in body["extended_data"]


def test_v4_26_migration_v4_idempotent_and_foreign_key_check_zero_errors(v4_env):
    _ = v4_env
    core_database.init_sqlite_db()
    conn = core_database.get_db_connection()
    try:
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
        assert conn.execute("SELECT COUNT(*) FROM disciplines").fetchone()[0] == 8
        assert conn.execute("SELECT COUNT(*) FROM simulations").fetchone()[0] >= 16
    finally:
        conn.close()
