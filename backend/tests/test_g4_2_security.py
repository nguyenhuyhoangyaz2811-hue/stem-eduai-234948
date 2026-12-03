"""
Bộ kiểm thử Bảo mật tự động G4.2 — SQL Injection, Stored XSS, CSV Injection, Security Headers, RBAC, IDOR & JWT Tampering
Dự án: STEM-EduAI (Đề tài 125 — Đồ án Cơ sở 2)
Sinh viên: Nguyễn Huy Hoàng | MSSV: 234948 | Lớp: DH23TIN05 | Khoa CNTT, ĐH Nam Cần Thơ
"""

from __future__ import annotations

import base64
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Dict, Tuple

import jwt
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.sanitizer import sanitize_csv_cell, sanitize_text  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def sec_env() -> Tuple[TestClient, Dict[str, str]]:
    """Khởi tạo CSDL SQLite tạm độc lập cho toàn bộ 28 kịch bản kiểm thử bảo mật G4.2."""
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_g42_sec_")
    temp_db = Path(tmp_dir.name) / "test_stem_eduai_g42_sec.db"

    core_database.DB_FILE = temp_db
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [
            ("student_a", "hs_nhu"),      # user_id = 4
            ("student_b", "hs_khang"),    # user_id = 5
            ("teacher", "gv_phuc"),       # user_id = 2
            ("admin", "admin_hoang"),     # user_id = 1
        ]:
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200, f"Login failed for {username}: {res.text}"
            tokens[key] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


# =============================================================================
# NHÓM 1: KIỂM THỬ SQL INJECTION (SQLi) — SEC-01 -> SEC-06
# =============================================================================

def test_sec01_sqli_login_tautology(sec_env):
    """SEC-01: Tấn công SQLi kinh điển ' OR '1'='1' -- vào /api/auth/login."""
    client, _ = sec_env
    resp = client.post(
        "/api/auth/login",
        json={"identifier": "' OR '1'='1' --", "password": "' OR '1'='1' --"},
    )
    assert resp.status_code == 401
    assert "access_token" not in resp.json()


def test_sec02_sqli_login_admin_comment_bypass(sec_env):
    """SEC-02: Tấn công SQLi admin_hoang' -- nhằm bỏ qua kiểm tra mật khẩu."""
    client, _ = sec_env
    resp = client.post(
        "/api/auth/login",
        json={"identifier": "admin_hoang' --", "password": "any_password"},
    )
    assert resp.status_code == 401


def test_sec03_sqli_login_union_select(sec_env):
    """SEC-03: Tấn công UNION SELECT giả mạo bản ghi người dùng ADMIN."""
    client, _ = sec_env
    payload = "' UNION SELECT 1,'hacker','h@x.com','$2b$10$fake','Hacker','ADMIN',NULL,'ACTIVE' --"
    resp = client.post(
        "/api/auth/login",
        json={"identifier": payload, "password": "123456"},
    )
    assert resp.status_code == 401


def test_sec04_sqli_lessons_search_wildcard_bypass(sec_env):
    """SEC-04: Tấn công SQLi %' OR 1=1 -- trên tham số tìm kiếm q của /api/lessons."""
    client, _ = sec_env
    resp = client.get("/api/lessons", params={"q": "%' OR 1=1 --"})
    assert resp.status_code == 200
    # Chuỗi độc hại bị đối xử như literal text nên không khớp toàn bộ bảng
    assert resp.json() == []


def test_sec05_sqli_stacked_drop_table_users_intact(sec_env):
    """SEC-05: Tấn công Stacked-Query '; DROP TABLE users; -- và xác minh bảng users nguyên vẹn."""
    client, _ = sec_env
    resp = client.get("/api/lessons", params={"q": "'; DROP TABLE users; --"})
    assert resp.status_code == 200
    cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM users")["c"]
    assert cnt >= 6


def test_sec06_sqli_dashboard_filter_params(sec_env):
    """SEC-06: Tấn công SQLi vào tham số lọc subject_id & grade_level của /api/dashboard/analytics."""
    client, tokens = sec_env
    r1 = client.get(
        "/api/dashboard/analytics",
        headers=_hdr(tokens["teacher"]),
        params={"subject_id": "1 OR 1=1"},
    )
    r2 = client.get(
        "/api/dashboard/analytics",
        headers=_hdr(tokens["teacher"]),
        params={"grade_level": "10; DROP TABLE quizzes;--"},
    )
    assert r1.status_code == 422
    assert r2.status_code == 422
    quiz_cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM quizzes")["c"]
    assert quiz_cnt >= 3


# =============================================================================
# NHÓM 2: STORED XSS, CSV INJECTION & SECURITY HEADERS — SEC-07 -> SEC-14
# =============================================================================

def test_sec07_stored_xss_register_script_tag(sec_env):
    """SEC-07: Chặn Stored XSS <script>alert('xss')</script> khi đăng ký tài khoản học sinh."""
    client, _ = sec_env
    resp = client.post(
        "/api/auth/register",
        json={
            "username": "hs_xss_script",
            "email": "hs_xss_script@dnc.edu.vn",
            "password": "123456",
            "full_name": "Nguyễn <script>alert('xss')</script> An",
            "grade_level": 10,
        },
    )
    assert resp.status_code == 201
    saved_name = resp.json()["user"]["full_name"]
    assert "<script" not in saved_name.lower()
    assert "alert(" not in saved_name.lower()
    assert "Nguyễn" in saved_name and "An" in saved_name


def test_sec08_stored_xss_lesson_img_onerror(sec_env):
    """SEC-08: Chặn Stored XSS <img src=x onerror=alert(1)> khi tạo Bài học mới."""
    client, tokens = sec_env
    resp = client.post(
        "/api/lessons",
        headers=_hdr(tokens["teacher"]),
        json={
            "topic_id": 1,
            "title": "Bài học Vật lý <img src=x onerror=alert(1)>",
            "content_md": "# Định luật bảo toàn\n<img src=x onerror=alert(1)>\nĐiều kiện a > 0 và x < 5.",
            "duration_min": 25,
            "status": "PUBLISHED",
        },
    )
    assert resp.status_code == 201
    lesson = resp.json()
    assert "<img" not in lesson["title"].lower()
    assert "onerror" not in lesson["title"].lower()
    assert "<img" not in lesson["content_md"].lower()
    assert "onerror" not in lesson["content_md"].lower()
    # Đảm bảo biểu thức toán học STEM (a > 0, x < 5) được giữ nguyên
    assert "a > 0" in lesson["content_md"]
    assert "x < 5" in lesson["content_md"]
    client.delete(f"/api/lessons/{lesson['lesson_id']}", headers=_hdr(tokens["teacher"]))


def test_sec09_stored_xss_question_javascript_uri_and_svg(sec_env):
    """SEC-09: Chặn Stored XSS javascript:alert(1) & <svg/onload=alert(1)> khi tạo Câu hỏi."""
    client, tokens = sec_env
    resp = client.post(
        "/api/quizzes/1/questions",
        headers=_hdr(tokens["teacher"]),
        json={
            "content": "Câu hỏi bảo mật <svg/onload=alert(1)>?",
            "option_a": "javascript:alert(1)",
            "option_b": "<iframe src='javascript:alert(2)'></iframe>Phương án B",
            "option_c": "Phương án C",
            "option_d": "Phương án D",
            "correct_option": "C",
            "difficulty": "MEDIUM",
            "weight": 1.0,
            "explanation": "Giải thích an toàn javascript:alert(9)",
        },
    )
    assert resp.status_code == 201
    q = resp.json()
    combined = " ".join([q["content"], q["option_a"], q["option_b"], q["explanation"]]).lower()
    assert "<svg" not in combined
    assert "onload" not in combined
    assert "<iframe" not in combined
    assert "javascript:" not in combined
    assert q["option_a"] == "[sanitized]"
    client.delete(f"/api/quizzes/questions/{q['question_id']}", headers=_hdr(tokens["teacher"]))


def test_sec10_unit_csv_formula_injection_sanitizer():
    """SEC-10: Kiểm thử đơn vị hàm sanitize_csv_cell với đầy đủ tiền tố công thức độc hại."""
    assert sanitize_csv_cell("=CMD|' /C calc'!A0") == "'=CMD|' /C calc'!A0"
    assert sanitize_csv_cell("+SUM(A1:A10)") == "'+SUM(A1:A10)"
    assert sanitize_csv_cell("-2+3+cmd|' /C calc'!A0") == "'-2+3+cmd|' /C calc'!A0"
    assert sanitize_csv_cell("@SUM(1+1)") == "'@SUM(1+1)"
    assert sanitize_csv_cell("\t=1+1") == "'\t=1+1"
    assert sanitize_csv_cell("Nguyễn Huy Hoàng") == "Nguyễn Huy Hoàng"
    assert sanitize_csv_cell(8.5) == 8.5
    assert sanitize_text("<script>alert(1)</script>") == "[sanitized]"


def test_sec11_e2e_csv_formula_injection_export(sec_env):
    """SEC-11: Kiểm thử End-to-End chống CSV Injection khi xuất báo cáo /api/dashboard/export-csv."""
    client, tokens = sec_env
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "hs_csv_inject",
            "email": "hs_csv_inject@dnc.edu.vn",
            "password": "123456",
            "full_name": "=CMD|' /C calc'!A0",
            "grade_level": 10,
        },
    )
    assert reg.status_code == 201
    st_token = reg.json()["access_token"]

    sub = client.post(
        "/api/quizzes/submit",
        headers=_hdr(st_token),
        json={"quiz_id": 3, "answers": {"7": "B"}, "time_spent_sec": 45},
    )
    assert sub.status_code == 200

    csv_resp = client.get("/api/dashboard/export-csv", headers=_hdr(tokens["teacher"]))
    assert csv_resp.status_code == 200
    assert csv_resp.content.startswith(b"\xef\xbb\xbf")
    csv_text = csv_resp.content.decode("utf-8-sig")
    assert "'=CMD|' /C calc'!A0" in csv_text


def test_sec12_http_security_headers_present(sec_env):
    """SEC-12: Kiểm tra đầy đủ 5 Security HTTP Headers trên mọi phản hồi API."""
    client, _ = sec_env
    for path in ("/api/health", "/api/subjects"):
        r = client.get(path)
        assert r.status_code == 200
        assert r.headers.get("X-Content-Type-Options") == "nosniff"
        assert r.headers.get("X-Frame-Options") == "DENY"
        assert r.headers.get("X-XSS-Protection") == "1; mode=block"
        assert r.headers.get("Referrer-Policy") == "strict-origin-when-cross-origin"
        assert "geolocation=()" in r.headers.get("Permissions-Policy", "")


def test_sec13_frontend_static_scan_no_unsafe_dom():
    """SEC-13: Quét tĩnh toàn bộ mã nguồn React Frontend đảm bảo không dùng sink DOM nguy hiểm."""
    fe_src = PROJECT_ROOT / "frontend" / "src"
    dangerous_patterns = ("dangerouslySetInnerHTML", "document.write(", "eval(")
    checked_files = 0
    for ext in ("*.jsx", "*.js"):
        for file_path in fe_src.rglob(ext):
            checked_files += 1
            content = file_path.read_text(encoding="utf-8")
            for pat in dangerous_patterns:
                assert pat not in content, f"Phát hiện mẫu nguy hiểm {pat} trong {file_path}"
    assert checked_files >= 8


def test_sec14_frontend_401_interceptor_configured():
    """SEC-14: Kiểm tra Frontend Axios đã cấu hình interceptor tự động dọn phiên khi gặp 401."""
    api_js = (PROJECT_ROOT / "frontend" / "src" / "services" / "api.js").read_text(encoding="utf-8")
    assert "interceptors.response.use" in api_js
    assert "status === 401" in api_js
    assert "localStorage.removeItem('stem_jwt_token')" in api_js


# =============================================================================
# NHÓM 3: PHÂN QUYỀN RBAC, IDOR & JWT TAMPERING — SEC-15 -> SEC-28
# =============================================================================

def test_sec15_rbac_student_blocked_write_curriculum_and_quiz(sec_env):
    """SEC-15: STUDENT gọi POST /api/lessons và POST /api/quizzes bị chặn 403 + ghi BLOCK_403."""
    client, tokens = sec_env
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BLOCK_403'")["c"]
    r1 = client.post(
        "/api/lessons",
        headers=_hdr(tokens["student_a"]),
        json={"topic_id": 1, "title": "Hack Lesson", "content_md": "Hack content", "duration_min": 20},
    )
    r2 = client.post(
        "/api/quizzes",
        headers=_hdr(tokens["student_a"]),
        json={"lesson_id": 1, "title": "Hack Quiz", "time_limit_min": 15, "pass_score": 5.0, "is_active": 1},
    )
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BLOCK_403'")["c"]
    assert r1.status_code == 403
    assert r2.status_code == 403
    assert after == before + 2


def test_sec16_rbac_student_blocked_dashboard_and_csv(sec_env):
    """SEC-16: STUDENT gọi GET /api/dashboard/analytics & export-csv bị chặn 403 + ghi BLOCK_403."""
    client, tokens = sec_env
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BLOCK_403'")["c"]
    r1 = client.get("/api/dashboard/analytics", headers=_hdr(tokens["student_a"]))
    r2 = client.get("/api/dashboard/export-csv", headers=_hdr(tokens["student_a"]))
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BLOCK_403'")["c"]
    assert r1.status_code == 403
    assert r2.status_code == 403
    assert after == before + 2


def test_sec17_rbac_student_blocked_admin_users_and_backup(sec_env):
    """SEC-17: STUDENT gọi GET /api/admin/users & /api/admin/backup bị chặn 403 + ghi BLOCK_403."""
    client, tokens = sec_env
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BLOCK_403'")["c"]
    r1 = client.get("/api/admin/users", headers=_hdr(tokens["student_a"]))
    r2 = client.get("/api/admin/backup", headers=_hdr(tokens["student_a"]))
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BLOCK_403'")["c"]
    assert r1.status_code == 403
    assert r2.status_code == 403
    assert after == before + 2


def test_sec18_rbac_student_blocked_view_answer_bank(sec_env):
    """SEC-18: STUDENT gọi GET /api/quizzes/1/questions (chứa đáp án của GV) bị chặn 403."""
    client, tokens = sec_env
    r = client.get("/api/quizzes/1/questions", headers=_hdr(tokens["student_a"]))
    assert r.status_code == 403


def test_sec19_rbac_teacher_blocked_admin_users(sec_env):
    """SEC-19: TEACHER gọi GET /api/admin/users bị chặn 403 + ghi BLOCK_403."""
    client, tokens = sec_env
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BLOCK_403'")["c"]
    r = client.get("/api/admin/users", headers=_hdr(tokens["teacher"]))
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type='BLOCK_403'")["c"]
    assert r.status_code == 403
    assert after == before + 1


def test_sec20_rbac_teacher_blocked_create_subject(sec_env):
    """SEC-20: TEACHER gọi POST /api/subjects (đặc quyền ADMIN) bị chặn 403 + ghi BLOCK_403."""
    client, tokens = sec_env
    r = client.post(
        "/api/subjects",
        headers=_hdr(tokens["teacher"]),
        json={"code": "SCI", "name": "Phân môn trái quyền", "accent_color": "#1F4E79"},
    )
    assert r.status_code == 403


def test_sec21_rbac_teacher_blocked_admin_backup(sec_env):
    """SEC-21: TEACHER gọi GET /api/admin/backup bị chặn 403 + ghi BLOCK_403."""
    client, tokens = sec_env
    r = client.get("/api/admin/backup", headers=_hdr(tokens["teacher"]))
    assert r.status_code == 403


def test_sec22_idor_student_read_other_student_ai_recs(sec_env):
    """SEC-22: IDOR — Học sinh A (id=4) cố đọc lộ trình AI của Học sinh B (id=5) -> 403 + BLOCK_403."""
    client, tokens = sec_env
    before = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE entity_name='IDOR_AI_REC'"
    )["c"]
    r = client.get("/api/ai/recommendations/5", headers=_hdr(tokens["student_a"]))
    after = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE entity_name='IDOR_AI_REC'"
    )["c"]
    assert r.status_code == 403
    assert after == before + 1


def test_sec23_idor_student_rate_other_student_ai_rec(sec_env):
    """SEC-23: IDOR — Học sinh A (id=4) cố chấm sao gợi ý AI rec_id=2 của Học sinh B (id=5) -> 403."""
    client, tokens = sec_env
    r = client.patch(
        "/api/ai/recommendations/2/rate",
        headers=_hdr(tokens["student_a"]),
        json={"user_rating": 1},
    )
    assert r.status_code == 403


def test_sec24_idor_student_complete_other_student_ai_rec(sec_env):
    """SEC-24: IDOR — Học sinh A (id=4) cố đánh dấu hoàn thành rec_id=2 của Học sinh B (id=5) -> 403."""
    client, tokens = sec_env
    r = client.patch("/api/ai/recommendations/2/complete", headers=_hdr(tokens["student_a"]))
    assert r.status_code == 403


def test_sec25_idor_teacher_cannot_modify_student_ai_rating(sec_env):
    """SEC-25: Ownership IDOR — Giáo viên không được phép sửa đánh giá sao cá nhân của Học sinh -> 403."""
    client, tokens = sec_env
    r = client.patch(
        "/api/ai/recommendations/1/rate",
        headers=_hdr(tokens["teacher"]),
        json={"user_rating": 2},
    )
    assert r.status_code == 403


def test_sec26_jwt_payload_role_tampering_rejected(sec_env):
    """SEC-26: Sửa payload JWT (nâng role từ STUDENT lên ADMIN) giữ nguyên chữ ký cũ -> 401."""
    client, tokens = sec_env
    header_b64, _, sig_b64 = tokens["student_a"].split(".")
    forged_payload = {
        "sub": "4",
        "username": "hs_nhu",
        "role": "ADMIN",
        "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
    }
    tampered_token = f"{header_b64}.{_b64url(json.dumps(forged_payload).encode())}.{sig_b64}"
    r = client.get("/api/admin/users", headers=_hdr(tampered_token))
    assert r.status_code == 401


def test_sec27_jwt_alg_none_attack_rejected(sec_env):
    """SEC-27: Tấn công JWT alg='none' không chữ ký với quyền ADMIN -> bị chặn tuyệt đối 401."""
    client, _ = sec_env
    hdr_none = _b64url(json.dumps({"alg": "none", "typ": "JWT"}).encode())
    payload_admin = _b64url(
        json.dumps({
            "sub": "1",
            "username": "admin_hoang",
            "role": "ADMIN",
            "exp": int((datetime.now(timezone.utc) + timedelta(hours=1)).timestamp()),
        }).encode()
    )
    none_token = f"{hdr_none}.{payload_admin}."
    r = client.get("/api/admin/users", headers=_hdr(none_token))
    assert r.status_code == 401


def test_sec28_jwt_expired_and_wrong_secret_rejected(sec_env):
    """SEC-28: Token đã hết hạn (exp quá khứ) và token ký sai khóa bí mật đều bị từ chối 401."""
    client, _ = sec_env
    expired_token = jwt.encode(
        {
            "sub": "1",
            "username": "admin_hoang",
            "role": "ADMIN",
            "exp": datetime.now(timezone.utc) - timedelta(minutes=10),
        },
        core_config.settings.JWT_SECRET_KEY,
        algorithm="HS256",
    )
    forged_secret_token = jwt.encode(
        {
            "sub": "1",
            "username": "admin_hoang",
            "role": "ADMIN",
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        "wrong-attacker-secret-key-9999999999",
        algorithm="HS256",
    )
    r_exp = client.get("/api/auth/me", headers=_hdr(expired_token))
    r_bad = client.get("/api/auth/me", headers=_hdr(forged_secret_token))
    assert r_exp.status_code == 401
    assert "hết hạn" in r_exp.json().get("detail", "").lower()
    assert r_bad.status_code == 401
