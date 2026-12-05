"""
Động cơ Chấm Phát âm Tiếng Anh Mức Từng Từ (Speaking Coach V7.0).

Chuẩn hóa dấu câu + dạng viết tắt tiếng Anh (don't <-> do not, i'm <-> i am...),
sau đó căn chỉnh chuỗi từ bằng quy hoạch động (Needleman-Wunsch + khoảng cách Levenshtein)
để gán nhãn từng từ: CORRECT (xanh) | CLOSE (vàng) | MISSED (đỏ) mà không bị trượt lệch cả câu.
"""

from __future__ import annotations

import re
from typing import Any

_SPEAKING_CONTRACTIONS = {
    "i'm": ["i", "am"],
    "you're": ["you", "are"],
    "we're": ["we", "are"],
    "they're": ["they", "are"],
    "he's": ["he", "is"],
    "she's": ["she", "is"],
    "it's": ["it", "is"],
    "don't": ["do", "not"],
    "doesn't": ["does", "not"],
    "didn't": ["did", "not"],
    "isn't": ["is", "not"],
    "aren't": ["are", "not"],
    "wasn't": ["was", "not"],
    "weren't": ["were", "not"],
    "can't": ["cannot"],
    "won't": ["will", "not"],
    "shouldn't": ["should", "not"],
    "mustn't": ["must", "not"],
    "i'd": ["i", "would"],
    "i'll": ["i", "will"],
    "let's": ["let", "us"],
    "that's": ["that", "is"],
}


def _clean_token(tok: str) -> str:
    return re.sub(r"[^a-z0-9']", "", tok.replace("’", "'").replace("‘", "'").lower()).strip("'")


def _tokenize_with_expansion(sentence: str) -> list[tuple[str, str]]:
    """Trả danh sách (từ_hiển_thị, từ_chuẩn_hóa) đã mở rộng các dạng viết tắt phổ biến."""
    raw_words = [w for w in re.split(r"\s+", (sentence or "").strip()) if w]
    result: list[tuple[str, str]] = []
    for raw in raw_words:
        norm = _clean_token(raw)
        if not norm:
            continue
        if norm in _SPEAKING_CONTRACTIONS:
            parts = _SPEAKING_CONTRACTIONS[norm]
            for idx, p in enumerate(parts):
                disp = raw if idx == 0 else p
                result.append((disp, p))
        else:
            result.append((raw, norm.replace("'", "")))
    return result


def _levenshtein(a: str, b: str) -> int:
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        curr = [i]
        for j, cb in enumerate(b, start=1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _word_similarity(a: str, b: str) -> float:
    if a == b:
        return 1.0
    max_len = max(len(a), len(b), 1)
    return 1.0 - (_levenshtein(a, b) / max_len)


def evaluate_speaking(target_sentence: str, spoken_text: str) -> dict[str, Any]:
    """So khớp câu người học nói với câu mẫu từng từ, trả điểm chính xác, hoàn chỉnh và gợi ý sửa."""
    target_pairs = _tokenize_with_expansion(target_sentence)
    spoken_pairs = _tokenize_with_expansion(spoken_text)

    n = len(target_pairs)
    m = len(spoken_pairs)
    if n == 0:
        return {
            "accuracy_pct": 0.0,
            "completeness_pct": 0.0,
            "word_analysis": [],
            "feedback_vi": "Câu mẫu không hợp lệ.",
            "missed_words": [],
        }

    # Căn chỉnh chuỗi từ bằng DP tối thiểu chi phí chỉnh sửa
    dp = [[0.0] * (m + 1) for _ in range(n + 1)]
    back = [[None] * (m + 1) for _ in range(n + 1)]
    for i in range(1, n + 1):
        dp[i][0] = float(i)
        back[i][0] = "DEL"
    for j in range(1, m + 1):
        dp[0][j] = float(j)
        back[0][j] = "INS"

    for i in range(1, n + 1):
        t_norm = target_pairs[i - 1][1]
        for j in range(1, m + 1):
            s_norm = spoken_pairs[j - 1][1]
            sim = _word_similarity(t_norm, s_norm)
            if sim == 1.0:
                sub_cost = 0.0
            elif sim >= 0.65:
                sub_cost = 0.45
            else:
                sub_cost = 1.15

            c_sub = dp[i - 1][j - 1] + sub_cost
            c_del = dp[i - 1][j] + 1.0
            c_ins = dp[i][j - 1] + 1.0

            best = min(c_sub, c_del, c_ins)
            dp[i][j] = best
            if best == c_sub:
                back[i][j] = "SUB"
            elif best == c_del:
                back[i][j] = "DEL"
            else:
                back[i][j] = "INS"

    # Truy vết kết quả cho từng từ trong câu mẫu
    aligned: list[dict[str, Any]] = []
    i, j = n, m
    while i > 0:
        op = back[i][j]
        if op == "SUB" and j > 0:
            t_disp, t_norm = target_pairs[i - 1]
            s_disp, s_norm = spoken_pairs[j - 1]
            sim = _word_similarity(t_norm, s_norm)
            if sim == 1.0:
                status = "CORRECT"
                tip = ""
            elif sim >= 0.65:
                status = "CLOSE"
                tip = f"Nghe gần giống '{s_disp}' — chú ý bật rõ âm cuối hoặc nguyên âm của '{t_disp}'."
            else:
                status = "MISSED"
                tip = f"Nhận diện thành '{s_disp}' thay vì '{t_disp}'. Bấm nghe lại riêng từ này."
            aligned.append(
                {
                    "word": t_disp,
                    "normalized": t_norm,
                    "spoken": s_disp,
                    "status": status,
                    "similarity": round(sim, 2),
                    "tip": tip,
                }
            )
            i -= 1
            j -= 1
        elif op == "INS" and j > 0:
            j -= 1
        else:
            t_disp, t_norm = target_pairs[i - 1]
            aligned.append(
                {
                    "word": t_disp,
                    "normalized": t_norm,
                    "spoken": "",
                    "status": "MISSED",
                    "similarity": 0.0,
                    "tip": f"Bị sót từ '{t_disp}'. Bấm vào từ để nghe mẫu chậm 0.75x.",
                }
            )
            i -= 1

    aligned.reverse()

    correct_cnt = sum(1 for item in aligned if item["status"] == "CORRECT")
    close_cnt = sum(1 for item in aligned if item["status"] == "CLOSE")
    missed_words = [item["word"] for item in aligned if item["status"] == "MISSED"]
    close_words = [item["word"] for item in aligned if item["status"] == "CLOSE"]

    accuracy_pct = round(((correct_cnt + 0.65 * close_cnt) / n) * 100.0, 1)
    completeness_pct = round(((correct_cnt + close_cnt) / n) * 100.0, 1)

    if accuracy_pct >= 90:
        feedback = "Phát âm rất chuẩn và rõ ràng! Bạn làm chủ câu này ở tốc độ tự nhiên."
    elif accuracy_pct >= 75:
        focus = ", ".join((close_words + missed_words)[:3])
        feedback = f"Khá tốt ({accuracy_pct}%)! Chỉ cần chú ý phát âm rõ hơn các từ: {focus}." if focus else f"Khá tốt ({accuracy_pct}%)!"
    elif accuracy_pct >= 45:
        focus = ", ".join((missed_words + close_words)[:4])
        feedback = f"Cần luyện chậm lại ở tốc độ 0.75x. Bấm nghe riêng từng từ màu đỏ/vàng: {focus}."
    else:
        feedback = "Hệ thống chưa nhận diện khớp nhiều từ. Hãy bấm 'Nghe mẫu chậm 0.75x' rồi đọc rõ từng cụm ngắn."

    return {
        "accuracy_pct": accuracy_pct,
        "completeness_pct": completeness_pct,
        "word_analysis": aligned,
        "feedback_vi": feedback,
        "missed_words": missed_words,
    }
