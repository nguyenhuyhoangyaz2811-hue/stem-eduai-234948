from typing import Optional
from fastapi import APIRouter, Depends, Query, Request

from app.core.security import get_current_user
from app.schemas.english import (
    EnglishExerciseCheckRequest,
    EnglishPreferencesUpdate,
    PlacementSubmitRequest,
    SpeakingEvaluateRequest,
    WritingEvaluateRequest,
)
from app.services.english_service import EnglishService

router = APIRouter(prefix="/api/english", tags=["13. Học Tiếng Anh Toàn diện (Lớp 1–12, Giao tiếp & Chứng chỉ V6.1)"])


@router.get("/overview")
def get_english_overview(current_user: dict = Depends(get_current_user)):
    """Tổng quan 3 phân hệ Tiếng Anh, cấu hình trình độ cá nhân và tiến độ hoàn thành."""
    return EnglishService.get_overview(current_user)


@router.put("/preferences")
def update_english_preferences(
    payload: EnglishPreferencesUpdate,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Lưu mức trình độ, lớp 1–12, mục tiêu chứng chỉ và giọng đọc (US/UK) cho chính người dùng."""
    ip = request.client.host if request.client else "127.0.0.1"
    return EnglishService.update_preferences(current_user, payload, ip)


@router.get("/lessons")
def list_english_lessons(
    category: Optional[str] = Query(None, description="K12 | COMMUNICATION | CERTIFICATE"),
    grade_number: Optional[int] = Query(None, ge=1, le=12),
    level_code: Optional[str] = Query(None),
    cert_code: Optional[str] = Query(None, description="IELTS | TOEIC | VSTEP | CAMBRIDGE"),
    q: Optional[str] = Query(None, max_length=120),
    current_user: dict = Depends(get_current_user),
):
    """Danh sách bài học Tiếng Anh lọc linh hoạt theo phân hệ, lớp 1–12, cấp giao tiếp và chứng chỉ."""
    return EnglishService.list_lessons(
        current_user=current_user,
        category=category,
        grade_number=grade_number,
        level_code=level_code,
        cert_code=cert_code,
        q=q,
    )


@router.get("/lessons/{slug}")
def get_english_lesson_detail(
    slug: str,
    current_user: dict = Depends(get_current_user),
):
    """Chi tiết bài học: từ vựng + IPA, công thức câu, hội thoại, lỗi hay mắc và 3 bài tập (ẩn đáp án)."""
    return EnglishService.get_lesson_detail(slug, current_user)


@router.post("/exercises/{exercise_id}/check")
def check_english_exercise(
    exercise_id: int,
    payload: EnglishExerciseCheckRequest,
    current_user: dict = Depends(get_current_user),
):
    """Chấm bài tập Tiếng Anh (MCQ, FILL_BLANK, SENTENCE_ORDER, LISTEN_PICK) và trả giải thích chi tiết."""
    return EnglishService.check_exercise(exercise_id, payload, current_user)


@router.post("/lessons/{slug}/complete")
def complete_english_lesson(
    slug: str,
    current_user: dict = Depends(get_current_user),
):
    """Đánh dấu hoàn thành bài học Tiếng Anh (+25 XP lần đầu)."""
    return EnglishService.complete_lesson(slug, current_user)


@router.get("/placement")
def get_english_placement(_: dict = Depends(get_current_user)):
    """Lấy bộ 5 câu trắc nghiệm xếp trình độ nhanh (Pre-A1 → B1+)."""
    return EnglishService.get_placement_quiz()


@router.post("/placement/submit")
def submit_english_placement(
    payload: PlacementSubmitRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Chấm bài kiểm tra trình độ 5 câu và gợi ý (hoặc tự áp dụng) lộ trình phù hợp."""
    ip = request.client.host if request.client else "127.0.0.1"
    return EnglishService.submit_placement(payload, current_user, ip)


@router.post("/speaking/evaluate")
def evaluate_english_speaking(
    payload: SpeakingEvaluateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Chấm phát âm Tiếng Anh mức từng từ (CORRECT / CLOSE / MISSED) và cộng +15 XP khi đạt >=75%."""
    return EnglishService.evaluate_speaking_attempt(payload, current_user)


@router.get("/speaking/history")
def list_english_speaking_history(
    limit: int = Query(15, ge=1, le=50),
    current_user: dict = Depends(get_current_user),
):
    """Lịch sử luyện nói Tiếng Anh của chính người dùng hiện tại."""
    return EnglishService.list_speaking_history(current_user, limit=limit)


@router.get("/writing/prompts")
def list_english_writing_prompts(_: dict = Depends(get_current_user)):
    """Danh sách 6 đề viết Tiếng Anh mẫu (IELTS Task 2, VSTEP Letter/Essay, THPT Paragraph) kèm dàn ý & từ vựng."""
    return EnglishService.list_writing_prompts()


@router.post("/writing/evaluate")
def evaluate_english_writing_endpoint(
    payload: WritingEvaluateRequest,
    current_user: dict = Depends(get_current_user),
):
    """Chấm bài viết Tiếng Anh theo 4 tiêu chí chuẩn IELTS/VSTEP, bắt lỗi người Việt, lưu lịch sử & thưởng +20 XP."""
    return EnglishService.evaluate_writing_submission(payload, current_user)


@router.get("/writing/history")
def list_english_writing_history(
    limit: int = Query(15, ge=1, le=50),
    current_user: dict = Depends(get_current_user),
):
    """Lịch sử nộp bài viết Tiếng Anh của chính người dùng hiện tại (chống IDOR)."""
    return EnglishService.list_writing_history(current_user, limit=limit)
