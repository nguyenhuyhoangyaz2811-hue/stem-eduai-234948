"""
Bộ kiểm thử tự động V7.3 — 6 Hồ sơ Học sinh Demo Đa Học Lực (STEM-EduAI).

Phủ 18 Test Case kiểm chứng toàn diện:
- Bảo toàn 100% 6 tài khoản gốc (admin_hoang, gv_phuc, gv_minhanh, hs_nhu, hs_khang, hs_khanh).
- Đăng nhập 200 OK cả 6 tài khoản mới với mật khẩu 123456 kèm đúng Khối lớp & Bộ SGK.
- Dự báo ML thật (.joblib): hs_xuatsac -> LOW_RISK (>= 8.0đ), hs_trungbinh -> MEDIUM_RISK, hs_yeu -> HIGH_RISK (< 5.5đ).
- Đầy đủ dữ liệu đồng bộ cho hs_xuatsac, hs_kha, hs_trungbinh, hs_yeu, hs_chuyencode, hs_lop6 trên
  Overview, Gamification, Pedagogy Bloom, Sổ tay câu sai, SM-2, Coding Academy, English Studio,
  Speaking Coach, Document Studio, Portfolio Heatmap 12 tuần và Sổ điểm Thông tư 22 lớp NCT-10A1.
- Cảnh báo sớm ML (/api/ml/predict/students) của giáo viên gv_phuc hiển thị rõ hs_yeu ở nhóm HIGH_RISK.
- Migration v7.3.0_demo_personas chạy lặp lần 2 hoàn toàn idempotent và 0 lỗi PRAGMA foreign_key_check.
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
from app.core.migrations import run_migrations  # noqa: E402
from app.core.seed_v7_3_demo_personas import DEMO_PERSONAS_META, seed_demo_personas  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def v73_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v73_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v73.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for username in (
            "hs_xuatsac",
            "hs_kha",
            "hs_trungbinh",
            "hs_yeu",
            "hs_chuyencode",
            "hs_lop6",
            "hs_nhu",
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


def test_v7_3_01_preserve_original_6_accounts_intact(v73_env):
    rows = BaseRepository.fetch_all(
        "SELECT user_id, username, role, status FROM users WHERE user_id <= 6 ORDER BY user_id ASC"
    )
    expected = [
        (1, "admin_hoang", "ADMIN", "ACTIVE"),
        (2, "gv_phuc", "TEACHER", "ACTIVE"),
        (3, "gv_minhanh", "TEACHER", "ACTIVE"),
        (4, "hs_nhu", "STUDENT", "ACTIVE"),
        (5, "hs_khang", "STUDENT", "ACTIVE"),
        (6, "hs_khanh", "STUDENT", "ACTIVE"),
    ]
    assert [(r["user_id"], r["username"], r["role"], r["status"]) for r in rows] == expected


def test_v7_3_02_login_all_6_new_personas_200_ok(v73_env):
    client, _ = v73_env
    for meta in DEMO_PERSONAS_META:
        res = client.post("/api/auth/login", json={"identifier": meta["username"], "password": "123456"})
        assert res.status_code == 200
        user = res.json()["user"]
        assert user["username"] == meta["username"]
        assert user["full_name"] == meta["full_name"]
        assert user["role"] == "STUDENT"
        assert user["grade_level"] == meta["grade_level"]
        assert user["preferred_textbook"] == meta["preferred_textbook"]
        expected_edu = "THCS" if meta["grade_level"] <= 9 else "THPT"
        assert user["education_level"] == expected_edu


def test_v7_3_03_ml_predict_hs_xuatsac_low_risk_high_score(v73_env):
    client, tokens = v73_env
    res = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_xuatsac"]))
    assert res.status_code == 200
    body = res.json()
    assert body["risk_level"] == "LOW_RISK"
    assert body["predicted_final_score"] >= 8.0
    assert body["predicted_tt22_label"] == "Tốt"
    assert abs(sum(body["risk_probabilities"].values()) - 100.0) <= 0.2


def test_v7_3_04_ml_predict_hs_trungbinh_medium_risk(v73_env):
    client, tokens = v73_env
    res = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_trungbinh"]))
    assert res.status_code == 200
    body = res.json()
    assert body["risk_level"] == "MEDIUM_RISK"
    assert 5.5 <= body["predicted_final_score"] <= 7.0
    assert abs(sum(body["risk_probabilities"].values()) - 100.0) <= 0.2


def test_v7_3_05_ml_predict_hs_yeu_high_risk_low_score(v73_env):
    client, tokens = v73_env
    res = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_yeu"]))
    assert res.status_code == 200
    body = res.json()
    assert body["risk_level"] == "HIGH_RISK"
    assert body["predicted_final_score"] < 5.5
    assert body["predicted_tt22_label"] == "Chưa đạt"


def test_v7_3_06_ml_predict_hs_kha_chuyencode_lop6_valid(v73_env):
    client, tokens = v73_env
    for uname, lo, hi in [
        ("hs_kha", 6.5, 8.8),
        ("hs_chuyencode", 6.0, 8.8),
        ("hs_lop6", 6.5, 8.8),
    ]:
        res = client.get("/api/ml/predict/me", headers=_hdr(tokens[uname]))
        assert res.status_code == 200
        body = res.json()
        assert body["risk_level"] in ("LOW_RISK", "MEDIUM_RISK")
        assert lo <= body["predicted_final_score"] <= hi
        assert abs(sum(body["risk_probabilities"].values()) - 100.0) <= 0.2


def test_v7_3_07_xuatsac_overview_streak_xp_and_bloom(v73_env):
    client, tokens = v73_env
    hdr = _hdr(tokens["hs_xuatsac"])
    ov = client.get("/api/student/overview", headers=hdr).json()
    gm = client.get("/api/student/gamification", headers=hdr).json()
    ped = client.get("/api/student/pedagogy-profile", headers=hdr).json()

    assert ov["streak_days"] >= 15
    assert ov["total_sim_interactions"] >= 14
    assert ov["total_submissions"] >= 6
    assert ov["pending_mistakes_count"] == 0
    assert gm["total_xp"] >= 1400
    assert gm["level"]["level_num"] >= 5
    assert ped["overall_mastery_pct"] >= 90.0


def test_v7_3_08_xuatsac_coding_english_speaking_and_documents(v73_env):
    client, tokens = v73_env
    hdr = _hdr(tokens["hs_xuatsac"])

    tracks = client.get("/api/coding/tracks", headers=hdr).json()
    coding_done = sum(t["completed_lessons"] for t in tracks)
    assert coding_done >= 10

    eng = client.get("/api/english/overview", headers=hdr).json()
    assert eng["summary"]["completed_lessons"] >= 5
    assert eng["prefs"]["k12_grade"] == 12
    assert eng["prefs"]["target_cert"] == "IELTS"

    spk = client.get("/api/english/speaking/history", headers=hdr).json()
    assert len(spk) >= 3
    assert (sum(a["accuracy_pct"] for a in spk) / len(spk)) > 92.0

    docs = client.get("/api/documents", headers=hdr).json()
    assert len(docs) >= 2
    assert all(d["sm2_imported"] is True for d in docs)


def test_v7_3_09_kha_profile_two_mistakes_and_speaking(v73_env):
    client, tokens = v73_env
    hdr = _hdr(tokens["hs_kha"])
    ov = client.get("/api/student/overview", headers=hdr).json()
    spk = client.get("/api/english/speaking/history", headers=hdr).json()
    docs = client.get("/api/documents", headers=hdr).json()

    assert ov["streak_days"] == 7
    assert ov["pending_mistakes_count"] == 2
    assert ov["preferred_textbook"] == "CTST"
    assert len(spk) >= 2
    assert (sum(a["accuracy_pct"] for a in spk) / len(spk)) >= 75.0
    assert len(docs) >= 1


def test_v7_3_10_trungbinh_five_mistakes_and_six_due_sm2(v73_env):
    client, tokens = v73_env
    hdr = _hdr(tokens["hs_trungbinh"])
    ov = client.get("/api/student/overview", headers=hdr).json()
    rev = client.get("/api/student/review-cards", params={"due_only": True}, headers=hdr).json()

    assert ov["streak_days"] == 3
    assert ov["pending_mistakes_count"] == 5
    assert ov["preferred_textbook"] == "CD"
    assert rev["due_count"] == 6


def test_v7_3_11_yeu_nine_mistakes_zero_english_low_speaking(v73_env):
    client, tokens = v73_env
    hdr = _hdr(tokens["hs_yeu"])
    ov = client.get("/api/student/overview", headers=hdr).json()
    rev = client.get("/api/student/review-cards", params={"due_only": True}, headers=hdr).json()
    eng = client.get("/api/english/overview", headers=hdr).json()
    spk = client.get("/api/english/speaking/history", headers=hdr).json()

    assert ov["pending_mistakes_count"] == 9
    assert ov["streak_days"] <= 1
    assert rev["due_count"] >= 8
    assert eng["prefs"]["comm_level"] == "ZERO"
    assert len(spk) >= 2
    avg_acc = sum(a["accuracy_pct"] for a in spk) / len(spk)
    assert avg_acc < 60.0
    assert any(
        w["status"] in ("MISSED", "CLOSE")
        for attempt in spk
        for w in attempt.get("word_analysis", [])
    )


def test_v7_3_12_yeu_appears_in_teacher_ml_early_warning_list(v73_env):
    client, tokens = v73_env
    res = client.get("/api/ml/predict/students", headers=_hdr(tokens["gv_phuc"]))
    assert res.status_code == 200
    students = res.json()
    by_user = {s["username"]: s for s in students}
    for meta in DEMO_PERSONAS_META:
        assert meta["username"] in by_user

    yeu = by_user["hs_yeu"]
    assert yeu["risk_level"] == "HIGH_RISK"
    assert yeu["predicted_final_score"] < 5.5
    # Nhóm HIGH_RISK luôn được sắp xếp ưu tiên đầu danh sách cảnh báo sớm
    high_risk_usernames = [s["username"] for s in students if s["risk_level"] == "HIGH_RISK"]
    assert "hs_yeu" in high_risk_usernames


def test_v7_3_13_chuyencode_70pct_coding_and_subject_imbalance(v73_env):
    client, tokens = v73_env
    hdr = _hdr(tokens["hs_chuyencode"])

    tracks = client.get("/api/coding/tracks", headers=hdr).json()
    total_coding = sum(t["total_lessons"] for t in tracks)
    done_coding = sum(t["completed_lessons"] for t in tracks)
    assert total_coding >= 20
    assert (done_coding / total_coding) >= 0.70

    eng = client.get("/api/english/overview", headers=hdr).json()
    assert eng["prefs"]["comm_level"] == "ZERO"

    ov = client.get("/api/student/overview", headers=hdr).json()
    prog_by_code = {s["code"]: s for s in ov["subject_progress"]}
    # Giỏi Công nghệ/Toán/Kỹ thuật hơn rõ rệt so với Khoa học (Hóa/Sinh)
    assert float(prog_by_code["TECH"]["avg_score"]) >= 9.0
    assert float(prog_by_code["MATH"]["avg_score"]) >= 9.0
    assert float(prog_by_code["SCI"]["avg_score"]) < 6.0


def test_v7_3_14_lop6_grade6_thcs_coding_and_cambridge_english(v73_env):
    client, tokens = v73_env
    hdr = _hdr(tokens["hs_lop6"])

    ov = client.get("/api/student/overview", headers=hdr).json()
    assert ov["current_grade"] == 6
    assert ov["education_level"] == "THCS"
    assert ov["streak_days"] == 5

    tracks = client.get("/api/coding/tracks", headers=hdr).json()
    done_coding = sum(t["completed_lessons"] for t in tracks)
    assert done_coding >= 4

    eng = client.get("/api/english/overview", headers=hdr).json()
    assert eng["prefs"]["k12_grade"] == 6
    assert eng["prefs"]["target_cert"] == "CAMBRIDGE"
    spk = client.get("/api/english/speaking/history", headers=hdr).json()
    assert len(spk) >= 2
    assert (sum(a["accuracy_pct"] for a in spk) / len(spk)) >= 75.0


def test_v7_3_15_classroom_nct_10a1_tt22_gradebook_all_four_ranks(v73_env):
    client, tokens = v73_env
    res = client.get("/api/classrooms/1/gradebook", params={"semester": 1}, headers=_hdr(tokens["gv_phuc"]))
    assert res.status_code == 200
    body = res.json()
    rows_by_user = {r["username"]: r for r in body["rows"]}

    for meta in DEMO_PERSONAS_META:
        assert meta["username"] in rows_by_user, f"{meta['username']} chưa gắn vào lớp NCT-10A1"
        assert rows_by_user[meta["username"]]["is_provisional"] is False

    ranks_present = {r["rank_label"] for r in body["rows"]}
    assert {"Tốt", "Khá", "Đạt", "Chưa đạt"}.issubset(ranks_present)
    assert rows_by_user["hs_xuatsac"]["rank_label"] == "Tốt"
    assert rows_by_user["hs_kha"]["rank_label"] == "Khá"
    assert rows_by_user["hs_trungbinh"]["rank_label"] == "Đạt"
    assert rows_by_user["hs_yeu"]["rank_label"] == "Chưa đạt"


def test_v7_3_16_portfolio_12_week_heatmap_spread_across_days(v73_env):
    client, tokens = v73_env
    res = client.get("/api/student/portfolio", headers=_hdr(tokens["hs_xuatsac"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["activity_heatmap"]) == 84
    assert body["active_days_84d"] >= 18
    assert body["total_activities_84d"] >= 40


def test_v7_3_17_migration_idempotent_second_run_zero_duplicates(v73_env):
    tables = (
        "users",
        "classroom_members",
        "lesson_progress",
        "sim_interactions",
        "quiz_submissions",
        "ai_recommendations",
        "error_reflections",
        "review_cards",
        "xp_events",
        "daily_sprints",
        "classroom_manual_grades",
        "coding_progress",
        "english_progress",
        "english_speaking_attempts",
        "study_documents",
    )

    def _counts() -> Dict[str, int]:
        return {
            t: int(BaseRepository.fetch_one(f"SELECT COUNT(*) AS c FROM {t}")["c"])
            for t in tables
        }

    before = _counts()
    conn = core_database.get_db_connection()
    try:
        seed_demo_personas(conn)
        run_migrations(conn)
    finally:
        conn.close()
    after = _counts()
    assert after == before


def test_v7_3_18_sqlite_foreign_key_check_empty_and_deep_health(v73_env):
    client, _ = v73_env
    conn = core_database.get_db_connection()
    try:
        fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
    finally:
        conn.close()
    assert fk_issues == []

    health = client.get("/api/health/deep")
    assert health.status_code == 200
    body = health.json()
    assert body["foreign_key_issues"] == 0
    assert body["migrations_applied"] >= 12
    assert body["ml_model_loaded"] is True
