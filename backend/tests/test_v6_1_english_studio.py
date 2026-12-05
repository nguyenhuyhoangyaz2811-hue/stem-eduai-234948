"""
Bộ kiểm thử tự động V6.1 — Phân hệ Học Tiếng Anh Toàn diện (English Studio).

Phủ:
- Migration v6.1.0_english_studio idempotent, PRAGMA foreign_key_check rỗng, deep health version 6.1.0.
- Đủ 3 phân hệ (K12, COMMUNICATION, CERTIFICATE), đủ 12 lớp 1..12, 4 cấp ZERO..CONFIDENT, 4 chứng chỉ IELTS/TOEIC/VSTEP/CAMBRIDGE và 60 bài tập.
- Cập nhật PUT /api/english/preferences (lớp 1..12, cấp giao tiếp, chứng chỉ, giọng US/UK), chặn biên k12_grade=0/13 (422), chống IDOR.
- Chi tiết bài học ẩn tuyệt đối expected_answers & why_correct; LISTEN_PICK cung cấp tts_payload mà không lộ đáp án.
- Chấm đúng/sai cả 4 dạng MCQ, FILL_BLANK (chấp nhận tương đương don't <-> do not), SENTENCE_ORDER (mảng từ & chuỗi), LISTEN_PICK kèm why_correct & grammar_tip.
- Kiểm tra xếp trình độ 5 câu (GET /placement & POST /placement/submit) và áp dụng lộ trình gợi ý.
- Cộng XP idempotent (+15 XP/bài tập, +25 XP/bài học), chống XSS, chặn thiếu JWT (401) và backup bảo toàn 11 bảng gốc + 5 bảng english.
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
from app.core.migrations import MIGRATIONS, run_migrations  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def v61_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v61_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v61.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()
    core_database.init_sqlite_db()  # Kiểm chứng idempotent

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [("nhu", "hs_nhu"), ("khang", "hs_khang"), ("admin", "admin_hoang")]:
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[key] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_v6_1_01_migration_and_health_deep_6_1(v61_env):
    client, _ = v61_env
    assert any(v == "v6.1.0_english_studio" for v, _, _ in MIGRATIONS)
    conn = core_database.get_db_connection()
    try:
        assert run_migrations(conn) == []
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
    finally:
        conn.close()

    h = client.get("/api/health/deep").json()
    assert h["status"] == "ok"
    assert h["version"].startswith(("6.", "7."))
    assert h["foreign_key_issues"] == 0
    assert h["migrations_applied"] >= 10
    assert "v6.1.0_english_studio" in h["migration_versions"]


def test_v6_1_02_unauthenticated_requests_return_401(v61_env):
    client, _ = v61_env
    assert client.get("/api/english/overview").status_code == 401
    assert client.put("/api/english/preferences", json={"k12_grade": 5}).status_code == 401
    assert client.get("/api/english/lessons").status_code == 401
    assert client.get("/api/english/lessons/en-k12-grade-01-greetings").status_code == 401
    assert client.post("/api/english/exercises/1/check", json={"answer": "a"}).status_code == 401
    assert client.get("/api/english/placement").status_code == 401
    assert client.post("/api/english/placement/submit", json={"answers": {}}).status_code == 401


def test_v6_1_03_overview_defaults_k12_grade_from_student_profile(v61_env):
    client, tokens = v61_env
    ov = client.get("/api/english/overview", headers=_hdr(tokens["nhu"])).json()
    assert len(ov["tracks"]) == 3
    assert [t["category"] for t in ov["tracks"]] == ["K12", "COMMUNICATION", "CERTIFICATE"]
    # hs_nhu ở khối 8 -> mặc định k12_grade == 8
    assert ov["prefs"]["k12_grade"] == 8
    assert ov["summary"]["total_lessons"] >= 20


def test_v6_1_04_all_12_grades_4_comm_levels_4_certs_and_60_exercises(v61_env):
    client, tokens = v61_env
    lessons = client.get("/api/english/lessons", headers=_hdr(tokens["nhu"])).json()
    assert len(lessons) >= 20
    assert sum(l["exercise_count"] for l in lessons) >= 60

    k12 = [l for l in lessons if l["category"] == "K12"]
    assert set(l["grade_number"] for l in k12) == set(range(1, 13))

    comm = [l for l in lessons if l["category"] == "COMMUNICATION"]
    assert {l["level_code"] for l in comm} == {"ZERO", "BASIC", "CONVERSATIONAL", "CONFIDENT"}

    certs = [l for l in lessons if l["category"] == "CERTIFICATE"]
    assert {l["cert_code"] for l in certs} == {"IELTS", "TOEIC", "VSTEP", "CAMBRIDGE"}


def test_v6_1_05_filter_lessons_by_grade_comm_cert_and_search(v61_env):
    client, tokens = v61_env
    g1 = client.get("/api/english/lessons", params={"category": "K12", "grade_number": 1}, headers=_hdr(tokens["nhu"])).json()
    assert len(g1) >= 1 and g1[0]["grade_number"] == 1 and g1[0]["cefr_level"] == "Pre-A1"

    g12 = client.get("/api/english/lessons", params={"category": "K12", "grade_number": 12}, headers=_hdr(tokens["nhu"])).json()
    assert len(g12) >= 1 and all(x["grade_number"] == 12 for x in g12)

    zero = client.get("/api/english/lessons", params={"category": "COMMUNICATION", "level_code": "ZERO"}, headers=_hdr(tokens["nhu"])).json()
    assert len(zero) >= 1 and all(x["level_code"] == "ZERO" for x in zero)

    ielts = client.get("/api/english/lessons", params={"category": "CERTIFICATE", "cert_code": "IELTS"}, headers=_hdr(tokens["nhu"])).json()
    assert len(ielts) >= 1 and all(x["cert_code"] == "IELTS" for x in ielts)

    search = client.get("/api/english/lessons", params={"q": "VSTEP"}, headers=_hdr(tokens["nhu"])).json()
    assert any(l["cert_code"] == "VSTEP" for l in search)


def test_v6_1_06_preferences_update_persists_and_blocks_invalid_bounds_422(v61_env):
    client, tokens = v61_env
    ok = client.put(
        "/api/english/preferences",
        json={
            "selected_category": "COMMUNICATION",
            "k12_grade": 1,
            "comm_level": "BASIC",
            "target_cert": "VSTEP",
            "accent": "en-GB",
        },
        headers=_hdr(tokens["nhu"]),
    )
    assert ok.status_code == 200
    body = ok.json()
    assert body["k12_grade"] == 1
    assert body["comm_level"] == "BASIC"
    assert body["target_cert"] == "VSTEP"
    assert body["accent"] == "en-GB"

    # Kiểm tra biên ngoài [1..12] và enum sai -> 422
    assert client.put("/api/english/preferences", json={"k12_grade": 0}, headers=_hdr(tokens["nhu"])).status_code == 422
    assert client.put("/api/english/preferences", json={"k12_grade": 13}, headers=_hdr(tokens["nhu"])).status_code == 422
    assert client.put("/api/english/preferences", json={"comm_level": "EXPERT"}, headers=_hdr(tokens["nhu"])).status_code == 422
    assert client.put("/api/english/preferences", json={"target_cert": "SAT"}, headers=_hdr(tokens["nhu"])).status_code == 422
    assert client.put("/api/english/preferences", json={"accent": "fr-FR"}, headers=_hdr(tokens["nhu"])).status_code == 422
    assert client.put("/api/english/preferences", json={}, headers=_hdr(tokens["nhu"])).status_code == 422


def test_v6_1_07_preferences_anti_idor_ignores_user_id_in_body(v61_env):
    client, tokens = v61_env
    khang_before = client.get("/api/english/overview", headers=_hdr(tokens["khang"])).json()["prefs"]
    res = client.put(
        "/api/english/preferences",
        json={"user_id": khang_before["user_id"], "k12_grade": 3},
        headers=_hdr(tokens["nhu"]),
    )
    assert res.status_code == 200
    assert res.json()["user_id"] != khang_before["user_id"]
    khang_after = client.get("/api/english/overview", headers=_hdr(tokens["khang"])).json()["prefs"]
    assert khang_after["k12_grade"] == khang_before["k12_grade"]


def test_v6_1_08_lesson_detail_hides_answers_and_why_correct(v61_env):
    client, tokens = v61_env
    res = client.get("/api/english/lessons/en-k12-grade-06-present-simple", headers=_hdr(tokens["nhu"]))
    assert res.status_code == 200
    detail = res.json()
    assert len(detail["vocab"]) >= 4 and detail["vocab"][0]["ipa"].startswith("/")
    assert len(detail["formula"]) >= 2
    assert len(detail["dialogue"]) >= 2
    assert len(detail["common_mistakes"]) >= 2
    assert len(detail["exercises"]) == 3

    for ex in detail["exercises"]:
        assert "expected_answers" not in ex
        assert "expected_answers_json" not in ex
        assert "why_correct" not in ex
        assert "grammar_tip" not in ex
        if ex["exercise_type"] == "LISTEN_PICK":
            assert ex.get("tts_payload")
            assert "audio_text" not in ex


def test_v6_1_09_check_fill_blank_accepts_contraction_equivalents(v61_env):
    """Kiểm tra FILL_BLANK chấp nhận cả `don't` và `do not` tương đương + XP không trùng."""
    client, tokens = v61_env
    detail = client.get("/api/english/lessons/en-k12-grade-06-present-simple", headers=_hdr(tokens["nhu"])).json()
    ex_fill = next(e for e in detail["exercises"] if e["exercise_type"] == "FILL_BLANK")
    eid = ex_fill["exercise_id"]

    # Thử dạng đầy đủ "do not" -> đạt +15 XP
    r1 = client.post(f"/api/english/exercises/{eid}/check", json={"answer": "  Do Not  "}, headers=_hdr(tokens["nhu"]))
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["is_correct"] is True
    assert b1["xp_earned"] == 15
    assert b1["why_correct"] and b1["grammar_tip"]

    # Thử dạng viết tắt "don't" lần 2 -> vẫn đúng nhưng không cộng trùng XP
    r2 = client.post(f"/api/english/exercises/{eid}/check", json={"answer": "don't"}, headers=_hdr(tokens["nhu"]))
    assert r2.status_code == 200
    assert r2.json()["is_correct"] is True
    assert r2.json()["xp_earned"] == 0


def test_v6_1_10_check_mcq_wrong_and_right(v61_env):
    client, tokens = v61_env
    detail = client.get("/api/english/lessons/en-k12-grade-06-present-simple", headers=_hdr(tokens["nhu"])).json()
    ex_mcq = next(e for e in detail["exercises"] if e["exercise_type"] == "MCQ")
    eid = ex_mcq["exercise_id"]

    wrong = client.post(f"/api/english/exercises/{eid}/check", json={"answer": "do"}, headers=_hdr(tokens["nhu"]))
    assert wrong.status_code == 200
    assert wrong.json()["is_correct"] is False
    assert wrong.json()["xp_earned"] == 0
    assert wrong.json()["correct_answer"] == "does"
    assert wrong.json()["why_correct"] and wrong.json()["grammar_tip"]

    right = client.post(f"/api/english/exercises/{eid}/check", json={"answer": "does"}, headers=_hdr(tokens["nhu"]))
    assert right.status_code == 200
    assert right.json()["is_correct"] is True
    assert right.json()["xp_earned"] == 15


def test_v6_1_11_check_sentence_order_list_and_string(v61_env):
    client, tokens = v61_env
    detail = client.get("/api/english/lessons/en-k12-grade-01-greetings", headers=_hdr(tokens["nhu"])).json()
    ex_order = next(e for e in detail["exercises"] if e["exercise_type"] == "SENTENCE_ORDER")
    eid = ex_order["exercise_id"]

    wrong = client.post(
        f"/api/english/exercises/{eid}/check",
        json={"answer": ["Lan", "is", "My", "name"]},
        headers=_hdr(tokens["nhu"]),
    )
    assert wrong.status_code == 200 and wrong.json()["is_correct"] is False

    right = client.post(
        f"/api/english/exercises/{eid}/check",
        json={"answer": ["My", "name", "is", "Lan"]},
        headers=_hdr(tokens["nhu"]),
    )
    assert right.status_code == 200
    assert right.json()["is_correct"] is True
    assert right.json()["xp_earned"] == 15


def test_v6_1_12_check_listen_pick_returns_transcript_after_submit(v61_env):
    client, tokens = v61_env
    detail = client.get("/api/english/lessons/en-k12-grade-06-present-simple", headers=_hdr(tokens["nhu"])).json()
    ex_listen = next(e for e in detail["exercises"] if e["exercise_type"] == "LISTEN_PICK")
    eid = ex_listen["exercise_id"]

    res = client.post(
        f"/api/english/exercises/{eid}/check",
        json={"answer": "Thứ Sáu (Friday)"},
        headers=_hdr(tokens["nhu"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["is_correct"] is True
    assert "Friday" in body["audio_transcript"]
    assert body["xp_earned"] == 15


def test_v6_1_13_check_xss_input_sanitized_safely(v61_env):
    client, tokens = v61_env
    detail = client.get("/api/english/lessons/en-k12-grade-02-school-colors", headers=_hdr(tokens["nhu"])).json()
    eid = detail["exercises"][0]["exercise_id"]
    res = client.post(
        f"/api/english/exercises/{eid}/check",
        json={"answer": "<script>alert(1)</script>"},
        headers=_hdr(tokens["nhu"]),
    )
    assert res.status_code == 200
    assert res.json()["is_correct"] is False


def test_v6_1_14_complete_lesson_updates_progress_and_xp_idempotent(v61_env):
    client, tokens = v61_env
    r1 = client.post("/api/english/lessons/en-k12-grade-06-present-simple/complete", headers=_hdr(tokens["nhu"]))
    assert r1.status_code == 200
    assert r1.json()["is_completed"] is True
    assert r1.json()["xp_earned"] == 25

    # Gọi lại -> không cộng trùng XP
    r2 = client.post("/api/english/lessons/en-k12-grade-06-present-simple/complete", headers=_hdr(tokens["nhu"]))
    assert r2.status_code == 200
    assert r2.json()["xp_earned"] == 0

    ov = client.get("/api/english/overview", headers=_hdr(tokens["nhu"])).json()
    k12_track = next(t for t in ov["tracks"] if t["category"] == "K12")
    assert k12_track["completed_lessons"] == 1


def test_v6_1_15_placement_quiz_hides_answers_and_scores_levels(v61_env):
    client, tokens = v61_env
    qs = client.get("/api/english/placement", headers=_hdr(tokens["khang"])).json()
    assert len(qs) == 5
    for q in qs:
        assert "correct" not in q
        assert len(q["options"]) == 4

    # 0/5 -> Pre-A1 / ZERO
    low = client.post(
        "/api/english/placement/submit",
        json={"answers": {"p1": "I student."}, "apply_preferences": False},
        headers=_hdr(tokens["khang"]),
    ).json()
    assert low["score"] == 0
    assert low["cefr_level"] == "Pre-A1"
    assert low["recommended_comm_level"] == "ZERO"
    assert low["applied_prefs"] is None

    # 5/5 + apply_preferences=True -> B1+ / CONFIDENT / CERTIFICATE tự lưu vào DB
    perfect = client.post(
        "/api/english/placement/submit",
        json={
            "answers": {
                "p1": "I am a student.",
                "p2": "She goes to school by bus.",
                "p3": "visit",
                "p4": "sending",
                "p5": "Despite",
            },
            "apply_preferences": True,
        },
        headers=_hdr(tokens["khang"]),
    ).json()
    assert perfect["score"] == 5
    assert perfect["cefr_level"] == "B1+"
    assert perfect["recommended_comm_level"] == "CONFIDENT"
    assert perfect["recommended_category"] == "CERTIFICATE"
    assert perfect["applied_prefs"]["selected_category"] == "CERTIFICATE"
    assert perfect["applied_prefs"]["comm_level"] == "CONFIDENT"


def test_v6_1_16_certificate_lessons_ielts_toeic_vstep_cambridge_work(v61_env):
    client, tokens = v61_env
    # IELTS FALSE vs NOT GIVEN
    ielts = client.get("/api/english/lessons/en-cert-ielts-paraphrase-writing", headers=_hdr(tokens["khang"])).json()
    r_ielts = client.post(
        f"/api/english/exercises/{ielts['exercises'][0]['exercise_id']}/check",
        json={"answer": "FALSE"},
        headers=_hdr(tokens["khang"]),
    )
    assert r_ielts.status_code == 200 and r_ielts.json()["is_correct"] is True

    # TOEIC Part 5
    toeic = client.get("/api/english/lessons/en-cert-toeic-part5-part7", headers=_hdr(tokens["khang"])).json()
    r_toeic = client.post(
        f"/api/english/exercises/{toeic['exercises'][0]['exercise_id']}/check",
        json={"answer": "promptly"},
        headers=_hdr(tokens["khang"]),
    )
    assert r_toeic.status_code == 200 and r_toeic.json()["is_correct"] is True

    # VSTEP look forward to + V-ing
    vstep = client.get("/api/english/lessons/en-cert-vstep-b1-b2-letter-essay", headers=_hdr(tokens["khang"])).json()
    r_vstep = client.post(
        f"/api/english/exercises/{vstep['exercises'][0]['exercise_id']}/check",
        json={"answer": "I look forward to hearing from you soon."},
        headers=_hdr(tokens["khang"]),
    )
    assert r_vstep.status_code == 200 and r_vstep.json()["is_correct"] is True

    # Cambridge KET/PET
    cam = client.get("/api/english/lessons/en-cert-cambridge-ket-pet", headers=_hdr(tokens["khang"])).json()
    r_cam = client.post(
        f"/api/english/exercises/{cam['exercises'][0]['exercise_id']}/check",
        json={"answer": "Students with a school ID don't have to pay to enter."},
        headers=_hdr(tokens["khang"]),
    )
    assert r_cam.status_code == 200 and r_cam.json()["is_correct"] is True


def test_v6_1_17_not_found_404_and_invalid_filters_422(v61_env):
    client, tokens = v61_env
    assert client.get("/api/english/lessons/khong-ton-tai", headers=_hdr(tokens["nhu"])).status_code == 404
    assert client.post("/api/english/exercises/999999/check", json={"answer": "x"}, headers=_hdr(tokens["nhu"])).status_code == 404
    assert client.post("/api/english/lessons/khong-ton-tai/complete", headers=_hdr(tokens["nhu"])).status_code == 404
    assert client.get("/api/english/lessons", params={"category": "INVALID"}, headers=_hdr(tokens["nhu"])).status_code == 422
    assert client.get("/api/english/lessons", params={"cert_code": "GMAT"}, headers=_hdr(tokens["nhu"])).status_code == 422
    assert client.get("/api/english/lessons", params={"grade_number": 13}, headers=_hdr(tokens["nhu"])).status_code == 422


def test_v6_1_18_admin_backup_preserves_11_core_and_includes_5_english_tables(v61_env):
    client, tokens = v61_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    for tbl in (
        "english_tracks",
        "english_lessons",
        "english_exercises",
        "english_progress",
        "english_user_prefs",
    ):
        assert tbl in body["extended_data"]
    assert len(body["extended_data"]["english_tracks"]) == 3
    assert len(body["extended_data"]["english_lessons"]) >= 20
    assert len(body["extended_data"]["english_exercises"]) >= 60


def test_v6_1_19_communication_zero_and_confident_lessons_complete_flow(v61_env):
    client, tokens = v61_env
    zero = client.get("/api/english/lessons/en-comm-00-zero-ipa-svo", headers=_hdr(tokens["khang"])).json()
    assert zero["cefr_level"] == "Pre-A1"
    r_z = client.post(
        f"/api/english/exercises/{zero['exercises'][0]['exercise_id']}/check",
        json={"answer": "I work in Can Tho."},
        headers=_hdr(tokens["khang"]),
    )
    assert r_z.status_code == 200 and r_z.json()["is_correct"] is True

    conf = client.get("/api/english/lessons/en-comm-03-confident-opinion-stem", headers=_hdr(tokens["khang"])).json()
    assert conf["cefr_level"] == "B1"
    r_c = client.post(
        f"/api/english/exercises/{conf['exercises'][1]['exercise_id']}/check",
        json={"answer": "For instance"},
        headers=_hdr(tokens["khang"]),
    )
    assert r_c.status_code == 200 and r_c.json()["is_correct"] is True


def test_v6_1_20_k12_grade_12_passive_and_grade_9_conditionals(v61_env):
    client, tokens = v61_env
    g9 = client.get("/api/english/lessons/en-k12-grade-09-conditionals", headers=_hdr(tokens["khang"])).json()
    r9 = client.post(
        f"/api/english/exercises/{g9['exercises'][1]['exercise_id']}/check",
        json={"answer": "were"},
        headers=_hdr(tokens["khang"]),
    )
    assert r9.status_code == 200 and r9.json()["is_correct"] is True

    g12 = client.get("/api/english/lessons/en-k12-grade-12-passive-ai-career", headers=_hdr(tokens["khang"])).json()
    r12 = client.post(
        f"/api/english/exercises/{g12['exercises'][1]['exercise_id']}/check",
        json={"answer": "be solved"},
        headers=_hdr(tokens["khang"]),
    )
    assert r12.status_code == 200 and r12.json()["is_correct"] is True
