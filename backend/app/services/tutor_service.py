"""
Service nghiệp vụ cho Gia sư AI Agentic Pro "Pando AI Tutor" (STEM-EduAI V8.2):
- Hội thoại đa lượt (Multi-Turn Memory), 12 ý định NLP `.joblib`, Slot Extractor, Hybrid Dense-Sparse RAG & Reasoning Trace.
- Mini-Quiz tương tác ngay trong chat (không lộ đáp án trước khi nộp, +10 XP tối đa 5 lượt/ngày).
- Tool-Calling 1 chạm tạo thẻ SM-2 (`review_cards` chống trùng lặp).
- Vòng lặp Active Learning (Human-in-the-Loop): tự động thu thập câu tin cậy thấp (< 0.65) hoặc bị góp ý (-1),
  cho Admin gán nhãn chuẩn và gộp huấn luyện lại `pando_intent_bundle.joblib`.
- Bảo toàn 100% Kế hoạch 1/3/7 ngày, Nhắc nhở chủ động, chống IDOR (403 + BLOCK_403) & 100% SQL `?`.
"""

from __future__ import annotations

import json
import time
from datetime import date, datetime, timedelta, timezone
from typing import Any

from fastapi import HTTPException

from app.ai_engine import tutor_agent, tutor_intent_trainer, tutor_slot_extractor
from app.core.database import get_db_connection
from app.core.sanitizer import sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.tutor import (
    TutorActiveSampleReviewRequest,
    TutorChatRequest,
    TutorFeedbackRequest,
    TutorPlanGenerateRequest,
    TutorQuickFlashcardRequest,
    TutorQuizAnswerRequest,
    TutorTeacherDraftCreateRequest,
    TutorTeacherQuickAssignmentRequest,
)
from app.services.classroom_service import _assert_class_access
from app.services.gamification_service import GamificationService

MAX_DAILY_PLAN_ITEM_XP_SLOTS = 5
XP_PER_PLAN_ITEM = 10
MAX_DAILY_MINI_QUIZ_XP_SLOTS = 5
XP_PER_MINI_QUIZ = 10
LOW_CONFIDENCE_ACTIVE_THRESHOLD = 0.65


def _safe_json_loads(raw: Any, fallback: Any) -> Any:
    if not raw:
        return fallback
    if isinstance(raw, (list, dict)):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return fallback


class TutorService:
    @staticmethod
    def _count_daily_xp_slots(user_id: int, event_type: str, today_iso: str) -> int:
        row = BaseRepository.fetch_one(
            """
            SELECT COUNT(*) AS cnt
            FROM xp_events
            WHERE user_id = ?
              AND event_type = ?
              AND SUBSTR(created_at, 1, 10) = ?
            """,
            (user_id, event_type, today_iso),
        )
        return int((row or {}).get("cnt") or 0)

    @staticmethod
    def _format_plan(plan_row: dict[str, Any]) -> dict[str, Any]:
        items = BaseRepository.fetch_all(
            """
            SELECT item_id, plan_id, day_number, task_title, task_detail,
                   estimated_minutes, target_route, is_completed, completed_at
            FROM tutor_plan_items
            WHERE plan_id = ?
            ORDER BY day_number ASC, item_id ASC
            """,
            (plan_row["plan_id"],),
        )
        formatted_items = [{**it, "is_completed": bool(it["is_completed"])} for it in items]
        total = len(formatted_items)
        done = sum(1 for it in formatted_items if it["is_completed"])
        pct = int(round((done / total) * 100)) if total > 0 else 0
        return {
            "plan_id": int(plan_row["plan_id"]),
            "title": plan_row["title"],
            "duration_days": int(plan_row["duration_days"]),
            "goal_focus": plan_row.get("goal_focus") or "BALANCED",
            "summary_vi": plan_row.get("summary_vi") or "",
            "is_active": bool(plan_row.get("is_active", 1)),
            "created_at": plan_row.get("created_at"),
            "total_items": total,
            "done_items": done,
            "progress_pct": pct,
            "items": formatted_items,
        }

    @staticmethod
    def get_active_plan(current_user: dict[str, Any]) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        today_iso = date.today().isoformat()
        row = BaseRepository.fetch_one(
            """
            SELECT plan_id, user_id, title, duration_days, goal_focus, summary_vi, is_active, created_at
            FROM tutor_study_plans
            WHERE user_id = ? AND is_active = 1
            ORDER BY plan_id DESC
            LIMIT 1
            """,
            (uid,),
        )
        active_plan = TutorService._format_plan(row) if row else None
        slots = min(
            MAX_DAILY_PLAN_ITEM_XP_SLOTS,
            TutorService._count_daily_xp_slots(uid, "TUTOR_PLAN_ITEM", today_iso),
        )
        return {
            "active_plan": active_plan,
            "daily_xp_slots_used": slots,
            "daily_xp_slots_max": MAX_DAILY_PLAN_ITEM_XP_SLOTS,
        }

    @staticmethod
    def generate_plan(payload: TutorPlanGenerateRequest, current_user: dict[str, Any]) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        ctx = tutor_agent.build_live_tutor_context(current_user)
        title, summary_vi, items = tutor_agent.build_personalized_plan_items(
            ctx,
            duration_days=payload.duration_days,
            goal_focus=payload.goal_focus,
        )
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = get_db_connection()
        try:
            conn.execute(
                "UPDATE tutor_study_plans SET is_active = 0 WHERE user_id = ? AND is_active = 1",
                (uid,),
            )
            cur = conn.execute(
                """
                INSERT INTO tutor_study_plans (user_id, title, duration_days, goal_focus, summary_vi, is_active, created_at)
                VALUES (?, ?, ?, ?, ?, 1, ?)
                """,
                (uid, title, int(payload.duration_days), payload.goal_focus, summary_vi, now_str),
            )
            plan_id = int(cur.lastrowid)
            for it in items:
                conn.execute(
                    """
                    INSERT INTO tutor_plan_items (
                        plan_id, day_number, task_title, task_detail,
                        estimated_minutes, target_route, is_completed
                    )
                    VALUES (?, ?, ?, ?, ?, ?, 0)
                    """,
                    (
                        plan_id,
                        int(it["day_number"]),
                        it["task_title"],
                        it.get("task_detail") or "",
                        int(it.get("estimated_minutes") or 15),
                        it.get("target_route") or "/student/home",
                    ),
                )
            conn.commit()
            plan_row = conn.execute(
                "SELECT * FROM tutor_study_plans WHERE plan_id = ?",
                (plan_id,),
            ).fetchone()
        finally:
            conn.close()

        return TutorService._format_plan(dict(plan_row))

    @staticmethod
    def toggle_plan_item(
        item_id: int,
        is_completed: bool,
        current_user: dict[str, Any],
        ip_address: str = "127.0.0.1",
    ) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        row = BaseRepository.fetch_one(
            """
            SELECT i.item_id, i.plan_id, i.task_title, i.is_completed, p.user_id AS owner_id
            FROM tutor_plan_items i
            JOIN tutor_study_plans p ON p.plan_id = i.plan_id
            WHERE i.item_id = ?
            """,
            (item_id,),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhiệm vụ kế hoạch yêu cầu.")

        if int(row["owner_id"]) != uid:
            BaseRepository.log_audit(
                uid,
                "BLOCK_403",
                "tutor_plan_items",
                item_id,
                f"Chặn IDOR: user #{uid} cố cập nhật nhiệm vụ #{item_id} của user #{row['owner_id']}",
                ip_address=ip_address,
            )
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền truy cập hoặc chỉnh sửa kế hoạch học tập của người dùng khác.",
            )

        now_local = datetime.now()
        now_str = now_local.strftime("%Y-%m-%d %H:%M:%S")
        today_iso = now_local.date().isoformat()
        completed_val = 1 if is_completed else 0
        completed_at = now_str if is_completed else None

        BaseRepository.execute(
            """
            UPDATE tutor_plan_items
            SET is_completed = ?, completed_at = ?
            WHERE item_id = ?
            """,
            (completed_val, completed_at, item_id),
        )

        xp_awarded = 0
        xp_note = ""
        slots_before = TutorService._count_daily_xp_slots(uid, "TUTOR_PLAN_ITEM", today_iso)
        if is_completed:
            ref_key = f"tutor_plan_item:{item_id}"
            already_rewarded = BaseRepository.fetch_one(
                "SELECT event_id FROM xp_events WHERE user_id = ? AND event_type = 'TUTOR_PLAN_ITEM' AND reference_key = ?",
                (uid, ref_key),
            )
            if already_rewarded:
                xp_note = "Nhiệm vụ này đã nhận XP trước đó."
            elif slots_before >= MAX_DAILY_PLAN_ITEM_XP_SLOTS:
                xp_note = (
                    f"Đã đạt giới hạn {MAX_DAILY_PLAN_ITEM_XP_SLOTS}/{MAX_DAILY_PLAN_ITEM_XP_SLOTS} "
                    "lượt nhận XP hoàn thành nhiệm vụ kế hoạch hôm nay."
                )
            else:
                BaseRepository.execute(
                    """
                    INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description, created_at)
                    VALUES (?, 'TUTOR_PLAN_ITEM', ?, ?, ?, ?)
                    """,
                    (
                        uid,
                        XP_PER_PLAN_ITEM,
                        ref_key,
                        f"Hoàn thành nhiệm vụ kế hoạch Pando: {row['task_title'][:90]}",
                        now_str,
                    ),
                )
                xp_awarded = XP_PER_PLAN_ITEM
                xp_note = f"Hoàn thành nhiệm vụ kế hoạch! Cộng +{XP_PER_PLAN_ITEM} XP."

        plan_row = BaseRepository.fetch_one(
            "SELECT * FROM tutor_study_plans WHERE plan_id = ?",
            (row["plan_id"],),
        )
        active_plan = TutorService._format_plan(plan_row) if plan_row else None
        updated_item = next(
            (it for it in (active_plan["items"] if active_plan else []) if it["item_id"] == item_id),
            None,
        )
        slots_after = min(MAX_DAILY_PLAN_ITEM_XP_SLOTS, slots_before + (1 if xp_awarded > 0 else 0))

        return {
            "item": updated_item,
            "xp_awarded": xp_awarded,
            "xp_note": xp_note,
            "daily_xp_slots_used": slots_after,
            "daily_xp_slots_max": MAX_DAILY_PLAN_ITEM_XP_SLOTS,
            "total_xp": GamificationService.get_total_xp(uid),
            "active_plan": active_plan,
        }

    @staticmethod
    def get_history(current_user: dict[str, Any], limit: int = 30) -> list[dict[str, Any]]:
        uid = int(current_user["user_id"])
        safe_limit = max(1, min(60, int(limit)))
        rows = BaseRepository.fetch_all(
            """
            SELECT m.msg_id, m.role, m.content, m.intent, m.confidence, m.pando_mood,
                   m.action_links_json, m.citations_json, m.reasoning_json,
                   m.interactive_quiz_json, m.tool_cards_json,
                   m.teacher_draft_json, m.quick_assignment_json, COALESCE(m.rbac_guarded, 0) AS rbac_guarded,
                   m.current_route, m.ai_source, m.created_at,
                   f.rating AS user_rating
            FROM tutor_messages m
            LEFT JOIN tutor_feedback f ON f.msg_id = m.msg_id AND f.user_id = m.user_id
            WHERE m.user_id = ?
            ORDER BY m.msg_id DESC
            LIMIT ?
            """,
            (uid, safe_limit),
        )
        rows.reverse()
        items: list[dict[str, Any]] = []
        for r in rows:
            intent_code = r.get("intent")
            intent_meta = tutor_intent_trainer.INTENT_META_VI.get(intent_code or "", {})
            items.append(
                {
                    "msg_id": int(r["msg_id"]),
                    "role": r["role"],
                    "content": r["content"],
                    "intent": intent_code,
                    "intent_label_vi": intent_meta.get("label_vi") if intent_code else None,
                    "confidence": float(r["confidence"]) if r.get("confidence") is not None else None,
                    "pando_mood": r.get("pando_mood") or "wave",
                    "action_links": _safe_json_loads(r.get("action_links_json"), []),
                    "citations": _safe_json_loads(r.get("citations_json"), []),
                    "reasoning_trace": _safe_json_loads(r.get("reasoning_json"), None),
                    "interactive_quiz": _safe_json_loads(r.get("interactive_quiz_json"), None),
                    "tool_cards": _safe_json_loads(r.get("tool_cards_json"), []),
                    "teacher_draft_preview": _safe_json_loads(r.get("teacher_draft_json"), None),
                    "quick_assignment_payload": _safe_json_loads(r.get("quick_assignment_json"), None),
                    "rbac_guarded": bool(r.get("rbac_guarded")),
                    "user_rating": int(r["user_rating"]) if r.get("user_rating") is not None else None,
                    "current_route": r.get("current_route") or "",
                    "ai_source": r.get("ai_source") or "",
                    "created_at": r.get("created_at"),
                }
            )
        return items

    @staticmethod
    def clear_history(current_user: dict[str, Any]) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        res = BaseRepository.execute("DELETE FROM tutor_messages WHERE user_id = ?", (uid,))
        return {"deleted": int(res.get("rowcount") or 0)}

    @staticmethod
    def get_reminders(current_user: dict[str, Any]) -> dict[str, Any]:
        ctx = tutor_agent.build_live_tutor_context(current_user)
        bundle = tutor_agent.build_proactive_reminders(ctx)
        return {
            **bundle,
            "role": ctx["role"],
            "streak_days": ctx["streak_days"],
            "due_sm2": ctx["due_sm2"],
            "unresolved_mistakes": ctx["unresolved_mistakes"],
            "focus_today_min": ctx["focus_today_min"],
        }

    @staticmethod
    def chat(payload: TutorChatRequest, current_user: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        uid = int(current_user["user_id"])
        clean_msg = (sanitize_text(payload.message) or "").strip()[:1000]
        if not clean_msg:
            clean_msg = "Xin chào Pando!"
        clean_route = (sanitize_text(payload.current_route or "/student/home") or "/student/home").strip()[:160]
        clean_ctx_title = (sanitize_text(payload.context_title or "") or "").strip()[:160]

        recent_history = TutorService.get_history(current_user, limit=10)
        memory = tutor_agent.resolve_conversation_memory(recent_history)
        slots = tutor_slot_extractor.extract_slots(clean_msg)
        raw_intent_res = tutor_intent_trainer.predict_intent(
            clean_msg,
            current_route=clean_route,
            has_prior_context=memory["has_memory"],
        )
        intent_res = tutor_agent.disambiguate_intent_with_slots(clean_msg, raw_intent_res, slots)
        ctx = tutor_agent.build_live_tutor_context(current_user)

        def _create_plan_bridge(days: int, focus: str) -> dict[str, Any]:
            return TutorService.generate_plan(
                TutorPlanGenerateRequest(duration_days=days, goal_focus=focus),
                current_user,
            )

        reply_obj = tutor_agent.synthesize_tutor_reply(
            message=clean_msg,
            current_route=clean_route,
            context_title=clean_ctx_title,
            ctx=ctx,
            intent_res=intent_res,
            slots=slots,
            memory=memory,
            plan_creator_fn=_create_plan_bridge,
            recent_history=recent_history,
            current_user=current_user,
        )

        latency_ms = round((time.perf_counter() - t0) * 1000.0, 1)
        reasoning_trace = {
            **reply_obj["reasoning_trace"],
            "latency_ms": latency_ms,
        }

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_db_connection()
        try:
            conn.execute(
                """
                INSERT INTO tutor_messages (
                    user_id, role, content, intent, confidence, pando_mood,
                    action_links_json, citations_json, current_route, ai_source, created_at
                )
                VALUES (?, 'user', ?, ?, ?, 'wave', '[]', '[]', ?, 'USER', ?)
                """,
                (
                    uid,
                    clean_msg,
                    intent_res["intent"],
                    float(intent_res["confidence"]),
                    clean_route,
                    now_str,
                ),
            )
            cur_ai = conn.execute(
                """
                INSERT INTO tutor_messages (
                    user_id, role, content, intent, confidence, pando_mood,
                    action_links_json, citations_json, reasoning_json,
                    interactive_quiz_json, tool_cards_json,
                    teacher_draft_json, quick_assignment_json, rbac_guarded,
                    current_route, ai_source, created_at
                )
                VALUES (?, 'assistant', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    uid,
                    reply_obj["reply_markdown"],
                    intent_res["intent"],
                    float(intent_res["confidence"]),
                    reply_obj["pando_mood"],
                    json.dumps(reply_obj["action_links"], ensure_ascii=False),
                    json.dumps(reply_obj["citations"], ensure_ascii=False),
                    json.dumps(reasoning_trace, ensure_ascii=False),
                    json.dumps(reply_obj["interactive_quiz"], ensure_ascii=False)
                    if reply_obj.get("interactive_quiz")
                    else None,
                    json.dumps(reply_obj["tool_cards"], ensure_ascii=False),
                    json.dumps(reply_obj["teacher_draft_preview"], ensure_ascii=False)
                    if reply_obj.get("teacher_draft_preview")
                    else None,
                    json.dumps(reply_obj["quick_assignment_payload"], ensure_ascii=False)
                    if reply_obj.get("quick_assignment_payload")
                    else None,
                    1 if reply_obj.get("rbac_guarded") else 0,
                    clean_route,
                    reply_obj["ai_source"],
                    now_str,
                ),
            )
            msg_id = int(cur_ai.lastrowid)

            # Tự động đẩy vào hàng đợi Active Learning khi độ tin cậy NLP < 0.65
            if float(intent_res["confidence"]) < LOW_CONFIDENCE_ACTIVE_THRESHOLD:
                conn.execute(
                    """
                    INSERT INTO tutor_active_samples (
                        msg_id, utterance_text, predicted_intent, confidence, status, created_at
                    )
                    VALUES (?, ?, ?, ?, 'PENDING', ?)
                    """,
                    (
                        msg_id,
                        clean_msg,
                        intent_res["intent"],
                        float(intent_res["confidence"]),
                        now_str,
                    ),
                )
            conn.commit()
        finally:
            conn.close()

        return {
            "message_id": msg_id,
            "reply_markdown": reply_obj["reply_markdown"],
            "intent": intent_res["intent"],
            "intent_label_vi": intent_res["intent_label_vi"],
            "confidence": float(intent_res["confidence"]),
            "pando_mood": reply_obj["pando_mood"],
            "ai_source": reply_obj["ai_source"],
            "latency_ms": latency_ms,
            "action_links": reply_obj["action_links"],
            "citations": reply_obj["citations"],
            "interactive_quiz": reply_obj["interactive_quiz"],
            "tool_cards": reply_obj["tool_cards"],
            "teacher_draft_preview": reply_obj.get("teacher_draft_preview"),
            "quick_assignment_payload": reply_obj.get("quick_assignment_payload"),
            "rbac_guarded": bool(reply_obj.get("rbac_guarded")),
            "reasoning_trace": reasoning_trace,
            "extracted_slots": slots,
            "generated_plan_id": reply_obj["generated_plan_id"],
        }

    # =========================================================================
    # AGENTIC MINI-QUIZ & QUICK SM-2 FLASHCARD TOOL (V8.2)
    # =========================================================================
    @staticmethod
    def answer_mini_quiz(payload: TutorQuizAnswerRequest, current_user: dict[str, Any]) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        row = BaseRepository.fetch_one(
            """
            SELECT q.question_id, q.content, q.correct_option, q.explanation,
                   l.lesson_id, l.title AS lesson_title
            FROM questions q
            JOIN quizzes qz ON qz.quiz_id = q.quiz_id
            JOIN lessons l ON l.lesson_id = qz.lesson_id
            WHERE q.question_id = ?
            """,
            (payload.question_id,),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy câu hỏi Mini-Quiz yêu cầu.")

        correct_opt = str(row.get("correct_option") or "").strip().upper()
        selected_opt = payload.selected_option.upper()
        is_correct = selected_opt == correct_opt

        now_local = datetime.now()
        now_str = now_local.strftime("%Y-%m-%d %H:%M:%S")
        today_iso = now_local.date().isoformat()
        slots_before = TutorService._count_daily_xp_slots(uid, "TUTOR_MINI_QUIZ", today_iso)
        xp_awarded = 0

        if is_correct:
            ref_key = f"tutor_quiz:{payload.question_id}:{today_iso}"
            exists = BaseRepository.fetch_one(
                "SELECT event_id FROM xp_events WHERE user_id = ? AND event_type = 'TUTOR_MINI_QUIZ' AND reference_key = ?",
                (uid, ref_key),
            )
            if not exists and slots_before < MAX_DAILY_MINI_QUIZ_XP_SLOTS:
                BaseRepository.execute(
                    """
                    INSERT INTO xp_events (user_id, event_type, xp_amount, reference_key, description, created_at)
                    VALUES (?, 'TUTOR_MINI_QUIZ', ?, ?, ?, ?)
                    """,
                    (
                        uid,
                        XP_PER_MINI_QUIZ,
                        ref_key,
                        f"Trả lời đúng Mini-Quiz Pando (#{payload.question_id})",
                        now_str,
                    ),
                )
                xp_awarded = XP_PER_MINI_QUIZ

        explanation = (row.get("explanation") or "").strip() or (
            f"Đáp án chính xác là **{correct_opt}**. Hãy xem lại bài *{row['lesson_title']}* để nắm thật chắc lý thuyết nền nhé!"
        )
        slots_after = min(MAX_DAILY_MINI_QUIZ_XP_SLOTS, slots_before + (1 if xp_awarded > 0 else 0))

        return {
            "question_id": int(row["question_id"]),
            "selected_option": selected_opt,
            "correct_option": correct_opt,
            "is_correct": is_correct,
            "explanation_md": explanation,
            "xp_awarded": xp_awarded,
            "daily_xp_slots_used": slots_after,
            "daily_xp_slots_max": MAX_DAILY_MINI_QUIZ_XP_SLOTS,
            "total_xp": GamificationService.get_total_xp(uid),
            "pando_mood": "cheer" if is_correct else "encourage",
            "lesson_route": f"/lessons/{row['lesson_id']}",
            "lesson_title": row["lesson_title"],
        }

    @staticmethod
    def create_quick_flashcard(payload: TutorQuickFlashcardRequest, current_user: dict[str, Any]) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        clean_front = (sanitize_text(payload.front_md) or "").strip()[:600]
        clean_back = (sanitize_text(payload.back_md) or "").strip()[:1400]
        if len(clean_front) < 3 or len(clean_back) < 3:
            raise HTTPException(status_code=422, detail="Nội dung mặt trước và mặt sau thẻ SM-2 không được trống.")

        existing = BaseRepository.fetch_one(
            """
            SELECT card_id FROM review_cards
            WHERE user_id = ? AND LOWER(TRIM(front_md)) = LOWER(TRIM(?))
            LIMIT 1
            """,
            (uid, clean_front),
        )
        if existing:
            return {
                "created": False,
                "duplicate": True,
                "card_id": int(existing["card_id"]),
                "message_vi": "Thẻ kiến thức này đã có sẵn trong hàng đợi ôn tập SM-2 của bạn.",
            }

        now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        res = BaseRepository.execute(
            """
            INSERT INTO review_cards (
                user_id, subject_id, source_type, front_md, back_md,
                ease_factor, interval_days, repetitions, next_review_at
            )
            VALUES (?, ?, 'FLASHCARD', ?, ?, 2.5, 0, 0, ?)
            """,
            (uid, int(payload.subject_id), clean_front, clean_back, now_utc),
        )
        return {
            "created": True,
            "duplicate": False,
            "card_id": int(res["lastrowid"]),
            "message_vi": "Đã lưu thành công vào hàng đợi ôn tập ngắt quãng SM-2!",
        }

    # =========================================================================
    # FEEDBACK & ACTIVE LEARNING (HUMAN-IN-THE-LOOP — V8.2)
    # =========================================================================
    @staticmethod
    def submit_feedback(
        payload: TutorFeedbackRequest,
        current_user: dict[str, Any],
        ip_address: str = "127.0.0.1",
    ) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        msg_row = BaseRepository.fetch_one(
            """
            SELECT msg_id, user_id, role, intent, confidence
            FROM tutor_messages
            WHERE msg_id = ?
            """,
            (payload.msg_id,),
        )
        if not msg_row:
            raise HTTPException(status_code=404, detail="Không tìm thấy tin nhắn cần đánh giá.")

        if int(msg_row["user_id"]) != uid:
            BaseRepository.log_audit(
                uid,
                "BLOCK_403",
                "tutor_messages",
                payload.msg_id,
                f"Chặn IDOR: user #{uid} cố đánh giá tin nhắn #{payload.msg_id} của user #{msg_row['user_id']}",
                ip_address=ip_address,
            )
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền đánh giá tin nhắn thuộc người dùng khác.",
            )

        clean_comment = (sanitize_text(payload.comment or "") or "").strip()[:300]
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = get_db_connection()
        queued = False
        try:
            conn.execute(
                """
                INSERT INTO tutor_feedback (msg_id, user_id, rating, comment, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(msg_id, user_id) DO UPDATE SET
                    rating = excluded.rating,
                    comment = excluded.comment,
                    created_at = excluded.created_at
                """,
                (payload.msg_id, uid, int(payload.rating), clean_comment, now_str),
            )

            # Nếu người dùng báo "Chưa đúng ý" (-1), tự động đưa câu hỏi gốc vào hàng đợi Active Learning
            if int(payload.rating) == -1:
                existing_sample = conn.execute(
                    "SELECT sample_id FROM tutor_active_samples WHERE msg_id = ?",
                    (payload.msg_id,),
                ).fetchone()
                if not existing_sample:
                    user_msg = conn.execute(
                        """
                        SELECT content, intent, confidence
                        FROM tutor_messages
                        WHERE user_id = ? AND role = 'user' AND msg_id < ?
                        ORDER BY msg_id DESC
                        LIMIT 1
                        """,
                        (uid, payload.msg_id),
                    ).fetchone()
                    utterance = (user_msg["content"] if user_msg else "") or clean_comment or "Câu hỏi chưa rõ"
                    pred_intent = (msg_row["intent"] or (user_msg["intent"] if user_msg else "GREETING_META"))
                    conf = float(msg_row["confidence"] or 0.5)
                    conn.execute(
                        """
                        INSERT INTO tutor_active_samples (
                            msg_id, utterance_text, predicted_intent, confidence, status, created_at
                        )
                        VALUES (?, ?, ?, ?, 'PENDING', ?)
                        """,
                        (payload.msg_id, utterance[:500], pred_intent, conf, now_str),
                    )
                    queued = True
                else:
                    queued = True
            conn.commit()
        finally:
            conn.close()

        return {
            "msg_id": payload.msg_id,
            "rating": int(payload.rating),
            "queued_for_active_learning": queued,
        }

    @staticmethod
    def get_active_learning_queue(limit: int = 30) -> dict[str, Any]:
        safe_limit = max(1, min(100, int(limit)))
        fb_agg = BaseRepository.fetch_one(
            """
            SELECT COUNT(*) AS total_fb,
                   COALESCE(SUM(CASE WHEN rating = 1 THEN 1 ELSE 0 END), 0) AS helpful_cnt,
                   COALESCE(SUM(CASE WHEN rating = -1 THEN 1 ELSE 0 END), 0) AS unhelpful_cnt
            FROM tutor_feedback
            """
        ) or {}
        total_fb = int(fb_agg.get("total_fb") or 0)
        helpful_cnt = int(fb_agg.get("helpful_cnt") or 0)
        unhelpful_cnt = int(fb_agg.get("unhelpful_cnt") or 0)
        helpful_rate = round((helpful_cnt / total_fb) * 100.0, 1) if total_fb > 0 else 100.0

        sample_agg = BaseRepository.fetch_one(
            """
            SELECT
                COALESCE(SUM(CASE WHEN status = 'PENDING' THEN 1 ELSE 0 END), 0) AS pending_cnt,
                COALESCE(SUM(CASE WHEN status = 'APPROVED' THEN 1 ELSE 0 END), 0) AS approved_cnt,
                COALESCE(SUM(CASE WHEN status = 'IGNORED' THEN 1 ELSE 0 END), 0) AS ignored_cnt
            FROM tutor_active_samples
            """
        ) or {}

        items = BaseRepository.fetch_all(
            """
            SELECT s.sample_id, s.msg_id, s.utterance_text, s.predicted_intent, s.confidence,
                   s.corrected_intent, s.status, s.created_at, s.reviewed_at,
                   u.username AS reviewed_by_username
            FROM tutor_active_samples s
            LEFT JOIN users u ON u.user_id = s.reviewed_by
            ORDER BY CASE WHEN s.status = 'PENDING' THEN 0 ELSE 1 END, s.sample_id DESC
            LIMIT ?
            """,
            (safe_limit,),
        )

        return {
            "stats": {
                "total_feedback": total_fb,
                "helpful_count": helpful_cnt,
                "unhelpful_count": unhelpful_cnt,
                "helpful_rate_pct": helpful_rate,
                "pending_samples": int(sample_agg.get("pending_cnt") or 0),
                "approved_samples": int(sample_agg.get("approved_cnt") or 0),
                "ignored_samples": int(sample_agg.get("ignored_cnt") or 0),
            },
            "items": items,
            "intent_labels": [
                {"code": code, "label_vi": tutor_intent_trainer.INTENT_META_VI[code]["label_vi"]}
                for code in tutor_intent_trainer.INTENT_LABELS
            ],
        }

    @staticmethod
    def review_active_sample(
        sample_id: int,
        payload: TutorActiveSampleReviewRequest,
        admin_user: dict[str, Any],
        ip_address: str = "127.0.0.1",
    ) -> dict[str, Any]:
        row = BaseRepository.fetch_one(
            "SELECT sample_id, predicted_intent FROM tutor_active_samples WHERE sample_id = ?",
            (sample_id,),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy mẫu Active Learning yêu cầu.")

        corrected = payload.corrected_intent
        if payload.status == "APPROVED":
            if not corrected or corrected not in tutor_intent_trainer.INTENT_LABELS:
                raise HTTPException(
                    status_code=422,
                    detail=f"Khi duyệt APPROVED phải chọn đúng 1 trong {len(tutor_intent_trainer.INTENT_LABELS)} nhãn ý định hợp lệ.",
                )

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        BaseRepository.execute(
            """
            UPDATE tutor_active_samples
            SET corrected_intent = ?, status = ?, reviewed_by = ?, reviewed_at = ?
            WHERE sample_id = ?
            """,
            (corrected, payload.status, admin_user["user_id"], now_str, sample_id),
        )
        BaseRepository.log_audit(
            admin_user["user_id"],
            "REVIEW_ACTIVE_SAMPLE",
            "tutor_active_samples",
            sample_id,
            f"Admin duyệt mẫu #{sample_id}: status={payload.status}, corrected_intent={corrected}",
            ip_address=ip_address,
        )
        updated = BaseRepository.fetch_one(
            "SELECT * FROM tutor_active_samples WHERE sample_id = ?",
            (sample_id,),
        )
        return {"sample": updated}

    @staticmethod
    def get_intent_metrics() -> dict[str, Any]:
        return tutor_intent_trainer.get_intent_metrics()

    @staticmethod
    def retrain_intent_model(seed: int, admin_user: dict[str, Any], ip_address: str = "127.0.0.1") -> dict[str, Any]:
        approved_rows = BaseRepository.fetch_all(
            """
            SELECT utterance_text, corrected_intent
            FROM tutor_active_samples
            WHERE status = 'APPROVED' AND corrected_intent IS NOT NULL
            ORDER BY sample_id ASC
            """
        )
        extra_samples = [
            {"text": r["utterance_text"], "intent": r["corrected_intent"]}
            for r in approved_rows
        ]
        metrics = tutor_intent_trainer.train_and_save_intent_model(
            seed=seed,
            extra_db_samples=extra_samples,
        )
        BaseRepository.log_audit(
            admin_user["user_id"],
            "RETRAIN_TUTOR_INTENT",
            "pando_intent_bundle",
            None,
            (
                f"Huấn luyện lại 4 thuật toán NLP Pando (.joblib): {metrics['selected_model']}, "
                f"Acc={metrics['accuracy']}, Macro-F1={metrics['macro_f1']}, "
                f"active_samples_used={metrics['active_samples_used']}, seed={seed}"
            ),
            ip_address=ip_address,
        )
        return metrics

    # =========================================================================
    # PANDO TEACHER COPILOT — KHO BẢN NHÁP, GIAO BÀI 1 CHẠM & TỔNG QUAN (V8.3)
    # =========================================================================
    @staticmethod
    def list_teacher_drafts(current_user: dict[str, Any], limit: int = 40) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        safe_limit = max(1, min(100, int(limit)))
        items = BaseRepository.fetch_all(
            """
            SELECT draft_id, teacher_id, draft_type, title, subject_tag,
                   grade_level, target_student_name, content_markdown, created_at
            FROM tutor_teacher_drafts
            WHERE teacher_id = ?
            ORDER BY draft_id DESC
            LIMIT ?
            """,
            (uid, safe_limit),
        )
        return {"items": items, "total": len(items)}

    @staticmethod
    def create_teacher_draft(
        payload: TutorTeacherDraftCreateRequest,
        current_user: dict[str, Any],
    ) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        clean_title = (sanitize_text(payload.title) or "").strip()[:220]
        clean_subj = (sanitize_text(payload.subject_tag or "") or "").strip()[:80]
        clean_student = (sanitize_text(payload.target_student_name or "") or "").strip()[:120]
        clean_md = (sanitize_text(payload.content_markdown) or "").strip()[:12000]
        if len(clean_title) < 3 or len(clean_md) < 10:
            raise HTTPException(status_code=422, detail="Tiêu đề hoặc nội dung bản nháp không hợp lệ.")

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        res = BaseRepository.execute(
            """
            INSERT INTO tutor_teacher_drafts (
                teacher_id, draft_type, title, subject_tag, grade_level,
                target_student_name, content_markdown, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                uid,
                payload.draft_type,
                clean_title,
                clean_subj,
                payload.grade_level,
                clean_student,
                clean_md,
                now_str,
            ),
        )
        draft_row = BaseRepository.fetch_one(
            "SELECT * FROM tutor_teacher_drafts WHERE draft_id = ?",
            (int(res["lastrowid"]),),
        )
        return {
            "draft": draft_row,
            "message_vi": "Đã lưu bản nháp vào Kho Giáo án & Kế hoạch của bạn!",
        }

    @staticmethod
    def delete_teacher_draft(
        draft_id: int,
        current_user: dict[str, Any],
        ip_address: str = "127.0.0.1",
    ) -> dict[str, Any]:
        uid = int(current_user["user_id"])
        row = BaseRepository.fetch_one(
            "SELECT draft_id, teacher_id, title FROM tutor_teacher_drafts WHERE draft_id = ?",
            (draft_id,),
        )
        if not row:
            raise HTTPException(status_code=404, detail="Không tìm thấy bản nháp yêu cầu.")

        if int(row["teacher_id"]) != uid:
            BaseRepository.log_audit(
                uid,
                "BLOCK_403",
                "tutor_teacher_drafts",
                draft_id,
                f"Chặn IDOR: user #{uid} cố xóa bản nháp #{draft_id} của giáo viên #{row['teacher_id']}",
                ip_address=ip_address,
            )
            raise HTTPException(
                status_code=403,
                detail="Bạn không có quyền xóa bản nháp giáo án của giáo viên khác.",
            )

        BaseRepository.execute("DELETE FROM tutor_teacher_drafts WHERE draft_id = ?", (draft_id,))
        return {"deleted": True, "draft_id": draft_id}

    @staticmethod
    def create_teacher_quick_assignment(
        payload: TutorTeacherQuickAssignmentRequest,
        current_user: dict[str, Any],
        ip_address: str = "127.0.0.1",
    ) -> dict[str, Any]:
        cls = _assert_class_access(payload.classroom_id, current_user, require_owner=True)
        uid = int(current_user["user_id"])
        clean_title = (sanitize_text(payload.title) or "").strip()[:200]
        clean_desc = (sanitize_text(payload.description or "") or "").strip()[:2000]
        if len(clean_title) < 3:
            raise HTTPException(status_code=422, detail="Tiêu đề nhiệm vụ lớp học quá ngắn.")

        # Xác thực khóa ngoại an toàn cho học liệu đính kèm (nếu có)
        lesson_id = payload.linked_lesson_id
        if lesson_id is not None:
            if not BaseRepository.fetch_one("SELECT lesson_id FROM lessons WHERE lesson_id = ?", (lesson_id,)):
                lesson_id = None
        sim_id = payload.linked_sim_id
        if sim_id is not None:
            if not BaseRepository.fetch_one("SELECT sim_id FROM simulations WHERE sim_id = ?", (sim_id,)):
                sim_id = None
        quiz_id = payload.linked_quiz_id
        if quiz_id is not None:
            if not BaseRepository.fetch_one("SELECT quiz_id FROM quizzes WHERE quiz_id = ?", (quiz_id,)):
                quiz_id = None

        due_str = (datetime.now(timezone.utc) + timedelta(days=int(payload.due_days))).strftime("%Y-%m-%d %H:%M:%S")
        res = BaseRepository.execute(
            """
            INSERT INTO class_assignments (
                class_id, title, instructions, lesson_id, sim_id, quiz_id,
                due_at, created_by, semester, assessment_type
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload.classroom_id,
                clean_title,
                clean_desc,
                lesson_id,
                sim_id,
                quiz_id,
                due_str,
                uid,
                int(payload.semester),
                payload.assessment_type,
            ),
        )
        aid = int(res["lastrowid"])
        BaseRepository.log_audit(
            uid,
            "CREATE_ASSIGNMENT",
            "class_assignments",
            aid,
            f"Pando Teacher Copilot giao nhiệm vụ 1 chạm '{clean_title}' cho lớp #{payload.classroom_id} ({cls['join_code']})",
            ip_address=ip_address,
        )
        created = BaseRepository.fetch_one("SELECT * FROM class_assignments WHERE assignment_id = ?", (aid,))
        return {
            "assignment": created,
            "class_code": cls["join_code"],
            "classroom_route": f"/classrooms/{payload.classroom_id}",
            "message_vi": f"Đã giao nhiệm vụ '{clean_title}' cho lớp {cls['join_code']}!",
        }

    @staticmethod
    def get_teacher_overview_context(current_user: dict[str, Any]) -> dict[str, Any]:
        ctx = tutor_agent.build_live_tutor_context(current_user)
        return {
            "role": ctx["role"],
            "classrooms": ctx.get("managed_classrooms") or [],
            "classrooms_count": int(ctx.get("classrooms_count") or 0),
            "high_risk_count": len(ctx.get("high_risk_students") or []),
            "high_risk_students": [
                {
                    "user_id": s["user_id"],
                    "username": s["username"],
                    "full_name": s["full_name"],
                    "predicted_final_score": s.get("predicted_final_score"),
                    "risk_level": s.get("risk_level"),
                }
                for s in (ctx.get("high_risk_students") or [])[:6]
            ],
            "tt22_chua_dat_count": int(ctx.get("tt22_chua_dat_count") or 0),
            "unresolved_discussions_count": int(ctx.get("unresolved_discussions_count") or 0),
            "drafts_count": int(ctx.get("teacher_drafts_count") or 0),
            "pending_active_samples_count": int(ctx.get("pending_active_samples_count") or 0),
        }
