"""
Bộ kiểm thử tự động V8.0-B — Mở rộng Kho Học liệu Toàn diện (50 bài 5E, 21 đề 2025, 30 bài Coding,
30 bài English), AI Chấm Bài Viết Tiếng Anh 4 Tiêu chí (English Writing Coach) & Liên thông Toàn Hệ thống.

Phủ 23 Test Case toàn diện:
- Migration v8.0.1_content_writing_integration idempotent, 0 lỗi FK, đồng bộ hs_nhu grade_level=8 KNTT.
- Đủ >= 48 bài 5E (50 bài), mỗi môn trong 8 môn STEM có >= 6 bài phủ cả THCS (6-9) & THPT (10-12),
  đủ YCCĐ và 3 bộ SGK KNTT/CTST/CD.
- Đủ >= 20 đề (21 đề) / >= 120 câu hỏi (126 câu) cấu trúc 2025 (MCQ, TRUE_FALSE_GROUP 4 ý, NUMERIC, FILL_BLANK)
  và đủ 4 bậc Bloom.
- Coding Academy đạt 30 bài (6 bài/nhánh) / >= 65 bài tập; English Studio đạt 30 bài / >= 90 bài tập.
- AI Writing Coach: 6 đề mẫu, chấm 4 tiêu chí thang 9.0 (IELTS) & 10.0 (VSTEP/THPT), bắt lỗi kinh điển
  người Việt (`although...but`, `because...so`, `I am go`, `people is`, `more better`, `informations`),
  chặn < 20 từ & > 1500 từ (422), cộng +20 XP (tối đa 3 lần/ngày), chống XSS & IDOR lịch sử.
- Tìm kiếm toàn cục (/api/search) tìm xuyên suốt 6 phân hệ & chống rò rỉ IDOR tài liệu cá nhân.
- Học bạ Điện tử (/api/student/portfolio) liên thông `extended_achievements` (Coding + English Nói/Viết + Docs).
- Local Vector RAG lập chỉ mục đầy đủ ~130 học liệu mới & truy hồi chính xác; Backup giữ đủ 11 bảng gốc + bảng mới.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine import rag_engine  # noqa: E402
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.migrations import MIGRATIONS, run_migrations  # noqa: E402
from app.core.seed_v8_0_b_coding_english import seed_v8_0_b_coding_english  # noqa: E402
from app.core.seed_v8_0_b_stem_expansion import (  # noqa: E402
    V8_0_B_QUIZZES_2025,
    V8_0_B_STEM_LESSONS,
    seed_v8_0_b_stem_expansion,
)
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def v80b_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v80b_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v80b.db"
    core_config.settings.GROQ_API_KEY = ""  # Chạy hoàn toàn ngoại tuyến NLP Rubric & Local Vector RAG
    core_database.init_sqlite_db()
    rag_engine.refresh_index()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for username in (
            "admin_hoang",
            "gv_phuc",
            "hs_nhu",
            "hs_khang",
            "hs_xuatsac",
            "hs_chuyencode",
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


# =============================================================================
# NHÓM 1: MIGRATION V8.0-B, ĐỒNG BỘ HS_NHU & CÂN BẰNG 8 MÔN STEM + ĐỀ 2025
# =============================================================================


def test_v8_0_b_01_migration_idempotent_and_zero_fk_issues(v80b_env):
    assert any(v == "v8.0.1_content_writing_integration" for v, _, _ in MIGRATIONS)
    conn = core_database.get_db_connection()
    try:
        tbl = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='english_writing_submissions'"
        ).fetchone()
        assert tbl is not None
        assert run_migrations(conn) == []
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
    finally:
        conn.close()


def test_v8_0_b_02_hs_nhu_grade_level_synced_to_8_kntt(v80b_env):
    row = BaseRepository.fetch_one(
        "SELECT grade_level, preferred_textbook FROM users WHERE username = 'hs_nhu'"
    )
    assert row["grade_level"] == 8
    assert row["preferred_textbook"] == "KNTT"


def test_v8_0_b_03_stem_5e_at_least_48_lessons_and_every_discipline_at_least_6(v80b_env):
    total_lessons = int(
        BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM lessons WHERE status = 'PUBLISHED'")["c"]
    )
    assert total_lessons >= 48

    rows = BaseRepository.fetch_all(
        """
        SELECT d.code, d.name,
               COUNT(DISTINCT l.lesson_id) AS lesson_cnt,
               SUM(CASE WHEN t.grade_level <= 9 THEN 1 ELSE 0 END) AS thcs_cnt,
               SUM(CASE WHEN t.grade_level >= 10 THEN 1 ELSE 0 END) AS thpt_cnt
        FROM disciplines d
        LEFT JOIN topics t ON t.discipline_id = d.discipline_id
        LEFT JOIN lessons l ON l.topic_id = t.topic_id AND l.status = 'PUBLISHED'
        GROUP BY d.discipline_id
        ORDER BY d.discipline_id
        """
    )
    assert len(rows) == 8
    for r in rows:
        assert int(r["lesson_cnt"]) >= 6, f"Môn {r['code']} chỉ có {r['lesson_cnt']} bài (< 6)"
        assert int(r["thcs_cnt"]) >= 1, f"Môn {r['code']} thiếu bài cấp THCS"
        assert int(r["thpt_cnt"]) >= 1, f"Môn {r['code']} thiếu bài cấp THPT"


def test_v8_0_b_04_all_new_stem_lessons_have_5e_yccd_and_3_textbooks(v80b_env):
    sample_titles = [item["title"] for item in V8_0_B_STEM_LESSONS]
    rows = BaseRepository.fetch_all(
        f"SELECT title, yccd_code, engage_prompt, concept_check_json, textbook_map_json "
        f"FROM lessons WHERE title IN ({','.join(['?'] * len(sample_titles))})",
        tuple(sample_titles),
    )
    assert len(rows) == len(V8_0_B_STEM_LESSONS)
    for r in rows:
        assert r["yccd_code"]
        assert r["engage_prompt"]
        cc = json.loads(r["concept_check_json"])
        assert "question" in cc and len(cc["options"]) >= 3
        tb = json.loads(r["textbook_map_json"])
        assert set(tb.keys()) == {"KNTT", "CTST", "CD"}


def test_v8_0_b_05_quizzes_at_least_20_and_questions_at_least_120_standard_2025(v80b_env):
    quiz_cnt = int(BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM quizzes")["c"])
    q_cnt = int(BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM questions")["c"])
    assert quiz_cnt >= 20
    assert q_cnt >= 120

    for exam in V8_0_B_QUIZZES_2025:
        qrow = BaseRepository.fetch_one("SELECT quiz_id, exam_format FROM quizzes WHERE title = ?", (exam["title"],))
        assert qrow is not None and qrow["exam_format"] == "STANDARD_2025"
        qs = BaseRepository.fetch_all(
            "SELECT question_type, bloom_level, sub_items_json FROM questions WHERE quiz_id = ?",
            (qrow["quiz_id"],),
        )
        types = {q["question_type"] for q in qs}
        blooms = {q["bloom_level"] for q in qs}
        assert {"MCQ", "TRUE_FALSE_GROUP", "NUMERIC", "FILL_BLANK"}.issubset(types)
        assert {"REMEMBER", "UNDERSTAND", "APPLY", "ANALYZE"}.issubset(blooms)
        for q in qs:
            if q["question_type"] == "TRUE_FALSE_GROUP":
                subs = json.loads(q["sub_items_json"])
                assert len(subs) == 4
                assert [s["code"] for s in subs] == ["a", "b", "c", "d"]


# =============================================================================
# NHÓM 2: MỞ RỘNG CODING ACADEMY (30 BÀI / 65+ BÀI TẬP) & ENGLISH (30 BÀI / 90+ BÀI TẬP)
# =============================================================================


def test_v8_0_b_06_coding_expanded_to_30_lessons_and_65plus_exercises(v80b_env):
    client, tokens = v80b_env
    tracks = client.get("/api/coding/tracks", headers=_hdr(tokens["hs_nhu"])).json()
    assert len(tracks) == 5
    for tr in tracks:
        assert tr["total_lessons"] == 6
    assert sum(tr["total_lessons"] for tr in tracks) == 30
    assert sum(tr["total_exercises"] for tr in tracks) >= 65

    # Kiểm chứng chi tiết và nộp thử 1 bài tập mới của Python V8.0-B
    detail = client.get("/api/coding/lessons/py-05-tap-tin-va-ngoai-le", headers=_hdr(tokens["hs_nhu"])).json()
    assert len(detail["exercises"]) == 3
    ex_id = detail["exercises"][0]["exercise_id"]
    chk = client.post(
        f"/api/coding/exercises/{ex_id}/check",
        json={"answer": "-1"},
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert chk.status_code == 200 and chk.json()["is_correct"] is True


def test_v8_0_b_07_english_expanded_to_30_lessons_and_90plus_exercises(v80b_env):
    client, tokens = v80b_env
    lessons = client.get("/api/english/lessons", headers=_hdr(tokens["hs_nhu"])).json()
    assert len(lessons) == 30
    assert sum(l["exercise_count"] for l in lessons) >= 90

    # Kiểm chứng chi tiết và nộp thử 1 bài tập mới của VSTEP B2 Essay
    detail = client.get("/api/english/lessons/en-cert-06-vstep-b2-opinion-essay", headers=_hdr(tokens["hs_nhu"])).json()
    assert detail["cert_code"] == "VSTEP" and len(detail["exercises"]) == 3
    ex_id = detail["exercises"][0]["exercise_id"]
    chk = client.post(
        f"/api/english/exercises/{ex_id}/check",
        json={"answer": "In conclusion,"},
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert chk.status_code == 200 and chk.json()["is_correct"] is True


# =============================================================================
# NHÓM 3: AI CHẤM BÀI VIẾT TIẾNG ANH 4 TIÊU CHÍ (ENGLISH WRITING COACH)
# =============================================================================


def test_v8_0_b_08_writing_prompts_returns_6_curated_prompts(v80b_env):
    client, tokens = v80b_env
    res = client.get("/api/english/writing/prompts", headers=_hdr(tokens["hs_nhu"]))
    assert res.status_code == 200
    prompts = res.json()
    assert len(prompts) == 6
    exam_types = {p["exam_type"] for p in prompts}
    assert {"IELTS_TASK2", "VSTEP_LETTER", "VSTEP_ESSAY", "THPT_PARAGRAPH"} == exam_types
    for p in prompts:
        assert len(p["outline_vi"]) >= 3
        assert len(p["suggested_vocab"]) >= 5
        assert len(p["model_sample"]) >= 80


def test_v8_0_b_09_writing_evaluate_ielts_4_criteria_and_band_scale(v80b_env):
    client, tokens = v80b_env
    strong_essay = (
        "Artificial intelligence is transforming modern education; however, it should act as an assistive tool "
        "rather than replacing classroom teachers. On the one hand, AI platforms provide personalized learning "
        "and instant feedback, which significantly helps students overcome knowledge gaps in STEM subjects.\n\n"
        "Furthermore, interactive simulations foster critical thinking and make abstract scientific laws much "
        "more accessible. On the other hand, human educators remain indispensable because they cultivate empathy, "
        "ethical values, and teamwork skills among teenagers.\n\n"
        "In conclusion, combining data-driven AI technology with compassionate human mentorship produces the most "
        "effective and sustainable learning outcomes for every student."
    )
    res = client.post(
        "/api/english/writing/evaluate",
        json={
            "exam_type": "IELTS_TASK2",
            "prompt_id": "ielts-ai-education",
            "prompt_title": "AI in Education",
            "essay_text": strong_essay,
        },
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["ai_source"] == "NLP_RUBRIC_LOCAL"
    assert body["scale_max"] == 9.0
    assert 0.0 < body["overall_score"] <= 9.0
    assert body["word_count"] >= 90
    cs = body["criteria_scores"]
    assert set(cs.keys()) == {"task_response", "coherence_cohesion", "lexical_resource", "grammar_accuracy"}
    assert all(0.0 < float(v) <= 9.0 for v in cs.values())
    assert len(body["strengths_vi"]) >= 1
    assert len(body["improvements_vi"]) >= 1
    assert len(body["upgraded_sample"]) >= 80
    assert body["xp_earned"] == 20


def test_v8_0_b_10_writing_evaluate_catches_vietnamese_errors_although_but_i_am_go(v80b_env):
    client, tokens = v80b_env
    flawed_essay = (
        "Although online learning is very good, but many people is still distracted at home. "
        "Because i am study late at night, so I am go to school tired every students. "
        "My teacher gave me useful informations and said this method is more better than before"
    )
    res = client.post(
        "/api/english/writing/evaluate",
        json={
            "exam_type": "VSTEP_ESSAY",
            "prompt_id": "vstep-essay-online-learning",
            "prompt_title": "Online learning advantages and disadvantages",
            "essay_text": flawed_essay,
        },
        headers=_hdr(tokens["hs_khang"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["scale_max"] == 10.0
    corrs = body["inline_corrections"]
    assert len(corrs) >= 4
    joined_orig = " | ".join(c["original"].lower() for c in corrs)
    assert "although" in joined_orig and "but" in joined_orig
    assert "i am go" in joined_orig or "i am study" in joined_orig
    assert "people is" in joined_orig or "more better" in joined_orig or "informations" in joined_orig


def test_v8_0_b_11_writing_evaluate_clean_essay_scores_higher_than_flawed(v80b_env):
    client, tokens = v80b_env
    clean_text = (
        "Developing consistent study habits is essential for high school students to achieve sustainable academic performance. "
        "Firstly, creating a balanced daily schedule prevents cramming and strengthens concentration. "
        "Furthermore, applying spaced repetition and active recall helps learners retain complex scientific formulas efficiently. "
        "Consequently, students feel more confident and well-prepared before major examinations."
    )
    weak_text = (
        "Although study is very good, but I am go to class late and people is lazy. "
        "Because homework is hard, so he have many advices and more better things to play game"
    )
    r_clean = client.post(
        "/api/english/writing/evaluate",
        json={"exam_type": "THPT_PARAGRAPH", "prompt_title": "Study habits", "essay_text": clean_text},
        headers=_hdr(tokens["hs_xuatsac"]),
    ).json()
    r_weak = client.post(
        "/api/english/writing/evaluate",
        json={"exam_type": "THPT_PARAGRAPH", "prompt_title": "Study habits", "essay_text": weak_text},
        headers=_hdr(tokens["hs_xuatsac"]),
    ).json()
    assert r_clean["overall_score"] > r_weak["overall_score"] + 1.0
    assert r_clean["criteria_scores"]["grammar_accuracy"] > r_weak["criteria_scores"]["grammar_accuracy"]


def test_v8_0_b_12_writing_evaluate_blocks_too_short_422_and_too_long_422(v80b_env):
    client, tokens = v80b_env
    short_res = client.post(
        "/api/english/writing/evaluate",
        json={"exam_type": "THPT_PARAGRAPH", "prompt_title": "Short test", "essay_text": "Hello world too short essay."},
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert short_res.status_code == 422

    too_long = " ".join(["technology"] * 1550)
    long_res = client.post(
        "/api/english/writing/evaluate",
        json={"exam_type": "IELTS_TASK2", "prompt_title": "Too long", "essay_text": too_long},
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert long_res.status_code == 422


def test_v8_0_b_13_writing_evaluate_awards_20_xp_and_caps_3_per_day(v80b_env):
    client, tokens = v80b_env
    essay_60w = (
        "Online learning provides great flexibility for Vietnamese high school students who want to review "
        "science and mathematics lessons after class. Furthermore, digital simulations allow learners to run "
        "physics and chemistry experiments safely at home without expensive laboratory equipment. "
        "However, students must maintain strong self-discipline to avoid distractions from social media notifications. "
        "In conclusion, balanced online study greatly enhances academic progress and independent thinking skills."
    )
    xp_list = []
    for i in range(4):
        res = client.post(
            "/api/english/writing/evaluate",
            json={
                "exam_type": "VSTEP_ESSAY",
                "prompt_title": f"XP Cap Essay {i + 1}",
                "essay_text": essay_60w,
            },
            headers=_hdr(tokens["hs_chuyencode"]),
        )
        assert res.status_code == 200
        xp_list.append(res.json()["xp_earned"])
    assert xp_list == [20, 20, 20, 0]


def test_v8_0_b_14_writing_history_persists_and_isolates_users_idor(v80b_env):
    client, tokens = v80b_env
    nhu_hist = client.get("/api/english/writing/history", headers=_hdr(tokens["hs_nhu"])).json()
    khang_hist = client.get("/api/english/writing/history", headers=_hdr(tokens["hs_khang"])).json()
    assert len(nhu_hist) >= 1
    assert len(khang_hist) >= 1
    nhu_ids = {item["submission_id"] for item in nhu_hist}
    khang_ids = {item["submission_id"] for item in khang_hist}
    assert nhu_ids.isdisjoint(khang_ids)


def test_v8_0_b_15_writing_sanitizes_xss_payload(v80b_env):
    client, tokens = v80b_env
    xss_essay = (
        "<script>alert('xss')</script> Students should protect the school environment by reducing single-use plastic "
        "bottles and conserving electricity every day. Furthermore, recycling bins and green tree-planting projects "
        "encourage teenagers to build sustainable habits for the future."
    )
    res = client.post(
        "/api/english/writing/evaluate",
        json={
            "exam_type": "THPT_PARAGRAPH",
            "prompt_title": "<img src=x onerror=alert(1)> Green school",
            "essay_text": xss_essay,
        },
        headers=_hdr(tokens["hs_khang"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert "<script" not in body["essay_text"].lower()
    assert "onerror=" not in body["prompt_title"].lower()


def test_v8_0_b_16_writing_endpoints_require_jwt_401(v80b_env):
    client, _ = v80b_env
    assert client.get("/api/english/writing/prompts").status_code == 401
    assert client.post("/api/english/writing/evaluate", json={"prompt_title": "A", "essay_text": "B"}).status_code == 401
    assert client.get("/api/english/writing/history").status_code == 401


# =============================================================================
# NHÓM 4: TÌM KIẾM TOÀN CỤC 6 PHÂN HỆ, HỌC BẠ LIÊN THÔNG, RAG & BACKUP
# =============================================================================


def test_v8_0_b_17_global_search_finds_across_all_6_modules(v80b_env):
    client, tokens = v80b_env
    # Tạo 1 tài liệu riêng cho hs_nhu để kiểm tra đủ cả 6 nhóm tìm kiếm
    up = client.post(
        "/api/documents/analyze-text",
        json={
            "title": "De cuong Vanadium-51 Rieng",
            "content": (
                "Tài liệu ôn tập chuyên sâu về đồng vị Vanadium-51 trong quang phổ cộng hưởng từ hạt nhân. "
                "Ứng dụng tính toán năng lượng liên kết và mô phỏng vật lý lượng tử cho đội tuyển học sinh giỏi."
            ),
            "subject_tag": "Vật lý",
        },
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert up.status_code == 201

    # 1. Bài học 5E & Phòng Lab
    s_ohm = client.get("/api/search", params={"q": "Ohm"}, headers=_hdr(tokens["hs_nhu"])).json()
    assert len(s_ohm["lessons"]) >= 1
    assert len(s_ohm["simulations"]) >= 1

    # 2. Đề kiểm tra 2025
    s_quiz = client.get("/api/search", params={"q": "2025"}, headers=_hdr(tokens["hs_nhu"])).json()
    assert len(s_quiz["quizzes"]) >= 1

    # 3. Học Lập trình (Coding)
    s_code = client.get("/api/search", params={"q": "Python"}, headers=_hdr(tokens["hs_nhu"])).json()
    assert len(s_code["coding"]) >= 1
    assert all("slug" in c for c in s_code["coding"])

    # 4. Tiếng Anh (English)
    s_eng = client.get("/api/search", params={"q": "IELTS"}, headers=_hdr(tokens["hs_nhu"])).json()
    assert len(s_eng["english"]) >= 1
    assert all("slug" in e for e in s_eng["english"])

    # 5. Tài liệu AI cá nhân của chính hs_nhu
    s_doc = client.get("/api/search", params={"q": "Vanadium-51"}, headers=_hdr(tokens["hs_nhu"])).json()
    assert len(s_doc["documents"]) == 1
    assert "Vanadium-51" in s_doc["documents"][0]["filename"]


def test_v8_0_b_18_global_search_documents_strict_idor_protection(v80b_env):
    client, tokens = v80b_env
    # hs_khang tìm cùng từ khóa tài liệu riêng của hs_nhu -> TUYỆT ĐỐI không thấy
    res = client.get("/api/search", params={"q": "Vanadium-51"}, headers=_hdr(tokens["hs_khang"]))
    assert res.status_code == 200
    assert res.json()["documents"] == []


def test_v8_0_b_19_portfolio_includes_extended_achievements_coding_english_docs(v80b_env):
    client, tokens = v80b_env
    res = client.get("/api/student/portfolio", headers=_hdr(tokens["hs_nhu"]))
    assert res.status_code == 200
    body = res.json()
    ext = body["extended_achievements"]
    assert set(ext.keys()) == {"coding", "english", "documents"}
    assert ext["coding"]["total_lessons"] == 30
    assert ext["english"]["total_lessons"] == 30
    assert ext["english"]["writing_submissions"] >= 1
    assert ext["english"]["writing_avg_score"] > 0
    assert ext["documents"]["total_documents"] >= 1


def test_v8_0_b_20_portfolio_reflects_hs_xuatsac_and_hs_chuyencode_real_progress(v80b_env):
    client, tokens = v80b_env
    pf_code = client.get("/api/student/portfolio", headers=_hdr(tokens["hs_chuyencode"])).json()
    assert pf_code["extended_achievements"]["coding"]["completed_lessons"] >= 21
    assert pf_code["extended_achievements"]["coding"]["progress_pct"] >= 70
    assert pf_code["extended_achievements"]["english"]["writing_submissions"] >= 4

    pf_xs = client.get("/api/student/portfolio", headers=_hdr(tokens["hs_xuatsac"])).json()
    assert pf_xs["extended_achievements"]["english"]["speaking_attempts"] >= 3
    assert pf_xs["extended_achievements"]["documents"]["total_documents"] >= 2


def test_v8_0_b_21_rag_index_refreshed_with_all_130_expanded_documents(v80b_env):
    client, tokens = v80b_env
    st = client.get("/api/ml/rag/status", headers=_hdr(tokens["hs_nhu"])).json()
    assert st["total_documents"] >= 128
    assert st["breakdown"]["LESSON"] >= 48
    assert st["breakdown"]["CODING"] == 30
    assert st["breakdown"]["ENGLISH"] == 30

    # Truy hồi ngay bài học mới V8.0-B (Robotics LiDAR SLAM)
    ask = client.post(
        "/api/ml/rag/ask",
        json={"query": "cảm biến LiDAR SLAM Robotics 4.0", "top_k": 3},
        headers=_hdr(tokens["hs_nhu"]),
    ).json()
    assert len(ask["citations"]) >= 1
    assert any("LiDAR" in c["title"] or "Robotics" in c["title"] for c in ask["citations"])


def test_v8_0_b_22_admin_backup_includes_english_writing_submissions_and_11_core(v80b_env):
    client, tokens = v80b_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin_hoang"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    assert "english_writing_submissions" in body["extended_data"]
    assert len(body["extended_data"]["english_writing_submissions"]) >= 2
    assert len(body["extended_data"]["coding_lessons"]) == 30
    assert len(body["extended_data"]["english_lessons"]) == 30


def test_v8_0_b_23_reseed_v8_0_b_is_100pct_idempotent(v80b_env):
    tables = (
        "topics",
        "lessons",
        "quizzes",
        "questions",
        "coding_lessons",
        "coding_exercises",
        "english_lessons",
        "english_exercises",
    )

    def _counts() -> Dict[str, int]:
        return {t: int(BaseRepository.fetch_one(f"SELECT COUNT(*) AS c FROM {t}")["c"]) for t in tables}

    before = _counts()
    conn = core_database.get_db_connection()
    try:
        seed_v8_0_b_stem_expansion(conn)
        seed_v8_0_b_coding_english(conn)
        run_migrations(conn)
    finally:
        conn.close()
    assert _counts() == before
