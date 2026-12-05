"""
Dịch vụ Lớp học STEM Thực tế, Giao Nhiệm vụ có Hạn nộp & Diễn đàn Hỏi–Đáp KaTeX (V5.0).
- 100% truy vấn SQL dùng Parameterized Query (?).
- Sanitize XSS bảo toàn công thức LaTeX cho tiêu đề, hướng dẫn, câu hỏi & lời giải.
- Chống IDOR tuyệt đối: người ngoài lớp bị chặn 403 và ghi BLOCK_403 vào audit_logs.
"""

from __future__ import annotations

import csv
import io
import secrets
import sqlite3
import string
from datetime import datetime, timezone
from typing import Optional

from fastapi import HTTPException

from app.core.sanitizer import sanitize_csv_cell, sanitize_optional, sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.classroom import (
    AssignmentCompleteRequest,
    AssignmentCreate,
    ClassroomCreate,
    DiscussionCreate,
    DiscussionReplyCreate,
)
from app.services.gamification_service import GamificationService


def _parse_dt(raw: str) -> Optional[datetime]:
    if not raw:
        return None
    text = str(raw).strip().replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except ValueError:
        try:
            dt = datetime.strptime(text[:19], "%Y-%m-%d %H:%M:%S")
            return dt.replace(tzinfo=timezone.utc)
        except ValueError:
            return None


def _generate_join_code(grade_level: int) -> str:
    alphabet = string.ascii_uppercase + string.digits
    for _ in range(12):
        suffix = "".join(secrets.choice(alphabet) for _ in range(4))
        code = f"STEM-{grade_level}{suffix}"
        exists = BaseRepository.fetch_one("SELECT 1 FROM classrooms WHERE join_code = ?", (code,))
        if not exists:
            return code
    return f"STEM-{grade_level}{secrets.token_hex(3).upper()}"


def _assert_class_access(class_id: int, current_user: dict, require_owner: bool = False) -> dict:
    cls = BaseRepository.fetch_one(
        """
        SELECT c.*, u.full_name AS teacher_name, u.username AS teacher_username,
               COALESCE(d.name, 'STEM Liên môn') AS discipline_name,
               COALESCE(d.code, 'PHYSICS') AS discipline_code,
               COALESCE(d.accent_color, '#1D4ED8') AS discipline_color
        FROM classrooms c
        JOIN users u ON u.user_id = c.teacher_id
        LEFT JOIN disciplines d ON d.discipline_id = c.discipline_id
        WHERE c.class_id = ?
        """,
        (class_id,),
    )
    if not cls:
        raise HTTPException(status_code=404, detail="Không tìm thấy lớp học yêu cầu.")

    uid = int(current_user["user_id"])
    role = current_user["role"]
    if role == "ADMIN":
        return cls
    if int(cls["teacher_id"]) == uid:
        return cls

    if require_owner:
        BaseRepository.log_audit(
            uid,
            "BLOCK_403",
            "classrooms",
            class_id,
            f"Chặn quyền quản trị lớp #{class_id} đối với {current_user['username']}",
        )
        raise HTTPException(
            status_code=403,
            detail="Chỉ giáo viên phụ trách lớp học này hoặc Quản trị viên mới có quyền thực hiện.",
        )

    member = BaseRepository.fetch_one(
        "SELECT member_id FROM classroom_members WHERE class_id = ? AND user_id = ?",
        (class_id, uid),
    )
    if not member:
        BaseRepository.log_audit(
            uid,
            "BLOCK_403",
            "classrooms",
            class_id,
            f"Chặn IDOR: {current_user['username']} không phải thành viên lớp #{class_id}",
        )
        raise HTTPException(
            status_code=403,
            detail="Bạn chưa tham gia lớp học này. Vui lòng nhập mã lớp hợp lệ để truy cập.",
        )
    return cls


class ClassroomService:
    @staticmethod
    def list_classrooms(current_user: dict) -> list[dict]:
        uid = int(current_user["user_id"])
        role = current_user["role"]

        base_select = """
            SELECT c.*, u.full_name AS teacher_name,
                   COALESCE(d.name, 'STEM Liên môn') AS discipline_name,
                   COALESCE(d.code, 'PHYSICS') AS discipline_code,
                   COALESCE(d.accent_color, '#1D4ED8') AS discipline_color,
                   (SELECT COUNT(*) FROM classroom_members cm WHERE cm.class_id = c.class_id) AS member_count,
                   (SELECT COUNT(*) FROM class_assignments ca WHERE ca.class_id = c.class_id) AS assignment_count,
                   (SELECT COUNT(*) FROM class_discussions cd WHERE cd.class_id = c.class_id) AS discussion_count
            FROM classrooms c
            JOIN users u ON u.user_id = c.teacher_id
            LEFT JOIN disciplines d ON d.discipline_id = c.discipline_id
        """

        if role == "ADMIN":
            return BaseRepository.fetch_all(base_select + " ORDER BY c.class_id DESC")
        if role == "TEACHER":
            return BaseRepository.fetch_all(
                base_select + " WHERE c.teacher_id = ? ORDER BY c.class_id DESC",
                (uid,),
            )
        return BaseRepository.fetch_all(
            base_select
            + " JOIN classroom_members my_m ON my_m.class_id = c.class_id WHERE my_m.user_id = ? ORDER BY my_m.joined_at DESC",
            (uid,),
        )

    @staticmethod
    def create_classroom(payload: ClassroomCreate, actor: dict) -> dict:
        clean_name = sanitize_text(payload.name)
        clean_desc = sanitize_optional(payload.description)
        clean_year = sanitize_text(payload.academic_year)
        join_code = _generate_join_code(payload.grade_level)

        if payload.discipline_id:
            if not BaseRepository.fetch_one(
                "SELECT discipline_id FROM disciplines WHERE discipline_id = ?", (payload.discipline_id,)
            ):
                raise HTTPException(status_code=404, detail="Không tìm thấy môn học chuyên sâu đã chọn.")

        res = BaseRepository.execute(
            """
            INSERT INTO classrooms (teacher_id, discipline_id, name, join_code, grade_level, academic_year, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                actor["user_id"],
                payload.discipline_id,
                clean_name,
                join_code,
                payload.grade_level,
                clean_year,
                clean_desc,
            ),
        )
        BaseRepository.log_audit(
            actor["user_id"],
            "CREATE_CLASSROOM",
            "classrooms",
            res["lastrowid"],
            f"Tạo lớp học STEM '{clean_name}' (mã {join_code})",
        )
        return _assert_class_access(res["lastrowid"], actor)

    @staticmethod
    def join_classroom(raw_code: str, current_user: dict) -> dict:
        code = (raw_code or "").strip().upper()
        cls = BaseRepository.fetch_one("SELECT * FROM classrooms WHERE UPPER(join_code) = ?", (code,))
        if not cls:
            raise HTTPException(
                status_code=404,
                detail=f"Không tìm thấy lớp học với mã tham gia '{code}'. Vui lòng kiểm tra lại với giáo viên.",
            )

        uid = int(current_user["user_id"])
        if int(cls["teacher_id"]) == uid:
            raise HTTPException(status_code=409, detail="Bạn đang là giáo viên phụ trách lớp học này.")

        existing = BaseRepository.fetch_one(
            "SELECT member_id FROM classroom_members WHERE class_id = ? AND user_id = ?",
            (cls["class_id"], uid),
        )
        if existing:
            raise HTTPException(status_code=409, detail="Bạn đã là thành viên của lớp học này rồi.")

        BaseRepository.execute(
            "INSERT INTO classroom_members (class_id, user_id) VALUES (?, ?)",
            (cls["class_id"], uid),
        )
        BaseRepository.log_audit(
            uid,
            "JOIN_CLASSROOM",
            "classrooms",
            cls["class_id"],
            f"{current_user['username']} tham gia lớp #{cls['class_id']} bằng mã {code}",
        )
        return {"joined": True, "class_id": cls["class_id"], "name": cls["name"], "join_code": cls["join_code"]}

    @staticmethod
    def _compute_student_assignment_state(assign: dict, user_id: int, now_utc: datetime) -> dict:
        sub = BaseRepository.fetch_one(
            "SELECT record_id, status, note, submitted_at FROM assignment_submissions WHERE assignment_id = ? AND user_id = ?",
            (assign["assignment_id"], user_id),
        )
        # Tự động đối chiếu tiến độ thật từ 3 nguồn (bài 5E, phòng Lab, đề thi) nếu học sinh đã làm trước
        auto_done = False
        if not sub:
            checks = []
            if assign.get("lesson_id"):
                lp = BaseRepository.fetch_one(
                    "SELECT is_completed FROM lesson_progress WHERE user_id = ? AND lesson_id = ? AND is_completed = 1",
                    (user_id, assign["lesson_id"]),
                )
                checks.append(lp is not None)
            if assign.get("sim_id"):
                si = BaseRepository.fetch_one(
                    "SELECT 1 FROM sim_interactions WHERE user_id = ? AND sim_id = ? LIMIT 1",
                    (user_id, assign["sim_id"]),
                )
                checks.append(si is not None)
            if assign.get("quiz_id"):
                qs = BaseRepository.fetch_one(
                    "SELECT 1 FROM quiz_submissions WHERE user_id = ? AND quiz_id = ? LIMIT 1",
                    (user_id, assign["quiz_id"]),
                )
                checks.append(qs is not None)
            if checks and all(checks):
                auto_done = True

        due_dt = _parse_dt(assign["due_at"])
        is_overdue = bool(due_dt and now_utc > due_dt)

        if sub:
            state = "LATE" if sub["status"] == "LATE" else "COMPLETED"
            return {
                "state": state,
                "label": "Hoàn thành (nộp trễ)" if state == "LATE" else "Đã hoàn thành đúng hạn",
                "submitted_at": sub["submitted_at"],
                "note": sub["note"],
            }
        if auto_done:
            return {
                "state": "COMPLETED",
                "label": "Đã hoàn thành đúng hạn",
                "submitted_at": None,
                "note": "Tự động đồng bộ từ tiến độ bài học / Lab / kiểm tra",
            }
        if is_overdue:
            return {
                "state": "OVERDUE",
                "label": "Quá hạn",
                "submitted_at": None,
                "note": None,
            }
        return {
            "state": "IN_PROGRESS",
            "label": "Đang thực hiện",
            "submitted_at": None,
            "note": None,
        }

    @staticmethod
    def get_classroom_detail(class_id: int, current_user: dict) -> dict:
        cls = _assert_class_access(class_id, current_user, require_owner=False)
        uid = int(current_user["user_id"])
        is_teacher_view = current_user["role"] == "ADMIN" or int(cls["teacher_id"]) == uid
        now_utc = datetime.now(timezone.utc)

        members = BaseRepository.fetch_all(
            """
            SELECT u.user_id, u.username, u.full_name, u.grade_level, cm.joined_at,
                   COALESCE((SELECT SUM(x.xp_amount) FROM xp_events x WHERE x.user_id = u.user_id), 0) AS total_xp
            FROM classroom_members cm
            JOIN users u ON u.user_id = cm.user_id
            WHERE cm.class_id = ?
            ORDER BY total_xp DESC, u.full_name ASC
            """,
            (class_id,),
        )

        raw_assignments = BaseRepository.fetch_all(
            """
            SELECT ca.*,
                   l.title AS lesson_title,
                   sim.title AS sim_title,
                   q.title AS quiz_title
            FROM class_assignments ca
            LEFT JOIN lessons l ON l.lesson_id = ca.lesson_id
            LEFT JOIN simulations sim ON sim.sim_id = ca.sim_id
            LEFT JOIN quizzes q ON q.quiz_id = ca.quiz_id
            WHERE ca.class_id = ?
            ORDER BY ca.due_at ASC, ca.assignment_id DESC
            """,
            (class_id,),
        )

        assignments = []
        for a in raw_assignments:
            my_status = ClassroomService._compute_student_assignment_state(a, uid, now_utc)
            completed_members = 0
            member_statuses = []
            for m in members:
                ms = ClassroomService._compute_student_assignment_state(a, m["user_id"], now_utc)
                if ms["state"] in ("COMPLETED", "LATE"):
                    completed_members += 1
                if is_teacher_view:
                    member_statuses.append({
                        "user_id": m["user_id"],
                        "full_name": m["full_name"],
                        **ms,
                    })
            total_m = max(1, len(members))
            assignments.append({
                **a,
                "my_status": my_status,
                "completed_count": completed_members,
                "total_members": len(members),
                "completion_rate_pct": int(round((completed_members / total_m) * 100)) if members else 0,
                "member_statuses": member_statuses if is_teacher_view else [],
            })

        posts = BaseRepository.fetch_all(
            """
            SELECT cd.*, u.full_name AS author_name, u.role AS author_role
            FROM class_discussions cd
            JOIN users u ON u.user_id = cd.user_id
            WHERE cd.class_id = ?
            ORDER BY cd.is_resolved ASC, cd.post_id DESC
            """,
            (class_id,),
        )
        post_ids = [p["post_id"] for p in posts]
        replies_by_post: dict[int, list[dict]] = {}
        if post_ids:
            placeholders = ",".join("?" for _ in post_ids)
            all_replies = BaseRepository.fetch_all(
                f"""
                SELECT r.*, u.full_name AS author_name, u.role AS author_role
                FROM class_discussion_replies r
                JOIN users u ON u.user_id = r.user_id
                WHERE r.post_id IN ({placeholders})
                ORDER BY r.is_verified_answer DESC, r.reply_id ASC
                """,
                tuple(post_ids),
            )
            for r in all_replies:
                replies_by_post.setdefault(r["post_id"], []).append(r)

        discussions = [
            {**p, "replies": replies_by_post.get(p["post_id"], [])}
            for p in posts
        ]

        return {
            "classroom": cls,
            "is_teacher_view": is_teacher_view,
            "members": members,
            "assignments": assignments,
            "discussions": discussions,
        }

    @staticmethod
    def create_assignment(class_id: int, payload: AssignmentCreate, actor: dict) -> dict:
        _assert_class_access(class_id, actor, require_owner=True)
        due_dt = _parse_dt(payload.due_at)
        if not due_dt:
            raise HTTPException(status_code=400, detail="Định dạng hạn nộp (due_at) không hợp lệ (dùng ISO YYYY-MM-DDTHH:MM).")

        clean_title = sanitize_text(payload.title)
        clean_instr = sanitize_optional(payload.instructions)

        res = BaseRepository.execute(
            """
            INSERT INTO class_assignments (
                class_id, title, instructions, lesson_id, sim_id, quiz_id,
                due_at, created_by, semester, assessment_type
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                class_id,
                clean_title,
                clean_instr,
                payload.lesson_id,
                payload.sim_id,
                payload.quiz_id,
                due_dt.strftime("%Y-%m-%d %H:%M:%S"),
                actor["user_id"],
                payload.semester,
                payload.assessment_type,
            ),
        )
        BaseRepository.log_audit(
            actor["user_id"],
            "CREATE_ASSIGNMENT",
            "class_assignments",
            res["lastrowid"],
            f"Giao nhiệm vụ '{clean_title}' cho lớp #{class_id}",
        )
        return BaseRepository.fetch_one(
            "SELECT * FROM class_assignments WHERE assignment_id = ?", (res["lastrowid"],)
        )

    @staticmethod
    def complete_assignment(
        assignment_id: int,
        payload: AssignmentCompleteRequest,
        current_user: dict,
    ) -> dict:
        assign = BaseRepository.fetch_one(
            "SELECT * FROM class_assignments WHERE assignment_id = ?", (assignment_id,)
        )
        if not assign:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhiệm vụ lớp học.")

        _assert_class_access(assign["class_id"], current_user, require_owner=False)
        uid = int(current_user["user_id"])
        now_utc = datetime.now(timezone.utc)
        due_dt = _parse_dt(assign["due_at"])
        status = "LATE" if (due_dt and now_utc > due_dt) else "COMPLETED"
        clean_note = sanitize_optional(payload.note)

        BaseRepository.execute(
            """
            INSERT INTO assignment_submissions (assignment_id, user_id, status, note, submitted_at)
            VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(assignment_id, user_id) DO UPDATE SET
                status = excluded.status,
                note = COALESCE(excluded.note, assignment_submissions.note),
                submitted_at = CURRENT_TIMESTAMP
            """,
            (assignment_id, uid, status, clean_note),
        )
        xp_earned = GamificationService.award_xp(
            user_id=uid,
            event_type="ASSIGNMENT_COMPLETE",
            xp_amount=20,
            description=f"Hoàn thành nhiệm vụ lớp: {assign['title']}",
            reference_key=f"assign:{assignment_id}",
        )
        return {
            "assignment_id": assignment_id,
            "status": status,
            "xp_earned": xp_earned,
            "note": clean_note,
        }

    @staticmethod
    def create_discussion(class_id: int, payload: DiscussionCreate, current_user: dict) -> dict:
        _assert_class_access(class_id, current_user, require_owner=False)
        clean_title = sanitize_text(payload.title)
        clean_md = sanitize_text(payload.content_md)

        res = BaseRepository.execute(
            """
            INSERT INTO class_discussions (class_id, user_id, title, content_md)
            VALUES (?, ?, ?, ?)
            """,
            (class_id, current_user["user_id"], clean_title, clean_md),
        )
        return BaseRepository.fetch_one(
            """
            SELECT cd.*, u.full_name AS author_name, u.role AS author_role
            FROM class_discussions cd
            JOIN users u ON u.user_id = cd.user_id
            WHERE cd.post_id = ?
            """,
            (res["lastrowid"],),
        )

    @staticmethod
    def create_reply(post_id: int, payload: DiscussionReplyCreate, current_user: dict) -> dict:
        post = BaseRepository.fetch_one("SELECT * FROM class_discussions WHERE post_id = ?", (post_id,))
        if not post:
            raise HTTPException(status_code=404, detail="Không tìm thấy chủ đề thảo luận.")
        _assert_class_access(post["class_id"], current_user, require_owner=False)

        clean_md = sanitize_text(payload.content_md)
        res = BaseRepository.execute(
            """
            INSERT INTO class_discussion_replies (post_id, user_id, content_md)
            VALUES (?, ?, ?)
            """,
            (post_id, current_user["user_id"], clean_md),
        )
        return BaseRepository.fetch_one(
            """
            SELECT r.*, u.full_name AS author_name, u.role AS author_role
            FROM class_discussion_replies r
            JOIN users u ON u.user_id = r.user_id
            WHERE r.reply_id = ?
            """,
            (res["lastrowid"],),
        )

    @staticmethod
    def verify_reply(reply_id: int, actor: dict) -> dict:
        reply = BaseRepository.fetch_one(
            """
            SELECT r.*, cd.class_id, cd.title AS post_title
            FROM class_discussion_replies r
            JOIN class_discussions cd ON cd.post_id = r.post_id
            WHERE r.reply_id = ?
            """,
            (reply_id,),
        )
        if not reply:
            raise HTTPException(status_code=404, detail="Không tìm thấy câu trả lời thảo luận.")
        _assert_class_access(reply["class_id"], actor, require_owner=True)

        BaseRepository.execute(
            "UPDATE class_discussion_replies SET is_verified_answer = 1 WHERE reply_id = ?",
            (reply_id,),
        )
        BaseRepository.execute(
            "UPDATE class_discussions SET is_resolved = 1 WHERE post_id = ?",
            (reply["post_id"],),
        )

        # Thưởng +15 XP cho tác giả đóng góp Lời giải chuẩn
        xp_awarded = GamificationService.award_xp(
            user_id=reply["user_id"],
            event_type="VERIFIED_ANSWER",
            xp_amount=15,
            description=f"Đóng góp Lời giải chuẩn cho câu hỏi: {reply['post_title']}",
            reference_key=f"verified_reply:{reply_id}",
        )
        BaseRepository.log_audit(
            actor["user_id"],
            "VERIFY_DISCUSSION_REPLY",
            "class_discussion_replies",
            reply_id,
            f"Xác nhận Lời giải chuẩn cho phản hồi #{reply_id} (+{xp_awarded} XP cho user #{reply['user_id']})",
        )
        return {
            "reply_id": reply_id,
            "post_id": reply["post_id"],
            "is_verified_answer": 1,
            "xp_awarded_to_author": xp_awarded,
        }

    @staticmethod
    def list_upcoming_assignments_for_student(current_user: dict) -> list[dict]:
        uid = int(current_user["user_id"])
        rows = BaseRepository.fetch_all(
            """
            SELECT ca.assignment_id, ca.class_id, ca.title, ca.due_at,
                   ca.lesson_id, ca.sim_id, ca.quiz_id,
                   c.name AS class_name, c.join_code
            FROM class_assignments ca
            JOIN classrooms c ON c.class_id = ca.class_id
            JOIN classroom_members cm ON cm.class_id = c.class_id
            WHERE cm.user_id = ?
            ORDER BY ca.due_at ASC
            LIMIT 8
            """,
            (uid,),
        )
        now_utc = datetime.now(timezone.utc)
        out = []
        for r in rows:
            st = ClassroomService._compute_student_assignment_state(r, uid, now_utc)
            out.append({**r, "my_status": st})
        return out

    @staticmethod
    def build_classroom_csv(class_id: int, actor: dict) -> bytes:
        detail = ClassroomService.get_classroom_detail(class_id, actor)
        if not detail["is_teacher_view"]:
            raise HTTPException(status_code=403, detail="Chỉ giáo viên lớp hoặc Admin mới xuất được CSV tiến độ lớp.")

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Lớp học", "Mã lớp", "Nhiệm vụ", "Hạn nộp", "Học sinh", "Trạng thái", "Thời điểm nộp"])
        cls = detail["classroom"]
        for a in detail["assignments"]:
            for ms in a["member_statuses"]:
                writer.writerow([
                    sanitize_csv_cell(cls["name"]),
                    sanitize_csv_cell(cls["join_code"]),
                    sanitize_csv_cell(a["title"]),
                    sanitize_csv_cell(a["due_at"]),
                    sanitize_csv_cell(ms["full_name"]),
                    sanitize_csv_cell(ms["label"]),
                    sanitize_csv_cell(ms["submitted_at"] or ""),
                ])
        return ("\ufeff" + buf.getvalue()).encode("utf-8")
