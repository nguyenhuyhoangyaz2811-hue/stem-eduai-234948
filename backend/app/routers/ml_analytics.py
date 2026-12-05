from fastapi import APIRouter, Depends, Request

from app.core.security import get_current_user, require_roles
from app.schemas.ml_docs import MLRetrainRequest, MLSimulateRequest
from app.services.ml_service import MLService

router = APIRouter(prefix="/api/ml", tags=["14. Lõi Machine Learning Tự Huấn Luyện (.joblib) V7.0"])


@router.get("/metrics")
def get_ml_metrics(current_user: dict = Depends(get_current_user)):
    """Thông tin & chỉ số đánh giá thực trên tập Test của mô hình Scikit-learn (.joblib)."""
    return MLService.get_metrics(current_user)


@router.get("/predict/me")
def predict_my_learning_risk(current_user: dict = Depends(get_current_user)):
    """Dự báo nguy cơ hổng kiến thức & điểm cuối kỳ Thông tư 22 cho chính người dùng hiện tại."""
    return MLService.predict_for_user(current_user)


@router.get("/predict/students")
def predict_all_students_risk(_: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    """Bảng cảnh báo sớm ML (Early Warning) cho toàn bộ học sinh."""
    return MLService.predict_all_students()


@router.post("/simulate")
def simulate_what_if(
    payload: MLSimulateRequest,
    _: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Mô phỏng kịch bản What-If chạy suy luận thời gian thực qua mô hình .joblib."""
    return MLService.simulate(payload)


@router.post("/retrain")
def retrain_ml_models(
    payload: MLRetrainRequest,
    request: Request,
    admin_user: dict = Depends(require_roles("ADMIN")),
):
    """Huấn luyện lại 2 mô hình Scikit-learn, xuất mới .joblib & lưu lịch sử ml_training_runs."""
    ip = request.client.host if request.client else "127.0.0.1"
    return MLService.retrain(payload, admin_user, ip)
