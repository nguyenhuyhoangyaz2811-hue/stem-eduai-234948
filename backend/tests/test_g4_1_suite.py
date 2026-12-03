"""
Bộ kiểm thử tự động G4.1 — Kiểm thử Chức năng, Bảo mật RBAC, Kiểm thử Biên (BVA), ACID & AI
Dự án: STEM-EduAI (Đề tài 125 — Đồ án Cơ sở 2)
Sinh viên: Nguyễn Huy Hoàng | MSSV: 234948 | Lớp: DH23TIN05 | Khoa CNTT, ĐH Nam Cần Thơ
"""

from __future__ import annotations

import os
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@dataclass
class TestCaseSpec:
    __test__ = False
    tc_id: str
    module: str
    category: str
    title: str
    precondition: str
    input_data: str
    steps: str
    expected: str
    note: str
    runner: Callable[[TestClient, Dict[str, str]], Tuple[bool, str]]


class IsolatedTestEnv:
    """Khởi tạo CSDL SQLite tạm từ schema_sqlite.sql, KHÔNG chạm vào stem_eduai.db dev."""

    def __init__(self) -> None:
        self._orig_db_file = core_database.DB_FILE
        self._orig_groq_key = core_config.settings.GROQ_API_KEY
        self._tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_g41_")
        self.temp_db_path = Path(self._tmp_dir.name) / "test_stem_eduai_g41.db"
        self.client: TestClient | None = None
        self.tokens: Dict[str, str] = {}

    def __enter__(self) -> Tuple[TestClient, Dict[str, str]]:
        core_database.DB_FILE = self.temp_db_path
        # Tắt Groq key ngoài mạng để kiểm thử tất định chế độ SCIKIT_FALLBACK (< 3s)
        core_config.settings.GROQ_API_KEY = ""
        core_database.init_sqlite_db()
        self.client = TestClient(app)
        self.client.__enter__()

        # Đăng nhập sẵn 3 vai trò để các TC sau dùng nhanh (vẫn test login riêng ở TC-01..03)
        for role_key, username in [
            ("student", "hs_nhu"),
            ("teacher", "gv_phuc"),
            ("admin", "admin_hoang"),
        ]:
            resp = self.client.post(
                "/api/auth/login", json={"identifier": username, "password": "123456"}
            )
            assert resp.status_code == 200, f"Không đăng nhập được {username}: {resp.text}"
            self.tokens[role_key] = resp.json()["access_token"]

        return self.client, self.tokens

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        if self.client is not None:
            self.client.__exit__(exc_type, exc_val, exc_tb)
        core_database.DB_FILE = self._orig_db_file
        core_config.settings.GROQ_API_KEY = self._orig_groq_key
        try:
            self._tmp_dir.cleanup()
        except Exception:
            pass


def _auth(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# =============================================================================
# NHÓM 1: XÁC THỰC & PHÂN QUYỀN RBAC (FR-01, FR-02) — TC-01 -> TC-13
# =============================================================================

def tc01_login_student(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post("/api/auth/login", json={"identifier": "hs_nhu", "password": "123456"})
    data = r.json()
    ok = (
        r.status_code == 200
        and data.get("token_type") == "bearer"
        and bool(data.get("access_token"))
        and data.get("user", {}).get("role") == "STUDENT"
        and data.get("user", {}).get("username") == "hs_nhu"
    )
    return ok, f"HTTP {r.status_code}; role={data.get('user', {}).get('role')}; token_len={len(data.get('access_token', ''))}"


def tc02_login_teacher_admin(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r_t = client.post("/api/auth/login", json={"identifier": "gv_phuc", "password": "123456"})
    r_a = client.post("/api/auth/login", json={"identifier": "admin_hoang", "password": "123456"})
    role_t = r_t.json().get("user", {}).get("role")
    role_a = r_a.json().get("user", {}).get("role")
    ok = r_t.status_code == 200 and role_t == "TEACHER" and r_a.status_code == 200 and role_a == "ADMIN"
    return ok, f"TEACHER: HTTP {r_t.status_code} ({role_t}); ADMIN: HTTP {r_a.status_code} ({role_a})"


def tc03_login_wrong_password(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post("/api/auth/login", json={"identifier": "hs_nhu", "password": "wrongpassword"})
    ok = r.status_code == 401
    return ok, f"HTTP {r.status_code}; detail='{r.json().get('detail')}'"


def tc04_missing_and_invalid_jwt(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r_miss = client.get("/api/auth/me")
    r_bad = client.get("/api/auth/me", headers={"Authorization": "Bearer invalid.jwt.token"})
    ok = r_miss.status_code == 401 and r_bad.status_code == 401
    return ok, f"Thiếu token: HTTP {r_miss.status_code}; Token sai: HTTP {r_bad.status_code}"


def tc05_register_student_success(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    payload = {
        "username": "hs_test_new",
        "email": "hs_test_new@dnc.edu.vn",
        "password": "password123",
        "full_name": "Nguyễn Văn Kiểm Thử",
        "grade_level": 10,
    }
    r = client.post("/api/auth/register", json=payload)
    data = r.json()
    user = data.get("user", {})
    ok = (
        r.status_code == 201
        and user.get("role") == "STUDENT"
        and user.get("status") == "ACTIVE"
        and user.get("grade_level") == 10
        and bool(data.get("access_token"))
    )
    return ok, f"HTTP {r.status_code}; user_id={user.get('user_id')}, role={user.get('role')}, status={user.get('status')}"


def tc06_register_duplicate_conflict(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r_user = client.post(
        "/api/auth/register",
        json={
            "username": "hs_nhu",
            "email": "unique_email_1@dnc.edu.vn",
            "password": "password123",
            "full_name": "Trùng Username",
            "grade_level": 9,
        },
    )
    r_email = client.post(
        "/api/auth/register",
        json={
            "username": "hs_unique_99",
            "email": "huynhnhu.10a1@gmail.com",
            "password": "password123",
            "full_name": "Trùng Email",
            "grade_level": 9,
        },
    )
    ok = r_user.status_code == 409 and r_email.status_code == 409
    return ok, f"Trùng username: HTTP {r_user.status_code}; Trùng email: HTTP {r_email.status_code}"


def tc07_bva_register_password_length(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r_5 = client.post(
        "/api/auth/register",
        json={
            "username": "hs_pwd5",
            "email": "hs_pwd5@dnc.edu.vn",
            "password": "12345",
            "full_name": "Biên Mật Khẩu 5",
            "grade_level": 10,
        },
    )
    r_6 = client.post(
        "/api/auth/register",
        json={
            "username": "hs_pwd6",
            "email": "hs_pwd6@dnc.edu.vn",
            "password": "123456",
            "full_name": "Biên Mật Khẩu 6",
            "grade_level": 10,
        },
    )
    ok = r_5.status_code == 422 and r_6.status_code == 201
    return ok, f"pass=5 ký tự: HTTP {r_5.status_code}; pass=6 ký tự: HTTP {r_6.status_code}"


def tc08_bva_register_grade_lower(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r_5 = client.post(
        "/api/auth/register",
        json={
            "username": "hs_grade5",
            "email": "hs_grade5@dnc.edu.vn",
            "password": "123456",
            "full_name": "Biên Lớp 5",
            "grade_level": 5,
        },
    )
    r_6 = client.post(
        "/api/auth/register",
        json={
            "username": "hs_grade6",
            "email": "hs_grade6@dnc.edu.vn",
            "password": "123456",
            "full_name": "Biên Lớp 6",
            "grade_level": 6,
        },
    )
    ok = r_5.status_code == 422 and r_6.status_code == 201
    return ok, f"grade=5: HTTP {r_5.status_code}; grade=6: HTTP {r_6.status_code}"


def tc09_bva_register_grade_upper(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r_12 = client.post(
        "/api/auth/register",
        json={
            "username": "hs_grade12",
            "email": "hs_grade12@dnc.edu.vn",
            "password": "123456",
            "full_name": "Biên Lớp 12",
            "grade_level": 12,
        },
    )
    r_13 = client.post(
        "/api/auth/register",
        json={
            "username": "hs_grade13",
            "email": "hs_grade13@dnc.edu.vn",
            "password": "123456",
            "full_name": "Biên Lớp 13",
            "grade_level": 13,
        },
    )
    ok = r_12.status_code == 201 and r_13.status_code == 422
    return ok, f"grade=12: HTTP {r_12.status_code}; grade=13: HTTP {r_13.status_code}"


def tc10_rbac_student_blocked_admin(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    r = client.get("/api/admin/users", headers=_auth(tokens["student"]))
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    ok = r.status_code == 403 and after == before + 1
    return ok, f"HTTP {r.status_code}; audit BLOCK_403: {before}->{after}"


def tc11_rbac_student_blocked_create_lesson(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    r = client.post(
        "/api/lessons",
        headers=_auth(tokens["student"]),
        json={"topic_id": 1, "title": "Bài học trái quyền", "content_md": "# Nội dung test", "duration_min": 20},
    )
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    ok = r.status_code == 403 and after == before + 1
    return ok, f"HTTP {r.status_code}; audit BLOCK_403: {before}->{after}"


def tc12_admin_lock_user_blocks_login(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    # hs_khang là user_id = 5
    r_lock = client.patch(
        "/api/admin/users/5/status",
        headers=_auth(tokens["admin"]),
        json={"status": "LOCKED"},
    )
    r_login = client.post("/api/auth/login", json={"identifier": "hs_khang", "password": "123456"})
    log_row = BaseRepository.fetch_one(
        "SELECT action_type FROM audit_logs WHERE user_id = 5 AND action_type = 'LOGIN_BLOCKED' ORDER BY log_id DESC LIMIT 1"
    )
    # Mở khóa lại để giữ sạch dữ liệu cho các TC phía sau
    r_unlock = client.patch(
        "/api/admin/users/5/status",
        headers=_auth(tokens["admin"]),
        json={"status": "ACTIVE"},
    )
    ok = (
        r_lock.status_code == 200
        and r_login.status_code == 403
        and log_row is not None
        and r_unlock.status_code == 200
    )
    return ok, f"Lock: HTTP {r_lock.status_code}; Login bị chặn: HTTP {r_login.status_code} ({r_login.json().get('detail')}); Log LOGIN_BLOCKED=OK"


def tc13_admin_cannot_self_lock(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    # admin_hoang là user_id = 1
    r = client.patch(
        "/api/admin/users/1/status",
        headers=_auth(tokens["admin"]),
        json={"status": "LOCKED"},
    )
    ok = r.status_code == 400
    return ok, f"HTTP {r.status_code}; detail='{r.json().get('detail')}'"


# =============================================================================
# NHÓM 2: CRUD DANH MỤC STEM & TOÀN VẸN KHÓA NGOẠI (FR-03 -> FR-06) — TC-14 -> TC-21
# =============================================================================

def tc14_list_four_stem_subjects(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.get("/api/subjects")
    subs = r.json()
    codes = [s["code"] for s in subs]
    ok = r.status_code == 200 and codes == ["SCI", "TECH", "ENG", "MATH"]
    return ok, f"HTTP {r.status_code}; codes={codes}; total={len(subs)}"


def tc15_filter_topics_by_subject_and_grade(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.get("/api/subjects/topics/all", params={"subject_id": 1, "grade_level": 10})
    rows = r.json()
    ok = (
        r.status_code == 200
        and len(rows) >= 1
        and all(row["subject_id"] == 1 and row["grade_level"] == 10 for row in rows)
    )
    return ok, f"HTTP {r.status_code}; matched={len(rows)} chủ đề (subject_id=1, grade=10)"


def tc16_search_lessons_by_keyword(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r1 = client.get("/api/lessons", params={"q": "LOGIC"})
    r2 = client.get("/api/lessons", params={"q": "Parabol"})
    rows1 = r1.json()
    rows2 = r2.json()
    ok = (
        r1.status_code == 200
        and len(rows1) >= 1
        and any("logic" in x["title"].lower() for x in rows1)
        and r2.status_code == 200
        and len(rows2) >= 1
        and any("parabol" in x["content_md"].lower() for x in rows2)
    )
    return ok, f"q='LOGIC': HTTP {r1.status_code} ({len(rows1)} bài); q='Parabol': HTTP {r2.status_code} ({len(rows2)} bài)"


def tc17_teacher_crud_topic(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    hdr = _auth(tokens["teacher"])
    r_c = client.post(
        "/api/subjects/2/topics",
        headers=hdr,
        json={
            "title": "Chủ đề Test CRUD G4.1",
            "grade_level": 11,
            "difficulty": "MEDIUM",
            "learning_goal": "Kiểm thử CRUD chủ đề",
            "display_order": 5,
        },
    )
    tid = r_c.json().get("topic_id")
    r_u = client.put(
        f"/api/subjects/topics/{tid}",
        headers=hdr,
        json={
            "title": "Chủ đề Test CRUD G4.1 (Updated)",
            "grade_level": 12,
            "difficulty": "HARD",
            "learning_goal": "Đã cập nhật",
            "display_order": 6,
        },
    )
    r_d = client.delete(f"/api/subjects/topics/{tid}", headers=hdr)
    ok = r_c.status_code == 201 and r_u.status_code == 200 and r_d.status_code == 200 and r_d.json().get("deleted") is True
    return ok, f"Create: {r_c.status_code} (#{tid}); Update: {r_u.status_code}; Delete: {r_d.status_code}"


def tc18_teacher_crud_lesson(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    hdr = _auth(tokens["teacher"])
    r_c = client.post(
        "/api/lessons",
        headers=hdr,
        json={
            "topic_id": 1,
            "title": "Bài học Test CRUD G4.1",
            "content_md": "# Lý thuyết kiểm thử CRUD",
            "duration_min": 25,
            "status": "PUBLISHED",
        },
    )
    lid = r_c.json().get("lesson_id")
    r_u = client.put(
        f"/api/lessons/{lid}",
        headers=hdr,
        json={
            "topic_id": 1,
            "title": "Bài học Test CRUD G4.1 (Updated)",
            "content_md": "# Nội dung đã cập nhật",
            "duration_min": 35,
            "status": "DRAFT",
        },
    )
    r_d = client.delete(f"/api/lessons/{lid}", headers=hdr)
    ok = r_c.status_code == 201 and r_u.status_code == 200 and r_d.status_code == 200 and r_d.json().get("deleted") is True
    return ok, f"Create: {r_c.status_code} (#{lid}); Update: {r_u.status_code}; Delete: {r_d.status_code}"


def tc19_fk_on_delete_restrict_topic(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.delete("/api/subjects/topics/1", headers=_auth(tokens["teacher"]))
    ok = r.status_code == 409
    return ok, f"HTTP {r.status_code}; detail='{r.json().get('detail')}'"


def tc20_bva_lesson_duration_lower(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    hdr = _auth(tokens["teacher"])
    r_0 = client.post(
        "/api/lessons",
        headers=hdr,
        json={"topic_id": 1, "title": "BVA Duration 0", "content_md": "Nội dung BVA 0", "duration_min": 0},
    )
    r_1 = client.post(
        "/api/lessons",
        headers=hdr,
        json={"topic_id": 1, "title": "BVA Duration 1", "content_md": "Nội dung BVA 1", "duration_min": 1},
    )
    if r_1.status_code == 201:
        client.delete(f"/api/lessons/{r_1.json()['lesson_id']}", headers=hdr)
    ok = r_0.status_code == 422 and r_1.status_code == 201
    return ok, f"duration_min=0: HTTP {r_0.status_code}; duration_min=1: HTTP {r_1.status_code}"


def tc21_bva_lesson_duration_upper(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    hdr = _auth(tokens["teacher"])
    r_180 = client.post(
        "/api/lessons",
        headers=hdr,
        json={"topic_id": 1, "title": "BVA Duration 180", "content_md": "Nội dung BVA 180", "duration_min": 180},
    )
    if r_180.status_code == 201:
        client.delete(f"/api/lessons/{r_180.json()['lesson_id']}", headers=hdr)
    r_181 = client.post(
        "/api/lessons",
        headers=hdr,
        json={"topic_id": 1, "title": "BVA Duration 181", "content_md": "Nội dung BVA 181", "duration_min": 181},
    )
    ok = r_180.status_code == 201 and r_181.status_code == 422
    return ok, f"duration_min=180: HTTP {r_180.status_code}; duration_min=181: HTTP {r_181.status_code}"


# =============================================================================
# NHÓM 3: PHÒNG MÔ PHỎNG CANVAS & KIỂM THỬ BIÊN BVA (FR-09) — TC-22 -> TC-28
# =============================================================================

def tc22_bva_sim_valid_min(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post(
        "/api/simulations/interactions",
        headers=_auth(tokens["student"]),
        json={
            "sim_id": 1,
            "params": {"v0": 5, "angle": 0, "g": 1.6},
            "result_metrics": {"range_m": 0.0, "max_height_m": 0.0, "flight_time_s": 0.0},
            "duration_sec": 15,
        },
    )
    ok = r.status_code == 201 and bool(r.json().get("interaction_id"))
    return ok, f"HTTP {r.status_code}; interaction_id={r.json().get('interaction_id')} (v0=5, angle=0, g=1.6)"


def tc23_bva_sim_valid_max(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post(
        "/api/simulations/interactions",
        headers=_auth(tokens["student"]),
        json={
            "sim_id": 1,
            "params": {"v0": 100, "angle": 90, "g": 24.8},
            "result_metrics": {"range_m": 0.0, "max_height_m": 201.61, "flight_time_s": 8.06},
            "duration_sec": 20,
        },
    )
    ok = r.status_code == 201 and bool(r.json().get("interaction_id"))
    return ok, f"HTTP {r.status_code}; interaction_id={r.json().get('interaction_id')} (v0=100, angle=90, g=24.8)"


def tc24_bva_sim_v0_below_min(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post(
        "/api/simulations/interactions",
        headers=_auth(tokens["student"]),
        json={"sim_id": 1, "params": {"v0": 4.9, "angle": 45, "g": 9.8}, "result_metrics": {}, "duration_sec": 10},
    )
    ok = r.status_code == 400 and "BVA" in str(r.json().get("detail", ""))
    return ok, f"HTTP {r.status_code}; detail='{r.json().get('detail')}'"


def tc25_bva_sim_v0_above_max(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post(
        "/api/simulations/interactions",
        headers=_auth(tokens["student"]),
        json={"sim_id": 1, "params": {"v0": 100.1, "angle": 45, "g": 9.8}, "result_metrics": {}, "duration_sec": 10},
    )
    ok = r.status_code == 400 and "BVA" in str(r.json().get("detail", ""))
    return ok, f"HTTP {r.status_code}; detail='{r.json().get('detail')}'"


def tc26_bva_sim_angle_below_min(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post(
        "/api/simulations/interactions",
        headers=_auth(tokens["student"]),
        json={"sim_id": 1, "params": {"v0": 30, "angle": -1, "g": 9.8}, "result_metrics": {}, "duration_sec": 10},
    )
    ok = r.status_code == 400 and "BVA" in str(r.json().get("detail", ""))
    return ok, f"HTTP {r.status_code}; detail='{r.json().get('detail')}'"


def tc27_bva_sim_angle_above_max(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post(
        "/api/simulations/interactions",
        headers=_auth(tokens["student"]),
        json={"sim_id": 1, "params": {"v0": 30, "angle": 91, "g": 9.8}, "result_metrics": {}, "duration_sec": 10},
    )
    ok = r.status_code == 400 and "BVA" in str(r.json().get("detail", ""))
    return ok, f"HTTP {r.status_code}; detail='{r.json().get('detail')}'"


def tc28_bva_sim_gravity_below_min(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post(
        "/api/simulations/interactions",
        headers=_auth(tokens["student"]),
        json={"sim_id": 1, "params": {"v0": 30, "angle": 45, "g": 1.0}, "result_metrics": {}, "duration_sec": 10},
    )
    ok = r.status_code == 400 and "BVA" in str(r.json().get("detail", ""))
    return ok, f"HTTP {r.status_code}; detail='{r.json().get('detail')}'"


# =============================================================================
# NHÓM 4: MASTER-DETAIL, CHẤM ĐIỂM ACID, AI ENGINE & DASHBOARD (FR-07, FR-10->14)
# =============================================================================

def tc29_bva_quiz_pass_score_lower(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    hdr = _auth(tokens["teacher"])
    r_neg = client.post(
        "/api/quizzes",
        headers=hdr,
        json={"lesson_id": 1, "title": "BVA Pass -0.1", "time_limit_min": 15, "pass_score": -0.1, "is_active": 1},
    )
    r_zero = client.post(
        "/api/quizzes",
        headers=hdr,
        json={"lesson_id": 1, "title": "BVA Pass 0.0", "time_limit_min": 15, "pass_score": 0.0, "is_active": 1},
    )
    if r_zero.status_code == 201:
        client.delete(f"/api/quizzes/{r_zero.json()['quiz_id']}", headers=hdr)
    ok = r_neg.status_code == 422 and r_zero.status_code == 201
    return ok, f"pass_score=-0.1: HTTP {r_neg.status_code}; pass_score=0.0: HTTP {r_zero.status_code}"


def tc30_bva_quiz_pass_score_upper(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    hdr = _auth(tokens["teacher"])
    r_10 = client.post(
        "/api/quizzes",
        headers=hdr,
        json={"lesson_id": 1, "title": "BVA Pass 10.0", "time_limit_min": 15, "pass_score": 10.0, "is_active": 1},
    )
    if r_10.status_code == 201:
        client.delete(f"/api/quizzes/{r_10.json()['quiz_id']}", headers=hdr)
    r_over = client.post(
        "/api/quizzes",
        headers=hdr,
        json={"lesson_id": 1, "title": "BVA Pass 10.1", "time_limit_min": 15, "pass_score": 10.1, "is_active": 1},
    )
    ok = r_10.status_code == 201 and r_over.status_code == 422
    return ok, f"pass_score=10.0: HTTP {r_10.status_code}; pass_score=10.1: HTTP {r_over.status_code}"


def tc31_bva_quiz_time_limit_zero(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.post(
        "/api/quizzes",
        headers=_auth(tokens["teacher"]),
        json={"lesson_id": 1, "title": "BVA Time 0", "time_limit_min": 0, "pass_score": 5.0, "is_active": 1},
    )
    ok = r.status_code == 422
    return ok, f"time_limit_min=0: HTTP {r.status_code}"


def tc32_bva_question_weight_and_option(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    hdr = _auth(tokens["teacher"])
    base_q = {
        "content": "Câu hỏi kiểm thử biên trọng số và đáp án?",
        "option_a": "A1",
        "option_b": "B1",
        "option_c": "C1",
        "option_d": "D1",
        "correct_option": "A",
        "difficulty": "MEDIUM",
        "weight": 1.0,
        "explanation": "Lời giải mẫu",
    }
    r_w0 = client.post("/api/quizzes/1/questions", headers=hdr, json={**base_q, "weight": 0})
    r_optE = client.post("/api/quizzes/1/questions", headers=hdr, json={**base_q, "correct_option": "E"})
    ok = r_w0.status_code == 422 and r_optE.status_code == 422
    return ok, f"weight=0: HTTP {r_w0.status_code}; correct_option='E': HTTP {r_optE.status_code}"


def tc33_master_detail_cascade_delete(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    hdr = _auth(tokens["teacher"])
    rq = client.post(
        "/api/quizzes",
        headers=hdr,
        json={"lesson_id": 1, "title": "Đề Master Test CASCADE", "time_limit_min": 10, "pass_score": 5.0, "is_active": 1},
    )
    qid = rq.json()["quiz_id"]
    for idx in range(2):
        client.post(
            f"/api/quizzes/{qid}/questions",
            headers=hdr,
            json={
                "content": f"Câu hỏi Detail CASCADE #{idx+1}?",
                "option_a": "A", "option_b": "B", "option_c": "C", "option_d": "D",
                "correct_option": "A", "difficulty": "EASY", "weight": 1.0, "explanation": "Giải thích",
            },
        )
    before_q = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM questions WHERE quiz_id = ?", (qid,))["c"]
    r_del = client.delete(f"/api/quizzes/{qid}", headers=hdr)
    after_q = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM questions WHERE quiz_id = ?", (qid,))["c"]
    ok = rq.status_code == 201 and before_q == 2 and r_del.status_code == 200 and after_q == 0
    return ok, f"Tạo đề #{qid} ({before_q} câu) -> Xóa Master HTTP {r_del.status_code} -> Còn {after_q} câu Detail (CASCADE)"


def tc34_student_take_quiz_hides_answers(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.get("/api/quizzes/1/take", headers=_auth(tokens["student"]))
    items = r.json()
    leaked = any("correct_option" in q or "explanation" in q for q in items)
    ok = r.status_code == 200 and len(items) == 4 and not leaked
    return ok, f"HTTP {r.status_code}; count={len(items)} câu; leaked_correct_option={leaked}"


def tc35_submit_quiz_acid_and_weighted_score(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    sub_before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM quiz_submissions")["c"]
    ai_before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM ai_recommendations")["c"]
    log_before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='SUBMIT_QUIZ'")["c"]

    # Đề 1: Q1(1.0)=B, Q2(1.0)=C, Q3(1.5)=A, Q4(2.0)=C -> Tổng trọng số 5.5
    # Trả lời đúng Q1(1.0) + Q3(1.5) = 2.5 / 5.5 * 10 = 4.55
    r = client.post(
        "/api/quizzes/submit",
        headers=_auth(tokens["student"]),
        json={"quiz_id": 1, "answers": {"1": "B", "2": "A", "3": "A", "4": "D"}, "time_spent_sec": 210},
    )
    data = r.json()
    sub_after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM quiz_submissions")["c"]
    ai_after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM ai_recommendations")["c"]
    log_after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='SUBMIT_QUIZ'")["c"]

    expected_score = round((2.5 / 5.5) * 10.0, 2)  # 4.55
    ok = (
        r.status_code == 200
        and data.get("score") == expected_score
        and data.get("correct_count") == 2
        and sub_after == sub_before + 1
        and ai_after == ai_before + 1
        and log_after == log_before + 1
    )
    return ok, (
        f"HTTP {r.status_code}; score={data.get('score')} (expected {expected_score}); "
        f"ACID +1: sub({sub_before}->{sub_after}), ai({ai_before}->{ai_after}), log({log_before}->{log_after})"
    )


def tc36_ai_competency_needs_support_fallback(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    # Đúng Q1+Q2 = 2.0/5.5*10 = 3.64 (< 5.0 -> NEEDS_SUPPORT)
    r = client.post(
        "/api/quizzes/submit",
        headers=_auth(tokens["student"]),
        json={"quiz_id": 1, "answers": {"1": "B", "2": "C", "3": "B", "4": "A"}, "time_spent_sec": 300},
    )
    data = r.json()
    ai = data.get("ai_recommendation", {})
    ok = (
        r.status_code == 200
        and data.get("score") == 3.64
        and ai.get("competency_level") == "NEEDS_SUPPORT"
        and ai.get("ai_source") == "SCIKIT_FALLBACK"
        and len(ai.get("recommended_items", [])) >= 1
    )
    return ok, f"HTTP {r.status_code}; score={data.get('score')}; level={ai.get('competency_level')}; source={ai.get('ai_source')}"


def tc37_ai_competency_average_and_good(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    # AVERAGE: Q1(1.0)+Q4(2.0) = 3.0/5.5*10 = 5.45
    r_avg = client.post(
        "/api/quizzes/submit",
        headers=_auth(tokens["student"]),
        json={"quiz_id": 1, "answers": {"1": "B", "2": "A", "3": "B", "4": "C"}, "time_spent_sec": 260},
    )
    # GOOD: Q1(1.0)+Q2(1.0)+Q4(2.0) = 4.0/5.5*10 = 7.27
    r_good = client.post(
        "/api/quizzes/submit",
        headers=_auth(tokens["student"]),
        json={"quiz_id": 1, "answers": {"1": "B", "2": "C", "3": "B", "4": "C"}, "time_spent_sec": 240},
    )
    d_avg, d_good = r_avg.json(), r_good.json()
    lvl_avg = d_avg.get("ai_recommendation", {}).get("competency_level")
    lvl_good = d_good.get("ai_recommendation", {}).get("competency_level")
    ok = (
        r_avg.status_code == 200 and d_avg.get("score") == 5.45 and lvl_avg == "AVERAGE"
        and r_good.status_code == 200 and d_good.get("score") == 7.27 and lvl_good == "GOOD"
    )
    return ok, f"5.45->{lvl_avg}; 7.27->{lvl_good}"


def tc38_ai_competency_excellent(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    # EXCELLENT: Đúng cả 4 câu = 5.5/5.5*10 = 10.0
    r = client.post(
        "/api/quizzes/submit",
        headers=_auth(tokens["student"]),
        json={"quiz_id": 1, "answers": {"1": "B", "2": "C", "3": "A", "4": "C"}, "time_spent_sec": 180},
    )
    data = r.json()
    ai = data.get("ai_recommendation", {})
    ok = (
        r.status_code == 200
        and data.get("score") == 10.0
        and data.get("passed") is True
        and ai.get("competency_level") == "EXCELLENT"
    )
    return ok, f"HTTP {r.status_code}; score={data.get('score')}; passed={data.get('passed')}; level={ai.get('competency_level')}"


def tc39_bva_ai_rating_stars(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    # Lấy rec_id gần nhất của hs_nhu (user_id=4)
    recs = client.get("/api/ai/recommendations/me", headers=_auth(tokens["student"])).json()
    rec_id = recs[0]["rec_id"]
    hdr = _auth(tokens["student"])
    r0 = client.patch(f"/api/ai/recommendations/{rec_id}/rate", headers=hdr, json={"user_rating": 0})
    r1 = client.patch(f"/api/ai/recommendations/{rec_id}/rate", headers=hdr, json={"user_rating": 1})
    r5 = client.patch(f"/api/ai/recommendations/{rec_id}/rate", headers=hdr, json={"user_rating": 5})
    r6 = client.patch(f"/api/ai/recommendations/{rec_id}/rate", headers=hdr, json={"user_rating": 6})
    ok = r0.status_code == 422 and r1.status_code == 200 and r5.status_code == 200 and r6.status_code == 422
    return ok, f"rec#{rec_id}: 0★={r0.status_code}, 1★={r1.status_code}, 5★={r5.status_code}, 6★={r6.status_code}"


def tc40_dashboard_analytics_payload(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    r = client.get("/api/dashboard/analytics", headers=_auth(tokens["teacher"]))
    data = r.json()
    required_keys = {"kpis", "by_subject", "competency_distribution", "student_reports", "recent_submissions"}
    r_filt = client.get(
        "/api/dashboard/analytics",
        headers=_auth(tokens["teacher"]),
        params={"subject_id": 1, "grade_level": 8},
    )
    ok = (
        r.status_code == 200
        and required_keys.issubset(set(data.keys()))
        and len(data["by_subject"]) == 4
        and len(data["competency_distribution"]) == 4
        and r_filt.status_code == 200
    )
    return ok, (
        f"HTTP {r.status_code}; keys={len(data)}; subjects={len(data['by_subject'])}; "
        f"avg_score={data['kpis']['average_score']}; filter(SCI,L8)=HTTP {r_filt.status_code}"
    )


def tc41_export_csv_utf8_bom_and_audit(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='EXPORT_CSV'")["c"]
    r = client.get("/api/dashboard/export-csv", headers=_auth(tokens["teacher"]))
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='EXPORT_CSV'")["c"]
    has_bom = r.content.startswith(b"\xef\xbb\xbf")
    text = r.content.decode("utf-8-sig")
    has_vn_header = "Họ tên Học sinh" in text and "Mức năng lực AI" in text
    ok = r.status_code == 200 and has_bom and has_vn_header and after == before + 1
    return ok, f"HTTP {r.status_code}; UTF-8 BOM={has_bom}; VN_header={has_vn_header}; bytes={len(r.content)}; log={before}->{after}"


def tc42_admin_backup_11_tables_and_audit(client: TestClient, tokens: Dict[str, str]) -> Tuple[bool, str]:
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BACKUP_DB'")["c"]
    r = client.get("/api/admin/backup", headers=_auth(tokens["admin"]))
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BACKUP_DB'")["c"]
    payload = r.json()
    tables = list(payload.get("table_counts", {}).keys())
    users_list = payload.get("data", {}).get("users", [])
    no_pwd_leak = all("password_hash" not in u for u in users_list)
    ok = r.status_code == 200 and len(tables) == 11 and no_pwd_leak and after == before + 1
    return ok, f"HTTP {r.status_code}; tables={len(tables)}/11; no_password_hash={no_pwd_leak}; log BACKUP_DB={before}->{after}"


# =============================================================================
# DANH MỤC 42 TEST CASE CHUẨN G4.1
# =============================================================================

TEST_CASE_SPECS: List[TestCaseSpec] = [
    # Nhóm 1: Auth & RBAC (13 TC)
    TestCaseSpec(
        "TC-01", "Xác thực & RBAC (FR-01)", "Chức năng",
        "Đăng nhập thành công vai trò Học sinh (STUDENT)",
        "Tài khoản hs_nhu tồn tại ở trạng thái ACTIVE, mật khẩu bcrypt = 123456",
        'identifier="hs_nhu", password="123456"',
        "Gửi POST /api/auth/login với thông tin hợp lệ của học sinh",
        "HTTP 200, trả access_token (Bearer) và user.role = 'STUDENT'",
        "Kiểm chứng nâng cấp bcrypt thật cho seed data",
        tc01_login_student,
    ),
    TestCaseSpec(
        "TC-02", "Xác thực & RBAC (FR-01)", "Chức năng",
        "Đăng nhập thành công vai trò Giáo viên (TEACHER) & Quản trị (ADMIN)",
        "Tài khoản gv_phuc và admin_hoang ở trạng thái ACTIVE",
        'gv_phuc/123456 và admin_hoang/123456',
        "Gửi POST /api/auth/login lần lượt cho Giáo viên và Quản trị viên",
        "Cả 2 trả HTTP 200, đúng vai trò TEACHER và ADMIN",
        "Xác nhận đầy đủ 3 vai trò RBAC đăng nhập ổn định",
        tc02_login_teacher_admin,
    ),
    TestCaseSpec(
        "TC-03", "Xác thực & RBAC (FR-01)", "Bảo mật RBAC",
        "Từ chối đăng nhập khi sai mật khẩu",
        "Tài khoản hs_nhu đã tồn tại",
        'identifier="hs_nhu", password="wrongpassword"',
        "Gửi POST /api/auth/login với mật khẩu sai",
        "HTTP 401 Unauthorized, không cấp phát JWT token",
        "Chống đăng nhập trái phép (NFR-02)",
        tc03_login_wrong_password,
    ),
    TestCaseSpec(
        "TC-04", "Xác thực & RBAC (FR-01)", "Bảo mật RBAC",
        "Chặn truy cập API bảo vệ khi thiếu hoặc sai JWT Token",
        "Endpoint GET /api/auth/me yêu cầu Bearer Token",
        "1) Không gửi Header Authorization; 2) Bearer invalid.jwt.token",
        "Gọi GET /api/auth/me trong cả 2 trường hợp",
        "Cả 2 trường hợp đều trả HTTP 401 Unauthorized",
        "Xác thực middleware HTTPBearer & PyJWT",
        tc04_missing_and_invalid_jwt,
    ),
    TestCaseSpec(
        "TC-05", "Xác thực & RBAC (FR-01)", "Chức năng",
        "Đăng ký tài khoản Học sinh mới thành công",
        "Username và email chưa tồn tại trong CSDL",
        'username="hs_test_new", email="hs_test_new@dnc.edu.vn", grade_level=10',
        "Gửi POST /api/auth/register với dữ liệu hợp lệ",
        "HTTP 201 Created, tự gán role='STUDENT', status='ACTIVE', cấp JWT",
        "Mật khẩu được băm bcrypt trước khi lưu",
        tc05_register_student_success,
    ),
    TestCaseSpec(
        "TC-06", "Xác thực & RBAC (FR-01)", "Chức năng",
        "Từ chối đăng ký khi trùng username hoặc email",
        "hs_nhu và huynhnhu.10a1@gmail.com đã tồn tại",
        "1) Trùng username='hs_nhu'; 2) Trùng email='huynhnhu.10a1@gmail.com'",
        "Gửi POST /api/auth/register với dữ liệu trùng ràng buộc UNIQUE",
        "Cả 2 trả HTTP 409 Conflict, không chèn bản ghi trùng",
        "Đảm bảo ràng buộc UNIQUE trên bảng users",
        tc06_register_duplicate_conflict,
    ),
    TestCaseSpec(
        "TC-07", "Xác thực & RBAC (FR-01)", "Kiểm thử biên BVA",
        "Kiểm thử biên độ dài mật khẩu đăng ký (5 vs 6 ký tự)",
        "Schema RegisterRequest yêu cầu min_length = 6",
        'Case 1: password="12345" (5); Case 2: password="123456" (6)',
        "Gửi POST /api/auth/register tại giá trị biên dưới -1 và biên hợp lệ",
        "5 ký tự -> HTTP 422; 6 ký tự -> HTTP 201 Created",
        "Biên dưới độ dài mật khẩu (BVA)",
        tc07_bva_register_password_length,
    ),
    TestCaseSpec(
        "TC-08", "Xác thực & RBAC (FR-01)", "Kiểm thử biên BVA",
        "Kiểm thử biên dưới khối lớp grade_level (5 vs 6)",
        "CSDL & Schema quy định grade_level thuộc [6, 12]",
        "Case 1: grade_level=5; Case 2: grade_level=6",
        "Gửi POST /api/auth/register với grade_level=5 và grade_level=6",
        "grade_level=5 -> HTTP 422; grade_level=6 -> HTTP 201 Created",
        "Biên dưới khối lớp THCS (BVA)",
        tc08_bva_register_grade_lower,
    ),
    TestCaseSpec(
        "TC-09", "Xác thực & RBAC (FR-01)", "Kiểm thử biên BVA",
        "Kiểm thử biên trên khối lớp grade_level (12 vs 13)",
        "CSDL & Schema quy định grade_level thuộc [6, 12]",
        "Case 1: grade_level=12; Case 2: grade_level=13",
        "Gửi POST /api/auth/register với grade_level=12 và grade_level=13",
        "grade_level=12 -> HTTP 201 Created; grade_level=13 -> HTTP 422",
        "Biên trên khối lớp THPT (BVA)",
        tc09_bva_register_grade_upper,
    ),
    TestCaseSpec(
        "TC-10", "Xác thực & RBAC (FR-02)", "Bảo mật RBAC",
        "Chặn STUDENT truy cập API quản trị /api/admin/users và ghi audit_logs",
        "Đã đăng nhập tài khoản STUDENT (hs_nhu)",
        "GET /api/admin/users kèm Bearer token của STUDENT",
        "Gửi request và kiểm tra số bản ghi BLOCK_403 trong audit_logs",
        "HTTP 403 Forbidden và bảng audit_logs tăng thêm 1 dòng BLOCK_403",
        "Kiểm soát truy cập RBAC & ghi vết FR-14",
        tc10_rbac_student_blocked_admin,
    ),
    TestCaseSpec(
        "TC-11", "Xác thực & RBAC (FR-02)", "Bảo mật RBAC",
        "Chặn STUDENT gọi POST /api/lessons tạo bài học trái quyền",
        "Đã đăng nhập tài khoản STUDENT (hs_nhu)",
        "POST /api/lessons kèm Bearer token của STUDENT",
        "Gửi yêu cầu tạo bài học mới bằng quyền học sinh",
        "HTTP 403 Forbidden và ghi vết BLOCK_403 vào audit_logs",
        "Chỉ TEACHER/ADMIN được phép soạn học liệu",
        tc11_rbac_student_blocked_create_lesson,
    ),
    TestCaseSpec(
        "TC-12", "Xác thực & RBAC (FR-02)", "Bảo mật RBAC",
        "ADMIN khóa tài khoản hs_khang -> chặn đăng nhập 403 LOCKED",
        "Đăng nhập ADMIN (admin_hoang); hs_khang (user_id=5) đang ACTIVE",
        'PATCH /api/admin/users/5/status {"status":"LOCKED"} -> POST /api/auth/login',
        "ADMIN khóa hs_khang -> thử đăng nhập lại hs_khang -> kiểm tra log -> mở khóa lại",
        "Khóa HTTP 200; đăng nhập lại bị chặn HTTP 403 LOCKED và ghi LOGIN_BLOCKED",
        "Bảo vệ hệ thống khỏi tài khoản bị vô hiệu hóa",
        tc12_admin_lock_user_blocks_login,
    ),
    TestCaseSpec(
        "TC-13", "Xác thực & RBAC (FR-02)", "Bảo mật RBAC",
        "Ngăn ADMIN tự khóa chính tài khoản quản trị đang đăng nhập",
        "Đang đăng nhập bằng admin_hoang (user_id=1)",
        'PATCH /api/admin/users/1/status {"status":"LOCKED"}',
        "ADMIN gửi yêu cầu khóa chính user_id của mình",
        "HTTP 400 Bad Request, từ chối tự khóa",
        "Tránh tình trạng khóa chết hệ thống (lockout)",
        tc13_admin_cannot_self_lock,
    ),

    # Nhóm 2: CRUD Danh mục STEM & Toàn vẹn khóa ngoại (8 TC)
    TestCaseSpec(
        "TC-14", "Danh mục STEM (FR-03)", "Chức năng",
        "Truy vấn đầy đủ 4 phân môn S–T–E–M kèm thống kê đếm",
        "CSDL đã nạp dữ liệu mẫu 4 phân môn STEM",
        "GET /api/subjects",
        "Gửi yêu cầu lấy danh sách phân môn STEM",
        "HTTP 200, trả đủ 4 mã ['SCI', 'TECH', 'ENG', 'MATH'] kèm topic_count, lesson_count",
        "Kiểm tra truy vấn con đếm chủ đề & bài học",
        tc14_list_four_stem_subjects,
    ),
    TestCaseSpec(
        "TC-15", "Danh mục STEM (FR-04)", "Chức năng",
        "Lọc danh sách chủ đề theo phân môn và khối lớp",
        "Bảng topics có chủ đề môn Khoa học (subject_id=1) lớp 10",
        "GET /api/subjects/topics/all?subject_id=1&grade_level=10",
        "Gọi API lọc chủ đề kết hợp 2 tiêu chí",
        "HTTP 200, tất cả bản ghi trả về đều có subject_id=1 và grade_level=10",
        "Truy vấn tham số hóa chống SQLi",
        tc15_filter_topics_by_subject_and_grade,
    ),
    TestCaseSpec(
        "TC-16", "Bài học STEM (FR-05)", "Chức năng",
        "Tìm kiếm bài học theo từ khóa không phân biệt hoa thường (title & content_md)",
        "Bài 3 có tiêu đề chứa 'logic'; Bài 4 có nội dung Markdown chứa 'Parabol'",
        "GET /api/lessons?q=LOGIC và GET /api/lessons?q=Parabol",
        "Gửi yêu cầu tìm kiếm bài học theo tiêu đề (LOGIC) và theo nội dung (Parabol)",
        "Cả 2 trả HTTP 200, khớp đúng bài học ở cả tiêu đề và nội dung Markdown",
        "Đã tối ưu bổ sung tìm kiếm trên l.content_md ở G4.1",
        tc16_search_lessons_by_keyword,
    ),
    TestCaseSpec(
        "TC-17", "Danh mục STEM (FR-04)", "Chức năng",
        "TEACHER thực hiện trọn vẹn CRUD Chủ đề (Thêm -> Sửa -> Xóa)",
        "Đã đăng nhập tài khoản TEACHER (gv_phuc)",
        "POST /api/subjects/2/topics -> PUT -> DELETE chủ đề vừa tạo",
        "Tạo chủ đề mới, cập nhật tiêu đề/lớp/độ khó, sau đó xóa chủ đề trống",
        "Tạo 201, Sửa 200, Xóa 200 (deleted=true)",
        "Kiểm chứng toàn vòng đời CRUD bảng topics",
        tc17_teacher_crud_topic,
    ),
    TestCaseSpec(
        "TC-18", "Bài học STEM (FR-05)", "Chức năng",
        "TEACHER thực hiện trọn vẹn CRUD Bài học (Thêm -> Sửa -> Xóa)",
        "Đã đăng nhập tài khoản TEACHER (gv_phuc)",
        "POST /api/lessons -> PUT -> DELETE bài học vừa tạo",
        "Soạn bài học Markdown mới, cập nhật trạng thái DRAFT, sau đó xóa",
        "Tạo 201, Sửa 200, Xóa 200 (deleted=true)",
        "Kiểm chứng toàn vòng đời CRUD bảng lessons",
        tc18_teacher_crud_lesson,
    ),
    TestCaseSpec(
        "TC-19", "Danh mục STEM (FR-04)", "Chức năng",
        "Kiểm tra ràng buộc toàn vẹn ON DELETE RESTRICT khi xóa chủ đề đang có bài học",
        "Chủ đề #1 đang có Bài học #1 tham chiếu khóa ngoại",
        "DELETE /api/subjects/topics/1 (quyền TEACHER)",
        "Gửi yêu cầu xóa chủ đề #1 đang được tham chiếu",
        "HTTP 409 Conflict, từ chối xóa để bảo vệ toàn vẹn tham chiếu 3NF",
        "Xác nhận PRAGMA foreign_keys = ON hoạt động thật",
        tc19_fk_on_delete_restrict_topic,
    ),
    TestCaseSpec(
        "TC-20", "Bài học STEM (FR-05)", "Kiểm thử biên BVA",
        "Kiểm thử biên dưới thời lượng bài học duration_min (0 vs 1 phút)",
        "Schema LessonCreate quy định 0 < duration_min <= 180",
        "Case 1: duration_min=0; Case 2: duration_min=1",
        "Gửi POST /api/lessons tại giá trị biên dưới 0 và 1",
        "duration_min=0 -> HTTP 422; duration_min=1 -> HTTP 201 Created",
        "Kiểm thử biên dưới thời lượng học (BVA)",
        tc20_bva_lesson_duration_lower,
    ),
    TestCaseSpec(
        "TC-21", "Bài học STEM (FR-05)", "Kiểm thử biên BVA",
        "Kiểm thử biên trên thời lượng bài học duration_min (180 vs 181 phút)",
        "Schema LessonCreate quy định 0 < duration_min <= 180",
        "Case 1: duration_min=180; Case 2: duration_min=181",
        "Gửi POST /api/lessons tại giá trị biên trên 180 và 181",
        "duration_min=180 -> HTTP 201 Created; duration_min=181 -> HTTP 422",
        "Kiểm thử biên trên thời lượng học (BVA)",
        tc21_bva_lesson_duration_upper,
    ),

    # Nhóm 3: Phòng Mô phỏng Canvas & BVA (7 TC)
    TestCaseSpec(
        "TC-22", "Phòng Mô phỏng Canvas (FR-09)", "Kiểm thử biên BVA",
        "Lưu tương tác mô phỏng Ném xiên tại biên dưới hợp lệ (v0=5, angle=0, g=1.6)",
        "Phòng mô phỏng #1 có biên v0∈[5,100], angle∈[0,90], g∈[1.6,24.8]",
        'sim_id=1, params={"v0":5, "angle":0, "g":1.6}',
        "STUDENT gửi POST /api/simulations/interactions với bộ tham số biên dưới",
        "HTTP 201 Created, lưu bản ghi vào bảng sim_interactions",
        "Biên dưới hợp lệ (Min Boundary)",
        tc22_bva_sim_valid_min,
    ),
    TestCaseSpec(
        "TC-23", "Phòng Mô phỏng Canvas (FR-09)", "Kiểm thử biên BVA",
        "Lưu tương tác mô phỏng Ném xiên tại biên trên hợp lệ (v0=100, angle=90, g=24.8)",
        "Phòng mô phỏng #1 có biên v0∈[5,100], angle∈[0,90], g∈[1.6,24.8]",
        'sim_id=1, params={"v0":100, "angle":90, "g":24.8}',
        "STUDENT gửi POST /api/simulations/interactions với bộ tham số biên trên",
        "HTTP 201 Created, lưu bản ghi vào bảng sim_interactions",
        "Biên trên hợp lệ (Max Boundary)",
        tc23_bva_sim_valid_max,
    ),
    TestCaseSpec(
        "TC-24", "Phòng Mô phỏng Canvas (FR-09)", "Kiểm thử biên BVA",
        "Chặn tham số vận tốc v0 nhỏ hơn biên dưới (v0 = 4.9)",
        "Ngưỡng biên dưới của v0 là 5.0 m/s",
        'sim_id=1, params={"v0":4.9, "angle":45, "g":9.8}',
        "STUDENT gửi POST /api/simulations/interactions với v0=4.9",
        "HTTP 400 Bad Request kèm thông báo vi phạm giá trị biên (BVA)",
        "BVA Min - 0.1 cho vận tốc đầu",
        tc24_bva_sim_v0_below_min,
    ),
    TestCaseSpec(
        "TC-25", "Phòng Mô phỏng Canvas (FR-09)", "Kiểm thử biên BVA",
        "Chặn tham số vận tốc v0 vượt quá biên trên (v0 = 100.1)",
        "Ngưỡng biên trên của v0 là 100.0 m/s",
        'sim_id=1, params={"v0":100.1, "angle":45, "g":9.8}',
        "STUDENT gửi POST /api/simulations/interactions với v0=100.1",
        "HTTP 400 Bad Request kèm thông báo vi phạm giá trị biên (BVA)",
        "BVA Max + 0.1 cho vận tốc đầu",
        tc25_bva_sim_v0_above_max,
    ),
    TestCaseSpec(
        "TC-26", "Phòng Mô phỏng Canvas (FR-09)", "Kiểm thử biên BVA",
        "Chặn tham số góc ném âm vượt biên dưới (angle = -1)",
        "Ngưỡng biên dưới của angle là 0°",
        'sim_id=1, params={"v0":30, "angle":-1, "g":9.8}',
        "STUDENT gửi POST /api/simulations/interactions với angle=-1",
        "HTTP 400 Bad Request kèm thông báo vi phạm giá trị biên (BVA)",
        "BVA Min - 1 cho góc ném alpha",
        tc26_bva_sim_angle_below_min,
    ),
    TestCaseSpec(
        "TC-27", "Phòng Mô phỏng Canvas (FR-09)", "Kiểm thử biên BVA",
        "Chặn tham số góc ném vượt biên trên (angle = 91)",
        "Ngưỡng biên trên của angle là 90°",
        'sim_id=1, params={"v0":30, "angle":91, "g":9.8}',
        "STUDENT gửi POST /api/simulations/interactions với angle=91",
        "HTTP 400 Bad Request kèm thông báo vi phạm giá trị biên (BVA)",
        "BVA Max + 1 cho góc ném alpha",
        tc27_bva_sim_angle_above_max,
    ),
    TestCaseSpec(
        "TC-28", "Phòng Mô phỏng Canvas (FR-09)", "Kiểm thử biên BVA",
        "Chặn tham số gia tốc trọng trường nhỏ hơn biên dưới (g = 1.0)",
        "Ngưỡng biên dưới của g là 1.6 m/s² (Mặt Trăng)",
        'sim_id=1, params={"v0":30, "angle":45, "g":1.0}',
        "STUDENT gửi POST /api/simulations/interactions với g=1.0",
        "HTTP 400 Bad Request kèm thông báo vi phạm giá trị biên (BVA)",
        "BVA dưới ngưỡng vật lý trọng trường",
        tc28_bva_sim_gravity_below_min,
    ),

    # Nhóm 4: Master-Detail, ACID, AI & Dashboard (14 TC)
    TestCaseSpec(
        "TC-29", "Master–Detail Đề thi (FR-07)", "Kiểm thử biên BVA",
        "Kiểm thử biên dưới điểm đạt đề thi pass_score (-0.1 vs 0.0)",
        "Schema QuizCreate quy định pass_score thuộc [0.0, 10.0]",
        "Case 1: pass_score=-0.1; Case 2: pass_score=0.0",
        "TEACHER gọi POST /api/quizzes tại biên -0.1 và 0.0",
        "pass_score=-0.1 -> HTTP 422; pass_score=0.0 -> HTTP 201 Created",
        "Biên dưới thang điểm 10 (BVA)",
        tc29_bva_quiz_pass_score_lower,
    ),
    TestCaseSpec(
        "TC-30", "Master–Detail Đề thi (FR-07)", "Kiểm thử biên BVA",
        "Kiểm thử biên trên điểm đạt đề thi pass_score (10.0 vs 10.1)",
        "Schema QuizCreate quy định pass_score thuộc [0.0, 10.0]",
        "Case 1: pass_score=10.0; Case 2: pass_score=10.1",
        "TEACHER gọi POST /api/quizzes tại biên 10.0 và 10.1",
        "pass_score=10.0 -> HTTP 201 Created; pass_score=10.1 -> HTTP 422",
        "Biên trên thang điểm 10 (BVA)",
        tc30_bva_quiz_pass_score_upper,
    ),
    TestCaseSpec(
        "TC-31", "Master–Detail Đề thi (FR-07)", "Kiểm thử biên BVA",
        "Chặn tạo Đề thi khi thời lượng làm bài time_limit_min = 0",
        "Schema QuizCreate yêu cầu time_limit_min > 0",
        "lesson_id=1, time_limit_min=0, pass_score=5.0",
        "TEACHER gọi POST /api/quizzes với time_limit_min=0",
        "HTTP 422 Unprocessable Entity",
        "Ngăn lỗi chia cho 0 khi tính time_ratio",
        tc31_bva_quiz_time_limit_zero,
    ),
    TestCaseSpec(
        "TC-32", "Master–Detail Đề thi (FR-07)", "Kiểm thử biên BVA",
        "Chặn thêm Câu hỏi khi weight = 0 hoặc correct_option = 'E'",
        "Schema QuestionCreate yêu cầu weight > 0 và correct_option ∈ {A,B,C,D}",
        'Case 1: weight=0; Case 2: correct_option="E"',
        "TEACHER gọi POST /api/quizzes/1/questions với 2 bộ dữ liệu vi phạm biên/miền",
        "Cả 2 trường hợp đều trả HTTP 422 Unprocessable Entity",
        "Bảo vệ công thức tính điểm trọng số",
        tc32_bva_question_weight_and_option,
    ),
    TestCaseSpec(
        "TC-33", "Master–Detail Đề thi (FR-07)", "Chức năng",
        "Xóa Đề thi Master tự động xóa CASCADE toàn bộ Câu hỏi Detail",
        "TEACHER tạo đề Master mới kèm 2 câu hỏi Detail",
        "DELETE /api/quizzes/{quiz_id}",
        "Kiểm đếm câu hỏi trước khi xóa (2) -> Xóa Master -> Kiểm đếm lại câu hỏi",
        "HTTP 200, toàn bộ câu hỏi Detail của đề bị xóa sạch (còn 0 bản ghi)",
        "Xác nhận ràng buộc ON DELETE CASCADE chuẩn 3NF",
        tc33_master_detail_cascade_delete,
    ),
    TestCaseSpec(
        "TC-34", "Chấm điểm & AI (FR-10)", "Bảo mật RBAC",
        "Học sinh lấy đề làm bài (/take) KHÔNG bị lộ đáp án đúng",
        "Đề #1 có 4 câu hỏi; đăng nhập STUDENT",
        "GET /api/quizzes/1/take",
        "STUDENT tải đề thi và kiểm tra cấu trúc JSON từng câu hỏi",
        "HTTP 200, đủ 4 câu hỏi và KHÔNG chứa trường correct_option hay explanation",
        "Chống gian lận xem đáp án qua DevTools Network",
        tc34_student_take_quiz_hides_answers,
    ),
    TestCaseSpec(
        "TC-35", "Chấm điểm & AI (FR-10, FR-11)", "ACID & AI",
        "Nộp bài chấm điểm trọng số chính xác & giao dịch ACID đồng thời 3 bảng",
        "Đề #1 có trọng số [1.0, 1.0, 1.5, 2.0] (tổng 5.5)",
        'quiz_id=1, answers={"1":"B","2":"A","3":"A","4":"D"} (đúng Q1+Q3 = 2.5/5.5)',
        "STUDENT gọi POST /api/quizzes/submit và đối chiếu biến động 3 bảng CSDL",
        "HTTP 200, điểm = 4.55/10; tăng +1 đồng thời ở quiz_submissions, ai_recommendations, audit_logs",
        "Đảm bảo tính nguyên tử ACID khi chấm bài",
        tc35_submit_quiz_acid_and_weighted_score,
    ),
    TestCaseSpec(
        "TC-36", "Chấm điểm & AI (FR-11)", "ACID & AI",
        "Phân loại AI mức NEEDS_SUPPORT (< 5.0) & kích hoạt chế độ SCIKIT_FALLBACK",
        "GROQ_API_KEY rỗng -> kiểm chứng cơ chế dự phòng NFR-06",
        'quiz_id=1, answers đúng Q1+Q2 -> điểm = 3.64/10',
        "STUDENT nộp bài đạt 3.64/10 và kiểm tra thẻ ai_recommendation trả về",
        "HTTP 200, competency_level='NEEDS_SUPPORT', ai_source='SCIKIT_FALLBACK', có danh sách gợi ý",
        "Đảm bảo hệ thống luôn sẵn sàng khi không có Groq API",
        tc36_ai_competency_needs_support_fallback,
    ),
    TestCaseSpec(
        "TC-37", "Chấm điểm & AI (FR-11)", "ACID & AI",
        "Phân loại AI chính xác ở 2 ngưỡng biên AVERAGE (5.0–6.49) và GOOD (6.5–7.99)",
        "Đề #1 tổng trọng số 5.5",
        "Case 1: đúng Q1+Q4 (5.45/10); Case 2: đúng Q1+Q2+Q4 (7.27/10)",
        "STUDENT nộp 2 lượt bài tương ứng 5.45 và 7.27 điểm",
        "5.45 -> AVERAGE; 7.27 -> GOOD (đúng chuẩn phân mức SRS FR-11)",
        "Kiểm chứng Scikit-learn DecisionTree + ràng buộc biên điểm",
        tc37_ai_competency_average_and_good,
    ),
    TestCaseSpec(
        "TC-38", "Chấm điểm & AI (FR-11)", "ACID & AI",
        "Phân loại AI chính xác ở ngưỡng EXCELLENT (>= 8.0 điểm)",
        "Đề #1 pass_score = 5.0",
        'quiz_id=1, answers={"1":"B","2":"C","3":"A","4":"C"} (10.0/10)',
        "STUDENT nộp bài đúng 100% câu hỏi",
        "HTTP 200, score=10.0, passed=true, competency_level='EXCELLENT'",
        "Kiểm chứng mức năng lực cao nhất",
        tc38_ai_competency_excellent,
    ),
    TestCaseSpec(
        "TC-39", "Chấm điểm & AI (FR-11)", "Kiểm thử biên BVA",
        "Kiểm thử biên đánh giá sao AI user_rating (0, 1, 5, 6 sao)",
        "STUDENT đã có bản ghi gợi ý AI trong ai_recommendations",
        "user_rating lần lượt = 0, 1, 5, 6",
        "Gửi PATCH /api/ai/recommendations/{rec_id}/rate với 4 giá trị biên",
        "0 -> 422; 1 -> 200; 5 -> 200; 6 -> 422",
        "Kiểm thử biên đầy đủ cho thang đánh giá 1–5 sao",
        tc39_bva_ai_rating_stars,
    ),
    TestCaseSpec(
        "TC-40", "Dashboard & Báo cáo (FR-12)", "Chức năng",
        "Truy vấn Dashboard Analytics trả đủ 5 khối dữ liệu & hỗ trợ lọc",
        "Đăng nhập quyền TEACHER",
        "GET /api/dashboard/analytics và lọc ?subject_id=1&grade_level=8",
        "Gọi API Dashboard không lọc và có lọc theo phân môn/khối lớp",
        "HTTP 200, đủ kpis, by_subject (4 môn), competency_distribution (4 mức), student_reports, recent_submissions",
        "Phục vụ biểu đồ Recharts Bar & Donut trên UI-05",
        tc40_dashboard_analytics_payload,
    ),
    TestCaseSpec(
        "TC-41", "Dashboard & Báo cáo (FR-13)", "Chức năng",
        "Xuất báo cáo CSV chuẩn UTF-8 BOM tiếng Việt & ghi nhật ký EXPORT_CSV",
        "Đăng nhập quyền TEACHER",
        "GET /api/dashboard/export-csv",
        "Tải file CSV và kiểm tra 3 byte đầu UTF-8 BOM, tiêu đề tiếng Việt, audit_logs",
        "HTTP 200, bắt đầu bằng \\xef\\xbb\\xbf, có cột tiếng Việt có dấu, tăng +1 log EXPORT_CSV",
        "Mở trực tiếp bằng Microsoft Excel không lỗi font",
        tc41_export_csv_utf8_bom_and_audit,
    ),
    TestCaseSpec(
        "TC-42", "Quản trị & Sao lưu (FR-14)", "Chức năng",
        "Sao lưu CSDL JSON đầy đủ 11 bảng 3NF, ẩn password_hash & ghi log BACKUP_DB",
        "Đăng nhập quyền ADMIN (admin_hoang)",
        "GET /api/admin/backup",
        "Gọi API sao lưu CSDL và kiểm tra số bảng, tính bảo mật trường users, audit_logs",
        "HTTP 200, đủ 11 bảng 3NF, không lộ password_hash, tăng +1 log BACKUP_DB",
        "Đáp ứng yêu cầu sao lưu & truy vết hệ thống",
        tc42_admin_backup_11_tables_and_audit,
    ),
]


def run_all_test_cases() -> List[Dict]:
    """Chạy tuần tự toàn bộ 42 Test Case trên 1 CSDL SQLite tạm sạch và thu thập kết quả chi tiết."""
    results: List[Dict] = []
    with IsolatedTestEnv() as (client, tokens):
        for idx, spec in enumerate(TEST_CASE_SPECS, start=1):
            t0 = time.perf_counter()
            try:
                passed, actual = spec.runner(client, tokens)
            except Exception as exc:
                passed = False
                actual = f"EXCEPTION: {type(exc).__name__}: {exc}"
            elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
            results.append({
                "stt": idx,
                "tc_id": spec.tc_id,
                "module": spec.module,
                "category": spec.category,
                "title": spec.title,
                "precondition": spec.precondition,
                "input_data": spec.input_data,
                "steps": spec.steps,
                "expected": spec.expected,
                "actual": actual,
                "duration_ms": elapsed_ms,
                "status": "PASS" if passed else "FAIL",
                "note": spec.note,
            })
    return results


# =============================================================================
# PYTEST FIXTURE & TEST PARAMETRIZATION (42 TEST FUNCTIONS)
# =============================================================================

@pytest.fixture(scope="module")
def g41_env():
    with IsolatedTestEnv() as (client, tokens):
        yield client, tokens


@pytest.mark.parametrize("spec", TEST_CASE_SPECS, ids=[s.tc_id for s in TEST_CASE_SPECS])
def test_g4_1_case(spec: TestCaseSpec, g41_env):
    client, tokens = g41_env
    passed, actual = spec.runner(client, tokens)
    assert passed, f"[{spec.tc_id}] {spec.title} FAILED -> Actual: {actual}"
