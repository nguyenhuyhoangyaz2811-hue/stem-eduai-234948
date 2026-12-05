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
    ManualGradeCreate,
)
from app.services.classroom_service import ClassroomService
from app.services.tt22_grading_service import TT22GradingService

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


@router.get("/{class_id}/gradebook")
def get_classroom_gradebook(
    class_id: int,
    semester: int = 1,
    current_user: dict = Depends(get_current_user),
):
    """Sổ điểm lớp chuẩn Thông tư 22 (Giáo viên/Admin xem cả lớp; Học sinh chỉ xem dòng của chính mình)."""
    return TT22GradingService.get_classroom_gradebook(class_id, semester, current_user)


@router.post("/{class_id}/gradebook/manual", status_code=201)
def add_classroom_manual_grade(
    class_id: int,
    payload: ManualGradeCreate,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Giáo viên/Admin nhập cột điểm thực hành / sản phẩm STEM (TX/GK/CK) cho học sinh trong lớp."""
    return TT22GradingService.add_manual_grade(class_id, payload, actor)


@router.get("/{class_id}/gradebook/export-csv")
def export_classroom_gradebook_csv(
    class_id: int,
    semester: int = 1,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    """Xuất Sổ điểm Thông tư 22 dạng CSV UTF-8 BOM chống CSV Formula Injection."""
    csv_bytes = TT22GradingService.build_gradebook_csv(class_id, semester, actor)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="so_diem_tt22_lop_{class_id}_hk{semester}_{stamp}.csv"'
        },
    )
