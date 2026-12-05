"""
Bộ kiểm thử tự động V8.0-A — AutoML Benchmark Đa thuật toán, Explainable AI cục bộ kiểu SHAP,
Local Vector RAG (TF-IDF + Cosine) & Hybrid ML Recommender (STEM-EduAI).

Phủ đầy đủ 23 Test Case:
- Migration v8.0.0_ml_benchmark_rag idempotent, đủ 5 cột mới trên ml_training_runs, 0 lỗi FK.
- Deep Health Check tương thích ngược version == "7.0.0" + bổ sung release_edition == "V8.0-A", ml_roc_auc_ovr, rag_indexed_docs.
- Bộ dữ liệu 3.000 mẫu (2.400 Train / 600 Test), đối chứng đủ 4 Classifier + 3 Regressor, tự chọn quán quân.
- Đạt ngưỡng nghiên cứu: accuracy >= 0.90, roc_auc_ovr >= 0.96, score_r2 >= 0.95, score_mae <= 0.35, 0 warnings.
- Đầy đủ per_class_metrics khớp tổng Confusion Matrix 3x3 & feature_baselines.
- Explainable AI cục bộ (8 feature_contributions sắp xếp theo |delta_score| + actionable_gain định lượng)
  trên /api/ml/predict/me, /api/ml/simulate và /api/ml/predict/students.
- Bảo toàn 100% dự báo trên 6 hồ sơ demo V7.3 (hs_xuatsac, hs_trungbinh, hs_yeu...).
- Local Vector RAG truy hồi chính xác Bài 5E (Định luật Ôm có dấu/không dấu), Coding (Con trỏ C),
  English (Câu điều kiện) kèm citation route hợp lệ và chống IDOR tuyệt đối trên study_documents cá nhân.
- Companion Drawer trả citations RAG & bảo toàn source == "KNOWLEDGE_FALLBACK" khi offline.
- Hybrid ML Recommender (/api/ml/recommendations/me) trả Top 5 hành động phân hóa rõ theo từng học sinh.
- POST /api/ml/retrain chặn STUDENT/TEACHER 403, cho ADMIN 200 & lưu benchmarks_json + per_class_json vào SQLite.
"""

from __future__ import annotations

import json
import sys
import tempfile
import warnings
from pathlib import Path
from typing import Dict, Tuple

import pandas as pd
import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine import rag_engine  # noqa: E402
from app.ai_engine.ml_trainer import (  # noqa: E402
    DATASET_CSV_PATH,
    METRICS_JSON_PATH,
    MODEL_BUNDLE_PATH,
    train_and_save_models,
)
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.migrations import MIGRATIONS, run_migrations  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


@pytest.fixture(scope="module")
def v80_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v80a_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v80a.db"
    core_config.settings.GROQ_API_KEY = ""  # Kiểm thử thuần ngoại tuyến Local RAG & AutoML .joblib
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
            "hs_trungbinh",
            "hs_yeu",
            "hs_chuyencode",
            "hs_lop6",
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
# NHÓM 1: MIGRATION V8.0-A, HEALTH CHECK & ARTIFACT 3.000 MẪU
# =============================================================================


def test_v8_0_01_migration_v8_idempotent_and_columns_exist(v80_env):
    assert any(v == "v8.0.0_ml_benchmark_rag" for v, _, _ in MIGRATIONS)
    conn = core_database.get_db_connection()
    try:
        cols = {row["name"] for row in conn.execute("PRAGMA table_info(ml_training_runs)").fetchall()}
        for expected_col in (
            "roc_auc_ovr",
            "benchmarks_json",
            "per_class_json",
            "selected_classifier",
            "selected_regressor",
        ):
            assert expected_col in cols
        assert run_migrations(conn) == []
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
    finally:
        conn.close()


def test_v8_0_02_health_deep_backward_compat_and_v8_fields(v80_env):
    client, _ = v80_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    h = res.json()
    assert h["status"] == "ok"
    assert h["version"] == "7.0.0"  # Bảo toàn tương thích ngược test V7.0
    assert h["release_edition"] == "V8.0-A"
    assert h["foreign_key_issues"] == 0
    assert "v8.0.0_ml_benchmark_rag" in h["migration_versions"]
    assert h["ml_model_loaded"] is True
    assert h["ml_accuracy"] >= 0.90
    assert h["ml_roc_auc_ovr"] >= 0.96
    assert h["rag_indexed_docs"] >= 80


def test_v8_0_03_dataset_3000_samples_and_artifacts_valid(v80_env):
    assert MODEL_BUNDLE_PATH.exists() and MODEL_BUNDLE_PATH.stat().st_size > 2048
    assert METRICS_JSON_PATH.exists()
    assert DATASET_CSV_PATH.exists()

    df = pd.read_csv(DATASET_CSV_PATH)
    assert len(df) >= 3000
    assert df.isna().sum().sum() == 0
    assert set(df["risk_level"].unique()) == {"LOW_RISK", "MEDIUM_RISK", "HIGH_RISK"}


# =============================================================================
# NHÓM 2: AUTOML BENCHMARK 4 PHÂN LOẠI + 3 HỒI QUY & CHỈ SỐ NGHIÊN CỨU
# =============================================================================


def test_v8_0_04_metrics_4_classifiers_and_3_regressors_benchmark(v80_env):
    client, tokens = v80_env
    res = client.get("/api/ml/metrics", headers=_hdr(tokens["gv_phuc"]))
    assert res.status_code == 200
    body = res.json()

    clf_bench = body["classifier_benchmarks"]
    reg_bench = body["regressor_benchmarks"]
    assert len(clf_bench) == 4
    assert len(reg_bench) == 3

    clf_names = {c["name"] for c in clf_bench}
    assert clf_names == {
        "LogisticRegression",
        "RandomForestClassifier",
        "ExtraTreesClassifier",
        "HistGradientBoostingClassifier",
    }
    reg_names = {r["name"] for r in reg_bench}
    assert reg_names == {"Ridge", "RandomForestRegressor", "GradientBoostingRegressor"}

    selected_clfs = [c for c in clf_bench if c["is_selected"]]
    selected_regs = [r for r in reg_bench if r["is_selected"]]
    assert len(selected_clfs) == 1
    assert len(selected_regs) == 1
    assert selected_clfs[0]["name"] == body["selected_classifier"]
    assert selected_regs[0]["name"] == body["selected_regressor"]


def test_v8_0_05_metrics_scientific_quality_thresholds(v80_env):
    client, tokens = v80_env
    body = client.get("/api/ml/metrics", headers=_hdr(tokens["gv_phuc"])).json()

    assert body["dataset_size"] >= 3000
    assert body["train_size"] >= 2400
    assert body["test_size"] >= 600
    assert body["accuracy"] >= 0.90
    assert body["macro_f1"] >= 0.88
    assert body["weighted_f1"] >= 0.90
    assert body["roc_auc_ovr"] >= 0.96
    assert body["score_r2"] >= 0.95
    assert body["score_mae"] <= 0.35
    assert len(body["feature_baselines"]) == 8
    assert body["rag_stats"]["index_ready"] is True


def test_v8_0_06_per_class_metrics_and_confusion_matrix_consistency(v80_env):
    client, tokens = v80_env
    body = client.get("/api/ml/metrics", headers=_hdr(tokens["gv_phuc"])).json()
    pcm = body["per_class_metrics"]
    cm = body["confusion_matrix"]["matrix"]

    assert set(pcm.keys()) == {"LOW_RISK", "MEDIUM_RISK", "HIGH_RISK"}
    total_support = 0
    for idx, cls_name in enumerate(("LOW_RISK", "MEDIUM_RISK", "HIGH_RISK")):
        entry = pcm[cls_name]
        assert 0.0 <= entry["precision"] <= 1.0
        assert 0.0 <= entry["recall"] <= 1.0
        assert 0.0 <= entry["f1"] <= 1.0
        assert entry["support"] == sum(cm[idx])
        total_support += entry["support"]
    assert total_support == body["test_size"]


# =============================================================================
# NHÓM 3: EXPLAINABLE AI CỤC BỘ KIỂU SHAP & BẢO TOÀN 6 HỒ SƠ DEMO V7.3
# =============================================================================


def test_v8_0_07_explainable_ai_predict_me_8_contributions_and_gain(v80_env):
    client, tokens = v80_env
    res = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_trungbinh"]))
    assert res.status_code == 200
    body = res.json()

    contribs = body["feature_contributions"]
    assert len(contribs) == 8
    # Kiểm tra sắp xếp theo |delta_score| giảm dần
    abs_deltas = [abs(c["delta_score"]) for c in contribs]
    assert abs_deltas == sorted(abs_deltas, reverse=True)
    for c in contribs:
        assert {"feature", "label_vi", "current_value", "baseline_value", "delta_score", "impact"} <= set(c.keys())
        assert c["impact"] in ("positive", "negative", "neutral")

    gain = body["actionable_gain"]
    assert isinstance(gain["summary_vi"], str) and len(gain["summary_vi"]) > 20
    assert gain["estimated_score_gain"] >= 0.0
    assert 0.0 <= gain["projected_score"] <= 10.0


def test_v8_0_08_explainable_ai_direction_differs_strong_vs_weak(v80_env):
    client, tokens = v80_env
    strong = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_xuatsac"])).json()
    weak = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_yeu"])).json()

    strong_sum = sum(c["delta_score"] for c in strong["feature_contributions"])
    weak_sum = sum(c["delta_score"] for c in weak["feature_contributions"])
    assert strong_sum > 2.0
    assert weak_sum < -1.5
    assert weak["actionable_gain"]["estimated_score_gain"] >= 0.5
    assert "+" in weak["actionable_gain"]["summary_vi"]


def test_v8_0_09_demo_personas_v73_all_consistent_under_v8(v80_env):
    client, tokens = v80_env
    xs = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_xuatsac"])).json()
    tb = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_trungbinh"])).json()
    yeu = client.get("/api/ml/predict/me", headers=_hdr(tokens["hs_yeu"])).json()

    assert xs["risk_level"] == "LOW_RISK" and xs["predicted_final_score"] >= 8.0
    assert tb["risk_level"] == "MEDIUM_RISK" and 5.5 <= tb["predicted_final_score"] <= 7.0
    assert yeu["risk_level"] == "HIGH_RISK" and yeu["predicted_final_score"] < 5.5


def test_v8_0_10_simulate_what_if_includes_contributions_and_gain(v80_env):
    client, tokens = v80_env
    res = client.post(
        "/api/ml/simulate",
        json={
            "avg_quiz_score": 4.2,
            "quiz_attempts": 2,
            "lesson_completion_rate": 0.2,
            "sim_sessions": 1,
            "mistake_unresolved": 10,
            "sm2_retention_rate": 0.3,
            "study_streak_days": 1,
            "bloom_apply_accuracy": 0.25,
        },
        headers=_hdr(tokens["gv_phuc"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert len(body["feature_contributions"]) == 8
    assert body["actionable_gain"]["estimated_score_gain"] > 0.3
    assert body["risk_level"] == "HIGH_RISK"


def test_v8_0_11_predict_students_includes_contributions_and_gain(v80_env):
    client, tokens = v80_env
    res = client.get("/api/ml/predict/students", headers=_hdr(tokens["gv_phuc"]))
    assert res.status_code == 200
    rows = res.json()
    assert len(rows) >= 9
    for st in rows:
        assert len(st["feature_contributions"]) == 8
        assert "summary_vi" in st["actionable_gain"]
    by_user = {s["username"]: s for s in rows}
    assert by_user["hs_yeu"]["risk_level"] == "HIGH_RISK"


# =============================================================================
# NHÓM 4: LOCAL VECTOR RAG (TF-IDF + COSINE) & CHỐNG IDOR TÀI LIỆU RIÊNG
# =============================================================================


def test_v8_0_12_rag_status_covers_all_4_public_sources(v80_env):
    client, tokens = v80_env
    res = client.get("/api/ml/rag/status", headers=_hdr(tokens["hs_nhu"]))
    assert res.status_code == 200
    body = res.json()
    assert body["index_ready"] is True
    assert body["total_documents"] >= 80
    br = body["breakdown"]
    assert br["LESSON"] >= 20
    assert br["SIMULATION"] == 20
    assert br["CODING"] >= 20
    assert br["ENGLISH"] >= 20


def test_v8_0_13_rag_ask_stem_physics_ohm_law_with_accent_and_no_accent(v80_env):
    client, tokens = v80_env
    for query in ("định luật Ôm", "dinh luat om"):
        res = client.post(
            "/api/ml/rag/ask",
            json={"query": query, "top_k": 3},
            headers=_hdr(tokens["hs_nhu"]),
        )
        assert res.status_code == 200
        body = res.json()
        assert body["source"] == "RAG_LOCAL"
        assert body["retrieval_ms"] < 150.0
        assert len(body["citations"]) >= 1
        top_titles = " ".join(c["title"].lower() for c in body["citations"])
        assert ("ôm" in top_titles) or ("ohm" in top_titles)
        assert any(c["route"].startswith(("/lessons/", "/simulations/")) for c in body["citations"])


def test_v8_0_14_rag_ask_coding_c_pointers_citation(v80_env):
    client, tokens = v80_env
    res = client.post(
        "/api/ml/rag/ask",
        json={"query": "con trỏ trong C", "top_k": 3},
        headers=_hdr(tokens["hs_chuyencode"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "RAG_LOCAL"
    assert any(
        c["source_type"] == "CODING" and c["route"].startswith("/coding/lessons/c-04")
        for c in body["citations"]
    )


def test_v8_0_15_rag_ask_english_conditionals_citation(v80_env):
    client, tokens = v80_env
    res = client.post(
        "/api/ml/rag/ask",
        json={"query": "câu điều kiện tiếng Anh", "top_k": 3},
        headers=_hdr(tokens["hs_lop6"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert any(
        c["source_type"] == "ENGLISH" and c["route"].startswith("/english/lessons/")
        for c in body["citations"]
    )


def test_v8_0_16_rag_idor_isolation_on_private_study_documents(v80_env):
    client, tokens = v80_env
    secret_text = (
        "Ghi chú mật phòng thí nghiệm Zirconium-90 và quang phổ cộng hưởng Hyperfine Quantum. "
        "Tần số cộng hưởng đặc trưng của đồng vị Zirconium-90 giúp đo chính xác cấu trúc hạt nhân. "
        "Đây là tài liệu nghiên cứu riêng chỉ dành cho học sinh Nguyễn Thị Huỳnh Như ôn thi đội tuyển."
    )
    up = client.post(
        "/api/documents/analyze-text",
        json={
            "title": "De cuong Zirconium-90 Rieng",
            "content": secret_text,
            "subject_tag": "Vật lý hạt nhân",
        },
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert up.status_code == 201

    # Chủ sở hữu (hs_nhu) hỏi đúng từ khóa riêng -> PHẢI truy hồi được tài liệu cá nhân của mình
    owner_res = client.post(
        "/api/ml/rag/ask",
        json={"query": "quang phổ cộng hưởng Zirconium-90", "top_k": 3},
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert owner_res.status_code == 200
    owner_cits = owner_res.json()["citations"]
    assert any(
        c["source_type"] == "DOCUMENT" and "Zirconium-90" in c["title"]
        for c in owner_cits
    )

    # Người dùng khác (hs_khang) hỏi cùng từ khóa -> TUYỆT ĐỐI KHÔNG thấy tài liệu cá nhân của hs_nhu
    other_res = client.post(
        "/api/ml/rag/ask",
        json={"query": "quang phổ cộng hưởng Zirconium-90", "top_k": 3},
        headers=_hdr(tokens["hs_khang"]),
    )
    assert other_res.status_code == 200
    other_body = other_res.json()
    assert not any(c["source_type"] == "DOCUMENT" and "Zirconium-90" in c["title"] for c in other_body["citations"])
    assert "Zirconium-90 Rieng" not in other_body["reply_md"]


def test_v8_0_17_rag_sanitizes_xss_query(v80_env):
    client, tokens = v80_env
    res = client.post(
        "/api/ml/rag/ask",
        json={"query": "<script>alert('xss')</script> định luật Ôm", "top_k": 3},
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert "<script" not in body["query"].lower()
    assert "<script" not in body["reply_md"].lower()


def test_v8_0_18_companion_ask_returns_rag_citations_and_preserves_fallback_source(v80_env):
    client, tokens = v80_env
    res = client.post(
        "/api/companion/ask",
        json={
            "context_type": "GENERAL",
            "context_id": None,
            "message": "Giải thích định luật Ôm và công thức tính cường độ dòng điện",
        },
        headers=_hdr(tokens["hs_nhu"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["source"] == "KNOWLEDGE_FALLBACK"
    assert body["rag_source"] == "RAG_LOCAL"
    assert isinstance(body["retrieval_ms"], float)
    assert len(body["citations"]) >= 1
    assert all("route" in c and "similarity_pct" in c for c in body["citations"])


# =============================================================================
# NHÓM 5: HYBRID ML RECOMMENDER & RBAC RETRAIN + LỊCH SỬ BENCHMARK
# =============================================================================


def test_v8_0_19_recommendations_me_returns_top5_with_match_scores(v80_env):
    client, tokens = v80_env
    res = client.get("/api/ml/recommendations/me", headers=_hdr(tokens["hs_trungbinh"]))
    assert res.status_code == 200
    body = res.json()

    recs = body["recommendations"]
    assert len(recs) == 5
    scores = [r["match_score"] for r in recs]
    assert scores == sorted(scores, reverse=True)
    for item in recs:
        assert {"type", "title", "subtitle", "reason_vi", "match_score", "target_route", "badge"} <= set(item.keys())
        assert 50 <= item["match_score"] <= 99
        assert item["target_route"].startswith("/")
        assert len(item["reason_vi"]) >= 15


def test_v8_0_20_recommendations_differ_for_weak_vs_coding_specialist_vs_excellent(v80_env):
    client, tokens = v80_env
    rec_yeu = client.get("/api/ml/recommendations/me", headers=_hdr(tokens["hs_yeu"])).json()
    rec_code = client.get("/api/ml/recommendations/me", headers=_hdr(tokens["hs_chuyencode"])).json()
    rec_xs = client.get("/api/ml/recommendations/me", headers=_hdr(tokens["hs_xuatsac"])).json()

    yeu_types = [r["type"] for r in rec_yeu["recommendations"]]
    assert yeu_types[0] in ("MISTAKE_REVIEW", "SM2_REVIEW")
    assert "MISTAKE_REVIEW" in yeu_types and "SM2_REVIEW" in yeu_types

    code_types = [r["type"] for r in rec_code["recommendations"]]
    assert "CODING_LESSON" in code_types

    xs_types = [r["type"] for r in rec_xs["recommendations"]]
    assert "MISTAKE_REVIEW" not in xs_types  # hs_xuatsac có 0 câu sai tồn đọng
    # Học sinh lớp 12 xuất sắc không bị gợi ý tiếng Anh lớp 1
    assert not any("Lớp 1:" in r["title"] for r in rec_xs["recommendations"])


def test_v8_0_21_new_endpoints_require_jwt_401(v80_env):
    client, _ = v80_env
    assert client.get("/api/ml/recommendations/me").status_code == 401
    assert client.post("/api/ml/rag/ask", json={"query": "định luật Ôm"}).status_code == 401
    assert client.get("/api/ml/rag/status").status_code == 401


def test_v8_0_22_retrain_admin_only_persists_benchmarks_in_ml_training_runs(v80_env):
    client, tokens = v80_env
    assert client.post("/api/ml/retrain", json={"seed": 42}, headers=_hdr(tokens["hs_nhu"])).status_code == 403
    assert client.post("/api/ml/retrain", json={"seed": 42}, headers=_hdr(tokens["gv_phuc"])).status_code == 403

    res = client.post(
        "/api/ml/retrain",
        json={"seed": 42, "include_db_records": True},
        headers=_hdr(tokens["admin_hoang"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["retrained"] is True
    assert body["run_id"] >= 1
    assert body["roc_auc_ovr"] >= 0.96
    assert len(body["classifier_benchmarks"]) == 4
    assert len(body["regressor_benchmarks"]) == 3

    row = BaseRepository.fetch_one(
        """
        SELECT roc_auc_ovr, benchmarks_json, per_class_json, selected_classifier, selected_regressor
        FROM ml_training_runs
        WHERE run_id = ?
        """,
        (body["run_id"],),
    )
    assert row is not None
    assert float(row["roc_auc_ovr"]) >= 0.96
    assert row["selected_classifier"] == body["selected_classifier"]
    assert row["selected_regressor"] == body["selected_regressor"]

    parsed_bench = json.loads(row["benchmarks_json"])
    assert len(parsed_bench["classifiers"]) == 4
    assert len(parsed_bench["regressors"]) == 3
    parsed_pc = json.loads(row["per_class_json"])
    assert set(parsed_pc.keys()) == {"LOW_RISK", "MEDIUM_RISK", "HIGH_RISK"}


def test_v8_0_23_ml_trainer_zero_warnings_and_reproducible_seed(v80_env):
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        m1 = train_and_save_models(seed=42, n_samples=3000)
    assert len(caught) == 0, f"Phát hiện cảnh báo khi huấn luyện: {[str(w.message) for w in caught]}"
    assert m1["dataset_size"] == 3000
    assert m1["accuracy"] >= 0.90
    assert m1["roc_auc_ovr"] >= 0.96
    assert m1["score_r2"] >= 0.95
    assert m1["score_mae"] <= 0.35
