"""
Bộ kiểm thử tự động V8.0-C — Phòng Tập trung Pomodoro, Liên thông Bản đồ nhiệt 12 tuần & Tổng Rà soát 0 Lỗi.

Phủ 20 Test Case kiểm chứng toàn diện:
- Migration v8.0.2_focus_studio tạo bảng 3NF focus_sessions, seed demo idempotent, 42 bảng, 0 lỗi FK.
- POST /api/focus/sessions hợp lệ (POMODORO_25 +20 XP, DEEP_50 +35 XP, phiên <10 phút +0 XP, ABANDONED +0 XP).
- Chặn biên Pydantic 422 (focus_minutes = 2, 200; mode_label / status không hợp lệ).
- Trần chống spam XP tối đa 4 lượt/ngày/người dùng (lượt thứ 5 vẫn lưu phiên, xp_awarded = 0, báo rõ lý do).
- Khử XSS trên subject_tag & goal_text qua sanitize_text().
- GET /api/focus/stats chính xác theo môn/ngày/tuần & cô lập IDOR tuyệt đối + 401 khi thiếu JWT.
- Phiên hoàn thành phản ánh trực tiếp lên Bản đồ nhiệt 84 ngày tại /api/student/overview & /api/student/portfolio.
- /api/admin/backup chứa focus_sessions trong extended_data & giữ đúng 11 bảng lõi trong data.
- Kiểm tra toàn vẹn PRAGMA foreign_key_check == [], integrity_check == 'ok', 6 hồ sơ demo giữ đúng tầng ML.
- Smoke-test tất cả route API chính (0 lỗi 500) & kiểm định bảo mật tĩnh Frontend (0 eval/XSS/console.log/#6366f1/backdrop-blur).
"""

from __future__ import annotations

import pathlib
import re
import sys
import tempfile
from datetime import date
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.migrations import run_migrations  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def v8c_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v80c_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v80c.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for username in (
            "hs_nhu",
            "hs_khang",
            "hs_xuatsac",
            "hs_kha",
            "hs_trungbinh",
            "hs_yeu",
            "hs_chuyencode",
            "gv_phuc",
            "admin_hoang",
        ):
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200, f"Login thất bại cho {username}: {res.text}"
            tokens[username] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_v8_0_c_01_deep_health_and_v8_0_2_migration(v8c_env):
    client, _ = v8c_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"] == "7.0.0"
    assert body["db_integrity"] == "ok"
    assert body["foreign_key_issues"] == 0
    assert body["tables_count"] >= 42
    assert body["migrations_applied"] >= 15
    assert "v8.0.2_focus_studio" in body["migration_versions"]
    assert body["rag_indexed_docs"] >= 130


def test_v8_0_c_02_focus_demo_seed_for_personas(v8c_env):
    client, tokens = v8c_env
    for uname, expected_min in (("hs_xuatsac", 4), ("hs_kha", 3), ("hs_chuyencode", 3)):
        res = client.get("/api/focus/stats", headers=_hdr(tokens[uname]))
        assert res.status_code == 200
        body = res.json()
        assert body["completed_sessions"] >= expected_min
        assert body["total_minutes"] >= 60
        assert len(body["recent_sessions"]) >= expected_min
        assert len(body["by_subject"]) >= 2


def test_v8_0_c_03_create_valid_pomodoro_25_awards_20_xp(v8c_env):
    client, tokens = v8c_env
    hdr = _hdr(tokens["hs_nhu"])
    xp_before = client.get("/api/student/gamification", headers=hdr).json()["total_xp"]

    res = client.post(
        "/api/focus/sessions",
        headers=hdr,
        json={
            "mode_label": "POMODORO_25",
            "focus_minutes": 25,
            "subject_tag": "Vật lý",
            "goal_text": "Ôn công thức ném xiên và con lắc đơn",
            "tasks_completed": 2,
            "status": "COMPLETED",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["xp_awarded"] == 20
    assert body["daily_xp_slots_used"] == 1
    assert body["daily_xp_slots_max"] == 4
    assert body["total_xp"] == xp_before + 20
    assert body["session"]["focus_minutes"] == 25
    assert body["session"]["status"] == "COMPLETED"


def test_v8_0_c_04_create_deep_50_awards_35_xp(v8c_env):
    client, tokens = v8c_env
    hdr = _hdr(tokens["hs_nhu"])
    res = client.post(
        "/api/focus/sessions",
        headers=hdr,
        json={
            "mode_label": "DEEP_50",
            "focus_minutes": 50,
            "subject_tag": "Toán học Ứng dụng",
            "goal_text": "Giải trọn chuyên đề hàm bậc hai và đồ thị",
            "tasks_completed": 3,
            "status": "COMPLETED",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["xp_awarded"] == 35
    assert body["daily_xp_slots_used"] == 2


def test_v8_0_c_05_short_completed_under_10_min_saves_with_0_xp(v8c_env):
    client, tokens = v8c_env
    hdr = _hdr(tokens["hs_nhu"])
    res = client.post(
        "/api/focus/sessions",
        headers=hdr,
        json={
            "mode_label": "CUSTOM",
            "focus_minutes": 8,
            "subject_tag": "Hóa học",
            "goal_text": "Ôn nhanh 5 công thức nồng độ mol",
            "tasks_completed": 1,
            "status": "COMPLETED",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["xp_awarded"] == 0
    assert body["daily_xp_slots_used"] == 2
    assert body["session"]["focus_minutes"] == 8


def test_v8_0_c_06_abandoned_session_awards_0_xp(v8c_env):
    client, tokens = v8c_env
    hdr = _hdr(tokens["hs_nhu"])
    res = client.post(
        "/api/focus/sessions",
        headers=hdr,
        json={
            "mode_label": "POMODORO_25",
            "focus_minutes": 25,
            "subject_tag": "Sinh học",
            "goal_text": "Phiên bị gián đoạn giữa chừng",
            "tasks_completed": 0,
            "status": "ABANDONED",
        },
    )
    assert res.status_code == 201
    body = res.json()
    assert body["xp_awarded"] == 0
    assert body["session"]["status"] == "ABANDONED"
    assert body["daily_xp_slots_used"] == 2


def test_v8_0_c_07_boundary_focus_minutes_too_small_422(v8c_env):
    client, tokens = v8c_env
    res = client.post(
        "/api/focus/sessions",
        headers=_hdr(tokens["hs_nhu"]),
        json={"mode_label": "SPRINT_15", "focus_minutes": 2, "status": "COMPLETED"},
    )
    assert res.status_code == 422


def test_v8_0_c_08_boundary_focus_minutes_too_large_422(v8c_env):
    client, tokens = v8c_env
    res = client.post(
        "/api/focus/sessions",
        headers=_hdr(tokens["hs_nhu"]),
        json={"mode_label": "DEEP_50", "focus_minutes": 200, "status": "COMPLETED"},
    )
    assert res.status_code == 422


def test_v8_0_c_09_invalid_mode_and_status_422(v8c_env):
    client, tokens = v8c_env
    r1 = client.post(
        "/api/focus/sessions",
        headers=_hdr(tokens["hs_nhu"]),
        json={"mode_label": "INVALID_MODE", "focus_minutes": 25, "status": "COMPLETED"},
    )
    r2 = client.post(
        "/api/focus/sessions",
        headers=_hdr(tokens["hs_nhu"]),
        json={"mode_label": "POMODORO_25", "focus_minutes": 25, "status": "PAUSED"},
    )
    assert r1.status_code == 422
    assert r2.status_code == 422


def test_v8_0_c_10_daily_xp_anti_spam_cap_max_4_per_day(v8c_env):
    client, tokens = v8c_env
    hdr = _hdr(tokens["hs_nhu"])

    # Lượt 3 (đạt slot 3/4)
    r3 = client.post(
        "/api/focus/sessions",
        headers=hdr,
        json={"mode_label": "SPRINT_15", "focus_minutes": 15, "subject_tag": "Tiếng Anh", "status": "COMPLETED"},
    )
    assert r3.status_code == 201
    assert r3.json()["xp_awarded"] == 20
    assert r3.json()["daily_xp_slots_used"] == 3

    # Lượt 4 (đạt slot 4/4)
    r4 = client.post(
        "/api/focus/sessions",
        headers=hdr,
        json={"mode_label": "POMODORO_25", "focus_minutes": 25, "subject_tag": "Học Lập trình", "status": "COMPLETED"},
    )
    assert r4.status_code == 201
    assert r4.json()["xp_awarded"] == 20
    assert r4.json()["daily_xp_slots_used"] == 4

    # Lượt 5 trong cùng ngày: lưu bình thường nhưng xp_awarded == 0 (trần chống spam)
    r5 = client.post(
        "/api/focus/sessions",
        headers=hdr,
        json={"mode_label": "DEEP_50", "focus_minutes": 50, "subject_tag": "Vật lý", "status": "COMPLETED"},
    )
    assert r5.status_code == 201
    body5 = r5.json()
    assert body5["xp_awarded"] == 0
    assert body5["daily_xp_slots_used"] == 4
    assert "4/4" in body5["xp_reason"] or "tối đa" in body5["xp_reason"].lower()


def test_v8_0_c_11_xss_sanitization_on_subject_and_goal(v8c_env):
    client, tokens = v8c_env
    res = client.post(
        "/api/focus/sessions",
        headers=_hdr(tokens["hs_nhu"]),
        json={
            "mode_label": "SPRINT_15",
            "focus_minutes": 15,
            "subject_tag": "<script>alert('xss')</script>Vật lý",
            "goal_text": "<img src=x onerror=alert(1)>Giải 5 bài tập quang học",
            "status": "COMPLETED",
        },
    )
    assert res.status_code == 201
    saved = res.json()["session"]
    assert "<script" not in saved["subject_tag"].lower()
    assert "onerror=" not in saved["goal_text"].lower()
    assert "Vật lý" in saved["subject_tag"]


def test_v8_0_c_12_focus_stats_accuracy_and_by_subject(v8c_env):
    client, tokens = v8c_env
    res = client.get("/api/focus/stats", headers=_hdr(tokens["hs_nhu"]))
    assert res.status_code == 200
    body = res.json()
    # 25 + 50 + 8 + 15 + 25 + 50 + 15 = 188 phút hoàn thành (không tính phiên ABANDONED 25 phút)
    assert body["today_minutes"] == 188
    assert body["week_minutes"] == 188
    assert body["total_minutes"] == 188
    assert body["completed_sessions"] == 7
    assert body["abandoned_sessions"] == 1
    assert body["daily_xp_slots_used"] == 4
    assert len(body["recent_sessions"]) == 8
    assert len(body["by_subject"]) >= 4
    assert body["by_subject"][0]["total_minutes"] >= body["by_subject"][-1]["total_minutes"]


def test_v8_0_c_13_focus_stats_strict_idor_isolation(v8c_env):
    client, tokens = v8c_env
    res = client.get("/api/focus/stats", headers=_hdr(tokens["hs_khang"]))
    assert res.status_code == 200
    body = res.json()
    assert body["today_minutes"] == 0
    assert body["completed_sessions"] == 0
    assert body["recent_sessions"] == []
    assert body["by_subject"] == []


def test_v8_0_c_14_unauthenticated_focus_endpoints_401(v8c_env):
    client, _ = v8c_env
    assert client.get("/api/focus/stats").status_code == 401
    assert (
        client.post(
            "/api/focus/sessions",
            json={"mode_label": "POMODORO_25", "focus_minutes": 25, "status": "COMPLETED"},
        ).status_code
        == 401
    )


def test_v8_0_c_15_completed_focus_reflected_in_overview_and_portfolio_heatmap(v8c_env):
    client, tokens = v8c_env
    hdr = _hdr(tokens["hs_khang"])
    today_iso = date.today().isoformat()

    ov_before = client.get("/api/student/overview", headers=hdr).json()
    pf_before = client.get("/api/student/portfolio", headers=hdr).json()
    assert len(ov_before["activity_heatmap"]) == 84
    assert len(pf_before["activity_heatmap"]) == 84

    ov_today_before = next(d["count"] for d in ov_before["activity_heatmap"] if d["date"] == today_iso)
    pf_today_before = next(d["count"] for d in pf_before["activity_heatmap"] if d["date"] == today_iso)

    # Tạo 1 phiên 25p (+20 XP) và 1 phiên 6p (0 XP) -> cả 2 phiên COMPLETED đều đổ lên bản đồ nhiệt
    assert (
        client.post(
            "/api/focus/sessions",
            headers=hdr,
            json={"mode_label": "POMODORO_25", "focus_minutes": 25, "subject_tag": "Vật lý", "status": "COMPLETED"},
        ).status_code
        == 201
    )
    assert (
        client.post(
            "/api/focus/sessions",
            headers=hdr,
            json={"mode_label": "CUSTOM", "focus_minutes": 6, "subject_tag": "Hóa học", "status": "COMPLETED"},
        ).status_code
        == 201
    )

    ov_after = client.get("/api/student/overview", headers=hdr).json()
    pf_after = client.get("/api/student/portfolio", headers=hdr).json()
    ov_today_after = next(d["count"] for d in ov_after["activity_heatmap"] if d["date"] == today_iso)
    pf_today_after = next(d["count"] for d in pf_after["activity_heatmap"] if d["date"] == today_iso)

    assert ov_today_after >= ov_today_before + 2
    assert pf_today_after >= pf_today_before + 2
    assert ov_after["focus_summary"]["completed_sessions"] == 2
    assert ov_after["focus_summary"]["today_minutes"] == 31
    assert ov_after["streak_days"] >= 1


def test_v8_0_c_16_backup_contains_focus_sessions_and_keeps_11_core_tables(v8c_env):
    client, tokens = v8c_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin_hoang"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    assert "focus_sessions" in body["extended_data"]
    assert len(body["extended_data"]["focus_sessions"]) >= 10


def test_v8_0_c_17_migration_idempotency_and_sqlite_integrity(v8c_env):
    conn = core_database.get_db_connection()
    try:
        count_before = conn.execute("SELECT COUNT(*) AS c FROM focus_sessions").fetchone()["c"]
        applied_second = run_migrations(conn)
        count_after = conn.execute("SELECT COUNT(*) AS c FROM focus_sessions").fetchone()["c"]
        fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
        integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
    finally:
        conn.close()

    assert applied_second == []
    assert count_after == count_before
    assert fk_issues == []
    assert integrity == "ok"


def test_v8_0_c_18_all_demo_personas_ml_tiers_preserved(v8c_env):
    client, tokens = v8c_env
    p_xs = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_xuatsac"])).json()
    p_tb = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_trungbinh"])).json()
    p_yeu = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_yeu"])).json()

    assert p_xs["risk_level"] == "LOW_RISK"
    assert p_tb["risk_level"] == "MEDIUM_RISK"
    assert p_yeu["risk_level"] == "HIGH_RISK"


def test_v8_0_c_19_all_main_routes_smoke_no_500(v8c_env):
    client, tokens = v8c_env
    student_hdr = _hdr(tokens["hs_xuatsac"])
    teacher_hdr = _hdr(tokens["gv_phuc"])
    admin_hdr = _hdr(tokens["admin_hoang"])

    route_checks = [
        ("/api/health", None),
        ("/api/health/deep", None),
        ("/api/student/overview", student_hdr),
        ("/api/student/gamification", student_hdr),
        ("/api/student/portfolio", student_hdr),
        ("/api/student/mistakes", student_hdr),
        ("/api/student/review-cards", student_hdr),
        ("/api/focus/stats", student_hdr),
        ("/api/disciplines", student_hdr),
        ("/api/simulations", student_hdr),
        ("/api/quizzes", student_hdr),
        ("/api/coding/tracks", student_hdr),
        ("/api/coding/lessons", student_hdr),
        ("/api/english/overview", student_hdr),
        ("/api/english/writing/prompts", student_hdr),
        ("/api/documents", student_hdr),
        ("/api/classrooms", student_hdr),
        ("/api/ml/metrics", student_hdr),
        ("/api/ml/predict/me", student_hdr),
        ("/api/ml/recommendations/me", student_hdr),
        ("/api/ml/rag/status", student_hdr),
        ("/api/search?q=vat", student_hdr),
        ("/api/dashboard/analytics", teacher_hdr),
        ("/api/ml/predict/students", teacher_hdr),
        ("/api/admin/users", admin_hdr),
        ("/api/admin/audit-logs", admin_hdr),
    ]
    for path, headers in route_checks:
        resp = client.get(path, headers=headers)
        assert resp.status_code == 200, f"Route {path} trả mã {resp.status_code}: {resp.text[:200]}"


def test_v8_0_c_20_static_frontend_security_and_craft_audit():
    frontend_src = REPO_ROOT / "frontend" / "src"
    required_files = [
        frontend_src / "utils" / "ambientAudioHelper.js",
        frontend_src / "pages" / "StudyFocusPage.jsx",
        frontend_src / "components" / "UI" / "PageSkeleton.jsx",
        frontend_src / "components" / "UI" / "EmptyStateCard.jsx",
        frontend_src / "components" / "UI" / "ErrorBoundary.jsx",
    ]
    for fpath in required_files:
        assert fpath.exists(), f"Thiếu tệp UI V8.0-C bắt buộc: {fpath}"

    forbidden = [
        r"\beval\(",
        r"new Function",
        r"dangerouslySetInnerHTML",
        r"console\.log",
        r"#6366f1",
        r"backdrop-blur",
        r"window\.alert",
    ]
    violations = []
    for p in pathlib.Path(frontend_src).rglob("*"):
        if p.suffix in (".js", ".jsx", ".css"):
            txt = p.read_text(encoding="utf-8")
            for pat in forbidden:
                if re.search(pat, txt):
                    violations.append((str(p.relative_to(frontend_src)), pat))

    assert violations == [], f"Phát hiện mẫu bị cấm trên Frontend: {violations}"
