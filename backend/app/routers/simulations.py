from typing import Optional
from fastapi import APIRouter, Depends
from app.core.security import get_current_user, require_roles
from app.schemas.quiz import SimInteractionCreate, SimulationUpdate
from app.services.simulation_service import SimulationService

router = APIRouter(prefix="/api/simulations", tags=["3B. Phòng Mô phỏng Canvas & Lưu vết (FR-06, FR-09)"])


@router.get("")
def list_simulations(
    subject_code: Optional[str] = None,
    discipline_code: Optional[str] = None,
    education_level: Optional[str] = None,
    q: Optional[str] = None,
):
    return SimulationService.list_simulations(
        subject_code=subject_code,
        discipline_code=discipline_code,
        education_level=education_level,
        q=q,
    )


@router.get("/by-lesson/{lesson_id}")
def get_simulation_by_lesson(lesson_id: int):
    return SimulationService.get_by_lesson(lesson_id)


@router.put("/by-lesson/{lesson_id}")
def upsert_simulation(
    lesson_id: int,
    payload: SimulationUpdate,
    actor: dict = Depends(require_roles("TEACHER", "ADMIN")),
):
    return SimulationService.upsert_simulation(lesson_id, payload, actor)


@router.post("/interactions", status_code=201)
def create_sim_interaction(
    payload: SimInteractionCreate,
    current_user: dict = Depends(get_current_user),
):
    return SimulationService.log_interaction(payload, current_user)


@router.get("/interactions/me")
def list_my_sim_interactions(
    sim_id: Optional[int] = None,
    current_user: dict = Depends(get_current_user),
):
    return SimulationService.list_my_interactions(current_user["user_id"], sim_id=sim_id)


@router.get("/{sim_id}")
def get_simulation_by_id(sim_id: int):
    return SimulationService.get_by_id(sim_id)
