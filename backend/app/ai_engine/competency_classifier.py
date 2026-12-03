def classify_competency(score: float, sim_count: int = 0) -> str:
    """Phân loại mức năng lực học sinh vào 4 nhóm chuẩn SRS (FR-11)."""
    if score < 5.0:
        return "NEEDS_SUPPORT"
    if score < 6.5:
        return "AVERAGE"
    if score < 8.0:
        return "GOOD"
    return "EXCELLENT"


def build_fallback_feedback(competency_level: str, score: float, topic_title: str) -> str:
    """Chế độ dự phòng (SCIKIT_FALLBACK) đảm bảo sẵn sàng khi Groq API gián đoạn (NFR-06)."""
    templates = {
        "NEEDS_SUPPORT": f"Điểm {score}/10 ở chủ đề '{topic_title}' cho thấy em cần củng cố kiến thức nền và thực hành lại trên phòng mô phỏng ảo.",
        "AVERAGE": f"Điểm {score}/10 ở chủ đề '{topic_title}' đạt mức trung bình. Hãy luyện thêm các câu hỏi mức độ thông hiểu.",
        "GOOD": f"Kết quả khá tốt ({score}/10) ở chủ đề '{topic_title}'. Em nên thử thêm bài tập vận dụng và kiểm chứng thông số trên Canvas.",
        "EXCELLENT": f"Xuất sắc ({score}/10) ở chủ đề '{topic_title}'! Hệ thống đề xuất chuyển sang chuyên đề nâng cao tiếp theo.",
    }
    return templates.get(competency_level, templates["AVERAGE"])
