"""Router API cho Gia sư AI Agentic & Pando Teacher Copilot (STEM-EduAI V8.3)."""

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
    TutorTeacherDraftCreateRequest,
    TutorTeacherQuickAssignmentRequest,
)
from app.services.tutor_service import TutorService

router = APIRouter(prefix="/api/tutor", tags=["15. Gia sư AI & Teacher Copilot Pando (V8.3)"])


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


# =============================================================================
# PANDO TEACHER COPILOT API (V8.3 — KHÓA CHẶT RBAC TEACHER / ADMIN)
# =============================================================================
@router.get("/teacher/overview-context")
def get_teacher_copilot_overview(
    teacher_user: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Lấy nhanh bối cảnh lớp học quản lý, số học sinh HIGH_RISK, TT22 Chưa đạt & Kho bản nháp."""
    return TutorService.get_teacher_overview_context(teacher_user)


@router.get("/teacher/drafts")
def list_teacher_copilot_drafts(
    limit: int = Query(default=40, ge=1, le=100),
    teacher_user: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Danh sách bản nháp giáo án 5E, ma trận đề 2025 & kế hoạch kèm cặp của chính giáo viên đang đăng nhập."""
    return TutorService.list_teacher_drafts(teacher_user, limit=limit)


@router.post("/teacher/drafts", status_code=status.HTTP_201_CREATED)
def create_teacher_copilot_draft(
    payload: TutorTeacherDraftCreateRequest,
    teacher_user: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Lưu 1 chạm bản nháp giáo án / đề thi / kế hoạch kèm cặp từ Pando Teacher Copilot."""
    return TutorService.create_teacher_draft(payload, teacher_user)


@router.delete("/teacher/drafts/{draft_id}")
def delete_teacher_copilot_draft(
    draft_id: int,
    request: Request,
    teacher_user: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Xóa bản nháp thuộc chính giáo viên đó (chặn IDOR 403 + ghi BLOCK_403 nếu xóa nháp người khác)."""
    ip = request.client.host if request.client else "127.0.0.1"
    return TutorService.delete_teacher_draft(draft_id, teacher_user, ip_address=ip)


@router.post("/teacher/quick-assignment", status_code=status.HTTP_201_CREATED)
def create_teacher_copilot_quick_assignment(
    payload: TutorTeacherQuickAssignmentRequest,
    request: Request,
    teacher_user: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Giao nhiệm vụ 1 chạm vào class_assignments cho đúng lớp thuộc quyền quản lý của giáo viên (chống IDOR 403)."""
    ip = request.client.host if request.client else "127.0.0.1"
    return TutorService.create_teacher_quick_assignment(payload, teacher_user, ip_address=ip)
