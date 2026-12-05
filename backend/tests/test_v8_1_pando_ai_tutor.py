"""
Bộ kiểm thử tự động V8.1 — Chatbox Gia sư AI Toàn năng "Pando AI Tutor"
(Intent NLP .joblib + System Guide KB + Context-Aware Local RAG + Study Planner + Proactive Reminders).

Phủ 26 Test Case kiểm chứng toàn diện:
- Tồn tại artifact thật pando_intent_bundle.joblib / .json / .csv, >= 720 mẫu, Accuracy >= 92%, Macro-F1 >= 90%.
- Phân loại chuẩn xác đủ 8 ý định tiếng Việt cả có dấu & không dấu.
- Migration v8.1.0_pando_ai_tutor tạo 3 bảng 3NF (tổng 45 bảng), idempotent, 0 lỗi FK.
- /api/tutor/chat xử lý đầy đủ hướng dẫn hệ thống (SM-2 & ngữ cảnh current_route), RAG bài học có citations,
  lập kế hoạch 7 ngày lưu thẳng DB, nhắc việc từ dữ liệu thật hs_yeu, chiến thuật thi 2025, Coding/English & Pomodoro.
- Lịch sử chat chống XSS & cô lập IDOR; xóa lịch sử không ảnh hưởng người dùng khác.
- Lập kế hoạch 1/3/7 ngày, tick hoàn thành +10 XP (chống tick lặp, trần tối đa 5 lượt/ngày), chặn IDOR 403 + BLOCK_403.
- /api/tutor/reminders đúng dữ liệu thật cho học sinh (hs_yeu) và giáo viên (gv_phuc).
- /api/tutor/retrain-intent chặn STUDENT/TEACHER 403, cho ADMIN 200 + ghi audit_logs.
- /api/admin/backup chứa 3 bảng tutor_* trong extended_data & giữ đúng 11 bảng lõi.
- Kiểm định bảo mật tĩnh Frontend V8.1 (0 eval/XSS/console.log/#6366f1/backdrop-blur/window.alert).
"""

from __future__ import annotations

import pathlib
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

from app.ai_engine import tutor_intent_trainer  # noqa: E402
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.migrations import run_migrations  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def v81_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v81_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v81.db"
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for username in (
            "hs_nhu",
            "hs_khang",
            "hs_xuatsac",
            "hs_yeu",
            "hs_chuyencode",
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


def test_v8_1_01_intent_artifacts_exist_and_meet_quality_thresholds():
    tutor_intent_trainer.ensure_intent_model_loaded()
    assert tutor_intent_trainer.INTENT_BUNDLE_PATH.exists()
    assert tutor_intent_trainer.INTENT_METRICS_PATH.exists()
    assert tutor_intent_trainer.INTENT_DATASET_PATH.exists()

    metrics = tutor_intent_trainer.get_intent_metrics()
    assert metrics["dataset_size"] >= 720
    assert metrics["num_intents"] >= 8
    assert metrics["accuracy"] >= 0.92
    assert metrics["macro_f1"] >= 0.90
    assert metrics["cv_f1_mean"] >= 0.90
    cm = metrics["confusion_matrix"]["matrix"]
    assert len(cm) >= 8 and all(len(row) == len(cm) for row in cm)


def test_v8_1_02_predict_all_8_intents_accented_vietnamese():
    samples = [
        ("SM-2 là gì và dùng như thế nào?", "SYSTEM_HOWTO"),
        ("Định luật Ôm là gì và công thức tính dòng điện?", "LESSON_CONCEPT_QA"),
        ("Lập kế hoạch học tập 7 ngày giúp mình với", "STUDY_PLAN_CREATE"),
        ("Hôm nay tui cần làm gì trước tiên?", "DAILY_REMINDER_NEXT"),
        ("Làm sao để gỡ câu sai và làm tốt phần II Đúng Sai 4 ý 2025?", "MISTAKE_EXAM_COACH"),
        ("Mất gốc Tiếng Anh bắt đầu học từ đâu và nên học Python hay C++?", "CODING_ENGLISH_COACH"),
        ("Mình lười học và mất tập trung quá, động viên mình với", "FOCUS_MOTIVATION"),
        ("Chào Pando, bạn làm được những gì?", "GREETING_META"),
    ]
    for text, expected in samples:
        pred = tutor_intent_trainer.predict_intent(text)
        assert pred["intent"] == expected, f"Sai ý định cho '{text}': nhận {pred['intent']}, kỳ vọng {expected}"
        assert 0.0 < pred["confidence"] <= 1.0


def test_v8_1_03_predict_all_8_intents_unaccented_vietnamese():
    samples = [
        ("SM-2 dung lam sao vay?", "SYSTEM_HOWTO"),
        ("dinh luat om la gi", "LESSON_CONCEPT_QA"),
        ("lap ke hoach hoc 7 ngay", "STUDY_PLAN_CREATE"),
        ("hom nay tui can lam gi", "DAILY_REMINDER_NEXT"),
        ("lam sao go cau sai de thi 2025", "MISTAKE_EXAM_COACH"),
        ("mat goc tieng anh bat dau tu dau", "CODING_ENGLISH_COACH"),
        ("minh luoi hoc va mat tap trung qua", "FOCUS_MOTIVATION"),
        ("chao Pando", "GREETING_META"),
    ]
    for text, expected in samples:
        pred = tutor_intent_trainer.predict_intent(text)
        assert pred["intent"] == expected, f"Sai ý định không dấu cho '{text}': nhận {pred['intent']}"


def test_v8_1_04_deep_health_and_v8_1_0_migration_45_tables(v81_env):
    client, _ = v81_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["version"] == "7.0.0"
    assert body["db_integrity"] == "ok"
    assert body["foreign_key_issues"] == 0
    assert body["tables_count"] >= 45
    assert body["migrations_applied"] >= 16
    assert "v8.1.0_pando_ai_tutor" in body["migration_versions"]
    assert body["tutor_intent_loaded"] is True
    assert body["tutor_intent_accuracy"] >= 0.92


def test_v8_1_05_ml_metrics_exposes_tutor_intent_metrics(v81_env):
    client, tokens = v81_env
    res = client.get("/api/ml/metrics", headers=_hdr(tokens["gv_phuc"]))
    assert res.status_code == 200
    body = res.json()
    assert "tutor_intent_metrics" in body
    assert body["tutor_intent_metrics"]["accuracy"] >= 0.92
    assert body["tutor_intent_metrics"]["macro_f1"] >= 0.90


def test_v8_1_06_intent_metrics_endpoint_200(v81_env):
    client, tokens = v81_env
    res = client.get("/api/tutor/intent-metrics", headers=_hdr(tokens["hs_nhu"]))
    assert res.status_code == 200
    body = res.json()
    assert body["num_intents"] >= 8
    assert len(body["intents"]) >= 8
    assert len(body["per_class_metrics"]) >= 8


def test_v8_1_07_chat_system_howto_sm2_and_route_context(v81_env):
    client, tokens = v81_env
    hdr = _hdr(tokens["hs_nhu"])

    r1 = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "SM-2 dùng làm sao?", "current_route": "/student/home"},
    )
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["intent"] == "SYSTEM_HOWTO"
    assert b1["ai_source"] == "TUTOR_LOCAL_TRAINED"
    assert any(lnk["route"] == "/student/review" for lnk in b1["action_links"])

    r2 = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "Trang này dùng làm sao?", "current_route": "/student/focus"},
    )
    assert r2.status_code == 200
    b2 = r2.json()
    assert b2["intent"] == "SYSTEM_HOWTO"
    assert "pomodoro" in b2["reply_markdown"].lower()
    assert any(lnk["route"] == "/student/focus" for lnk in b2["action_links"])


def test_v8_1_08_chat_lesson_concept_qa_rag_citations(v81_env):
    client, tokens = v81_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "Định luật Ôm là gì?", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "LESSON_CONCEPT_QA"
    assert len(body["citations"]) >= 1
    assert any("/lessons/" in c["route"] or "/simulations/" in c["route"] for c in body["citations"])


def test_v8_1_09_chat_lesson_route_context_aware(v81_env):
    client, tokens = v81_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "Giải thích bài này giúp mình", "current_route": "/lessons/1"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "LESSON_CONCEPT_QA"
    assert len(body["reply_markdown"]) > 40


def test_v8_1_10_chat_hs_yeu_daily_reminder_real_data(v81_env):
    client, tokens = v81_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_yeu"]),
        json={"message": "hôm nay tui cần làm gì", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "DAILY_REMINDER_NEXT"
    assert "HIGH_RISK" in body["reply_markdown"] or "câu sai" in body["reply_markdown"].lower()
    assert any(lnk["route"] == "/student/mistakes" for lnk in body["action_links"])


def test_v8_1_11_chat_hs_xuatsac_creates_7day_study_plan_in_db(v81_env):
    client, tokens = v81_env
    hdr = _hdr(tokens["hs_xuatsac"])
    res = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "lập kế hoạch học 7 ngày", "current_route": "/student/home"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "STUDY_PLAN_CREATE"
    assert body["generated_plan_id"] is not None
    assert any(lnk["route"] == "#tutor:plan" for lnk in body["action_links"])

    plan_res = client.get("/api/tutor/plans", headers=hdr)
    assert plan_res.status_code == 200
    plan = plan_res.json()["active_plan"]
    assert plan["plan_id"] == body["generated_plan_id"]
    assert plan["duration_days"] == 7
    assert len(plan["items"]) == 14


def test_v8_1_12_chat_mistake_exam_coach_2025(v81_env):
    client, tokens = v81_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_yeu"]),
        json={"message": "Làm sao gỡ câu sai và làm câu Đúng Sai 4 ý chuẩn 2025?"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "MISTAKE_EXAM_COACH"
    assert "0.10" in body["reply_markdown"] and "1.00" in body["reply_markdown"]
    assert any(lnk["route"] == "/student/mistakes" for lnk in body["action_links"])


def test_v8_1_13_chat_coding_english_coach(v81_env):
    client, tokens = v81_env
    res = client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_chuyencode"]),
        json={"message": "Mất gốc Tiếng Anh bắt đầu từ đâu?"},
    )
    assert res.status_code == 200
    body = res.json()
    assert body["intent"] == "CODING_ENGLISH_COACH"
    assert any(lnk["route"] == "/english" for lnk in body["action_links"])


def test_v8_1_14_chat_focus_motivation_and_greeting(v81_env):
    client, tokens = v81_env
    hdr = _hdr(tokens["hs_nhu"])

    r_focus = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "Mình lười học và mất tập trung quá"},
    )
    assert r_focus.status_code == 200
    assert r_focus.json()["intent"] == "FOCUS_MOTIVATION"
    assert r_focus.json()["pando_mood"] == "encourage"
    assert any(lnk["route"] == "/student/focus" for lnk in r_focus.json()["action_links"])

    r_hi = client.post(
        "/api/tutor/chat",
        headers=hdr,
        json={"message": "Chào Pando, bạn làm được những gì?"},
    )
    assert r_hi.status_code == 200
    assert r_hi.json()["intent"] == "GREETING_META"
    assert r_hi.json()["pando_mood"] == "wave"


def test_v8_1_15_chat_xss_sanitization_and_history_isolation(v81_env):
    client, tokens = v81_env
    client.post(
        "/api/tutor/chat",
        headers=_hdr(tokens["hs_nhu"]),
        json={"message": "<script>alert('xss')</script>Định luật Ôm là gì?"},
    )

    h_nhu = client.get("/api/tutor/history", headers=_hdr(tokens["hs_nhu"])).json()["items"]
    assert len(h_nhu) >= 2
    assert all("<script" not in m["content"].lower() for m in h_nhu)

    h_khang = client.get("/api/tutor/history", headers=_hdr(tokens["hs_khang"])).json()["items"]
    assert h_khang == []


def test_v8_1_16_clear_history_only_deletes_own_messages(v81_env):
    client, tokens = v81_env
    xs_before = len(client.get("/api/tutor/history", headers=_hdr(tokens["hs_xuatsac"])).json()["items"])
    assert xs_before >= 2

    del_res = client.delete("/api/tutor/history", headers=_hdr(tokens["hs_nhu"]))
    assert del_res.status_code == 200
    assert del_res.json()["deleted"] >= 2

    assert client.get("/api/tutor/history", headers=_hdr(tokens["hs_nhu"])).json()["items"] == []
    xs_after = len(client.get("/api/tutor/history", headers=_hdr(tokens["hs_xuatsac"])).json()["items"])
    assert xs_after == xs_before


def test_v8_1_17_generate_plans_1_3_7_days_and_deactivate_previous(v81_env):
    client, tokens = v81_env
    hdr = _hdr(tokens["hs_nhu"])

    p1 = client.post("/api/tutor/plans/generate", headers=hdr, json={"duration_days": 1, "goal_focus": "BALANCED"})
    assert p1.status_code == 201
    assert p1.json()["active_plan"]["duration_days"] == 1
    assert len(p1.json()["active_plan"]["items"]) == 3

    p3 = client.post("/api/tutor/plans/generate", headers=hdr, json={"duration_days": 3, "goal_focus": "EXAM_PREP"})
    assert p3.status_code == 201
    assert p3.json()["active_plan"]["duration_days"] == 3
    assert len(p3.json()["active_plan"]["items"]) == 6

    p7 = client.post("/api/tutor/plans/generate", headers=hdr, json={"duration_days": 7, "goal_focus": "FIX_WEAKNESS"})
    assert p7.status_code == 201
    plan7 = p7.json()["active_plan"]
    assert plan7["duration_days"] == 7
    assert len(plan7["items"]) == 14

    # Chỉ có duy nhất 1 kế hoạch đang kích hoạt của hs_nhu
    active_cnt = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM tutor_study_plans p JOIN users u ON u.user_id = p.user_id WHERE u.username = 'hs_nhu' AND p.is_active = 1"
    )["c"]
    assert active_cnt == 1


def test_v8_1_18_toggle_plan_item_awards_10_xp_and_prevents_retick_farming(v81_env):
    client, tokens = v81_env
    hdr = _hdr(tokens["hs_nhu"])
    plan = client.get("/api/tutor/plans", headers=hdr).json()["active_plan"]
    first_item_id = plan["items"][0]["item_id"]

    # Lần 1: tick hoàn thành -> +10 XP
    r1 = client.patch(f"/api/tutor/plans/items/{first_item_id}", headers=hdr, json={"is_completed": True})
    assert r1.status_code == 200
    assert r1.json()["xp_awarded"] == 10
    assert r1.json()["daily_xp_slots_used"] == 1
    assert r1.json()["item"]["is_completed"] is True

    # Bỏ tick -> 0 XP
    r2 = client.patch(f"/api/tutor/plans/items/{first_item_id}", headers=hdr, json={"is_completed": False})
    assert r2.status_code == 200
    assert r2.json()["xp_awarded"] == 0

    # Tick lại chính item đó -> chống farm XP (xp_awarded == 0)
    r3 = client.patch(f"/api/tutor/plans/items/{first_item_id}", headers=hdr, json={"is_completed": True})
    assert r3.status_code == 200
    assert r3.json()["xp_awarded"] == 0
    assert r3.json()["daily_xp_slots_used"] == 1


def test_v8_1_19_toggle_plan_item_xp_cap_max_5_per_day(v81_env):
    client, tokens = v81_env
    hdr = _hdr(tokens["hs_nhu"])
    plan = client.get("/api/tutor/plans", headers=hdr).json()["active_plan"]

    # Tick thêm 4 nhiệm vụ khác (tổng đủ 5/5 lượt XP trong ngày)
    for idx in range(1, 5):
        item_id = plan["items"][idx]["item_id"]
        r = client.patch(f"/api/tutor/plans/items/{item_id}", headers=hdr, json={"is_completed": True})
        assert r.status_code == 200
        assert r.json()["xp_awarded"] == 10
        assert r.json()["daily_xp_slots_used"] == idx + 1

    # Nhiệm vụ thứ 6 trong ngày: vẫn lưu hoàn thành nhưng xp_awarded == 0
    sixth_id = plan["items"][5]["item_id"]
    r6 = client.patch(f"/api/tutor/plans/items/{sixth_id}", headers=hdr, json={"is_completed": True})
    assert r6.status_code == 200
    assert r6.json()["item"]["is_completed"] is True
    assert r6.json()["xp_awarded"] == 0
    assert r6.json()["daily_xp_slots_used"] == 5


def test_v8_1_20_toggle_plan_item_idor_blocked_403_and_logged_block_403(v81_env):
    client, tokens = v81_env
    nhu_plan = client.get("/api/tutor/plans", headers=_hdr(tokens["hs_nhu"])).json()["active_plan"]
    victim_item_id = nhu_plan["items"][7]["item_id"]

    attack_res = client.patch(
        f"/api/tutor/plans/items/{victim_item_id}",
        headers=_hdr(tokens["hs_khang"]),
        json={"is_completed": True},
    )
    assert attack_res.status_code == 403

    audit_row = BaseRepository.fetch_one(
        """
        SELECT action_type, entity_name, entity_id
        FROM audit_logs
        WHERE action_type = 'BLOCK_403' AND entity_name = 'tutor_plan_items' AND entity_id = ?
        ORDER BY log_id DESC LIMIT 1
        """,
        (victim_item_id,),
    )
    assert audit_row is not None


def test_v8_1_21_reminders_for_hs_yeu_vs_teacher_gv_phuc(v81_env):
    client, tokens = v81_env

    r_yeu = client.get("/api/tutor/reminders", headers=_hdr(tokens["hs_yeu"]))
    assert r_yeu.status_code == 200
    b_yeu = r_yeu.json()
    assert b_yeu["urgent_count"] >= 2
    assert b_yeu["unresolved_mistakes"] >= 9
    assert any(item["target_route"] == "/student/mistakes" for item in b_yeu["reminders"])

    r_gv = client.get("/api/tutor/reminders", headers=_hdr(tokens["gv_phuc"]))
    assert r_gv.status_code == 200
    b_gv = r_gv.json()
    assert b_gv["role"] == "TEACHER"
    assert any(item["target_route"] == "/ai-lab" for item in b_gv["reminders"])


def test_v8_1_22_retrain_intent_rbac_admin_only(v81_env):
    client, tokens = v81_env

    assert client.post("/api/tutor/retrain-intent", headers=_hdr(tokens["hs_nhu"]), json={"seed": 42}).status_code == 403
    assert client.post("/api/tutor/retrain-intent", headers=_hdr(tokens["gv_phuc"]), json={"seed": 42}).status_code == 403

    r_admin = client.post("/api/tutor/retrain-intent", headers=_hdr(tokens["admin_hoang"]), json={"seed": 42})
    assert r_admin.status_code == 200
    body = r_admin.json()
    assert body["accuracy"] >= 0.92
    assert body["macro_f1"] >= 0.90

    audit_row = BaseRepository.fetch_one(
        "SELECT action_type FROM audit_logs WHERE action_type = 'RETRAIN_TUTOR_INTENT' ORDER BY log_id DESC LIMIT 1"
    )
    assert audit_row is not None


def test_v8_1_23_unauthenticated_tutor_endpoints_401(v81_env):
    client, _ = v81_env
    assert client.post("/api/tutor/chat", json={"message": "Chào Pando"}).status_code == 401
    assert client.get("/api/tutor/history").status_code == 401
    assert client.delete("/api/tutor/history").status_code == 401
    assert client.get("/api/tutor/reminders").status_code == 401
    assert client.get("/api/tutor/plans").status_code == 401
    assert client.post("/api/tutor/plans/generate", json={"duration_days": 3}).status_code == 401
    assert client.get("/api/tutor/intent-metrics").status_code == 401


def test_v8_1_24_admin_backup_includes_3_tutor_tables_and_keeps_11_core(v81_env):
    client, tokens = v81_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin_hoang"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    for tbl in ("tutor_messages", "tutor_study_plans", "tutor_plan_items"):
        assert tbl in body["extended_data"]
        assert len(body["extended_data"][tbl]) >= 1


def test_v8_1_25_migration_v8_1_0_idempotent_and_fk_clean(v81_env):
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


def test_v8_1_26_frontend_v8_1_widget_and_zero_forbidden_patterns():
    frontend_src = REPO_ROOT / "frontend" / "src"
    widget_path = frontend_src / "components" / "UI" / "PandoTutorWidget.jsx"
    shell_path = frontend_src / "components" / "Layout" / "AppShell.jsx"
    ailab_path = frontend_src / "pages" / "AIMLAnalyticsPage.jsx"

    assert widget_path.exists()
    assert "PandoTutorWidget" in shell_path.read_text(encoding="utf-8")
    assert "tutor_intent_metrics" in ailab_path.read_text(encoding="utf-8")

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
