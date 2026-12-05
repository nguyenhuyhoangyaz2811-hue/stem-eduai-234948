from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from app.core.security import get_current_user, get_optional_user, require_roles
from app.repositories.base_repo import BaseRepository
from app.schemas.curriculum import LessonCreate, LessonUpdate
from app.schemas.learning import LessonNoteUpdate, LessonProgressUpdate
from app.services.curriculum_service import CurriculumService
from app.services.learning_service import LearningService

router = APIRouter(prefix="/api/lessons", tags=["3. Bài học & Phòng Mô phỏng (FR-05, FR-06, FR-09)"])


@router.get("")
def list_lessons(
    subject_id: Optional[int] = None,
    discipline_code: Optional[str] = None,
    topic_id: Optional[int] = None,
    status: Optional[str] = None,
    q: Optional[str] = None,
    grade_level: Optional[int] = None,
    education_level: Optional[str] = None,
    semester: Optional[int] = None,
    curriculum_track: Optional[str] = None,
    textbook: Optional[str] = None,
    difficulty: Optional[str] = None,
    maybe_user: Optional[dict] = Depends(get_optional_user),
):
    return CurriculumService.list_lessons(
        subject_id=subject_id,
        discipline_code=discipline_code,
        topic_id=topic_id,
        status_filter=status,
        q=q,
        grade_level=grade_level,
        education_level=education_level,
        semester=semester,
        curriculum_track=curriculum_track,
        textbook=textbook,
        difficulty=difficulty,
        user_id=maybe_user["user_id"] if maybe_user else None,
    )


@router.get("/{lesson_id}/workspace")
def get_lesson_workspace(
    lesson_id: int,
    current_user: dict = Depends(get_current_user),
):
    return LearningService.get_lesson_workspace(lesson_id, current_user)


@router.post("/{lesson_id}/progress")
def save_lesson_progress(
    lesson_id: int,
    payload: LessonProgressUpdate,
    current_user: dict = Depends(get_current_user),
):
    return LearningService.update_lesson_progress(lesson_id, payload.is_completed, current_user)


@router.put("/{lesson_id}/note")
def save_lesson_note(
    lesson_id: int,
    payload: LessonNoteUpdate,
    current_user: dict = Depends(get_current_user),
):
    return LearningService.upsert_lesson_note(
        lesson_id,
        payload.content,
        current_user,
        raw_key_formulas=payload.key_formulas,
    )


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
    sim = BaseRepository.fetch_one("SELECT * FROM simulations WHERE lesson_id = ?", (lesson_id,))
    if not sim:
        linked = BaseRepository.fetch_one(
            "SELECT linked_sim_id FROM lessons WHERE lesson_id = ? AND linked_sim_id IS NOT NULL",
            (lesson_id,),
        )
        if linked:
            sim = BaseRepository.fetch_one("SELECT * FROM simulations WHERE sim_id = ?", (linked["linked_sim_id"],))
    return sim
