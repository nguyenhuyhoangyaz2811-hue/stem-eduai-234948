from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.core.security import require_roles
from app.repositories.base_repo import BaseRepository
from app.schemas.curriculum import LessonCreate, LessonUpdate
from app.services.curriculum_service import CurriculumService

router = APIRouter(prefix="/api/lessons", tags=["3. Bài học & Phòng Mô phỏng (FR-05, FR-06, FR-09)"])


@router.get("")
def list_lessons(
    subject_id: Optional[int] = None,
    topic_id: Optional[int] = None,
    status: Optional[str] = None,
    q: Optional[str] = None,
):
    return CurriculumService.list_lessons(subject_id=subject_id, topic_id=topic_id, status_filter=status, q=q)


@router.get("/{lesson_id}")
def get_lesson_detail(lesson_id: int):
    lesson = BaseRepository.fetch_one("SELECT * FROM lessons WHERE lesson_id = ?", (lesson_id,))
    if not lesson:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài học.")
    return lesson


@router.post("", status_code=201)
def create_lesson(payload: LessonCreate, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return CurriculumService.create_lesson(payload, actor)


@router.put("/{lesson_id}")
def update_lesson(lesson_id: int, payload: LessonUpdate, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return CurriculumService.update_lesson(lesson_id, payload, actor)


@router.delete("/{lesson_id}")
def delete_lesson(lesson_id: int, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return CurriculumService.delete_lesson(lesson_id, actor)


@router.get("/{lesson_id}/simulation")
def get_lesson_simulation(lesson_id: int):
    return BaseRepository.fetch_one("SELECT * FROM simulations WHERE lesson_id = ?", (lesson_id,))
