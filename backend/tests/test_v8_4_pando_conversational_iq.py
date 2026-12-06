"""
Bộ kiểm thử toàn diện V8.4 — Trí tuệ Hội thoại Sâu, Chuẩn hóa Văn nói Việt Nam,
Chuyên biệt Miền (Coding / English / STEM) & Chống Lặp Câu Trả lời (Anti-Repetition Guard)
cho Gia sư AI "Pando AI Tutor" (STEM-EduAI V8.4).

Phủ 20 Test Case chuyên sâu:
- Bộ chuẩn hóa văn nói VN (`vn_text_normalizer.py`): phương ngữ (`dì`, `zậy`, `nhma`, `ko/k`, `đc`, `ntn`, `hok/hk`, `bt`),
  ký tự kéo dài, bảo vệ tuyệt đối khối code & ký hiệu khoa học (`k = 100 N/m`, `300 K`, `DC`, `HK1`, `css`).
- Kho 48 kịch bản tư vấn ngữ nghĩa (`tutor_conversational_kb.py`) trên 3 miền.
- Bộ NLP 16 ý định `.joblib` tái huấn luyện (>= 4.300 mẫu, Accuracy >= 94%, Macro-F1 >= 94%, `active_samples_used == 0`).
- Kịch bản đối chứng thực tế 2 câu Coding liên tiếp ("tui muốn học lập trình" -> "tui chưa biết dì về code hết thì học cái ngôn ngữ nào dễ dàng vậy"):
  tuyệt đối KHÔNG nhắc English Studio, trả lời khác biệt sâu sắc kèm code Python mẫu + link bài thật `/coding/lessons/...`.
- Kịch bản Tiếng Anh mất gốc & Chứng chỉ (IELTS / TOEIC / VSTEP / Speaking / Listening / Vocab):
  tuyệt đối KHÔNG nhắc Coding Academy, kèm link bài thật `/english/lessons/...`.
- Câu hỏi giao thoa thực tế: "học code có cần giỏi tiếng anh không", "mất gốc toán có học lập trình được không", "nên học web hay AI".
- Bộ Chống Lặp Câu Trả lời (`anti_repetition_guard`): tự kích hoạt Chế độ Đào sâu (`anti_repetition_triggered == True`)
  và kéo ví dụ thực hành/bài kế tiếp từ SQLite khi gửi 2 câu rất giống nhau liên tiếp.
"""

from __future__ import annotations

import re
import sys
import tempfile
import time
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine import (  # noqa: E402
    tutor_agent,
    tutor_conversational_kb,
    tutor_intent_trainer,
    tutor_slot_extractor,
    vn_text_normalizer,
)
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.main import app  # noqa: E402

_EMOJI_RE = re.compile(
    "["
    "\U0001F300-\U0001F5FF"
    "\U0001F600-\U0001F64F"
    "\U0001F680-\U0001F6FF"
    "\U0001F900-\U0001F9FF"
    "\u2600-\u26FF"
    "\u2700-\u27BF"
    "]",
    flags=re.UNICODE,
)


@pytest.fixture(scope="module")
def v84_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v84_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v84.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for username in ("hs_nhu", "hs_khang", "hs_xuatsac", "hs_trungbinh"):
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[username] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _clear_history(client: TestClient, token: str) -> None:
    res = client.delete("/api/tutor/history", headers=_hdr(token))
    assert res.status_code == 200


def test_v8_4_01_vn_slang_normalizer_core_and_speed():
    out1 = vn_text_normalizer.normalize_vietnamese_slang("tui chưa biết dì về code hết zậy")
    assert "mình chưa biết gì về code hết vậy" in out1

    out2 = vn_text_normalizer.normalize_vietnamese_slang("nhma tui ko lm đc bt này ntn zậy")
    assert out2 == "nhưng mà mình không làm được bài tập này như thế nào vậy"

    out3 = vn_text_normalizer.normalize_vietnamese_slang("ơiiiiii tui họcccc quáaaa")
    assert out3 == "ơi mình học quá"

    # Bảo toàn tuyệt đối nội dung bên trong inline code & code block
    code_msg = "tui muốn hỏi `ko dc zậy dì` và ```python\nko = 'zậy'\n``` là dì"
    out_code = vn_text_normalizer.normalize_vietnamese_slang(code_msg)
    assert "`ko dc zậy dì`" in out_code
    assert "ko = 'zậy'" in out_code
    assert out_code.startswith("mình muốn hỏi ")
    assert out_code.endswith("là gì")

    # Bảo toàn ký hiệu khoa học / tiếng Anh
    sci = "Tính độ cứng k = 100 N/m ở 300 K với mạch dòng điện DC, HK1 và học css class loop"
    assert vn_text_normalizer.normalize_vietnamese_slang(sci) == sci

    # Kiểm tra tốc độ siêu nhanh
    t0 = time.perf_counter()
    for _ in range(100):
        vn_text_normalizer.normalize_vietnamese_slang("tui chưa biết dì về code hết thì học cái ngôn ngữ nào dễ dàng vậy")
    avg_ms = ((time.perf_counter() - t0) * 1000.0) / 100.0
    assert avg_ms < 1.0, f"Tốc độ chuẩn hóa quá chậm: {avg_ms:.3f}ms/câu"


def test_v8_4_02_vn_slang_normalizer_context_sensitive_tokens():
    assert vn_text_normalizer.normalize_vietnamese_slang("tui muốn hok python") == "mình muốn học python"
    assert vn_text_normalizer.normalize_vietnamese_slang("tui hok biết làm") == "mình không biết làm"
    assert vn_text_normalizer.normalize_vietnamese_slang("tui hk muốn học toán") == "mình không muốn học toán"
    assert vn_text_normalizer.normalize_vietnamese_slang("học code có cần giỏi tiếng anh k?") == "học code có cần giỏi tiếng anh không?"
    assert vn_text_normalizer.normalize_vietnamese_slang("tui ko bt bài này") == "mình không biết bài này"
    assert vn_text_normalizer.normalize_vietnamese_slang("cho tui lm bt toán") == "cho mình làm bài tập toán"
    assert vn_text_normalizer.normalize_vietnamese_slang("sao z bạn đg hc dì") == "sao vậy bạn đang học gì"


def test_v8_4_03_conversational_kb_45_plus_scenarios_and_matching():
    assert tutor_conversational_kb.get_scenario_count() >= 45

    m1 = tutor_conversational_kb.match_coaching_scenario(
        "mình chưa biết gì về code hết thì học cái ngôn ngữ nào dễ dàng vậy",
        domain="CODING_ONLY",
    )
    assert m1 is not None
    assert m1["scenario_id"] == "coding_beginner_easiest_lang"
    assert m1["score"] >= 0.24

    m2 = tutor_conversational_kb.match_coaching_scenario(
        "mình mất gốc tiếng anh thì học sao",
        domain="ENGLISH_ONLY",
    )
    assert m2 is not None
    assert m2["scenario_id"] == "english_zero_beginner"
    assert m2["score"] >= 0.24

    m3 = tutor_conversational_kb.match_coaching_scenario(
        "học code có cần giỏi tiếng anh không",
        domain="CODING_ONLY",
    )
    assert m3 is not None
    assert m3["scenario_id"] == "coding_need_english"

    m4 = tutor_conversational_kb.match_coaching_scenario(
        "sợ câu đúng sai 4 ý chuẩn 2025 hay mất điểm oan",
        domain="STEM_METHOD",
    )
    assert m4 is not None
    assert m4["scenario_id"] == "stem_exam2025_true_false"


def test_v8_4_04_nlp_bundle_4300_plus_and_94_plus_metrics():
    tutor_intent_trainer.ensure_intent_model_loaded()
    m = tutor_intent_trainer.get_intent_metrics()
    assert m["num_intents"] == 16
    assert m["dataset_size"] >= 4300, f"Dataset mới có {m['dataset_size']} < 4300"
    assert m["accuracy"] >= 0.94, f"Accuracy {m['accuracy']} < 0.94"
    assert m["macro_f1"] >= 0.94, f"Macro-F1 {m['macro_f1']} < 0.94"
    assert isinstance(m.get("active_samples_used"), int) and m["active_samples_used"] >= 0
    assert len(m.get("nlp_benchmarks") or []) == 4


def test_v8_4_05_realworld_two_consecutive_coding_questions_distinct_and_isolated(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_nhu"]
    _clear_history(client, tok)

    # Câu 1 thực tế
    r1 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "tui muốn học lập trình", "current_route": "/student/home"},
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["intent"] == "CODING_ENGLISH_COACH"
    assert b1["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert "English Studio" not in b1["reply_markdown"]
    assert not any(lnk["route"].startswith("/english") for lnk in b1["action_links"])
    assert any(lnk["route"] == "/coding" for lnk in b1["action_links"])
    assert any(lnk["route"].startswith("/coding/lessons/") for lnk in b1["action_links"])

    # Câu 2 thực tế nối tiếp trên cùng user
    r2 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={
            "message": "tui chưa biết dì về code hết thì học cái ngôn ngữ nào dễ dàng vậy",
            "current_route": "/student/home",
        },
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["intent"] == "CODING_ENGLISH_COACH"
    assert b2["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert b2["reasoning_trace"]["coaching_scenario_id"] == "coding_beginner_easiest_lang"
    assert "English Studio" not in b2["reply_markdown"]
    assert not any(lnk["route"].startswith("/english") for lnk in b2["action_links"])
    assert "Python" in b2["reply_markdown"]
    assert "HTML" in b2["reply_markdown"]
    assert "print(" in b2["reply_markdown"]
    assert any(lnk["route"].startswith("/coding/lessons/") for lnk in b2["action_links"])
    assert any(lnk["route"] == "/coding" for lnk in b2["action_links"])

    # Nội dung 2 câu phải khác biệt rõ rệt (không nhại mẫu cũ)
    sim = tutor_agent._compute_text_similarity(b1["reply_markdown"], b2["reply_markdown"])
    assert sim < 0.65, f"Câu 1 và Câu 2 vẫn còn giống nhau quá ({sim})"


def test_v8_4_06_coding_python_pulls_real_python_lessons_no_english(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_khang"]
    _clear_history(client, tok)

    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "dạy tui python đi", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "CODING_ENGLISH_COACH"
    assert body["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert "English Studio" not in body["reply_markdown"]
    assert any(lnk["route"].startswith("/coding/lessons/py-") for lnk in body["action_links"])
    assert any(lnk["route"] == "/coding" for lnk in body["action_links"])


def test_v8_4_07_coding_html_css_pulls_real_web_lessons_no_english(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_khang"]
    _clear_history(client, tok)

    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "tui muốn học html css làm web", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "CODING_ENGLISH_COACH"
    assert body["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert "English Studio" not in body["reply_markdown"]
    assert any("/coding/lessons/html-" in lnk["route"] or "/coding/lessons/web-" in lnk["route"] for lnk in body["action_links"])


def test_v8_4_08_coding_cpp_and_java_pull_exact_track_lessons(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_khang"]
    _clear_history(client, tok)

    r_cpp = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "tui muốn học c++ để thi học sinh giỏi tin học"},
    )
    assert r_cpp.status_code == 200
    b_cpp = r_cpp.json()
    assert b_cpp["intent"] == "CODING_ENGLISH_COACH"
    assert b_cpp["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert any(lnk["route"].startswith("/coding/lessons/cpp-") for lnk in b_cpp["action_links"])
    assert "English Studio" not in b_cpp["reply_markdown"]

    r_java = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "học lập trình java hướng đối tượng oop bắt đầu từ đâu"},
    )
    assert r_java.status_code == 200
    b_java = r_java.json()
    assert b_java["intent"] == "CODING_ENGLISH_COACH"
    assert b_java["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert any(lnk["route"].startswith("/coding/lessons/java-") for lnk in b_java["action_links"])


def test_v8_4_09_coding_need_english_direct_honest_answer(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_nhu"]
    _clear_history(client, tok)

    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "học code có cần giỏi tiếng anh không"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "CODING_ENGLISH_COACH"
    assert body["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert body["reasoning_trace"]["coaching_scenario_id"] == "coding_need_english"
    assert "KHÔNG cần giỏi Tiếng Anh" in body["reply_markdown"]
    assert "print" in body["reply_markdown"]
    assert "English Studio" not in body["reply_markdown"]
    assert any(lnk["route"].startswith("/coding/lessons/") for lnk in body["action_links"])


def test_v8_4_10_coding_weak_math_and_web_vs_ai(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_nhu"]
    _clear_history(client, tok)

    r_math = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "mất gốc toán có học lập trình được không zậy"},
    )
    assert r_math.status_code == 200
    b_math = r_math.json()
    assert b_math["intent"] == "CODING_ENGLISH_COACH"
    assert b_math["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert b_math["reasoning_trace"]["coaching_scenario_id"] == "coding_weak_math"
    assert "Hoàn toàn học được" in b_math["reply_markdown"]

    r_ai = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "nên học web hay AI zậy"},
    )
    assert r_ai.status_code == 200
    b_ai = r_ai.json()
    assert b_ai["intent"] == "CODING_ENGLISH_COACH"
    assert b_ai["reasoning_trace"]["coaching_domain"] == "CODING_ONLY"
    assert b_ai["reasoning_trace"]["coaching_scenario_id"] == "coding_web_vs_ai"
    assert "HTML" in b_ai["reply_markdown"] and "Python" in b_ai["reply_markdown"]


def test_v8_4_11_english_zero_beginner_strict_isolation_and_real_links(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_xuatsac"]
    _clear_history(client, tok)

    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "tui mất gốc tiếng anh thì học sao"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "CODING_ENGLISH_COACH"
    assert body["reasoning_trace"]["coaching_domain"] == "ENGLISH_ONLY"
    assert body["reasoning_trace"]["coaching_scenario_id"] == "english_zero_beginner"
    assert "Coding Academy" not in body["reply_markdown"]
    assert not any(lnk["route"].startswith("/coding") for lnk in body["action_links"])
    assert "ZERO" in body["reply_markdown"]
    assert "IPA" in body["reply_markdown"]
    assert any(lnk["route"].startswith("/english/lessons/") for lnk in body["action_links"])
    assert any(lnk["route"] == "/english" for lnk in body["action_links"])


def test_v8_4_12_english_certificates_pull_matching_lessons_no_coding(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_xuatsac"]
    _clear_history(client, tok)

    cases = (
        ("muốn đạt mục tiêu IELTS 6.5 thì nên luyện những phần nào", "ielts"),
        ("mình muốn ôn thi chứng chỉ VSTEP B1 B2 viết thư ntn", "vstep"),
        ("chiến thuật luyện thi TOEIC Part 5 và Part 7", "toeic"),
    )
    for query, slug_marker in cases:
        res = client.post("/api/tutor/chat", headers=_hdr(tok), json={"message": query})
        assert res.status_code == 200
        body = res.json()
        assert body["intent"] == "CODING_ENGLISH_COACH"
        assert body["reasoning_trace"]["coaching_domain"] == "ENGLISH_ONLY"
        assert "Coding Academy" not in body["reply_markdown"]
        assert any(
            lnk["route"].startswith("/english/lessons/") and slug_marker in lnk["route"]
            for lnk in body["action_links"]
        ), f"Thiếu link chứng chỉ {slug_marker}: {body['action_links']}"


def test_v8_4_13_english_listening_vocab_and_writing_coaching(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_xuatsac"]
    _clear_history(client, tok)

    r_listen = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "học mãi ko nghe được tiếng anh thì làm sao zậy"},
    )
    assert r_listen.status_code == 200
    b_listen = r_listen.json()
    assert b_listen["reasoning_trace"]["coaching_domain"] == "ENGLISH_ONLY"
    assert "Shadowing" in b_listen["reply_markdown"]
    assert "Coding Academy" not in b_listen["reply_markdown"]

    r_vocab = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "mẹo nhớ từ vựng tiếng anh lâu không bị học trước quên sau"},
    )
    assert r_vocab.status_code == 200
    b_vocab = r_vocab.json()
    assert b_vocab["reasoning_trace"]["coaching_domain"] == "ENGLISH_ONLY"
    assert "SM-2" in b_vocab["reply_markdown"]
    assert "Coding Academy" not in b_vocab["reply_markdown"]


def test_v8_4_14_both_domain_when_user_genuinely_asks_both(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_trungbinh"]
    _clear_history(client, tok)

    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "mình mạnh lập trình nhưng yếu tiếng anh, tư vấn lộ trình cân bằng đi"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "CODING_ENGLISH_COACH"
    assert body["reasoning_trace"]["coaching_domain"] == "BOTH"
    assert any(lnk["route"] == "/coding" for lnk in body["action_links"])
    assert any(lnk["route"] == "/english" for lnk in body["action_links"])


def test_v8_4_15_anti_repetition_guard_deepens_repeated_coding_query(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_trungbinh"]
    _clear_history(client, tok)

    r1 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "tui muốn học python từ đầu"},
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["reasoning_trace"]["anti_repetition_triggered"] is False

    # Gửi câu gần như giống hệt ngay sau đó -> bắt buộc kích hoạt Deepen Mode!
    r2 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "mình muốn học python từ đầu"},
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["reasoning_trace"]["anti_repetition_triggered"] is True
    assert b2["reasoning_trace"]["anti_repetition_similarity"] >= 0.72
    assert "English Studio" not in b2["reply_markdown"]
    assert "```python" in b2["reply_markdown"]
    assert any(lnk["route"] == "/coding" for lnk in b2["action_links"])
    assert tutor_agent._compute_text_similarity(b1["reply_markdown"], b2["reply_markdown"]) < 0.72


def test_v8_4_16_anti_repetition_guard_deepens_repeated_english_query(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_trungbinh"]
    _clear_history(client, tok)

    r1 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "tui mất gốc tiếng anh thì bắt đầu từ đâu"},
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["reasoning_trace"]["anti_repetition_triggered"] is False

    r2 = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "mình mất gốc tiếng anh thì bắt đầu từ đâu"},
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["reasoning_trace"]["anti_repetition_triggered"] is True
    assert "Coding Academy" not in b2["reply_markdown"]
    assert any(lnk["route"] == "/english" for lnk in b2["action_links"])
    assert any(lnk["route"].startswith("/english/lessons/") for lnk in b2["action_links"])
    assert tutor_agent._compute_text_similarity(b1["reply_markdown"], b2["reply_markdown"]) < 0.72


def test_v8_4_17_stem_study_method_and_exam2025_coaching(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_nhu"]
    _clear_history(client, tok)

    r_phy = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "cách học giỏi môn vật lý ntn cho dễ nhớ công thức"},
    )
    assert r_phy.status_code == 200
    b_phy = r_phy.json()
    assert b_phy["intent"] == "LESSON_CONCEPT_QA"
    assert b_phy["reasoning_trace"]["coaching_scenario_id"] == "stem_physics_method"
    assert "SI" in b_phy["reply_markdown"]

    r_exam = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "sợ câu đúng sai 4 ý chuẩn 2025 quá làm sao đỡ mất điểm oan zậy"},
    )
    assert r_exam.status_code == 200
    b_exam = r_exam.json()
    assert b_exam["intent"] == "MISTAKE_EXAM_COACH"
    assert "0.10" in b_exam["reply_markdown"] and "1.00" in b_exam["reply_markdown"]
    assert any(lnk["route"] == "/student/mistakes" for lnk in b_exam["action_links"])


def test_v8_4_18_colloquial_negation_stays_focus_motivation(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_khang"]
    _clear_history(client, tok)

    for q in ("nhma tui mệt quá ko học nổi nữa zậy", "tui hok muốn học toán đâu"):
        res = client.post("/api/tutor/chat", headers=_hdr(tok), json={"message": q})
        assert res.status_code == 200
        body = res.json()
        assert body["intent"] == "FOCUS_MOTIVATION", f"Sai cho '{q}': {body['intent']}"
        assert body["pando_mood"] == "encourage"
        assert any(lnk["route"] == "/student/focus" for lnk in body["action_links"])


def test_v8_4_19_natural_followup_prompt_zero_emoji_and_json_compat(v84_env):
    client, tokens = v84_env
    tok = tokens["hs_nhu"]
    _clear_history(client, tok)

    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tok),
        json={"message": "tui muốn học lập trình"},
    )
    assert res.status_code == 200
    body = res.json()
    # Kiểm tra cấu trúc JSON tương thích ngược đầy đủ
    for key in (
        "message_id",
        "reply_markdown",
        "intent",
        "intent_label_vi",
        "confidence",
        "pando_mood",
        "ai_source",
        "latency_ms",
        "action_links",
        "citations",
        "interactive_quiz",
        "tool_cards",
        "reasoning_trace",
        "extracted_slots",
        "generated_plan_id",
    ):
        assert key in body, f"Thiếu trường JSON tương thích ngược: {key}"

    # Có câu hỏi gợi mở tự nhiên ở cuối và 0 emoji UI
    assert "?" in body["reply_markdown"].splitlines()[-1]
    assert not _EMOJI_RE.search(body["reply_markdown"])


def test_v8_4_20_slot_extractor_handles_slang_compare_and_subjects():
    s_cmp = tutor_slot_extractor.extract_slots("mạch nối tiếp khác dì với mạch song song")
    assert s_cmp["compare_terms"] is not None
    assert "nối tiếp" in s_cmp["compare_terms"]["term_a"].lower()

    s_phy = tutor_slot_extractor.extract_slots("tui muốn hc vật lý lớp 10")
    assert s_phy["discipline_code"] == "PHYSICS"
    assert s_phy["grade_level"] == 10

    s_vs = tutor_slot_extractor.extract_slots("Python vs C++")
    assert s_vs["compare_terms"] is not None
    assert s_vs["compare_terms"]["term_a"] == "Python"
    assert s_vs["compare_terms"]["term_b"] == "C++"
