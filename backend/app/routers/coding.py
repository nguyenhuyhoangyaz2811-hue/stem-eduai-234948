from typing import Optional
from fastapi import APIRouter, Depends, Query, Request

from app.core.security import get_current_user
from app.schemas.coding import CodingExerciseCheckRequest
from app.services.coding_service import CodingService

router = APIRouter(prefix="/api/coding", tags=["12. Học Lập trình Từ Số 0 Đến Thành Thạo (V6.0)"])


@router.get("/tracks")
def list_coding_tracks(current_user: dict = Depends(get_current_user)):
    """Danh sách 5 nhánh lập trình kèm tổng số bài và tiến độ hoàn thành của người dùng."""
    return CodingService.list_tracks(current_user)


@router.get("/lessons")
def list_coding_lessons(
    track_slug: Optional[str] = Query(None, description="python | c | cpp | java | html_css"),
    level_code: Optional[str] = Query(None, description="PRIMARY | MIDDLE | HIGH | UNIVERSITY"),
    q: Optional[str] = Query(None, max_length=120, description="Từ khóa tìm kiếm"),
    current_user: dict = Depends(get_current_user),
):
    """Lộ trình bài học lập trình lọc theo ngôn ngữ, cấp độ và từ khóa."""
    return CodingService.list_lessons(
        current_user=current_user,
        track_slug=track_slug,
        level_code=level_code,
        q=q,
    )


@router.get("/lessons/{slug}")
def get_coding_lesson_detail(
    slug: str,
    current_user: dict = Depends(get_current_user),
):
    """Chi tiết bài học kèm sơ đồ SVG, mã chạy từng bước và bài tập (ẩn đáp án trước khi chấm)."""
    return CodingService.get_lesson_detail(slug, current_user)


@router.post("/exercises/{exercise_id}/check")
def check_coding_exercise(
    exercise_id: int,
    payload: CodingExerciseCheckRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Chấm bài tập lập trình an toàn không chạy eval/subprocess và trả giải thích bản chất."""
    ip = request.client.host if request.client else "127.0.0.1"
    return CodingService.check_exercise(exercise_id, payload, current_user, ip)


@router.post("/lessons/{slug}/complete")
def complete_coding_lesson(
    slug: str,
    current_user: dict = Depends(get_current_user),
):
    """Đánh dấu hoàn thành bài học lập trình (+25 XP lần đầu)."""
    return CodingService.complete_lesson(slug, current_user)
