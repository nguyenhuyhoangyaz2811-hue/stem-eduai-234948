from fastapi import APIRouter
from app.repositories.base_repo import BaseRepository

router = APIRouter(prefix="/api/ai", tags=["5. AI Đánh giá Năng lực & Gợi ý (FR-11)"])


@router.get("/recommendations/{user_id}")
def get_recommendations(user_id: int):
    return BaseRepository.fetch_all(
        "SELECT * FROM ai_recommendations WHERE user_id = ? ORDER BY created_at DESC",
        (user_id,),
    )
