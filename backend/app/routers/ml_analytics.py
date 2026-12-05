from fastapi import APIRouter, Depends, Request

from app.core.security import get_current_user, require_roles
from app.schemas.ml_docs import MLRagAskRequest, MLRetrainRequest, MLSimulateRequest
from app.services.ml_service import MLService

router = APIRouter(prefix="/api/ml", tags=["14. Lõi AutoML, Explainable AI & Local Vector RAG V8.0-A"])


@router.get("/metrics")
def get_ml_metrics(current_user: dict = Depends(get_current_user)):
    """Chỉ số AutoML Benchmark (4 Phân loại + 3 Hồi quy), ROC-AUC OvR, Per-Class metrics & trạng thái RAG."""
    return MLService.get_metrics(current_user)


@router.get("/predict/me")
def predict_my_learning_risk(current_user: dict = Depends(get_current_user)):
    """Dự báo nguy cơ, điểm TT22, giải thích SHAP cục bộ (8 đặc trưng) & gợi ý tăng điểm định lượng."""
    return MLService.predict_for_user(current_user)


@router.get("/predict/students")
def predict_all_students_risk(_: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    """Bảng cảnh báo sớm ML (Early Warning) kèm đóng góp đặc trưng cục bộ cho toàn bộ học sinh."""
    return MLService.predict_all_students()


@router.post("/simulate")
def simulate_what_if(
    payload: MLSimulateRequest,
    _: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Mô phỏng kịch bản What-If chạy suy luận thời gian thực qua mô hình .joblib kèm Explainable AI."""
    return MLService.simulate(payload)


@router.get("/recommendations/me")
def get_my_ml_recommendations(current_user: dict = Depends(get_current_user)):
    """Top 5 Hành động Học tập Ưu tiên cá nhân hóa đa lĩnh vực (STEM 5E, Lab, Coding, English, SM-2)."""
    return MLService.get_recommendations(current_user)


@router.post("/rag/ask")
def ask_local_vector_rag(
    payload: MLRagAskRequest,
    current_user: dict = Depends(get_current_user),
):
    """Hỏi đáp Local Vector RAG xuyên toàn hệ thống (Bài 5E, Phòng Lab, Coding, English, Tài liệu riêng) kèm trích dẫn."""
    return MLService.ask_rag(payload, current_user)


@router.get("/rag/status")
def get_local_rag_status(current_user: dict = Depends(get_current_user)):
    """Thống kê số lượng tài liệu đã lập chỉ mục Local Vector RAG theo từng phân hệ."""
    return MLService.get_rag_status(current_user)


@router.post("/retrain")
def retrain_ml_models(
    payload: MLRetrainRequest,
    request: Request,
    admin_user: dict = Depends(require_roles("ADMIN")),
):
    """Chạy lại toàn bộ pipeline AutoML Benchmark 3.000 mẫu, xuất .joblib & lưu ml_training_runs."""
    ip = request.client.host if request.client else "127.0.0.1"
    return MLService.retrain(payload, admin_user, ip)
