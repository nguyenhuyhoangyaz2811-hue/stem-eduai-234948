from typing import Optional
from fastapi import APIRouter, Depends, Request

from app.core.security import get_current_user, require_roles
from app.schemas.pedagogy import (
    AdaptiveQuizGenerateRequest,
    ErrorReflectionCreate,
    ReviewCardCreate,
    ReviewCardGradeRequest,
    SocraticHintRequest,
)
from app.services.pedagogy_service import PedagogyService

router = APIRouter(prefix="/api", tags=["9. Sư phạm Chuyên sâu V3.0 (5E, Bloom, Socratic, SM-2)"])


@router.post("/quizzes/{quiz_id}/socratic-hint")
def request_socratic_hint(
    quiz_id: int,
    payload: SocraticHintRequest,
    _: dict = Depends(get_current_user),
):
    """Mở gợi ý Socratic 3 tầng (tầng 1-2 không lộ đáp án; tầng 3 hỗ trợ Groq fallback < 3s)."""
    return PedagogyService.get_socratic_hint(
        quiz_id=quiz_id,
        question_id=payload.question_id,
        level=payload.level,
    )


@router.post("/quizzes/generate-adaptive", status_code=201)
def generate_adaptive_quiz(
    payload: AdaptiveQuizGenerateRequest,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Sinh đề thi mới phân hóa năng lực theo Ma trận Thang tư duy Bloom."""
    return PedagogyService.generate_adaptive_quiz(payload, actor)


@router.post("/student/reflections", status_code=201)
def save_error_reflection(
    payload: ErrorReflectionCreate,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Gắn thẻ nguyên nhân lỗi sai (Siêu nhận thức) cho câu trả lời sai trong bài nộp."""
    ip = request.client.host if request.client else "127.0.0.1"
    return PedagogyService.upsert_error_reflection(payload, current_user, ip_address=ip)


@router.get("/student/pedagogy-profile")
def get_my_pedagogy_profile(current_user: dict = Depends(get_current_user)):
    """Trả hồ sơ năng lực 2 chiều Bloom, thống kê lỗi sai, số thẻ SM-2 đến hạn và kế hoạch hôm nay."""
    return PedagogyService.get_student_pedagogy_profile(current_user)


@router.get("/student/review-cards")
def list_my_review_cards(
    due_only: bool = True,
    subject_id: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    """Lấy danh sách thẻ ôn tập SM-2 (tự nạp 12 thẻ công thức STEM chuẩn trong lần đầu)."""
    return PedagogyService.list_review_cards(
        current_user=current_user,
        due_only=due_only,
        subject_id=subject_id,
    )


@router.post("/student/review-cards", status_code=201)
def create_my_review_card(
    payload: ReviewCardCreate,
    current_user: dict = Depends(get_current_user),
):
    """Tạo thẻ công thức cá nhân hoặc đưa nhanh một câu làm sai vào hàng đợi ôn tập SM-2."""
    return PedagogyService.create_review_card(payload, current_user)


@router.post("/student/review-cards/{card_id}/grade")
def grade_my_review_card(
    card_id: int,
    payload: ReviewCardGradeRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Chấm mức độ nhớ (AGAIN / HARD / GOOD) và tính lại lịch lặp lại ngắt quãng SM-2."""
    ip = request.client.host if request.client else "127.0.0.1"
    return PedagogyService.grade_review_card(
        card_id=card_id,
        quality=payload.quality,
        current_user=current_user,
        ip_address=ip,
    )


@router.delete("/student/review-cards/{card_id}")
def delete_my_review_card(
    card_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Xóa thẻ ôn tập cá nhân (kiểm tra chủ sở hữu chống IDOR)."""
    ip = request.client.host if request.client else "127.0.0.1"
    return PedagogyService.delete_review_card(card_id, current_user, ip_address=ip)


@router.get("/dashboard/pedagogy-insights")
def get_dashboard_pedagogy_insights(
    subject_id: Optional[int] = None,
    grade_level: Optional[int] = None,
    _: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Phân tích Ma trận Bloom toàn lớp, nhóm lỗi phổ biến và danh sách cảnh báo học sinh cần hỗ trợ."""
    return PedagogyService.get_class_pedagogy_insights(
        subject_id=subject_id,
        grade_level=grade_level,
    )
