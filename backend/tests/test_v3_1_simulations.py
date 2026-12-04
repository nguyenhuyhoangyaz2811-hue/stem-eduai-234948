"""
Bộ kiểm thử tự động toàn diện STEM-EduAI V3.1 (test_v3_1_simulations.py — 22 Test Case):
- Xác nhận Migration v3.1.0_twelve_simulations bằng Table Recreation an toàn, idempotent, PRAGMA foreign_key_check sạch.
- Kiểm chứng đủ 12 phòng mô phỏng cân đối 3 SCI – 3 TECH – 3 ENG – 3 MATH và bảo toàn sim_id 1..4.
- Kiểm chứng lọc phân môn (?subject_code=), tìm kiếm Unicode (?q=) và endpoint mới GET /api/simulations/{sim_id}.
- Kiểm chứng chặt chẽ BVA hai lớp (giá trị hợp lệ 201 & vượt biên/enum sai/focal_cm=0 trả 400) cho toàn bộ mô phỏng mới.
- Kiểm chứng chống XSS trên hypothesis/conclusion, RBAC khi cấu hình sim_type mới và /api/health/deep.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path
from typing import Dict, Tuple

import pytest
from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core import config as core_config  # noqa: E402
from app.core import database as core_database  # noqa: E402
from app.main import app  # noqa: E402

EXPECTED_12_TYPES = {
    "PROJECTILE_MOTION",
    "CHEM_REACTION",
    "PENDULUM_ENERGY",
    "BINARY_SEARCH",
    "SORTING_ALGO",
    "PATHFINDING_GRID",
    "LOGIC_CIRCUIT",
    "OHM_CIRCUIT",
    "OPTICS_LENS",
    "GRAPH_FUNCTION",
    "TRIG_UNIT_CIRCLE",
    "VECTOR_2D",
}


@pytest.fixture(scope="module")
def v31_env() -> Tuple[TestClient, Dict[str, str], Dict[str, dict]]:
    orig_db = core_database.DB_FILE
    orig_groq = core_config.settings.GROQ_API_KEY
    tmp_dir = tempfile.TemporaryDirectory(prefix="stem_eduai_v31_")
    temp_db = Path(tmp_dir.name) / "test_stem_eduai_v31.db"

    core_database.DB_FILE = temp_db
    core_config.settings.GROQ_API_KEY = ""
    core_database.init_sqlite_db()
    # Chạy lần 2 kiểm chứng idempotent
    core_database.init_sqlite_db()

    with TestClient(app) as client:
        tokens: Dict[str, str] = {}
        for key, username in [
            ("student", "hs_nhu"),
            ("teacher", "gv_phuc"),
            ("admin", "admin_hoang"),
        ]:
            res = client.post("/api/auth/login", json={"identifier": username, "password": "123456"})
            assert res.status_code == 200
            tokens[key] = res.json()["access_token"]

        sims = client.get("/api/simulations").json()
        sim_by_type = {s["sim_type"]: s for s in sims}
        yield client, tokens, sim_by_type

    core_database.DB_FILE = orig_db
    core_config.settings.GROQ_API_KEY = orig_groq
    tmp_dir.cleanup()


def _hdr(token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_v31_01_twelve_simulations_seeded_and_balanced(v31_env):
    client, _, _ = v31_env
    res = client.get("/api/simulations")
    assert res.status_code == 200
    sims = res.json()
    assert len(sims) == 12
    assert {s["sim_type"] for s in sims} == EXPECTED_12_TYPES

    counts = {"SCI": 0, "TECH": 0, "ENG": 0, "MATH": 0}
    for s in sims:
        counts[s["subject_code"]] += 1
        assert isinstance(s["default_params_obj"], dict)
        assert s["grade_level"] in range(6, 13)
    assert counts == {"SCI": 3, "TECH": 3, "ENG": 3, "MATH": 3}


def test_v31_02_preserve_legacy_sim_ids_1_to_4(v31_env):
    client, _, _ = v31_env
    sims = {s["sim_id"]: s for s in client.get("/api/simulations").json()}
    assert sims[1]["sim_type"] == "PROJECTILE_MOTION" and sims[1]["lesson_id"] == 1
    assert sims[2]["sim_type"] == "CHEM_REACTION" and sims[2]["lesson_id"] == 2
    assert sims[3]["sim_type"] == "LOGIC_CIRCUIT" and sims[3]["lesson_id"] == 3
    assert sims[4]["sim_type"] == "GRAPH_FUNCTION" and sims[4]["lesson_id"] == 4


def test_v31_03_filter_simulations_by_subject_code(v31_env):
    client, _, _ = v31_env
    for code in ("SCI", "TECH", "ENG", "MATH"):
        res = client.get(f"/api/simulations?subject_code={code}")
        assert res.status_code == 200
        rows = res.json()
        assert len(rows) == 3
        assert all(r["subject_code"] == code for r in rows)


def test_v31_04_search_simulations_by_unicode_keyword(v31_env):
    client, _, _ = v31_env
    for keyword, expected_type in [
        ("thấu kính", "OPTICS_LENS"),
        ("nhị phân", "BINARY_SEARCH"),
        ("vectơ", "VECTOR_2D"),
        ("con lắc", "PENDULUM_ENERGY"),
    ]:
        res = client.get("/api/simulations", params={"q": keyword})
        assert res.status_code == 200
        types = [r["sim_type"] for r in res.json()]
        assert expected_type in types


def test_v31_05_get_simulation_by_id_valid_and_404(v31_env):
    client, _, sim_by_type = v31_env
    optics_id = sim_by_type["OPTICS_LENS"]["sim_id"]
    res = client.get(f"/api/simulations/{optics_id}")
    assert res.status_code == 200
    body = res.json()
    assert body["sim_type"] == "OPTICS_LENS"
    assert body["subject_code"] == "ENG"
    assert "focal_cm" in body["default_params_obj"]

    missing = client.get("/api/simulations/99999")
    assert missing.status_code == 404


def test_v31_06_three_new_5e_lessons_have_engage_and_concept_check(v31_env):
    client, tokens, sim_by_type = v31_env
    for stype in ("PATHFINDING_GRID", "OPTICS_LENS", "VECTOR_2D"):
        lid = sim_by_type[stype]["lesson_id"]
        res = client.get(f"/api/lessons/{lid}/workspace", headers=_hdr(tokens["student"]))
        assert res.status_code == 200
        workspace = res.json()
        lesson = workspace["lesson"]
        assert lesson["status"] == "PUBLISHED"
        assert len(lesson["engage_prompt"] or "") > 30
        assert isinstance(lesson["concept_check"], dict)
        assert len(lesson["concept_check"]["options"]) >= 3


def test_v31_07_pendulum_energy_valid_interaction(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["PENDULUM_ENERGY"]["sim_id"]
    res = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"length_m": 1.0, "angle_deg": 35, "gravity": 9.8, "mass_kg": 1.5, "damping": 0.0},
            "result_metrics": {"period_s": 2.01, "total_energy_j": 2.66},
            "duration_sec": 30,
        },
    )
    assert res.status_code == 201


def test_v31_08_pendulum_energy_bva_rejects_out_of_range(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["PENDULUM_ENERGY"]["sim_id"]
    res = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"length_m": 12.0, "angle_deg": 35, "gravity": 9.8, "mass_kg": 1.0, "damping": 0.0},
            "result_metrics": {},
            "duration_sec": 10,
        },
    )
    assert res.status_code == 400
    assert "BVA" in res.json()["detail"]


def test_v31_09_chem_reaction_catalyst_bva(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["CHEM_REACTION"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"temp_c": 40, "conc_m": 2.5, "catalyst": 1},
            "result_metrics": {"rate_rel": 16.9, "effective_collisions_pct": 82.0},
            "duration_sec": 25,
        },
    )
    assert ok.status_code == 201

    bad = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"temp_c": 40, "conc_m": 2.5, "catalyst": 5},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad.status_code == 400


def test_v31_10_binary_search_valid_and_bva_fail(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["BINARY_SEARCH"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"array_size": 25, "target": 60},
            "result_metrics": {"steps_taken": 4, "max_steps_log2": 5},
            "duration_sec": 20,
        },
    )
    assert ok.status_code == 201

    bad = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"array_size": 100, "target": 60},
            "result_metrics": {},
            "duration_sec": 10,
        },
    )
    assert bad.status_code == 400


def test_v31_11_sorting_algo_valid_and_enum_bva_fail(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["SORTING_ALGO"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"array_size": 14, "speed": 6, "algorithm": "SELECTION"},
            "result_metrics": {"comparisons": 91, "swaps": 11},
            "duration_sec": 35,
        },
    )
    assert ok.status_code == 201

    bad = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"array_size": 14, "speed": 6, "algorithm": "BOGOSORT"},
            "result_metrics": {},
            "duration_sec": 10,
        },
    )
    assert bad.status_code == 400


def test_v31_12_pathfinding_grid_valid_and_enum_bva_fail(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["PATHFINDING_GRID"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"grid_cols": 16, "grid_rows": 10, "algorithm": "DIJKSTRA"},
            "result_metrics": {"visited_count": 78, "path_length": 19},
            "duration_sec": 45,
        },
    )
    assert ok.status_code == 201

    bad_algo = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"grid_cols": 16, "grid_rows": 10, "algorithm": "INVALID"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_algo.status_code == 400

    bad_cols = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"grid_cols": 80, "grid_rows": 10, "algorithm": "BFS"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_cols.status_code == 400


def test_v31_13_logic_circuit_extended_nand_nor_and_bva(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["LOGIC_CIRCUIT"]["sim_id"]
    for gate in ("NAND", "NOR"):
        ok = client.post(
            "/api/simulations/interactions",
            headers=_hdr(tokens["student"]),
            json={
                "sim_id": sid,
                "params": {"gate": gate, "input_a": 1, "input_b": 1},
                "result_metrics": {"led_output": 0},
                "duration_sec": 12,
            },
        )
        assert ok.status_code == 201

    bad_gate = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"gate": "XNOR_UNSUPPORTED", "input_a": 1, "input_b": 0},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_gate.status_code == 400

    bad_bit = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"gate": "AND", "input_a": 3, "input_b": 0},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_bit.status_code == 400


def test_v31_14_ohm_circuit_valid_and_bva_fail(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["OHM_CIRCUIT"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"voltage_v": 12, "r1_ohm": 100, "r2_ohm": 100, "circuit_mode": "SERIES"},
            "result_metrics": {"r_eq_ohm": 200, "current_ma": 60, "u2_v": 6.0},
            "duration_sec": 22,
        },
    )
    assert ok.status_code == 201

    bad_v = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"voltage_v": 100, "r1_ohm": 100, "r2_ohm": 100, "circuit_mode": "SERIES"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_v.status_code == 400

    bad_mode = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"voltage_v": 12, "r1_ohm": 100, "r2_ohm": 100, "circuit_mode": "BRIDGE"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_mode.status_code == 400


def test_v31_15_optics_lens_valid_converging_and_diverging(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["OPTICS_LENS"]["sim_id"]
    for f_val in (12, -15):
        res = client.post(
            "/api/simulations/interactions",
            headers=_hdr(tokens["student"]),
            json={
                "sim_id": sid,
                "params": {"focal_cm": f_val, "object_dist_cm": 24, "object_height_cm": 5},
                "result_metrics": {"d_prime_cm": 24 if f_val > 0 else -9.23},
                "duration_sec": 20,
            },
        )
        assert res.status_code == 201


def test_v31_16_optics_lens_bva_rejects_zero_focal_cm(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["OPTICS_LENS"]["sim_id"]
    res = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"focal_cm": 0, "object_dist_cm": 24, "object_height_cm": 5},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert res.status_code == 400
    assert "focal_cm" in res.json()["detail"]


def test_v31_17_trig_unit_circle_valid_and_bva_fail(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["TRIG_UNIT_CIRCLE"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"angle_deg": 90, "amplitude": 1.5, "omega": 2.0},
            "result_metrics": {"sin_val": 1.0, "cos_val": 0.0, "tan_val": "Không xác định"},
            "duration_sec": 18,
        },
    )
    assert ok.status_code == 201

    bad = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"angle_deg": 540, "amplitude": 1.0, "omega": 1.0},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad.status_code == 400


def test_v31_18_vector_2d_valid_and_bva_fail(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["VECTOR_2D"]["sim_id"]
    ok = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"ax": 3, "ay": 4, "bx": -4, "by": 3, "op_mode": "ADD"},
            "result_metrics": {"dot_product": 0, "angle_deg": 90.0},
            "duration_sec": 15,
        },
    )
    assert ok.status_code == 201

    bad_coord = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"ax": 20, "ay": 4, "bx": 1, "by": 2, "op_mode": "ADD"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_coord.status_code == 400

    bad_op = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"ax": 3, "ay": 4, "bx": 1, "by": 2, "op_mode": "CROSS"},
            "result_metrics": {},
            "duration_sec": 5,
        },
    )
    assert bad_op.status_code == 400


def test_v31_19_xss_sanitized_in_hypothesis_and_conclusion(v31_env):
    client, tokens, sim_by_type = v31_env
    sid = sim_by_type["VECTOR_2D"]["sim_id"]
    res = client.post(
        "/api/simulations/interactions",
        headers=_hdr(tokens["student"]),
        json={
            "sim_id": sid,
            "params": {"ax": 2, "ay": 0, "bx": 0, "by": 2, "op_mode": "ADD"},
            "result_metrics": {"dot_product": 0},
            "duration_sec": 12,
            "hypothesis": "<script>alert('xss')</script>Tích vô hướng bằng 0 khi vuông góc",
            "conclusion": "<img src=x onerror=alert(2)>Đúng như giả thuyết ban đầu",
        },
    )
    assert res.status_code == 201
    saved = res.json()
    assert "<script" not in (saved["hypothesis"] or "").lower()
    assert "onerror=" not in (saved["conclusion"] or "").lower()
    assert "vuông góc" in (saved["hypothesis"] or "")


def test_v31_20_teacher_can_upsert_new_sim_type_and_student_forbidden(v31_env):
    client, tokens, sim_by_type = v31_env
    vec_sim = sim_by_type["VECTOR_2D"]
    lid = vec_sim["lesson_id"]

    # Học sinh bị chặn 403
    forbid = client.put(
        f"/api/simulations/by-lesson/{lid}",
        headers=_hdr(tokens["student"]),
        json={
            "sim_type": "VECTOR_2D",
            "title": "Học sinh không được sửa",
            "default_params": vec_sim["default_params_obj"],
        },
    )
    assert forbid.status_code == 403

    # Giáo viên được phép cập nhật cấu hình sim_type mới
    ok = client.put(
        f"/api/simulations/by-lesson/{lid}",
        headers=_hdr(tokens["teacher"]),
        json={
            "sim_type": "VECTOR_2D",
            "title": vec_sim["title"],
            "default_params": vec_sim["default_params_obj"],
            "guide_text": vec_sim["guide_text"],
        },
    )
    assert ok.status_code == 200
    assert ok.json()["sim_type"] == "VECTOR_2D"


def test_v31_21_migration_v3_1_idempotent_and_foreign_key_check_clean(v31_env):
    _ = v31_env
    core_database.init_sqlite_db()
    conn = core_database.get_db_connection()
    try:
        fk_issues = conn.execute("PRAGMA foreign_key_check;").fetchall()
        assert fk_issues == []
        sim_count = conn.execute("SELECT COUNT(*) AS cnt FROM simulations").fetchone()["cnt"]
        assert sim_count == 12
        versions = [
            r["version"]
            for r in conn.execute("SELECT version FROM schema_migrations ORDER BY version ASC").fetchall()
        ]
        assert "v3.1.0_twelve_simulations" in versions
    finally:
        conn.close()


def test_v31_22_deep_health_reports_v3_1_migration(v31_env):
    client, _, _ = v31_env
    res = client.get("/api/health/deep")
    assert res.status_code == 200
    body = res.json()
    assert body["db_integrity"] == "ok"
    assert body["migrations_applied"] >= 4
    assert "v3.1.0_twelve_simulations" in body["migration_versions"]
