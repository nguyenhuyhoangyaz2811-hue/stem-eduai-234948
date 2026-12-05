from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from app.core.security import get_current_user, require_roles
from app.repositories.base_repo import BaseRepository
from app.schemas.learning import MistakeMasterUpdate
from app.services.learning_service import LearningService

router = APIRouter(prefix="/api", tags=["8. Không gian Học tập Cá nhân & Tìm kiếm v2.0"])


def _block_idor(request: Request, current_user: dict, entity_name: str, entity_id: int, detail: str) -> None:
    ip = request.client.host if request.client else "127.0.0.1"
    BaseRepository.log_audit(
        user_id=current_user["user_id"],
        action_type="BLOCK_403",
        entity_name=entity_name,
        entity_id=entity_id,
        details=detail,
        ip_address=ip,
    )
    raise HTTPException(status_code=403, detail="Không được phép truy cập dữ liệu học tập của người dùng khác.")


@router.get("/student/overview")
def get_student_overview(
    request: Request,
    user_id: Optional[int] = None,
    current_user: dict = Depends(require_roles("STUDENT", "TEACHER", "ADMIN")),
):
    target_user = current_user
    if user_id is not None and user_id != current_user["user_id"]:
        if current_user["role"] == "STUDENT":
            _block_idor(
                request,
                current_user,
                "IDOR_PROGRESS",
                user_id,
                f"Chặn IDOR: {current_user['username']} cố xem tiến độ học tập của user #{user_id}",
            )
        found = BaseRepository.fetch_one(
            "SELECT user_id, username, full_name, role, grade_level FROM users WHERE user_id = ?",
            (user_id,),
        )
        if not found:
            raise HTTPException(status_code=404, detail="Không tìm thấy học sinh.")
        target_user = found
    return LearningService.get_student_overview(target_user)


@router.get("/student/mistakes")
def list_my_mistakes(
    subject_id: Optional[int] = None,
    status: Optional[str] = Query(None, pattern="^(pending|mastered)$"),
    current_user: dict = Depends(get_current_user),
):
    return LearningService.list_student_mistakes(
        current_user=current_user,
        subject_id=subject_id,
        status_filter=status,
    )


@router.patch("/student/mistakes/{question_id}/master")
def mark_mistake_mastered(
    question_id: int,
    payload: MistakeMasterUpdate,
    current_user: dict = Depends(get_current_user),
):
    return LearningService.set_mistake_mastered(
        question_id=question_id,
        is_mastered=payload.is_mastered,
        current_user=current_user,
    )


@router.get("/student/notes/{note_id}")
def get_lesson_note_by_id(
    note_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    row = BaseRepository.fetch_one("SELECT * FROM lesson_notes WHERE note_id = ?", (note_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy ghi chú bài học.")
    if row["user_id"] != current_user["user_id"]:
        _block_idor(
            request,
            current_user,
            "IDOR_LESSON_NOTE",
            note_id,
            f"Chặn IDOR: {current_user['username']} cố đọc ghi chú #{note_id} của user #{row['user_id']}",
        )
    return row


@router.delete("/student/resolutions/{resolution_id}")
def delete_mistake_resolution_by_id(
    resolution_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    row = BaseRepository.fetch_one(
        "SELECT * FROM mistake_resolutions WHERE resolution_id = ?", (resolution_id,)
    )
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy bản ghi khắc phục câu sai.")
    if row["user_id"] != current_user["user_id"]:
        _block_idor(
            request,
            current_user,
            "IDOR_MISTAKE_RES",
            resolution_id,
            f"Chặn IDOR: {current_user['username']} cố xóa trạng thái câu sai #{resolution_id} của user #{row['user_id']}",
        )
    BaseRepository.execute("DELETE FROM mistake_resolutions WHERE resolution_id = ?", (resolution_id,))
    return {"deleted": True, "resolution_id": resolution_id}


@router.get("/search")
def search_everything(
    q: str = Query("", max_length=120),
    current_user: dict = Depends(get_current_user),
):
    return LearningService.global_search(q, current_user)
