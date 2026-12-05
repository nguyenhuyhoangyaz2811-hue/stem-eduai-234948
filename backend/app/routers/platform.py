from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

from app.core.security import get_current_user
from app.repositories.base_repo import BaseRepository
from app.schemas.platform import CompanionAskRequest, DailySprintSubmitRequest
from app.services.companion_service import CompanionService
from app.services.gamification_service import GamificationService
from app.services.portfolio_service import PortfolioService
from app.services.tt22_grading_service import TT22GradingService

router = APIRouter(tags=["8. Hệ sinh thái V4.0: 8 Môn học, Lộ trình, Daily Sprint & Trợ lý AI"])


@router.get("/api/disciplines")
def list_disciplines():
    return GamificationService.list_disciplines()


@router.get("/api/student/learning-path")
def get_learning_path(
    discipline_code: Optional[str] = None,
    current_user: dict = Depends(get_current_user),
):
    return GamificationService.get_learning_path(current_user, discipline_code=discipline_code)


@router.get("/api/student/gamification")
def get_gamification(
    grade_level: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    return GamificationService.get_gamification_profile(current_user, grade_filter=grade_level)


@router.get("/api/student/portfolio")
def get_student_portfolio(current_user: dict = Depends(get_current_user)):
    return PortfolioService.get_student_portfolio(current_user)


@router.get("/api/student/tt22-transcript")
def get_student_tt22_transcript(
    semester: str = "all",
    current_user: dict = Depends(get_current_user),
):
    """Học bạ Điện tử Thông tư 22/2021/TT-BGDĐT theo Học kỳ I / II / Cả năm của tài khoản đang đăng nhập."""
    return TT22GradingService.get_student_tt22_transcript(current_user, semester=semester)


@router.get("/api/arena/daily-sprint")
def get_daily_sprint(current_user: dict = Depends(get_current_user)):
    return GamificationService.get_daily_sprint(current_user)


@router.post("/api/arena/daily-sprint/submit")
def submit_daily_sprint(
    payload: DailySprintSubmitRequest,
    current_user: dict = Depends(get_current_user),
):
    return GamificationService.submit_daily_sprint(payload, current_user)


@router.get("/api/companion/history")
def get_companion_history(
    context_type: str = "GENERAL",
    context_id: Optional[int] = None,
    user_id: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    # Chống IDOR tuyệt đối: không cho phép xem lịch sử hội thoại AI của người dùng khác
    if user_id is not None and user_id != current_user["user_id"]:
        BaseRepository.log_audit(
            current_user["user_id"],
            "BLOCK_403",
            "ai_chat_messages",
            user_id,
            f"Chặn truy cập IDOR lịch sử Trợ lý STEM của user #{user_id}",
        )
        raise HTTPException(
            status_code=403,
            detail="Không được phép xem lịch sử Trợ lý STEM của học sinh khác.",
        )
    return CompanionService.list_history(current_user, context_type=context_type, context_id=context_id)


@router.post("/api/companion/ask")
def ask_companion(
    payload: CompanionAskRequest,
    current_user: dict = Depends(get_current_user),
):
    return CompanionService.ask_companion(payload, current_user)
