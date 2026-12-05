"""
Động cơ AI Chấm Bài Viết Tiếng Anh Theo 4 Tiêu chí chuẩn IELTS / VSTEP / THPT (English Writing Coach — STEM-EduAI V8.0-B).

Hỗ trợ chế độ Hybrid:
- Ưu tiên gọi Groq LLM JSON mode (< 4.5s) khi có GROQ_API_KEY.
- Dự phòng NLP Rubric Evaluator ngoại tuyến (`NLP_RUBRIC_LOCAL`) chấm chuẩn 4 tiêu chí:
  1. Task Response (Bám sát đề, độ dài, bố cục Mở–Thân–Kết)
  2. Coherence & Cohesion (Mạch lạc, mật độ từ nối học thuật)
  3. Lexical Resource (Đa dạng từ vựng TTR, từ học thuật/STEM)
  4. Grammatical Range & Accuracy (Đa dạng cấu trúc câu + bộ luật phát hiện lỗi kinh điển của người Việt)
- 0 eval(), 0 HTML nguy hiểm, sanitize XSS toàn bộ đầu vào/ra.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any, Dict, List, Optional

import httpx
from fastapi import HTTPException

from app.core.config import settings
from app.core.sanitizer import sanitize_text

MIN_ESSAY_WORDS = 20
MAX_ESSAY_WORDS = 1500

# =============================================================================
# NGÂN HÀNG 6 ĐỀ VIẾT MẪU (IELTS TASK 2 · VSTEP LETTER/ESSAY · THPT PARAGRAPH)
# =============================================================================
WRITING_PROMPTS: List[Dict[str, Any]] = [
    {
        "prompt_id": "ielts-ai-education",
        "exam_type": "IELTS_TASK2",
        "badge": "IELTS Task 2 (Thang 9.0)",
        "scale_max": 9.0,
        "target_words": 250,
        "title_vi": "AI trong Giáo dục: Hỗ trợ Cá nhân hóa vs Vai trò Giáo viên",
        "prompt_en": (
            "Some people believe that artificial intelligence will eventually replace classroom teachers, "
            "while others argue that AI should only serve as an assistive tool. Discuss both views and give your own opinion."
        ),
        "outline_vi": [
            "Mở bài: Diễn đạt lại (Paraphrase) xu hướng ứng dụng AI trong trường học & nêu quan điểm cá nhân.",
            "Thân bài 1: Lợi ích vượt trội của AI (cá nhân hóa lộ trình, phản hồi tức thì, mô phỏng trực quan).",
            "Thân bài 2: Vì sao giáo viên vẫn không thể thay thế (thấu cảm, truyền cảm hứng, rèn đạo đức & kỹ năng xã hội).",
            "Kết bài: Tóm gọn và đề xuất mô hình kết hợp hài hòa giữa Giáo viên và Trợ lý AI.",
        ],
        "suggested_vocab": [
            "personalized learning",
            "instant feedback",
            "indispensable",
            "human empathy",
            "foster critical thinking",
            "complementary tool",
        ],
        "model_sample": (
            "Artificial intelligence is rapidly transforming modern classrooms; however, it should complement rather than replace human teachers. "
            "On the one hand, AI platforms offer personalized learning paths and instant feedback, enabling students to close knowledge gaps efficiently. "
            "Furthermore, interactive simulations make abstract STEM concepts accessible to learners of all backgrounds. "
            "On the other hand, education extends far beyond transferring facts. Human educators cultivate empathy, ethical awareness, and collaborative skills that algorithms cannot replicate. "
            "In conclusion, combining data-driven AI assistance with compassionate human mentorship produces the most effective educational outcomes."
        ),
    },
    {
        "prompt_id": "ielts-tech-health",
        "exam_type": "IELTS_TASK2",
        "badge": "IELTS Task 2 (Thang 9.0)",
        "scale_max": 9.0,
        "target_words": 250,
        "title_vi": "Cân bằng Công nghệ Số và Sức khỏe Tinh thần Học sinh",
        "prompt_en": (
            "Nowadays, teenagers spend an increasing amount of time on digital devices for both study and entertainment. "
            "What problems can this cause, and what practical measures can schools and families take?"
        ),
        "outline_vi": [
            "Mở bài: Nêu thực trạng học sinh dùng màn hình nhiều giờ mỗi ngày.",
            "Thân bài 1: Các hệ lụy (mỏi mắt, thiếu ngủ, giảm tập trung và ít vận động thể chất).",
            "Thân bài 2: Giải pháp thiết thực (quy tắc nghỉ mắt 20-20-20, tăng hoạt động thể thao & thí nghiệm thực tế).",
            "Kết bài: Nhấn mạnh sự phối hợp giữa gia đình, nhà trường và ý thức tự giác của học sinh.",
        ],
        "suggested_vocab": [
            "excessive screen time",
            "sedentary lifestyle",
            "digital well-being",
            "practical measures",
            "self-discipline",
            "strike a balance",
        ],
        "model_sample": (
            "Although digital devices have revolutionized access to information, excessive screen time poses significant threats to adolescent health. "
            "Firstly, prolonged exposure to screens often leads to eye strain, sleep disruption, and a sedentary lifestyle. "
            "Moreover, constant notifications from social media can undermine students' concentration during study sessions. "
            "To address these drawbacks, families should establish screen-free hours before bedtime, while schools ought to promote outdoor sports and hands-on STEM clubs. "
            "Consequently, teenagers can harness the benefits of technology without compromising their physical and mental well-being."
        ),
    },
    {
        "prompt_id": "vstep-letter-stem-club",
        "exam_type": "VSTEP_LETTER",
        "badge": "VSTEP Task 1 — Thư (Thang 10)",
        "scale_max": 10.0,
        "target_words": 130,
        "title_vi": "Thư Phản hồi Mời Tham gia Ngày hội CLB STEM & Lập trình",
        "prompt_en": (
            "You received an email from your English friend Alex inviting you to join an online STEM & Coding Exchange Day next Saturday. "
            "Write a reply letter to accept the invitation, share what project you would like to present, and ask two questions about the schedule."
        ),
        "outline_vi": [
            "Lời chào thân mật (`Dear Alex,`) & bày tỏ niềm vui khi nhận thư.",
            "Nhận lời tham dự và giới thiệu ngắn dự án STEM / lập trình bạn muốn chia sẻ.",
            "Đặt 2 câu hỏi lịch sự về khung giờ trình bày và nền tảng họp trực tuyến.",
            "Kết thư thân thiện (`Best wishes,` + tên bạn).",
        ],
        "suggested_vocab": [
            "delighted to hear",
            "accept your invitation",
            "interactive simulation",
            "presentation slot",
            "look forward to",
            "let me know",
        ],
        "model_sample": (
            "Dear Alex,\n\n"
            "I was delighted to receive your email and would gladly accept your invitation to the STEM and Coding Exchange Day next Saturday. "
            "During the event, I would like to demonstrate a physics simulation app that helps students explore Ohm's Law and robotics control interactively. "
            "Before the session begins, could you let me know how long each presentation slot will last? "
            "In addition, please tell me which online platform we will use so I can test my microphone in advance.\n\n"
            "I look forward to seeing you online!\nBest wishes,\nMinh"
        ),
    },
    {
        "prompt_id": "vstep-essay-online-learning",
        "exam_type": "VSTEP_ESSAY",
        "badge": "VSTEP Task 2 — Luận (Thang 10)",
        "scale_max": 10.0,
        "target_words": 230,
        "title_vi": "Lợi ích và Thách thức của Học Trực tuyến Đối với Học sinh Việt Nam",
        "prompt_en": (
            "Online learning platforms have become increasingly popular among high school and university students. "
            "Write an essay discussing the advantages and disadvantages of online learning."
        ),
        "outline_vi": [
            "Mở bài: Giới thiệu sự phổ biến của học trực tuyến sau chuyển đổi số giáo dục.",
            "Thân bài 1: Ưu điểm (linh hoạt thời gian, tiết kiệm chi phí, kho học liệu đa phương tiện & ôn tập SM-2).",
            "Thân bài 2: Thách thức (cần tính tự giác cao, dễ xao nhãng, hạn chế tương tác trực tiếp).",
            "Kết bài: Khẳng định học kết hợp (blended learning) là hướng đi hiệu quả nhất.",
        ],
        "suggested_vocab": [
            "flexibility",
            "cost-effective",
            "self-motivated",
            "on the other hand",
            "technical barriers",
            "blended learning",
        ],
        "model_sample": (
            "In recent years, online learning platforms have transformed how Vietnamese students acquire knowledge. "
            "First and foremost, digital courses offer remarkable flexibility, allowing learners to review difficult lessons at their own pace anytime and anywhere. "
            "Furthermore, interactive quizzes and spaced-repetition flashcards significantly improve long-term retention. "
            "However, online education also presents notable challenges, including frequent distractions at home and reduced face-to-face communication with peers. "
            "In conclusion, while online study requires strong self-discipline, combining it with traditional classroom guidance creates an optimal learning environment."
        ),
    },
    {
        "prompt_id": "thpt-study-habits",
        "exam_type": "THPT_PARAGRAPH",
        "badge": "THPT — Đoạn văn 120–150 từ (Thang 10)",
        "scale_max": 10.0,
        "target_words": 140,
        "title_vi": "Thói quen Học tập Hiệu quả giúp Học sinh Tiến bộ Bền vững",
        "prompt_en": (
            "Write a paragraph (120–150 words) about effective study habits that help high school students achieve better academic results."
        ),
        "outline_vi": [
            "Câu chủ đề (Topic sentence): Khẳng định thói quen học khoa học quan trọng hơn học dồn trước kỳ thi.",
            "Ý 1: Lập kế hoạch học đều mỗi ngày và áp dụng ôn tập ngắt quãng (spaced repetition).",
            "Ý 2: Ghi chép lỗi sai và chủ động đặt câu hỏi thay vì học thuộc máy móc.",
            "Câu kết (Concluding sentence): Khẳng định duy trì thói quen tốt giúp tự tin và giảm áp lực thi cử.",
        ],
        "suggested_vocab": [
            "effective study habits",
            "consistent routine",
            "spaced repetition",
            "active recall",
            "review mistakes",
            "academic performance",
        ],
        "model_sample": (
            "Developing effective study habits is essential for high school students who want to achieve sustainable academic success. "
            "First, maintaining a consistent daily schedule prevents last-minute cramming and reduces exam anxiety. "
            "Second, applying active recall and spaced repetition helps students retain formulas and vocabulary in long-term memory much more efficiently than passive reading. "
            "Additionally, keeping a mistake notebook enables learners to identify their weak areas and turn errors into valuable lessons. "
            "In short, disciplined and active study methods empower students to master complex subjects with confidence."
        ),
    },
    {
        "prompt_id": "thpt-green-school",
        "exam_type": "THPT_PARAGRAPH",
        "badge": "THPT — Đoạn văn 120–150 từ (Thang 10)",
        "scale_max": 10.0,
        "target_words": 140,
        "title_vi": "Hành động Thiết thực Bảo vệ Môi trường Học đường Xanh – Sạch",
        "prompt_en": (
            "Write a paragraph (120–150 words) suggesting practical ways students can protect the environment at their school."
        ),
        "outline_vi": [
            "Câu chủ đề: Học sinh đóng vai trò trực tiếp xây dựng trường học xanh – sạch – đẹp.",
            "Ý 1: Phân loại rác tại nguồn và hạn chế tối đa chai nhựa, ly nhựa dùng một lần.",
            "Ý 2: Tiết kiệm điện, nước trong lớp học và trồng thêm cây xanh sân trường.",
            "Câu kết: Kêu gọi mỗi hành động nhỏ hằng ngày cùng tạo nên thay đổi lớn.",
        ],
        "suggested_vocab": [
            "single-use plastic",
            "sort waste",
            "conserve energy",
            "eco-friendly habits",
            "green campus",
            "collective effort",
        ],
        "model_sample": (
            "Students can make a meaningful contribution to protecting the environment right within their school campus. "
            "To begin with, replacing single-use plastic bottles with reusable flasks and sorting classroom waste into recyclable bins significantly reduces daily litter. "
            "Moreover, turning off lights, fans, and projectors whenever leaving a room helps conserve electricity and lower carbon emissions. "
            "Schools can also organize tree-planting days and STEM recycling clubs to inspire eco-friendly creativity among teenagers. "
            "Ultimately, small green habits practiced every day will create a cleaner and healthier learning environment for everyone."
        ),
    },
]

_LINKING_EXPRESSIONS = (
    "however", "furthermore", "moreover", "consequently", "therefore", "nevertheless",
    "in addition", "on the other hand", "on the one hand", "in conclusion", "to sum up",
    "in contrast", "for example", "for instance", "firstly", "secondly", "finally",
    "first and foremost", "as a result", "although", "even though", "whereas", "while",
    "additionally", "meanwhile", "ultimately", "to begin with", "in short",
)

_ACADEMIC_VOCAB = frozenset(
    {
        "artificial", "intelligence", "technology", "education", "educators", "personalized",
        "interactive", "simulation", "simulations", "effective", "efficient", "efficiently",
        "beneficial", "significant", "significantly", "environment", "environmental", "sustainable",
        "discipline", "concentration", "knowledge", "creativity", "critical", "perspective",
        "drawback", "drawbacks", "advantage", "advantages", "disadvantage", "disadvantages",
        "indispensable", "essential", "meaningful", "foster", "cultivate", "balance",
        "conserve", "reusable", "recyclable", "emissions", "collaborative", "mentorship",
        "empathy", "academic", "performance", "retention", "consistent", "flexibility",
        "challenge", "challenges", "solution", "solutions", "measures", "practical",
        "contribute", "contribution", "improve", "enhance", "develop", "developing",
        "consequently", "furthermore", "moreover", "nevertheless", "demonstrate", "evidence",
        "schedule", "platform", "invitation", "scientific", "experiments", "progress",
    }
)

_BARE_VERBS_AFTER_AM = (
    "go|study|learn|like|love|want|need|think|know|agree|disagree|work|live|play|eat|drink|"
    "have|use|make|do|write|read|speak|watch|spend|help|believe|feel|try|start|finish"
)


def list_writing_prompts() -> List[Dict[str, Any]]:
    return WRITING_PROMPTS


def _detect_vietnamese_learner_errors(essay: str) -> List[Dict[str, str]]:
    """Phát hiện tự động các lỗi ngữ pháp/chính tả kinh điển của học sinh Việt Nam bằng Regex sạch."""
    corrections: List[Dict[str, str]] = []
    seen: set[str] = set()

    def _add(original: str, suggested: str, reason_vi: str) -> None:
        key = original.lower().strip()
        if key in seen or len(corrections) >= 8:
            return
        seen.add(key)
        corrections.append(
            {
                "original": original.strip(),
                "suggested": suggested.strip(),
                "reason_vi": reason_vi,
            }
        )

    # 1. Lỗi dùng kép Although / Though / Even though ... but
    for m in re.finditer(
        r"\b((?:even\s+)?(?:al)?though)\b([^.!?\n]{3,110}?),\s*\bbut\b",
        essay,
        flags=re.IGNORECASE,
    ):
        orig = m.group(0)
        fixed = f"{m.group(1)}{m.group(2)},"
        _add(
            orig,
            fixed,
            "Lỗi kinh điển người Việt: đã dùng 'Although / Though' thì KHÔNG thêm 'but' ở mệnh đề sau.",
        )

    # 2. Lỗi dùng kép Because / Since ... so
    for m in re.finditer(
        r"\b(because)\b([^.!?\n]{3,110}?),\s*\bso\b",
        essay,
        flags=re.IGNORECASE,
    ):
        orig = m.group(0)
        fixed = f"{m.group(1)}{m.group(2)},"
        _add(
            orig,
            fixed,
            "Không dùng đồng thời 'Because' và 'so' trong cùng một câu — hãy bỏ 'so' hoặc bỏ 'Because'.",
        )

    # 3. Lỗi đặt 'am / is / are' trước động từ thường nguyên mẫu (VD: 'I am go', 'I am study', 'He is like')
    for m in re.finditer(
        rf"\b(I\s+am|I'm)\s+({_BARE_VERBS_AFTER_AM})\b",
        essay,
        flags=re.IGNORECASE,
    ):
        verb = m.group(2)
        _add(
            m.group(0),
            f"I {verb}",
            f"Không đặt 'am' trước động từ thường nguyên mẫu '{verb}'. Dùng Hiện tại đơn 'I {verb}' hoặc Hiện tại tiếp diễn 'I am {verb}ing'.",
        )

    for m in re.finditer(
        rf"\b(he|she|it)\s+is\s+({_BARE_VERBS_AFTER_AM})\b",
        essay,
        flags=re.IGNORECASE,
    ):
        subj, verb = m.group(1), m.group(2)
        _add(
            m.group(0),
            f"{subj} {verb}s",
            f"Không dùng 'is' trước động từ thường nguyên mẫu '{verb}'; hãy chia động từ trực tiếp ở Hiện tại đơn.",
        )

    # 4. Lỗi hòa hợp Chủ–Vị: people is / students is / he have / she don't / every students
    sva_rules = [
        (r"\b(people|students|children|they|we)\s+is\b", lambda m: f"{m.group(1)} are", "Chủ ngữ số nhiều phải đi với động từ 'are' thay vì 'is'."),
        (r"\b(he|she|it)\s+have\b", lambda m: f"{m.group(1)} has", "Ngôi thứ 3 số ít (he/she/it) phải chia 'has' thay vì 'have'."),
        (r"\b(he|she|it)\s+don't\b", lambda m: f"{m.group(1)} doesn't", "Ngôi thứ 3 số ít phủ định phải dùng 'doesn't' thay vì 'don't'."),
        (r"\bevery\s+([a-z]{3,}s)\b", lambda m: f"every {m.group(1)[:-1]}", "Sau 'every' luôn dùng danh từ đếm được số ít (không thêm -s)."),
    ]
    for pat, repl_fn, reason in sva_rules:
        for m in re.finditer(pat, essay, flags=re.IGNORECASE):
            _add(m.group(0), repl_fn(m), reason)

    # 5. So sánh hơn kép: more better / more faster / more easier...
    for m in re.finditer(
        r"\bmore\s+(better|faster|easier|bigger|stronger|cheaper|higher|smaller|harder|quicker)\b",
        essay,
        flags=re.IGNORECASE,
    ):
        _add(
            m.group(0),
            m.group(1),
            f"Lỗi so sánh hơn kép: '{m.group(1)}' đã là dạng so sánh hơn nên không thêm 'more' phía trước.",
        )

    # 6. Danh từ không đếm được bị thêm -s: informations, advices, equipments, homeworks, luggages
    for m in re.finditer(r"\b(informations|advices|equipments|homeworks|knowledges|luggages)\b", essay, flags=re.IGNORECASE):
        singular = m.group(1)[:-1]
        _add(
            m.group(0),
            singular,
            f"'{singular}' là danh từ không đếm được trong tiếng Anh nên không thêm '-s' ở cuối.",
        )

    # 7. Đại từ 'i' đứng độc lập viết thường
    if re.search(r"(?:^|\s)i(?:\s|'m|'ve|'d|'ll|[.,!?])", essay):
        _add(
            " i ",
            " I ",
            "Đại từ nhân xưng ngôi thứ nhất 'I' luôn phải viết hoa ở mọi vị trí trong câu.",
        )

    # 8. Lỗi viết hoa đầu câu hoặc thiếu dấu chấm kết thúc
    trimmed = essay.strip()
    if trimmed and trimmed[0].islower():
        _add(
            trimmed[:20],
            trimmed[0].upper() + trimmed[1:20],
            "Chữ cái đầu tiên của câu/đoạn văn cần được viết hoa.",
        )
    if trimmed and trimmed[-1] not in ".!?":
        _add(
            trimmed[-22:],
            trimmed[-22:] + ".",
            "Thiếu dấu câu kết thúc (., !, ?) ở cuối bài viết.",
        )

    return corrections


def _band_label_for(score: float, scale_max: float) -> str:
    if scale_max <= 9.0:
        if score >= 7.5:
            return f"IELTS Band {score:.1f} (Rất tốt — C1)"
        if score >= 6.5:
            return f"IELTS Band {score:.1f} (Khá — B2)"
        if score >= 5.5:
            return f"IELTS Band {score:.1f} (Đạt nền tảng — B1+)"
        return f"IELTS Band {score:.1f} (Cần củng cố — A2/B1)"
    if score >= 8.5:
        return f"{score:.1f}/10 (Xuất sắc — Bậc 5 / C1)"
    if score >= 7.0:
        return f"{score:.1f}/10 (Khá giỏi — Bậc 4 / B2)"
    if score >= 5.5:
        return f"{score:.1f}/10 (Đạt chuẩn — Bậc 3 / B1)"
    return f"{score:.1f}/10 (Cần củng cố — Dưới B1)"


def _round_rubric_score(raw_ratio: float, scale_max: float) -> float:
    clamped = max(0.25, min(0.96, raw_ratio))
    scaled = clamped * scale_max
    if scale_max <= 9.0:
        return round(scaled * 2.0) / 2.0
    return round(scaled, 1)


def _call_groq_writing_eval(
    exam_type: str,
    prompt_title: str,
    essay_text: str,
    scale_max: float,
    word_count: int,
    regex_corrections: List[Dict[str, str]],
) -> Optional[Dict[str, Any]]:
    """Ưu tiên gọi Groq LLM JSON mode chấm 4 tiêu chí khi GROQ_API_KEY đã cấu hình."""
    api_key = (settings.GROQ_API_KEY or "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return None

    system_msg = (
        f"Bạn là giám khảo chấm Writing Tiếng Anh chuẩn {exam_type} (thang điểm 0..{scale_max}). "
        "Hãy trả về DUY NHẤT 1 JSON hợp lệ bằng tiếng Việt (giữ phần sửa lỗi và đoạn mẫu bằng tiếng Anh) theo khóa:\n"
        '{"criteria_scores": {"task_response": number, "coherence_cohesion": number, '
        '"lexical_resource": number, "grammar_accuracy": number}, '
        '"strengths_vi": ["2-3 điểm mạnh"], "improvements_vi": ["2-3 gợi ý cải thiện"], '
        '"inline_corrections": [{"original": "...", "suggested": "...", "reason_vi": "..."}], '
        '"upgraded_sample": "Đoạn mẫu nâng cấp band cao (70-120 từ)"}'
    )
    user_msg = f"Đề bài: {prompt_title}\nSố từ: {word_count}\nBài viết:\n{essay_text[:4500]}"

    try:
        with httpx.Client(timeout=4.5) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": [
                        {"role": "system", "content": system_msg},
                        {"role": "user", "content": user_msg},
                    ],
                    "temperature": 0.25,
                    "max_tokens": 900,
                    "response_format": {"type": "json_object"},
                },
            )
            if resp.status_code != 200:
                return None
            parsed = json.loads(resp.json()["choices"][0]["message"]["content"])
            cs = parsed.get("criteria_scores") or {}
            req_keys = ("task_response", "coherence_cohesion", "lexical_resource", "grammar_accuracy")
            if not all(k in cs for k in req_keys):
                return None
            clean_cs = {
                k: round(max(1.0, min(scale_max, float(cs[k]))), 1)
                for k in req_keys
            }
            overall = sum(clean_cs.values()) / 4.0
            overall = round(overall * 2.0) / 2.0 if scale_max <= 9.0 else round(overall, 1)
            llm_corrs = parsed.get("inline_corrections") or []
            merged_corrs = regex_corrections[:]
            seen_orig = {c["original"].lower() for c in merged_corrs}
            for item in llm_corrs:
                if isinstance(item, dict) and item.get("original") and item.get("suggested"):
                    orig = sanitize_text(str(item["original"])) or ""
                    if orig.lower() not in seen_orig:
                        seen_orig.add(orig.lower())
                        merged_corrs.append(
                            {
                                "original": orig[:140],
                                "suggested": (sanitize_text(str(item["suggested"])) or "")[:160],
                                "reason_vi": (sanitize_text(str(item.get("reason_vi", ""))) or "")[:240],
                            }
                        )
            return {
                "overall_score": overall,
                "scale_max": scale_max,
                "band_label": _band_label_for(overall, scale_max),
                "word_count": word_count,
                "criteria_scores": clean_cs,
                "strengths_vi": [sanitize_text(str(s)) for s in (parsed.get("strengths_vi") or [])[:4]],
                "improvements_vi": [sanitize_text(str(s)) for s in (parsed.get("improvements_vi") or [])[:4]],
                "inline_corrections": merged_corrs[:8],
                "upgraded_sample": sanitize_text(str(parsed.get("upgraded_sample") or ""))[:1400],
                "ai_source": "GROQ_LLM",
            }
    except Exception:
        return None


def _evaluate_offline_nlp_rubric(
    exam_type: str,
    prompt_title: str,
    essay_text: str,
    scale_max: float,
    target_words: int,
    words: List[str],
    corrections: List[Dict[str, str]],
    model_sample: str,
) -> Dict[str, Any]:
    """Đánh giá bài viết Tiếng Anh theo 4 tiêu chí học thuật ngoại tuyến (NLP_RUBRIC_LOCAL)."""
    word_count = len(words)
    low_essay = essay_text.lower()
    lower_words = [w.lower() for w in words]

    paragraphs = [p.strip() for p in re.split(r"\n+", essay_text) if p.strip()]
    sentences = [s.strip() for s in re.split(r"[.!?]+", essay_text) if len(s.strip().split()) >= 2]
    sent_count = max(1, len(sentences))
    sent_lengths = [len(re.findall(r"[A-Za-z0-9]+", s)) for s in sentences] or [word_count]
    avg_sent_len = sum(sent_lengths) / len(sent_lengths)
    sent_len_std = math.sqrt(sum((x - avg_sent_len) ** 2 for x in sent_lengths) / len(sent_lengths))

    # 1. Task Response (Bám đề, đủ độ dài, bố cục)
    len_ratio = min(1.0, word_count / max(80.0, float(target_words) * 0.78))
    prompt_tokens = {
        w for w in re.findall(r"[a-z]{4,}", prompt_title.lower())
        if w not in {"about", "their", "write", "essay", "paragraph", "discuss", "opinion", "views"}
    }
    overlap = sum(1 for tok in prompt_tokens if tok in low_essay)
    topic_bonus = min(0.14, overlap * 0.04) if prompt_tokens else 0.08
    para_bonus = 0.12 if len(paragraphs) >= 3 else (0.06 if len(paragraphs) == 2 or sent_count >= 4 else 0.0)
    tr_ratio = 0.42 + 0.34 * len_ratio + topic_bonus + para_bonus

    # 2. Coherence & Cohesion (Mật độ từ nối học thuật & mạch đoạn)
    linkers_found = [expr for expr in _LINKING_EXPRESSIONS if re.search(rf"\b{re.escape(expr)}\b", low_essay)]
    linker_score = min(0.32, len(linkers_found) * 0.075)
    flow_bonus = 0.12 if sent_count >= 4 else (0.06 if sent_count >= 3 else 0.0)
    cc_ratio = 0.44 + linker_score + flow_bonus + (0.06 if len(paragraphs) >= 2 else 0.0)

    # 3. Lexical Resource (TTR, từ vựng học thuật, tránh lặp từ đơn giản)
    unique_words = set(lower_words)
    ttr = len(unique_words) / max(1, word_count)
    acad_hits = sum(1 for w in unique_words if w in _ACADEMIC_VOCAB)
    avg_word_len = sum(len(w) for w in lower_words) / max(1, word_count)
    simple_rep = len(re.findall(r"\bvery\s+(?:good|bad|big|nice|important)\b", low_essay))
    lr_ratio = (
        0.38
        + min(0.24, ttr * 0.34)
        + min(0.24, acad_hits * 0.035)
        + min(0.08, max(0.0, avg_word_len - 4.0) * 0.06)
        - min(0.14, simple_rep * 0.05)
    )

    # 4. Grammatical Range & Accuracy (Câu phức, biến thiên độ dài câu, trừ lỗi đã bắt)
    complex_markers = len(
        re.findall(r"\b(which|that|who|although|because|while|whereas|if|unless|when|since)\b", low_essay)
    )
    variety_bonus = min(0.16, sent_len_std * 0.025) + min(0.14, complex_markers * 0.035)
    error_penalty = min(0.45, len(corrections) * 0.095)
    gr_ratio = 0.64 + variety_bonus - error_penalty

    criteria_scores = {
        "task_response": _round_rubric_score(tr_ratio, scale_max),
        "coherence_cohesion": _round_rubric_score(cc_ratio, scale_max),
        "lexical_resource": _round_rubric_score(lr_ratio, scale_max),
        "grammar_accuracy": _round_rubric_score(gr_ratio, scale_max),
    }

    overall_raw = sum(criteria_scores.values()) / 4.0
    overall = round(overall_raw * 2.0) / 2.0 if scale_max <= 9.0 else round(overall_raw, 1)

    # Nhận xét điểm mạnh & gợi ý cải thiện cá nhân hóa
    strengths_vi: List[str] = []
    improvements_vi: List[str] = []

    if word_count >= int(target_words * 0.75):
        strengths_vi.append(f"Độ dài bài viết tốt ({word_count} từ), triển khai đủ ý theo yêu cầu đề bài {exam_type}.")
    else:
        improvements_vi.append(
            f"Bài mới đạt {word_count} từ (mục tiêu khuyến nghị ~{target_words} từ) — nên bổ sung thêm 1 ví dụ cụ thể (For instance, ...) để tăng điểm Task Response."
        )

    if len(linkers_found) >= 2:
        shown = ", ".join(linkers_found[:4])
        strengths_vi.append(f"Biết kết nối ý mạch lạc bằng các từ nối học thuật ({shown}).")
    else:
        improvements_vi.append(
            "Thiếu từ nối chuyển đoạn/chuyển ý — hãy bổ sung `Furthermore,`, `However,`, `Consequently,` hoặc `In conclusion,`."
        )

    if acad_hits >= 4:
        strengths_vi.append(f"Vốn từ học thuật đa dạng (TTR {round(ttr * 100)}%, sử dụng {acad_hits} từ vựng học thuật/STEM nổi bật).")
    else:
        improvements_vi.append(
            "Nên thay thế các cụm đơn giản (`very good`, `very important`) bằng từ học thuật (`highly beneficial`, `indispensable`, `effective`)."
        )

    if len(corrections) == 0:
        strengths_vi.append("Ngữ pháp sạch, không phát hiện các lỗi sai kinh điển về hòa hợp chủ–vị hay liên từ kép.")
    else:
        improvements_vi.append(
            f"Hệ thống phát hiện {len(corrections)} lỗi ngữ pháp/chính tả phổ biến (xem danh sách Sửa lỗi trực tiếp bên dưới) — khắc phục sạch giúp tăng ngay +0.5 đến +1.0 điểm."
        )

    if not strengths_vi:
        strengths_vi.append("Đã diễn đạt được ý cơ bản xoay quanh chủ đề bằng câu Tiếng Anh hoàn chỉnh.")
    if not improvements_vi:
        improvements_vi.append("Bài viết rất vững! Hãy thử đa dạng thêm mệnh đề quan hệ rút gọn hoặc câu đảo ngữ để bứt phá lên mức C1.")

    return {
        "overall_score": overall,
        "scale_max": scale_max,
        "band_label": _band_label_for(overall, scale_max),
        "word_count": word_count,
        "criteria_scores": criteria_scores,
        "strengths_vi": strengths_vi[:4],
        "improvements_vi": improvements_vi[:4],
        "inline_corrections": corrections,
        "upgraded_sample": model_sample,
        "ai_source": "NLP_RUBRIC_LOCAL",
    }


def evaluate_english_writing(
    exam_type: str,
    prompt_title: str,
    essay_text: str,
    prompt_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Đánh giá bài viết Tiếng Anh Hybrid (Groq LLM -> NLP Rubric Local) theo đúng 4 tiêu chí."""
    clean_title = (sanitize_text(prompt_title) or "English Writing Practice").strip()[:200]
    clean_essay = (sanitize_text(essay_text) or "").strip()

    words = re.findall(r"[A-Za-z0-9]+(?:'[A-Za-z]+)?", clean_essay)
    word_count = len(words)
    if word_count < MIN_ESSAY_WORDS:
        raise HTTPException(
            status_code=422,
            detail=f"Bài viết quá ngắn ({word_count} từ). Cần tối thiểu {MIN_ESSAY_WORDS} từ để AI chấm đủ 4 tiêu chí.",
        )
    if word_count > MAX_ESSAY_WORDS:
        raise HTTPException(
            status_code=422,
            detail=f"Bài viết vượt quá giới hạn tối đa {MAX_ESSAY_WORDS} từ ({word_count} từ).",
        )

    matched_prompt = next((p for p in WRITING_PROMPTS if p["prompt_id"] == prompt_id), None)
    if matched_prompt is None:
        matched_prompt = next((p for p in WRITING_PROMPTS if p["exam_type"] == exam_type), WRITING_PROMPTS[0])

    scale_max = 9.0 if exam_type == "IELTS_TASK2" else 10.0
    target_words = int(matched_prompt.get("target_words") or (250 if exam_type == "IELTS_TASK2" else 150))
    model_sample = str(matched_prompt.get("model_sample") or WRITING_PROMPTS[0]["model_sample"])

    regex_corrections = _detect_vietnamese_learner_errors(clean_essay)

    groq_eval = _call_groq_writing_eval(
        exam_type=exam_type,
        prompt_title=clean_title,
        essay_text=clean_essay,
        scale_max=scale_max,
        word_count=word_count,
        regex_corrections=regex_corrections,
    )
    if groq_eval is not None:
        if not groq_eval.get("upgraded_sample"):
            groq_eval["upgraded_sample"] = model_sample
        return groq_eval

    return _evaluate_offline_nlp_rubric(
        exam_type=exam_type,
        prompt_title=clean_title,
        essay_text=clean_essay,
        scale_max=scale_max,
        target_words=target_words,
        words=words,
        corrections=regex_corrections,
        model_sample=model_sample,
    )
