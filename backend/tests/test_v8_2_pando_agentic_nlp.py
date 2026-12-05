"""
Bộ kiểm thử tự động V8.2 — Siêu Chatbox Gia sư "Pando AI Tutor Pro"
(12-Intent 4-Model NLP Benchmark · Slot Extractor · Hybrid Dense-Sparse Chunked RRF RAG ·
 Multi-Turn Memory · Interactive Mini-Quiz · Quick SM-2 Tool-Calling · Active Learning Loop).

Phủ 30 Test Case kiểm chứng toàn diện:
- 12 ý định tiếng Việt, >= 2.160 mẫu, GroupShuffleSplit không rò rỉ dữ liệu, 4 thuật toán NLP, Accuracy >= 92%, Macro-F1 >= 91%.
- Slot Extractor bóc tách đúng môn học, khối lớp, số ngày/phút, mức Bloom, cặp so sánh & đại từ nối tiếp (có dấu, không dấu & teencode).
- Hybrid Dense-Sparse Chunked RAG (426+ đoạn, 96-dim LSA, RRF, rag_semantic_bundle.joblib) truy hồi chính xác & đồng nghĩa.
- Trí nhớ đa lượt (Multi-Turn Memory): hỏi Định luật Ôm -> hỏi nối tiếp ví dụ & tóm tắt 3 ý giữ đúng ngữ cảnh (`memory_used == True`).
- Mini-Quiz trong chat KHÔNG lộ đáp án trước khi nộp; chấm đúng +10 XP (chống trùng + trần 5 lượt/ngày), chấm sai 0 XP + giải thích.
- Tool-Calling 1 chạm tạo thẻ SM-2 trong review_cards (chống trùng + chống XSS) và đặt Pomodoro qua URL query params.
- Vòng lặp Active Learning hoàn chỉnh: Feedback -1 (chống IDOR 403 + BLOCK_403) -> PENDING -> Admin duyệt APPROVED -> Admin Retrain nạp active_samples_used >= 1.
- Migration v8.2.0_pando_agentic_active_learning (47 bảng), idempotent, 0 lỗi FK, backup chứa 2 bảng mới + 11 bảng lõi.
"""

from __future__ import annotations

import pathlib
import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine import rag_engine, tutor_intent_trainer, tutor_slot_extractor  # noqa: E402
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.migrations import run_migrations  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def v82_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v82_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v82.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for username in (
            "hs_nhu",
            "hs_khang",
            "hs_xuatsac",
            "hs_yeu",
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


def test_v8_2_01_nlp_12_intents_and_4_algorithm_benchmark_thresholds():
    tutor_intent_trainer.ensure_intent_model_loaded()
    m = tutor_intent_trainer.get_intent_metrics()
    assert m["num_intents"] >= 12
    assert m["dataset_size"] >= 2160
    assert m["accuracy"] >= 0.92
    assert m["macro_f1"] >= 0.91
    benchmarks = m.get("nlp_benchmarks") or m.get("benchmarks") or []
    assert len(benchmarks) == 4
    names = {b["name"] for b in benchmarks}
    assert {"CalibratedLinearSVC", "LogisticRegression", "ComplementNB", "SGDClassifier"}.issubset(names)
    assert sum(1 for b in benchmarks if b["is_selected"]) == 1
    cm = m["confusion_matrix"]["matrix"]
    assert len(cm) == m["num_intents"] and all(len(row) == m["num_intents"] for row in cm)


def test_v8_2_02_predict_4_new_agentic_intents_accented():
    cases = [
        ("Đố mình 1 câu hỏi trắc nghiệm môn Vật lý lớp 10 đi", "QUIZ_ME_PRACTICE"),
        ("Phân biệt nguyên phân và giảm phân khác nhau thế nào?", "COMPARE_DEEP_DIVE"),
        ("Giải thích dễ hiểu hơn và cho ví dụ thực tế đi", "FOLLOWUP_ELABORATE"),
        ("Lưu công thức này thành thẻ ôn SM-2 giúp mình", "QUICK_ACTION_TOOL"),
    ]
    for q, exp in cases:
        res = tutor_intent_trainer.predict_intent(q, has_prior_context=True)
        assert res["intent"] == exp, f"Sai ý định cho '{q}': nhận {res['intent']}"


def test_v8_2_03_predict_4_new_agentic_intents_unaccented_and_teencode():
    cases = [
        ("do mik 1 cau vat ly di", "QUIZ_ME_PRACTICE"),
        ("so sanh python vs cpp", "COMPARE_DEEP_DIVE"),
        ("tom tat ngan gon lai cai do giup mik", "FOLLOWUP_ELABORATE"),
        ("dat pomodoro 25 phut hoc hoa", "QUICK_ACTION_TOOL"),
    ]
    for q, exp in cases:
        res = tutor_intent_trainer.predict_intent(q, has_prior_context=True)
        assert res["intent"] == exp, f"Sai ý định teencode cho '{q}': nhận {res['intent']}"


def test_v8_2_04_slot_extractor_subjects_grades_bloom_and_durations():
    s1 = tutor_slot_extractor.extract_slots("Đố mik 1 câu vận dụng môn Vật lý lớp 10")
    assert s1["subject_code"] == "PHYSICS"
    assert s1["discipline_code"] == "PHYSICS"
    assert s1["grade_level"] == 10
    assert s1["bloom_level"] == "APPLY"

    s2 = tutor_slot_extractor.extract_slots("Lập lịch ôn thi 7 ngày và đặt pomodoro 50 phút học C++")
    assert s2["duration_days"] == 7
    assert s2["focus_minutes"] == 50
    assert s2["subject_code"] == "CODING_CPP"

    s3 = tutor_slot_extractor.extract_slots("luyen viet ielts lop 12")
    assert s3["subject_code"] == "ENGLISH"
    assert s3["grade_level"] == 12


def test_v8_2_05_slot_extractor_compare_terms_and_followup_pronouns():
    s1 = tutor_slot_extractor.extract_slots("Phân biệt nguyên phân và giảm phân")
    assert s1["compare_terms"] is not None
    assert "nguyên phân" in s1["compare_terms"]["term_a"].lower()
    assert "giảm phân" in s1["compare_terms"]["term_b"].lower()

    s2 = tutor_slot_extractor.extract_slots("So sánh Python và C++")
    assert s2["compare_terms"] is not None
    assert "python" in s2["compare_terms"]["term_a"].lower()
    assert "c++" in s2["compare_terms"]["term_b"].lower()

    s3 = tutor_slot_extractor.extract_slots("cho ví dụ thực tế về cái đó đi")
    assert s3["is_followup_pronoun"] is True


def test_v8_2_06_hybrid_rag_status_chunks_96dim_and_rrf_mode(v82_env):
    rag_engine.refresh_index()
    st = rag_engine.get_status()
    assert st["retrieval_mode"] == "HYBRID_SPARSE_DENSE_RRF"
    assert st["total_documents"] >= 130
    assert st["indexed_chunks"] > st["total_documents"]
    assert st["embedding_dims"] == 96
    assert rag_engine.RAG_SEMANTIC_BUNDLE_PATH.exists()


def test_v8_2_07_hybrid_rag_retrieves_exact_and_synonym_fast(v82_env):
    t0 = time.perf_counter()
    hits = rag_engine.retrieve("định luật Ôm", top_k=3, subject_code="PHYSICS")
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    assert len(hits) >= 1
    assert "rrf_score" in hits[0] and hits[0]["rrf_score"] > 0
    assert "sparse_score" in hits[0] and "dense_score" in hits[0]
    assert elapsed_ms < 250.0  # thường ~10–20ms

    syn_hits = rag_engine.retrieve("cường độ dòng điện phụ thuộc hiệu điện thế và điện trở", top_k=3)
    assert len(syn_hits) >= 1
    assert any("điện" in h["title"].lower() or "ôm" in h["title"].lower() or "ohm" in h["title"].lower() for h in syn_hits)


def test_v8_2_08_deep_health_and_v8_2_0_migration_47_tables(v82_env):
    client, _ = v82_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"] == "7.0.0"
    assert body["tables_count"] >= 47
    assert body["migrations_applied"] >= 17
    assert "v8.2.0_pando_agentic_active_learning" in body["migration_versions"]
    assert body["foreign_key_issues"] == 0
    assert body["tutor_intent_accuracy"] >= 0.92


def test_v8_2_09_multiturn_memory_followup_example_preserves_ohm_context(v82_env):
    client, tokens = v82_env
    hdr = _hdr(tokens["hs_nhu"])
    client.delete("/api/tutor/history", headers=hdr)

    r1 = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "Định luật Ôm là gì?", "current_route": "/student/home"},
    )
    assert r1.status_code == 200
    assert r1.json()["intent"] == "LESSON_CONCEPT_QA"

    r2 = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "cho ví dụ thực tế về cái đó đi", "current_route": "/student/home"},
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["intent"] == "FOLLOWUP_ELABORATE"
    assert b2["reasoning_trace"]["memory_used"] is True
    mem_topic = (b2["reasoning_trace"]["memory_topic"] or "").lower()
    assert "ôm" in mem_topic or "ohm" in mem_topic or "điện" in mem_topic
    assert len(b2["reply_markdown"]) > 40


def test_v8_2_10_multiturn_memory_followup_short_summary(v82_env):
    client, tokens = v82_env
    r3 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "tóm tắt ngắn gọn lại trong 3 gạch đầu dòng đi"},
    )
    assert r3.status_code == 200
    b3 = r3.json()
    assert b3["intent"] == "FOLLOWUP_ELABORATE"
    assert b3["reasoning_trace"]["memory_used"] is True
    assert any(t["type"] == "QUICK_FLASHCARD" for t in b3["tool_cards"])


def test_v8_2_11_compare_deep_dive_returns_markdown_table_and_citations(v82_env):
    client, tokens = v82_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "So sánh Python và C++"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "COMPARE_DEEP_DIVE"
    assert "| Tiêu chí |" in body["reply_markdown"]
    assert len(body["citations"]) >= 1
    assert any(t["type"] == "QUICK_FLASHCARD" for t in body["tool_cards"])


def test_v8_2_12_compare_deep_dive_stem_concepts(v82_env):
    client, tokens = v82_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "Phân biệt nguyên phân và giảm phân"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "COMPARE_DEEP_DIVE"
    assert "| Tiêu chí |" in body["reply_markdown"]
    assert body["extracted_slots"]["compare_terms"] is not None


def test_v8_2_13_mini_quiz_chat_returns_question_without_leaking_answer(v82_env):
    client, tokens = v82_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "đố mình 1 câu vật lý lớp 10"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "QUIZ_ME_PRACTICE"
    quiz = body["interactive_quiz"]
    assert quiz is not None
    assert quiz["question_id"] >= 1
    assert len(quiz["options"]) == 4
    assert [o["key"] for o in quiz["options"]] == ["A", "B", "C", "D"]
    assert "correct_option" not in quiz
    assert "correct_answer" not in quiz
    assert "explanation" not in quiz


def test_v8_2_14_mini_quiz_answer_correct_awards_10_xp_and_no_duplicate(v82_env):
    client, tokens = v82_env
    hdr = _hdr(tokens["hs_nhu"])
    mcqs = BaseRepository.fetch_all(
        """
        SELECT question_id, UPPER(correct_option) AS correct_option
        FROM questions
        WHERE question_type = 'MCQ' AND UPPER(COALESCE(correct_option,'')) IN ('A','B','C','D')
        ORDER BY question_id ASC
        LIMIT 8
        """
    )
    assert len(mcqs) >= 7
    q0 = mcqs[0]

    r1 = client.post(
        "/api/tutor/quiz/answer",
        headers=hdr,
        json={"question_id": q0["question_id"], "selected_option": q0["correct_option"]},
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["is_correct"] is True
    assert b1["xp_awarded"] == 10
    assert b1["daily_xp_slots_used"] == 1
    assert b1["pando_mood"] == "cheer"

    # Trả lời lại đúng câu đó trong ngày -> không cộng trùng XP
    r_dup = client.post(
        "/api/tutor/quiz/answer",
        headers=hdr,
        json={"question_id": q0["question_id"], "selected_option": q0["correct_option"]},
    )
    assert r_dup.status_code == 200
    assert r_dup.json()["xp_awarded"] == 0


def test_v8_2_15_mini_quiz_answer_wrong_returns_explanation_and_0_xp(v82_env):
    client, tokens = v82_env
    q = BaseRepository.fetch_one(
        """
        SELECT question_id, UPPER(correct_option) AS correct_option
        FROM questions
        WHERE question_type = 'MCQ' AND UPPER(COALESCE(correct_option,'')) IN ('A','B','C','D')
        ORDER BY question_id DESC
        LIMIT 1
        """
    )
    wrong_opt = "B" if q["correct_option"] == "A" else "A"
    res = client.post(
        "/api/tutor/quiz/answer",
        headers=_hdr(tokens["hs_nhu"]),
        json={"question_id": q["question_id"], "selected_option": wrong_opt},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["is_correct"] is False
    assert body["correct_option"] == q["correct_option"]
    assert body["xp_awarded"] == 0
    assert body["pando_mood"] == "encourage"
    assert len(body["explanation_md"]) >= 5


def test_v8_2_16_mini_quiz_xp_daily_cap_max_5(v82_env):
    client, tokens = v82_env
    hdr = _hdr(tokens["hs_nhu"])
    mcqs = BaseRepository.fetch_all(
        """
        SELECT question_id, UPPER(correct_option) AS correct_option
        FROM questions
        WHERE question_type = 'MCQ' AND UPPER(COALESCE(correct_option,'')) IN ('A','B','C','D')
        ORDER BY question_id ASC
        LIMIT 8
        """
    )
    # Câu 0 đã ăn slot 1 -> làm thêm câu 1, 2, 3, 4 để chạm trần 5/5
    for idx in range(1, 5):
        r = client.post(
            "/api/tutor/quiz/answer",
            headers=hdr,
            json={"question_id": mcqs[idx]["question_id"], "selected_option": mcqs[idx]["correct_option"]},
        )
        assert r.status_code == 200
        assert r.json()["xp_awarded"] == 10
        assert r.json()["daily_xp_slots_used"] == idx + 1

    # Câu thứ 6 đúng -> vẫn chấm đúng nhưng xp_awarded == 0 (trần 5/ngày)
    r6 = client.post(
        "/api/tutor/quiz/answer",
        headers=hdr,
        json={"question_id": mcqs[5]["question_id"], "selected_option": mcqs[5]["correct_option"]},
    )
    assert r6.status_code == 200
    assert r6.json()["is_correct"] is True
    assert r6.json()["xp_awarded"] == 0
    assert r6.json()["daily_xp_slots_used"] == 5


def test_v8_2_17_mini_quiz_invalid_question_404_and_invalid_option_422(v82_env):
    client, tokens = v82_env
    hdr = _hdr(tokens["hs_nhu"])
    assert client.post("/api/tutor/quiz/answer", headers=hdr, json={"question_id": 999999, "selected_option": "A"}).status_code == 404
    assert client.post("/api/tutor/quiz/answer", headers=hdr, json={"question_id": 1, "selected_option": "Z"}).status_code == 422


def test_v8_2_18_quick_action_tool_pomodoro_returns_prefilled_focus_route(v82_env):
    client, tokens = v82_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "đặt pomodoro 50 phút học Hóa học"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "QUICK_ACTION_TOOL"
    open_cards = [t for t in body["tool_cards"] if t["type"] == "OPEN_FOCUS"]
    assert len(open_cards) == 1
    assert open_cards[0]["minutes"] == 50
    assert "/student/focus?minutes=50" in open_cards[0]["route"]


def test_v8_2_19_quick_action_tool_flashcard_chat_and_api_create_dedup(v82_env):
    client, tokens = v82_env
    hdr = _hdr(tokens["hs_nhu"])

    chat_res = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "tạo thẻ nhớ SM-2 về định luật Ôm"},
    )
    assert chat_res.status_code == 200
    assert chat_res.json()["intent"] == "QUICK_ACTION_TOOL"
    fc_tools = [t for t in chat_res.json()["tool_cards"] if t["type"] == "QUICK_FLASHCARD"]
    assert len(fc_tools) == 1

    tool = fc_tools[0]
    c1 = client.post(
        "/api/tutor/tools/quick-flashcard",
        headers=hdr,
        json={"front_md": tool["front_md"], "back_md": tool["back_md"], "subject_id": tool["subject_id"]},
    )
    assert c1.status_code == 201
    b1 = c1.json()
    assert b1["created"] is True
    assert b1["duplicate"] is False
    assert b1["card_id"] >= 1

    # Gọi lần 2 cùng nội dung -> chống trùng lặp
    c2 = client.post(
        "/api/tutor/tools/quick-flashcard",
        headers=hdr,
        json={"front_md": tool["front_md"], "back_md": tool["back_md"], "subject_id": tool["subject_id"]},
    )
    assert c2.status_code == 201
    assert c2.json()["created"] is False
    assert c2.json()["duplicate"] is True
    assert c2.json()["card_id"] == b1["card_id"]


def test_v8_2_20_quick_flashcard_sanitizes_xss(v82_env):
    client, tokens = v82_env
    res = client.post(
        "/api/tutor/tools/quick-flashcard",
        headers=_hdr(tokens["hs_nhu"]),
        json={
            "front_md": "<script>alert(1)</script>Định luật II Newton là gì?",
            "back_md": "<img src=x onerror=alert(1)>Công thức $$\\vec{F} = m\\vec{a}$$",
            "subject_id": 1,
        },
    )
    assert res.status_code == 201
    card = BaseRepository.fetch_one("SELECT front_md, back_md FROM review_cards WHERE card_id = ?", (res.json()["card_id"],))
    assert "<script" not in card["front_md"].lower()
    assert "onerror=" not in card["back_md"].lower()


def test_v8_2_21_reasoning_trace_present_on_every_chat_and_history(v82_env):
    client, tokens = v82_env
    hdr = _hdr(tokens["hs_nhu"])
    hist = client.get("/api/tutor/history", headers=hdr).json()["items"]
    ai_msgs = [m for m in hist if m["role"] == "assistant"]
    assert len(ai_msgs) >= 3
    last_ai = ai_msgs[-1]
    trace = last_ai["reasoning_trace"]
    assert trace is not None
    assert trace["retrieval_mode"] == "HYBRID_SPARSE_DENSE_RRF"
    assert "extracted_slots" in trace
    assert "latency_ms" in trace


def test_v8_2_22_feedback_helpful_and_unhelpful_queues_active_learning(v82_env):
    client, tokens = v82_env
    hdr = _hdr(tokens["hs_nhu"])
    hist = client.get("/api/tutor/history", headers=hdr).json()["items"]
    ai_msgs = [m for m in hist if m["role"] == "assistant"]
    msg_a = ai_msgs[0]["msg_id"]
    msg_b = ai_msgs[1]["msg_id"]

    r_up = client.post("/api/tutor/feedback", headers=hdr, json={"msg_id": msg_a, "rating": 1})
    assert r_up.status_code == 200
    assert r_up.json()["rating"] == 1
    assert r_up.json()["queued_for_active_learning"] is False

    r_down = client.post(
        "/api/tutor/feedback",
        headers=hdr,
        json={"msg_id": msg_b, "rating": -1, "comment": "Cần giải thích ngắn hơn"},
    )
    assert r_down.status_code == 200
    assert r_down.json()["rating"] == -1
    assert r_down.json()["queued_for_active_learning"] is True

    al = client.get("/api/tutor/active-learning", headers=_hdr(tokens["admin_hoang"])).json()
    assert al["stats"]["total_feedback"] >= 2
    assert al["stats"]["pending_samples"] >= 1
    assert any(item["msg_id"] == msg_b for item in al["items"])


def test_v8_2_23_feedback_idor_blocked_403_and_logged_block_403(v82_env):
    client, tokens = v82_env
    nhu_msgs = [
        m
        for m in client.get("/api/tutor/history", headers=_hdr(tokens["hs_nhu"])).json()["items"]
        if m["role"] == "assistant"
    ]
    victim_msg_id = nhu_msgs[0]["msg_id"]

    attack = client.post(
        "/api/tutor/feedback",
        headers=_hdr(tokens["hs_khang"]),
        json={"msg_id": victim_msg_id, "rating": -1},
    )
    assert attack.status_code == 403

    audit = BaseRepository.fetch_one(
        """
        SELECT action_type FROM audit_logs
        WHERE action_type = 'BLOCK_403' AND entity_name = 'tutor_messages' AND entity_id = ?
        ORDER BY log_id DESC LIMIT 1
        """,
        (victim_msg_id,),
    )
    assert audit is not None


def test_v8_2_24_active_learning_rbac_student_403_teacher_read_only_admin_review(v82_env):
    client, tokens = v82_env
    assert client.get("/api/tutor/active-learning", headers=_hdr(tokens["hs_nhu"])).status_code == 403
    assert client.get("/api/tutor/active-learning", headers=_hdr(tokens["gv_phuc"])).status_code == 200

    al = client.get("/api/tutor/active-learning", headers=_hdr(tokens["admin_hoang"])).json()
    sample_id = al["items"][0]["sample_id"]
    assert (
        client.patch(
            f"/api/tutor/active-learning/{sample_id}",
            headers=_hdr(tokens["hs_nhu"]),
            json={"status": "IGNORED"},
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/tutor/active-learning/{sample_id}",
            headers=_hdr(tokens["gv_phuc"]),
            json={"status": "IGNORED"},
        ).status_code
        == 403
    )


def test_v8_2_25_active_learning_full_loop_approve_and_retrain_merges_samples(v82_env):
    client, tokens = v82_env
    admin_hdr = _hdr(tokens["admin_hoang"])
    al = client.get("/api/tutor/active-learning", headers=admin_hdr).json()
    pending = [s for s in al["items"] if s["status"] == "PENDING"]
    assert len(pending) >= 1
    target_id = pending[0]["sample_id"]

    rev = client.patch(
        f"/api/tutor/active-learning/{target_id}",
        headers=admin_hdr,
        json={"status": "APPROVED", "corrected_intent": "FOLLOWUP_ELABORATE"},
    )
    assert rev.status_code == 200
    assert rev.json()["sample"]["status"] == "APPROVED"
    assert rev.json()["sample"]["corrected_intent"] == "FOLLOWUP_ELABORATE"

    retrain = client.post("/api/tutor/retrain-intent", headers=admin_hdr, json={"seed": 42})
    assert retrain.status_code == 200
    body = retrain.json()
    assert body["active_samples_used"] >= 1
    assert body["accuracy"] >= 0.92
    assert body["macro_f1"] >= 0.91
    assert len(body["nlp_benchmarks"]) == 4


def test_v8_2_26_active_learning_approve_invalid_intent_422(v82_env):
    client, tokens = v82_env
    admin_hdr = _hdr(tokens["admin_hoang"])
    al = client.get("/api/tutor/active-learning", headers=admin_hdr).json()
    sample_id = al["items"][0]["sample_id"]
    bad = client.patch(
        f"/api/tutor/active-learning/{sample_id}",
        headers=admin_hdr,
        json={"status": "APPROVED", "corrected_intent": "NOT_A_REAL_INTENT"},
    )
    assert bad.status_code == 422


def test_v8_2_27_admin_backup_contains_tutor_feedback_and_active_samples_11_core(v82_env):
    client, tokens = v82_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin_hoang"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    assert "tutor_feedback" in body["extended_data"]
    assert "tutor_active_samples" in body["extended_data"]
    assert len(body["extended_data"]["tutor_feedback"]) >= 1
    assert len(body["extended_data"]["tutor_active_samples"]) >= 1


def test_v8_2_28_migration_v8_2_0_idempotent_and_fk_integrity(v82_env):
    conn = core_database.get_db_connection()
    try:
        applied_second = run_migrations(conn)
        fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
        integrity = conn.execute("PRAGMA integrity_check;").fetchone()[0]
    finally:
        conn.close()

    assert applied_second == []
    assert fk_issues == []
    assert integrity == "ok"


def test_v8_2_29_unauthenticated_new_v8_2_endpoints_401(v82_env):
    client, _ = v82_env
    assert client.post("/api/tutor/quiz/answer", json={"question_id": 1, "selected_option": "A"}).status_code == 401
    assert (
        client.post(
            "/api/tutor/tools/quick-flashcard",
            json={"front_md": "Câu hỏi mẫu", "back_md": "Lời giải mẫu", "subject_id": 1},
        ).status_code
        == 401
    )
    assert client.post("/api/tutor/feedback", json={"msg_id": 1, "rating": 1}).status_code == 401
    assert client.get("/api/tutor/active-learning").status_code == 401


def test_v8_2_30_frontend_v8_2_pro_features_and_zero_forbidden_patterns():
    frontend_src = REPO_ROOT / "frontend" / "src"
    widget_txt = (frontend_src / "components" / "UI" / "PandoTutorWidget.jsx").read_text(encoding="utf-8")
    ailab_txt = (frontend_src / "pages" / "AIMLAnalyticsPage.jsx").read_text(encoding="utf-8")
    focus_txt = (frontend_src / "pages" / "StudyFocusPage.jsx").read_text(encoding="utf-8")

    for marker in ("680px", "answerTutorMiniQuiz", "createTutorQuickFlashcard", "submitTutorFeedback", "reasoning_trace", "SpeechRecognition"):
        assert marker in widget_txt, f"Thiếu tính năng V8.2 '{marker}' trong PandoTutorWidget.jsx"
    for marker in ("getTutorActiveLearning", "reviewTutorActiveSample", "nlp_benchmarks", "indexed_chunks"):
        assert marker in ailab_txt, f"Thiếu tính năng V8.2 '{marker}' trong AIMLAnalyticsPage.jsx"
    assert "useSearchParams" in focus_txt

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
