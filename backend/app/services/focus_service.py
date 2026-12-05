"""
Dịch vụ Phòng Tập trung Tự học Pomodoro (STEM-EduAI V8.0-C):
- Lưu phiên học vào bảng 3NF focus_sessions (100% SQL Parameterized Query ?).
- Quy tắc chống spam XP: +20 XP (>= 10 phút) hoặc +35 XP (>= 45 phút) khi COMPLETED,
  giới hạn tối đa 4 lần nhận XP Pomodoro/ngày/người dùng; phiên ABANDONED không cộng XP.
- Thống kê cá nhân chống IDOR tuyệt đối theo current_user từ JWT.
"""

from __future__ import annotations

from datetime import date, datetime, timedelta

from app.core.database import get_db_connection
from app.core.sanitizer import sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.focus import FocusSessionCreate
from app.services.gamification_service import GamificationService

MAX_DAILY_FOCUS_XP_SLOTS = 4
MIN_MINUTES_FOR_XP = 10
DEEP_FOCUS_THRESHOLD_MIN = 45
XP_STANDARD_FOCUS = 20
XP_DEEP_FOCUS = 35


class FocusService:
    @staticmethod
    def _count_daily_xp_slots_used(user_id: int, today_str: str) -> int:
        row = BaseRepository.fetch_one(
            """
            SELECT COUNT(*) AS cnt
            FROM focus_sessions
            WHERE user_id = ?
              AND xp_awarded > 0
              AND SUBSTR(completed_at, 1, 10) = ?
            """,
            (user_id, today_str),
        )
        return int((row or {}).get("cnt") or 0)

    @staticmethod
    def create_session(payload: FocusSessionCreate, current_user: dict) -> dict:
        uid = int(current_user["user_id"])
        clean_subject = (sanitize_text(payload.subject_tag or "") or "").strip()[:80] or "Tự học STEM"
        clean_goal = (sanitize_text(payload.goal_text or "") or "").strip()[:240]
        focus_minutes = int(payload.focus_minutes)
        tasks_completed = int(payload.tasks_completed or 0)
        mode_label = payload.mode_label
        status = payload.status

        now_local = datetime.now()
        now_str = now_local.strftime("%Y-%m-%d %H:%M:%S")
        today_str = now_local.date().isoformat()

        slots_used_before = FocusService._count_daily_xp_slots_used(uid, today_str)

        xp_awarded = 0
        if status == "ABANDONED":
            xp_reason = "Phiên dừng sớm đã được lưu nhật ký (không cộng XP cho phiên ABANDONED)."
        elif focus_minutes < MIN_MINUTES_FOR_XP:
            xp_reason = (
                f"Đã lưu phiên {focus_minutes} phút vào lịch sử (cần tối thiểu {MIN_MINUTES_FOR_XP} phút để nhận XP)."
            )
        elif slots_used_before >= MAX_DAILY_FOCUS_XP_SLOTS:
            xp_reason = (
                f"Bạn đã nhận đủ tối đa {MAX_DAILY_FOCUS_XP_SLOTS}/{MAX_DAILY_FOCUS_XP_SLOTS} lượt XP Pomodoro hôm nay; "
                "phiên tập trung vẫn được lưu và tính vào Bản đồ nhiệt 12 tuần."
            )
        else:
            xp_awarded = XP_DEEP_FOCUS if focus_minutes >= DEEP_FOCUS_THRESHOLD_MIN else XP_STANDARD_FOCUS
            xp_reason = (
                f"Hoàn thành phiên tập trung {focus_minutes} phút! Cộng +{xp_awarded} XP "
                f"(lượt {slots_used_before + 1}/{MAX_DAILY_FOCUS_XP_SLOTS} hôm nay)."
            )

        conn = get_db_connection()
        try:
            cur = conn.execute(
                """
                INSERT INTO focus_sessions (
                    user_id, mode_label, focus_minutes, subject_tag,
                    goal_text, tasks_completed, status, xp_awarded, completed_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uid,
                    mode_label,
                    focus_minutes,
                    clean_subject,
                    clean_goal,
                    tasks_completed,
                    status,
                    xp_awarded,
                    now_str,
                ),
            )
            session_id = int(cur.lastrowid)
            if xp_awarded > 0:
                conn.execute(
                    """
                    INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        uid,
                        "FOCUS_POMODORO",
                        xp_awarded,
                        f"focus_session:{session_id}",
                        f"Phòng Tập trung Pomodoro ({focus_minutes} phút • {clean_subject})",
                        now_str,
                    ),
                )
            conn.commit()
            saved_row = conn.execute(
                "SELECT * FROM focus_sessions WHERE session_id = ?",
                (session_id,),
            ).fetchone()
            saved_session = dict(saved_row) if saved_row else {"session_id": session_id}
        finally:
            conn.close()

        slots_used_after = min(
            MAX_DAILY_FOCUS_XP_SLOTS,
            slots_used_before + (1 if xp_awarded > 0 else 0),
        )
        return {
            "session": saved_session,
            "xp_awarded": xp_awarded,
            "xp_reason": xp_reason,
            "daily_xp_slots_used": slots_used_after,
            "daily_xp_slots_max": MAX_DAILY_FOCUS_XP_SLOTS,
            "total_xp": GamificationService.get_total_xp(uid),
        }

    @staticmethod
    def get_stats(current_user: dict) -> dict:
        uid = int(current_user["user_id"])
        today = date.today()
        today_str = today.isoformat()
        week_start_str = (today - timedelta(days=6)).isoformat()

        agg = BaseRepository.fetch_one(
            """
            SELECT
                COALESCE(SUM(CASE WHEN status = 'COMPLETED' AND SUBSTR(completed_at, 1, 10) = ? THEN focus_minutes ELSE 0 END), 0) AS today_minutes,
                COALESCE(SUM(CASE WHEN status = 'COMPLETED' AND SUBSTR(completed_at, 1, 10) >= ? THEN focus_minutes ELSE 0 END), 0) AS week_minutes,
                COALESCE(SUM(CASE WHEN status = 'COMPLETED' THEN focus_minutes ELSE 0 END), 0) AS total_minutes,
                COALESCE(SUM(CASE WHEN status = 'COMPLETED' THEN 1 ELSE 0 END), 0) AS completed_sessions,
                COALESCE(SUM(CASE WHEN status = 'ABANDONED' THEN 1 ELSE 0 END), 0) AS abandoned_sessions,
                COALESCE(SUM(xp_awarded), 0) AS total_xp_from_focus
            FROM focus_sessions
            WHERE user_id = ?
            """,
            (today_str, week_start_str, uid),
        ) or {}

        daily_xp_slots_used = min(
            MAX_DAILY_FOCUS_XP_SLOTS,
            FocusService._count_daily_xp_slots_used(uid, today_str),
        )

        recent_sessions = BaseRepository.fetch_all(
            """
            SELECT session_id, mode_label, focus_minutes, subject_tag, goal_text,
                   tasks_completed, status, xp_awarded, completed_at
            FROM focus_sessions
            WHERE user_id = ?
            ORDER BY completed_at DESC, session_id DESC
            LIMIT 10
            """,
            (uid,),
        )

        by_subject = BaseRepository.fetch_all(
            """
            SELECT COALESCE(NULLIF(TRIM(subject_tag), ''), 'Tự học STEM') AS subject_tag,
                   COALESCE(SUM(focus_minutes), 0) AS total_minutes,
                   COUNT(*) AS sessions_count
            FROM focus_sessions
            WHERE user_id = ? AND status = 'COMPLETED'
            GROUP BY COALESCE(NULLIF(TRIM(subject_tag), ''), 'Tự học STEM')
            ORDER BY total_minutes DESC, sessions_count DESC
            """,
            (uid,),
        )

        return {
            "today_minutes": int(agg.get("today_minutes") or 0),
            "week_minutes": int(agg.get("week_minutes") or 0),
            "total_minutes": int(agg.get("total_minutes") or 0),
            "completed_sessions": int(agg.get("completed_sessions") or 0),
            "abandoned_sessions": int(agg.get("abandoned_sessions") or 0),
            "total_xp_from_focus": int(agg.get("total_xp_from_focus") or 0),
            "daily_xp_slots_used": daily_xp_slots_used,
            "daily_xp_slots_max": MAX_DAILY_FOCUS_XP_SLOTS,
            "recent_sessions": recent_sessions,
            "by_subject": [
                {
                    "subject_tag": str(item["subject_tag"]),
                    "total_minutes": int(item["total_minutes"] or 0),
                    "sessions_count": int(item["sessions_count"] or 0),
                }
                for item in by_subject
            ],
        }
