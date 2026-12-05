"""
Dịch vụ Gamification, 8 Môn học Chuyên sâu, Cây Lộ trình Kỹ năng & Đấu trường Daily STEM Sprint (V4.0).
Bảo đảm 100% Parameterized Query, minh bạch điểm XP, mở khóa 10 huy hiệu khoa học từ dữ liệu SQLite thực tế.
"""

from __future__ import annotations

import hashlib
import json
import random
from datetime import date
from typing import Optional

from fastapi import HTTPException

from app.core.grading import answer_display, correct_answer_display, grade_answer
from app.repositories.base_repo import BaseRepository
from app.schemas.platform import DailySprintSubmitRequest

ACADEMIC_LEVELS = [
    (0, 1, "Tập sự STEM"),
    (120, 2, "Nhà Quan sát"),
    (280, 3, "Kỹ thuật viên Trẻ"),
    (500, 4, "Nhà Thí nghiệm"),
    (800, 5, "Học giả STEM"),
    (1200, 6, "Tiến sĩ Tương lai"),
]

XP_REWARDS = {
    "LESSON_COMPLETE": 30,
    "SIM_LAB": 25,
    "DAILY_SPRINT": 50,
    "QUIZ_HIGH_SCORE": 40,
    "SM2_REVIEW": 10,
}


def compute_level_info(total_xp: int) -> dict:
    xp = max(0, int(total_xp or 0))
    current = ACADEMIC_LEVELS[0]
    next_threshold = ACADEMIC_LEVELS[1][0]
    for idx, entry in enumerate(ACADEMIC_LEVELS):
        if xp >= entry[0]:
            current = entry
            next_threshold = (
                ACADEMIC_LEVELS[idx + 1][0]
                if idx + 1 < len(ACADEMIC_LEVELS)
                else entry[0] + 400
            )
    span = max(1, next_threshold - current[0])
    pct = min(100, int(round(((xp - current[0]) / span) * 100)))
    return {
        "level_num": current[1],
        "level_title": current[2],
        "current_level_xp": current[0],
        "next_level_xp": next_threshold,
        "progress_pct": pct,
    }


class GamificationService:
    # =========================================================================
    # 1. DANH MỤC 8 MÔN HỌC CHUYÊN SÂU (disciplines)
    # =========================================================================
    @staticmethod
    def list_disciplines() -> list[dict]:
        return BaseRepository.fetch_all(
            """
            SELECT d.discipline_id, d.subject_id, d.code, d.name, d.short_desc,
                   d.accent_color, d.grade_range,
                   s.code AS subject_code, s.name AS subject_name,
                   (SELECT COUNT(*) FROM topics t WHERE t.discipline_id = d.discipline_id) AS topic_count,
                   (SELECT COUNT(*) FROM lessons l
                    JOIN topics t ON t.topic_id = l.topic_id
                    WHERE t.discipline_id = d.discipline_id AND l.status = 'PUBLISHED') AS lesson_count,
                   (SELECT COUNT(*) FROM simulations sim
                    JOIN lessons l ON l.lesson_id = sim.lesson_id
                    JOIN topics t ON t.topic_id = l.topic_id
                    WHERE t.discipline_id = d.discipline_id) AS sim_count
            FROM disciplines d
            JOIN stem_subjects s ON s.subject_id = d.subject_id
            ORDER BY d.discipline_id ASC
            """
        )

    # =========================================================================
    # 2. GHI NHẬN ĐIỂM XP MINH BẠCH (idempotent theo reference_key)
    # =========================================================================
    @staticmethod
    def award_xp(
        user_id: int,
        event_type: str,
        xp_amount: int,
        description: str,
        reference_key: Optional[str] = None,
    ) -> int:
        if xp_amount <= 0:
            return 0
        if reference_key:
            exists = BaseRepository.fetch_one(
                "SELECT event_id FROM xp_events WHERE user_id = ? AND event_type = ? AND reference_key = ?",
                (user_id, event_type, reference_key),
            )
            if exists:
                return 0
        BaseRepository.execute(
            """
            INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description)
            VALUES (?, ?, ?, ?, ?)
            """,
            (user_id, event_type, int(xp_amount), reference_key, description),
        )
        return int(xp_amount)

    @staticmethod
    def get_total_xp(user_id: int) -> int:
        row = BaseRepository.fetch_one(
            "SELECT COALESCE(SUM(xp_amount), 0) AS total_xp FROM xp_events WHERE user_id = ?",
            (user_id,),
        )
        return int((row or {}).get("total_xp") or 0)

    # =========================================================================
    # 3. CÂY LỘ TRÌNH KỸ NĂNG (INTERACTIVE SKILL MAP)
    # =========================================================================
    @staticmethod
    def get_learning_path(current_user: dict, discipline_code: Optional[str] = None) -> dict:
        uid = current_user["user_id"]
        disciplines = GamificationService.list_disciplines()
        selected_code = (discipline_code or "").strip().upper() or None

        params: list = [uid, uid, uid]
        where_extra = ""
        if selected_code:
            where_extra = " AND d.code = ?"
            params.append(selected_code)
        # Khối lớp học sinh đang chọn: bài sát khối nhất của mỗi môn được xếp trước (trạm gợi ý đầu tiên)
        profile_grade = int(current_user.get("grade_level") or 10)
        params.append(profile_grade)

        rows = BaseRepository.fetch_all(
            f"""
            SELECT l.lesson_id, l.title AS lesson_title, l.duration_min,
                   t.topic_id, t.title AS topic_title, t.grade_level, t.difficulty, t.learning_goal,
                   d.discipline_id, d.code AS discipline_code, d.name AS discipline_name,
                   d.accent_color AS discipline_color,
                   s.code AS subject_code,
                   COALESCE((SELECT lp.is_completed FROM lesson_progress lp
                             WHERE lp.user_id = ? AND lp.lesson_id = l.lesson_id), 0) AS is_completed,
                   (SELECT sim.sim_id FROM simulations sim WHERE sim.lesson_id = l.lesson_id LIMIT 1) AS sim_id,
                   (SELECT sim.title FROM simulations sim WHERE sim.lesson_id = l.lesson_id LIMIT 1) AS sim_title,
                   (SELECT sim.sim_type FROM simulations sim WHERE sim.lesson_id = l.lesson_id LIMIT 1) AS sim_type,
                   (SELECT COUNT(*) FROM sim_interactions si
                    JOIN simulations sim2 ON sim2.sim_id = si.sim_id
                    WHERE si.user_id = ? AND sim2.lesson_id = l.lesson_id) AS sim_done_count,
                   (SELECT q.quiz_id FROM quizzes q WHERE q.lesson_id = l.lesson_id AND q.is_active = 1 LIMIT 1) AS quiz_id,
                   (SELECT MAX(qs.score) FROM quiz_submissions qs
                    JOIN quizzes q2 ON q2.quiz_id = qs.quiz_id
                    WHERE qs.user_id = ? AND q2.lesson_id = l.lesson_id) AS best_quiz_score
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            WHERE l.status = 'PUBLISHED' {where_extra}
            ORDER BY COALESCE(d.discipline_id, 99) ASC, ABS(t.grade_level - ?) ASC, t.grade_level ASC, l.lesson_id ASC
            """,
            tuple(params),
        )

        # Xác định trạng thái 3 mức: COMPLETED, RECOMMENDED (trạm chưa xong đầu tiên), LOCKED/UPCOMING
        recommended_assigned = False
        nodes = []
        completed_count = 0
        for idx, r in enumerate(rows):
            done = bool(r["is_completed"]) or (r["best_quiz_score"] is not None and float(r["best_quiz_score"]) >= 5.0)
            if done:
                completed_count += 1
                status = "COMPLETED"
            elif not recommended_assigned:
                status = "RECOMMENDED"
                recommended_assigned = True
            else:
                status = "UPCOMING"

            nodes.append({
                "order": idx + 1,
                "lesson_id": r["lesson_id"],
                "lesson_title": r["lesson_title"],
                "topic_title": r["topic_title"],
                "learning_goal": r["learning_goal"] or "",
                "grade_level": r["grade_level"],
                "is_current_grade": int(r["grade_level"] or 0) == profile_grade,
                "difficulty": r["difficulty"],
                "duration_min": r["duration_min"],
                "discipline_code": r["discipline_code"] or "PHYSICS",
                "discipline_name": r["discipline_name"] or "Khoa học STEM",
                "discipline_color": r["discipline_color"] or "#0284C7",
                "subject_code": r["subject_code"],
                "status": status,
                "is_completed": bool(r["is_completed"]),
                "sim_id": r["sim_id"],
                "sim_title": r["sim_title"],
                "sim_type": r["sim_type"],
                "sim_practiced": int(r["sim_done_count"] or 0) > 0,
                "quiz_id": r["quiz_id"],
                "best_quiz_score": r["best_quiz_score"],
            })

        # Tính tiến độ riêng cho từng môn trong 8 môn
        disc_progress_rows = BaseRepository.fetch_all(
            """
            SELECT d.code,
                   COUNT(DISTINCT l.lesson_id) AS total_lessons,
                   COUNT(DISTINCT CASE WHEN lp.is_completed = 1 THEN l.lesson_id END) AS done_lessons
            FROM disciplines d
            LEFT JOIN topics t ON t.discipline_id = d.discipline_id
            LEFT JOIN lessons l ON l.topic_id = t.topic_id AND l.status = 'PUBLISHED'
            LEFT JOIN lesson_progress lp ON lp.lesson_id = l.lesson_id AND lp.user_id = ?
            GROUP BY d.code
            """,
            (uid,),
        )
        prog_map = {r["code"]: r for r in disc_progress_rows}
        enriched_disciplines = []
        for d in disciplines:
            p = prog_map.get(d["code"], {})
            tot = int(p.get("total_lessons") or d["lesson_count"] or 0)
            dn = int(p.get("done_lessons") or 0)
            enriched_disciplines.append({
                **d,
                "completed_lessons": dn,
                "progress_pct": int(round((dn / tot) * 100)) if tot > 0 else 0,
            })

        return {
            "selected_discipline": selected_code,
            "profile_grade": profile_grade,
            "completed_count": completed_count,
            "total_count": len(nodes),
            "completion_pct": int(round((completed_count / len(nodes)) * 100)) if nodes else 0,
            "disciplines": enriched_disciplines,
            "nodes": nodes,
        }

    # =========================================================================
    # 4. 10 HUY HIỆU KHOA HỌC, XP & BẢNG XẾP HẠNG LỚP / TRƯỜNG
    # =========================================================================
    @staticmethod
    def _evaluate_badges(uid: int) -> list[dict]:
        from app.services.learning_service import LearningService

        streak = LearningService._compute_streak_days(uid)
        lessons_done = int(
            (
                BaseRepository.fetch_one(
                    "SELECT COUNT(*) AS c FROM lesson_progress WHERE user_id = ? AND is_completed = 1",
                    (uid,),
                )
                or {}
            ).get("c")
            or 0
        )
        sim_types_rows = BaseRepository.fetch_all(
            """
            SELECT DISTINCT s.sim_type, MAX(si.created_at) AS last_at
            FROM sim_interactions si
            JOIN simulations s ON s.sim_id = si.sim_id
            WHERE si.user_id = ?
            GROUP BY s.sim_type
            """,
            (uid,),
        )
        sim_map = {r["sim_type"]: r["last_at"] for r in sim_types_rows}
        total_sims = len(sim_map)

        mastered_mistakes = int(
            (
                BaseRepository.fetch_one(
                    "SELECT COUNT(*) AS c FROM mistake_resolutions WHERE user_id = ? AND is_mastered = 1",
                    (uid,),
                )
                or {}
            ).get("c")
            or 0
        )
        sprint_count = int(
            (
                BaseRepository.fetch_one(
                    "SELECT COUNT(*) AS c FROM daily_sprints WHERE user_id = ?",
                    (uid,),
                )
                or {}
            ).get("c")
            or 0
        )
        high_score_count = int(
            (
                BaseRepository.fetch_one(
                    "SELECT COUNT(*) AS c FROM quiz_submissions WHERE user_id = ? AND score >= 8.0",
                    (uid,),
                )
                or {}
            ).get("c")
            or 0
        )
        sm2_reviewed = int(
            (
                BaseRepository.fetch_one(
                    "SELECT COUNT(*) AS c FROM review_cards WHERE user_id = ? AND last_reviewed_at IS NOT NULL",
                    (uid,),
                )
                or {}
            ).get("c")
            or 0
        )

        # Kiểm tra từng làm đúng câu hỏi mức ANALYZE (Phân tích) theo thang Bloom
        analyze_ok = False
        subs = BaseRepository.fetch_all(
            "SELECT quiz_id, answers_json FROM quiz_submissions WHERE user_id = ?",
            (uid,),
        )
        if subs:
            q_analyze = BaseRepository.fetch_all(
                "SELECT * FROM questions WHERE bloom_level = 'ANALYZE'"
            )
            qa_by_quiz: dict[int, list[dict]] = {}
            for q in q_analyze:
                qa_by_quiz.setdefault(q["quiz_id"], []).append(q)
            for s in subs:
                try:
                    ans_map = json.loads(s["answers_json"] or "{}")
                except Exception:
                    ans_map = {}
                for q in qa_by_quiz.get(s["quiz_id"], []):
                    ok, _ = grade_answer(q, ans_map.get(str(q["question_id"])))
                    if ok:
                        analyze_ok = True
                        break
                if analyze_ok:
                    break

        physics_done = any(t in sim_map for t in ("PROJECTILE_MOTION", "PENDULUM_ENERGY", "OPTICS_LENS"))
        cs_done = any(t in sim_map for t in ("BINARY_SEARCH", "SORTING_ALGO", "PATHFINDING_GRID"))
        bio_astro_done = any(t in sim_map for t in ("MENDEL_GENETICS", "KEPLER_ORBIT"))
        robotics_eng_done = any(t in sim_map for t in ("ROBOT_ARM_IK", "OHM_CIRCUIT", "LOGIC_CIRCUIT"))

        return [
            {
                "code": "STEADY_STREAK",
                "title": "Khởi đầu Bền bỉ",
                "desc": "Duy trì chuỗi học tập liên tiếp từ 2 ngày trở lên.",
                "unlocked": streak >= 2,
                "category": "HABIT",
            },
            {
                "code": "TRAJECTORY_MASTER",
                "title": "Bậc Thầy Quỹ Đạo",
                "desc": "Thực hành phòng mô phỏng Vật lý (Ném xiên, Con lắc hoặc Quang hình).",
                "unlocked": physics_done,
                "category": "PHYSICS",
            },
            {
                "code": "ALGO_ARCHITECT",
                "title": "Kiến Trúc Sư Thuật Toán",
                "desc": "Chạy mô phỏng Tin học (Tìm kiếm nhị phân, Sắp xếp hoặc Tìm đường).",
                "unlocked": cs_done,
                "category": "COMPUTER_SCIENCE",
            },
            {
                "code": "LIFE_COSMOS_EXPLORER",
                "title": "Nhà Di Truyền & Thiên Văn",
                "desc": "Hoàn thành thực nghiệm Di truyền Mendel hoặc Quỹ đạo Kepler.",
                "unlocked": bio_astro_done,
                "category": "BIOLOGY",
            },
            {
                "code": "ROBOTICS_MAKER",
                "title": "Kỹ Sư Mạch & Robotics",
                "desc": "Điều khiển thành công mô phỏng Điện – Điện tử hoặc Cánh tay Robot.",
                "unlocked": robotics_eng_done,
                "category": "MECHANICS_ROBOTICS",
            },
            {
                "code": "LAB_COLLECTOR",
                "title": "Nhà Thực Nghiệm Đa Môn",
                "desc": "Trải nghiệm ít nhất 3 phòng mô phỏng STEM khác nhau.",
                "unlocked": total_sims >= 3,
                "category": "LAB",
            },
            {
                "code": "BLOOM_ANALYST",
                "title": "Chinh phục Thang Bloom",
                "desc": "Giải đúng câu hỏi bậc tư duy Phân tích (Analyze).",
                "unlocked": analyze_ok,
                "category": "BLOOM",
            },
            {
                "code": "MISTAKE_FIXER",
                "title": "Sửa Lỗi Thần Tốc",
                "desc": "Đánh dấu nắm vững ít nhất 1 câu từng làm sai trong Sổ tay.",
                "unlocked": mastered_mistakes >= 1,
                "category": "METACOGNITION",
            },
            {
                "code": "SPRINT_CHALLENGER",
                "title": "Chiến Binh 5 Phút",
                "desc": "Hoàn thành ít nhất 1 phiên Đấu trường Thử thách 5 phút hằng ngày.",
                "unlocked": sprint_count >= 1,
                "category": "ARENA",
            },
            {
                "code": "SCHOLAR_HONOR",
                "title": "Học Giả Xuất Sắc",
                "desc": "Đạt điểm thi ≥ 8.0 hoặc hoàn thành ≥ 3 bài học 5E & ôn tập SM-2.",
                "unlocked": high_score_count >= 1 or (lessons_done >= 3 and sm2_reviewed >= 1),
                "category": "HONOR",
            },
        ]

    @staticmethod
    def get_gamification_profile(
        current_user: dict,
        grade_filter: Optional[int] = None,
    ) -> dict:
        uid = current_user["user_id"]
        total_xp = GamificationService.get_total_xp(uid)
        level = compute_level_info(total_xp)
        badges = GamificationService._evaluate_badges(uid)

        where = ["u.role = 'STUDENT'", "u.status = 'ACTIVE'"]
        params: list = []
        if grade_filter:
            where.append("u.grade_level = ?")
            params.append(grade_filter)

        board_rows = BaseRepository.fetch_all(
            f"""
            SELECT u.user_id, u.username, u.full_name, u.grade_level,
                   COALESCE((SELECT SUM(x.xp_amount) FROM xp_events x WHERE x.user_id = u.user_id), 0) AS total_xp,
                   (SELECT COUNT(*) FROM lesson_progress lp WHERE lp.user_id = u.user_id AND lp.is_completed = 1) AS lessons_done,
                   (SELECT COUNT(*) FROM sim_interactions si WHERE si.user_id = u.user_id) AS sim_sessions,
                   (SELECT COUNT(*) FROM daily_sprints ds WHERE ds.user_id = u.user_id) AS sprints_done
            FROM users u
            WHERE {" AND ".join(where)}
            ORDER BY total_xp DESC, lessons_done DESC, u.user_id ASC
            LIMIT 15
            """,
            tuple(params),
        )

        leaderboard = []
        for idx, row in enumerate(board_rows):
            lvl = compute_level_info(row["total_xp"])
            leaderboard.append({
                "rank": idx + 1,
                "user_id": row["user_id"],
                "username": row["username"],
                "full_name": row["full_name"],
                "grade_level": row["grade_level"],
                "total_xp": int(row["total_xp"] or 0),
                "level_title": lvl["level_title"],
                "lessons_done": int(row["lessons_done"] or 0),
                "sim_sessions": int(row["sim_sessions"] or 0),
                "sprints_done": int(row["sprints_done"] or 0),
                "is_me": row["user_id"] == uid,
            })

        recent_xp = BaseRepository.fetch_all(
            """
            SELECT event_id, event_type, xp_amount, description, created_at
            FROM xp_events
            WHERE user_id = ?
            ORDER BY event_id DESC
            LIMIT 8
            """,
            (uid,),
        )

        today_str = date.today().isoformat()
        today_sprint = BaseRepository.fetch_one(
            "SELECT sprint_id, score, total_questions, xp_earned, completed_at FROM daily_sprints WHERE user_id = ? AND sprint_date = ?",
            (uid, today_str),
        )

        return {
            "total_xp": total_xp,
            "level": level,
            "unlocked_badge_count": sum(1 for b in badges if b["unlocked"]),
            "total_badge_count": len(badges),
            "badges": badges,
            "leaderboard": leaderboard,
            "recent_xp": recent_xp,
            "today_sprint": today_sprint,
        }

    # =========================================================================
    # 5. ĐẤU TRƯỜNG THỬ THÁCH 5 PHÚT HẰNG NGÀY (DAILY STEM SPRINT)
    # =========================================================================
    @staticmethod
    def _pick_daily_questions(user_id: int, sprint_date: str) -> list[dict]:
        all_qs = BaseRepository.fetch_all(
            """
            SELECT q.*, qz.title AS quiz_title, l.title AS lesson_title,
                   t.grade_level, s.code AS subject_code,
                   COALESCE(d.name, s.name) AS discipline_name,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code
            FROM questions q
            JOIN quizzes qz ON qz.quiz_id = q.quiz_id
            JOIN lessons l ON l.lesson_id = qz.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE qz.is_active = 1
            ORDER BY q.question_id ASC
            """
        )
        if not all_qs:
            return []

        seed_hex = hashlib.sha256(f"{sprint_date}:{user_id}:stem-sprint".encode("utf-8")).hexdigest()
        rng = random.Random(int(seed_hex[:12], 16))

        # Ưu tiên rút đa dạng nhiều môn học khác nhau (tối đa 5 câu)
        by_disc: dict[str, list[dict]] = {}
        for q in all_qs:
            by_disc.setdefault(q["discipline_code"], []).append(q)

        disc_keys = list(by_disc.keys())
        rng.shuffle(disc_keys)

        chosen: list[dict] = []
        chosen_ids: set[int] = set()
        for dk in disc_keys:
            if len(chosen) >= 5:
                break
            pick = rng.choice(by_disc[dk])
            chosen.append(pick)
            chosen_ids.add(pick["question_id"])

        remaining = [q for q in all_qs if q["question_id"] not in chosen_ids]
        rng.shuffle(remaining)
        while len(chosen) < 5 and remaining:
            chosen.append(remaining.pop())

        return chosen

    @staticmethod
    def get_daily_sprint(current_user: dict) -> dict:
        uid = current_user["user_id"]
        today_str = date.today().isoformat()
        existing = BaseRepository.fetch_one(
            "SELECT * FROM daily_sprints WHERE user_id = ? AND sprint_date = ?",
            (uid, today_str),
        )
        questions = GamificationService._pick_daily_questions(uid, today_str)

        # Ẩn tuyệt đối đáp án đúng & giải thích trước khi học sinh nộp bài
        safe_questions = [
            {
                "question_id": q["question_id"],
                "question_type": q.get("question_type") or "MCQ",
                "bloom_level": q.get("bloom_level") or "UNDERSTAND",
                "difficulty": q["difficulty"],
                "content": q["content"],
                "option_a": q["option_a"],
                "option_b": q["option_b"],
                "option_c": q["option_c"],
                "option_d": q["option_d"],
                "unit": q.get("unit"),
                "subject_code": q["subject_code"],
                "discipline_code": q["discipline_code"],
                "discipline_name": q["discipline_name"],
                "grade_level": q["grade_level"],
            }
            for q in questions
        ]

        return {
            "sprint_date": today_str,
            "time_limit_sec": 300,
            "xp_reward": XP_REWARDS["DAILY_SPRINT"],
            "already_completed_today": existing is not None,
            "completed_record": existing,
            "questions": safe_questions,
        }

    @staticmethod
    def submit_daily_sprint(payload: DailySprintSubmitRequest, current_user: dict) -> dict:
        uid = current_user["user_id"]
        today_str = date.today().isoformat()
        existing = BaseRepository.fetch_one(
            "SELECT * FROM daily_sprints WHERE user_id = ? AND sprint_date = ?",
            (uid, today_str),
        )
        if existing:
            raise HTTPException(
                status_code=409,
                detail="Bạn đã hoàn thành Thử thách 5 phút hôm nay rồi. Hãy quay lại vào ngày mai để nhận XP mới!",
            )

        questions = GamificationService._pick_daily_questions(uid, today_str)
        if not questions:
            raise HTTPException(status_code=400, detail="Hệ thống chưa có đủ câu hỏi cho Thử thách hôm nay.")

        correct_count = 0
        breakdown = []
        qids = []
        for q in questions:
            qid = q["question_id"]
            qids.append(qid)
            raw_ans = payload.answers.get(str(qid))
            is_ok, _ = grade_answer(q, raw_ans)
            if is_ok:
                correct_count += 1
            breakdown.append({
                "question_id": qid,
                "question_type": q.get("question_type") or "MCQ",
                "bloom_level": q.get("bloom_level") or "UNDERSTAND",
                "discipline_name": q["discipline_name"],
                "content": q["content"],
                "is_correct": is_ok,
                "chosen_display": answer_display(q, raw_ans),
                "correct_display": correct_answer_display(q),
                "explanation": q["explanation"],
            })

        xp_earned = XP_REWARDS["DAILY_SPRINT"]
        res = BaseRepository.execute(
            """
            INSERT INTO daily_sprints
                (user_id, sprint_date, question_ids_json, score, total_questions, time_spent_sec, xp_earned)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                today_str,
                json.dumps(qids),
                correct_count,
                len(questions),
                int(payload.time_spent_sec),
                xp_earned,
            ),
        )
        GamificationService.award_xp(
            user_id=uid,
            event_type="DAILY_SPRINT",
            xp_amount=xp_earned,
            description=f"Hoàn thành Thử thách STEM 5 phút ngày {today_str} ({correct_count}/{len(questions)} câu đúng)",
            reference_key=f"sprint:{today_str}",
        )
        BaseRepository.log_audit(
            uid,
            "COMPLETE_DAILY_SPRINT",
            "daily_sprints",
            res["lastrowid"],
            f"{current_user['username']} hoàn thành Daily Sprint {today_str}: {correct_count}/{len(questions)} (+{xp_earned} XP)",
        )

        total_xp = GamificationService.get_total_xp(uid)
        return {
            "sprint_id": res["lastrowid"],
            "sprint_date": today_str,
            "score": correct_count,
            "total_questions": len(questions),
            "time_spent_sec": int(payload.time_spent_sec),
            "xp_earned": xp_earned,
            "total_xp": total_xp,
            "level": compute_level_info(total_xp),
            "breakdown": breakdown,
        }
