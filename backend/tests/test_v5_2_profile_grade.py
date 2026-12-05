"""
Bộ kiểm thử V5.2 — Học sinh tự chọn Khối lớp (6–12) & Bộ SGK.

Phủ: PATCH /api/auth/me/profile (thành công, biên BVA 5/6/12/13, bộ SGK sai, thiếu token, body rỗng),
đồng bộ GET /api/auth/me + POST /api/auth/login + GET /api/student/overview, khử XSS full_name,
ghi audit UPDATE_PROFILE, chống IDOR (không nhận user_id từ body) và migration v5.2.0 idempotent.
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
def v52_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v52_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v52.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [("nhu", "hs_nhu"), ("khang", "hs_khang"), ("teacher", "gv_phuc")]:
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[key] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _patch(client: TestClient, token: str, body: dict):
    return client.patch("/api/auth/me/profile", json=body, headers=_hdr(token))


def test_seed_default_hs_nhu_grade8_kntt(v52_env):
    """DB sạch: hs_nhu mặc định Khối 8 THCS + KNTT, login trả đủ trường mới."""
    client, _ = v52_env
    res = client.post("/api/auth/login", json={"identifier": "hs_nhu", "password": "123456"})
    user = res.json()["user"]
    assert user["grade_level"] == 8
    assert user["education_level"] == "THCS"
    assert user["preferred_textbook"] == "KNTT"
    assert user["full_name"] and user["role"] == "STUDENT"


def test_student_changes_grade_8_to_10_and_textbook(v52_env):
    """Học sinh chuyển THCS -> THPT và đổi bộ SGK thành công."""
    client, tokens = v52_env
    res = _patch(client, tokens["nhu"], {"grade_level": 10, "preferred_textbook": "CTST"})
    assert res.status_code == 200
    body = res.json()
    assert body["grade_level"] == 10
    assert body["education_level"] == "THPT"
    assert body["preferred_textbook"] == "CTST"
    assert {"user_id", "username", "email", "full_name", "role"} <= set(body)
    assert "password_hash" not in body


def test_me_reflects_new_profile(v52_env):
    client, tokens = v52_env
    me = client.get("/api/auth/me", headers=_hdr(tokens["nhu"])).json()
    assert me["grade_level"] == 10
    assert me["education_level"] == "THPT"
    assert me["preferred_textbook"] == "CTST"


def test_overview_reflects_new_grade_and_prioritises_lessons(v52_env):
    client, tokens = v52_env
    ov = client.get("/api/student/overview", headers=_hdr(tokens["nhu"])).json()
    ctx = ov["profile_context"]
    assert ctx == {"grade_level": 10, "education_level": "THPT", "preferred_textbook": "CTST"}
    assert ov["current_grade"] == 10
    starters = ov["starter_lessons"]
    assert starters, "Phải có bài học gợi ý"
    # Bài sát khối 10 nhất phải đứng đầu danh sách ưu tiên
    assert starters[0]["grade_level"] == 10
    for item in ov["subject_progress"]:
        assert "level_total_lessons" in item and "level_completed_lessons" in item


def test_relogin_keeps_persisted_profile(v52_env):
    """Đăng nhập lại (tương đương F5) vẫn giữ Lớp 10 + CTST từ SQLite."""
    client, _ = v52_env
    user = client.post("/api/auth/login", json={"identifier": "hs_nhu", "password": "123456"}).json()["user"]
    assert (user["grade_level"], user["preferred_textbook"], user["education_level"]) == (10, "CTST", "THPT")


@pytest.mark.parametrize("grade,expected_level", [(6, "THCS"), (9, "THCS"), (10, "THPT"), (12, "THPT")])
def test_grade_boundaries_accepted(v52_env, grade, expected_level):
    client, tokens = v52_env
    res = _patch(client, tokens["khang"], {"grade_level": grade})
    assert res.status_code == 200
    assert res.json()["grade_level"] == grade
    assert res.json()["education_level"] == expected_level


@pytest.mark.parametrize("grade", [5, 13, 0, -1])
def test_grade_out_of_range_422(v52_env, grade):
    client, tokens = v52_env
    before = client.get("/api/auth/me", headers=_hdr(tokens["khang"])).json()["grade_level"]
    assert _patch(client, tokens["khang"], {"grade_level": grade}).status_code == 422
    after = client.get("/api/auth/me", headers=_hdr(tokens["khang"])).json()["grade_level"]
    assert before == after


@pytest.mark.parametrize("book", ["INVALID", "kntt", "", "KNTT; DROP TABLE users"])
def test_invalid_textbook_422(v52_env, book):
    client, tokens = v52_env
    assert _patch(client, tokens["khang"], {"preferred_textbook": book}).status_code == 422


@pytest.mark.parametrize("book", ["KNTT", "CTST", "CD"])
def test_all_three_textbooks_accepted(v52_env, book):
    client, tokens = v52_env
    res = _patch(client, tokens["khang"], {"preferred_textbook": book})
    assert res.status_code == 200
    assert res.json()["preferred_textbook"] == book


def test_unauthenticated_401(v52_env):
    client, _ = v52_env
    assert client.patch("/api/auth/me/profile", json={"grade_level": 9}).status_code == 401


def test_empty_body_422(v52_env):
    client, tokens = v52_env
    assert _patch(client, tokens["khang"], {}).status_code == 422


def test_full_name_xss_is_sanitized(v52_env):
    client, tokens = v52_env
    res = _patch(
        client, tokens["khang"],
        {"full_name": "<script>alert(1)</script>Võ Hoàng Khang <img src=x onerror=alert(2)>"},
    )
    assert res.status_code == 200
    name = res.json()["full_name"]
    assert "<script" not in name.lower() and "onerror" not in name.lower() and "<img" not in name.lower()
    assert "Võ Hoàng Khang" in name


def test_full_name_length_bounds(v52_env):
    client, tokens = v52_env
    assert _patch(client, tokens["khang"], {"full_name": "A"}).status_code == 422
    assert _patch(client, tokens["khang"], {"full_name": "B" * 81}).status_code == 422
    assert _patch(client, tokens["khang"], {"full_name": "Võ Hoàng Khang"}).status_code == 200


def test_audit_log_update_profile_recorded(v52_env):
    client, tokens = v52_env
    uid = client.get("/api/auth/me", headers=_hdr(tokens["nhu"])).json()["user_id"]
    before = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'UPDATE_PROFILE' AND user_id = ?", (uid,)
    )["c"]
    assert _patch(client, tokens["nhu"], {"grade_level": 11}).status_code == 200
    after = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'UPDATE_PROFILE' AND user_id = ?", (uid,)
    )["c"]
    assert after == before + 1


def test_body_user_id_is_ignored_no_idor(v52_env):
    """user_id trong body bị bỏ qua: chỉ hồ sơ của chủ JWT thay đổi."""
    client, tokens = v52_env
    khang_before = client.get("/api/auth/me", headers=_hdr(tokens["khang"])).json()
    khang_id = khang_before["user_id"]
    res = _patch(client, tokens["nhu"], {"grade_level": 7, "user_id": khang_id})
    assert res.status_code == 200
    assert res.json()["user_id"] != khang_id
    khang_after = client.get("/api/auth/me", headers=_hdr(tokens["khang"])).json()
    assert khang_after["grade_level"] == khang_before["grade_level"]


def test_teacher_can_update_own_profile(v52_env):
    client, tokens = v52_env
    res = _patch(client, tokens["teacher"], {"preferred_textbook": "CD"})
    assert res.status_code == 200
    assert res.json()["role"] == "TEACHER"
    assert res.json()["preferred_textbook"] == "CD"


def test_migration_v5_2_0_registered_and_idempotent(v52_env):
    versions = [v for v, _, _ in MIGRATIONS]
    assert "v5.2.0_student_grade_profile" in versions
    conn = core_database.get_db_connection()
    try:
        assert run_migrations(conn) == []
        cols = [r["name"] for r in conn.execute("PRAGMA table_info(users)").fetchall()]
        assert cols.count("preferred_textbook") == 1
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
        applied = {r["version"] for r in conn.execute("SELECT version FROM schema_migrations").fetchall()}
        assert "v5.2.0_student_grade_profile" in applied
    finally:
        conn.close()


def test_health_deep_reports_v52_migration(v52_env):
    client, _ = v52_env
    body = client.get("/api/health/deep").json()
    assert body["version"].startswith(("5.", "6.", "7."))
    assert body["foreign_key_issues"] == 0
    assert "v5.2.0_student_grade_profile" in body["migration_versions"]
