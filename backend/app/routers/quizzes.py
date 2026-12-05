from fastapi import APIRouter, Depends, Request
from app.core.security import get_current_user, require_roles
from app.repositories.base_repo import BaseRepository
from app.schemas.quiz import (
    PracticeCheckRequest,
    QuestionCreate,
    QuestionUpdate,
    QuizCreate,
    QuizSubmitRequest,
    QuizUpdate,
)
from app.services.quiz_ai_service import QuizAIService

router = APIRouter(prefix="/api/quizzes", tags=["4. Đề kiểm tra Master-Detail & Chấm tự động (FR-07, FR-10)"])


@router.get("")
def list_quizzes_master(only_active: bool = False):
    return QuizAIService.list_quizzes(only_active=only_active)


@router.post("", status_code=201)
def create_quiz_master(payload: QuizCreate, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return QuizAIService.create_quiz(payload, actor)


@router.post("/{quiz_id}/clone", status_code=201)
def clone_quiz_master(quiz_id: int, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return QuizAIService.clone_quiz(quiz_id, actor)


@router.put("/{quiz_id}")
def update_quiz_master(quiz_id: int, payload: QuizUpdate, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return QuizAIService.update_quiz(quiz_id, payload, actor)


@router.delete("/{quiz_id}")
def delete_quiz_master(quiz_id: int, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return QuizAIService.delete_quiz(quiz_id, actor)


@router.get("/{quiz_id}/questions")
def list_questions_detail(quiz_id: int, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return QuizAIService.list_questions(quiz_id, hide_answers=False)


@router.get("/{quiz_id}/matrix")
def get_quiz_matrix_spec(quiz_id: int, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    """Trả Ma trận & Bản đặc tả Đề kiểm tra chuẩn 3 Phần 2025 kèm đáp án để xem trước & in A4."""
    return QuizAIService.get_quiz_matrix(quiz_id)


@router.get("/{quiz_id}/take")
def get_quiz_for_student(quiz_id: int, _: dict = Depends(get_current_user)):
    """Trả danh sách câu hỏi cho Học sinh làm bài (ẩn đáp án đúng & lời giải)."""
    return QuizAIService.list_questions(quiz_id, hide_answers=True)


@router.post("/{quiz_id}/practice-check")
def practice_check_question(
    quiz_id: int,
    payload: PracticeCheckRequest,
    _: dict = Depends(get_current_user),
):
    """Kiểm tra tức thì 1 câu ở chế độ Luyện tập (không tạo bản ghi thi chính thức)."""
    return QuizAIService.practice_check(quiz_id, payload)


@router.post("/{quiz_id}/questions", status_code=201)
def create_question_detail(
    quiz_id: int, payload: QuestionCreate, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))
):
    return QuizAIService.create_question(quiz_id, payload, actor)


@router.put("/questions/{question_id}")
def update_question_detail(
    question_id: int, payload: QuestionUpdate, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))
):
    return QuizAIService.update_question(question_id, payload, actor)


@router.delete("/questions/{question_id}")
def delete_question_detail(question_id: int, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return QuizAIService.delete_question(question_id, actor)


@router.post("/submit")
def submit_quiz(
    payload: QuizSubmitRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return QuizAIService.submit_quiz(payload, current_user, ip)


@router.get("/submissions/me")
def list_my_submissions(current_user: dict = Depends(get_current_user)):
    return BaseRepository.fetch_all(
        """
        SELECT qs.*, q.title AS quiz_title, q.pass_score
        FROM quiz_submissions qs
        JOIN quizzes q ON q.quiz_id = qs.quiz_id
        WHERE qs.user_id = ?
        ORDER BY qs.submission_id DESC LIMIT 20
        """,
        (current_user["user_id"],),
    )
