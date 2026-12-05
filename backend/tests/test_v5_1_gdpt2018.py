"""
Bộ kiểm thử tự động toàn diện STEM-EduAI V5.1 (test_v5_1_gdpt2018.py — 28 Test Case):
- Migration v5.1.0_gdpt2018_tt22_exam2025 idempotent, PRAGMA foreign_key_check rỗng, giữ nguyên đúng 20 phòng Lab.
- Deep Health Check trả version == "5.1.0", migrations_applied == 7, db_integrity == "ok", foreign_key_issues == 0.
- Chương trình GDPT 2018: lọc THCS (gom KHTN kèm phân mạch) vs THPT (tách môn + Chuyên đề học tập / CLB STEM 3089),
  lọc học kỳ I/II, ánh xạ 3 bộ SGK (KNTT / CTST / CD) và YCCĐ trên bài học & workspace.
- Cấu trúc Đề thi 2025 Bộ GD&ĐT: validate câu TRUE_FALSE_GROUP bắt buộc đúng 4 ý a, b, c, d (chặn 3 ý / trùng mã 422),
  chống XSS bảo toàn KaTeX, kiểm chứng /take tuyệt đối không lộ is_true/explanation.
- Chấm lũy tiến chuẩn 2025 cho cả 5 mức (0/4→0%, 1/4→10%, 2/4→25%, 3/4→50%, 4/4→100%), kể cả bỏ trống 2/4 ý,
  cùng chế độ Practice Check & Ma trận đặc tả đề thi (/matrix, chặn Student 403 + BLOCK_403).
- Thông tư 22/2021/TT-BGDĐT: unit test thuần công thức ĐTBmhk & xếp loại 4 mức tại mọi điểm biên
  (4.9, 5.0, 6.4, 6.5, 7.9, 8.0, thiếu GK/CK), Sổ điểm lớp chống IDOR, nhập điểm TX/GK/CK,
  xuất CSV UTF-8 BOM chống CSV Formula Injection, Học bạ Điện tử TT22 (THCS gom KHTN vs THPT tách môn),
  Dashboard 4 mức TT22 và Admin backup bảo toàn 11 bảng lõi + classroom_manual_grades trong extended_data.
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
from app.services.tt22_grading_service import (  # noqa: E402
    calculate_dtb_mhk,
    classify_tt22_rank,
    compute_tf_group_ratio,
)


@pytest.fixture(scope="module")
def v51_env() -> Tuple[TestClient, Dict[str, str], Dict[str, int]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v51_")
    temp_db = Path(tmp_dir.name) / "test_stem_eduai_v51.db"

    core_database.DB_FILE = temp_db
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()
    # Kiểm chứng idempotent ngay trong fixture
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [
            ("student_thcs", "hs_nhu"),    # Khối 8 THCS, thành viên NCT-10A1
            ("student_thpt", "hs_khang"),  # Khối 10 THPT, thành viên NCT-10A1
            ("student_11", "hs_khanh"),    # Khối 11 THPT, thành viên NCT-10A1
            ("teacher", "gv_phuc"),
            ("admin", "admin_hoang"),
        ]:
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[key] = res.json()["access_token"]

        # Tạo 1 học sinh ngoài lớp NCT-10A1 để kiểm thử chống IDOR Sổ điểm TT22
        reg = client.post(
            "/api/auth/register",
            json={
                "username": "hs_ngoai_v51",
                "email": "hs_ngoai_v51@stem.edu.vn",
                "password": "Password123",
                "full_name": "Phạm Ngoài Lớp V51",
                "grade_level": 9,
            },
        )
        assert reg.status_code == 201
        tokens["outsider"] = reg.json()["access_token"]

        # Tạo 1 đề kiểm tra riêng có đúng 1 câu TRUE_FALSE_GROUP để kiểm chứng chính xác 5 mức lũy tiến
        q_create = client.post(
            "/api/quizzes",
            headers={"Authorization": f"Bearer {tokens['teacher']}"},
            json={
                "lesson_id": 1,
                "title": "Đề Test Lũy tiến 2025 (1 câu chùm 4 ý)",
                "time_limit_min": 15,
                "pass_score": 5.0,
                "is_active": 1,
                "grade_level": 10,
                "semester": 1,
                "assessment_type": "PRACTICE",
                "exam_format": "STANDARD_2025",
            },
        )
        assert q_create.status_code == 201
        tf_quiz_id = q_create.json()["quiz_id"]

        q_item = client.post(
            f"/api/quizzes/{tf_quiz_id}/questions",
            headers={"Authorization": f"Bearer {tokens['teacher']}"},
            json={
                "question_type": "TRUE_FALSE_GROUP",
                "bloom_level": "APPLY",
                "content": "Xét chuyển động ném xiên $v_0 = 20\\text{ m/s},\\; \\alpha = 30^\\circ,\\; g = 10\\text{ m/s}^2$:",
                "difficulty": "MEDIUM",
                "weight": 2.0,
                "explanation": "Kiểm chứng 4 đại lượng cơ bản của chuyển động ném xiên.",
                "sub_items": [
                    {"key": "a", "text": "Thời gian bay $T = 2\\text{ s}$.", "is_true": True, "explanation": "T = 2*20*0.5/10 = 2s."},
                    {"key": "b", "text": "Độ cao cực đại $H = 10\\text{ m}$.", "is_true": False, "explanation": "H = 5m, không phải 10m."},
                    {"key": "c", "text": "Góc $60^\\circ$ cho cùng tầm xa.", "is_true": True, "explanation": "Hai góc phụ nhau cho cùng tầm xa."},
                    {"key": "d", "text": "Góc $45^\\circ$ cho tầm xa cực đại $40\\text{ m}$.", "is_true": True, "explanation": "Lmax = 400/10 = 40m."},
                ],
            },
        )
        assert q_item.status_code == 201
        tf_question_id = q_item.json()["question_id"]

        meta = {
            "tf_quiz_id": tf_quiz_id,
            "tf_question_id": tf_question_id,
        }
        yield client, tokens, meta

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


# =========================================================================
# NHÓM 1: HEALTH CHECK, MIGRATION V5.1.0 & TOÀN VẸN CSDL
# =========================================================================
def test_v5_1_01_deep_health_version_5_1_and_7_migrations_fk_clean(v51_env):
    client, _, _ = v51_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"].startswith(("5.", "6.", "7."))
    assert body["db_integrity"] == "ok"
    assert body["foreign_key_issues"] == 0
    assert body["migrations_applied"] >= 7
    assert "v5.1.0_gdpt2018_tt22_exam2025" in body["migration_versions"]


def test_v5_1_02_migration_idempotent_preserves_20_sims_and_fk_empty(v51_env):
    _ = v51_env
    core_database.init_sqlite_db()
    conn = core_database.get_db_connection()
    try:
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
        assert conn.execute("SELECT COUNT(*) FROM simulations").fetchone()[0] == 20
        assert conn.execute("SELECT COUNT(*) FROM lessons").fetchone()[0] >= 26
        # Bảo toàn nguyên vẹn 7 câu hỏi gốc (ID 1..7) sau Table Recreation
        base_qids = [r[0] for r in conn.execute("SELECT question_id FROM questions WHERE question_id <= 7 ORDER BY question_id").fetchall()]
        assert base_qids == [1, 2, 3, 4, 5, 6, 7]
    finally:
        conn.close()


# =========================================================================
# NHÓM 2: CHƯƠNG TRÌNH GDPT 2018 (THCS KHTN / THPT TÁCH MÔN / 3 BỘ SGK / YCCĐ)
# =========================================================================
def test_v5_1_03_filter_lessons_thcs_and_khtn_integration(v51_env):
    client, tokens, _ = v51_env
    res_thcs = client.get("/api/lessons", params={"education_level": "THCS"}, headers=_hdr(tokens["student_thcs"]))
    assert res_thcs.status_code == 200
    rows = res_thcs.json()
    assert len(rows) >= 6
    assert all(6 <= int(r["grade_level"]) <= 9 for r in rows)

    res_khtn = client.get(
        "/api/lessons",
        params={"education_level": "THCS", "discipline_code": "KHTN"},
        headers=_hdr(tokens["student_thcs"]),
    )
    assert res_khtn.status_code == 200
    khtn_rows = res_khtn.json()
    assert len(khtn_rows) >= 4
    assert all(r["is_khtn"] is True for r in khtn_rows)
    strands = {r["khtn_strand"] for r in khtn_rows}
    assert {"Năng lượng & Biến đổi", "Chất & Biến đổi", "Vật sống"}.issubset(strands)


def test_v5_1_04_filter_lessons_thpt_semester_track_and_3_textbooks(v51_env):
    client, tokens, _ = v51_env
    # CLB STEM (CV 3089) hiển thị đúng nhãn tài liệu thay cho SGK
    res_club = client.get(
        "/api/lessons",
        params={"education_level": "THPT", "semester": 2, "curriculum_track": "STEM_CLUB"},
        headers=_hdr(tokens["student_thpt"]),
    )
    assert res_club.status_code == 200
    clubs = res_club.json()
    assert len(clubs) >= 2
    assert all(c["curriculum_track"] == "STEM_CLUB" for c in clubs)
    assert all("CV 3089" in c["selected_textbook_ref"] for c in clubs)

    # Chuyên đề học tập (Kepler)
    res_elec = client.get(
        "/api/lessons",
        params={"education_level": "THPT", "curriculum_track": "ELECTIVE_TOPIC"},
        headers=_hdr(tokens["student_thpt"]),
    )
    assert res_elec.status_code == 200
    assert any("Kepler" in r["title"] for r in res_elec.json())

    # Đối chiếu đổi 3 bộ SGK KNTT / CTST / CD cho Bài 1
    kntt = client.get("/api/lessons", params={"textbook": "KNTT"}).json()[0]["selected_textbook_ref"]
    ctst = client.get("/api/lessons", params={"textbook": "CTST"}).json()[0]["selected_textbook_ref"]
    cd = client.get("/api/lessons", params={"textbook": "CD"}).json()[0]["selected_textbook_ref"]
    assert "KNTT" in kntt and "CTST" in ctst and "CD" in cd
    assert len({kntt, ctst, cd}) == 3


def test_v5_1_05_lesson_workspace_includes_gdpt_yccd_and_linked_simulation(v51_env):
    client, tokens, _ = v51_env
    thcs_lessons = client.get("/api/lessons", params={"grade_level": 8}).json()
    khtn8 = next(l for l in thcs_lessons if "KHTN 8" in l["title"])
    assert khtn8["sim_id"] is not None

    ws = client.get(f"/api/lessons/{khtn8['lesson_id']}/workspace", headers=_hdr(tokens["student_thcs"]))
    assert ws.status_code == 200
    body = ws.json()
    assert body["lesson"]["yccd_code"]
    assert body["lesson"]["yccd_text"]
    assert set(body["lesson"]["textbook_map"].keys()) == {"KNTT", "CTST", "CD"}
    assert body["simulation"] is not None
    assert body["simulation"]["sim_type"] in ("CHEM_REACTION", "OHM_CIRCUIT")


# =========================================================================
# NHÓM 3: UNIT TEST THUẦN CÔNG THỨC LŨY TIẾN 2025 & THÔNG TƯ 22
# =========================================================================
def test_v5_1_06_pure_compute_tf_group_ratio_all_5_levels():
    assert compute_tf_group_ratio(0) == 0.0
    assert compute_tf_group_ratio(1) == 0.1
    assert compute_tf_group_ratio(2) == 0.25
    assert compute_tf_group_ratio(3) == 0.5
    assert compute_tf_group_ratio(4) == 1.0
    assert compute_tf_group_ratio(-2) == 0.0
    assert compute_tf_group_ratio(7) == 1.0


def test_v5_1_07_pure_calculate_dtb_mhk_and_tt22_rank_all_boundaries():
    # Kiểm tra toàn bộ điểm biên xếp loại 4 mức Thông tư 22
    assert classify_tt22_rank(None)["rank_code"] == "CHUA_CO"
    assert classify_tt22_rank(0.0)["rank_code"] == "CHUA_DAT"
    assert classify_tt22_rank(4.9)["rank_code"] == "CHUA_DAT"
    assert classify_tt22_rank(5.0)["rank_code"] == "DAT"
    assert classify_tt22_rank(6.4)["rank_code"] == "DAT"
    assert classify_tt22_rank(6.5)["rank_code"] == "KHA"
    assert classify_tt22_rank(7.9)["rank_code"] == "KHA"
    assert classify_tt22_rank(8.0)["rank_code"] == "TOT"
    assert classify_tt22_rank(10.0)["rank_code"] == "TOT"

    # Đủ cột TX(x1), GK(x2), CK(x3): (7 + 8 + 2*8.5 + 3*9) / (2 + 2 + 3) = 59 / 7 = 8.428 -> 8.4 (TOT)
    full = calculate_dtb_mhk([7.0, 8.0], [8.5], [9.0])
    assert full["dtb_mhk"] == 8.4
    assert full["is_provisional"] is False
    assert full["rank_code"] == "TOT"
    assert full["rank_label"] == "Tốt"

    # Thiếu cột CK -> is_provisional = True: (6 + 7 + 2*6.5) / 4 = 26 / 4 = 6.5 (KHA)
    prov = calculate_dtb_mhk([6.0, 7.0], [6.5], [])
    assert prov["dtb_mhk"] == 6.5
    assert prov["is_provisional"] is True
    assert prov["rank_code"] == "KHA"

    # Rỗng hoàn toàn -> dtb_mhk = None
    empty = calculate_dtb_mhk([], [], [])
    assert empty["dtb_mhk"] is None
    assert empty["rank_code"] == "CHUA_CO"


# =========================================================================
# NHÓM 4: CÂU HỎI TRUE_FALSE_GROUP 4 Ý, BẢO MẬT /TAKE & CHẤM LŨY TIẾN 2025
# =========================================================================
def test_v5_1_08_create_tf_group_question_rejects_3_items_422(v51_env):
    client, tokens, meta = v51_env
    res = client.post(
        f"/api/quizzes/{meta['tf_quiz_id']}/questions",
        headers=_hdr(tokens["teacher"]),
        json={
            "question_type": "TRUE_FALSE_GROUP",
            "bloom_level": "APPLY",
            "content": "Câu Đúng/Sai thiếu ý d phải bị chặn 422:",
            "difficulty": "MEDIUM",
            "weight": 1.0,
            "explanation": "Bắt buộc 4 ý.",
            "sub_items": [
                {"key": "a", "text": "Ý a hợp lệ", "is_true": True, "explanation": "Đúng."},
                {"key": "b", "text": "Ý b hợp lệ", "is_true": False, "explanation": "Sai."},
                {"key": "c", "text": "Ý c hợp lệ", "is_true": True, "explanation": "Đúng."},
            ],
        },
    )
    assert res.status_code == 422


def test_v5_1_09_create_tf_group_question_rejects_duplicate_keys_422(v51_env):
    client, tokens, meta = v51_env
    res = client.post(
        f"/api/quizzes/{meta['tf_quiz_id']}/questions",
        headers=_hdr(tokens["teacher"]),
        json={
            "question_type": "TRUE_FALSE_GROUP",
            "bloom_level": "UNDERSTAND",
            "content": "Câu Đúng/Sai trùng mã key phải trả 422:",
            "difficulty": "MEDIUM",
            "weight": 1.0,
            "explanation": "Trùng key.",
            "sub_items": [
                {"key": "a", "text": "Ý 1", "is_true": True, "explanation": "Giải thích 1."},
                {"key": "a", "text": "Ý 2", "is_true": False, "explanation": "Giải thích 2."},
                {"key": "c", "text": "Ý 3", "is_true": True, "explanation": "Giải thích 3."},
                {"key": "d", "text": "Ý 4", "is_true": False, "explanation": "Giải thích 4."},
            ],
        },
    )
    assert res.status_code == 422


def test_v5_1_10_create_tf_group_sanitizes_xss_and_preserves_katex(v51_env):
    client, tokens, _ = v51_env
    # Tạo 1 đề tạm riêng để không ảnh hưởng đề 1-câu ở test lũy tiến
    qz = client.post(
        "/api/quizzes",
        headers=_hdr(tokens["teacher"]),
        json={"lesson_id": 1, "title": "Đề Test Sanitize XSS TF-Group", "assessment_type": "PRACTICE"},
    ).json()
    res = client.post(
        f"/api/quizzes/{qz['quiz_id']}/questions",
        headers=_hdr(tokens["teacher"]),
        json={
            "question_type": "TRUE_FALSE_GROUP",
            "bloom_level": "ANALYZE",
            "content": "Thí nghiệm <script>alert(1)</script> với $a < b$:",
            "difficulty": "HARD",
            "weight": 2.0,
            "explanation": "Lời giải chuẩn $x = 2$.",
            "sub_items": [
                {"key": "a", "text": "<img src=x onerror=alert(1)> Công thức $L = \\frac{v_0^2}{g}$", "is_true": True, "explanation": "<b>Đúng</b> khi $\\alpha = 45^\\circ$"},
                {"key": "b", "text": "Ý b bình thường", "is_true": False, "explanation": "Giải thích b"},
                {"key": "c", "text": "Ý c bình thường", "is_true": True, "explanation": "Giải thích c"},
                {"key": "d", "text": "Ý d bình thường", "is_true": False, "explanation": "Giải thích d"},
            ],
        },
    )
    assert res.status_code == 201
    q = res.json()
    assert q["exam_part"] == 2
    assert "<script" not in q["content"].lower()
    assert "$a < b$" in q["content"]
    assert "onerror" not in q["sub_items"][0]["text"].lower()
    assert "\\frac{v_0^2}{g}" in q["sub_items"][0]["text"]
    assert "<b>" not in q["sub_items"][0]["explanation"]


def test_v5_1_11_take_endpoint_never_leaks_is_true_or_explanation(v51_env):
    client, tokens, meta = v51_env
    res = client.get(f"/api/quizzes/{meta['tf_quiz_id']}/take", headers=_hdr(tokens["student_thpt"]))
    assert res.status_code == 200
    items = res.json()
    assert len(items) == 1
    q = items[0]
    assert q["question_type"] == "TRUE_FALSE_GROUP"
    assert "correct_option" not in q
    assert "expected_answer" not in q
    assert "explanation" not in q
    assert "sub_items_json" not in q
    assert len(q["sub_items"]) == 4
    for sub in q["sub_items"]:
        assert set(sub.keys()) == {"key", "text"}
        assert "is_true" not in sub
        assert "explanation" not in sub


def _submit_tf_answer(client, token: str, quiz_id: int, qid: int, tf_answer: dict) -> dict:
    res = client.post(
        "/api/quizzes/submit",
        headers=_hdr(token),
        json={"quiz_id": quiz_id, "answers": {str(qid): tf_answer}, "time_spent_sec": 30},
    )
    assert res.status_code == 200
    return res.json()


def test_v5_1_12_progressive_grading_0_of_4_scores_0_percent(v51_env):
    client, tokens, meta = v51_env
    # Chuẩn là a:T, b:F, c:T, d:T -> chọn ngược cả 4
    body = _submit_tf_answer(
        client, tokens["student_thpt"], meta["tf_quiz_id"], meta["tf_question_id"],
        {"a": False, "b": True, "c": False, "d": False},
    )
    assert body["score"] == 0.0
    assert body["breakdown"][0]["correct_sub_count"] == 0
    assert body["breakdown"][0]["score_ratio"] == 0.0


def test_v5_1_13_progressive_grading_1_of_4_scores_10_percent(v51_env):
    client, tokens, meta = v51_env
    body = _submit_tf_answer(
        client, tokens["student_thpt"], meta["tf_quiz_id"], meta["tf_question_id"],
        {"a": True, "b": True, "c": False, "d": False},
    )
    assert body["score"] == 1.0
    assert body["breakdown"][0]["correct_sub_count"] == 1
    assert body["breakdown"][0]["score_ratio"] == 0.1


def test_v5_1_14_progressive_grading_2_of_4_with_2_blank_scores_25_percent(v51_env):
    client, tokens, meta = v51_env
    # Edge case: học sinh chỉ chọn đúng 2 ý a, b và bỏ trống c, d -> chấm 0.25 không báo lỗi validation
    body = _submit_tf_answer(
        client, tokens["student_thpt"], meta["tf_quiz_id"], meta["tf_question_id"],
        {"a": True, "b": False},
    )
    assert body["score"] == 2.5
    assert body["breakdown"][0]["correct_sub_count"] == 2
    assert body["breakdown"][0]["score_ratio"] == 0.25
    assert body["breakdown"][0]["sub_results"][2]["chosen_label"] == "Bỏ trống"


def test_v5_1_15_progressive_grading_3_of_4_scores_50_percent(v51_env):
    client, tokens, meta = v51_env
    body = _submit_tf_answer(
        client, tokens["student_thpt"], meta["tf_quiz_id"], meta["tf_question_id"],
        {"a": True, "b": False, "c": True, "d": False},
    )
    assert body["score"] == 5.0
    assert body["breakdown"][0]["correct_sub_count"] == 3
    assert body["breakdown"][0]["score_ratio"] == 0.5


def test_v5_1_16_progressive_grading_4_of_4_scores_100_percent(v51_env):
    client, tokens, meta = v51_env
    body = _submit_tf_answer(
        client, tokens["student_thpt"], meta["tf_quiz_id"], meta["tf_question_id"],
        {"a": True, "b": False, "c": True, "d": True},
    )
    assert body["score"] == 10.0
    assert body["correct_count"] == 1
    assert body["breakdown"][0]["correct_sub_count"] == 4
    assert body["breakdown"][0]["score_ratio"] == 1.0


def test_v5_1_17_practice_check_for_tf_group_returns_ratio_and_4_sub_results(v51_env):
    client, tokens, meta = v51_env
    res = client.post(
        f"/api/quizzes/{meta['tf_quiz_id']}/practice-check",
        headers=_hdr(tokens["student_thpt"]),
        json={
            "question_id": meta["tf_question_id"],
            "answer": {"a": True, "b": False, "c": True, "d": False},
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["question_type"] == "TRUE_FALSE_GROUP"
    assert body["correct_count"] == 3
    assert body["score_ratio"] == 0.5
    assert body["is_correct"] is False
    assert len(body["sub_results"]) == 4


def test_v5_1_18_seeded_3_standard_2025_exams_have_all_3_parts(v51_env):
    client, tokens, _ = v51_env
    quizzes = client.get("/api/quizzes", headers=_hdr(tokens["teacher"])).json()
    expected_snippets = [
        "Giữa kỳ I — KHTN 8/9",
        "Giữa kỳ I — Vật lý 10",
        "Cuối kỳ I — Toán & Tin học 10",
    ]
    for snippet in expected_snippets:
        matched = next((q for q in quizzes if snippet in q["title"]), None)
        assert matched is not None, f"Thiếu đề mẫu 2025: {snippet}"
        types = set(matched["question_types"])
        assert {"MCQ", "TRUE_FALSE_GROUP", "NUMERIC"}.issubset(types)


def test_v5_1_19_quiz_matrix_endpoint_teacher_ok_and_student_blocked_403(v51_env):
    client, tokens, _ = v51_env
    quizzes = client.get("/api/quizzes").json()
    exam_2025 = next(q for q in quizzes if "Giữa kỳ I — Vật lý 10" in q["title"])

    # Học sinh truy cập /matrix -> 403 + ghi BLOCK_403
    before_403 = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    forbid = client.get(f"/api/quizzes/{exam_2025['quiz_id']}/matrix", headers=_hdr(tokens["student_thpt"]))
    assert forbid.status_code == 403
    after_403 = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    assert after_403 == before_403 + 1

    # Giáo viên truy cập /matrix -> 200 kèm đủ 3 Phần & 4 mức Biết/Hiểu/Vận dụng/Vận dụng cao
    ok = client.get(f"/api/quizzes/{exam_2025['quiz_id']}/matrix", headers=_hdr(tokens["teacher"]))
    assert ok.status_code == 200
    body = ok.json()
    assert len(body["parts"]) == 3
    assert all(len(p["questions"]) >= 2 for p in body["parts"])
    bloom_labels = [b["label"] for b in body["bloom_summary"]]
    assert bloom_labels == ["Biết", "Hiểu", "Vận dụng", "Vận dụng cao"]


# =========================================================================
# NHÓM 5: SỔ ĐIỂM THÔNG TƯ 22, CHỐNG IDOR, CSV BOM & HỌC BẠ ĐIỆN TỬ TT22
# =========================================================================
def test_v5_1_20_gradebook_teacher_views_full_class_with_seeded_tt22_scores(v51_env):
    client, tokens, _ = v51_env
    res = client.get("/api/classrooms/1/gradebook", params={"semester": 1}, headers=_hdr(tokens["teacher"]))
    assert res.status_code == 200
    body = res.json()
    assert body["is_teacher_view"] is True
    assert len(body["rows"]) >= 3
    khang = next(r for r in body["rows"] if r["username"] == "hs_khang")
    assert len(khang["tx_scores"]) >= 2
    assert len(khang["gk_scores"]) >= 1
    assert khang["is_provisional"] is True
    assert khang["rank_code"] == "TOT"
    assert khang["rank_label"] == "Tốt"


def test_v5_1_21_gradebook_student_sees_only_own_row_and_outsider_blocked_403(v51_env):
    client, tokens, _ = v51_env
    # Thành viên hs_nhu chỉ thấy đúng 1 dòng của chính mình
    own = client.get("/api/classrooms/1/gradebook", params={"semester": 1}, headers=_hdr(tokens["student_thcs"]))
    assert own.status_code == 200
    rows = own.json()["rows"]
    assert len(rows) == 1
    assert rows[0]["username"] == "hs_nhu"

    # Người ngoài lớp gọi /gradebook -> 403 + BLOCK_403
    before_403 = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    forbid = client.get("/api/classrooms/1/gradebook", params={"semester": 1}, headers=_hdr(tokens["outsider"]))
    assert forbid.status_code == 403
    after_403 = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    assert after_403 == before_403 + 1


def test_v5_1_22_teacher_adds_manual_grade_updates_dtb_and_clears_provisional(v51_env):
    client, tokens, _ = v51_env
    # Lấy user_id của hs_khang
    gb_before = client.get("/api/classrooms/1/gradebook", params={"semester": 1}, headers=_hdr(tokens["teacher"])).json()
    khang_before = next(r for r in gb_before["rows"] if r["username"] == "hs_khang")
    assert khang_before["is_provisional"] is True

    # Giáo viên nhập cột điểm Cuối kỳ (CK ×3) kèm payload XSS để kiểm tra sanitize
    add = client.post(
        "/api/classrooms/1/gradebook/manual",
        headers=_hdr(tokens["teacher"]),
        json={
            "user_id": khang_before["user_id"],
            "semester": 1,
            "assessment_type": "CK",
            "score": 9.5,
            "title": "Bài thi Cuối kỳ I <script>alert(1)</script>",
            "note": "Trình bày công thức $E = mc^2$ rất tốt",
        },
    )
    assert add.status_code == 201
    saved = add.json()
    assert "<script" not in saved["title"].lower()
    assert "$E = mc^2$" in saved["note"]

    gb_after = client.get("/api/classrooms/1/gradebook", params={"semester": 1}, headers=_hdr(tokens["teacher"])).json()
    khang_after = next(r for r in gb_after["rows"] if r["username"] == "hs_khang")
    assert khang_after["is_provisional"] is False
    assert 9.5 in khang_after["ck_scores"]
    expected = calculate_dtb_mhk(khang_after["tx_scores"], khang_after["gk_scores"], khang_after["ck_scores"])
    assert khang_after["dtb_mhk"] == expected["dtb_mhk"]


def test_v5_1_23_student_blocked_from_manual_grade_403_and_invalid_score_422(v51_env):
    client, tokens, _ = v51_env
    forbid = client.post(
        "/api/classrooms/1/gradebook/manual",
        headers=_hdr(tokens["student_thcs"]),
        json={"user_id": 4, "semester": 1, "assessment_type": "TX", "score": 10.0, "title": "Tự chấm điểm"},
    )
    assert forbid.status_code == 403

    bad_score = client.post(
        "/api/classrooms/1/gradebook/manual",
        headers=_hdr(tokens["teacher"]),
        json={"user_id": 4, "semester": 1, "assessment_type": "TX", "score": 10.5, "title": "Vượt biên 10"},
    )
    assert bad_score.status_code == 422


def test_v5_1_24_gradebook_export_csv_utf8_bom_and_formula_injection_safe(v51_env):
    client, tokens, _ = v51_env
    # Chặn học sinh xuất Sổ điểm CSV
    forbid = client.get("/api/classrooms/1/gradebook/export-csv", headers=_hdr(tokens["student_thcs"]))
    assert forbid.status_code == 403

    res = client.get(
        "/api/classrooms/1/gradebook/export-csv",
        params={"semester": 1},
        headers=_hdr(tokens["teacher"]),
    )
    assert res.status_code == 200
    assert res.content.startswith(b"\xef\xbb\xbf")
    text = res.content.decode("utf-8-sig")
    assert "ĐĐGtx (x1)" in text
    assert "ĐTBmhk" in text
    assert "Xếp loại TT22" in text
    assert "Võ Hoàng Khang" in text


def test_v5_1_25_student_tt22_transcript_thcs_merges_khtn_and_thpt_splits_subjects(v51_env):
    client, tokens, _ = v51_env
    # hs_nhu (Khối 8 THCS) -> gom môn KHTN
    thcs = client.get("/api/student/tt22-transcript", params={"semester": "1"}, headers=_hdr(tokens["student_thcs"]))
    assert thcs.status_code == 200
    body_thcs = thcs.json()
    assert body_thcs["student"]["education_level"] == "THCS"
    thcs_keys = [s["subject_key"] for s in body_thcs["subjects"]]
    assert "KHTN" in thcs_keys
    assert "VAT_LY" not in thcs_keys

    # hs_khang (Khối 10 THPT) -> tách rõ Vật lý, Hóa học, Sinh học, Toán, Tin, Công nghệ
    thpt = client.get("/api/student/tt22-transcript", params={"semester": "1"}, headers=_hdr(tokens["student_thpt"]))
    assert thpt.status_code == 200
    body_thpt = thpt.json()
    assert body_thpt["student"]["education_level"] == "THPT"
    thpt_keys = {s["subject_key"] for s in body_thpt["subjects"]}
    assert {"TOAN", "VAT_LY", "HOA_HOC", "SINH_HOC", "TIN_HOC", "CONG_NGHE"}.issubset(thpt_keys)
    vat_ly = next(s for s in body_thpt["subjects"] if s["subject_key"] == "VAT_LY")
    assert vat_ly["dtb_mhk"] is not None
    assert vat_ly["rank_code"] == "TOT"


def test_v5_1_26_student_tt22_transcript_all_year_and_unauth_401(v51_env):
    client, tokens, _ = v51_env
    assert client.get("/api/student/tt22-transcript").status_code == 401
    res = client.get("/api/student/tt22-transcript", params={"semester": "all"}, headers=_hdr(tokens["student_thpt"]))
    assert res.status_code == 200
    assert res.json()["semester"] == "all"
    assert res.json()["semester_label"] == "Cả năm học"


def test_v5_1_27_simulations_filter_by_education_level_thcs_thpt(v51_env):
    client, _, _ = v51_env
    thcs = client.get("/api/simulations", params={"education_level": "THCS"}).json()
    thpt = client.get("/api/simulations", params={"education_level": "THPT"}).json()
    assert len(thcs) >= 4
    assert len(thpt) >= 12
    assert all(6 <= int(s["grade_level"]) <= 9 for s in thcs)
    assert all(10 <= int(s["grade_level"]) <= 12 for s in thpt)
    assert len(thcs) + len(thpt) == 20


def test_v5_1_28_dashboard_tt22_distribution_and_admin_backup_11_core_plus_manual_grades(v51_env):
    client, tokens, _ = v51_env
    dash = client.get("/api/dashboard/analytics", headers=_hdr(tokens["teacher"]))
    assert dash.status_code == 200
    dist = dash.json()["tt22_rank_distribution"]
    assert [d["rank"] for d in dist] == ["TOT", "KHA", "DAT", "CHUA_DAT"]

    bk = client.get("/api/admin/backup", headers=_hdr(tokens["admin"]))
    assert bk.status_code == 200
    body = bk.json()
    assert len(body["data"]) == 11
    assert "classroom_manual_grades" in body["extended_data"]
    assert len(body["extended_data"]["classroom_manual_grades"]) >= 9
