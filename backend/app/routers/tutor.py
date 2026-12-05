"""Router API cho Gia sư AI Agentic Pro "Pando AI Tutor" (STEM-EduAI V8.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Request, status

from app.core.security import get_current_user, require_roles
from app.schemas.tutor import (
    TutorActiveSampleReviewRequest,
    TutorChatRequest,
    TutorFeedbackRequest,
    TutorPlanGenerateRequest,
    TutorPlanItemToggleRequest,
    TutorQuickFlashcardRequest,
    TutorQuizAnswerRequest,
    TutorRetrainRequest,
)
from app.services.tutor_service import TutorService

router = APIRouter(prefix="/api/tutor", tags=["15. Gia sư AI Agentic Pro Pando (V8.2)"])


@router.post("/chat")
def chat_with_pando_tutor(
    payload: TutorChatRequest,
    current_user: dict = Depends(get_current_user),
):
    """Hội thoại đa lượt với Pando AI Tutor Pro: 12 ý định NLP, Slot Extractor, Hybrid RAG, Mini-Quiz & Reasoning Trace."""
    return TutorService.chat(payload, current_user)


@router.get("/history")
def get_tutor_history(
    limit: int = Query(default=30, ge=1, le=60),
    current_user: dict = Depends(get_current_user),
):
    """Lấy lịch sử hội thoại gần nhất (kèm Reasoning Trace, Quiz, Tool Cards, Feedback) của riêng current_user."""
    return {"items": TutorService.get_history(current_user, limit=limit)}


@router.delete("/history")
def clear_tutor_history(current_user: dict = Depends(get_current_user)):
    """Xóa lịch sử trò chuyện cá nhân của chính người dùng đang đăng nhập."""
    return TutorService.clear_history(current_user)


@router.get("/reminders")
def get_tutor_reminders(current_user: dict = Depends(get_current_user)):
    """Trả danh sách nhắc nhở chủ động cá nhân hóa & số lượng nhắc nhở ưu tiên (urgent_count)."""
    return TutorService.get_reminders(current_user)


@router.get("/plans")
def get_my_active_study_plan(current_user: dict = Depends(get_current_user)):
    """Lấy kế hoạch học tập đang kích hoạt kèm checklist & tiến độ % của current_user."""
    return TutorService.get_active_plan(current_user)


@router.post("/plans/generate", status_code=status.HTTP_201_CREATED)
def generate_my_study_plan(
    payload: TutorPlanGenerateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Sinh kế hoạch học tập cá nhân hóa 1 / 3 / 7 ngày từ hồ sơ thật trong SQLite."""
    return {"active_plan": TutorService.generate_plan(payload, current_user)}


@router.patch("/plans/items/{item_id}")
def toggle_study_plan_item(
    item_id: int,
    payload: TutorPlanItemToggleRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Đánh dấu hoàn thành/chưa hoàn thành 1 nhiệm vụ (chống IDOR 403 + BLOCK_403, +10 XP tối đa 5 lượt/ngày)."""
    ip = request.client.host if request.client else "127.0.0.1"
    return TutorService.toggle_plan_item(item_id, payload.is_completed, current_user, ip_address=ip)


@router.post("/quiz/answer")
def answer_tutor_mini_quiz(
    payload: TutorQuizAnswerRequest,
    current_user: dict = Depends(get_current_user),
):
    """Chấm điểm bảo mật câu hỏi Mini-Quiz trong khung chat (+10 XP khi đúng, trần 5 lượt/ngày)."""
    return TutorService.answer_mini_quiz(payload, current_user)


@router.post("/tools/quick-flashcard", status_code=status.HTTP_201_CREATED)
def create_tutor_quick_flashcard(
    payload: TutorQuickFlashcardRequest,
    current_user: dict = Depends(get_current_user),
):
    """Tool-Calling 1 chạm: lưu nhanh thẻ công thức/kiến thức từ Pando vào bảng review_cards (SM-2)."""
    return TutorService.create_quick_flashcard(payload, current_user)


@router.post("/feedback")
def submit_tutor_feedback(
    payload: TutorFeedbackRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Đánh giá tin nhắn AI (1 Hữu ích / -1 Chưa đúng ý); chống IDOR 403 + tự đưa mẫu -1 vào Active Learning."""
    ip = request.client.host if request.client else "127.0.0.1"
    return TutorService.submit_feedback(payload, current_user, ip_address=ip)


@router.get("/active-learning")
def list_tutor_active_learning_queue(
    limit: int = Query(default=30, ge=1, le=100),
    _: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Xem hàng đợi Active Learning & tỷ lệ hài lòng người dùng (dành cho Giáo viên & Admin)."""
    return TutorService.get_active_learning_queue(limit=limit)


@router.patch("/active-learning/{sample_id}")
def review_tutor_active_sample(
    sample_id: int,
    payload: TutorActiveSampleReviewRequest,
    request: Request,
    admin_user: dict = Depends(require_roles("ADMIN")),
):
    """Chỉ ADMIN được duyệt & gán lại nhãn chuẩn (APPROVED / IGNORED) cho mẫu Active Learning."""
    ip = request.client.host if request.client else "127.0.0.1"
    return TutorService.review_active_sample(sample_id, payload, admin_user, ip_address=ip)


@router.get("/intent-metrics")
def get_tutor_intent_metrics(_: dict = Depends(get_current_user)):
    """Trả bảng đối chứng 4 thuật toán NLP & báo cáo 12 ý định tiếng Việt pando_intent_bundle.joblib."""
    return TutorService.get_intent_metrics()


@router.post("/retrain-intent")
def retrain_tutor_intent_model(
    payload: TutorRetrainRequest,
    request: Request,
    admin_user: dict = Depends(require_roles("ADMIN")),
):
    """Chỉ ADMIN được huấn luyện lại 4 thuật toán NLP có gộp mẫu Active Learning đã duyệt và ghi audit_logs."""
    ip = request.client.host if request.client else "127.0.0.1"
    return TutorService.retrain_intent_model(payload.seed, admin_user, ip_address=ip)
