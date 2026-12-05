"""
Động cơ Đọc, Trích xuất An toàn & Phân tích Tài liệu Học tập Hybrid (STEM-EduAI V7.0).

Bảo mật tuyệt đối:
- Giới hạn kích thước <= 5 MB (HTTP 413).
- Chỉ cho phép .pdf, .docx, .txt, .md và kiểm tra Magic Bytes thực tế (%PDF- / PK\\x03\\x04) (HTTP 400).
- Đọc hoàn toàn trong bộ nhớ (BytesIO), KHÔNG lưu file thô lên ổ đĩa (chống Path Traversal & RCE).
- Chế độ Hybrid: ưu tiên Groq LLM (< 4.5s) khi có API Key, tự động chuyển sang Scikit-learn TfidfVectorizer
  Extractive NLP ngoại tuyến đảm bảo luôn sinh Tóm tắt, Khái niệm, Flashcards và 5 câu trắc nghiệm chuẩn.
"""

from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any

import httpx
import numpy as np
from fastapi import HTTPException
from sklearn.feature_extraction.text import TfidfVectorizer

from app.core.config import settings
from app.core.sanitizer import sanitize_text

MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_EXTRACTED_CHARS = 40_000
ALLOWED_EXTENSIONS = {".pdf": "PDF", ".docx": "DOCX", ".txt": "TXT", ".md": "MD"}

# Danh sách từ dừng ngắn gọn tiếng Việt + tiếng Anh dùng cho TF-IDF lọc từ khóa học thuật
_STOPWORDS = frozenset(
    {
        "và", "của", "là", "các", "trong", "cho", "với", "một", "những", "được", "có", "không",
        "khi", "từ", "theo", "như", "để", "tại", "trên", "này", "đó", "bằng", "hoặc", "về",
        "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "have",
        "has", "into", "they", "their", "about", "which", "will", "more", "than", "also",
    }
)


def validate_and_extract_upload(filename: str, raw_bytes: bytes) -> tuple[str, str, str]:
    """
    Kiểm tra kích thước, phần mở rộng, Magic Bytes và trích xuất văn bản thuần trong bộ nhớ.
    Trả về: (clean_filename, file_type, clean_text)
    """
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(
            status_code=413,
            detail="Tệp vượt quá giới hạn tối đa 5 MB. Vui lòng nén hoặc chia nhỏ tài liệu.",
        )
    if len(raw_bytes) == 0:
        raise HTTPException(status_code=400, detail="Tệp tải lên đang rỗng.")

    safe_name = sanitize_text(Path(filename or "tai_lieu.txt").name) or "tai_lieu.txt"
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Định dạng tệp không được hỗ trợ. Chỉ chấp nhận: .pdf, .docx, .txt, .md.",
        )
    file_type = ALLOWED_EXTENSIONS[ext]

    # Kiểm tra Magic Bytes thực tế chống giả mạo đuôi tệp
    if file_type == "PDF":
        if not raw_bytes.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=400,
                detail="Tệp PDF không hợp lệ (sai chữ ký Magic Bytes %PDF-). Từ chối tệp giả mạo.",
            )
        try:
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(raw_bytes))
            pages_text = []
            for page in reader.pages[:60]:
                pages_text.append(page.extract_text() or "")
            raw_text = "\n".join(pages_text)
        except Exception:
            raise HTTPException(status_code=400, detail="Không thể đọc nội dung tệp PDF này (tệp lỗi hoặc bị mã hóa).")
    elif file_type == "DOCX":
        if not raw_bytes.startswith(b"PK\x03\x04"):
            raise HTTPException(
                status_code=400,
                detail="Tệp DOCX không hợp lệ (sai chữ ký Magic Bytes ZIP/PK). Từ chối tệp giả mạo.",
            )
        try:
            import docx

            doc = docx.Document(io.BytesIO(raw_bytes))
            chunks = [p.text.strip() for p in doc.paragraphs if p.text and p.text.strip()]
            for tbl in doc.tables:
                for row in tbl.rows:
                    row_txt = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
                    if row_txt:
                        chunks.append(row_txt)
            raw_text = "\n".join(chunks)
        except Exception:
            raise HTTPException(status_code=400, detail="Không thể đọc nội dung tệp Word (.docx) này.")
    else:
        # TXT / MD: chặn tệp nhị phân giả danh text
        if b"\x00" in raw_bytes[:2048]:
            raise HTTPException(status_code=400, detail="Tệp văn bản chứa dữ liệu nhị phân không hợp lệ.")
        raw_text = raw_bytes.decode("utf-8", errors="replace")

    clean_text = _normalize_document_text(raw_text)
    if len(clean_text) < 20:
        raise HTTPException(
            status_code=400,
            detail="Văn bản trích xuất quá ngắn (tối thiểu 20 ký tự). Với PDF scan ảnh, hãy dán văn bản trực tiếp.",
        )
    return safe_name[:120], file_type, clean_text


def _normalize_document_text(raw_text: str) -> str:
    cleaned = sanitize_text(raw_text) or ""
    cleaned = re.sub(r"\r\n?", "\n", cleaned)
    cleaned = re.sub(r"[ \t]+", " ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned[:MAX_EXTRACTED_CHARS]


def _split_sentences(text: str) -> list[str]:
    """Tách văn bản thành các câu có nghĩa (độ dài >= 18 ký tự)."""
    blocks = [b.strip(" -•*#\t") for b in re.split(r"\n+", text) if b.strip()]
    sentences: list[str] = []
    for blk in blocks:
        parts = re.split(r"(?<=[.!?])\s+", blk)
        for p in parts:
            s = p.strip(" -•*\t")
            if len(s) >= 18:
                sentences.append(s)
    if not sentences and text.strip():
        sentences = [text.strip()[:300]]
    return sentences


def _analyze_with_groq(title: str, clean_text: str, subject_tag: str) -> dict[str, Any] | None:
    """Thử gọi Groq LLM trả về JSON chuẩn (timeout 4.5s). Trả None nếu chưa cấu hình hoặc lỗi."""
    api_key = (settings.GROQ_API_KEY or "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return None

    excerpt = clean_text[:6000]
    prompt = (
        f"Bạn là trợ lý sư phạm STEM. Hãy phân tích tài liệu '{title}' (môn: {subject_tag or 'Tổng hợp'}) "
        "và trả về DUY NHẤT một đối tượng JSON hợp lệ bằng tiếng Việt theo cấu trúc:\n"
        '{"summary_bullets": ["5-7 ý tóm tắt ngắn"], '
        '"key_concepts": [{"term": "...", "definition": "..."}], '
        '"flashcards": [{"front": "Câu hỏi/Khái niệm", "back": "Giải thích ngắn"}], '
        '"quiz_questions": [{"question": "...", "options": ["A", "B", "C", "D"], "correct_answer": "...", "explanation": "..."}]}\n'
        f"Nội dung tài liệu:\n{excerpt}"
    )
    try:
        resp = httpx.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json={
                "model": settings.GROQ_MODEL,
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.25,
                "max_tokens": 1400,
                "response_format": {"type": "json_object"},
            },
            timeout=4.5,
        )
        if resp.status_code != 200:
            return None
        content = resp.json()["choices"][0]["message"]["content"]
        parsed = json.loads(content)
        if (
            isinstance(parsed.get("summary_bullets"), list)
            and isinstance(parsed.get("flashcards"), list)
            and isinstance(parsed.get("quiz_questions"), list)
            and len(parsed["summary_bullets"]) >= 2
            and len(parsed["flashcards"]) >= 2
            and len(parsed["quiz_questions"]) >= 3
        ):
            parsed["ai_source"] = "GROQ_LLM"
            return parsed
    except Exception:
        return None
    return None


def _analyze_with_tfidf_local(title: str, clean_text: str, subject_tag: str) -> dict[str, Any]:
    """Pipeline NLP ngoại tuyến dùng Scikit-learn TfidfVectorizer: tóm tắt, khái niệm, Flashcards & 5 Quiz."""
    sentences = _split_sentences(clean_text)

    # 1. Xếp hạng câu quan trọng bằng ma trận TF-IDF
    if len(sentences) >= 2:
        try:
            vec = TfidfVectorizer(
                ngram_range=(1, 2),
                max_features=200,
                token_pattern=r"(?u)\b[A-Za-zÀ-ỹ0-9_]{3,}\b",
            )
            mat = vec.fit_transform(sentences)
            scores = np.asarray(mat.sum(axis=1)).ravel()
            # Ưu tiên nhẹ câu mở đầu & câu có độ dài vừa phải
            for idx, s in enumerate(sentences):
                if idx == 0:
                    scores[idx] *= 1.15
                if 40 <= len(s) <= 220:
                    scores[idx] *= 1.1
            top_indices = sorted(np.argsort(-scores)[: min(6, len(sentences))].tolist())
            summary_bullets = [sentences[i][:240] for i in top_indices]

            # Trích từ khóa nổi bật nhất từ toàn văn bản
            vocab_names = vec.get_feature_names_out()
            term_weights = np.asarray(mat.sum(axis=0)).ravel()
            ranked_terms = [
                vocab_names[i]
                for i in np.argsort(-term_weights)
                if vocab_names[i].lower() not in _STOPWORDS and not vocab_names[i].isdigit()
            ]
        except Exception:
            summary_bullets = sentences[: min(5, len(sentences))]
            ranked_terms = []
    else:
        summary_bullets = sentences[:1]
        ranked_terms = []

    # Bổ sung từ khóa dự phòng nếu văn bản rất ngắn
    if len(ranked_terms) < 6:
        words = re.findall(r"[A-Za-zÀ-ỹ0-9_]{4,}", clean_text)
        seen = {t.lower() for t in ranked_terms}
        for w in words:
            wl = w.lower()
            if wl not in _STOPWORDS and wl not in seen and not wl.isdigit():
                ranked_terms.append(w)
                seen.add(wl)
            if len(ranked_terms) >= 12:
                break
    while len(ranked_terms) < 6:
        ranked_terms.append(f"Khái niệm {len(ranked_terms) + 1}")

    # 2. Xây dựng Key Concepts & Flashcards gắn câu ngữ cảnh thật từ tài liệu
    key_concepts = []
    flashcards = []
    used_terms: set[str] = set()
    for term in ranked_terms:
        tl = term.lower()
        if tl in used_terms:
            continue
        used_terms.add(tl)
        context_sent = next(
            (s for s in sentences if re.search(rf"\b{re.escape(term)}\b", s, re.IGNORECASE)),
            summary_bullets[0],
        )
        key_concepts.append({"term": term, "definition": context_sent[:220]})
        flashcards.append(
            {
                "front": f"Trong tài liệu '{title}', nội dung chính gắn với **{term}** là gì?",
                "back": context_sent[:260],
            }
        )
        if len(flashcards) >= 6:
            break

    # 3. Sinh 5 câu trắc nghiệm 4 đáp án trực tiếp từ câu chứa từ khóa trong tài liệu
    quiz_questions = []
    distractor_pool = [t for t in ranked_terms[:14]]
    for idx in range(5):
        concept = key_concepts[idx % len(key_concepts)]
        target_term = concept["term"]
        src_sent = concept["definition"]
        masked = re.sub(rf"\b{re.escape(target_term)}\b", "______", src_sent, count=1, flags=re.IGNORECASE)
        if "______" not in masked:
            masked = f"Thuật ngữ nào được nhấn mạnh trong nhận định sau: \"{src_sent[:160]}\"?"

        distractors = [t for t in distractor_pool if t.lower() != target_term.lower()][:3]
        while len(distractors) < 3:
            distractors.append(f"Phương án nhiễu {len(distractors) + 1}")

        # Xoay vị trí đáp án đúng có kiểm soát để không cố định mãi ở vị trí A
        options = distractors[:]
        insert_pos = idx % 4
        options.insert(insert_pos, target_term)

        quiz_questions.append(
            {
                "id": idx + 1,
                "question": f"Câu {idx + 1}: Hoàn thành ý trọng tâm từ tài liệu: {masked}",
                "options": options[:4],
                "correct_answer": target_term,
                "explanation": f"Theo tài liệu gốc ({subject_tag or 'Tổng hợp'}): \"{src_sent[:220]}\"",
            }
        )

    return {
        "summary_bullets": summary_bullets,
        "key_concepts": key_concepts[:6],
        "flashcards": flashcards[:6],
        "quiz_questions": quiz_questions,
        "ai_source": "TFIDF_LOCAL",
    }


def analyze_study_text(title: str, clean_text: str, subject_tag: str = "") -> dict[str, Any]:
    """Phân tích văn bản học tập theo chế độ Hybrid (Groq LLM -> TF-IDF Local fallback)."""
    groq_result = _analyze_with_groq(title, clean_text, subject_tag)
    if groq_result is not None:
        return groq_result
    return _analyze_with_tfidf_local(title, clean_text, subject_tag)
