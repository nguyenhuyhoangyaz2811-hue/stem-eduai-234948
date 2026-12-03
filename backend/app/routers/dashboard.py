from typing import Optional
from fastapi import APIRouter, Depends, Response
from app.core.security import require_roles
from app.repositories.base_repo import BaseRepository
from app.services.analytics_service import AnalyticsService

router = APIRouter(prefix="/api/dashboard", tags=["6. Dashboard Thống kê & Báo cáo (FR-12, FR-13)"])


@router.get("/summary")
def dashboard_summary(_: dict = Depends(require_roles("TEACHER", "ADMIN"))):
    users_cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS total FROM users")["total"]
    sim_cnt = BaseRepository.fetch_one("SELECT COUNT(*) AS total FROM sim_interactions")["total"]
    avg_row = BaseRepository.fetch_one("SELECT ROUND(AVG(score), 2) AS avg_score FROM quiz_submissions")
    return {
        "total_users": users_cnt,
        "total_sim_interactions": sim_cnt,
        "average_score": avg_row["avg_score"] if avg_row and avg_row["avg_score"] is not None else 0.0,
    }


@router.get("/analytics")
def dashboard_analytics(
    subject_id: Optional[int] = None,
    grade_level: Optional[int] = None,
    _: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    return AnalyticsService.get_dashboard_analytics(subject_id=subject_id, grade_level=grade_level)


@router.get("/export-csv")
def export_report_csv(
    subject_id: Optional[int] = None,
    grade_level: Optional[int] = None,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    csv_bytes = AnalyticsService.build_csv_report(actor=actor, subject_id=subject_id, grade_level=grade_level)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="bao_cao_ket_qua_stem_eduai.csv"'},
    )
