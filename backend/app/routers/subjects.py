from fastapi import APIRouter
from app.repositories.base_repo import BaseRepository

router = APIRouter(prefix="/api/subjects", tags=["2. Phân môn STEM & Chủ đề (FR-03, FR-04)"])


@router.get("")
def list_subjects():
    """Trả về danh sách 4 phân môn S-T-E-M từ CSDL chuẩn 3NF."""
    return BaseRepository.fetch_all("SELECT * FROM stem_subjects ORDER BY subject_id ASC")


@router.get("/{subject_id}/topics")
def list_topics_by_subject(subject_id: int):
    return BaseRepository.fetch_all(
        "SELECT * FROM topics WHERE subject_id = ? ORDER BY display_order ASC",
        (subject_id,),
    )
