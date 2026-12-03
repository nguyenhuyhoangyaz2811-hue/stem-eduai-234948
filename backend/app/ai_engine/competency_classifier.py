import json
from typing import List, Tuple
import httpx
from app.core.config import settings

# Huấn luyện nhanh bộ phân loại Scikit-learn nội bộ trên các điểm neo sư phạm (score, sim_count, time_ratio)
_SKLEARN_MODEL = None
_LABELS = ["NEEDS_SUPPORT", "AVERAGE", "GOOD", "EXCELLENT"]

try:
    from sklearn.tree import DecisionTreeClassifier

    _X_train = [
        [2.0, 0, 1.0], [3.5, 1, 0.9], [4.9, 1, 0.8],   # NEEDS_SUPPORT (0)
        [5.0, 1, 0.8], [5.8, 2, 0.7], [6.4, 2, 0.6],   # AVERAGE (1)
        [6.5, 2, 0.6], [7.2, 3, 0.5], [7.9, 3, 0.5],   # GOOD (2)
        [8.0, 3, 0.5], [9.0, 4, 0.4], [10.0, 5, 0.3],  # EXCELLENT (3)
    ]
    _y_train = [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3]
    _SKLEARN_MODEL = DecisionTreeClassifier(max_depth=4, random_state=42)
    _SKLEARN_MODEL.fit(_X_train, _y_train)
except Exception:
    _SKLEARN_MODEL = None


def classify_competency(score: float, sim_count: int = 0, time_ratio: float = 0.5) -> str:
    """Phân loại năng lực 4 mức chuẩn SRS (FR-11) dùng Scikit-learn kết hợp ràng buộc ngưỡng điểm."""
    if _SKLEARN_MODEL is not None:
        pred_idx = int(_SKLEARN_MODEL.predict([[score, sim_count, time_ratio]])[0])
        predicted = _LABELS[pred_idx]
        # Đảm bảo tuân thủ chặt biên điểm học thuật chuẩn SRS
        if score < 5.0:
            return "NEEDS_SUPPORT"
        if score < 6.5:
            return "AVERAGE"
        if score < 8.0:
            return "GOOD"
        return predicted if predicted == "EXCELLENT" else "EXCELLENT"

    if score < 5.0:
        return "NEEDS_SUPPORT"
    if score < 6.5:
        return "AVERAGE"
    if score < 8.0:
        return "GOOD"
    return "EXCELLENT"


def build_fallback_recommendation(
    competency_level: str,
    score: float,
    topic_title: str,
    wrong_questions: List[str],
    sim_count: int,
) -> Tuple[str, List[str]]:
    """Chế độ dự phòng SCIKIT_FALLBACK khi chưa có Groq API Key hoặc quá thời gian 3s (NFR-06)."""
    wrong_note = (
        f" Em cần xem kỹ lại {len(wrong_questions)} câu làm sai để lấp lỗ hổng lý thuyết."
        if wrong_questions
        else " Em đã trả lời chính xác toàn bộ câu hỏi trong đề."
    )
    sim_note = (
        " Hãy mở Phòng Mô phỏng HTML5 Canvas để tự kéo thông số và kiểm chứng trực quan."
        if sim_count == 0
        else f" Em đã có {sim_count} lượt thực hành trên phòng mô phỏng."
    )

    feedback_map = {
        "NEEDS_SUPPORT": (
            f"Điểm {score}/10 ở chủ đề '{topic_title}' thuộc nhóm Cần hỗ trợ.{wrong_note}{sim_note}"
        ),
        "AVERAGE": (
            f"Điểm {score}/10 ở chủ đề '{topic_title}' đạt mức Trung bình.{wrong_note}{sim_note}"
        ),
        "GOOD": (
            f"Kết quả Khá tốt ({score}/10) ở chủ đề '{topic_title}'.{wrong_note} "
            "Em nên luyện thêm câu hỏi mức HARD để bứt phá lên Xuất sắc."
        ),
        "EXCELLENT": (
            f"Xuất sắc ({score}/10) ở chủ đề '{topic_title}'!{wrong_note} "
            "Hệ thống đề xuất chuyển sang thử thách vận dụng cao hoặc chuyên đề kế tiếp."
        ),
    }

    items_map = {
        "NEEDS_SUPPORT": [
            f"Ôn tập lại phần tóm tắt lý thuyết chủ đề: {topic_title}",
            "Thực hành ít nhất 2 lượt trên Phòng Mô phỏng Canvas với các giá trị biên",
            "Làm lại bộ câu hỏi trắc nghiệm mức EASY & MEDIUM",
        ],
        "AVERAGE": [
            f"Xem lại lời giải chi tiết các câu sai trong chủ đề: {topic_title}",
            "Kiểm chứng công thức bằng cách thay đổi thông số trên Phòng Mô phỏng",
            "Luyện thêm bài tập mức độ MEDIUM",
        ],
        "GOOD": [
            "Tập trung củng cố các câu hỏi mức độ HARD (trọng số cao)",
            "Thử nghiệm kịch bản cực trị trên Phòng Mô phỏng Canvas",
        ],
        "EXCELLENT": [
            f"Hoàn thành xuất sắc '{topic_title}' — sẵn sàng mở khóa chuyên đề nâng cao",
            "Thử thiết kế bài toán thực tế trên Phòng Mô phỏng và chia sẻ kết quả",
        ],
    }

    return (
        feedback_map.get(competency_level, feedback_map["AVERAGE"]),
        items_map.get(competency_level, items_map["AVERAGE"]),
    )


def generate_ai_recommendation(
    score: float,
    topic_title: str,
    wrong_questions: List[str],
    sim_count: int = 0,
    time_ratio: float = 0.5,
) -> dict:
    """Điều phối Scikit-learn + Groq Cloud API (Timeout < 3s -> tự động Fallback)."""
    level = classify_competency(score=score, sim_count=sim_count, time_ratio=time_ratio)
    fallback_fb, fallback_items = build_fallback_recommendation(
        level, score, topic_title, wrong_questions, sim_count
    )

    api_key = (settings.GROQ_API_KEY or "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return {
            "competency_level": level,
            "ai_source": "SCIKIT_FALLBACK",
            "ai_feedback": fallback_fb,
            "recommended_items": fallback_items,
        }

    prompt = (
        f"Bạn là trợ lý sư phạm STEM. Học sinh vừa đạt {score}/10 ở chủ đề '{topic_title}', "
        f"mức năng lực: {level}, số lượt thực hành mô phỏng: {sim_count}. "
        f"Các câu trả lời sai: {wrong_questions[:3]}. "
        "Hãy trả về đúng định dạng JSON gồm 2 trường: "
        '{"feedback": "nhận xét sư phạm tiếng Việt ngắn gọn dưới 60 từ", '
        '"items": ["gợi ý 1", "gợi ý 2", "gợi ý 3"]}. Chỉ xuất JSON thuần.'
    )

    try:
        with httpx.Client(timeout=float(settings.GROQ_TIMEOUT_SECONDS)) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.3,
                    "response_format": {"type": "json_object"},
                },
            )
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            fb = str(parsed.get("feedback") or fallback_fb).strip()
            items = parsed.get("items")
            if not isinstance(items, list) or not items:
                items = fallback_items
            return {
                "competency_level": level,
                "ai_source": "GROQ_LLM",
                "ai_feedback": fb,
                "recommended_items": [str(x) for x in items[:4]],
            }
    except Exception:
        return {
            "competency_level": level,
            "ai_source": "SCIKIT_FALLBACK",
            "ai_feedback": fallback_fb,
            "recommended_items": fallback_items,
        }
