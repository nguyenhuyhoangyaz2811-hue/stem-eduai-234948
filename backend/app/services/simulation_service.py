import json
import math
from typing import Optional
from fastapi import HTTPException
from app.core.sanitizer import sanitize_optional, sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.quiz import SimInteractionCreate, SimulationUpdate

VALID_SUBJECT_CODES = {"SCI", "TECH", "ENG", "MATH"}
ENUM_PARAM_PAIRS = (
    ("gates", "gate"),
    ("algorithms", "algorithm"),
    ("circuit_modes", "circuit_mode"),
    ("op_modes", "op_mode"),
    ("genotypes", "parent1_geno"),
    ("genotypes", "parent2_geno"),
    ("indicators", "indicator"),
    ("mutation_bases", "mutation_base"),
)


def _attach_default_params(row: dict) -> dict:
    try:
        row["default_params_obj"] = json.loads(row["default_params"])
    except Exception:
        row["default_params_obj"] = {}
    return row


class SimulationService:
    @staticmethod
    def list_simulations(
        subject_code: Optional[str] = None,
        discipline_code: Optional[str] = None,
        education_level: Optional[str] = None,
        q: Optional[str] = None,
    ) -> list[dict]:
        sql = """
            SELECT s.*, l.title AS lesson_title, t.title AS topic_title,
                   t.grade_level, sub.code AS subject_code, sub.name AS subject_name,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.name, sub.name) AS discipline_name,
                   COALESCE(d.accent_color, sub.accent_color) AS discipline_color
            FROM simulations s
            JOIN lessons l ON l.lesson_id = s.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE 1 = 1
        """
        params: list = []
        if subject_code:
            code_clean = subject_code.strip().upper()
            if code_clean in VALID_SUBJECT_CODES:
                sql += " AND sub.code = ?"
                params.append(code_clean)
        if discipline_code and discipline_code.strip():
            sql += " AND d.code = ?"
            params.append(discipline_code.strip().upper())
        if education_level and education_level.strip():
            edu = education_level.strip().upper()
            if edu == "THCS":
                sql += " AND t.grade_level BETWEEN 6 AND 9"
            elif edu == "THPT":
                sql += " AND t.grade_level BETWEEN 10 AND 12"
        if q and q.strip():
            like_val = f"%{q.strip().lower()}%"
            sql += (
                " AND (PY_LOWER(s.title) LIKE ? OR PY_LOWER(l.title) LIKE ? "
                "OR PY_LOWER(t.title) LIKE ? OR PY_LOWER(COALESCE(s.guide_text, '')) LIKE ? "
                "OR PY_LOWER(COALESCE(d.name, '')) LIKE ?)"
            )
            params.extend([like_val, like_val, like_val, like_val, like_val])
        sql += " ORDER BY s.sim_id ASC"

        rows = BaseRepository.fetch_all(sql, tuple(params))
        return [_attach_default_params(r) for r in rows]

    @staticmethod
    def get_by_id(sim_id: int) -> dict:
        row = BaseRepository.fetch_one(
            """
            SELECT s.*, l.title AS lesson_title, l.content_md, t.title AS topic_title,
                   t.grade_level, sub.code AS subject_code, sub.name AS subject_name,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.name, sub.name) AS discipline_name,
                   COALESCE(d.accent_color, sub.accent_color) AS discipline_color
            FROM simulations s
            JOIN lessons l ON l.lesson_id = s.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE s.sim_id = ?
            """,
            (sim_id,),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy phòng mô phỏng theo mã yêu cầu.")
        return _attach_default_params(row)

    @staticmethod
    def get_by_lesson(lesson_id: int) -> dict:
        row = BaseRepository.fetch_one(
            """
            SELECT s.*, l.title AS lesson_title, l.content_md, t.title AS topic_title,
                   t.grade_level, sub.code AS subject_code, sub.name AS subject_name,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.name, sub.name) AS discipline_name,
                   COALESCE(d.accent_color, sub.accent_color) AS discipline_color
            FROM simulations s
            JOIN lessons l ON l.lesson_id = s.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE s.lesson_id = ?
            """,
            (lesson_id,),
        )
        if not row:
            linked = BaseRepository.fetch_one(
                "SELECT linked_sim_id FROM lessons WHERE lesson_id = ? AND linked_sim_id IS NOT NULL",
                (lesson_id,),
            )
            if linked:
                return SimulationService.get_by_id(int(linked["linked_sim_id"]))
            raise HTTPException(status_code=404, detail="Bài học này chưa được cấu hình phòng mô phỏng.")
        return _attach_default_params(row)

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
        """Kiểm tra giá trị biên (BVA) số học, điều kiện vật lý đặc biệt và tập giá trị enum cho 12 mô phỏng."""
        for key, cfg in default_params.items():
            if isinstance(cfg, dict) and "min" in cfg and "max" in cfg and key in incoming:
                try:
                    val = float(incoming[key])
                except (TypeError, ValueError):
                    raise HTTPException(status_code=400, detail=f"Tham số '{key}' phải là giá trị số hợp lệ.")
                if not math.isfinite(val):
                    raise HTTPException(status_code=400, detail=f"Tham số '{key}' không được là NaN hoặc vô cực.")
                if val < float(cfg["min"]) or val > float(cfg["max"]):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Vi phạm giá trị biên (BVA): Tham số '{key}'={val} nằm ngoài khoảng [{cfg['min']}, {cfg['max']}].",
                    )

        # Ràng buộc vật lý quang hình: tiêu cự thấu kính f phải khác 0 (f > 0 hội tụ, f < 0 phân kỳ)
        if sim_type == "OPTICS_LENS" and "focal_cm" in incoming:
            try:
                focal = float(incoming["focal_cm"])
            except (TypeError, ValueError):
                raise HTTPException(status_code=400, detail="Tham số 'focal_cm' phải là giá trị số hợp lệ.")
            if abs(focal) < 1e-6:
                raise HTTPException(
                    status_code=400,
                    detail="Vi phạm giá trị biên (BVA): Tiêu cự 'focal_cm' phải khác 0 (f > 0 hội tụ, f < 0 phân kỳ).",
                )

        # Kiểm tra tập giá trị rời rạc (enum) cho cổng logic, thuật toán, chế độ mạch, phép toán vectơ
        for list_key, val_key in ENUM_PARAM_PAIRS:
            allowed = default_params.get(list_key)
            if isinstance(allowed, list) and val_key in incoming:
                allowed_upper = {str(item).upper() for item in allowed}
                if str(incoming[val_key]).upper() not in allowed_upper:
                    raise HTTPException(
                        status_code=400,
                        detail=f"Vi phạm tập giá trị cho phép: Tham số '{val_key}'='{incoming[val_key]}' không thuộc {allowed}.",
                    )

        # Kiểm tra bit nhị phân cho mạch cổng logic
        if sim_type == "LOGIC_CIRCUIT":
            for bit_key in ("input_a", "input_b"):
                if bit_key in incoming and incoming[bit_key] not in (0, 1, False, True):
                    raise HTTPException(
                        status_code=400,
                        detail=f"Vi phạm giá trị biên (BVA): Ngõ vào '{bit_key}' chỉ nhận giá trị nhị phân 0 hoặc 1.",
                    )

        # Kiểm tra chuỗi bazơ nitơ ATGC (dài 12..24) cho mô phỏng phiên mã DNA
        if sim_type == "DNA_TRANSCRIPTION" and "dna_template" in incoming:
            seq = str(incoming["dna_template"] or "").strip().upper()
            if len(seq) < 12 or len(seq) > 24 or any(ch not in "ATGC" for ch in seq):
                raise HTTPException(
                    status_code=400,
                    detail="Vi phạm giá trị biên (BVA): Mạch gốc DNA 'dna_template' phải dài từ 12 đến 24 ký tự và chỉ gồm 4 bazơ A, T, G, C.",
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

        clean_hypothesis = sanitize_optional(payload.hypothesis)
        clean_conclusion = sanitize_optional(payload.conclusion)

        res = BaseRepository.execute(
            """
            INSERT INTO sim_interactions (user_id, sim_id, params_json, result_metrics, duration_sec, hypothesis, conclusion)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                current_user["user_id"],
                payload.sim_id,
                json.dumps(payload.params, ensure_ascii=False),
                json.dumps(payload.result_metrics, ensure_ascii=False),
                payload.duration_sec,
                clean_hypothesis,
                clean_conclusion,
            ),
        )
        BaseRepository.log_audit(
            current_user["user_id"], "SIM_PRACTICE", "sim_interactions", res["lastrowid"],
            f"{current_user['username']} thực hành mô phỏng #{payload.sim_id} ({sim['sim_type']})",
        )
        from app.services.gamification_service import GamificationService, XP_REWARDS

        GamificationService.award_xp(
            user_id=current_user["user_id"],
            event_type="SIM_LAB",
            xp_amount=XP_REWARDS["SIM_LAB"],
            description=f"Thực hành phòng thí nghiệm: {sim['title']}",
            reference_key=f"sim:{payload.sim_id}",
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
        sql += " ORDER BY si.interaction_id DESC LIMIT 25"
        return BaseRepository.fetch_all(sql, tuple(params))
