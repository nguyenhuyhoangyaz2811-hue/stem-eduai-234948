"""
Dịch vụ Học bạ Năng lực Số STEM (Digital STEM Transcript), Biểu đồ Nhiệt 12 tuần (84 ngày)
và Chứng nhận Hoàn thành Môn học chuẩn A4 (V5.0).
"""

from __future__ import annotations

import hashlib
import json
from datetime import date, timedelta

from app.repositories.base_repo import BaseRepository
from app.services.classroom_service import ClassroomService
from app.services.gamification_service import GamificationService
from app.services.pedagogy_service import PedagogyService


def _build_activity_heatmap_84_days(user_id: int) -> list[dict]:
    """Tổng hợp số hoạt động học tập thật trên đúng 84 ngày gần nhất (12 tuần × 7 ngày)."""
    today = date.today()
    start_day = today - timedelta(days=83)
    start_str = start_day.isoformat()

    rows = BaseRepository.fetch_all(
        """
        SELECT d, COUNT(*) AS cnt FROM (
            SELECT DATE(submitted_at) AS d FROM quiz_submissions WHERE user_id = ? AND DATE(submitted_at) >= ?
            UNION ALL
            SELECT DATE(created_at) AS d FROM sim_interactions WHERE user_id = ? AND DATE(created_at) >= ?
            UNION ALL
            SELECT DATE(last_accessed_at) AS d FROM lesson_progress WHERE user_id = ? AND DATE(last_accessed_at) >= ?
            UNION ALL
            SELECT DATE(created_at) AS d FROM xp_events WHERE user_id = ? AND DATE(created_at) >= ?
            UNION ALL
            SELECT sprint_date AS d FROM daily_sprints WHERE user_id = ? AND sprint_date >= ?
            UNION ALL
            SELECT DATE(submitted_at) AS d FROM assignment_submissions WHERE user_id = ? AND DATE(submitted_at) >= ?
            UNION ALL
            SELECT SUBSTR(completed_at, 1, 10) AS d FROM focus_sessions WHERE user_id = ? AND status = 'COMPLETED' AND SUBSTR(completed_at, 1, 10) >= ?
        )
        WHERE d IS NOT NULL
        GROUP BY d
        """,
        (
            user_id, start_str,
            user_id, start_str,
            user_id, start_str,
            user_id, start_str,
            user_id, start_str,
            user_id, start_str,
            user_id, start_str,
        ),
    )
    count_by_day = {str(r["d"])[:10]: int(r["cnt"] or 0) for r in rows}

    days: list[dict] = []
    for offset in range(84):
        cur = start_day + timedelta(days=offset)
        iso = cur.isoformat()
        cnt = count_by_day.get(iso, 0)
        if cnt <= 0:
            level = 0
        elif cnt == 1:
            level = 1
        elif cnt <= 3:
            level = 2
        elif cnt <= 5:
            level = 3
        else:
            level = 4
        days.append({
            "date": iso,
            "display_date": cur.strftime("%d/%m/%Y"),
            "count": cnt,
            "level": level,
        })
    return days


def _cert_verify_code(user_id: int, discipline_code: str) -> str:
    raw = f"STEM-EDUAI-V5:{user_id}:{discipline_code}:NCT234948"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()[:8].upper()
    return f"STEM-V5-{discipline_code[:3]}-{digest}"


def _build_extended_achievements(user_id: int) -> dict:
    """Tổng hợp thành tích liên thông Lập trình (Coding), Tiếng Anh (Bài học · Nói · Viết) & Tài liệu AI."""
    # 1. Học Lập trình (Coding Academy)
    total_coding_lessons = int(
        (BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM coding_lessons") or {}).get("c") or 0
    )
    total_coding_exercises = int(
        (BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM coding_exercises") or {}).get("c") or 0
    )
    coding_rows = BaseRepository.fetch_all(
        """
        SELECT cp.is_completed, cp.solved_exercises_json, ct.name AS track_name
        FROM coding_progress cp
        JOIN coding_lessons cl ON cl.lesson_id = cp.lesson_id
        JOIN coding_tracks ct ON ct.track_id = cl.track_id
        WHERE cp.user_id = ?
        """,
        (user_id,),
    )
    coding_done = 0
    coding_solved_ids: set[int] = set()
    track_counts: dict[str, int] = {}
    for row in coding_rows:
        if int(row.get("is_completed") or 0) == 1:
            coding_done += 1
            tname = str(row.get("track_name") or "")
            track_counts[tname] = track_counts.get(tname, 0) + 1
        try:
            solved = json.loads(row.get("solved_exercises_json") or "[]")
            for x in solved:
                if str(x).isdigit():
                    coding_solved_ids.add(int(x))
        except Exception:
            pass
    top_track = max(track_counts.items(), key=lambda kv: kv[1])[0] if track_counts else None

    # 2. Tiếng Anh Toàn diện (Bài học · Luyện nói · Luyện viết AI)
    total_eng_lessons = int(
        (BaseRepository.fetch_one("SELECT COUNT(*) AS c FROM english_lessons") or {}).get("c") or 0
    )
    eng_done = int(
        (
            BaseRepository.fetch_one(
                "SELECT COUNT(*) AS c FROM english_progress WHERE user_id = ? AND is_completed = 1",
                (user_id,),
            )
            or {}
        ).get("c")
        or 0
    )
    spk_row = BaseRepository.fetch_one(
        """
        SELECT COUNT(*) AS attempts, COALESCE(ROUND(AVG(accuracy_pct), 1), 0) AS avg_pct
        FROM english_speaking_attempts
        WHERE user_id = ?
        """,
        (user_id,),
    ) or {}
    wrt_row = BaseRepository.fetch_one(
        """
        SELECT COUNT(*) AS submissions, COALESCE(ROUND(AVG(overall_score), 1), 0) AS avg_score
        FROM english_writing_submissions
        WHERE user_id = ?
        """,
        (user_id,),
    ) or {}
    speaking_attempts = int(spk_row.get("attempts") or 0)
    writing_submissions = int(wrt_row.get("submissions") or 0)

    # 3. Tài liệu AI cá nhân (PDF / DOCX / TXT / MD)
    doc_row = BaseRepository.fetch_one(
        """
        SELECT COUNT(*) AS total_docs,
               COALESCE(SUM(CASE WHEN sm2_imported = 1 THEN 1 ELSE 0 END), 0) AS sm2_imported_cnt,
               COALESCE(SUM(word_count), 0) AS total_words
        FROM study_documents
        WHERE user_id = ?
        """,
        (user_id,),
    ) or {}

    return {
        "coding": {
            "completed_lessons": coding_done,
            "total_lessons": total_coding_lessons,
            "progress_pct": int(round((coding_done / total_coding_lessons) * 100)) if total_coding_lessons > 0 else 0,
            "solved_exercises": len(coding_solved_ids),
            "total_exercises": total_coding_exercises,
            "top_track_name": top_track,
        },
        "english": {
            "completed_lessons": eng_done,
            "total_lessons": total_eng_lessons,
            "progress_pct": int(round((eng_done / total_eng_lessons) * 100)) if total_eng_lessons > 0 else 0,
            "speaking_attempts": speaking_attempts,
            "speaking_avg_pct": float(spk_row.get("avg_pct") or 0.0),
            "writing_submissions": writing_submissions,
            "writing_avg_score": float(wrt_row.get("avg_score") or 0.0),
            "total_practice_runs": speaking_attempts + writing_submissions,
        },
        "documents": {
            "total_documents": int(doc_row.get("total_docs") or 0),
            "sm2_imported_count": int(doc_row.get("sm2_imported_cnt") or 0),
            "total_words_analyzed": int(doc_row.get("total_words") or 0),
        },
    }


class PortfolioService:
    @staticmethod
    def get_student_portfolio(current_user: dict) -> dict:
        uid = int(current_user["user_id"])
        gamification = GamificationService.get_gamification_profile(current_user)
        pedagogy = PedagogyService.get_student_pedagogy_profile(current_user)
        heatmap = _build_activity_heatmap_84_days(uid)
        upcoming_assignments = ClassroomService.list_upcoming_assignments_for_student(current_user)

        disciplines = GamificationService.list_disciplines()
        discipline_records = []
        certificates = []
        today_vn = date.today().strftime("%d/%m/%Y")

        for d in disciplines:
            did = d["discipline_id"]
            total_lessons = int(d["lesson_count"] or 0)
            done_lessons = int(
                (
                    BaseRepository.fetch_one(
                        """
                        SELECT COUNT(*) AS c FROM lesson_progress lp
                        JOIN lessons l ON l.lesson_id = lp.lesson_id
                        JOIN topics t ON t.topic_id = l.topic_id
                        WHERE lp.user_id = ? AND lp.is_completed = 1 AND t.discipline_id = ?
                        """,
                        (uid, did),
                    )
                    or {}
                ).get("c")
                or 0
            )
            sim_sessions = int(
                (
                    BaseRepository.fetch_one(
                        """
                        SELECT COUNT(*) AS c FROM sim_interactions si
                        JOIN simulations s ON s.sim_id = si.sim_id
                        JOIN lessons l ON l.lesson_id = s.lesson_id
                        JOIN topics t ON t.topic_id = l.topic_id
                        WHERE si.user_id = ? AND t.discipline_id = ?
                        """,
                        (uid, did),
                    )
                    or {}
                ).get("c")
                or 0
            )
            quiz_stat = BaseRepository.fetch_one(
                """
                SELECT COUNT(*) AS attempts,
                       COALESCE(MAX(qs.score), 0) AS best_score,
                       COALESCE(ROUND(AVG(qs.score), 2), 0) AS avg_score
                FROM quiz_submissions qs
                JOIN quizzes q ON q.quiz_id = qs.quiz_id
                JOIN lessons l ON l.lesson_id = q.lesson_id
                JOIN topics t ON t.topic_id = l.topic_id
                WHERE qs.user_id = ? AND t.discipline_id = ?
                """,
                (uid, did),
            ) or {}

            best_score = float(quiz_stat.get("best_score") or 0.0)
            avg_score = float(quiz_stat.get("avg_score") or 0.0)
            attempts = int(quiz_stat.get("attempts") or 0)
            progress_pct = int(round((done_lessons / total_lessons) * 100)) if total_lessons > 0 else 0

            # Điều kiện mở khóa Chứng nhận A4 (giả định đồ án: ≥ 1 bài 5E hoàn thành HOẶC 1 phiên Lab + đề thi ≥ 6.5)
            eligible = (done_lessons >= 1) or (sim_sessions >= 1 and best_score >= 6.5) or (progress_pct >= 50)
            verify_code = _cert_verify_code(uid, d["code"])

            rec = {
                "discipline_id": did,
                "code": d["code"],
                "name": d["name"],
                "subject_code": d["subject_code"],
                "accent_color": d["accent_color"],
                "completed_lessons": done_lessons,
                "total_lessons": total_lessons,
                "progress_pct": progress_pct,
                "sim_sessions": sim_sessions,
                "quiz_attempts": attempts,
                "avg_score": avg_score,
                "best_score": best_score,
                "certificate_eligible": eligible,
                "certificate_code": verify_code if eligible else None,
            }
            discipline_records.append(rec)

            if eligible:
                certificates.append({
                    "discipline_code": d["code"],
                    "discipline_name": d["name"],
                    "student_name": current_user["full_name"],
                    "grade_level": current_user.get("grade_level"),
                    "verify_code": verify_code,
                    "issued_date_vn": today_vn,
                    "completed_lessons": done_lessons,
                    "sim_sessions": sim_sessions,
                    "best_score": best_score,
                })

        lab_reports = BaseRepository.fetch_all(
            """
            SELECT si.interaction_id, si.sim_id, si.hypothesis, si.conclusion,
                   si.duration_sec, si.created_at, s.title AS sim_title, s.sim_type,
                   COALESCE(d.name, sub.name) AS discipline_name
            FROM sim_interactions si
            JOIN simulations s ON s.sim_id = si.sim_id
            JOIN lessons l ON l.lesson_id = s.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE si.user_id = ?
            ORDER BY si.interaction_id DESC
            LIMIT 12
            """,
            (uid,),
        )

        active_days_count = sum(1 for day in heatmap if day["count"] > 0)
        total_activities_84d = sum(day["count"] for day in heatmap)

        return {
            "student": {
                "user_id": uid,
                "username": current_user["username"],
                "full_name": current_user["full_name"],
                "grade_level": current_user.get("grade_level"),
                "role": current_user["role"],
            },
            "gamification": {
                "total_xp": gamification["total_xp"],
                "level": gamification["level"],
                "unlocked_badge_count": gamification["unlocked_badge_count"],
                "total_badge_count": gamification["total_badge_count"],
                "badges": gamification["badges"],
            },
            "bloom_profile": pedagogy["bloom_profile"],
            "overall_mastery_pct": pedagogy["overall_mastery_pct"],
            "activity_heatmap": heatmap,
            "active_days_84d": active_days_count,
            "total_activities_84d": total_activities_84d,
            "disciplines": discipline_records,
            "certificates": certificates,
            "lab_reports": lab_reports,
            "upcoming_assignments": upcoming_assignments,
            "extended_achievements": _build_extended_achievements(uid),
        }
