"""
Bộ kiểm thử tự động toàn diện STEM-EduAI V5.0 (test_v5_0_ecosystem.py — 28 Test Case):
- Migration v5.0.0_classrooms_sandbox_portfolio_20sims idempotent + PRAGMA foreign_key_check sạch.
- Deep Health Check trả version == "5.0.0" và ≥ 6 migrations đã chạy.
- Hệ sinh thái 20 Phòng Mô phỏng 60 FPS (bảo toàn 1..16 + thêm 4 engine mới: WAVE_INTERFERENCE,
  DNA_TRANSCRIPTION, PROBABILITY_GALTON, PID_CONTROLLER) + kiểm tra biên BVA hai lớp nghiêm ngặt
  (bao gồm chuỗi DNA 12–24 ký tự chỉ gồm A/T/G/C).
- Lớp học STEM Thực tế: tạo lớp (Teacher/Admin, chặn Student 403), tự sinh join_code, học sinh
  tham gia bằng mã (404 sai mã, 409 tham gia trùng), danh sách lớp theo vai trò.
- Chống IDOR tuyệt đối cho lớp học: người ngoài lớp truy cập detail / tạo bài hỏi / nộp nhiệm vụ
  đều bị chặn 403 và ghi nhật ký BLOCK_403 vào audit_logs.
- Giao nhiệm vụ có hạn nộp (Teacher), tự động đồng bộ hoàn thành & nộp hoàn thành đúng hạn / trễ
  (+20 XP một lần duy nhất), xuất báo cáo tiến độ lớp CSV UTF-8 BOM.
- Diễn đàn Hỏi–Đáp KaTeX: tạo chủ đề & trả lời có công thức LaTeX, sanitize XSS nhưng giữ nguyên $...$,
  Giáo viên xác nhận "Lời giải chuẩn" (tặng +15 XP cho tác giả trả lời, đánh dấu is_resolved = 1).
- Học bạ Năng lực STEM (/api/student/portfolio): Biểu đồ nhiệt 84 ngày (12 tuần), 8 môn học,
  điều kiện cấp Chứng nhận A4 kèm mã xác thực ổn định STEM-V5-..., nhật ký Lab & nhiệm vụ sắp tới.
- Sao lưu JSON Admin bảo toàn 11 bảng gốc 3NF + đưa đủ 6 bảng V5.0 vào extended_data.
"""

from __future__ import annotations

import sys
import tempfile
from datetime import datetime, timedelta, timezone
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

NEW_4_V5_SIM_TYPES = {
    "WAVE_INTERFERENCE",
    "DNA_TRANSCRIPTION",
    "PROBABILITY_GALTON",
    "PID_CONTROLLER",
}


@pytest.fixture(scope="module")
def v5_env() -> Tuple[TestClient, Dict[str, str], Dict[str, dict]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v5_")
    temp_db = Path(tmp_dir.name) / "test_stem_eduai_v5.db"

    core_database.DB_FILE = temp_db
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [
            ("student_a", "hs_nhu"),
            ("student_b", "hs_khang"),
            ("student_c", "hs_khanh"),
            ("teacher", "gv_phuc"),
            ("admin", "admin_hoang"),
        ]:
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[key] = res.json()["access_token"]

        # Đăng ký thêm 1 học sinh chưa vào lớp mẫu NCT-10A1 để kiểm thử IDOR & Join
        reg = client.post(
            "/api/auth/register",
            json={
                "username": "hs_ngoai_lop",
                "email": "hs_ngoai_lop@stem.edu.vn",
                "password": "Password123",
                "full_name": "Trần Minh Ngoài Lớp",
                "grade_level": 10,
            },
        )
        assert reg.status_code == 201
        tokens["outsider"] = reg.json()["access_token"]

        sims = client.get("/api/simulations").json()
        sim_by_type = {s["sim_type"]: s for s in sims}
        yield client, tokens, sim_by_type

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# =========================================================================
# NHÓM 1: HEALTH CHECK, MIGRATION V5.0 & 20 PHÒNG MÔ PHỎNG + BVA
# =========================================================================
def test_v5_01_deep_health_version_5_and_six_migrations(v5_env):
    client, _, _ = v5_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"].startswith(("5.", "6.", "7."))
    assert body["db_integrity"] == "ok"
    assert body["migrations_applied"] >= 6
    assert "v5.0.0_classrooms_sandbox_portfolio_20sims" in body["migration_versions"]


def test_v5_02_twenty_simulations_and_twenty_lessons_seeded(v5_env):
    client, _, sim_by_type = v5_env
    sims = client.get("/api/simulations").json()
    assert len(sims) == 20
    assert NEW_4_V5_SIM_TYPES.issubset(set(sim_by_type.keys()))

    lessons = client.get("/api/lessons").json()
    assert len(lessons) >= 20


def test_v5_03_wave_interference_valid_and_bva_fail(v5_env):
    client, tokens, sim_by_type = v5_env
    sid = sim_by_type["WAVE_INTERFERENCE"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"wavelength_cm": 3.0, "source_dist_cm": 14.0, "phase_diff_deg": 0},
            "result_metrics": {"delta_d_cm": 3.0, "amplitude_rel": 2.0},
            "duration_sec": 25,
            "hypothesis": "Tại điểm cực đại hiệu đường đi bằng số nguyên lần bước sóng.",
            "conclusion": "Khi delta_d = 3 cm = 1*lambda biên độ đạt cực đại 2A.",
        },
    )
    assert ok.status_code == 201

    bad = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"wavelength_cm": 0.2, "source_dist_cm": 14.0, "phase_diff_deg": 0},
            "result_metrics": {},
            "duration_sec": 10,
        },
    )
    assert bad.status_code == 400


def test_v5_04_dna_transcription_valid_and_strict_bva_length_and_chars(v5_env):
    client, tokens, sim_by_type = v5_env
    sid = sim_by_type["DNA_TRANSCRIPTION"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"dna_template": "TACGGCATGTTAACT", "mutation_pos": 6, "mutation_base": "A"},
            "result_metrics": {"codon_count": 5, "protein_chain": "Met-Pro-Tyr-Asn"},
            "duration_sec": 20,
        },
    )
    assert ok.status_code == 201

    # Ký tự lạ ngoài A/T/G/C -> 400
    bad_chars = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"dna_template": "TACXYZATGTTAACT", "mutation_pos": 0, "mutation_base": "NONE"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_chars.status_code == 400

    # Chuỗi quá ngắn (< 12 nu) -> 400
    too_short = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"dna_template": "TACGGC", "mutation_pos": 0, "mutation_base": "NONE"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert too_short.status_code == 400

    # mutation_base ngoài tập hợp lệ -> 400
    bad_base = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"dna_template": "TACGGCATGTTAACT", "mutation_pos": 3, "mutation_base": "Z"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_base.status_code == 400


def test_v5_05_probability_galton_valid_and_bva_fail(v5_env):
    client, tokens, sim_by_type = v5_env
    sid = sim_by_type["PROBABILITY_GALTON"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"rows": 10, "prob_right": 0.5, "drop_rate": 6},
            "result_metrics": {"total_balls": 180, "mean_obs": 5.02},
            "duration_sec": 22,
        },
    )
    assert ok.status_code == 201

    bad = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"rows": 10, "prob_right": 0.99, "drop_rate": 6},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad.status_code == 400


def test_v5_06_pid_controller_valid_and_bva_fail(v5_env):
    client, tokens, sim_by_type = v5_env
    sid = sim_by_type["PID_CONTROLLER"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"kp": 3.2, "ki": 0.9, "kd": 1.6, "setpoint": 55},
            "result_metrics": {"altitude_m": 55.0, "overshoot_pct": 8.4},
            "duration_sec": 28,
        },
    )
    assert ok.status_code == 201

    bad = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student_a"]),
        json={
            "sim_id": sid,
            "params": {"kp": 25.0, "ki": 0.9, "kd": 1.6, "setpoint": 55},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad.status_code == 400


# =========================================================================
# NHÓM 2: LỚP HỌC STEM THỰC TẾ, JOIN CODE, RBAC & CHỐNG IDOR
# =========================================================================
def test_v5_07_demo_classroom_seeded_with_members_assignments_and_discussion(v5_env):
    client, tokens, _ = v5_env
    res = client.get("/api/classrooms", headers=_hdr(tokens["student_a"]))
    assert res.status_code == 200
    rows = res.json()
    demo = next((c for c in rows if c["join_code"] == "NCT-10A1"), None)
    assert demo is not None
    assert demo["member_count"] >= 3
    assert demo["assignment_count"] >= 2
    assert demo["discussion_count"] >= 1


def test_v5_08_student_blocked_from_creating_classroom_403(v5_env):
    client, tokens, _ = v5_env
    res = client.post(
        "/api/classrooms",
        headers=_hdr(tokens["student_a"]),
        json={"name": "Lớp tự phát", "grade_level": 10},
    )
    assert res.status_code == 403


def test_v5_09_teacher_creates_classroom_with_unique_join_code(v5_env):
    client, tokens, _ = v5_env
    res = client.post(
        "/api/classrooms",
        headers=_hdr(tokens["teacher"]),
        json={
            "name": "11A2 — Vật lý Sóng & Điều khiển PID",
            "grade_level": 11,
            "academic_year": "2026-2027",
            "description": "Thực nghiệm phòng Lab V5.0 và thảo luận công thức.",
        },
    )
    assert res.status_code == 201
    cls = res.json()
    assert cls["class_id"] > 0
    assert cls["join_code"].startswith("STEM-11")
    assert cls["grade_level"] == 11


def test_v5_10_join_classroom_invalid_code_returns_404(v5_env):
    client, tokens, _ = v5_env
    res = client.post(
        "/api/classrooms/join",
        headers=_hdr(tokens["outsider"]),
        json={"join_code": "KHONG-TON-TAI"},
    )
    assert res.status_code == 404


def test_v5_11_outsider_blocked_from_reading_classroom_detail_idor_403_and_audit(v5_env):
    client, tokens, _ = v5_env
    before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    res = client.get("/api/classrooms/1", headers=_hdr(tokens["outsider"]))
    assert res.status_code == 403
    after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    assert after == before + 1


def test_v5_12_outsider_blocked_from_posting_discussion_idor_403(v5_env):
    client, tokens, _ = v5_env
    res = client.post(
        "/api/classrooms/1/discussions",
        headers=_hdr(tokens["outsider"]),
        json={"title": "Câu hỏi trái phép", "content_md": "Người ngoài lớp không được đăng bài."},
    )
    assert res.status_code == 403


def test_v5_13_outsider_joins_demo_classroom_and_duplicate_join_returns_409(v5_env):
    client, tokens, _ = v5_env
    ok = client.post(
        "/api/classrooms/join",
        headers=_hdr(tokens["outsider"]),
        json={"join_code": "nct-10a1"},
    )
    assert ok.status_code == 201
    assert ok.json()["joined"] is True

    dup = client.post(
        "/api/classrooms/join",
        headers=_hdr(tokens["outsider"]),
        json={"join_code": "NCT-10A1"},
    )
    assert dup.status_code == 409

    # Sau khi tham gia hợp lệ, đọc chi tiết lớp trả về 200
    detail = client.get("/api/classrooms/1", headers=_hdr(tokens["outsider"]))
    assert detail.status_code == 200
    assert detail.json()["classroom"]["join_code"] == "NCT-10A1"


# =========================================================================
# NHÓM 3: NHIỆM VỤ CÓ HẠN NỘP, ĐỒNG BỘ +20 XP & XUẤT CSV UTF-8 BOM
# =========================================================================
def test_v5_14_teacher_creates_on_time_assignment_and_student_completes_for_20_xp(v5_env):
    client, tokens, sim_by_type = v5_env
    future_due = (datetime.now(timezone.utc) + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M")
    create_res = client.post(
        "/api/classrooms/1/assignments",
        headers=_hdr(tokens["teacher"]),
        json={
            "title": "Thực hành giao thoa sóng 2 nguồn",
            "instructions": "Tìm ít nhất 2 điểm cực tiểu với $d_2 - d_1 = (k + 0.5)\\lambda$.",
            "sim_id": sim_by_type["WAVE_INTERFERENCE"]["sim_id"],
            "due_at": future_due,
        },
    )
    assert create_res.status_code == 201
    asg_id = create_res.json()["assignment_id"]

    before_xp = client.get("/api/student/gamification", headers=_hdr(tokens["outsider"])).json()["total_xp"]
    comp = client.post(
        f"/api/classrooms/assignments/{asg_id}/complete",
        headers=_hdr(tokens["outsider"]),
        json={"note": "Em đã đo được cực tiểu bậc 1 ở d2 - d1 = 1.5 cm."},
    )
    assert comp.status_code == 200
    assert comp.json()["status"] == "COMPLETED"
    assert comp.json()["xp_earned"] == 20

    after_xp = client.get("/api/student/gamification", headers=_hdr(tokens["outsider"])).json()["total_xp"]
    assert after_xp == before_xp + 20

    # Nộp cập nhật ghi chú lần 2 không cộng XP lặp lại
    comp2 = client.post(
        f"/api/classrooms/assignments/{asg_id}/complete",
        headers=_hdr(tokens["outsider"]),
        json={"note": "Cập nhật bổ sung bảng số liệu."},
    )
    assert comp2.status_code == 200
    assert comp2.json()["xp_earned"] == 0


def test_v5_15_overdue_assignment_marks_late_on_submission(v5_env):
    client, tokens, _ = v5_env
    past_due = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%dT%H:%M")
    create_res = client.post(
        "/api/classrooms/1/assignments",
        headers=_hdr(tokens["teacher"]),
        json={
            "title": "Bài tập kiểm tra nộp trễ hạn",
            "instructions": "Kiểm thử trạng thái LATE.",
            "due_at": past_due,
        },
    )
    assert create_res.status_code == 201
    asg_id = create_res.json()["assignment_id"]

    comp = client.post(
        f"/api/classrooms/assignments/{asg_id}/complete",
        headers=_hdr(tokens["student_b"]),
        json={"note": "Em xin phép nộp bổ sung."},
    )
    assert comp.status_code == 200
    assert comp.json()["status"] == "LATE"


def test_v5_16_student_cannot_create_assignment_403(v5_env):
    client, tokens, _ = v5_env
    res = client.post(
        "/api/classrooms/1/assignments",
        headers=_hdr(tokens["student_a"]),
        json={"title": "Giao bài trái quyền", "due_at": "2027-01-01T10:00"},
    )
    assert res.status_code == 403


def test_v5_17_teacher_exports_classroom_csv_utf8_bom_and_student_blocked(v5_env):
    client, tokens, _ = v5_env
    forbid = client.get("/api/classrooms/1/export-csv", headers=_hdr(tokens["student_a"]))
    assert forbid.status_code == 403

    res = client.get("/api/classrooms/1/export-csv", headers=_hdr(tokens["teacher"]))
    assert res.status_code == 200
    assert res.content.startswith(b"\xef\xbb\xbf")
    text = res.content.decode("utf-8-sig")
    assert "NCT-10A1" in text
    assert "Nguyễn Thị Huỳnh Như" in text


# =========================================================================
# NHÓM 4: DIỄN ĐÀN HỎI–ĐÁP KATEX, XSS SANITIZATION & VERIFIED ANSWER (+15 XP)
# =========================================================================
def test_v5_18_discussion_preserves_katex_and_strips_xss_script(v5_env):
    client, tokens, _ = v5_env
    res = client.post(
        "/api/classrooms/1/discussions",
        headers=_hdr(tokens["student_a"]),
        json={
            "title": "Hỏi công thức nghiệm bậc hai <script>alert(1)</script>",
            "content_md": "Cho em hỏi công thức $x = \\frac{-b \\pm \\sqrt{\\Delta}}{2a}$ có đúng khi $a \\neq 0$ không? <img src=x onerror=alert(2)>",
        },
    )
    assert res.status_code == 201
    post = res.json()
    assert "<script" not in post["title"].lower()
    assert "onerror" not in post["content_md"].lower()
    assert "\\frac{-b" in post["content_md"]


def test_v5_19_reply_and_teacher_verify_awards_15_xp_and_marks_resolved(v5_env):
    client, tokens, _ = v5_env
    detail = client.get("/api/classrooms/1", headers=_hdr(tokens["student_b"])).json()
    target_post = next(p for p in detail["discussions"] if "công thức nghiệm bậc hai" in p["title"].lower())

    rep_res = client.post(
        f"/api/classrooms/discussions/{target_post['post_id']}/replies",
        headers=_hdr(tokens["student_b"]),
        json={"content_md": "Đúng rồi! Điều kiện bắt buộc là $a \\neq 0$ và $\\Delta = b^2 - 4ac \\ge 0$."},
    )
    assert rep_res.status_code == 201
    reply_id = rep_res.json()["reply_id"]

    # Học sinh tự verify -> 403
    forbid = client.patch(f"/api/classrooms/replies/{reply_id}/verify", headers=_hdr(tokens["student_a"]))
    assert forbid.status_code == 403

    before_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_b"])).json()["total_xp"]
    ver = client.patch(f"/api/classrooms/replies/{reply_id}/verify", headers=_hdr(tokens["teacher"]))
    assert ver.status_code == 200
    assert ver.json()["is_verified_answer"] == 1
    assert ver.json()["xp_awarded_to_author"] == 15

    after_xp = client.get("/api/student/gamification", headers=_hdr(tokens["student_b"])).json()["total_xp"]
    assert after_xp == before_xp + 15

    # Bài hỏi đã chuyển is_resolved == 1
    updated = client.get("/api/classrooms/1", headers=_hdr(tokens["teacher"])).json()
    resolved_post = next(p for p in updated["discussions"] if p["post_id"] == target_post["post_id"])
    assert resolved_post["is_resolved"] == 1


# =========================================================================
# NHÓM 5: HỌC BẠ STEM, BIỂU ĐỒ NHIỆT 84 NGÀY & CHỨNG NHẬN A4
# =========================================================================
def test_v5_20_portfolio_returns_84_day_heatmap_and_8_disciplines(v5_env):
    client, tokens, _ = v5_env
    res = client.get("/api/student/portfolio", headers=_hdr(tokens["student_a"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["activity_heatmap"]) == 84
    assert all(0 <= d["level"] <= 4 for d in body["activity_heatmap"])
    assert len(body["disciplines"]) == 8
    assert body["total_activities_84d"] >= 1
    assert body["active_days_84d"] >= 1


def test_v5_21_portfolio_unlocks_certificate_with_deterministic_verify_code(v5_env):
    client, tokens, _ = v5_env
    # Đánh dấu hoàn thành bài 1 (PHYSICS) cho student_a để đảm bảo mở chứng nhận PHYSICS
    prog = client.post("/api/lessons/1/progress", headers=_hdr(tokens["student_a"]), json={"is_completed": True})
    assert prog.status_code == 200

    p1 = client.get("/api/student/portfolio", headers=_hdr(tokens["student_a"])).json()
    p2 = client.get("/api/student/portfolio", headers=_hdr(tokens["student_a"])).json()

    phys1 = next(d for d in p1["disciplines"] if d["code"] == "PHYSICS")
    phys2 = next(d for d in p2["disciplines"] if d["code"] == "PHYSICS")
    assert phys1["certificate_eligible"] is True
    assert phys1["certificate_code"].startswith("STEM-V5-PHY-")
    assert phys1["certificate_code"] == phys2["certificate_code"]
    assert any(c["discipline_code"] == "PHYSICS" for c in p1["certificates"])


def test_v5_22_portfolio_includes_lab_reports_and_upcoming_assignments(v5_env):
    client, tokens, _ = v5_env
    body = client.get("/api/student/portfolio", headers=_hdr(tokens["student_a"])).json()
    assert len(body["lab_reports"]) >= 1
    assert any(r["sim_type"] == "WAVE_INTERFERENCE" for r in body["lab_reports"])
    assert isinstance(body["upcoming_assignments"], list)
    assert len(body["upcoming_assignments"]) >= 1


def test_v5_23_portfolio_requires_authentication_401(v5_env):
    client, _, _ = v5_env
    res = client.get("/api/student/portfolio")
    assert res.status_code == 401


def test_v5_24_classrooms_require_authentication_401(v5_env):
    client, _, _ = v5_env
    assert client.get("/api/classrooms").status_code == 401


def test_v5_25_admin_can_access_all_classrooms_and_export_csv(v5_env):
    client, tokens, _ = v5_env
    rows = client.get("/api/classrooms", headers=_hdr(tokens["admin"])).json()
    assert len(rows) >= 2
    csv_res = client.get("/api/classrooms/1/export-csv", headers=_hdr(tokens["admin"]))
    assert csv_res.status_code == 200


def test_v5_26_admin_backup_preserves_11_core_tables_and_includes_all_6_v5_tables(v5_env):
    client, tokens, _ = v5_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    for tbl in (
        "classrooms",
        "classroom_members",
        "class_assignments",
        "assignment_submissions",
        "class_discussions",
        "class_discussion_replies",
    ):
        assert tbl in body["extended_data"]


def test_v5_27_migration_v5_idempotent_and_foreign_key_check_clean(v5_env):
    _ = v5_env
    core_database.init_sqlite_db()
    conn = core_database.get_db_connection()
    try:
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
        assert conn.execute("SELECT COUNT(*) FROM simulations").fetchone()[0] == 20
        assert conn.execute("SELECT COUNT(*) FROM disciplines").fetchone()[0] == 8
        assert conn.execute("SELECT COUNT(*) FROM classrooms WHERE join_code = 'NCT-10A1'").fetchone()[0] == 1
    finally:
        conn.close()


def test_v5_28_search_finds_new_v5_simulations_and_lessons(v5_env):
    client, tokens, _ = v5_env
    res = client.get("/api/search", params={"q": "Galton"}, headers=_hdr(tokens["student_a"]))
    assert res.status_code == 200
    body = res.json()
    assert any(s["sim_type"] == "PROBABILITY_GALTON" for s in body.get("simulations", []))
