"""
Bộ kiểm thử tự động V7.0 — Lõi ML Tự Huấn Luyện (.joblib), Tài liệu AI (PDF/DOCX/TXT/MD) & Luyện Nói Tiếng Anh.

Phủ đầy đủ 26 Test Case:
- Tồn tại thật các artifact (.joblib, metrics.json, dataset.csv), Accuracy >= 0.85, R2 >= 0.80.
- Deep Health Check trả version == "7.0.0", ml_model_loaded == True, migrations_applied >= 11, foreign_key_issues == 0.
- GET /api/ml/metrics, GET /api/ml/predict/me (tổng xác suất = 100%, điểm trong [0..10]), GET /api/ml/predict/students (RBAC).
- POST /api/ml/simulate phản ứng đúng chiều khi tăng/giảm đặc trưng học tập.
- POST /api/ml/retrain chặn STUDENT/TEACHER 403, cho ADMIN 200 và lưu ml_training_runs + audit_logs.
- Tải lên thật .txt, .md, .pdf (pypdf), .docx (python-docx) + POST /api/documents/analyze-text.
- Chặn tệp giả mạo Magic Bytes (PDF/DOCX giả -> 400), đuôi không hỗ trợ (400), tệp > 5MB (413).
- Chống IDOR tuyệt đối trên GET/DELETE/import-sm2 tài liệu (403 + BLOCK_403).
- Nạp Flashcards sang review_cards (SM-2) không trùng lặp & cộng +15 XP.
- Chấm phát âm mức từng từ (CORRECT / CLOSE / MISSED) hỗ trợ viết tắt don't <-> do not, lưu lịch sử, +15 XP khi >=75%, chống XSS, backup 11 bảng gốc + 3 bảng mới.
"""

from __future__ import annotations

import io
import sys
import tempfile
from pathlib import Path
from typing import Dict, Tuple

import docx as python_docx
import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.ai_engine.ml_trainer import (  # noqa: E402
    DATASET_CSV_PATH,
    METRICS_JSON_PATH,
    MODEL_BUNDLE_PATH,
)
from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.core.migrations import MIGRATIONS, run_migrations  # noqa: E402
from app.main import app  # noqa: E402
from app.repositories.base_repo import BaseRepository  # noqa: E402


def _make_real_docx_bytes(text: str) -> bytes:
    doc = python_docx.Document()
    for line in text.split("\n"):
        if line.strip():
            doc.add_paragraph(line.strip())
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_real_pdf_bytes(text: str) -> bytes:
    """Tạo tệp PDF 1 trang chuẩn có stream văn bản thật đọc được bằng pypdf."""
    safe_ascii = text.encode("ascii", errors="ignore").decode("ascii").replace("(", "[").replace(")", "]")
    writer = PdfWriter()
    page = writer.add_blank_page(width=595, height=842)
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

    font = DictionaryObject(
        {
            NameObject("/Type"): NameObject("/Font"),
            NameObject("/Subtype"): NameObject("/Type1"),
            NameObject("/BaseFont"): NameObject("/Helvetica"),
        }
    )
    font_ref = writer._add_object(font)
    page[NameObject("/Resources")] = DictionaryObject({NameObject("/Font"): DictionaryObject({NameObject("/F1"): font_ref})})

    lines = [ln.strip() for ln in safe_ascii.split("\n") if ln.strip()][:20]
    stream_cmds = ["BT /F1 12 Tf 40 780 Td 16 TL"]
    for idx, ln in enumerate(lines):
        if idx == 0:
            stream_cmds.append(f"({ln[:90]}) Tj")
        else:
            stream_cmds.append(f"T* ({ln[:90]}) Tj")
    stream_cmds.append("ET")
    stream = DecodedStreamObject()
    stream.set_data("\n".join(stream_cmds).encode("latin-1"))
    page[NameObject("/Contents")] = writer._add_object(stream)

    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


@pytest.fixture(scope="module")
def v70_env() -> Tuple[TestClient, Dict[str, str]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v70_")
    core_database.DB_FILE = Path(tmp_dir.name) / "test_stem_eduai_v70.db"
    core_config.settings.GROQ_API_KEY = ""  # Kiểm thử ngoại tuyến TF-IDF Local & ML .joblib
    core_database.init_sqlite_db()
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [
            ("student", "hs_nhu"),
            ("other_student", "hs_khang"),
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


# =============================================================================
# NHÓM 1: LÕI MACHINE LEARNING TỰ HUẤN LUYỆN (.JOBLIB)
# =============================================================================


def test_v7_0_01_ml_artifacts_exist_and_health_deep_v7(v70_env):
    client, _ = v70_env
    assert MODEL_BUNDLE_PATH.exists() and MODEL_BUNDLE_PATH.stat().st_size > 1024
    assert METRICS_JSON_PATH.exists()
    assert DATASET_CSV_PATH.exists()
    assert any(v == "v7.0.0_ml_docs_speaking" for v, _, _ in MIGRATIONS)

    conn = core_database.get_db_connection()
    try:
        assert run_migrations(conn) == []
        assert conn.execute("PRAGMA foreign_key_check;").fetchall() == []
    finally:
        conn.close()

    h = client.get("/api/health/deep").json()
    assert h["status"] == "ok"
    assert h["version"] == "7.0.0"
    assert h["foreign_key_issues"] == 0
    assert h["ml_model_loaded"] is True
    assert h["ml_accuracy"] >= 0.85
    assert "v7.0.0_ml_docs_speaking" in h["migration_versions"]


def test_v7_0_02_ml_metrics_quality_and_confusion_matrix(v70_env):
    client, tokens = v70_env
    res = client.get("/api/ml/metrics", headers=_hdr(tokens["teacher"]))
    assert res.status_code == 200
    body = res.json()
    assert body["dataset_size"] >= 1200
    assert body["accuracy"] >= 0.85
    assert body["macro_f1"] >= 0.80
    assert body["score_r2"] >= 0.80
    assert body["score_mae"] <= 0.8
    cm = body["confusion_matrix"]
    assert cm["labels"] == ["LOW_RISK", "MEDIUM_RISK", "HIGH_RISK"]
    assert len(cm["matrix"]) == 3 and all(len(row) == 3 for row in cm["matrix"])
    assert sum(sum(row) for row in cm["matrix"]) == body["test_size"]
    assert len(body["feature_importances"]) == 8
    assert len(body["training_runs"]) >= 1


def test_v7_0_03_ml_predict_me_valid_probabilities_and_factors(v70_env):
    client, tokens = v70_env
    res = client.get("/api/ml/predict/me", headers=_hdr(tokens["student"]))
    assert res.status_code == 200
    body = res.json()
    assert body["risk_level"] in ("LOW_RISK", "MEDIUM_RISK", "HIGH_RISK")
    probs = body["risk_probabilities"]
    assert pytest.approx(sum(probs.values()), abs=0.2) == 100.0
    assert 0.0 <= body["predicted_final_score"] <= 10.0
    assert body["predicted_tt22_rank"] in ("TOT", "KHA", "DAT", "CHUA_DAT")
    assert len(body["features"]) == 8
    assert len(body["top_factors"]) == 3


def test_v7_0_04_ml_predict_students_rbac(v70_env):
    client, tokens = v70_env
    assert client.get("/api/ml/predict/students", headers=_hdr(tokens["student"])).status_code == 403
    res = client.get("/api/ml/predict/students", headers=_hdr(tokens["teacher"]))
    assert res.status_code == 200
    students = res.json()
    assert len(students) >= 3
    assert all("predicted_final_score" in s and "risk_level" in s for s in students)


def test_v7_0_05_ml_simulate_what_if_responds_monotonically(v70_env):
    client, tokens = v70_env
    assert client.post("/api/ml/simulate", json={"avg_quiz_score": 5.0}, headers=_hdr(tokens["student"])).status_code == 403

    weak = client.post(
        "/api/ml/simulate",
        json={
            "avg_quiz_score": 3.5,
            "quiz_attempts": 1,
            "lesson_completion_rate": 0.15,
            "sim_sessions": 0,
            "mistake_unresolved": 12,
            "sm2_retention_rate": 0.25,
            "study_streak_days": 0,
            "bloom_apply_accuracy": 0.2,
        },
        headers=_hdr(tokens["teacher"]),
    ).json()

    strong = client.post(
        "/api/ml/simulate",
        json={
            "avg_quiz_score": 9.2,
            "quiz_attempts": 14,
            "lesson_completion_rate": 0.95,
            "sim_sessions": 15,
            "mistake_unresolved": 0,
            "sm2_retention_rate": 0.92,
            "study_streak_days": 20,
            "bloom_apply_accuracy": 0.9,
        },
        headers=_hdr(tokens["teacher"]),
    ).json()

    assert strong["predicted_final_score"] > weak["predicted_final_score"] + 3.0
    assert weak["risk_level"] == "HIGH_RISK"
    assert strong["risk_level"] == "LOW_RISK"


def test_v7_0_06_ml_retrain_admin_only_and_logs_history(v70_env):
    client, tokens = v70_env
    assert client.post("/api/ml/retrain", json={"seed": 42}, headers=_hdr(tokens["student"])).status_code == 403
    assert client.post("/api/ml/retrain", json={"seed": 42}, headers=_hdr(tokens["teacher"])).status_code == 403

    res = client.post(
        "/api/ml/retrain",
        json={"seed": 42, "include_db_records": True},
        headers=_hdr(tokens["admin"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["retrained"] is True
    assert body["run_id"] >= 1
    assert body["accuracy"] >= 0.85
    assert body["score_r2"] >= 0.80

    audit = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'ML_RETRAIN'")["c"]
    assert audit >= 1


def test_v7_0_07_ml_endpoints_require_jwt_401(v70_env):
    client, _ = v70_env
    assert client.get("/api/ml/metrics").status_code == 401
    assert client.get("/api/ml/predict/me").status_code == 401
    assert client.post("/api/ml/retrain", json={"seed": 42}).status_code == 401


# =============================================================================
# NHÓM 2: TRỢ LÝ HỌC QUA TÀI LIỆU PDF / DOCX / TXT / MD
# =============================================================================


SAMPLE_STUDY_TEXT = (
    "Định luật II Newton phát biểu rằng gia tốc của một vật luôn cùng hướng với lực tác dụng lên vật. "
    "Độ lớn của gia tốc tỷ lệ thuận với độ lớn của lực và tỷ lệ nghịch với khối lượng của vật (F = m * a). "
    "Trong chuyển động ném xiên, quỹ đạo của vật là một nhánh parabol trong trường trọng lực đều. "
    "Tầm xa cực đại đạt được khi góc ném bằng 45 độ nếu bỏ qua lực cản không khí. "
    "Động năng của vật được tính bằng công thức một phần hai tích khối lượng với bình phương vận tốc. "
    "Cơ năng trong trường trọng lực được bảo toàn khi không có lực ma sát hay lực cản."
)


def test_v7_0_08_upload_txt_document_and_extract_tfidf(v70_env):
    client, tokens = v70_env
    res = client.post(
        "/api/documents/upload",
        files={"file": ("de_cuong_vat_ly.txt", SAMPLE_STUDY_TEXT.encode("utf-8"), "text/plain")},
        data={"subject_tag": "Vật lý 10"},
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 201
    doc = res.json()
    assert doc["file_type"] == "TXT"
    assert doc["ai_source"] == "TFIDF_LOCAL"
    assert doc["word_count"] >= 40
    assert len(doc["summary_bullets"]) >= 3
    assert len(doc["flashcards"]) >= 4
    assert len(doc["quiz_questions"]) == 5


def test_v7_0_09_upload_markdown_document(v70_env):
    client, tokens = v70_env
    md_content = "# Ôn tập Hóa học\n" + SAMPLE_STUDY_TEXT
    res = client.post(
        "/api/documents/upload",
        files={"file": ("ghi_chu.md", md_content.encode("utf-8"), "text/markdown")},
        data={"subject_tag": "Hóa học"},
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 201
    assert res.json()["file_type"] == "MD"


def test_v7_0_10_upload_real_docx_document(v70_env):
    client, tokens = v70_env
    docx_bytes = _make_real_docx_bytes(SAMPLE_STUDY_TEXT)
    assert docx_bytes.startswith(b"PK\x03\x04")
    res = client.post(
        "/api/documents/upload",
        files={
            "file": (
                "de_cuong_on_tap.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
        data={"subject_tag": "Vật lý 10"},
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 201
    body = res.json()
    assert body["file_type"] == "DOCX"
    assert len(body["summary_bullets"]) >= 3
    assert len(body["quiz_questions"]) == 5


def test_v7_0_11_upload_real_pdf_document(v70_env):
    client, tokens = v70_env
    pdf_text = (
        "Newton Second Law states that acceleration is proportional to net force divided by mass.\n"
        "Projectile motion follows a parabolic trajectory under uniform gravity.\n"
        "Maximum horizontal range occurs at a launch angle of 45 degrees without air drag.\n"
        "Kinetic energy equals one half of mass multiplied by velocity squared.\n"
        "Mechanical energy stays conserved when friction and air resistance are negligible."
    )
    pdf_bytes = _make_real_pdf_bytes(pdf_text)
    assert pdf_bytes.startswith(b"%PDF-")
    res = client.post(
        "/api/documents/upload",
        files={"file": ("physics_notes.pdf", pdf_bytes, "application/pdf")},
        data={"subject_tag": "Physics"},
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 201
    body = res.json()
    assert body["file_type"] == "PDF"
    assert len(body["flashcards"]) >= 3
    assert len(body["quiz_questions"]) == 5


def test_v7_0_12_reject_spoofed_magic_bytes_pdf_and_docx_400(v70_env):
    client, tokens = v70_env
    # File giả đuôi .pdf nhưng nội dung không bắt đầu bằng %PDF-
    fake_pdf = client.post(
        "/api/documents/upload",
        files={"file": ("fake.pdf", b"This is not a real PDF file at all!", "application/pdf")},
        headers=_hdr(tokens["student"]),
    )
    assert fake_pdf.status_code == 400

    # File giả đuôi .docx nhưng nội dung không phải ZIP PK\x03\x04
    fake_docx = client.post(
        "/api/documents/upload",
        files={"file": ("fake.docx", b"NOT_A_ZIP_DOCX_CONTENT", "application/octet-stream")},
        headers=_hdr(tokens["student"]),
    )
    assert fake_docx.status_code == 400

    # Đuôi .exe bị chặn 400
    bad_ext = client.post(
        "/api/documents/upload",
        files={"file": ("malware.exe", b"MZ\x90\x00dummy", "application/octet-stream")},
        headers=_hdr(tokens["student"]),
    )
    assert bad_ext.status_code == 400


def test_v7_0_13_reject_file_over_5mb_413(v70_env):
    client, tokens = v70_env
    oversized = b"A" * (5 * 1024 * 1024 + 1024)
    res = client.post(
        "/api/documents/upload",
        files={"file": ("huge.txt", oversized, "text/plain")},
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 413


def test_v7_0_14_analyze_pasted_text_sanitizes_xss(v70_env):
    client, tokens = v70_env
    res = client.post(
        "/api/documents/analyze-text",
        json={
            "title": "<script>alert(1)</script>Đề cương Sinh học",
            "content": "<img src=x onerror=alert(2)> " + SAMPLE_STUDY_TEXT,
            "subject_tag": "Sinh học",
        },
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 201
    doc = res.json()
    assert "<script" not in doc["filename"].lower()
    assert "onerror" not in doc["raw_excerpt"].lower()


def test_v7_0_15_document_idor_blocked_403_and_logs_block403(v70_env):
    client, tokens = v70_env
    docs = client.get("/api/documents", headers=_hdr(tokens["student"])).json()
    assert len(docs) >= 1
    target_doc_id = docs[0]["doc_id"]

    before_403 = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    assert client.get(f"/api/documents/{target_doc_id}", headers=_hdr(tokens["other_student"])).status_code == 403
    assert client.delete(f"/api/documents/{target_doc_id}", headers=_hdr(tokens["other_student"])).status_code == 403
    assert client.post(f"/api/documents/{target_doc_id}/import-sm2", headers=_hdr(tokens["other_student"])).status_code == 403
    after_403 = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM audit_logs WHERE action_type = 'BLOCK_403'")["c"]
    assert after_403 == before_403 + 3


def test_v7_0_16_import_flashcards_to_sm2_idempotent_with_xp(v70_env):
    client, tokens = v70_env
    docs = client.get("/api/documents", headers=_hdr(tokens["student"])).json()
    doc_id = docs[0]["doc_id"]
    uid = client.get("/api/auth/me", headers=_hdr(tokens["student"])).json()["user_id"]
    before_cards = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM review_cards WHERE user_id = ?", (uid,))["c"]

    r1 = client.post(f"/api/documents/{doc_id}/import-sm2", headers=_hdr(tokens["student"]))
    assert r1.status_code == 200
    b1 = r1.json()
    assert b1["imported_count"] >= 4
    assert b1["already_imported"] is False
    assert b1["xp_earned"] == 15

    after_cards = BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM review_cards WHERE user_id = ?", (uid,))["c"]
    assert after_cards == before_cards + b1["imported_count"]

    # Gọi lại lần 2 -> chống nạp trùng & XP = 0
    r2 = client.post(f"/api/documents/{doc_id}/import-sm2", headers=_hdr(tokens["student"]))
    assert r2.status_code == 200
    assert r2.json()["already_imported"] is True
    assert r2.json()["imported_count"] == 0
    assert r2.json()["xp_earned"] == 0


def test_v7_0_17_owner_can_get_and_delete_document(v70_env):
    client, tokens = v70_env
    created = client.post(
        "/api/documents/analyze-text",
        json={"title": "Tài liệu xóa thử", "content": SAMPLE_STUDY_TEXT, "subject_tag": "Toán"},
        headers=_hdr(tokens["student"]),
    ).json()
    did = created["doc_id"]
    assert client.get(f"/api/documents/{did}", headers=_hdr(tokens["student"])).status_code == 200
    assert client.delete(f"/api/documents/{did}", headers=_hdr(tokens["student"])).status_code == 200
    assert client.get(f"/api/documents/{did}", headers=_hdr(tokens["student"])).status_code == 404


def test_v7_0_18_documents_require_jwt_401(v70_env):
    client, _ = v70_env
    assert client.get("/api/documents").status_code == 401
    assert client.post("/api/documents/analyze-text", json={"title": "A", "content": SAMPLE_STUDY_TEXT}).status_code == 401


# =============================================================================
# NHÓM 3: LUYỆN NÓI TIẾNG ANH CHẤM PHÁT ÂM TỪNG TỪ (SPEAKING COACH)
# =============================================================================


def test_v7_0_19_speaking_exact_match_and_contraction_equivalence(v70_env):
    """Kiểm tra biến thể viết tắt `don't` <-> `do not` và `I'm` <-> `I am` đạt 100% +15 XP."""
    client, tokens = v70_env
    r1 = client.post(
        "/api/english/speaking/evaluate",
        json={
            "target_sentence": "I'm a student and I don't skip practice.",
            "spoken_text": "I am a student and I do not skip practice",
            "accent": "en-US",
        },
        headers=_hdr(tokens["student"]),
    )
    assert r1.status_code == 200
    body = r1.json()
    assert body["accuracy_pct"] == 100.0
    assert body["completeness_pct"] == 100.0
    assert all(w["status"] == "CORRECT" for w in body["word_analysis"])
    assert body["xp_earned"] == 15

    # Lặp lại cùng câu -> không cộng trùng XP
    r2 = client.post(
        "/api/english/speaking/evaluate",
        json={
            "target_sentence": "I'm a student and I don't skip practice.",
            "spoken_text": "I'm a student and I don't skip practice",
            "accent": "en-US",
        },
        headers=_hdr(tokens["student"]),
    )
    assert r2.status_code == 200
    assert r2.json()["xp_earned"] == 0


def test_v7_0_20_speaking_detects_correct_close_and_missed_words(v70_env):
    client, tokens = v70_env
    res = client.post(
        "/api/english/speaking/evaluate",
        json={
            "target_sentence": "Students usually collect plastic bottles yesterday",
            "spoken_text": "Students usualy collect bottle",
            "accent": "en-GB",
        },
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 200
    body = res.json()
    statuses = {w["normalized"]: w["status"] for w in body["word_analysis"]}
    assert statuses["students"] == "CORRECT"
    assert statuses["usually"] == "CLOSE"
    assert statuses["collect"] == "CORRECT"
    assert statuses["plastic"] == "MISSED"
    assert statuses["bottles"] == "CLOSE"
    assert statuses["yesterday"] == "MISSED"
    assert 35.0 <= body["accuracy_pct"] <= 80.0
    assert "plastic" in [w.lower() for w in body["missed_words"]]


def test_v7_0_21_speaking_empty_spoken_returns_zero_and_no_xp(v70_env):
    client, tokens = v70_env
    res = client.post(
        "/api/english/speaking/evaluate",
        json={"target_sentence": "Hello my friend", "spoken_text": ""},
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 200
    body = res.json()
    assert body["accuracy_pct"] == 0.0
    assert body["xp_earned"] == 0
    assert all(w["status"] == "MISSED" for w in body["word_analysis"])


def test_v7_0_22_speaking_history_isolated_per_user(v70_env):
    client, tokens = v70_env
    h_nhu = client.get("/api/english/speaking/history", headers=_hdr(tokens["student"])).json()
    h_khang = client.get("/api/english/speaking/history", headers=_hdr(tokens["other_student"])).json()
    assert len(h_nhu) >= 3
    assert len(h_khang) == 0


def test_v7_0_23_speaking_xss_sanitized_and_requires_jwt(v70_env):
    client, tokens = v70_env
    assert client.post("/api/english/speaking/evaluate", json={"target_sentence": "Hello", "spoken_text": "Hello"}).status_code == 401
    assert client.get("/api/english/speaking/history").status_code == 401

    res = client.post(
        "/api/english/speaking/evaluate",
        json={
            "target_sentence": "Hello world",
            "spoken_text": "<script>alert(1)</script>Hello world",
        },
        headers=_hdr(tokens["other_student"]),
    )
    assert res.status_code == 200
    assert "<script" not in res.json()["spoken_text"].lower()


def test_v7_0_24_speaking_rejects_invalid_accent_422(v70_env):
    client, tokens = v70_env
    res = client.post(
        "/api/english/speaking/evaluate",
        json={"target_sentence": "Hello world", "spoken_text": "Hello", "accent": "jp-JP"},
        headers=_hdr(tokens["student"]),
    )
    assert res.status_code == 422


def test_v7_0_25_speaking_linked_to_english_lesson(v70_env):
    client, tokens = v70_env
    lesson = client.get("/api/english/lessons/en-comm-00-zero-ipa-svo", headers=_hdr(tokens["other_student"])).json()
    res = client.post(
        "/api/english/speaking/evaluate",
        json={
            "lesson_id": lesson["lesson_id"],
            "target_sentence": "We speak English every day.",
            "spoken_text": "We speak English every day",
        },
        headers=_hdr(tokens["other_student"]),
    )
    assert res.status_code == 200
    assert res.json()["lesson_id"] == lesson["lesson_id"]
    hist = client.get("/api/english/speaking/history", headers=_hdr(tokens["other_student"])).json()
    assert hist[0]["lesson_slug"] == "en-comm-00-zero-ipa-svo"


def test_v7_0_26_admin_backup_preserves_11_core_and_includes_3_v7_tables(v70_env):
    client, tokens = v70_env
    res = client.get("/api/admin/backup", headers=_hdr(tokens["admin"]))
    assert res.status_code == 200
    body = res.json()
    assert len(body["data"]) == 11
    for tbl in ("ml_training_runs", "study_documents", "english_speaking_attempts"):
        assert tbl in body["extended_data"]
    assert len(body["extended_data"]["ml_training_runs"]) >= 1
    assert len(body["extended_data"]["study_documents"]) >= 1
    assert len(body["extended_data"]["english_speaking_attempts"]) >= 1
