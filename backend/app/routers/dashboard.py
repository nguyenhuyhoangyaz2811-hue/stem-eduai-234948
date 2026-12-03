from fastapi import APIRouter
from app.repositories.base_repo import BaseRepository

router = APIRouter(prefix="/api/dashboard", tags=["6. Dashboard Thống kê & Báo cáo (FR-12, FR-13)"])


@router.get("/summary")
def dashboard_summary():
    users_cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS total FROM users")["total"]
    sim_cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS total FROM sim_interactions")["total"]
    avg_row = BaseRepository.fetch_one("SELECT ROUND(AVG(score), 2) AS avg_score FROM quiz_submissions")
    return {
        "total_users": users_cnt,
        "total_sim_interactions": sim_cnt,
        "average_score": avg_row["avg_score"] if avg_row else 0.0,
    }
