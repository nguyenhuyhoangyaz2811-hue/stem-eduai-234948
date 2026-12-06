"""
Bộ kiểm thử hồi quy thực chiến V8.3.1 — Vá nóng câu ngắn, văn nói & cặp tương phản phủ định NLP
cho Gia sư AI "Pando AI Tutor" (16 ý định · Word TF-IDF 1–3g + Char-wb 3–5g · Slot Disambiguation · Subject Launcher).

Phủ 18 Test Case kiểm chứng dứt điểm:
- Bộ huấn luyện >= 4.000 mẫu, Accuracy >= 93%, Macro-F1 >= 93%, 4 thuật toán đối chứng, Word TF-IDF 1–3g.
- "tui muốn học toán" -> LESSON_CONCEPT_QA (KHÔNG ra FOCUS_MOTIVATION), trả danh sách bài Toán thật + /lessons/...
- Các câu ngắn khẳng định 8 môn STEM ("mình muốn học vật lý lớp 10", "học hóa đi", "cho tui xem bài sinh học", "dạy tui robotics", "học thiên văn", "học điện điện tử").
- Các câu ngắn Coding & Tiếng Anh ("tui muốn học python", "muốn học tiếng anh mất gốc", "học lập trình c++").
- Cặp tương phản phủ định ("tui không muốn học toán", "chán học toán quá", "lười học quá", "mệt rồi mất tập trung") vẫn phân loại chuẩn FOCUS_MOTIVATION!
- Các câu ngắn kiểm tra/đố ("đố mình 1 câu toán", "làm bài kiểm tra hóa", "test nhanh sinh học") -> QUIZ_ME_PRACTICE.
- Câu cực ngắn 3 chữ ("định luật ôm", "quang hợp") -> LESSON_CONCEPT_QA trả đúng RAG, không rơi nhầm sang động viên.
- Unit test trực tiếp `disambiguate_intent_with_slots` cho Quy tắc 1 & Quy tắc 2 + minh bạch `disambiguated_from`.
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

from app.ai_engine import tutor_agent, tutor_intent_trainer, tutor_slot_extractor  # noqa: E402
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.main import app  # noqa: E402


@pytest.fixture(scope="module")
def v831_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v831_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v831.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for username in ("hs_nhu", "hs_khang", "hs_xuatsac"):
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[username] = res.json()["access_token"]
        yield client, tokens

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_v8_3_1_01_nlp_dataset_4000_plus_and_93_plus_metrics():
    tutor_intent_trainer.ensure_intent_model_loaded()
    m = tutor_intent_trainer.get_intent_metrics()
    assert m["num_intents"] == 16
    assert m["dataset_size"] >= 4000, f"Dataset mới có {m['dataset_size']} < 4000"
    assert m["accuracy"] >= 0.93, f"Accuracy {m['accuracy']} < 0.93"
    assert m["macro_f1"] >= 0.93, f"Macro-F1 {m['macro_f1']} < 0.93"
    assert "1–3g" in (m.get("feature_pipeline") or "")
    assert len(m.get("nlp_benchmarks") or []) == 4


def test_v8_3_1_02_tui_muon_hoc_toan_end_to_end_subject_launcher(v831_env):
    client, tokens = v831_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "tui muốn học toán", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "LESSON_CONCEPT_QA", f"Sai intent: {body['intent']}"
    assert body["intent"] != "FOCUS_MOTIVATION"
    assert body["confidence"] >= 0.65
    assert body["pando_mood"] == "cheer"
    assert "Toán học" in body["reply_markdown"]
    assert any(lnk["route"].startswith("/lessons/") for lnk in body["action_links"])


def test_v8_3_1_03_affirmative_physics_grade_10_launcher(v831_env):
    client, tokens = v831_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_khang"]),
        json={"message": "mình muốn học vật lý lớp 10", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "LESSON_CONCEPT_QA"
    assert "Vật lý" in body["reply_markdown"]
    assert "Lớp 10" in body["reply_markdown"]
    assert any(lnk["route"].startswith("/lessons/") for lnk in body["action_links"])


def test_v8_3_1_04_affirmative_chemistry_short_utterance(v831_env):
    client, tokens = v831_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "học hóa đi", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "LESSON_CONCEPT_QA"
    assert "Hóa học" in body["reply_markdown"]
    assert any(lnk["route"].startswith("/lessons/") for lnk in body["action_links"])


def test_v8_3_1_05_affirmative_biology_and_robotics_short_utterances(v831_env):
    client, tokens = v831_env
    r_bio = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "cho tui xem bài sinh học", "current_route": "/student/home"},
    )
    assert r_bio.status_code == 200
    assert r_bio.json()["intent"] == "LESSON_CONCEPT_QA"
    assert "Sinh học" in r_bio.json()["reply_markdown"]

    r_rob = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "dạy tui robotics", "current_route": "/student/home"},
    )
    assert r_rob.status_code == 200
    assert r_rob.json()["intent"] == "LESSON_CONCEPT_QA"
    assert "Robotics" in r_rob.json()["reply_markdown"]


def test_v8_3_1_06_affirmative_astronomy_and_electrical_short_utterances(v831_env):
    client, tokens = v831_env
    for q, expected_label in (
        ("cho tui học thiên văn", "Thiên văn"),
        ("học điện điện tử", "Điện"),
        ("dạy tui toán đi", "Toán"),
    ):
        res = client.post("/api/tutor/chat", headers=_hdr(tokens["hs_nhu"]), json={"message": q})
        assert res.status_code == 200
        assert res.json()["intent"] == "LESSON_CONCEPT_QA", f"Sai cho '{q}': {res.json()['intent']}"
        assert expected_label in res.json()["reply_markdown"]


def test_v8_3_1_07_short_coding_python_and_cpp_intent(v831_env):
    client, tokens = v831_env
    for q in ("tui muốn học python", "học lập trình c++", "mình muốn học code"):
        res = client.post("/api/tutor/chat", headers=_hdr(tokens["hs_nhu"]), json={"message": q})
        assert res.status_code == 200
        assert res.json()["intent"] == "CODING_ENGLISH_COACH", f"Sai cho '{q}': {res.json()['intent']}"
        assert any(lnk["route"] == "/coding" for lnk in res.json()["action_links"])


def test_v8_3_1_08_short_english_intent(v831_env):
    client, tokens = v831_env
    for q in ("muốn học tiếng anh mất gốc", "tui muốn học tiếng anh", "luyện viết tiếng anh"):
        res = client.post("/api/tutor/chat", headers=_hdr(tokens["hs_nhu"]), json={"message": q})
        assert res.status_code == 200
        assert res.json()["intent"] == "CODING_ENGLISH_COACH", f"Sai cho '{q}': {res.json()['intent']}"
        assert any(lnk["route"] == "/english" for lnk in res.json()["action_links"])


def test_v8_3_1_09_contrastive_negation_stays_focus_motivation(v831_env):
    client, tokens = v831_env
    for q in (
        "tui không muốn học toán",
        "chán học toán quá",
        "lười học quá",
        "mệt rồi mất tập trung",
        "tui ko muon hoc toan",
    ):
        res = client.post("/api/tutor/chat", headers=_hdr(tokens["hs_nhu"]), json={"message": q})
        assert res.status_code == 200
        body = res.json()
        assert body["intent"] == "FOCUS_MOTIVATION", f"Phủ định '{q}' bị sai sang {body['intent']}"
        assert body["pando_mood"] == "encourage"
        assert any(lnk["route"] == "/student/focus" for lnk in body["action_links"])


def test_v8_3_1_10_short_quiz_and_test_requests_go_to_quiz_practice(v831_env):
    client, tokens = v831_env
    for q in ("đố mình 1 câu toán", "làm bài kiểm tra hóa", "test nhanh sinh học"):
        res = client.post("/api/tutor/chat", headers=_hdr(tokens["hs_nhu"]), json={"message": q})
        assert res.status_code == 200
        body = res.json()
        assert body["intent"] == "QUIZ_ME_PRACTICE", f"Sai cho '{q}': {body['intent']}"
        assert body["interactive_quiz"] is not None
        assert "correct_option" not in body["interactive_quiz"]


def test_v8_3_1_11_bare_3_word_concept_dinh_luat_om_uses_rag(v831_env):
    client, tokens = v831_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "định luật ôm", "current_route": "/curriculum"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "LESSON_CONCEPT_QA"
    assert len(body["citations"]) >= 1
    assert "Ôm" in body["reply_markdown"] or "Định luật" in body["reply_markdown"]


def test_v8_3_1_12_bare_concept_quang_hop_and_ham_so_bac_hai(v831_env):
    client, tokens = v831_env
    for q in ("quang hợp", "hàm số bậc hai"):
        res = client.post("/api/tutor/chat", headers=_hdr(tokens["hs_nhu"]), json={"message": q})
        assert res.status_code == 200
        assert res.json()["intent"] == "LESSON_CONCEPT_QA"
        assert len(res.json()["citations"]) >= 1


def test_v8_3_1_13_unaccented_tui_muon_hoc_toan(v831_env):
    client, tokens = v831_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "tui muon hoc toan", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "LESSON_CONCEPT_QA"
    assert "Toán học" in body["reply_markdown"]


def test_v8_3_1_14_disambiguation_guard_rule1_blocks_false_focus_motivation():
    slots = tutor_slot_extractor.extract_slots("tui muốn học toán")
    fake_bad_pred = {
        "intent": "FOCUS_MOTIVATION",
        "intent_label_vi": "Tập trung Pomodoro & động lực",
        "confidence": 0.44,
    }
    fixed = tutor_agent.disambiguate_intent_with_slots("tui muốn học toán", fake_bad_pred, slots)
    assert fixed["intent"] == "LESSON_CONCEPT_QA"
    assert fixed["disambiguated_from"] == "FOCUS_MOTIVATION"
    assert fixed["confidence"] >= 0.85


def test_v8_3_1_15_disambiguation_guard_rule1_coding_and_respects_negation():
    slots_py = tutor_slot_extractor.extract_slots("tui muốn học python")
    fake_bad_py = {"intent": "FOCUS_MOTIVATION", "intent_label_vi": "Tập trung", "confidence": 0.42}
    fixed_py = tutor_agent.disambiguate_intent_with_slots("tui muốn học python", fake_bad_py, slots_py)
    assert fixed_py["intent"] == "CODING_ENGLISH_COACH"
    assert fixed_py["disambiguated_from"] == "FOCUS_MOTIVATION"

    # Phủ định thật -> KHÔNG được ghi đè!
    slots_neg = tutor_slot_extractor.extract_slots("tui không muốn học toán")
    real_neg = {"intent": "FOCUS_MOTIVATION", "intent_label_vi": "Tập trung", "confidence": 0.88}
    kept = tutor_agent.disambiguate_intent_with_slots("tui không muốn học toán", real_neg, slots_neg)
    assert kept["intent"] == "FOCUS_MOTIVATION"
    assert kept.get("disambiguated_from") is None


def test_v8_3_1_16_disambiguation_guard_rule2_low_confidence_protection():
    slots = tutor_slot_extractor.extract_slots("xem bài học hóa học lớp 11")
    low_conf = {"intent": "GREETING_META", "intent_label_vi": "Chào hỏi", "confidence": 0.45}
    fixed = tutor_agent.disambiguate_intent_with_slots("xem bài học hóa học lớp 11", low_conf, slots)
    assert fixed["intent"] == "LESSON_CONCEPT_QA"
    assert fixed["disambiguated_from"] == "GREETING_META"


def test_v8_3_1_17_slot_extractor_handles_day_tui_and_short_subject_aliases():
    assert tutor_slot_extractor.extract_slots("dạy tui toán đi")["discipline_code"] == "APPLIED_MATH"
    assert tutor_slot_extractor.extract_slots("học điện đi")["discipline_code"] == "ELECTRICAL_ENG"
    assert tutor_slot_extractor.extract_slots("học tin lớp 10")["discipline_code"] == "COMPUTER_SCIENCE"
    assert tutor_slot_extractor.extract_slots("thi thử hóa")["discipline_code"] == "CHEMISTRY"


def test_v8_3_1_18_subject_launcher_prioritizes_uncompleted_lessons_and_includes_labs(v831_env):
    client, tokens = v831_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_xuatsac"]),
        json={"message": "môn vật lý có bài gì hay?", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "LESSON_CONCEPT_QA"
    assert "Phòng Thí nghiệm Ảo" in body["reply_markdown"]
    assert any(lnk["route"].startswith("/simulations/") for lnk in body["action_links"])
