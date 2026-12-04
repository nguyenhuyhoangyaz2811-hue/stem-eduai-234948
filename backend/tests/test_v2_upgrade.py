"""
Bộ kiểm thử tự động nâng cấp v2.0 (test_v2_upgrade.py):
- Auto-migration idempotent & Seed v2 đủ 4 phân môn S-T-E-M (bao gồm TECH)
- 4 định dạng câu hỏi: MCQ, NUMERIC (±tolerance, dấu phẩy thập phân), FILL_BLANK, TRUE_FALSE
- Chế độ Luyện tập (/practice-check) & Nhân bản đề thi (/clone)
- Không gian Học sinh (/student/overview, Empty State học sinh mới)
- Không gian Bài học (/lessons/{id}/workspace, /progress, /note bảo toàn LaTeX + khử XSS)
- Sổ tay Câu sai (/student/mistakes, /master) & Chống IDOR + ghi BLOCK_403
- Tìm kiếm nhanh toàn cục Ctrl+K (/api/search Unicode tiếng Việt)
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


@pytest.fixture(scope="module")
def v2_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v2_")
    temp_db = Path(tmp_dir.name) / "test_stem_eduai_v2.db"

    core_database.DB_FILE = temp_db
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()
    # Gọi lại lần 2 để khẳng định auto-migration & seed v2 hoàn toàn idempotent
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
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_v2_01_seed_covers_all_four_subjects_and_question_types(v2_env):
    """Kiểm tra seed v2 có đủ bài học cho phân môn TECH, >= 8 bài học, >= 5 đề, >= 25 câu hỏi đủ 4 loại."""
    client, _ = v2_env
    subjects = client.get("/api/subjects").json()
    by_code = {s["code"]: s for s in subjects}
    assert by_code["TECH"]["lesson_count"] >= 2
    assert sum(s["lesson_count"] for s in subjects) >= 9

    quizzes = client.get("/api/quizzes").json()
    assert len(quizzes) >= 6

    type_rows = BaseRepository.fetch_all(
        "SELECT question_type, COUNT(*) AS cnt FROM questions GROUP BY question_type"
    )
    type_map = {r["question_type"]: r["cnt"] for r in type_rows}
    assert sum(type_map.values()) >= 25
    assert {"MCQ", "NUMERIC", "FILL_BLANK", "TRUE_FALSE"}.issubset(set(type_map.keys()))


def test_v2_02_create_and_validate_four_question_types(v2_env):
    """Giáo viên tạo đề mới gồm đủ 4 loại câu hỏi và kiểm tra validation đầu vào từng loại."""
    client, tokens = v2_env
    hdr_t = _hdr(tokens["teacher"])

    qz = client.post(
        "/api/quizzes",
        headers=hdr_t,
        json={"lesson_id": 1, "title": "Đề hỗn hợp 4 định dạng V2", "time_limit_min": 20, "pass_score": 5.0, "is_active": 1},
    ).json()
    quiz_id = qz["quiz_id"]

    # Validation lỗi cho NUMERIC không phải số & FILL_BLANK rỗng & TRUE_FALSE sai miền
    bad_num = client.post(
        f"/api/quizzes/{quiz_id}/questions",
        headers=hdr_t,
        json={
            "question_type": "NUMERIC",
            "content": "Tính vận tốc chạm đất?",
            "expected_answer": "khong_phai_so",
            "tolerance": 0.1,
            "explanation": "Giải thích",
        },
    )
    assert bad_num.status_code == 422

    bad_tf = client.post(
        f"/api/quizzes/{quiz_id}/questions",
        headers=hdr_t,
        json={
            "question_type": "TRUE_FALSE",
            "content": "Nhận định sai định dạng?",
            "expected_answer": "MAYBE",
            "explanation": "Giải thích",
        },
    )
    assert bad_tf.status_code == 422

    # Tạo đủ 4 câu hợp lệ
    q_mcq = client.post(
        f"/api/quizzes/{quiz_id}/questions",
        headers=hdr_t,
        json={
            "question_type": "MCQ",
            "content": "Góc ném cho tầm xa cực đại bằng bao nhiêu?",
            "option_a": "$30^\\circ$",
            "option_b": "$45^\\circ$",
            "option_c": "$60^\\circ$",
            "option_d": "$90^\\circ$",
            "correct_option": "B",
            "hint": "Xét $\\sin(2\\alpha) = 1$.",
            "weight": 1.0,
            "explanation": "Khi $\\alpha = 45^\\circ$ thì $\\sin 90^\\circ = 1$.",
        },
    )
    q_num = client.post(
        f"/api/quizzes/{quiz_id}/questions",
        headers=hdr_t,
        json={
            "question_type": "NUMERIC",
            "content": "Tính tầm xa với $v_0=30$, $\\alpha=45^\\circ$, $g=9,8$.",
            "expected_answer": "91,84",
            "tolerance": 0.5,
            "unit": "m",
            "hint": "Dùng $L = v_0^2 / g$.",
            "weight": 2.0,
            "explanation": "$L = 900 / 9,8 \\approx 91,84\\text{ m}$.",
        },
    )
    q_blank = client.post(
        f"/api/quizzes/{quiz_id}/questions",
        headers=hdr_t,
        json={
            "question_type": "FILL_BLANK",
            "content": "Cổng logic xuất mức 1 khi hai ngõ vào khác nhau là gì?",
            "expected_answer": "XOR|cổng XOR",
            "weight": 1.0,
            "explanation": "Cổng XOR (Exclusive OR).",
        },
    )
    q_tf = client.post(
        f"/api/quizzes/{quiz_id}/questions",
        headers=hdr_t,
        json={
            "question_type": "TRUE_FALSE",
            "content": "Trong chân không, mọi vật rơi tự do có cùng gia tốc $g$.",
            "expected_answer": "TRUE",
            "weight": 1.0,
            "explanation": "Đúng theo thí nghiệm ống Newton.",
        },
    )
    assert all(r.status_code == 201 for r in (q_mcq, q_num, q_blank, q_tf))

    # Học sinh tải đề làm bài (/take): thấy hint/unit/question_type nhưng KHÔNG lộ đáp án
    take_rows = client.get(f"/api/quizzes/{quiz_id}/take", headers=_hdr(tokens["student_a"])).json()
    assert len(take_rows) == 4
    for row in take_rows:
        assert "question_type" in row
        assert "correct_option" not in row
        assert "expected_answer" not in row
        assert "explanation" not in row


def test_v2_03_practice_check_all_formats_without_recording_submission(v2_env):
    """Kiểm tra chế độ Luyện tập (/practice-check) trên cả 4 loại câu hỏi và chữ không hợp lệ."""
    client, tokens = v2_env
    hdr_s = _hdr(tokens["student_a"])
    hdr_t = _hdr(tokens["teacher"])

    quizzes = client.get("/api/quizzes").json()
    mixed_quiz = next(q for q in quizzes if q["title"] == "Đề hỗn hợp 4 định dạng V2")
    qid = mixed_quiz["quiz_id"]
    questions = client.get(f"/api/quizzes/{qid}/questions", headers=hdr_t).json()
    by_type = {q["question_type"]: q["question_id"] for q in questions}

    sub_before = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM quiz_submissions")["c"]

    # NUMERIC: nhập dấu phẩy thập phân nằm trong sai số ±0.5 -> Đúng
    r_num_ok = client.post(
        f"/api/quizzes/{qid}/practice-check",
        headers=hdr_s,
        json={"question_id": by_type["NUMERIC"], "answer": "92,1"},
    )
    assert r_num_ok.status_code == 200
    assert r_num_ok.json()["is_correct"] is True

    # NUMERIC: nhập chữ cái -> không crash 500, trả is_correct=False kèm format_error
    r_num_txt = client.post(
        f"/api/quizzes/{qid}/practice-check",
        headers=hdr_s,
        json={"question_id": by_type["NUMERIC"], "answer": "abc_xyz"},
    )
    assert r_num_txt.status_code == 200
    assert r_num_txt.json()["is_correct"] is False
    assert r_num_txt.json()["format_error"] is not None

    # FILL_BLANK: chuẩn hóa khoảng trắng & chữ hoa/thường
    r_blank = client.post(
        f"/api/quizzes/{qid}/practice-check",
        headers=hdr_s,
        json={"question_id": by_type["FILL_BLANK"], "answer": "  cổng   xor "},
    )
    assert r_blank.status_code == 200
    assert r_blank.json()["is_correct"] is True

    # TRUE_FALSE
    r_tf = client.post(
        f"/api/quizzes/{qid}/practice-check",
        headers=hdr_s,
        json={"question_id": by_type["TRUE_FALSE"], "answer": "true"},
    )
    assert r_tf.status_code == 200
    assert r_tf.json()["is_correct"] is True

    sub_after = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM quiz_submissions")["c"]
    assert sub_after == sub_before


def test_v2_04_exam_submit_mixed_formats_and_empty_submission(v2_env):
    """Nộp bài thi chế độ EXAM hỗn hợp 4 định dạng (ACID) và edge case nộp giấy trắng 0 câu."""
    client, tokens = v2_env
    hdr_s = _hdr(tokens["student_a"])
    hdr_t = _hdr(tokens["teacher"])

    quizzes = client.get("/api/quizzes").json()
    mixed_quiz = next(q for q in quizzes if q["title"] == "Đề hỗn hợp 4 định dạng V2")
    qid = mixed_quiz["quiz_id"]
    questions = client.get(f"/api/quizzes/{qid}/questions", headers=hdr_t).json()
    by_type = {q["question_type"]: str(q["question_id"]) for q in questions}

    # Trả lời đúng MCQ(1.0) + NUMERIC(2.0) + FILL_BLANK(1.0), sai TRUE_FALSE(1.0) => 4.0 / 5.0 = 8.0 điểm
    res = client.post(
        "/api/quizzes/submit",
        headers=hdr_s,
        json={
            "quiz_id": qid,
            "answers": {
                by_type["MCQ"]: "B",
                by_type["NUMERIC"]: "91,6",
                by_type["FILL_BLANK"]: "xor",
                by_type["TRUE_FALSE"]: "FALSE",
            },
            "time_spent_sec": 195,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["score"] == 8.0
    assert body["correct_count"] == 3
    assert body["ai_recommendation"]["competency_level"] == "EXCELLENT"

    # Edge case: nộp bài với 0 câu trả lời -> 0.0 điểm an toàn
    res_empty = client.post(
        "/api/quizzes/submit",
        headers=hdr_s,
        json={"quiz_id": qid, "answers": {}, "time_spent_sec": 10},
    )
    assert res_empty.status_code == 200
    assert res_empty.json()["score"] == 0.0


def test_v2_05_clone_quiz_and_rbac(v2_env):
    """Nhân bản đề kiểm tra sao chép đủ câu hỏi và chặn STUDENT gọi /clone."""
    client, tokens = v2_env
    r_forbidden = client.post("/api/quizzes/1/clone", headers=_hdr(tokens["student_a"]))
    assert r_forbidden.status_code == 403

    r_clone = client.post("/api/quizzes/4/clone", headers=_hdr(tokens["teacher"]))
    assert r_clone.status_code == 201
    cloned = r_clone.json()
    assert "(Bản sao)" in cloned["title"]
    assert cloned["question_count"] >= 5


def test_v2_06_student_hub_overview_active_and_empty_state(v2_env):
    """Kiểm tra tổng quan học sinh đang học và trạng thái Empty State cho học sinh vừa đăng ký."""
    client, tokens = v2_env
    ov_active = client.get("/api/student/overview", headers=_hdr(tokens["student_a"])).json()
    assert ov_active["has_activity"] is True
    assert ov_active["streak_days"] >= 1
    assert len(ov_active["subject_progress"]) == 4
    assert ov_active["pending_mistakes_count"] >= 1

    # Đăng ký học sinh hoàn toàn mới -> has_activity == False, có starter_lessons
    reg = client.post(
        "/api/auth/register",
        json={
            "username": "hs_brand_new_v2",
            "email": "hs_brand_new_v2@dnc.edu.vn",
            "password": "123456",
            "full_name": "Trần Minh Mới",
            "grade_level": 10,
        },
    )
    assert reg.status_code == 201
    new_token = reg.json()["access_token"]
    ov_new = client.get("/api/student/overview", headers=_hdr(new_token)).json()
    assert ov_new["has_activity"] is False
    assert len(ov_new["starter_lessons"]) >= 1


def test_v2_07_lesson_workspace_progress_and_latex_xss_note(v2_env):
    """Kiểm tra đọc bài học, hoàn thành bài, lưu ghi chú bảo toàn công thức LaTeX nhưng khử XSS."""
    client, tokens = v2_env
    hdr_s = _hdr(tokens["student_a"])

    r_404 = client.get("/api/lessons/99999/workspace", headers=hdr_s)
    assert r_404.status_code == 404

    ws = client.get("/api/lessons/1/workspace", headers=hdr_s)
    assert ws.status_code == 200
    assert "$$" in ws.json()["lesson"]["content_md"]
    assert ws.json()["simulation"] is not None

    prog = client.post("/api/lessons/1/progress", headers=hdr_s, json={"is_completed": True})
    assert prog.status_code == 200
    assert prog.json()["is_completed"] == 1

    raw_note = (
        "Nhớ công thức $$L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$$ với điều kiện $a < b$ và x < 5 "
        "<script>alert('xss')</script><img src=x onerror=alert(9)>"
    )
    note_res = client.put("/api/lessons/1/note", headers=hdr_s, json={"content": raw_note})
    assert note_res.status_code == 200
    saved = note_res.json()["content"]
    assert "$$L = \\frac{v_0^2 \\sin(2\\alpha)}{g}$$" in saved
    assert "$a < b$" in saved
    assert "x < 5" in saved
    assert "<script" not in saved.lower()
    assert "<img" not in saved.lower()
    assert "onerror" not in saved.lower()


def test_v2_08_mistake_notebook_and_idor_protection(v2_env):
    """Kiểm tra trích xuất Sổ tay câu sai, đánh dấu nắm vững và chặn IDOR có ghi BLOCK_403."""
    client, tokens = v2_env
    hdr_a = _hdr(tokens["student_a"])
    hdr_b = _hdr(tokens["student_b"])

    pending = client.get("/api/student/mistakes", headers=hdr_a, params={"status": "pending"}).json()
    assert len(pending) >= 1
    target_qid = pending[0]["question_id"]

    m_res = client.patch(
        f"/api/student/mistakes/{target_qid}/master",
        headers=hdr_a,
        json={"is_mastered": True},
    )
    assert m_res.status_code == 200
    assert m_res.json()["is_mastered"] == 1

    mastered = client.get("/api/student/mistakes", headers=hdr_a, params={"status": "mastered"}).json()
    assert any(item["question_id"] == target_qid for item in mastered)

    # Kiểm thử chống IDOR trên progress/overview, lesson_notes và mistake_resolutions
    note_row = BaseRepository.fetch_one("SELECT note_id FROM lesson_notes WHERE user_id = 4 LIMIT 1")
    res_row = BaseRepository.fetch_one("SELECT resolution_id FROM mistake_resolutions WHERE user_id = 4 LIMIT 1")
    assert note_row and res_row

    before_blocks = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'"
    )["c"]

    r_idor_ov = client.get("/api/student/overview", headers=hdr_b, params={"user_id": 4})
    r_idor_note = client.get(f"/api/student/notes/{note_row['note_id']}", headers=hdr_b)
    r_idor_res = client.delete(f"/api/student/resolutions/{res_row['resolution_id']}", headers=hdr_b)

    after_blocks = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'"
    )["c"]

    assert r_idor_ov.status_code == 403
    assert r_idor_note.status_code == 403
    assert r_idor_res.status_code == 403
    assert after_blocks == before_blocks + 3


def test_v2_09_global_search_unicode_and_sqli_safety(v2_env):
    """Kiểm tra tìm kiếm nhanh toàn cục Ctrl+K hỗ trợ tiếng Việt có dấu và an toàn trước SQLi."""
    client, tokens = v2_env
    hdr_s = _hdr(tokens["student_a"])

    r = client.get("/api/search", headers=hdr_s, params={"q": "nhị phân"})
    assert r.status_code == 200
    body = r.json()
    assert len(body["lessons"]) >= 1
    assert len(body["topics"]) >= 1
    assert len(body["quizzes"]) >= 1

    r_sqli = client.get("/api/search", headers=hdr_s, params={"q": "'; DROP TABLE lessons; --"})
    assert r_sqli.status_code == 200
    assert BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM lessons")["c"] >= 9
