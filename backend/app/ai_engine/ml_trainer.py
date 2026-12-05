"""
Pipeline huấn luyện thật 2 mô hình Machine Learning Scikit-learn cho STEM-EduAI V7.0:
1. RandomForestClassifier: Phân loại nguy cơ hổng kiến thức 3 mức (LOW_RISK | MEDIUM_RISK | HIGH_RISK).
2. GradientBoostingRegressor: Dự báo điểm trung bình cuối kỳ Thông tư 22 (0.0 .. 10.0).

Xuất 3 artifact thực trên ổ đĩa:
- artifacts/stem_ml_bundle.joblib (trọng số 2 mô hình + metadata)
- artifacts/stem_ml_metrics.json (chỉ số đánh giá thực trên tập Test 20% + 5-fold CV)
- artifacts/stem_learning_dataset.csv (bản chụp bộ dữ liệu 1.200 mẫu chuẩn hóa, không PII)
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_score,
    r2_score,
    recall_score,
    root_mean_squared_error,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_BUNDLE_PATH = ARTIFACTS_DIR / "stem_ml_bundle.joblib"
METRICS_JSON_PATH = ARTIFACTS_DIR / "stem_ml_metrics.json"
DATASET_CSV_PATH = ARTIFACTS_DIR / "stem_learning_dataset.csv"

MODEL_VERSION = "v7.0.0-rf-gbr"

FEATURE_SPECS = [
    ("avg_quiz_score", "Điểm TB bài kiểm tra", 0.0, 10.0),
    ("quiz_attempts", "Số lượt làm đề", 0.0, 30.0),
    ("lesson_completion_rate", "Tỷ lệ hoàn thành bài 5E", 0.0, 1.0),
    ("sim_sessions", "Số phiên Phòng Lab Canvas", 0.0, 40.0),
    ("mistake_unresolved", "Câu sai chưa khắc phục", 0.0, 20.0),
    ("sm2_retention_rate", "Tỷ lệ nhớ thẻ SM-2", 0.0, 1.0),
    ("study_streak_days", "Chuỗi ngày học liên tiếp", 0.0, 60.0),
    ("bloom_apply_accuracy", "Độ chính xác bậc Vận dụng", 0.0, 1.0),
]

FEATURE_NAMES = [spec[0] for spec in FEATURE_SPECS]
FEATURE_LABELS_VI = {spec[0]: spec[1] for spec in FEATURE_SPECS}

RISK_LABELS = ["LOW_RISK", "MEDIUM_RISK", "HIGH_RISK"]
RISK_LABELS_VI = {
    "LOW_RISK": "Ổn định / Vững kiến thức",
    "MEDIUM_RISK": "Cần củng cố",
    "HIGH_RISK": "Nguy cơ hổng kiến thức cao",
}


def generate_pedagogical_dataset(n_samples: int = 1200, seed: int = 42) -> pd.DataFrame:
    """Sinh 1.200 hồ sơ học tập STEM có tương quan sư phạm thực tế + nhiễu Gaussian tái lập được."""
    rng = np.random.default_rng(seed)

    # Mức độ chuyên cần & năng lực nền tiềm ẩn (latent ability) tạo tương quan tự nhiên giữa 8 đặc trưng
    latent = rng.beta(2.1, 2.0, size=n_samples)

    avg_quiz_score = np.clip(1.8 + 7.8 * latent + rng.normal(0.0, 0.85, n_samples), 0.0, 10.0)
    quiz_attempts = np.clip(np.round(1 + 18 * latent + rng.normal(0.0, 3.2, n_samples)), 0, 30)
    lesson_completion_rate = np.clip(0.08 + 0.86 * latent + rng.normal(0.0, 0.12, n_samples), 0.0, 1.0)
    sim_sessions = np.clip(np.round(24 * latent + rng.normal(0.0, 4.5, n_samples)), 0, 40)
    mistake_unresolved = np.clip(np.round(13.5 * (1.0 - latent) + rng.normal(0.0, 2.2, n_samples)), 0, 20)
    sm2_retention_rate = np.clip(0.18 + 0.78 * latent + rng.normal(0.0, 0.11, n_samples), 0.0, 1.0)
    study_streak_days = np.clip(np.round(35 * (latent**1.2) + rng.normal(0.0, 6.0, n_samples)), 0, 60)
    bloom_apply_accuracy = np.clip(0.12 + 0.82 * latent + rng.normal(0.0, 0.10, n_samples), 0.0, 1.0)

    # Điểm cuối kỳ Thông tư 22 tổng hợp từ năng lực thi, vận dụng, tiến độ, ôn SM-2 và phạt lỗi sai chưa sửa
    raw_final_score = (
        0.46 * avg_quiz_score
        + 2.15 * bloom_apply_accuracy
        + 1.15 * lesson_completion_rate
        + 1.05 * sm2_retention_rate
        + 0.030 * sim_sessions
        + 0.015 * study_streak_days
        + 0.025 * quiz_attempts
        - 0.115 * mistake_unresolved
        + 0.60
        + rng.normal(0.0, 0.32, n_samples)
    )
    final_score = np.round(np.clip(raw_final_score, 0.5, 10.0), 1)

    # Nhãn rủi ro 3 mức kết hợp điểm dự kiến, lỗi sai tồn đọng và độ chính xác bậc Vận dụng
    risk_index = (
        0.55 * final_score
        + 2.4 * bloom_apply_accuracy
        + 1.2 * sm2_retention_rate
        - 0.14 * mistake_unresolved
        + rng.normal(0.0, 0.28, n_samples)
    )
    risk_level = np.where(
        risk_index < 4.6,
        "HIGH_RISK",
        np.where(risk_index < 6.7, "MEDIUM_RISK", "LOW_RISK"),
    )

    df = pd.DataFrame(
        {
            "avg_quiz_score": np.round(avg_quiz_score, 2),
            "quiz_attempts": quiz_attempts.astype(int),
            "lesson_completion_rate": np.round(lesson_completion_rate, 3),
            "sim_sessions": sim_sessions.astype(int),
            "mistake_unresolved": mistake_unresolved.astype(int),
            "sm2_retention_rate": np.round(sm2_retention_rate, 3),
            "study_streak_days": study_streak_days.astype(int),
            "bloom_apply_accuracy": np.round(bloom_apply_accuracy, 3),
            "final_score": final_score,
            "risk_level": risk_level,
        }
    )
    return df


def train_and_save_models(
    seed: int = 42,
    n_samples: int = 1200,
    extra_rows: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """Huấn luyện thật RandomForestClassifier + GradientBoostingRegressor và lưu .joblib + metrics JSON."""
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df = generate_pedagogical_dataset(n_samples=n_samples, seed=seed)

    if extra_rows:
        extra_df = pd.DataFrame(extra_rows)
        required_cols = FEATURE_NAMES + ["final_score", "risk_level"]
        if all(c in extra_df.columns for c in required_cols) and len(extra_df) > 0:
            df = pd.concat([df, extra_df[required_cols]], ignore_index=True)

    # Lưu bản chụp dataset phục vụ kiểm định minh bạch
    df.to_csv(DATASET_CSV_PATH, index=False)

    X = df[FEATURE_NAMES].to_numpy(dtype=float)
    y_cls = df["risk_level"].to_numpy()
    y_reg = df["final_score"].to_numpy(dtype=float)

    X_train, X_test, y_cls_train, y_cls_test, y_reg_train, y_reg_test = train_test_split(
        X,
        y_cls,
        y_reg,
        test_size=0.2,
        stratify=y_cls,
        random_state=seed,
    )

    # 1. Mô hình phân loại nguy cơ hổng kiến thức (RandomForestClassifier)
    clf = RandomForestClassifier(
        n_estimators=120,
        max_depth=10,
        min_samples_leaf=2,
        random_state=seed,
        n_jobs=1,
    )
    clf.fit(X_train, y_cls_train)
    y_cls_pred = clf.predict(X_test)

    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    cv_scores = cross_val_score(clf, X, y_cls, cv=cv, scoring="f1_macro", n_jobs=1)

    acc = float(accuracy_score(y_cls_test, y_cls_pred))
    macro_f1 = float(f1_score(y_cls_test, y_cls_pred, average="macro", zero_division=0))
    prec_macro = float(precision_score(y_cls_test, y_cls_pred, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_cls_test, y_cls_pred, average="macro", zero_division=0))
    cv_f1_mean = float(np.mean(cv_scores))
    cm = confusion_matrix(y_cls_test, y_cls_pred, labels=RISK_LABELS)

    # 2. Mô hình hồi quy dự báo điểm cuối kỳ TT22 (GradientBoostingRegressor)
    reg = GradientBoostingRegressor(
        n_estimators=120,
        max_depth=4,
        learning_rate=0.06,
        random_state=seed,
    )
    reg.fit(X_train, y_reg_train)
    y_reg_pred = np.clip(reg.predict(X_test), 0.0, 10.0)

    mae = float(mean_absolute_error(y_reg_test, y_reg_pred))
    rmse = float(root_mean_squared_error(y_reg_test, y_reg_pred))
    r2 = float(r2_score(y_reg_test, y_reg_pred))

    # Trọng số đặc trưng (tổ hợp độ quan trọng của bộ phân loại & bộ hồi quy chuẩn hóa về 100%)
    raw_imp = 0.5 * clf.feature_importances_ + 0.5 * reg.feature_importances_
    imp_sum = float(np.sum(raw_imp)) or 1.0
    feature_importances = sorted(
        [
            {
                "feature": fname,
                "label_vi": FEATURE_LABELS_VI[fname],
                "importance": round(float(val / imp_sum), 4),
                "importance_pct": round(float((val / imp_sum) * 100.0), 1),
            }
            for fname, val in zip(FEATURE_NAMES, raw_imp)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )

    trained_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    metrics = {
        "model_version": MODEL_VERSION,
        "algorithm_summary": "RandomForestClassifier (120 cây) + GradientBoostingRegressor (120 vòng)",
        "trained_at": trained_at,
        "seed": seed,
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "feature_names": FEATURE_NAMES,
        "accuracy": round(acc, 4),
        "macro_f1": round(macro_f1, 4),
        "precision_macro": round(prec_macro, 4),
        "recall_macro": round(rec_macro, 4),
        "cv_f1_mean": round(cv_f1_mean, 4),
        "score_mae": round(mae, 4),
        "score_rmse": round(rmse, 4),
        "score_r2": round(r2, 4),
        "confusion_matrix": {
            "labels": RISK_LABELS,
            "label_names": [RISK_LABELS_VI[k] for k in RISK_LABELS],
            "matrix": [[int(cell) for cell in row] for row in cm.tolist()],
        },
        "feature_importances": feature_importances,
        "class_distribution": {
            lbl: int(np.sum(y_cls == lbl)) for lbl in RISK_LABELS
        },
        "artifact_files": {
            "bundle": MODEL_BUNDLE_PATH.name,
            "metrics": METRICS_JSON_PATH.name,
            "dataset": DATASET_CSV_PATH.name,
        },
    }

    bundle = {
        "classifier": clf,
        "regressor": reg,
        "feature_names": FEATURE_NAMES,
        "risk_labels": RISK_LABELS,
        "metrics": metrics,
    }
    joblib.dump(bundle, MODEL_BUNDLE_PATH, compress=3)
    METRICS_JSON_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    result = train_and_save_models()
    print(
        f"ML_TRAINED_OK version={result['model_version']} "
        f"acc={result['accuracy']} f1={result['macro_f1']} "
        f"mae={result['score_mae']} r2={result['score_r2']}"
    )
