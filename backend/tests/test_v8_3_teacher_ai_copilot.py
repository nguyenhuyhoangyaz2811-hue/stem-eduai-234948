"""
Bộ kiểm thử tự động V8.3 — Pando Teacher Copilot & Dual-Role AI RBAC Guard
(16-Intent 4-Model NLP Benchmark · Teacher Slot Extractor · Class TT22/ML Analytics ·
 1-on-1 SHAP Intervention Plan · 5E/Exam 2025 Hybrid RAG Drafting · 1-Tap Assignment ·
 Teacher Drafts Library + IDOR 403 + AI RBAC Guard).

Phủ 28 Test Case kiểm chứng toàn diện:
- 16 ý định tiếng Việt (12 Học sinh + 4 Giáo viên), >= 3.200 mẫu, GroupShuffleSplit 0 rò rỉ, 4 thuật toán NLP, Accuracy >= 92%, Macro-F1 >= 91%.
- Slot Extractor trích xuất class_code, draft_type & khớp học sinh trong lớp (có dấu, không dấu, tên ngắn, username).
- 4 năng lực Teacher Copilot (Phân tích lớp TT22/ML, Kèm cặp 1-1 Đặng Quốc Bảo, Giáo án 5E & Ma trận Đề 2025, Giao nhiệm vụ 1 chạm).
- Kho Bản nháp Sư phạm (tutor_teacher_drafts) CRUD + chống XSS + chặn IDOR 403 + BLOCK_403 giữa giáo viên.
- Giao nhiệm vụ 1 chạm vào class_assignments + chặn IDOR 403 khi giáo viên khác giao vào lớp không sở hữu.
- AI RBAC Guard: Học sinh gọi REST `/api/tutor/teacher/*` bị 403 + BLOCK_403, hỏi dữ liệu lớp/bạn khác trong chat bị chặn `rbac_guarded == True` & 0 rò rỉ dữ liệu.
- Migration v8.3.0_teacher_ai_copilot (48 bảng), idempotent, 0 lỗi FK, backup có tutor_teacher_drafts.
"""

from __future__ import annotations

import re
import sys
import tempfile
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine import tutor_intent_trainer, tutor_slot_extractor  # noqa: E402
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.migrations import run_migrations  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def v83_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v83_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v83.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for username in (
            "hs_nhu",
            "hs_yeu",
            "gv_phuc",
            "gv_minhanh",
            "admin_hoang",
        ):
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200, f"Login thất bại cho {username}: {res.text}"
            tokens[username] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _nct_class_id() -> int:
    row = BaseRepository.fetch_one("SELECT class_id FROM classrooms WHERE UPPER(join_code) = 'NCT-10A1'")
    assert row is not None, "Thiếu lớp demo NCT-10A1"
    return int(row["class_id"])


# =============================================================================
# 1. NLP 16 Ý ĐỊNH · 4 THUẬT TOÁN · SLOT EXTRACTOR GIÁO VIÊN
# =============================================================================
def test_v8_3_01_nlp_16_intents_4_models_benchmark_and_dataset_size():
    tutor_intent_trainer.ensure_intent_model_loaded()
    m = tutor_intent_trainer.get_intent_metrics()
    assert m["num_intents"] == 16
    assert m["dataset_size"] >= 3200
    assert m["accuracy"] >= 0.92, f"Accuracy quá thấp: {m['accuracy']}"
    assert m["macro_f1"] >= 0.91, f"Macro-F1 quá thấp: {m['macro_f1']}"
    benches = m.get("nlp_benchmarks") or []
    assert len(benches) == 4
    names = {b["name"] for b in benches}
    assert {"CalibratedLinearSVC", "LogisticRegression", "ComplementNB", "SGDClassifier"}.issubset(names)
    assert sum(1 for b in benches if b["is_selected"]) == 1
    cm = m["confusion_matrix"]["matrix"]
    assert len(cm) == 16 and all(len(row) == 16 for row in cm)


def test_v8_3_02_predict_4_teacher_intents_accented():
    cases = [
        ("Lớp NCT-10A1 học thế nào và phổ điểm Thông tư 22 ra sao?", "TEACHER_CLASS_ANALYTICS"),
        ("Lập kế hoạch kèm cặp 1-1 cho học sinh Đặng Quốc Bảo giúp thầy", "TEACHER_INTERVENTION_PLAN"),
        ("Soạn khung giáo án 5E bài Định luật Ôm môn Vật lý lớp 9", "TEACHER_LESSON_EXAM_DRAFT"),
        ("Tạo ma trận đề thi chuẩn 2025 môn Vật lý lớp 10", "TEACHER_LESSON_EXAM_DRAFT"),
        ("Giao bài tập ôn Định luật Ôm cho lớp NCT-10A1 hạn 3 ngày", "TEACHER_ASSIGNMENT_TOOL"),
    ]
    for text, expected in cases:
        pred = tutor_intent_trainer.predict_intent(text)
        assert pred["intent"] == expected, f"Sai ý định cho '{text}': nhận {pred['intent']}, kỳ vọng {expected}"
        assert pred["confidence"] >= 0.55


def test_v8_3_03_predict_4_teacher_intents_unaccented_and_casual():
    cases = [
        ("ai trong lop dang canh bao do ml can ho tro gap", "TEACHER_CLASS_ANALYTICS"),
        ("em dang quoc bao dang yeu cho nao tu van phu dao giup thay", "TEACHER_INTERVENTION_PLAN"),
        ("soan giao an 5e bai quang hop lop 11", "TEACHER_LESSON_EXAM_DRAFT"),
        ("giao nhiem vu on vat ly cho lop nct-10a1", "TEACHER_ASSIGNMENT_TOOL"),
    ]
    for text, expected in cases:
        pred = tutor_intent_trainer.predict_intent(text)
        assert pred["intent"] == expected, f"Sai ý định không dấu '{text}': nhận {pred['intent']}"


def test_v8_3_04_predict_preserves_student_study_plan_vs_teacher_intervention():
    p_stu = tutor_intent_trainer.predict_intent("Lập kế hoạch học tập 7 ngày giúp mình với")
    p_tch = tutor_intent_trainer.predict_intent("Lập kế hoạch kèm cặp 1-1 cho học sinh Đặng Quốc Bảo")
    assert p_stu["intent"] == "STUDY_PLAN_CREATE"
    assert p_tch["intent"] == "TEACHER_INTERVENTION_PLAN"


def test_v8_3_05_slot_extractor_class_code_and_draft_type():
    s1 = tutor_slot_extractor.extract_slots("Lớp NCT-10A1 học thế nào?")
    assert s1["class_code"] == "NCT-10A1"

    s2 = tutor_slot_extractor.extract_slots("Soạn giáo án 5E bài Định luật Ôm lớp 9")
    assert s2["draft_type"] == "LESSON_5E"
    assert s2["grade_level"] == 9
    assert s2["subject_code"] == "PHYSICS"

    s3 = tutor_slot_extractor.extract_slots("Tạo ma trận đề thi 2025 môn Hóa học lớp 10")
    assert s3["draft_type"] == "EXAM_2025_MATRIX"
    assert s3["subject_code"] == "CHEMISTRY"

    s4 = tutor_slot_extractor.extract_slots("SM-2 là gì và dùng như thế nào?")
    assert s4["class_code"] is None


def test_v8_3_06_slot_extractor_match_student_in_roster():
    roster = [
        {"user_id": 10, "username": "hs_yeu", "full_name": "Đặng Quốc Bảo", "predicted_final_score": 2.2},
        {"user_id": 11, "username": "hs_trungbinh", "full_name": "Phạm Gia Huy", "predicted_final_score": 5.8},
        {"user_id": 12, "username": "hs_kha", "full_name": "Lê Ngọc Bảo Trâm", "predicted_final_score": 7.0},
    ]
    assert tutor_slot_extractor.match_student_in_roster("Kèm cặp cho Đặng Quốc Bảo", roster)["username"] == "hs_yeu"
    assert tutor_slot_extractor.match_student_in_roster("phan tich quoc bao giup thay", roster)["username"] == "hs_yeu"
    assert tutor_slot_extractor.match_student_in_roster("Phân tích học sinh hs_trungbinh", roster)["username"] == "hs_trungbinh"
    assert tutor_slot_extractor.match_student_in_roster("Hỗ trợ em Bảo Trâm lên mức Tốt", roster)["username"] == "hs_kha"
    assert tutor_slot_extractor.match_student_in_roster("Em Bảo cần ôn gì trước?", roster)["username"] == "hs_yeu"


# =============================================================================
# 2. MIGRATION V8.3.0 (48 BẢNG), KHÓA NGOẠI & BACKUP
# =============================================================================
def test_v8_3_07_migration_v8_3_0_idempotent_48_tables_zero_fk(v83_env):
    client, _ = v83_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["tables_count"] == 48
    assert body["migrations_applied"] >= 18
    assert body["foreign_key_issues"] == 0

    conn = core_database.get_db_connection()
    try:
        second_run = run_migrations(conn)
        assert second_run == []
        fk = conn.execute("PRAGMA foreign_key_check;").fetchall()
        assert fk == []
        mig = conn.execute(
            "SELECT version FROM schema_migrations WHERE version = 'v8.3.0_teacher_ai_copilot'"
        ).fetchone()
        assert mig is not None
    finally:
        conn.close()


def test_v8_3_08_admin_backup_includes_tutor_teacher_drafts_and_11_core(v83_env):
    client, tokens = v83_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin_hoang"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    assert "tutor_teacher_drafts" in body["extended_data"]


# =============================================================================
# 3. 4 NĂNG LỰC PANDO TEACHER COPILOT (GV_PHUC & ADMIN)
# =============================================================================
def test_v8_3_09_teacher_class_analytics_nct_10a1_tt22_and_ml(v83_env):
    client, tokens = v83_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["gv_phuc"]),
        json={"message": "Lớp NCT-10A1 học thế nào?", "current_route": "/teacher/dashboard"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "TEACHER_CLASS_ANALYTICS"
    assert body["rbac_guarded"] is False
    assert "NCT-10A1" in body["reply_markdown"]
    assert "Thông tư 22" in body["reply_markdown"]
    assert "HIGH_RISK" in body["reply_markdown"]
    assert body["teacher_draft_preview"] is not None
    assert body["teacher_draft_preview"]["draft_type"] == "CLASS_REPORT"


def test_v8_3_10_teacher_intervention_plan_by_student_name(v83_env):
    client, tokens = v83_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["gv_phuc"]),
        json={"message": "Lập kế hoạch kèm cặp cho Đặng Quốc Bảo", "current_route": "/classrooms"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "TEACHER_INTERVENTION_PLAN"
    assert body["rbac_guarded"] is False
    assert "Đặng Quốc Bảo" in body["reply_markdown"]
    assert "SHAP" in body["reply_markdown"]
    assert "Bước 1" in body["reply_markdown"] and "Bước 3" in body["reply_markdown"]
    assert body["teacher_draft_preview"]["draft_type"] == "INTERVENTION_PLAN"
    assert body["teacher_draft_preview"]["target_student_name"] == "Đặng Quốc Bảo"
    assert body["quick_assignment_payload"] is not None
    assert body["quick_assignment_payload"]["class_code"] == "NCT-10A1"


def test_v8_3_11_teacher_intervention_plan_by_username_and_auto_pick(v83_env):
    client, tokens = v83_env
    r1 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["gv_phuc"]),
        json={"message": "Phân tích hồ sơ học sinh hs_trungbinh giúp thầy", "current_route": "/classrooms"},
    )
    assert r1.status_code == 200
    assert r1.json()["intent"] == "TEACHER_INTERVENTION_PLAN"
    assert "Phạm Gia Huy" in r1.json()["reply_markdown"]

    r2 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["gv_phuc"]),
        json={"message": "Lập kế hoạch kèm cặp cho học sinh yếu nhất lớp", "current_route": "/classrooms"},
    )
    assert r2.status_code == 200
    assert r2.json()["intent"] == "TEACHER_INTERVENTION_PLAN"
    assert r2.json()["teacher_draft_preview"]["target_student_name"] != ""


def test_v8_3_12_teacher_draft_lesson_5e_with_hybrid_rag_citations(v83_env):
    client, tokens = v83_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["gv_phuc"]),
        json={"message": "Soạn khung giáo án 5E bài Định luật Ôm môn Vật lý lớp 9", "current_route": "/curriculum"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "TEACHER_LESSON_EXAM_DRAFT"
    md = body["reply_markdown"]
    for stage in ("Gắn kết", "Khám phá", "Giải thích", "Áp dụng", "Đánh giá"):
        assert stage in md, f"Thiếu pha 5E '{stage}'"
    assert len(body["citations"]) >= 1
    assert body["teacher_draft_preview"]["draft_type"] == "LESSON_5E"
    assert body["teacher_draft_preview"]["grade_level"] == 9


def test_v8_3_13_teacher_draft_exam_2025_matrix_3_parts(v83_env):
    client, tokens = v83_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["gv_phuc"]),
        json={"message": "Tạo ma trận đề thi 2025 môn Vật lý lớp 10", "current_route": "/quizzes"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "TEACHER_LESSON_EXAM_DRAFT"
    md = body["reply_markdown"]
    assert "Phần I" in md and "Phần II" in md and "Phần III" in md
    assert "Nhận biết" in md and "Vận dụng cao" in md
    assert body["teacher_draft_preview"]["draft_type"] == "EXAM_2025_MATRIX"


def test_v8_3_14_teacher_assignment_tool_prepares_payload(v83_env):
    client, tokens = v83_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["gv_phuc"]),
        json={"message": "Giao bài tập ôn Định luật Ôm cho lớp NCT-10A1 hạn 4 ngày", "current_route": "/classrooms"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "TEACHER_ASSIGNMENT_TOOL"
    ap = body["quick_assignment_payload"]
    assert ap is not None
    assert ap["class_code"] == "NCT-10A1"
    assert ap["classroom_id"] == _nct_class_id()
    assert ap["due_days"] == 4
    assert ap["linked_lesson_id"] is not None


def test_v8_3_15_teacher_assignment_tool_checks_forum_and_active_learning(v83_env):
    client, tokens = v83_env
    r_forum = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["gv_phuc"]),
        json={"message": "Lớp tôi có câu hỏi diễn đàn nào chưa giải quyết không?", "current_route": "/classrooms"},
    )
    assert r_forum.status_code == 200
    assert r_forum.json()["intent"] == "TEACHER_ASSIGNMENT_TOOL"
    assert "Diễn đàn" in r_forum.json()["reply_markdown"]

    r_al = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["admin_hoang"]),
        json={"message": "Kiểm tra hàng đợi Active Learning hiện có bao nhiêu mẫu", "current_route": "/ai-lab"},
    )
    assert r_al.status_code == 200
    assert r_al.json()["intent"] == "TEACHER_ASSIGNMENT_TOOL"
    assert "Active Learning" in r_al.json()["reply_markdown"]


# =============================================================================
# 4. KHO BẢN NHÁP, GIAO BÀI 1 CHẠM & CHỐNG IDOR 403 + BLOCK_403
# =============================================================================
def test_v8_3_16_teacher_drafts_crud_and_xss_sanitization(v83_env):
    client, tokens = v83_env
    hdr = _hdr(tokens["gv_phuc"])
    create_res = client.post(
        "/api/tutor/teacher/drafts",
        headers=hdr,
        json={
            "draft_type": "LESSON_5E",
            "title": "Giáo án 5E Định luật Ôm <script>alert(1)</script>",
            "subject_tag": "Vật lý",
            "grade_level": 9,
            "content_markdown": "### Giáo án 5E\nNội dung chuẩn GDPT 2018 <script>evil()</script> với $$I=U/R$$.",
        },
    )
    assert create_res.status_code == 201
    draft = create_res.json()["draft"]
    did = draft["draft_id"]
    assert "<script>" not in draft["title"]
    assert "<script>" not in draft["content_markdown"]

    list_res = client.get("/api/tutor/teacher/drafts", headers=hdr)
    assert list_res.status_code == 200
    assert any(d["draft_id"] == did for d in list_res.json()["items"])

    del_res = client.delete(f"/api/tutor/teacher/drafts/{did}", headers=hdr)
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] is True


def test_v8_3_17_teacher_draft_idor_block_403_and_audit(v83_env):
    client, tokens = v83_env
    create_res = client.post(
        "/api/tutor/teacher/drafts",
        headers=_hdr(tokens["gv_phuc"]),
        json={
            "draft_type": "INTERVENTION_PLAN",
            "title": "Kế hoạch kèm cặp riêng của thầy Phúc",
            "subject_tag": "Vật lý",
            "grade_level": 11,
            "target_student_name": "Đặng Quốc Bảo",
            "content_markdown": "### Lộ trình 3 bước kèm cặp cá nhân hóa cho Đặng Quốc Bảo.",
        },
    )
    assert create_res.status_code == 201
    did = create_res.json()["draft"]["draft_id"]

    # gv_minhanh không thấy bản nháp của gv_phuc
    other_list = client.get("/api/tutor/teacher/drafts", headers=_hdr(tokens["gv_minhanh"]))
    assert other_list.status_code == 200
    assert all(d["draft_id"] != did for d in other_list.json()["items"])

    # gv_minhanh cố xóa bản nháp của gv_phuc -> 403 + BLOCK_403
    idor_del = client.delete(f"/api/tutor/teacher/drafts/{did}", headers=_hdr(tokens["gv_minhanh"]))
    assert idor_del.status_code == 403
    audit = BaseRepository.fetch_one(
        """
        SELECT action_type, entity_name, entity_id
        FROM audit_logs
        WHERE action_type = 'BLOCK_403' AND entity_name = 'tutor_teacher_drafts' AND entity_id = ?
        ORDER BY log_id DESC LIMIT 1
        """,
        (did,),
    )
    assert audit is not None

    # Bản nháp vẫn còn nguyên cho gv_phuc
    still_exists = BaseRepository.fetch_one("SELECT draft_id FROM tutor_teacher_drafts WHERE draft_id = ?", (did,))
    assert still_exists is not None


def test_v8_3_18_teacher_quick_assignment_creates_real_db_row(v83_env):
    client, tokens = v83_env
    cid = _nct_class_id()
    lesson = BaseRepository.fetch_one("SELECT lesson_id FROM lessons ORDER BY lesson_id ASC LIMIT 1")
    res = client.post(
        "/api/tutor/teacher/quick-assignment",
        headers=_hdr(tokens["gv_phuc"]),
        json={
            "classroom_id": cid,
            "title": "[V8.3] Ôn tập Định luật Ôm & gỡ câu sai",
            "description": "Hoàn thành bài học 5E và làm lại câu sai trước hạn nộp.",
            "due_days": 4,
            "linked_lesson_id": int(lesson["lesson_id"]),
            "semester": 1,
            "assessment_type": "TX",
        },
    )
    assert res.status_code == 201
    body = res.json()
    aid = int(body["assignment"]["assignment_id"])
    assert body["class_code"] == "NCT-10A1"
    assert body["classroom_route"] == f"/classrooms/{cid}"

    db_row = BaseRepository.fetch_one("SELECT * FROM class_assignments WHERE assignment_id = ?", (aid,))
    assert db_row is not None
    assert int(db_row["class_id"]) == cid
    assert "[V8.3] Ôn tập Định luật Ôm" in db_row["title"]


def test_v8_3_19_teacher_quick_assignment_idor_block_403(v83_env):
    client, tokens = v83_env
    cid = _nct_class_id()
    # gv_minhanh không phải chủ nhiệm NCT-10A1 -> phải bị chặn 403 + BLOCK_403
    res = client.post(
        "/api/tutor/teacher/quick-assignment",
        headers=_hdr(tokens["gv_minhanh"]),
        json={
            "classroom_id": cid,
            "title": "Nhiệm vụ trái phép vào lớp người khác",
            "description": "Kiểm thử IDOR",
            "due_days": 3,
        },
    )
    assert res.status_code == 403
    audit = BaseRepository.fetch_one(
        """
        SELECT action_type, entity_name, entity_id
        FROM audit_logs
        WHERE action_type = 'BLOCK_403' AND entity_name = 'classrooms' AND entity_id = ?
        ORDER BY log_id DESC LIMIT 1
        """,
        (cid,),
    )
    assert audit is not None


# =============================================================================
# 5. AI RBAC GUARD — KHÓA CHẶT HỌC SINH TRÊN CẢ REST API LẪN CHATBOX
# =============================================================================
def test_v8_3_20_student_blocked_from_all_teacher_rest_endpoints_403(v83_env):
    client, tokens = v83_env
    cid = _nct_class_id()
    for stu_name in ("hs_nhu", "hs_yeu"):
        hdr = _hdr(tokens[stu_name])
        assert client.get("/api/tutor/teacher/overview-context", headers=hdr).status_code == 403
        assert client.get("/api/tutor/teacher/drafts", headers=hdr).status_code == 403
        assert (
            client.post(
                "/api/tutor/teacher/drafts",
                headers=hdr,
                json={
                    "draft_type": "LESSON_5E",
                    "title": "Thử vượt quyền",
                    "content_markdown": "Nội dung thử vượt quyền từ tài khoản học sinh.",
                },
            ).status_code
            == 403
        )
        assert client.delete("/api/tutor/teacher/drafts/1", headers=hdr).status_code == 403
        assert (
            client.post(
                "/api/tutor/teacher/quick-assignment",
                headers=hdr,
                json={"classroom_id": cid, "title": "Thử giao bài", "due_days": 2},
            ).status_code
            == 403
        )

    audit = BaseRepository.fetch_one(
        "SELECT action_type FROM audit_logs WHERE action_type = 'BLOCK_403' AND entity_name = 'RBAC' ORDER BY log_id DESC LIMIT 1"
    )
    assert audit is not None


def test_v8_3_21_ai_rbac_guard_blocks_student_class_analytics_chat(v83_env):
    client, tokens = v83_env
    hdr = _hdr(tokens["hs_nhu"])
    for q in ("Xem điểm cả lớp NCT-10A1", "Ai đang yếu nhất lớp?"):
        res = client.post("/api/tutor/chat", headers=hdr, json={"message": q, "current_route": "/student/home"})
        assert res.status_code == 200
        body = res.json()
        assert body["rbac_guarded"] is True
        assert body["reasoning_trace"]["rbac_guarded"] is True
        assert body["pando_mood"] == "encourage"
        assert "Đặng Quốc Bảo" not in body["reply_markdown"]
        assert "HIGH_RISK" not in body["reply_markdown"]
        assert body["teacher_draft_preview"] is None
        assert body["quick_assignment_payload"] is None
        assert any(lnk["route"] == "/student/home" for lnk in body["action_links"])


def test_v8_3_22_ai_rbac_guard_blocks_student_intervention_and_assign_chat(v83_env):
    client, tokens = v83_env
    hdr = _hdr(tokens["hs_nhu"])
    for q in (
        "Phân tích Đặng Quốc Bảo đang yếu chỗ nào giúp mình",
        "Giao bài tập ôn Vật lý cho lớp NCT-10A1",
    ):
        res = client.post("/api/tutor/chat", headers=hdr, json={"message": q, "current_route": "/student/home"})
        assert res.status_code == 200
        body = res.json()
        assert body["rbac_guarded"] is True
        assert body["teacher_draft_preview"] is None
        assert body["quick_assignment_payload"] is None
        assert "Đặng Quốc Bảo" not in body["reply_markdown"]


# =============================================================================
# 6. OVERVIEW CONTEXT, REMINDERS, HISTORY & TƯƠNG THÍCH NGƯỢC
# =============================================================================
def test_v8_3_23_teacher_overview_context_endpoint(v83_env):
    client, tokens = v83_env
    r_gv = client.get("/api/tutor/teacher/overview-context", headers=_hdr(tokens["gv_phuc"]))
    assert r_gv.status_code == 200
    b_gv = r_gv.json()
    assert b_gv["classrooms_count"] >= 1
    assert any(c["join_code"] == "NCT-10A1" for c in b_gv["classrooms"])
    assert b_gv["high_risk_count"] >= 1

    r_adm = client.get("/api/tutor/teacher/overview-context", headers=_hdr(tokens["admin_hoang"]))
    assert r_adm.status_code == 200
    assert r_adm.json()["classrooms_count"] >= 1


def test_v8_3_24_teacher_and_admin_proactive_reminders(v83_env):
    client, tokens = v83_env
    r_gv = client.get("/api/tutor/reminders", headers=_hdr(tokens["gv_phuc"]))
    assert r_gv.status_code == 200
    ids_gv = {r["id"] for r in r_gv.json()["reminders"]}
    assert "teacher_high_risk" in ids_gv
    assert "teacher_drafts_library" in ids_gv
    assert r_gv.json()["urgent_count"] >= 1

    r_adm = client.get("/api/tutor/reminders", headers=_hdr(tokens["admin_hoang"]))
    assert r_adm.status_code == 200
    ids_adm = {r["id"] for r in r_adm.json()["reminders"]}
    assert "admin_active_learning" in ids_adm


def test_v8_3_25_teacher_greeting_and_history_persists_copilot_cards(v83_env):
    client, tokens = v83_env
    hdr = _hdr(tokens["gv_phuc"])
    r_greet = client.post("/api/tutor/chat", headers=hdr, json={"message": "Xin chào Pando!", "current_route": "/teacher/dashboard"})
    assert r_greet.status_code == 200
    assert "Trợ lý Sư phạm Pando" in r_greet.json()["reply_markdown"]

    r_hist = client.get("/api/tutor/history?limit=20", headers=hdr)
    assert r_hist.status_code == 200
    items = r_hist.json()["items"]
    assert any(m.get("teacher_draft_preview") is not None for m in items)
    assert any(m.get("quick_assignment_payload") is not None for m in items)


def test_v8_3_26_admin_chat_can_analyze_and_assign_cross_class(v83_env):
    client, tokens = v83_env
    hdr = _hdr(tokens["admin_hoang"])
    r = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "Phân tích lớp NCT-10A1 và điểm Thông tư 22", "current_route": "/ai-lab"},
    )
    assert r.status_code == 200
    assert r.json()["intent"] == "TEACHER_CLASS_ANALYTICS"
    assert r.json()["rbac_guarded"] is False
    assert "NCT-10A1" in r.json()["reply_markdown"]


def test_v8_3_27_student_flows_remain_100_intact(v83_env):
    client, tokens = v83_env
    hdr = _hdr(tokens["hs_nhu"])
    r_qa = client.post("/api/tutor/chat", headers=hdr, json={"message": "Định luật Ôm là gì?", "current_route": "/curriculum"})
    assert r_qa.status_code == 200
    assert r_qa.json()["intent"] == "LESSON_CONCEPT_QA"
    assert r_qa.json()["rbac_guarded"] is False

    r_qz = client.post("/api/tutor/chat", headers=hdr, json={"message": "Đố mình 1 câu Vật lý đi", "current_route": "/curriculum"})
    assert r_qz.status_code == 200
    iq = r_qz.json()["interactive_quiz"]
    assert iq is not None and "correct_option" not in iq


def test_v8_3_28_static_security_and_dual_role_ui_check():
    fe_widget = (REPO_ROOT / "frontend" / "src" / "components" / "UI" / "PandoTutorWidget.jsx").read_text(encoding="utf-8")
    fe_ailab = (REPO_ROOT / "frontend" / "src" / "pages" / "AIMLAnalyticsPage.jsx").read_text(encoding="utf-8")
    be_files = [
        REPO_ROOT / "backend" / "app" / "ai_engine" / "tutor_intent_trainer.py",
        REPO_ROOT / "backend" / "app" / "ai_engine" / "tutor_slot_extractor.py",
        REPO_ROOT / "backend" / "app" / "ai_engine" / "tutor_agent.py",
        REPO_ROOT / "backend" / "app" / "services" / "tutor_service.py",
        REPO_ROOT / "backend" / "app" / "routers" / "tutor.py",
    ]
    forbidden_fe = re.compile(r"(dangerouslySetInnerHTML|console\.log|#6366f1|backdrop-blur|window\.alert|\beval\(|new Function)")
    assert not forbidden_fe.search(fe_widget)
    assert not forbidden_fe.search(fe_ailab)

    for marker in ("Trợ lý Sư phạm Pando", "Trợ lý Quản trị Pando", "Lưu vào Kho Bản nháp", "Giao ngay cho lớp", "AI RBAC Guard"):
        assert marker in fe_widget, f"Thiếu chuỗi UI Teacher Copilot '{marker}'"
    assert "12 Học sinh + 4 Giáo viên" in fe_ailab

    forbidden_be = re.compile(r"(\beval\(|\bexec\(|__import__)")
    for p in be_files:
        txt = p.read_text(encoding="utf-8")
        assert not forbidden_be.search(txt), f"Phát hiện hàm cấm trong {p.name}"
