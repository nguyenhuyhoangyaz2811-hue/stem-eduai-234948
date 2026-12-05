"""
Bộ Gợi ý Lộ trình Học tập Cá nhân hóa Đa lĩnh vực (Hybrid ML Recommender — STEM-EduAI V8.0-A).

Kết hợp trực tiếp:
  1. Dự báo Machine Learning `.joblib` (risk_level, predicted_final_score, feature_contributions)
  2. Hồ sơ lỗ hổng bậc tư duy Bloom & Điểm từng phân môn STEM
  3. Hàng đợi Ôn tập Ngắt quãng SM-2 & Sổ tay câu sai tồn đọng
  4. Tiến độ thực tế trên cả 5E STEM, 20 Phòng Lab Canvas, Học Lập trình & Tiếng Anh
Xuất chính xác Top 5 Hành động Học tập Ưu tiên có `match_score` (0..100) và lý do sư phạm minh bạch.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from app.ai_engine.ml_predictor import extract_student_features, predict_from_features
from app.repositories.base_repo import BaseRepository


def _clamp_score(val: float) -> int:
    return int(max(50, min(99, round(val))))


def get_personalized_recommendations(current_user: dict[str, Any]) -> dict[str, Any]:
    """Tính Top 5 hành động học tập ưu tiên riêng cho chính học sinh đang đăng nhập."""
    uid = int(current_user["user_id"])
    grade_level = int(current_user.get("grade_level") or 10)
    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")

    # 1. Lấy kết quả suy luận ML thật (.joblib)
    features = extract_student_features(uid)
    ml_pred = predict_from_features(features)
    risk_level = ml_pred["risk_level"]
    pred_score = float(ml_pred["predicted_final_score"])
    risk_boost = 7 if risk_level == "HIGH_RISK" else (3 if risk_level == "MEDIUM_RISK" else 0)

    # 2. Thu thập tín hiệu học tập thực tế từ SQLite (100% SQL Parameterized Query `?`)
    due_sm2 = int(
        (
            BaseRepository.fetch_one(
                "SELECT COUNT(*) AS c FROM review_cards WHERE user_id = ? AND next_review_at <= ?",
                (uid, now_str),
            )
            or {}
        ).get("c")
        or 0
    )

    unresolved_mistakes = int(features["mistake_unresolved"])
    mistake_subject_row = BaseRepository.fetch_one(
        """
        SELECT s.subject_id, s.code AS subject_code, COALESCE(d.name, s.name) AS discipline_name,
               COUNT(*) AS err_cnt
        FROM error_reflections er
        JOIN questions q ON q.question_id = er.question_id
        JOIN quizzes qz ON qz.quiz_id = q.quiz_id
        JOIN lessons l ON l.lesson_id = qz.lesson_id
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN stem_subjects s ON s.subject_id = t.subject_id
        LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
        WHERE er.user_id = ?
          AND NOT EXISTS (
            SELECT 1 FROM mistake_resolutions mr
            WHERE mr.user_id = er.user_id AND mr.question_id = er.question_id AND mr.is_mastered = 1
          )
        GROUP BY s.subject_id
        ORDER BY err_cnt DESC
        LIMIT 1
        """,
        (uid,),
    )

    # Phân môn yếu nhất theo điểm kiểm tra thực tế
    weak_subject_row = BaseRepository.fetch_one(
        """
        SELECT s.subject_id, s.code AS subject_code, s.name AS subject_name,
               AVG(qs.score) AS avg_score, COUNT(*) AS attempts
        FROM quiz_submissions qs
        JOIN quizzes qz ON qz.quiz_id = qs.quiz_id
        JOIN lessons l ON l.lesson_id = qz.lesson_id
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN stem_subjects s ON s.subject_id = t.subject_id
        WHERE qs.user_id = ?
        GROUP BY s.subject_id
        ORDER BY avg_score ASC, attempts ASC
        LIMIT 1
        """,
        (uid,),
    )
    weak_subject_id = (
        int(weak_subject_row["subject_id"])
        if weak_subject_row
        else (int(mistake_subject_row["subject_id"]) if mistake_subject_row else None)
    )
    weak_subject_score = float(weak_subject_row["avg_score"]) if weak_subject_row else features["avg_quiz_score"]

    # Tiến độ Coding & English để nhận diện học sinh chuyên Code hoặc đang cần nền tảng Tiếng Anh
    coding_done_row = BaseRepository.fetch_one(
        "SELECT COUNT(*) AS c FROM coding_progress WHERE user_id = ? AND is_completed = 1",
        (uid,),
    ) or {}
    coding_done = int(coding_done_row.get("c") or 0)

    eng_prefs = BaseRepository.fetch_one(
        "SELECT selected_category, k12_grade, comm_level, target_cert FROM english_user_prefs WHERE user_id = ?",
        (uid,),
    ) or {}

    candidates: list[dict[str, Any]] = []

    # -------------------------------------------------------------------------
    # A. KHẮC PHỤC LỖ HỔNG SỔ TAY CÂU SAI (ưu tiên cực cao khi có câu sai tồn)
    # -------------------------------------------------------------------------
    if unresolved_mistakes > 0:
        disc_hint = (
            f" (tập trung môn {mistake_subject_row['discipline_name']})"
            if mistake_subject_row and mistake_subject_row.get("discipline_name")
            else ""
        )
        score_val = _clamp_score(78 + min(14, unresolved_mistakes * 2.2) + risk_boost)
        candidates.append(
            {
                "type": "MISTAKE_REVIEW",
                "title": f"Khắc phục {unresolved_mistakes} câu sai tồn đọng trong Sổ tay",
                "subtitle": f"Sổ tay Siêu nhận thức{disc_hint}",
                "reason_vi": (
                    f"Mô hình ML ghi nhận {unresolved_mistakes} câu sai chưa làm chủ đang kéo điểm dự báo xuống; "
                    "xử lý dứt điểm giúp giảm trực tiếp rủi ro hổng kiến thức."
                ),
                "match_score": score_val,
                "target_route": "/student/mistakes",
                "badge": "Khắc phục lỗ hổng",
            }
        )

    # -------------------------------------------------------------------------
    # B. ÔN TẬP NGẮT QUÃNG SM-2 (khi có thẻ quá hạn hoặc tỷ lệ nhớ thấp)
    # -------------------------------------------------------------------------
    sm2_ret = float(features["sm2_retention_rate"])
    if due_sm2 > 0 or sm2_ret < 0.72:
        score_val = _clamp_score(72 + min(15, due_sm2 * 2.0) + (1.0 - sm2_ret) * 14 + risk_boost * 0.6)
        candidates.append(
            {
                "type": "SM2_REVIEW",
                "title": (
                    f"Ôn ngay {due_sm2} thẻ công thức SM-2 đến hạn"
                    if due_sm2 > 0
                    else "Củng cố trí nhớ dài hạn trên Thẻ SM-2"
                ),
                "subtitle": f"Tỷ lệ nhớ hiện tại: {round(sm2_ret * 100)}% · +10 XP mỗi thẻ",
                "reason_vi": (
                    f"Đường cong quên SM-2 báo {due_sm2} thẻ sắp rơi khỏi trí nhớ dài hạn "
                    f"(mức nhớ {round(sm2_ret * 100)}%); dành 5 phút ôn giúp cải thiện độ vững công thức."
                ),
                "match_score": score_val,
                "target_route": "/student/review",
                "badge": "Ôn tập SM-2",
            }
        )

    # -------------------------------------------------------------------------
    # C. BÀI HỌC 5E PHÙ HỢP MÔN YẾU NHẤT & ĐÚNG KHỐI LỚP
    # -------------------------------------------------------------------------
    lesson_row = BaseRepository.fetch_one(
        """
        SELECT l.lesson_id, l.title, t.title AS topic_title, t.grade_level,
               s.subject_id, s.code AS subject_code, COALESCE(d.name, s.name) AS discipline_name
        FROM lessons l
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN stem_subjects s ON s.subject_id = t.subject_id
        LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
        LEFT JOIN lesson_progress lp ON lp.lesson_id = l.lesson_id AND lp.user_id = ?
        WHERE l.status = 'PUBLISHED' AND COALESCE(lp.is_completed, 0) = 0
        ORDER BY
            CASE WHEN ? IS NOT NULL AND s.subject_id = ? THEN 0 ELSE 1 END ASC,
            ABS(t.grade_level - ?) ASC,
            l.lesson_id ASC
        LIMIT 1
        """,
        (uid, weak_subject_id, weak_subject_id, grade_level),
    )
    if lesson_row:
        weak_match = weak_subject_id is not None and int(lesson_row["subject_id"]) == weak_subject_id
        bloom_gap = max(0.0, 0.85 - float(features["bloom_apply_accuracy"]))
        score_val = _clamp_score(
            74
            + (9 if weak_match and weak_subject_score < 7.5 else 3)
            + bloom_gap * 16
            + (4 if int(lesson_row["grade_level"]) == grade_level else 0)
        )
        candidates.append(
            {
                "type": "LESSON_5E",
                "title": lesson_row["title"],
                "subtitle": f"Bài 5E · {lesson_row['discipline_name']} · Lớp {lesson_row['grade_level']}",
                "reason_vi": (
                    f"Củng cố trực tiếp phân môn {lesson_row['discipline_name']} "
                    f"(điểm TB hiện {weak_subject_score:.1f}/10, độ chính xác bậc Vận dụng {round(features['bloom_apply_accuracy'] * 100)}%) "
                    f"phù hợp khối Lớp {grade_level}."
                    if weak_match
                    else f"Bài học 5E tiếp theo sát khối Lớp {grade_level} giúp tăng tỷ lệ hoàn thành lộ trình STEM."
                ),
                "match_score": score_val,
                "target_route": f"/lessons/{lesson_row['lesson_id']}",
                "badge": f"Bài 5E · Lớp {lesson_row['grade_level']}",
            }
        )

    # -------------------------------------------------------------------------
    # D. PHÒNG THÍ NGHIỆM ẢO CANVAS 60 FPS (ƯU TIÊN PHÒNG CHƯA TRẢI NGHIỆM / MÔN YẾU)
    # -------------------------------------------------------------------------
    sim_row = BaseRepository.fetch_one(
        """
        SELECT sim.sim_id, sim.title, sim.sim_type, t.grade_level,
               s.subject_id, COALESCE(d.name, s.name) AS discipline_name,
               (SELECT COUNT(*) FROM sim_interactions si WHERE si.user_id = ? AND si.sim_id = sim.sim_id) AS user_runs
        FROM simulations sim
        JOIN lessons l ON l.lesson_id = sim.lesson_id
        JOIN topics t ON t.topic_id = l.topic_id
        JOIN stem_subjects s ON s.subject_id = t.subject_id
        LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
        ORDER BY
            CASE WHEN user_runs = 0 THEN 0 ELSE 1 END ASC,
            CASE WHEN ? IS NOT NULL AND s.subject_id = ? THEN 0 ELSE 1 END ASC,
            ABS(t.grade_level - ?) ASC,
            sim.sim_id ASC
        LIMIT 1
        """,
        (uid, weak_subject_id, weak_subject_id, grade_level),
    )
    if sim_row:
        sim_bonus = 10 if features["sim_sessions"] < 6 else 4
        score_val = _clamp_score(70 + sim_bonus + max(0.0, 0.8 - features["bloom_apply_accuracy"]) * 14)
        candidates.append(
            {
                "type": "SIMULATION_LAB",
                "title": sim_row["title"],
                "subtitle": f"Phòng Lab Canvas 60 FPS · {sim_row['discipline_name']}",
                "reason_vi": (
                    f"Bạn mới thực hành {int(features['sim_sessions'])} phiên Lab; thí nghiệm trực quan giúp hiểu sâu "
                    f"bản chất công thức môn {sim_row['discipline_name']} ở bậc Vận dụng."
                    if features["sim_sessions"] < 6
                    else f"Mở rộng thực nghiệm trực quan môn {sim_row['discipline_name']} để củng cố trực giác khoa học."
                ),
                "match_score": score_val,
                "target_route": f"/simulations/{sim_row['sim_id']}",
                "badge": "Phòng Lab ảo",
            }
        )

    # -------------------------------------------------------------------------
    # E. HỌC LẬP TRÌNH (THEO TIẾN ĐỘ NHÁNH ĐANG HỌC HOẶC KHỞI ĐẦU PHÙ HỢP CẤP HỌC)
    # -------------------------------------------------------------------------
    coding_row = BaseRepository.fetch_one(
        """
        SELECT cl.lesson_id, cl.slug, cl.title, cl.level_code, ct.name AS track_name,
               (SELECT COUNT(*) FROM coding_progress cp2
                JOIN coding_lessons cl2 ON cl2.lesson_id = cp2.lesson_id
                WHERE cp2.user_id = ? AND cl2.track_id = cl.track_id AND cp2.is_completed = 1) AS track_done
        FROM coding_lessons cl
        JOIN coding_tracks ct ON ct.track_id = cl.track_id
        LEFT JOIN coding_progress cp ON cp.lesson_id = cl.lesson_id AND cp.user_id = ?
        WHERE COALESCE(cp.is_completed, 0) = 0
        ORDER BY
            CASE WHEN track_done > 0 THEN 0 ELSE 1 END ASC,
            track_done DESC,
            CASE
                WHEN ? <= 9 AND cl.level_code IN ('PRIMARY', 'MIDDLE') THEN 0
                WHEN ? >= 10 AND cl.level_code IN ('HIGH', 'UNIVERSITY') THEN 0
                ELSE 1
            END ASC,
            cl.order_index ASC,
            cl.lesson_id ASC
        LIMIT 1
        """,
        (uid, uid, grade_level, grade_level),
    )
    if coding_row:
        coding_boost = 12 if coding_done >= 4 else (5 if coding_done > 0 else 2)
        score_val = _clamp_score(68 + coding_boost + (4 if pred_score >= 7.0 else 0))
        candidates.append(
            {
                "type": "CODING_LESSON",
                "title": coding_row["title"],
                "subtitle": f"Học Lập trình · {coding_row['track_name']} ({coding_row['level_code']})",
                "reason_vi": (
                    f"Tiếp nối mạch {coding_done} bài lập trình đã hoàn thành trên nhánh {coding_row['track_name']} "
                    "để nâng cao tư duy thuật toán."
                    if coding_done > 0
                    else f"Khởi động tư duy lập trình bài bản với nhánh {coding_row['track_name']} phù hợp khối Lớp {grade_level}."
                ),
                "match_score": score_val,
                "target_route": f"/coding/lessons/{coding_row['slug']}",
                "badge": f"Code · {coding_row['track_name']}",
            }
        )

    # -------------------------------------------------------------------------
    # F. TIẾNG ANH TOÀN DIỆN (THEO CẤP ĐỘ GIAO TIẾP / KHỐI LỚP / CHỨNG CHỈ)
    # -------------------------------------------------------------------------
    comm_level = str(eng_prefs.get("comm_level") or "ZERO")
    target_cert = str(eng_prefs.get("target_cert") or "IELTS")
    eng_grade = int(eng_prefs.get("k12_grade") or grade_level)

    eng_row = BaseRepository.fetch_one(
        """
        SELECT el.lesson_id, el.slug, el.title, el.cefr_level, el.grade_number, el.cert_code,
               et.name AS track_name, et.category
        FROM english_lessons el
        JOIN english_tracks et ON et.track_id = el.track_id
        LEFT JOIN english_progress ep ON ep.lesson_id = el.lesson_id AND ep.user_id = ?
        WHERE COALESCE(ep.is_completed, 0) = 0
        ORDER BY
            CASE
                WHEN ? = 'ZERO' AND et.category = 'COMMUNICATION' THEN 0
                WHEN el.grade_number = ? THEN 1
                WHEN el.cert_code = ? THEN 2
                WHEN et.category = 'CERTIFICATE' THEN 3
                ELSE 4
            END ASC,
            ABS(COALESCE(el.grade_number, ?) - ?) ASC,
            el.order_index ASC,
            el.lesson_id ASC
        LIMIT 1
        """,
        (uid, comm_level, eng_grade, target_cert, eng_grade, eng_grade),
    )
    if eng_row:
        eng_boost = 11 if comm_level == "ZERO" else 6
        score_val = _clamp_score(66 + eng_boost + (3 if risk_level != "LOW_RISK" else 2))
        candidates.append(
            {
                "type": "ENGLISH_LESSON",
                "title": eng_row["title"],
                "subtitle": f"Tiếng Anh · {eng_row['track_name']} ({eng_row['cefr_level']})",
                "reason_vi": (
                    "Hồ sơ Tiếng Anh đang ở mức nền tảng ZERO — hoàn thành bài giao tiếp cốt lõi giúp lấy lại căn bản nhanh chóng."
                    if comm_level == "ZERO"
                    else f"Đúng lộ trình Tiếng Anh Lớp {eng_grade} & mục tiêu {target_cert} kèm luyện phát âm từng từ."
                ),
                "match_score": score_val,
                "target_route": f"/english/lessons/{eng_row['slug']}",
                "badge": f"Tiếng Anh · {eng_row['cefr_level']}",
            }
        )

    # -------------------------------------------------------------------------
    # G. BỔ SUNG ĐẤU TRƯỜNG 5 PHÚT & TÀI LIỆU AI (ĐẢM BẢO LUÔN ĐỦ TOP 5 ĐA DẠNG)
    # -------------------------------------------------------------------------
    unimported_doc = BaseRepository.fetch_one(
        "SELECT doc_id, filename FROM study_documents WHERE user_id = ? AND sm2_imported = 0 ORDER BY doc_id DESC LIMIT 1",
        (uid,),
    )
    if unimported_doc:
        candidates.append(
            {
                "type": "DOCUMENT_AI",
                "title": f"Đẩy Flashcard từ '{unimported_doc['filename']}' sang SM-2",
                "subtitle": "Tài liệu AI cá nhân · +15 XP",
                "reason_vi": "Bạn đã tải tài liệu lên nhưng chưa nạp bộ thẻ ôn tập sang hàng đợi SM-2.",
                "match_score": _clamp_score(71 + risk_boost * 0.5),
                "target_route": "/documents",
                "badge": "Tài liệu AI",
            }
        )

    candidates.append(
        {
            "type": "DAILY_SPRINT",
            "title": "Chinh phục Đấu trường 5 phút liên môn STEM (+50 XP)",
            "subtitle": f"Chuỗi hiện tại: {int(features['study_streak_days'])} ngày liên tiếp",
            "reason_vi": (
                "Duy trì chuỗi học mỗi ngày bằng 5 câu hỏi nhanh giúp giữ phản xạ kiến thức ổn định."
                if features["study_streak_days"] >= 3
                else "Khởi động lại chuỗi ngày học bằng 5 câu hỏi nhanh liên môn để cải thiện chỉ số chuyên cần ML."
            ),
            "match_score": _clamp_score(64 + (9 if features["study_streak_days"] < 3 else 3)),
            "target_route": "/student/arena",
            "badge": "Đấu trường +50 XP",
        }
    )

    candidates.sort(key=lambda item: item["match_score"], reverse=True)
    top5 = candidates[:5]

    if risk_level == "HIGH_RISK":
        strategy = (
            f"Ưu tiên vá lỗ hổng cấp bách: xử lý câu sai tồn và thẻ SM-2 quá hạn trước khi tăng tốc bài mới "
            f"(dự báo hiện tại {pred_score:.1f}/10)."
        )
    elif risk_level == "MEDIUM_RISK":
        strategy = (
            f"Chiến lược bứt phá từ mức Cần củng cố ({pred_score:.1f}/10) lên nhóm An toàn ≥ 7.5: "
            "kết hợp ôn SM-2 với bài 5E và thực hành Phòng Lab."
        )
    else:
        strategy = (
            f"Phong độ vững vàng ({pred_score:.1f}/10 — Ổn định): mở rộng liên môn STEM, Lập trình và Tiếng Anh "
            "để duy trì đỉnh cao."
        )

    return {
        "user_id": uid,
        "username": current_user["username"],
        "risk_level": risk_level,
        "risk_label_vi": ml_pred["risk_label_vi"],
        "predicted_final_score": pred_score,
        "actionable_gain": ml_pred["actionable_gain"],
        "strategy_summary_vi": strategy,
        "recommendations": top5,
    }
