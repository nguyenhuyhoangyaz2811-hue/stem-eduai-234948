from typing import Optional
from fastapi import APIRouter, Depends
from app.core.security import require_roles
from app.schemas.curriculum import SubjectCreate, SubjectUpdate, TopicCreate, TopicUpdate
from app.services.curriculum_service import CurriculumService

router = APIRouter(prefix="/api/subjects", tags=["2. Phân môn STEM & Chủ đề (FR-03, FR-04)"])


@router.get("")
def list_subjects():
    return CurriculumService.list_subjects()


@router.post("", status_code=201)
def create_subject(payload: SubjectCreate, actor: dict = Depends(require_roles("ADMIN"))):
    return CurriculumService.create_subject(payload, actor)


@router.put("/{subject_id}")
def update_subject(subject_id: int, payload: SubjectUpdate, actor: dict = Depends(require_roles("ADMIN"))):
    return CurriculumService.update_subject(subject_id, payload, actor)


@router.get("/topics/all")
def list_all_topics(subject_id: Optional[int] = None, grade_level: Optional[int] = None):
    return CurriculumService.list_topics(subject_id=subject_id, grade_level=grade_level)


@router.get("/{subject_id}/topics")
def list_topics_by_subject(subject_id: int, grade_level: Optional[int] = None):
    return CurriculumService.list_topics(subject_id=subject_id, grade_level=grade_level)


@router.post("/{subject_id}/topics", status_code=201)
def create_topic(subject_id: int, payload: TopicCreate, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return CurriculumService.create_topic(subject_id, payload, actor)


@router.put("/topics/{topic_id}")
def update_topic(topic_id: int, payload: TopicUpdate, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return CurriculumService.update_topic(topic_id, payload, actor)


@router.delete("/topics/{topic_id}")
def delete_topic(topic_id: int, actor: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    return CurriculumService.delete_topic(topic_id, actor)
