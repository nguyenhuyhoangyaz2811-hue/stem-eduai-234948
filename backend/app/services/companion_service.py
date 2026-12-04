"""
Dịch vụ Trợ lý AI Hỏi–Đáp STEM theo Ngữ cảnh (Study Companion Drawer — V4.0).
- Tự động đọc ngữ cảnh bài học 5E hoặc phòng mô phỏng đang mở trong SQLite.
- Ưu tiên gọi Groq LLM (< 4s) theo phong cách sư phạm Socratic ngắn gọn có công thức KaTeX.
- Rơi về Bộ Tri thức STEM Dự phòng (KNOWLEDGE_FALLBACK) khi chưa có API Key hoặc mất mạng.
- Chống XSS triệt để bằng sanitize_text() và chống IDOR tuyệt đối theo user_id.
"""

from __future__ import annotations

import logging
import re
from typing import Optional

import httpx

from app.core.config import settings
from app.core.sanitizer import sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.platform import CompanionAskRequest

logger = logging.getLogger(__name__)


def _load_context_metadata(context_type: str, context_id: Optional[int]) -> dict:
    if context_type == "LESSON" and context_id:
        row = BaseRepository.fetch_one(
            """
            SELECT l.lesson_id, l.title, l.content_md, l.engage_prompt,
                   t.title AS topic_title, t.grade_level, t.learning_goal,
                   s.code AS subject_code, COALESCE(d.name, s.name) AS discipline_name
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE l.lesson_id = ?
            """,
            (context_id,),
        )
        if row:
            return {"kind": "LESSON", **row}
    elif context_type == "SIMULATION" and context_id:
        row = BaseRepository.fetch_one(
            """
            SELECT sim.sim_id, sim.sim_type, sim.title, sim.guide_text,
                   l.lesson_id, l.title AS lesson_title, l.content_md,
                   t.title AS topic_title, t.grade_level, t.learning_goal,
                   s.code AS subject_code, COALESCE(d.name, s.name) AS discipline_name
            FROM simulations sim
            JOIN lessons l ON l.lesson_id = sim.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE sim.sim_id = ?
            """,
            (context_id,),
        )
        if row:
            return {"kind": "SIMULATION", **row}
    return {"kind": "GENERAL", "title": "Học tập STEM liên môn GDPT 2018"}


def _extract_formulas(markdown_text: str) -> list[str]:
    if not markdown_text:
        return []
    blocks = re.findall(r"\$\$(.+?)\$\$", markdown_text, flags=re.DOTALL)
    if blocks:
        return [b.strip() for b in blocks[:2]]
    inlines = re.findall(r"\$([^$\n]{4,80})\$", markdown_text)
    return [i.strip() for i in inlines[:2]]


def _build_knowledge_fallback(user_msg: str, ctx: dict) -> str:
    msg_low = user_msg.lower()
    title = ctx.get("title") or "Chuyên đề STEM"
    discipline = ctx.get("discipline_name") or "STEM"
    goal = ctx.get("learning_goal") or ""
    content_md = ctx.get("content_md") or ""
    engage = ctx.get("engage_prompt") or ""
    guide = ctx.get("guide_text") or ""
    formulas = _extract_formulas(content_md)

    formula_section = ""
    if formulas:
        joined = "\n\n".join(f"$${f}$$" for f in formulas)
        formula_section = f"\n\n**Công thức cốt lõi trong bài:**\n{joined}"

    if any(k in msg_low for k in ("ví dụ", "đời sống", "thực tế", "ứng dụng")):
        life_example = engage or guide or (
            f"Trong thực tiễn môn **{discipline}**, kiến thức bài *{title}* giúp giải thích và tính toán "
            "chính xác các hiện tượng tự nhiên hoặc thiết kế thiết bị đo lường quen thuộc."
        )
        return (
            f"### Ứng dụng thực tế của *{title}*\n\n"
            f"{life_example}"
            f"{formula_section}\n\n"
            "> **Câu hỏi gợi mở:** Nếu em thay đổi gấp đôi một đại lượng đầu vào trong công thức trên, kết quả thực tế sẽ thay đổi theo tỷ lệ thuận hay nghịch?"
        )

    if any(k in msg_low for k in ("sai lầm", "lỗi sai", "nhầm", "hay sai", "chú ý")):
        return (
            f"### Các lỗi thường gặp khi học *{title}* ({discipline})\n\n"
            "1. **Đổi sai đơn vị chuẩn SI** (ví dụ quên đổi cm sang m, độ sang radian hoặc mL sang L trước khi thay số).\n"
            "2. **Bỏ qua điều kiện áp dụng công thức** (ví dụ quên kiểm tra mảng đã sắp xếp trong Binary Search, quên điều kiện $a \\neq 0$ hoặc bỏ qua dấu tiêu cự $f < 0$ của thấu kính phân kỳ).\n"
            "3. **Học thuộc máy móc mà không đối chiếu thực nghiệm** trên phòng mô phỏng."
            f"{formula_section}\n\n"
            "> **Mẹo tự kiểm tra:** Em hãy thử một giá trị biên cực tiểu hoặc cực đại trên Phòng thí nghiệm ảo để kiểm chứng trực giác của mình nhé!"
        )

    if any(k in msg_low for k in ("câu hỏi", "vận dụng", "bài tập", "thử thách", "luyện")):
        return (
            f"### Câu hỏi vận dụng nhanh cho *{title}*\n\n"
            f"**Đề bài gợi ý:** Dựa vào mục tiêu *{goal or title}*, em hãy chọn một bộ tham số bất kỳ trên phòng mô phỏng "
            "rồi dự đoán trước kết quả bằng công thức giấy trước khi bấm chạy kiểm chứng:"
            f"{formula_section}\n\n"
            "- **Bước 1:** Xác định rõ đại lượng đã biết và đơn vị đo.\n"
            "- **Bước 2:** Thay số vào biểu thức chính và so sánh sai số với số đo Telemetry trên Canvas.\n"
            "- Em có thể gõ thử đáp số hoặc cách tính của mình vào đây để thầy/cô AI kiểm tra từng bước!"
        )

    summary_hint = guide or goal or (
        f"Bài học tập trung vào bản chất định lượng của chủ đề **{title}** trong phân môn **{discipline}**."
    )
    return (
        f"### Trợ lý STEM giải đáp về *{title}*\n\n"
        f"{summary_hint}"
        f"{formula_section}\n\n"
        "**Gợi ý từng bước (Socratic):**\n"
        "1. Em xác định rõ các đại lượng đầu vào và điều kiện biên của bài toán.\n"
        "2. Thử thay đổi từng tham số độc lập để quan sát đại lượng kết quả biến thiên ra sao.\n\n"
        "Em muốn mình đi sâu vào *ví dụ đời sống*, *lỗi sai hay gặp* hay *1 câu vận dụng nhanh* cho phần này?"
    )


def _call_groq_companion(user_msg: str, ctx: dict, recent_history: list[dict]) -> Optional[str]:
    api_key = (settings.GROQ_API_KEY or "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return None

    context_snippet = (ctx.get("content_md") or ctx.get("guide_text") or "")[:900]
    system_prompt = (
        "Bạn là Trợ lý Sư phạm STEM-EduAI cho học sinh THCS/THPT Việt Nam (GDPT 2018). "
        "Trả lời bằng tiếng Việt rõ ràng, ngắn gọn dưới 180 từ, định dạng Markdown có công thức LaTeX ($...$ hoặc $$...$$). "
        "Áp dụng phương pháp Socratic: giải thích bản chất, tránh mớm đáp án máy móc và kết thúc bằng 1 câu hỏi gợi mở ngắn. "
        f"Ngữ cảnh đang mở: [{ctx.get('discipline_name', 'STEM')}] {ctx.get('title', 'STEM')}. "
        f"Tóm tắt học liệu: {context_snippet}"
    )

    messages = [{"role": "system", "content": system_prompt}]
    for item in recent_history[-4:]:
        messages.append({"role": item["role"], "content": item["content"][:400]})
    messages.append({"role": "user", "content": user_msg})

    try:
        with httpx.Client(timeout=3.8) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": messages,
                    "temperature": 0.4,
                    "max_tokens": 420,
                },
            )
            if resp.status_code == 200:
                data = resp.json()
                text = data["choices"][0]["message"]["content"].strip()
                if text:
                    return text
    except Exception as exc:
        logger.warning("Groq Companion fallback kích hoạt do: %s", exc)
    return None


class CompanionService:
    @staticmethod
    def list_history(
        current_user: dict,
        context_type: str = "GENERAL",
        context_id: Optional[int] = None,
    ) -> list[dict]:
        uid = current_user["user_id"]
        ctx_type = (context_type or "GENERAL").upper()
        if ctx_type not in ("GENERAL", "LESSON", "SIMULATION"):
            ctx_type = "GENERAL"

        if context_id is not None:
            return BaseRepository.fetch_all(
                """
                SELECT message_id, context_type, context_id, role, content, source, created_at
                FROM ai_chat_messages
                WHERE user_id = ? AND context_type = ? AND context_id = ?
                ORDER BY message_id ASC
                LIMIT 40
                """,
                (uid, ctx_type, context_id),
            )
        return BaseRepository.fetch_all(
            """
            SELECT message_id, context_type, context_id, role, content, source, created_at
            FROM ai_chat_messages
            WHERE user_id = ? AND context_type = ? AND context_id IS NULL
            ORDER BY message_id ASC
            LIMIT 40
            """,
            (uid, ctx_type),
        )

    @staticmethod
    def ask_companion(payload: CompanionAskRequest, current_user: dict) -> dict:
        uid = current_user["user_id"]
        clean_msg = sanitize_text(payload.message)
        if not clean_msg or len(clean_msg.strip()) < 2:
            clean_msg = "Giải thích trọng tâm bài học này giúp em."

        ctx = _load_context_metadata(payload.context_type, payload.context_id)
        recent = CompanionService.list_history(current_user, payload.context_type, payload.context_id)

        # Lưu tin nhắn người dùng (đã sanitize XSS)
        user_res = BaseRepository.execute(
            """
            INSERT INTO ai_chat_messages (user_id, context_type, context_id, role, content, source)
            VALUES (?, ?, ?, 'user', ?, 'USER')
            """,
            (uid, payload.context_type, payload.context_id, clean_msg),
        )

        llm_reply = _call_groq_companion(clean_msg, ctx, recent)
        if llm_reply:
            reply_md = sanitize_text(llm_reply)
            source = "GROQ_LLM"
        else:
            reply_md = _build_knowledge_fallback(clean_msg, ctx)
            source = "KNOWLEDGE_FALLBACK"

        ai_res = BaseRepository.execute(
            """
            INSERT INTO ai_chat_messages (user_id, context_type, context_id, role, content, source)
            VALUES (?, ?, ?, 'assistant', ?, ?)
            """,
            (uid, payload.context_type, payload.context_id, reply_md, source),
        )

        return {
            "user_message_id": user_res["lastrowid"],
            "assistant_message_id": ai_res["lastrowid"],
            "context_type": payload.context_type,
            "context_id": payload.context_id,
            "context_title": ctx.get("title"),
            "reply_md": reply_md,
            "source": source,
        }
