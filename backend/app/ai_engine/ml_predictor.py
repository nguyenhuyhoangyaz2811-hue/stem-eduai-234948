"""
Bộ suy luận Machine Learning thời gian thực từ file trọng số `.joblib` (STEM-EduAI V7.0).
Trích xuất 8 đặc trưng thực từ SQLite của học sinh, suy luận dưới 5ms/request và giải thích 3 yếu tố chính.
"""

from __future__ import annotations

import json
import threading
from typing import Any, Optional

import joblib
import numpy as np

from app.ai_engine.ml_trainer import (
    FEATURE_LABELS_VI,
    FEATURE_NAMES,
    FEATURE_SPECS,
    METRICS_JSON_PATH,
    MODEL_BUNDLE_PATH,
    RISK_LABELS,
    RISK_LABELS_VI,
    train_and_save_models,
)
from app.repositories.base_repo import BaseRepository
from app.services.learning_service import LearningService
from app.services.tt22_grading_service import classify_tt22_rank

_LOCK = threading.Lock()
_CACHED_BUNDLE: Optional[dict[str, Any]] = None


def ensure_model_loaded(force_reload: bool = False) -> dict[str, Any]:
    """Nạp gói mô hình `.joblib` vào bộ nhớ; nếu chưa có file thì tự huấn luyện 1 lần (<2s)."""
    global _CACHED_BUNDLE
    with _LOCK:
        if _CACHED_BUNDLE is not None and not force_reload:
            return _CACHED_BUNDLE
        if not MODEL_BUNDLE_PATH.exists():
            train_and_save_models()
        _CACHED_BUNDLE = joblib.load(MODEL_BUNDLE_PATH)
        return _CACHED_BUNDLE


def get_loaded_metrics() -> dict[str, Any]:
    bundle = ensure_model_loaded()
    if METRICS_JSON_PATH.exists():
        try:
            return json.loads(METRICS_JSON_PATH.read_text(encoding="utf-8"))
        except Exception:
            pass
    return bundle["metrics"]


def is_ml_model_ready() -> tuple[bool, float]:
    try:
        bundle = ensure_model_loaded()
        acc = float(bundle.get("metrics", {}).get("accuracy", 0.0))
        return True, acc
    except Exception:
        return False, 0.0


def clamp_features(raw: dict[str, Any]) -> dict[str, float]:
    """Chuẩn hóa và cắt biên 8 đặc trưng đầu vào theo đúng miền định nghĩa."""
    cleaned: dict[str, float] = {}
    for fname, _, lo, hi in FEATURE_SPECS:
        val = float(raw.get(fname, 0.0) or 0.0)
        val = max(lo, min(hi, val))
        cleaned[fname] = round(val, 3)
    return cleaned


def extract_student_features(user_id: int) -> dict[str, float]:
    """Trích xuất trực tiếp đủ 8 đặc trưng thực từ các bảng SQLite cho 1 học sinh."""
    quiz_row = BaseRepository.fetch_one(
        """
        SELECT COALESCE(AVG(score), 0) AS avg_score, COUNT(*) AS attempts
        FROM quiz_submissions
        WHERE user_id = ?
        """,
        (user_id,),
    ) or {}

    total_lessons = int(
        (BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM lessons WHERE status = 'PUBLISHED'") or {}).get("c") or 1
    )
    done_lessons = int(
        (
            BaseRepository.fetch_one(
                "SELECT COUNT(*) AS c FROM lesson_progress WHERE user_id = ? AND is_completed = 1",
                (user_id,),
            )
            or {}
        ).get("c")
        or 0
    )

    sim_sessions = int(
        (BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM sim_interactions WHERE user_id = ?", (user_id,)) or {}).get(
            "c"
        )
        or 0
    )

    # Đếm câu sai chưa đánh dấu đã khắc phục
    unresolved_mistakes = int(
        (
            BaseRepository.fetch_one(
                """
                SELECT COUNT(*) AS c FROM error_reflections er
                WHERE er.user_id = ?
                  AND NOT EXISTS (
                    SELECT 1 FROM mistake_resolutions mr
                    WHERE mr.user_id = er.user_id AND mr.question_id = er.question_id AND mr.is_mastered = 1
                  )
                """,
                (user_id,),
            )
            or {}
        ).get("c")
        or 0
    )

    # Tỷ lệ nhớ chắc thẻ SM-2 (từ ease_factor & repetitions)
    sm2_row = BaseRepository.fetch_one(
        """
        SELECT COUNT(*) AS total,
               SUM(CASE WHEN repetitions >= 1 THEN 1 ELSE 0 END) AS mastered,
               COALESCE(AVG(ease_factor), 2.5) AS avg_ef
        FROM review_cards
        WHERE user_id = ?
        """,
        (user_id,),
    ) or {}
    sm2_total = int(sm2_row.get("total") or 0)
    if sm2_total > 0:
        sm2_retention = float(sm2_row.get("mastered") or 0) / sm2_total
    else:
        sm2_retention = 0.55 if float(quiz_row.get("avg_score") or 0) >= 6.5 else 0.35

    streak_days = LearningService._compute_streak_days(user_id)

    # Độ chính xác ở bậc Vận dụng / Vận dụng cao (ước lượng từ submissions + error_reflections)
    attempts = int(quiz_row.get("attempts") or 0)
    avg_score = float(quiz_row.get("avg_score") or 0.0)
    if attempts > 0:
        bloom_apply_acc = max(0.0, min(1.0, (avg_score / 10.0) - min(0.25, unresolved_mistakes * 0.03)))
    else:
        # Học sinh chưa có bài thi: khởi tạo trung tính thay vì ép 0 cực đoan
        avg_score = 6.0
        bloom_apply_acc = 0.55

    return clamp_features(
        {
            "avg_quiz_score": avg_score,
            "quiz_attempts": attempts,
            "lesson_completion_rate": done_lessons / max(1, total_lessons),
            "sim_sessions": sim_sessions,
            "mistake_unresolved": unresolved_mistakes,
            "sm2_retention_rate": sm2_retention,
            "study_streak_days": streak_days,
            "bloom_apply_accuracy": bloom_apply_acc,
        }
    )


def _explain_top_factors(features: dict[str, float], bundle: dict[str, Any]) -> list[dict[str, str]]:
    """Tạo 3 yếu tố ảnh hưởng mạnh nhất tới dự báo của học sinh kèm khuyến nghị cụ thể."""
    imp_map = {
        item["feature"]: item["importance_pct"]
        for item in bundle.get("metrics", {}).get("feature_importances", [])
    }

    candidates = [
        {
            "feature": "avg_quiz_score",
            "score_gap": abs(features["avg_quiz_score"] - 7.0) * (imp_map.get("avg_quiz_score", 25) / 10.0),
            "direction": "POSITIVE" if features["avg_quiz_score"] >= 7.0 else "NEGATIVE",
            "label": FEATURE_LABELS_VI["avg_quiz_score"],
            "value_display": f"{features['avg_quiz_score']:.1f}/10",
            "advice": (
                "Điểm kiểm tra ổn định — tiếp tục luyện đề 3 Phần 2025 để bứt phá lên Tốt (≥ 8.0)."
                if features["avg_quiz_score"] >= 7.0
                else "Điểm bài kiểm tra dưới ngưỡng an toàn — nên làm lại các câu sai trong Sổ tay trước khi thi tiếp."
            ),
        },
        {
            "feature": "bloom_apply_accuracy",
            "score_gap": abs(features["bloom_apply_accuracy"] - 0.65) * 10 * (imp_map.get("bloom_apply_accuracy", 20) / 10.0),
            "direction": "POSITIVE" if features["bloom_apply_accuracy"] >= 0.65 else "NEGATIVE",
            "label": FEATURE_LABELS_VI["bloom_apply_accuracy"],
            "value_display": f"{round(features['bloom_apply_accuracy'] * 100)}%",
            "advice": (
                "Tỷ lệ làm đúng câu Vận dụng tốt — sẵn sàng thử sức câu Đúng/Sai 4 ý mức Vận dụng cao."
                if features["bloom_apply_accuracy"] >= 0.65
                else "Còn hụt ở câu hỏi Vận dụng — hãy dùng Gia sư Socratic 3 tầng để hiểu từng bước suy luận."
            ),
        },
        {
            "feature": "mistake_unresolved",
            "score_gap": features["mistake_unresolved"] * 1.4,
            "direction": "POSITIVE" if features["mistake_unresolved"] <= 2 else "NEGATIVE",
            "label": FEATURE_LABELS_VI["mistake_unresolved"],
            "value_display": f"{int(features['mistake_unresolved'])} câu",
            "advice": (
                "Sổ tay câu sai sạch sẽ, không có lỗ hổng tồn đọng."
                if features["mistake_unresolved"] <= 2
                else f"Đang tồn {int(features['mistake_unresolved'])} câu sai chưa khắc phục — ưu tiên xử lý ngay để giảm rủi ro."
            ),
        },
        {
            "feature": "sm2_retention_rate",
            "score_gap": abs(features["sm2_retention_rate"] - 0.7) * 8.0,
            "direction": "POSITIVE" if features["sm2_retention_rate"] >= 0.7 else "NEGATIVE",
            "label": FEATURE_LABELS_VI["sm2_retention_rate"],
            "value_display": f"{round(features['sm2_retention_rate'] * 100)}%",
            "advice": (
                "Trí nhớ dài hạn trên thẻ SM-2 vững chắc."
                if features["sm2_retention_rate"] >= 0.7
                else "Nên dành 5 phút/ngày ôn thẻ công thức SM-2 hoặc đẩy thêm thẻ từ Tài liệu AI."
            ),
        },
        {
            "feature": "sim_sessions",
            "score_gap": abs(features["sim_sessions"] - 6.0) * 0.7,
            "direction": "POSITIVE" if features["sim_sessions"] >= 5 else "NEGATIVE",
            "label": FEATURE_LABELS_VI["sim_sessions"],
            "value_display": f"{int(features['sim_sessions'])} phiên",
            "advice": (
                "Thực nghiệm thường xuyên trên phòng Lab ảo giúp ghi nhớ bản chất hiện tượng rất tốt."
                if features["sim_sessions"] >= 5
                else "Tăng số phiên thực hành trên 20 Phòng Thí nghiệm Canvas giúp cải thiện rõ độ hiểu bài."
            ),
        },
    ]

    # Ưu tiên hiển thị yếu tố rủi ro (NEGATIVE) hoặc yếu tố có mức ảnh hưởng cao nhất
    candidates.sort(key=lambda c: (0 if c["direction"] == "NEGATIVE" else 1, -c["score_gap"]))
    return [
        {
            "feature": c["feature"],
            "label": c["label"],
            "value_display": c["value_display"],
            "direction": c["direction"],
            "advice": c["advice"],
        }
        for c in candidates[:3]
    ]


def predict_from_features(raw_features: dict[str, Any]) -> dict[str, Any]:
    """Chạy suy luận đồng thời qua RandomForestClassifier và GradientBoostingRegressor (.joblib)."""
    bundle = ensure_model_loaded()
    features = clamp_features(raw_features)
    vec = np.array([[features[name] for name in FEATURE_NAMES]], dtype=float)

    clf = bundle["classifier"]
    reg = bundle["regressor"]

    # Xác suất từng lớp rủi ro (đảm bảo tổng chính xác = 100.0%)
    probs_raw = clf.predict_proba(vec)[0]
    classes = list(clf.classes_)
    prob_map_raw = {lbl: 0.0 for lbl in RISK_LABELS}
    for cls_name, p in zip(classes, probs_raw):
        if cls_name in prob_map_raw:
            prob_map_raw[cls_name] = float(p) * 100.0

    # Làm tròn 1 chữ số thập phân và hiệu chỉnh phần tử lớn nhất để tổng bằng đúng 100.0
    rounded = {k: round(v, 1) for k, v in prob_map_raw.items()}
    diff = round(100.0 - sum(rounded.values()), 1)
    top_key = max(rounded, key=lambda k: rounded[k])
    rounded[top_key] = round(max(0.0, rounded[top_key] + diff), 1)

    pred_risk = str(clf.predict(vec)[0])
    pred_score = round(float(np.clip(reg.predict(vec)[0], 0.0, 10.0)), 1)
    tt22_rank_obj = classify_tt22_rank(pred_score)

    return {
        "model_version": bundle["metrics"]["model_version"],
        "risk_level": pred_risk,
        "risk_label_vi": RISK_LABELS_VI.get(pred_risk, pred_risk),
        "risk_probabilities": rounded,
        "predicted_final_score": pred_score,
        "predicted_tt22_rank": tt22_rank_obj["rank_code"],
        "predicted_tt22_label": tt22_rank_obj["rank_label"],
        "features": features,
        "top_factors": _explain_top_factors(features, bundle),
    }
