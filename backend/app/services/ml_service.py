"""
Service Lõi Machine Learning Tự Huấn Luyện, Explainable AI, Local Vector RAG & Gợi ý Lộ trình (STEM-EduAI V8.0-A).
"""

from __future__ import annotations

import json
from typing import Any

from app.ai_engine.ml_predictor import (
    ensure_model_loaded,
    extract_student_features,
    get_loaded_metrics,
    predict_from_features,
)
from app.ai_engine.ml_recommender import get_personalized_recommendations
from app.ai_engine.ml_trainer import FEATURE_NAMES, train_and_save_models
from app.ai_engine.rag_engine import answer_with_rag, get_rag_status
from app.ai_engine.tutor_intent_trainer import get_intent_metrics
from app.repositories.base_repo import BaseRepository
from app.schemas.ml_docs import MLRagAskRequest, MLRetrainRequest, MLSimulateRequest


def _record_training_run(metrics: dict[str, Any], trained_by: int | None) -> int:
    benchmarks_payload = {
        "classifiers": metrics.get("classifier_benchmarks", []),
        "regressors": metrics.get("regressor_benchmarks", []),
    }
    res = BaseRepository.execute(
        """
        INSERT INTO ml_training_runs (
            model_version, algorithm_summary, dataset_size, train_size, test_size,
            accuracy, macro_f1, precision_macro, recall_macro, cv_f1_mean,
            score_mae, score_rmse, score_r2,
            confusion_matrix_json, feature_importances_json,
            roc_auc_ovr, benchmarks_json, per_class_json,
            selected_classifier, selected_regressor, trained_by
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            metrics["model_version"],
            metrics["algorithm_summary"],
            metrics["dataset_size"],
            metrics["train_size"],
            metrics["test_size"],
            metrics["accuracy"],
            metrics["macro_f1"],
            metrics["precision_macro"],
            metrics["recall_macro"],
            metrics["cv_f1_mean"],
            metrics["score_mae"],
            metrics["score_rmse"],
            metrics["score_r2"],
            json.dumps(metrics["confusion_matrix"], ensure_ascii=False),
            json.dumps(metrics["feature_importances"], ensure_ascii=False),
            metrics.get("roc_auc_ovr"),
            json.dumps(benchmarks_payload, ensure_ascii=False),
            json.dumps(metrics.get("per_class_metrics", {}), ensure_ascii=False),
            metrics.get("selected_classifier"),
            metrics.get("selected_regressor"),
            trained_by,
        ),
    )
    return int(res["lastrowid"] or 0)


_SELECT_RUNS_SQL = """
    SELECT r.run_id, r.model_version, r.algorithm_summary, r.dataset_size,
           r.train_size, r.test_size, r.accuracy, r.macro_f1, r.roc_auc_ovr,
           r.score_mae, r.score_r2, r.selected_classifier, r.selected_regressor,
           r.created_at, u.username AS trained_by_username
    FROM ml_training_runs r
    LEFT JOIN users u ON u.user_id = r.trained_by
    ORDER BY r.run_id DESC
    LIMIT 10
"""


class MLService:
    @staticmethod
    def get_metrics(current_user: dict) -> dict[str, Any]:
        metrics = get_loaded_metrics()
        runs = BaseRepository.fetch_all(_SELECT_RUNS_SQL)
        if not runs:
            _record_training_run(metrics, None)
            runs = BaseRepository.fetch_all(_SELECT_RUNS_SQL)
        rag_stats = get_rag_status(user_id=current_user["user_id"])
        tutor_intent_metrics = get_intent_metrics()
        return {
            **metrics,
            "training_runs": runs,
            "rag_stats": rag_stats,
            "tutor_intent_metrics": tutor_intent_metrics,
            "viewer_role": current_user["role"],
        }

    @staticmethod
    def predict_for_user(current_user: dict) -> dict[str, Any]:
        features = extract_student_features(current_user["user_id"])
        pred = predict_from_features(features)
        return {
            "user_id": current_user["user_id"],
            "username": current_user["username"],
            "full_name": current_user["full_name"],
            "grade_level": current_user.get("grade_level"),
            **pred,
        }

    @staticmethod
    def predict_all_students() -> list[dict[str, Any]]:
        students = BaseRepository.fetch_all(
            """
            SELECT user_id, username, full_name, grade_level
            FROM users
            WHERE role = 'STUDENT' AND status = 'ACTIVE'
            ORDER BY grade_level ASC, user_id ASC
            """
        )
        risk_priority = {"HIGH_RISK": 0, "MEDIUM_RISK": 1, "LOW_RISK": 2}
        results = []
        for st in students:
            features = extract_student_features(st["user_id"])
            pred = predict_from_features(features)
            results.append(
                {
                    "user_id": st["user_id"],
                    "username": st["username"],
                    "full_name": st["full_name"],
                    "grade_level": st["grade_level"],
                    **pred,
                }
            )
        results.sort(
            key=lambda item: (
                risk_priority.get(item["risk_level"], 3),
                item["predicted_final_score"],
            )
        )
        return results

    @staticmethod
    def simulate(payload: MLSimulateRequest) -> dict[str, Any]:
        raw = payload.model_dump()
        return predict_from_features(raw)

    @staticmethod
    def get_recommendations(current_user: dict) -> dict[str, Any]:
        return get_personalized_recommendations(current_user)

    @staticmethod
    def ask_rag(payload: MLRagAskRequest, current_user: dict) -> dict[str, Any]:
        return answer_with_rag(
            query=payload.query,
            user_id=current_user["user_id"],
            top_k=payload.top_k,
        )

    @staticmethod
    def get_rag_status(current_user: dict) -> dict[str, Any]:
        return get_rag_status(user_id=current_user["user_id"])

    @staticmethod
    def retrain(payload: MLRetrainRequest, admin_user: dict, ip_address: str = "127.0.0.1") -> dict[str, Any]:
        extra_rows: list[dict[str, Any]] = []
        if payload.include_db_records:
            students = BaseRepository.fetch_all(
                "SELECT user_id FROM users WHERE role = 'STUDENT' AND status = 'ACTIVE'"
            )
            for st in students:
                feats = extract_student_features(st["user_id"])
                if feats["quiz_attempts"] > 0:
                    score = feats["avg_quiz_score"]
                    risk_idx = (
                        0.55 * score
                        + 2.4 * feats["bloom_apply_accuracy"]
                        + 1.2 * feats["sm2_retention_rate"]
                        - 0.14 * feats["mistake_unresolved"]
                    )
                    risk = "HIGH_RISK" if risk_idx < 4.6 else ("MEDIUM_RISK" if risk_idx < 6.7 else "LOW_RISK")
                    row = {k: feats[k] for k in FEATURE_NAMES}
                    row["final_score"] = round(score, 1)
                    row["risk_level"] = risk
                    extra_rows.append(row)

        metrics = train_and_save_models(
            seed=payload.seed,
            n_samples=3000,
            extra_rows=extra_rows if len(extra_rows) >= 5 else None,
        )
        ensure_model_loaded(force_reload=True)
        run_id = _record_training_run(metrics, admin_user["user_id"])
        BaseRepository.log_audit(
            admin_user["user_id"],
            "ML_RETRAIN",
            "ml_training_runs",
            run_id,
            (
                f"Admin {admin_user['username']} huấn luyện AutoML V8.0-A "
                f"({metrics['selected_classifier']} + {metrics['selected_regressor']}, "
                f"acc={metrics['accuracy']}, auc={metrics['roc_auc_ovr']}, r2={metrics['score_r2']})"
            ),
            ip_address,
        )
        return {
            "run_id": run_id,
            "retrained": True,
            **metrics,
        }
