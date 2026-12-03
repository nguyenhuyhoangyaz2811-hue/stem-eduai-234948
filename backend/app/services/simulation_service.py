import json
from fastapi import HTTPException
from app.core.sanitizer import sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.quiz import SimInteractionCreate, SimulationUpdate


class SimulationService:
    @staticmethod
    def list_simulations() -> list[dict]:
        rows = BaseRepository.fetch_all(
            """
            SELECT s.*, l.title AS lesson_title, t.title AS topic_title, sub.code AS subject_code
            FROM simulations s
            JOIN lessons l ON l.lesson_id = s.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            ORDER BY s.sim_id ASC
            """
        )
        for r in rows:
            try:
                r["default_params_obj"] = json.loads(r["default_params"])
            except Exception:
                r["default_params_obj"] = {}
        return rows

    @staticmethod
    def get_by_lesson(lesson_id: int) -> dict:
        row = BaseRepository.fetch_one(
            """
            SELECT s.*, l.title AS lesson_title, l.content_md, t.title AS topic_title, sub.code AS subject_code
            FROM simulations s
            JOIN lessons l ON l.lesson_id = s.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            WHERE s.lesson_id = ?
            """,
            (lesson_id,),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Bài học này chưa được cấu hình phòng mô phỏng.")
        try:
            row["default_params_obj"] = json.loads(row["default_params"])
        except Exception:
            row["default_params_obj"] = {}
        return row

    @staticmethod
    def upsert_simulation(lesson_id: int, payload: SimulationUpdate, actor: dict) -> dict:
        if not BaseRepository.fetch_one("SELECT lesson_id FROM lessons WHERE lesson_id = ?", (lesson_id,)):
            raise HTTPException(status_code=404, detail="Không tìm thấy bài học.")
        clean_title = sanitize_text(payload.title)
        clean_guide = sanitize_text(payload.guide_text)
        params_str = json.dumps(payload.default_params, ensure_ascii=False)
        existing = BaseRepository.fetch_one("SELECT sim_id FROM simulations WHERE lesson_id = ?", (lesson_id,))
        if existing:
            BaseRepository.execute(
                "UPDATE simulations SET sim_type = ?, title = ?, default_params = ?, guide_text = ? WHERE sim_id = ?",
                (payload.sim_type, clean_title, params_str, clean_guide, existing["sim_id"]),
            )
            sim_id = existing["sim_id"]
        else:
            res = BaseRepository.execute(
                "INSERT INTO simulations (lesson_id, sim_type, title, default_params, guide_text) VALUES (?, ?, ?, ?, ?)",
                (lesson_id, payload.sim_type, clean_title, params_str, clean_guide),
            )
            sim_id = res["lastrowid"]

        BaseRepository.log_audit(
            actor["user_id"], "CONFIG_SIMULATION", "simulations", sim_id,
            f"Cấu hình phòng mô phỏng ({payload.sim_type}) cho bài học #{lesson_id}",
        )
        return SimulationService.get_by_lesson(lesson_id)

    @staticmethod
    def _validate_boundary_params(sim_type: str, default_params: dict, incoming: dict) -> None:
        """Kiểm tra giá trị biên (Boundary Value Analysis - BVA) cho các tham số số học."""
        for key, cfg in default_params.items():
            if isinstance(cfg, dict) and "min" in cfg and "max" in cfg and key in incoming:
                try:
                    val = float(incoming[key])
                except (TypeError, ValueError):
                    raise HTTPException(status_code=400, detail=f"Tham số '{key}' phải là giá trị số hợp lệ.")
                if val < float(cfg["min"]) or val > float(cfg["max"]):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Vi phạm giá trị biên (BVA): Tham số '{key}'={val} nằm ngoài khoảng [{cfg['min']}, {cfg['max']}].",
                    )

    @staticmethod
    def log_interaction(payload: SimInteractionCreate, current_user: dict) -> dict:
        sim = BaseRepository.fetch_one("SELECT * FROM simulations WHERE sim_id = ?", (payload.sim_id,))
        if not sim:
            raise HTTPException(status_code=404, detail="Không tìm thấy phòng mô phỏng.")
        try:
            default_cfg = json.loads(sim["default_params"])
        except Exception:
            default_cfg = {}

        SimulationService._validate_boundary_params(sim["sim_type"], default_cfg, payload.params)

        res = BaseRepository.execute(
            """
            INSERT INTO sim_interactions (user_id, sim_id, params_json, result_metrics, duration_sec)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                current_user["user_id"],
                payload.sim_id,
                json.dumps(payload.params, ensure_ascii=False),
                json.dumps(payload.result_metrics, ensure_ascii=False),
                payload.duration_sec,
            ),
        )
        BaseRepository.log_audit(
            current_user["user_id"], "SIM_PRACTICE", "sim_interactions", res["lastrowid"],
            f"{current_user['username']} thực hành mô phỏng #{payload.sim_id} ({sim['sim_type']})",
        )
        return BaseRepository.fetch_one(
            "SELECT * FROM sim_interactions WHERE interaction_id = ?", (res["lastrowid"],)
        )

    @staticmethod
    def list_my_interactions(user_id: int, sim_id: int | None = None) -> list[dict]:
        sql = """
            SELECT si.*, s.title AS sim_title, s.sim_type
            FROM sim_interactions si
            JOIN simulations s ON s.sim_id = si.sim_id
            WHERE si.user_id = ?
        """
        params: list = [user_id]
        if sim_id:
            sql += " AND si.sim_id = ?"
            params.append(sim_id)
        sql += " ORDER BY si.interaction_id DESC LIMIT 20"
        return BaseRepository.fetch_all(sql, tuple(params))
