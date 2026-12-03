import json
from fastapi import APIRouter, Depends, HTTPException, Request
from app.core.security import get_current_user
from app.repositories.base_repo import BaseRepository
from app.schemas.quiz import RecommendationRateRequest

router = APIRouter(prefix="/api/ai", tags=["5. AI Đánh giá Năng lực & Gợi ý (FR-11)"])


def _format_rec_rows(rows: list[dict]) -> list[dict]:
    for r in rows:
        try:
            r["recommended_items_list"] = json.loads(r["recommended_items"])
        except Exception:
            r["recommended_items_list"] = []
    return rows


def _log_idor_block(request: Request, current_user: dict, entity_id: int, detail: str) -> None:
    ip = request.client.host if request.client else "127.0.0.1"
    BaseRepository.log_audit(
        user_id=current_user["user_id"],
        action_type="BLOCK_403",
        entity_name="IDOR_AI_REC",
        entity_id=entity_id,
        details=detail,
        ip_address=ip,
    )


@router.get("/recommendations/me")
def get_my_recommendations(current_user: dict = Depends(get_current_user)):
    rows = BaseRepository.fetch_all(
        """
        SELECT ar.*, t.title AS topic_title, sub.code AS subject_code
        FROM ai_recommendations ar
        JOIN topics t ON t.topic_id = ar.topic_id
        JOIN stem_subjects sub ON sub.subject_id = t.subject_id
        WHERE ar.user_id = ?
        ORDER BY ar.rec_id DESC LIMIT 20
        """,
        (current_user["user_id"],),
    )
    return _format_rec_rows(rows)


@router.get("/recommendations/{user_id}")
def get_recommendations(
    user_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    if current_user["role"] == "STUDENT" and current_user["user_id"] != user_id:
        _log_idor_block(
            request,
            current_user,
            user_id,
            f"Chặn IDOR: {current_user['username']} cố đọc gợi ý AI của user #{user_id}",
        )
        raise HTTPException(status_code=403, detail="Học sinh chỉ được xem lộ trình AI của chính mình.")
    rows = BaseRepository.fetch_all(
        """
        SELECT ar.*, t.title AS topic_title
        FROM ai_recommendations ar
        JOIN topics t ON t.topic_id = ar.topic_id
        WHERE ar.user_id = ?
        ORDER BY ar.rec_id DESC
        """,
        (user_id,),
    )
    return _format_rec_rows(rows)


@router.patch("/recommendations/{rec_id}/rate")
def rate_recommendation(
    rec_id: int,
    payload: RecommendationRateRequest,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    rec = BaseRepository.fetch_one("SELECT * FROM ai_recommendations WHERE rec_id = ?", (rec_id,))
    if not rec:
        raise HTTPException(status_code=404, detail="Không tìm thấy gợi ý AI.")
    if rec["user_id"] != current_user["user_id"]:
        _log_idor_block(
            request,
            current_user,
            rec_id,
            f"Chặn IDOR: {current_user['username']} cố chấm sao gợi ý AI #{rec_id} của user #{rec['user_id']}",
        )
        raise HTTPException(status_code=403, detail="Không thể đánh giá gợi ý của người khác.")
    BaseRepository.execute(
        "UPDATE ai_recommendations SET user_rating = ? WHERE rec_id = ?",
        (payload.user_rating, rec_id),
    )
    return {"rec_id": rec_id, "user_rating": payload.user_rating}


@router.patch("/recommendations/{rec_id}/complete")
def toggle_complete_recommendation(
    rec_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    rec = BaseRepository.fetch_one("SELECT * FROM ai_recommendations WHERE rec_id = ?", (rec_id,))
    if not rec:
        raise HTTPException(status_code=404, detail="Không tìm thấy gợi ý AI.")
    if rec["user_id"] != current_user["user_id"]:
        _log_idor_block(
            request,
            current_user,
            rec_id,
            f"Chặn IDOR: {current_user['username']} cố cập nhật trạng thái gợi ý AI #{rec_id} của user #{rec['user_id']}",
        )
        raise HTTPException(status_code=403, detail="Không thể cập nhật lộ trình của người khác.")
    new_val = 0 if rec["is_completed"] == 1 else 1
    BaseRepository.execute("UPDATE ai_recommendations SET is_completed = ? WHERE rec_id = ?", (new_val, rec_id))
    return {"rec_id": rec_id, "is_completed": new_val}
