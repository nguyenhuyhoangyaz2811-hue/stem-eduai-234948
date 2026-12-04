from datetime import datetime
from fastapi import APIRouter, Depends, Response

from app.core.security import get_current_user, require_roles
from app.schemas.classroom import (
    AssignmentCompleteRequest,
    AssignmentCreate,
    ClassroomCreate,
    ClassroomJoinRequest,
    DiscussionCreate,
    DiscussionReplyCreate,
)
from app.services.classroom_service import ClassroomService

router = APIRouter(prefix="/api/classrooms", tags=["9. Lớp học STEM, Nhiệm vụ & Diễn đàn KaTeX (V5.0)"])


@router.get("")
def list_classrooms(current_user: dict = Depends(get_current_user)):
    return ClassroomService.list_classrooms(current_user)


@router.post("", status_code=201)
def create_classroom(
    payload: ClassroomCreate,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    return ClassroomService.create_classroom(payload, actor)


@router.post("/join", status_code=201)
def join_classroom(
    payload: ClassroomJoinRequest,
    current_user: dict = Depends(get_current_user),
):
    return ClassroomService.join_classroom(payload.join_code, current_user)


@router.post("/assignments/{assignment_id}/complete")
def complete_assignment(
    assignment_id: int,
    payload: AssignmentCompleteRequest,
    current_user: dict = Depends(get_current_user),
):
    return ClassroomService.complete_assignment(assignment_id, payload, current_user)


@router.post("/discussions/{post_id}/replies", status_code=201)
def create_reply(
    post_id: int,
    payload: DiscussionReplyCreate,
    current_user: dict = Depends(get_current_user),
):
    return ClassroomService.create_reply(post_id, payload, current_user)


@router.patch("/replies/{reply_id}/verify")
def verify_reply(
    reply_id: int,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    return ClassroomService.verify_reply(reply_id, actor)


@router.get("/{class_id}")
def get_classroom_detail(
    class_id: int,
    current_user: dict = Depends(get_current_user),
):
    return ClassroomService.get_classroom_detail(class_id, current_user)


@router.get("/{class_id}/export-csv")
def export_classroom_csv(
    class_id: int,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    csv_bytes = ClassroomService.build_classroom_csv(class_id, actor)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="class_{class_id}_progress_{stamp}.csv"'},
    )


@router.post("/{class_id}/assignments", status_code=201)
def create_assignment(
    class_id: int,
    payload: AssignmentCreate,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    return ClassroomService.create_assignment(class_id, payload, actor)


@router.post("/{class_id}/discussions", status_code=201)
def create_discussion(
    class_id: int,
    payload: DiscussionCreate,
    current_user: dict = Depends(get_current_user),
):
    return ClassroomService.create_discussion(class_id, payload, current_user)
