import csv
import io
from datetime import datetime, timezone
from typing import Optional
from app.core.sanitizer import sanitize_csv_cell
from app.repositories.base_repo import BaseRepository

ALL_TABLES_3NF = [
    "users",
    "stem_subjects",
    "topics",
    "lessons",
    "simulations",
    "quizzes",
    "questions",
    "sim_interactions",
    "quiz_submissions",
    "ai_recommendations",
    "audit_logs",
]
EXTENDED_V2_TABLES = [
    "lesson_progress",
    "lesson_notes",
    "mistake_resolutions",
    "error_reflections",
    "review_cards",
    "schema_migrations",
    "disciplines",
    "xp_events",
    "daily_sprints",
    "ai_chat_messages",
    "classrooms",
    "classroom_members",
    "class_assignments",
    "assignment_submissions",
    "class_discussions",
    "class_discussion_replies",
    "classroom_manual_grades",
    "coding_tracks",
    "coding_lessons",
    "coding_exercises",
    "coding_progress",
    "english_tracks",
    "english_lessons",
    "english_exercises",
    "english_progress",
    "english_user_prefs",
    "ml_training_runs",
    "study_documents",
    "english_speaking_attempts",
    "english_writing_submissions",
    "focus_sessions",
    "tutor_messages",
    "tutor_study_plans",
    "tutor_plan_items",
    "tutor_feedback",
    "tutor_active_samples",
    "tutor_teacher_drafts",
]
_ALLOWED_TABLES_WHITELIST = frozenset(ALL_TABLES_3NF + EXTENDED_V2_TABLES)


class AnalyticsService:
    @staticmethod
    def get_dashboard_analytics(
        subject_id: Optional[int] = None,
        grade_level: Optional[int] = None,
    ) -> dict:
        # Xây dựng điều kiện lọc dùng chung
        sub_where = ["1=1"]
        sub_params: list = []
        if subject_id:
            sub_where.append("t.subject_id = ?")
            sub_params.append(subject_id)
        if grade_level:
            sub_where.append("u.grade_level = ?")
            sub_params.append(grade_level)
        sub_cond = " AND ".join(sub_where)

        sim_where = ["1=1"]
        sim_params: list = []
        if subject_id:
            sim_where.append("t.subject_id = ?")
            sim_params.append(subject_id)
        if grade_level:
            sim_where.append("u.grade_level = ?")
            sim_params.append(grade_level)
        sim_cond = " AND ".join(sim_where)

        # 1. Thẻ KPI tổng quan
        student_sql = "SELECT COUNT(*) AS total FROM users WHERE role = 'STUDENT'"
        student_params: list = []
        if grade_level:
            student_sql += " AND grade_level = ?"
            student_params.append(grade_level)
        total_students = BaseRepository.fetch_one(student_sql, tuple(student_params))["total"]

        kpi_sub = BaseRepository.fetch_one(
            f"""
            SELECT COUNT(*) AS total_submissions,
                   COALESCE(ROUND(AVG(qs.score), 2), 0) AS average_score,
                   COALESCE(SUM(CASE WHEN qs.score >= q.pass_score THEN 1 ELSE 0 END), 0) AS passed_count
            FROM quiz_submissions qs
            JOIN users u ON u.user_id = qs.user_id
            JOIN quizzes q ON q.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            WHERE {sub_cond}
            """,
            tuple(sub_params),
        )

        total_sims = BaseRepository.fetch_one(
            f"""
            SELECT COUNT(*) AS total
            FROM sim_interactions si
            JOIN users u ON u.user_id = si.user_id
            JOIN simulations s ON s.sim_id = si.sim_id
            JOIN lessons l ON l.lesson_id = s.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            WHERE {sim_cond}
            """,
            tuple(sim_params),
        )["total"]

        ai_rating_row = BaseRepository.fetch_one(
            f"""
            SELECT COALESCE(ROUND(AVG(ar.user_rating), 2), 0) AS avg_rating,
                   COUNT(*) AS total_recs
            FROM ai_recommendations ar
            JOIN users u ON u.user_id = ar.user_id
            JOIN topics t ON t.topic_id = ar.topic_id
            WHERE ar.user_rating IS NOT NULL AND {sub_cond}
            """,
            tuple(sub_params),
        )

        total_subs = int(kpi_sub["total_submissions"] or 0)
        passed_cnt = int(kpi_sub["passed_count"] or 0)
        pass_rate = round((passed_cnt / total_subs) * 100, 1) if total_subs > 0 else 0.0

        # 2. Biểu đồ cột (BarChart): Điểm TB & lượt thực hành theo 4 phân môn S-T-E-M
        grade_join_sub = "AND u.grade_level = ?" if grade_level else ""
        grade_params_single = (grade_level,) if grade_level else ()

        by_subject = BaseRepository.fetch_all(
            f"""
            SELECT sub.subject_id, sub.code, sub.name, sub.accent_color,
                   COALESCE((
                       SELECT ROUND(AVG(qs.score), 2)
                       FROM quiz_submissions qs
                       JOIN users u ON u.user_id = qs.user_id
                       JOIN quizzes q ON q.quiz_id = qs.quiz_id
                       JOIN lessons l ON l.lesson_id = q.lesson_id
                       JOIN topics t ON t.topic_id = l.topic_id
                       WHERE t.subject_id = sub.subject_id {grade_join_sub}
                   ), 0) AS avg_score,
                   (
                       SELECT COUNT(*)
                       FROM quiz_submissions qs
                       JOIN users u ON u.user_id = qs.user_id
                       JOIN quizzes q ON q.quiz_id = qs.quiz_id
                       JOIN lessons l ON l.lesson_id = q.lesson_id
                       JOIN topics t ON t.topic_id = l.topic_id
                       WHERE t.subject_id = sub.subject_id {grade_join_sub}
                   ) AS submission_count,
                   (
                       SELECT COUNT(*)
                       FROM sim_interactions si
                       JOIN users u ON u.user_id = si.user_id
                       JOIN simulations s ON s.sim_id = si.sim_id
                       JOIN lessons l ON l.lesson_id = s.lesson_id
                       JOIN topics t ON t.topic_id = l.topic_id
                       WHERE t.subject_id = sub.subject_id {grade_join_sub}
                   ) AS sim_count
            FROM stem_subjects sub
            ORDER BY sub.subject_id ASC
            """,
            grade_params_single * 3,
        )

        # 3. Biểu đồ Donut (PieChart): Phân bố 4 mức năng lực AI
        comp_rows = BaseRepository.fetch_all(
            f"""
            SELECT ar.competency_level AS level, COUNT(*) AS value
            FROM ai_recommendations ar
            JOIN users u ON u.user_id = ar.user_id
            JOIN topics t ON t.topic_id = ar.topic_id
            WHERE {sub_cond}
            GROUP BY ar.competency_level
            """,
            tuple(sub_params),
        )
        comp_map = {r["level"]: int(r["value"]) for r in comp_rows}
        competency_distribution = [
            {"level": "EXCELLENT", "label": "Xuất sắc", "value": comp_map.get("EXCELLENT", 0), "color": "#10B981"},
            {"level": "GOOD", "label": "Khá tốt", "value": comp_map.get("GOOD", 0), "color": "#0EA5E9"},
            {"level": "AVERAGE", "label": "Trung bình", "value": comp_map.get("AVERAGE", 0), "color": "#F59E0B"},
            {"level": "NEEDS_SUPPORT", "label": "Cần hỗ trợ", "value": comp_map.get("NEEDS_SUPPORT", 0), "color": "#EF4444"},
        ]

        # 4. Bảng chi tiết tiến độ & kết quả từng học sinh
        st_where = ["u.role = 'STUDENT'"]
        st_params: list = []
        if grade_level:
            st_where.append("u.grade_level = ?")
            st_params.append(grade_level)

        sub_filter_extra = "AND t.subject_id = ?" if subject_id else ""
        sub_extra_param = (subject_id,) if subject_id else ()

        student_reports = BaseRepository.fetch_all(
            f"""
            SELECT u.user_id, u.username, u.full_name, u.grade_level, u.status,
                   (
                       SELECT COUNT(*)
                       FROM quiz_submissions qs
                       JOIN quizzes q ON q.quiz_id = qs.quiz_id
                       JOIN lessons l ON l.lesson_id = q.lesson_id
                       JOIN topics t ON t.topic_id = l.topic_id
                       WHERE qs.user_id = u.user_id {sub_filter_extra}
                   ) AS quiz_count,
                   COALESCE((
                       SELECT ROUND(AVG(qs.score), 2)
                       FROM quiz_submissions qs
                       JOIN quizzes q ON q.quiz_id = qs.quiz_id
                       JOIN lessons l ON l.lesson_id = q.lesson_id
                       JOIN topics t ON t.topic_id = l.topic_id
                       WHERE qs.user_id = u.user_id {sub_filter_extra}
                   ), 0) AS avg_score,
                   (
                       SELECT COUNT(*)
                       FROM sim_interactions si
                       JOIN simulations s ON s.sim_id = si.sim_id
                       JOIN lessons l ON l.lesson_id = s.lesson_id
                       JOIN topics t ON t.topic_id = l.topic_id
                       WHERE si.user_id = u.user_id {sub_filter_extra}
                   ) AS sim_count,
                   COALESCE((
                       SELECT ar.competency_level
                       FROM ai_recommendations ar
                       JOIN topics t ON t.topic_id = ar.topic_id
                       WHERE ar.user_id = u.user_id {sub_filter_extra}
                       ORDER BY ar.rec_id DESC LIMIT 1
                   ), 'CHUA_CO') AS latest_competency
            FROM users u
            WHERE {" AND ".join(st_where)}
            ORDER BY avg_score DESC, u.user_id ASC
            """,
            sub_extra_param * 4 + tuple(st_params),
        )

        # 5. Danh sách bài nộp gần nhất
        recent_submissions = BaseRepository.fetch_all(
            f"""
            SELECT qs.submission_id, u.full_name, u.grade_level, sub.code AS subject_code,
                   q.title AS quiz_title, qs.score, q.pass_score, qs.correct_count,
                   qs.total_questions, qs.time_spent_sec, qs.submitted_at
            FROM quiz_submissions qs
            JOIN users u ON u.user_id = qs.user_id
            JOIN quizzes q ON q.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            WHERE {sub_cond}
            ORDER BY qs.submission_id DESC
            LIMIT 15
            """,
            tuple(sub_params),
        )

        # 3B. Phân bố xếp loại học lực chuẩn 4 mức Thông tư 22/2021/TT-BGDĐT (Tốt – Khá – Đạt – Chưa đạt)
        from app.services.tt22_grading_service import classify_tt22_rank

        tt22_counts = {"TOT": 0, "KHA": 0, "DAT": 0, "CHUA_DAT": 0}
        for sr in student_reports:
            if int(sr.get("quiz_count") or 0) <= 0:
                continue
            rk = classify_tt22_rank(round(float(sr["avg_score"]), 1))["rank_code"]
            if rk in tt22_counts:
                tt22_counts[rk] += 1
        tt22_rank_distribution = [
            {"rank": "TOT", "label": "Tốt (≥ 8.0)", "value": tt22_counts["TOT"], "color": "#059669"},
            {"rank": "KHA", "label": "Khá (6.5–7.9)", "value": tt22_counts["KHA"], "color": "#1D4ED8"},
            {"rank": "DAT", "label": "Đạt (5.0–6.4)", "value": tt22_counts["DAT"], "color": "#D97706"},
            {"rank": "CHUA_DAT", "label": "Chưa đạt (< 5.0)", "value": tt22_counts["CHUA_DAT"], "color": "#DC2626"},
        ]

        return {
            "kpis": {
                "total_students": total_students,
                "total_submissions": total_subs,
                "average_score": float(kpi_sub["average_score"] or 0.0),
                "pass_rate_pct": pass_rate,
                "total_sim_interactions": int(total_sims or 0),
                "avg_ai_rating": float(ai_rating_row["avg_rating"] or 0.0),
            },
            "by_subject": by_subject,
            "competency_distribution": competency_distribution,
            "tt22_rank_distribution": tt22_rank_distribution,
            "student_reports": student_reports,
            "recent_submissions": recent_submissions,
        }

    @staticmethod
    def build_csv_report(
        actor: dict,
        subject_id: Optional[int] = None,
        grade_level: Optional[int] = None,
    ) -> bytes:
        """Xuất báo cáo bảng điểm CSV chuẩn UTF-8 BOM (mở Excel không lỗi font tiếng Việt)."""
        where = ["1=1"]
        params: list = []
        if subject_id:
            where.append("t.subject_id = ?")
            params.append(subject_id)
        if grade_level:
            where.append("u.grade_level = ?")
            params.append(grade_level)

        rows = BaseRepository.fetch_all(
            f"""
            SELECT qs.submission_id, u.username, u.full_name, u.grade_level,
                   sub.code AS subject_code, sub.name AS subject_name,
                   t.title AS topic_title, q.title AS quiz_title,
                   qs.score, q.pass_score, qs.correct_count, qs.total_questions,
                   qs.time_spent_sec,
                   COALESCE(ar.competency_level, 'N/A') AS competency_level,
                   COALESCE(ar.ai_source, 'N/A') AS ai_source,
                   qs.submitted_at
            FROM quiz_submissions qs
            JOIN users u ON u.user_id = qs.user_id
            JOIN quizzes q ON q.quiz_id = qs.quiz_id
            JOIN lessons l ON l.lesson_id = q.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects sub ON sub.subject_id = t.subject_id
            LEFT JOIN ai_recommendations ar ON ar.submission_id = qs.submission_id
            WHERE {" AND ".join(where)}
            ORDER BY qs.submission_id DESC
            """,
            tuple(params),
        )

        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow([
            "Mã bài nộp", "Tài khoản", "Họ tên Học sinh", "Khối lớp",
            "Mã môn", "Phân môn STEM", "Chủ đề", "Đề kiểm tra",
            "Điểm số (/10)", "Điểm đạt", "Kết quả", "Số câu đúng",
            "Tổng câu", "Thời gian làm (giây)", "Mức năng lực AI", "Nguồn AI", "Thời điểm nộp",
        ])
        for r in rows:
            passed_txt = "ĐẠT" if float(r["score"]) >= float(r["pass_score"]) else "CẦN ÔN TẬP"
            writer.writerow([
                r["submission_id"],
                sanitize_csv_cell(r["username"]),
                sanitize_csv_cell(r["full_name"]),
                r["grade_level"] or "",
                sanitize_csv_cell(r["subject_code"]),
                sanitize_csv_cell(r["subject_name"]),
                sanitize_csv_cell(r["topic_title"]),
                sanitize_csv_cell(r["quiz_title"]),
                r["score"],
                r["pass_score"],
                passed_txt,
                r["correct_count"],
                r["total_questions"],
                r["time_spent_sec"],
                sanitize_csv_cell(r["competency_level"]),
                sanitize_csv_cell(r["ai_source"]),
                sanitize_csv_cell(r["submitted_at"]),
            ])

        BaseRepository.log_audit(
            actor["user_id"], "EXPORT_CSV", "quiz_submissions", None,
            f"{actor['username']} xuất báo cáo CSV ({len(rows)} dòng, lọc subject={subject_id}, grade={grade_level})",
        )
        # Thêm UTF-8 BOM (\ufeff) để Microsoft Excel hiển thị hoàn hảo tiếng Việt có dấu
        return ("\ufeff" + buf.getvalue()).encode("utf-8")

    @staticmethod
    def build_database_backup(admin_user: dict) -> dict:
        """Sao lưu toàn bộ 11 bảng CSDL chuẩn 3NF dưới dạng gói JSON có kiểm đếm."""
        tables_data = {}
        summary = {}
        for tbl in ALL_TABLES_3NF:
            if tbl not in _ALLOWED_TABLES_WHITELIST:
                raise ValueError(f"Bảng không hợp lệ trong danh sách whitelist: {tbl}")
            if tbl == "users":
                rows = BaseRepository.fetch_all(
                    "SELECT user_id, username, email, full_name, role, grade_level, status, created_at FROM users ORDER BY user_id ASC"
                )
            else:
                rows = BaseRepository.fetch_all(f"SELECT * FROM {tbl}")
            tables_data[tbl] = rows
            summary[tbl] = len(rows)

        extended_data = {}
        extended_summary = {}
        for tbl in EXTENDED_V2_TABLES:
            if tbl not in _ALLOWED_TABLES_WHITELIST:
                raise ValueError(f"Bảng mở rộng không hợp lệ: {tbl}")
            rows = BaseRepository.fetch_all(f"SELECT * FROM {tbl}")
            extended_data[tbl] = rows
            extended_summary[tbl] = len(rows)

        BaseRepository.log_audit(
            admin_user["user_id"], "BACKUP_DB", "SYSTEM", None,
            f"Admin {admin_user['username']} sao lưu toàn bộ 11 bảng CSDL 3NF ({sum(summary.values())} bản ghi) + 3 bảng mở rộng v2.",
        )
        return {
            "project": "STEM-EduAI (Topic 125)",
            "backup_at_utc": datetime.now(timezone.utc).isoformat(),
            "exported_by": admin_user["username"],
            "table_counts": summary,
            "data": tables_data,
            "extended_table_counts": extended_summary,
            "extended_data": extended_data,
        }
