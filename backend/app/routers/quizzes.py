from fastapi import APIRouter
from app.repositories.base_repo import BaseRepository
from app.schemas.quiz import QuizSubmitRequest

router = APIRouter(prefix="/api/quizzes", tags=["4. Đề kiểm tra Master-Detail & Chấm tự động (FR-07, FR-10)"])


@router.get("")
def list_quizzes_master():
    """Khung Master: Danh sách đề kiểm tra."""
    return BaseRepository.fetch_all("SELECT * FROM quizzes ORDER BY quiz_id ASC")


@router.get("/{quiz_id}/questions")
def list_questions_detail(quiz_id: int):
    """Khung Detail: Danh sách câu hỏi thuộc đề kiểm tra."""
    return BaseRepository.fetch_all("SELECT * FROM questions WHERE quiz_id = ? ORDER BY question_id ASC", (quiz_id,))


@router.post("/submit")
def submit_quiz(payload: QuizSubmitRequest):
    return {"message": "Scaffold endpoint — sẽ hoàn thiện chấm điểm Transaction + AI tại Sprint G3.2", "quiz_id": payload.quiz_id}
