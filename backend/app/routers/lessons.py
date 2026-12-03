from fastapi import APIRouter
from app.repositories.base_repo import BaseRepository

router = APIRouter(prefix="/api/lessons", tags=["3. Bài học & Phòng Mô phỏng (FR-05, FR-06, FR-09)"])


@router.get("")
def list_lessons():
    return BaseRepository.fetch_all("SELECT lesson_id, topic_id, title, duration_min, status FROM lessons ORDER BY lesson_id ASC")


@router.get("/{lesson_id}/simulation")
def get_lesson_simulation(lesson_id: int):
    return BaseRepository.fetch_one("SELECT * FROM simulations WHERE lesson_id = ?", (lesson_id,))
