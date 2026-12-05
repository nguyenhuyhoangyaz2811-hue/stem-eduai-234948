"""
Bộ kiểm thử tự động V6.0 — Phân hệ Học Lập trình Từ Số 0 Đến Thành Thạo (Coding Academy).

Phủ:
- Migration v6.0.0_coding_academy idempotent, PRAGMA foreign_key_check rỗng, backup 11 bảng lõi + 4 bảng coding.
- Đủ 5 nhánh (python, c, cpp, java, html_css), 20 bài học phủ đều 4 cấp độ (PRIMARY, MIDDLE, HIGH, UNIVERSITY) và >= 40 bài tập.
- Lọc theo ngôn ngữ, cấp độ, từ khóa và validate level_code sai (422).
- Chi tiết bài học KHÔNG lộ expected_answers / solution_code trước khi chấm; đủ 8 loại sơ đồ SVG, why_written, why_output, common_pitfall.
- Chấm đúng/sai cho cả 4 loại bài tập (PREDICT_OUTPUT, FILL_CODE, FIX_BUG, HTML_CSS_LIVE), trả đầy đủ why_solution & why_result.
- Cập nhật coding_progress và cộng XP idempotent (+15 XP bài tập, +25 XP bài học, không cộng trùng).
- Chặn XSS (<script> / onerror / javascript:) trong bài HTML_CSS_LIVE + ghi audit CODING_XSS_BLOCKED, yêu cầu JWT (401).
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
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def v60_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v60_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v60.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()
    # Kiểm chứng khởi tạo lại idempotent
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [("student", "hs_nhu"), ("teacher", "gv_phuc"), ("admin", "admin_hoang")]:
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[key] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_v6_0_01_migration_and_deep_health_clean(v60_env):
    client, _ = v60_env
    assert any(v == "v6.0.0_coding_academy" for v, _, _ in MIGRATIONS)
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
    assert h["migrations_applied"] >= 9
    assert "v6.0.0_coding_academy" in h["migration_versions"]


def test_v6_0_02_unauthenticated_blocked_401(v60_env):
    client, _ = v60_env
    assert client.get("/api/coding/tracks").status_code == 401
    assert client.get("/api/coding/lessons").status_code == 401
    assert client.get("/api/coding/lessons/py-01-print-va-bien").status_code == 401
    assert client.post("/api/coding/exercises/1/check", json={"answer": "8"}).status_code == 401
    assert client.post("/api/coding/lessons/py-01-print-va-bien/complete").status_code == 401


def test_v6_0_03_five_tracks_seeded_correctly(v60_env):
    client, tokens = v60_env
    res = client.get("/api/coding/tracks", headers=_hdr(tokens["student"]))
    assert res.status_code == 200
    tracks = res.json()
    assert len(tracks) == 5
    slugs = [t["slug"] for t in tracks]
    assert slugs == ["python", "c", "cpp", "java", "html_css"]
    for t in tracks:
        assert t["total_lessons"] >= 4
        assert t["total_exercises"] >= 8
        assert t["category"] in ("LANGUAGE", "WEB_UI")


def test_v6_0_04_twenty_lessons_cover_all_4_levels_and_8_diagrams(v60_env):
    client, tokens = v60_env
    res = client.get("/api/coding/lessons", headers=_hdr(tokens["student"]))
    assert res.status_code == 200
    lessons = res.json()
    assert len(lessons) >= 20
    total_exercises = sum(l["exercise_count"] for l in lessons)
    assert total_exercises >= 40

    # Mỗi nhánh phải phủ đủ 4 cấp độ PRIMARY, MIDDLE, HIGH, UNIVERSITY
    by_track: Dict[str, set] = {}
    diagrams = set()
    for l in lessons:
        by_track.setdefault(l["track_slug"], set()).add(l["level_code"])
        diagrams.add(l["diagram_type"])
    for slug in ("python", "c", "cpp", "java", "html_css"):
        assert by_track[slug] == {"PRIMARY", "MIDDLE", "HIGH", "UNIVERSITY"}

    required_diagrams = {
        "VARIABLE_BOX",
        "FLOWCHART_IF",
        "LOOP_CYCLE",
        "ARRAY_INDEX",
        "POINTER_MEMORY",
        "OOP_CLASS_OBJECT",
        "HTML_DOM_TREE",
        "CSS_BOX_MODEL",
    }
    assert required_diagrams.issubset(diagrams)


def test_v6_0_05_filter_lessons_by_track_level_and_search(v60_env):
    client, tokens = v60_env
    res_py = client.get("/api/coding/lessons", params={"track_slug": "python"}, headers=_hdr(tokens["student"]))
    assert res_py.status_code == 200
    assert len(res_py.json()) >= 4
    assert all(l["track_slug"] == "python" for l in res_py.json())

    res_uni = client.get("/api/coding/lessons", params={"level_code": "UNIVERSITY"}, headers=_hdr(tokens["student"]))
    assert res_uni.status_code == 200
    assert len(res_uni.json()) >= 5
    assert all(l["level_code"] == "UNIVERSITY" for l in res_uni.json())

    res_q = client.get("/api/coding/lessons", params={"q": "con trỏ"}, headers=_hdr(tokens["student"]))
    assert res_q.status_code == 200
    assert any(l["slug"] == "c-04-con-tro-va-bo-nho" for l in res_q.json())


def test_v6_0_06_invalid_level_code_returns_422(v60_env):
    client, tokens = v60_env
    res = client.get("/api/coding/lessons", params={"level_code": "PHD"}, headers=_hdr(tokens["student"]))
    assert res.status_code == 422


def test_v6_0_07_lesson_detail_hides_answers_and_has_why_explanations(v60_env):
    client, tokens = v60_env
    res = client.get("/api/coding/lessons/py-01-print-va-bien", headers=_hdr(tokens["student"]))
    assert res.status_code == 200
    detail = res.json()
    assert detail["diagram_type"] == "VARIABLE_BOX"
    assert len(detail["trace_steps"]) >= 3
    assert detail["why_written"] and detail["why_output"] and detail["common_pitfall"]
    assert detail["next_lesson"]["slug"] == "py-02-re-nhanh-va-vong-lap"
    assert detail["prev_lesson"] is None

    assert len(detail["exercises"]) == 3
    for ex in detail["exercises"]:
        assert "expected_answers" not in ex
        assert "expected_answers_json" not in ex
        assert "solution_code" not in ex
        assert "why_solution" not in ex
        assert "why_result" not in ex
        assert ex["hint_text"]


def test_v6_0_08_lesson_not_found_404(v60_env):
    client, tokens = v60_env
    res = client.get("/api/coding/lessons/khong-ton-tai", headers=_hdr(tokens["student"]))
    assert res.status_code == 404


def test_v6_0_09_check_predict_output_wrong_and_correct_with_xp(v60_env):
    client, tokens = v60_env
    detail = client.get("/api/coding/lessons/py-01-print-va-bien", headers=_hdr(tokens["student"])).json()
    ex_predict = next(e for e in detail["exercises"] if e["exercise_type"] == "PREDICT_OUTPUT")
    eid = ex_predict["exercise_id"]

    # Trả lời sai -> is_correct=False, không cộng XP nhưng vẫn trả giải thích sâu
    wrong = client.post(f"/api/coding/exercises/{eid}/check", json={"answer": "99"}, headers=_hdr(tokens["student"]))
    assert wrong.status_code == 200
    wb = wrong.json()
    assert wb["is_correct"] is False
    assert wb["xp_earned"] == 0
    assert wb["why_solution"] and wb["why_result"] and wb["solution_code"] == "8"

    # Trả lời đúng lần đầu -> +15 XP
    right = client.post(f"/api/coding/exercises/{eid}/check", json={"answer": " 8 "}, headers=_hdr(tokens["student"]))
    assert right.status_code == 200
    rb = right.json()
    assert rb["is_correct"] is True
    assert rb["xp_earned"] == 15
    assert eid in rb["solved_exercise_ids"]

    # Nộp lại lần 2 -> vẫn đúng nhưng XP không cộng trùng (0)
    repeat = client.post(f"/api/coding/exercises/{eid}/check", json={"answer": "8"}, headers=_hdr(tokens["student"]))
    assert repeat.status_code == 200
    assert repeat.json()["is_correct"] is True
    assert repeat.json()["xp_earned"] == 0


def test_v6_0_10_check_fill_code_accepts_equivalent_variants(v60_env):
    client, tokens = v60_env
    detail = client.get("/api/coding/lessons/py-01-print-va-bien", headers=_hdr(tokens["student"])).json()
    ex_fill = next(e for e in detail["exercises"] if e["exercise_type"] == "FILL_CODE")
    res = client.post(
        f"/api/coding/exercises/{ex_fill['exercise_id']}/check",
        json={"answer": "print(  loi_chao  )"},
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["is_correct"] is True
    assert body["xp_earned"] == 15


def test_v6_0_11_check_fix_bug_exercise(v60_env):
    client, tokens = v60_env
    detail = client.get("/api/coding/lessons/py-01-print-va-bien", headers=_hdr(tokens["student"])).json()
    ex_fix = next(e for e in detail["exercises"] if e["exercise_type"] == "FIX_BUG")

    bad = client.post(
        f"/api/coding/exercises/{ex_fix['exercise_id']}/check",
        json={"answer": 'print("so_keo")'},
        headers=_hdr(tokens["student"]),
    )
    assert bad.status_code == 200 and bad.json()["is_correct"] is False

    good = client.post(
        f"/api/coding/exercises/{ex_fix['exercise_id']}/check",
        json={"answer": "print(so_keo)"},
        headers=_hdr(tokens["student"]),
    )
    assert good.status_code == 200
    assert good.json()["is_correct"] is True
    assert good.json()["xp_earned"] == 15


def test_v6_0_12_check_html_css_live_valid_and_partial(v60_env):
    client, tokens = v60_env
    detail = client.get("/api/coding/lessons/html-03-flexbox-va-css-grid", headers=_hdr(tokens["student"])).json()
    assert detail["starter_html"] and detail["starter_css"]
    ex_grid = detail["exercises"][0]
    assert ex_grid["exercise_type"] == "HTML_CSS_LIVE"
    assert len(ex_grid["check_labels"]) == 3

    # Thiếu grid-template-columns & gap -> chưa đạt, trả chi tiết từng tiêu chí
    partial = client.post(
        f"/api/coding/exercises/{ex_grid['exercise_id']}/check",
        json={"html_code": detail["starter_html"], "css_code": ".board { display: grid; }"},
        headers=_hdr(tokens["student"]),
    )
    assert partial.status_code == 200
    pb = partial.json()
    assert pb["is_correct"] is False
    assert len(pb["matched_checks"]) == 3
    assert pb["matched_checks"][0]["passed"] is True
    assert pb["matched_checks"][1]["passed"] is False

    # Đạt đủ 3 tiêu chí -> True + 15 XP + giải thích sâu
    full = client.post(
        f"/api/coding/exercises/{ex_grid['exercise_id']}/check",
        json={
            "html_code": detail["starter_html"],
            "css_code": ".board { display: grid; grid-template-columns: repeat(2, 1fr); gap: 12px; }",
        },
        headers=_hdr(tokens["student"]),
    )
    assert full.status_code == 200
    fb = full.json()
    assert fb["is_correct"] is True
    assert all(c["passed"] for c in fb["matched_checks"])
    assert fb["xp_earned"] == 15
    assert fb["why_solution"] and fb["why_result"]


def test_v6_0_13_html_css_blocks_xss_script_and_logs_audit(v60_env):
    client, tokens = v60_env
    detail = client.get("/api/coding/lessons/html-01-cau-truc-trang-dau-tien", headers=_hdr(tokens["student"])).json()
    eid = detail["exercises"][0]["exercise_id"]
    before = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'CODING_XSS_BLOCKED'"
    )["c"]

    res = client.post(
        f"/api/coding/exercises/{eid}/check",
        json={
            "html_code": "<h1>A</h1><p>B</p><ul><li>1</li><li>2</li></ul><script>alert(1)</script>",
            "css_code": "",
        },
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 200
    assert res.json()["is_correct"] is False
    assert "chặn" in res.json()["feedback"].lower()

    after = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'CODING_XSS_BLOCKED'"
    )["c"]
    assert after == before + 1


def test_v6_0_14_complete_lesson_updates_progress_and_xp_idempotent(v60_env):
    client, tokens = v60_env
    r1 = client.post("/api/coding/lessons/py-01-print-va-bien/complete", headers=_hdr(tokens["student"]))
    assert r1.status_code == 200
    assert r1.json()["is_completed"] is True
    assert r1.json()["xp_earned"] == 25

    # Gọi lại lần 2 -> không cộng trùng XP
    r2 = client.post("/api/coding/lessons/py-01-print-va-bien/complete", headers=_hdr(tokens["student"]))
    assert r2.status_code == 200
    assert r2.json()["xp_earned"] == 0

    # Track python phản ánh completed_lessons == 1 (25%)
    tracks = client.get("/api/coding/tracks", headers=_hdr(tokens["student"])).json()
    py_track = next(t for t in tracks if t["slug"] == "python")
    assert py_track["completed_lessons"] == 1
    assert py_track["progress_pct"] == round((1 / py_track["total_lessons"]) * 100)

    # Lộ trình python: bài 1 COMPLETED, bài 2 chuyển thành NEXT
    lessons = client.get("/api/coding/lessons", params={"track_slug": "python"}, headers=_hdr(tokens["student"])).json()
    assert lessons[0]["roadmap_status"] == "COMPLETED"
    assert lessons[1]["roadmap_status"] == "NEXT"


def test_v6_0_15_exercise_not_found_404_and_complete_not_found_404(v60_env):
    client, tokens = v60_env
    assert client.post("/api/coding/exercises/999999/check", json={"answer": "1"}, headers=_hdr(tokens["student"])).status_code == 404
    assert client.post("/api/coding/lessons/not-exist-slug/complete", headers=_hdr(tokens["student"])).status_code == 404


def test_v6_0_16_c_pointer_and_cpp_and_java_exercises_work(v60_env):
    client, tokens = v60_env
    # C pointer
    c_detail = client.get("/api/coding/lessons/c-04-con-tro-va-bo-nho", headers=_hdr(tokens["student"])).json()
    assert c_detail["diagram_type"] == "POINTER_MEMORY"
    res_c = client.post(
        f"/api/coding/exercises/{c_detail['exercises'][0]['exercise_id']}/check",
        json={"answer": "25"},
        headers=_hdr(tokens["student"]),
    )
    assert res_c.status_code == 200 and res_c.json()["is_correct"] is True

    # C++ STL
    cpp_detail = client.get("/api/coding/lessons/cpp-03-stl-vector-va-sort", headers=_hdr(tokens["student"])).json()
    res_cpp = client.post(
        f"/api/coding/exercises/{cpp_detail['exercises'][1]['exercise_id']}/check",
        json={"answer": "push_back"},
        headers=_hdr(tokens["student"]),
    )
    assert res_cpp.status_code == 200 and res_cpp.json()["is_correct"] is True

    # Java OOP
    java_detail = client.get("/api/coding/lessons/java-04-oop-ke-thua-da-hinh", headers=_hdr(tokens["student"])).json()
    assert java_detail["diagram_type"] == "OOP_CLASS_OBJECT"
    res_java = client.post(
        f"/api/coding/exercises/{java_detail['exercises'][0]['exercise_id']}/check",
        json={"answer": "extends"},
        headers=_hdr(tokens["student"]),
    )
    assert res_java.status_code == 200 and res_java.json()["is_correct"] is True


def test_v6_0_17_empty_answer_rejected_cleanly_without_crash(v60_env):
    client, tokens = v60_env
    detail = client.get("/api/coding/lessons/java-01-println-va-kieu-bien", headers=_hdr(tokens["student"])).json()
    eid = detail["exercises"][0]["exercise_id"]
    res = client.post(f"/api/coding/exercises/{eid}/check", json={"answer": "   "}, headers=_hdr(tokens["student"]))
    assert res.status_code == 200
    assert res.json()["is_correct"] is False


def test_v6_0_18_admin_backup_preserves_11_core_tables_and_includes_coding_extended(v60_env):
    client, tokens = v60_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    for tbl in ("coding_tracks", "coding_lessons", "coding_exercises", "coding_progress"):
        assert tbl in body["extended_data"]
    assert len(body["extended_data"]["coding_tracks"]) == 5
    assert len(body["extended_data"]["coding_lessons"]) >= 20
    assert len(body["extended_data"]["coding_exercises"]) >= 40
