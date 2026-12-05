"""
Pipeline AutoML Benchmark & Huấn luyện Đa thuật toán Thật Scikit-learn cho STEM-EduAI V8.0-A:
- Bộ dữ liệu sư phạm phân tầng 3.000 mẫu mô phỏng 5 nhóm hồ sơ học tập thực tế (2.400 Train / 600 Test).
- So sánh đối chứng 4 thuật toán Phân loại nguy cơ 3 mức (LOW_RISK | MEDIUM_RISK | HIGH_RISK)
  kèm 5-Fold Stratified Cross-Validation, ROC-AUC OvR, Per-Class Precision/Recall/F1 & Ma trận nhầm lẫn 3x3:
    1. LogisticRegression (Pipeline + StandardScaler)
    2. RandomForestClassifier (class_weight="balanced")
    3. ExtraTreesClassifier (class_weight="balanced")
    4. HistGradientBoostingClassifier
- So sánh đối chứng 3 thuật toán Hồi quy dự báo điểm cuối kỳ Thông tư 22 (0.0 .. 10.0):
    1. Ridge (Pipeline + StandardScaler)
    2. RandomForestRegressor
    3. GradientBoostingRegressor
- Tự động chọn mô hình quán quân (Macro-F1 cao nhất cho Phân loại, MAE thấp nhất cho Hồi quy),
  lưu vector trung vị nền (`feature_baselines`) phục vụ Explainable AI cục bộ kiểu SHAP vào `.joblib`.

Xuất 3 artifact thực trên ổ đĩa:
- artifacts/stem_ml_bundle.joblib
- artifacts/stem_ml_metrics.json
- artifacts/stem_learning_dataset.csv
"""

from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (
    ExtraTreesClassifier,
    GradientBoostingRegressor,
    HistGradientBoostingClassifier,
    RandomForestClassifier,
    RandomForestRegressor,
)
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    precision_recall_fscore_support,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    root_mean_squared_error,
)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
MODEL_BUNDLE_PATH = ARTIFACTS_DIR / "stem_ml_bundle.joblib"
METRICS_JSON_PATH = ARTIFACTS_DIR / "stem_ml_metrics.json"
DATASET_CSV_PATH = ARTIFACTS_DIR / "stem_learning_dataset.csv"

MODEL_VERSION = "v8.0.0-automl"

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


def generate_pedagogical_dataset(n_samples: int = 3000, seed: int = 42) -> pd.DataFrame:
    """
    Sinh 3.000 hồ sơ học tập STEM phân tầng sát thực tế theo 5 nhóm hành vi đa dạng:
    - Học đều (balanced)
    - Chăm thực hành Lab nhưng yếu lý thuyết (lab_heavy)
    - Học lệch môn / chuyên sâu 1 mảng nhưng còn câu sai tồn (specialist_imbalanced)
    - Hay bỏ ôn thẻ SM-2 / thiếu đều đặn (sm2_neglect)
    - Đang tiến bộ dần (steady_improver)
    Tái lập hoàn toàn với `seed=42`, không chứa PII.
    """
    rng = np.random.default_rng(seed)

    # Phân bổ 5 nhóm hồ sơ thực tế cộng lại đúng bằng n_samples
    n_balanced = int(round(n_samples * 0.42))
    n_lab_heavy = int(round(n_samples * 0.15))
    n_specialist = int(round(n_samples * 0.15))
    n_sm2_neglect = int(round(n_samples * 0.14))
    n_improver = max(1, n_samples - (n_balanced + n_lab_heavy + n_specialist + n_sm2_neglect))

    archetypes = np.concatenate(
        [
            np.full(n_balanced, 0),
            np.full(n_lab_heavy, 1),
            np.full(n_specialist, 2),
            np.full(n_sm2_neglect, 3),
            np.full(n_improver, 4),
        ]
    )
    rng.shuffle(archetypes)

    latent = rng.beta(2.45, 1.75, size=n_samples)

    avg_quiz_score = 1.8 + 7.8 * latent + rng.normal(0.0, 0.72, n_samples)
    quiz_attempts = 1.0 + 18.0 * latent + rng.normal(0.0, 2.8, n_samples)
    lesson_completion_rate = 0.08 + 0.86 * latent + rng.normal(0.0, 0.10, n_samples)
    sim_sessions = 24.0 * latent + rng.normal(0.0, 4.0, n_samples)
    mistake_unresolved = 13.5 * (1.0 - latent) + rng.normal(0.0, 2.0, n_samples)
    sm2_retention_rate = 0.18 + 0.78 * latent + rng.normal(0.0, 0.10, n_samples)
    study_streak_days = 35.0 * (latent**1.2) + rng.normal(0.0, 5.2, n_samples)
    bloom_apply_accuracy = 0.12 + 0.82 * latent + rng.normal(0.0, 0.09, n_samples)

    # Tinh chỉnh đặc trưng phân hóa cho 4 nhóm học tập đặc thù (tạo phân phối thực tế, không đa cộng tuyến tuyệt đối)
    m_lab = archetypes == 1
    sim_sessions[m_lab] += rng.uniform(5.0, 12.0, m_lab.sum())
    study_streak_days[m_lab] += rng.uniform(2.0, 8.0, m_lab.sum())
    avg_quiz_score[m_lab] -= rng.uniform(0.4, 1.3, m_lab.sum())
    bloom_apply_accuracy[m_lab] -= rng.uniform(0.04, 0.14, m_lab.sum())

    m_spec = archetypes == 2
    avg_quiz_score[m_spec] += rng.uniform(0.3, 1.1, m_spec.sum())
    quiz_attempts[m_spec] += rng.uniform(2.0, 6.0, m_spec.sum())
    mistake_unresolved[m_spec] += rng.uniform(2.0, 6.0, m_spec.sum())
    sm2_retention_rate[m_spec] -= rng.uniform(0.05, 0.15, m_spec.sum())

    m_sm2 = archetypes == 3
    sm2_retention_rate[m_sm2] -= rng.uniform(0.15, 0.30, m_sm2.sum())
    study_streak_days[m_sm2] *= rng.uniform(0.25, 0.60, m_sm2.sum())
    mistake_unresolved[m_sm2] += rng.uniform(1.0, 4.0, m_sm2.sum())

    m_imp = archetypes == 4
    lesson_completion_rate[m_imp] += rng.uniform(0.08, 0.20, m_imp.sum())
    study_streak_days[m_imp] += rng.uniform(4.0, 12.0, m_imp.sum())
    sm2_retention_rate[m_imp] += rng.uniform(0.06, 0.16, m_imp.sum())
    mistake_unresolved[m_imp] -= rng.uniform(1.0, 3.0, m_imp.sum())

    # Cắt biên theo đúng miền hợp lệ của 8 đặc trưng
    avg_quiz_score = np.clip(avg_quiz_score, 0.0, 10.0)
    quiz_attempts = np.clip(np.round(quiz_attempts), 0, 30)
    lesson_completion_rate = np.clip(lesson_completion_rate, 0.0, 1.0)
    sim_sessions = np.clip(np.round(sim_sessions), 0, 40)
    mistake_unresolved = np.clip(np.round(mistake_unresolved), 0, 20)
    sm2_retention_rate = np.clip(sm2_retention_rate, 0.0, 1.0)
    study_streak_days = np.clip(np.round(study_streak_days), 0, 60)
    bloom_apply_accuracy = np.clip(bloom_apply_accuracy, 0.0, 1.0)

    # Điểm cuối kỳ Thông tư 22 tổng hợp phi tuyến nhẹ + tương tác sư phạm thực tế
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
        + rng.normal(0.0, 0.21, n_samples)
    )
    final_score = np.round(np.clip(raw_final_score, 0.5, 10.0), 1)

    # Chỉ số rủi ro học tập 3 mức nhất quán với ngưỡng sư phạm STEM-EduAI
    risk_index = (
        0.55 * final_score
        + 2.4 * bloom_apply_accuracy
        + 1.2 * sm2_retention_rate
        - 0.14 * mistake_unresolved
        + rng.normal(0.0, 0.17, n_samples)
    )
    risk_level = np.where(
        risk_index < 4.6,
        "HIGH_RISK",
        np.where(risk_index < 6.7, "MEDIUM_RISK", "LOW_RISK"),
    )

    return pd.DataFrame(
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


def _align_probabilities(model: Any, X_data: np.ndarray, labels: list[str]) -> np.ndarray:
    """Căn chỉnh cột xác suất predict_proba theo đúng thứ tự RISK_LABELS để tính ROC-AUC OvR chuẩn xác."""
    raw_proba = model.predict_proba(X_data)
    model_classes = list(model.classes_)
    aligned = np.zeros((len(X_data), len(labels)), dtype=float)
    for target_idx, lbl in enumerate(labels):
        if lbl in model_classes:
            src_idx = model_classes.index(lbl)
            aligned[:, target_idx] = raw_proba[:, src_idx]
    return aligned


def _extract_feature_importances(
    model: Any,
    X_val: np.ndarray,
    y_val: np.ndarray,
    is_classifier: bool,
    seed: int,
) -> np.ndarray:
    """Trích xuất vector độ quan trọng đặc trưng chuẩn hóa về tổng = 1 cho mọi họ thuật toán Scikit-learn."""
    estimator = model.steps[-1][1] if isinstance(model, Pipeline) else model

    if hasattr(estimator, "feature_importances_"):
        raw = np.asarray(estimator.feature_importances_, dtype=float)
    elif hasattr(estimator, "coef_"):
        coef = np.asarray(estimator.coef_, dtype=float)
        raw = np.mean(np.abs(coef), axis=0) if coef.ndim > 1 else np.abs(coef)
    else:
        perm = permutation_importance(
            model,
            X_val,
            y_val,
            n_repeats=5,
            random_state=seed,
            scoring="f1_macro" if is_classifier else "neg_mean_absolute_error",
            n_jobs=1,
        )
        raw = np.maximum(0.0, np.asarray(perm.importances_mean, dtype=float))

    raw = np.maximum(0.0, raw)
    total = float(np.sum(raw))
    if total <= 0.0:
        return np.full(len(FEATURE_NAMES), 1.0 / len(FEATURE_NAMES), dtype=float)
    return raw / total


def train_and_save_models(
    seed: int = 42,
    n_samples: int = 3000,
    extra_rows: Optional[list[dict[str, Any]]] = None,
) -> dict[str, Any]:
    """
    Chạy AutoML Benchmark 4 thuật toán Phân loại + 3 thuật toán Hồi quy,
    tự động chọn mô hình tối ưu nhất đóng gói vào `.joblib` + xuất `metrics.json` & `dataset.csv`.
    """
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    df = generate_pedagogical_dataset(n_samples=n_samples, seed=seed)

    if extra_rows:
        extra_df = pd.DataFrame(extra_rows)
        required_cols = FEATURE_NAMES + ["final_score", "risk_level"]
        if all(c in extra_df.columns for c in required_cols) and len(extra_df) > 0:
            df = pd.concat([df, extra_df[required_cols]], ignore_index=True)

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

    # Vector trung vị chuẩn nền của 8 đặc trưng trên tập Train (phục vụ Explainable AI kiểu SHAP)
    feature_baselines = {
        fname: round(float(np.median(X_train[:, idx])), 3)
        for idx, fname in enumerate(FEATURE_NAMES)
    }

    # =========================================================================
    # 1. ĐỐI CHỨNG 4 THUẬT TOÁN PHÂN LOẠI NGUY CƠ (5-FOLD STRATIFIED CV + TEST)
    # =========================================================================
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=seed)
    classifier_candidates: list[tuple[str, Any]] = [
        (
            "LogisticRegression",
            Pipeline(
                [
                    ("scaler", StandardScaler()),
                    ("clf", LogisticRegression(max_iter=1000, C=2.0, random_state=seed)),
                ]
            ),
        ),
        (
            "RandomForestClassifier",
            RandomForestClassifier(
                n_estimators=160,
                max_depth=12,
                min_samples_leaf=2,
                class_weight="balanced",
                random_state=seed,
                n_jobs=4,
            ),
        ),
        (
            "ExtraTreesClassifier",
            ExtraTreesClassifier(
                n_estimators=160,
                max_depth=14,
                min_samples_leaf=2,
                class_weight="balanced",
                random_state=seed,
                n_jobs=4,
            ),
        ),
        (
            "HistGradientBoostingClassifier",
            HistGradientBoostingClassifier(
                max_iter=80,
                max_depth=5,
                max_bins=128,
                learning_rate=0.08,
                l2_regularization=0.5,
                random_state=seed,
            ),
        ),
    ]

    classifier_benchmarks: list[dict[str, Any]] = []
    fitted_classifiers: dict[str, tuple[Any, np.ndarray]] = {}

    with joblib.parallel_backend("threading", n_jobs=4):
        for name, candidate in classifier_candidates:
            t0 = time.perf_counter()
            candidate.fit(X_train, y_cls_train)
            train_ms = round((time.perf_counter() - t0) * 1000.0, 1)

            roc_labels = sorted(RISK_LABELS)
            y_pred = candidate.predict(X_test)
            proba_aligned = _align_probabilities(candidate, X_test, roc_labels)

            acc = float(accuracy_score(y_cls_test, y_pred))
            mf1 = float(f1_score(y_cls_test, y_pred, average="macro", zero_division=0))
            wf1 = float(f1_score(y_cls_test, y_pred, average="weighted", zero_division=0))
            roc_ovr = float(
                roc_auc_score(
                    y_cls_test,
                    proba_aligned,
                    multi_class="ovr",
                    average="macro",
                    labels=roc_labels,
                )
            )
            cv_jobs = 1 if name == "HistGradientBoostingClassifier" else 4
            cv_scores = cross_val_score(candidate, X_train, y_cls_train, cv=cv, scoring="f1_macro", n_jobs=cv_jobs)
            cv_mean = float(np.mean(cv_scores))

            classifier_benchmarks.append(
                {
                    "name": name,
                    "accuracy": round(acc, 4),
                    "macro_f1": round(mf1, 4),
                    "weighted_f1": round(wf1, 4),
                    "roc_auc_ovr": round(roc_ovr, 4),
                    "cv_f1_mean": round(cv_mean, 4),
                    "train_time_ms": train_ms,
                    "is_selected": False,
                }
            )
            fitted_classifiers[name] = (candidate, y_pred)

    # Tự động chọn mô hình phân loại có Macro-F1 cao nhất (phá hòa theo ROC-AUC và CV F1)
    best_cls_row = max(
        classifier_benchmarks,
        key=lambda row: (row["macro_f1"], row["roc_auc_ovr"], row["cv_f1_mean"]),
    )
    best_cls_row["is_selected"] = True
    best_cls_name = best_cls_row["name"]
    best_clf, y_cls_pred = fitted_classifiers[best_cls_name]

    prec_macro = float(precision_score(y_cls_test, y_cls_pred, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_cls_test, y_cls_pred, average="macro", zero_division=0))
    cm = confusion_matrix(y_cls_test, y_cls_pred, labels=RISK_LABELS)

    p_cls, r_cls, f_cls, s_cls = precision_recall_fscore_support(
        y_cls_test, y_cls_pred, labels=RISK_LABELS, zero_division=0
    )
    per_class_metrics = {
        lbl: {
            "label_vi": RISK_LABELS_VI[lbl],
            "precision": round(float(p_cls[i]), 4),
            "recall": round(float(r_cls[i]), 4),
            "f1": round(float(f_cls[i]), 4),
            "support": int(s_cls[i]),
        }
        for i, lbl in enumerate(RISK_LABELS)
    }

    # =========================================================================
    # 2. ĐỐI CHỨNG 3 THUẬT TOÁN HỒI QUY DỰ BÁO ĐIỂM CUỐI KỲ TT22 (0..10)
    # =========================================================================
    regressor_candidates: list[tuple[str, Any]] = [
        (
            "Ridge",
            Pipeline([("scaler", StandardScaler()), ("reg", Ridge(alpha=1.0))]),
        ),
        (
            "RandomForestRegressor",
            RandomForestRegressor(
                n_estimators=100,
                max_depth=12,
                min_samples_leaf=2,
                random_state=seed,
                n_jobs=4,
            ),
        ),
        (
            "GradientBoostingRegressor",
            GradientBoostingRegressor(
                n_estimators=150,
                learning_rate=0.06,
                max_depth=3,
                random_state=seed,
            ),
        ),
    ]

    regressor_benchmarks: list[dict[str, Any]] = []
    fitted_regressors: dict[str, Any] = {}

    with joblib.parallel_backend("threading", n_jobs=4):
        for name, candidate in regressor_candidates:
            t0 = time.perf_counter()
            candidate.fit(X_train, y_reg_train)
            train_ms = round((time.perf_counter() - t0) * 1000.0, 1)

            y_pred_reg = np.clip(candidate.predict(X_test), 0.0, 10.0)
            mae = float(mean_absolute_error(y_reg_test, y_pred_reg))
            rmse = float(root_mean_squared_error(y_reg_test, y_pred_reg))
            r2 = float(r2_score(y_reg_test, y_pred_reg))

            regressor_benchmarks.append(
                {
                    "name": name,
                    "mae": round(mae, 4),
                    "rmse": round(rmse, 4),
                    "r2_score": round(r2, 4),
                    "train_time_ms": train_ms,
                    "is_selected": False,
                }
            )
            fitted_regressors[name] = candidate

    # Tự động chọn mô hình hồi quy có MAE thấp nhất (phá hòa theo R² cao nhất)
    best_reg_row = min(
        regressor_benchmarks,
        key=lambda row: (row["mae"], -row["r2_score"]),
    )
    best_reg_row["is_selected"] = True
    best_reg_name = best_reg_row["name"]
    best_reg = fitted_regressors[best_reg_name]

    # =========================================================================
    # 3. TRỌNG SỐ ĐẶC TRƯNG TỔNG HỢP & ĐÓNG GÓI ARTIFACT .JOBLIB
    # =========================================================================
    cls_imp = _extract_feature_importances(best_clf, X_test, y_cls_test, True, seed)
    reg_imp = _extract_feature_importances(best_reg, X_test, y_reg_test, False, seed)
    combined_imp = 0.5 * cls_imp + 0.5 * reg_imp
    imp_sum = float(np.sum(combined_imp)) or 1.0

    feature_importances = sorted(
        [
            {
                "feature": fname,
                "label_vi": FEATURE_LABELS_VI[fname],
                "importance": round(float(val / imp_sum), 4),
                "importance_pct": round(float((val / imp_sum) * 100.0), 1),
            }
            for fname, val in zip(FEATURE_NAMES, combined_imp)
        ],
        key=lambda item: item["importance"],
        reverse=True,
    )

    trained_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    metrics = {
        "model_version": MODEL_VERSION,
        "algorithm_summary": f"AutoML Selected: {best_cls_name} + {best_reg_name} (Đối chứng 4 Phân loại & 3 Hồi quy)",
        "selected_classifier": best_cls_name,
        "selected_regressor": best_reg_name,
        "trained_at": trained_at,
        "seed": seed,
        "dataset_size": int(len(df)),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "feature_names": FEATURE_NAMES,
        "feature_baselines": feature_baselines,
        "accuracy": best_cls_row["accuracy"],
        "macro_f1": best_cls_row["macro_f1"],
        "weighted_f1": best_cls_row["weighted_f1"],
        "roc_auc_ovr": best_cls_row["roc_auc_ovr"],
        "precision_macro": round(prec_macro, 4),
        "recall_macro": round(rec_macro, 4),
        "cv_f1_mean": best_cls_row["cv_f1_mean"],
        "score_mae": best_reg_row["mae"],
        "score_rmse": best_reg_row["rmse"],
        "score_r2": best_reg_row["r2_score"],
        "classifier_benchmarks": classifier_benchmarks,
        "regressor_benchmarks": regressor_benchmarks,
        "per_class_metrics": per_class_metrics,
        "confusion_matrix": {
            "labels": RISK_LABELS,
            "label_names": [RISK_LABELS_VI[k] for k in RISK_LABELS],
            "matrix": [[int(cell) for cell in row] for row in cm.tolist()],
        },
        "feature_importances": feature_importances,
        "class_distribution": {lbl: int(np.sum(y_cls == lbl)) for lbl in RISK_LABELS},
        "artifact_files": {
            "bundle": MODEL_BUNDLE_PATH.name,
            "metrics": METRICS_JSON_PATH.name,
            "dataset": DATASET_CSV_PATH.name,
        },
    }

    bundle = {
        "classifier": best_clf,
        "regressor": best_reg,
        "selected_classifier": best_cls_name,
        "selected_regressor": best_reg_name,
        "feature_names": FEATURE_NAMES,
        "feature_baselines": feature_baselines,
        "risk_labels": RISK_LABELS,
        "metrics": metrics,
    }
    joblib.dump(bundle, MODEL_BUNDLE_PATH, compress=3)
    METRICS_JSON_PATH.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


if __name__ == "__main__":
    t_start = time.perf_counter()
    result = train_and_save_models()
    elapsed = time.perf_counter() - t_start
    print(
        f"ML_V8_TRAINED_OK version={result['model_version']} elapsed={elapsed:.2f}s "
        f"clf={result['selected_classifier']} acc={result['accuracy']} f1={result['macro_f1']} "
        f"auc={result['roc_auc_ovr']} reg={result['selected_regressor']} "
        f"mae={result['score_mae']} r2={result['score_r2']}"
    )
