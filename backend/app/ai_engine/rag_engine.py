"""
Động cơ Local Vector RAG Xuyên Toàn Hệ thống (TF-IDF + Cosine Similarity — STEM-EduAI V8.0-A).

Lập chỉ mục tri thức trực tiếp từ 4 nguồn học liệu công khai trong SQLite:
  1. Bài học 5E (`lessons`) -> /lessons/{id}
  2. 20 Phòng thí nghiệm ảo (`simulations`) -> /simulations/{sim_id}
  3. Học Lập trình (`coding_lessons`) -> /coding/lessons/{slug}
  4. Tiếng Anh Toàn diện (`english_lessons`) -> /english/lessons/{slug}
Và trộn truy hồi ngữ cảnh cá nhân từ `study_documents` theo đúng `user_id` hiện tại (chống IDOR tuyệt đối).

Tốc độ truy hồi < 30ms hoàn toàn ngoại tuyến (hỗ trợ cả tiếng Việt có dấu & không dấu).
Khi có GROQ_API_KEY: đưa 3 đoạn truy hồi chuẩn vào prompt True RAG chống bịa đặt (hallucination).
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
import threading
import time
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import httpx
import joblib
import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import Normalizer

from app.core import database as core_database
from app.core.config import settings
from app.core.sanitizer import sanitize_text

logger = logging.getLogger(__name__)

ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
RAG_SEMANTIC_BUNDLE_PATH = ARTIFACTS_DIR / "rag_semantic_bundle.joblib"
TARGET_EMBEDDING_DIMS = 96
RRF_K = 40.0

_INDEX_LOCK = threading.Lock()
_CACHED_INDEX: Optional[dict[str, Any]] = None

_VI_EN_STOPWORDS = {
    "và", "của", "là", "các", "trong", "cho", "với", "một", "những", "được", "có", "không",
    "khi", "từ", "theo", "như", "để", "tại", "trên", "này", "đó", "bằng", "hoặc", "về",
    "va", "cua", "la", "cac", "trong", "cho", "voi", "mot", "nhung", "duoc", "co", "khong",
    "the", "and", "for", "with", "that", "this", "from", "are", "was", "were", "have",
    "has", "into", "they", "their", "about", "which", "will", "more", "than", "also",
    "giup", "em", "hoi", "la", "gi", "nhu", "the", "nao", "giai", "thich",
}


def _strip_vi_accents(text: str) -> str:
    """Chuyển tiếng Việt có dấu sang không dấu (kể cả đ/Đ -> d) để khớp truy vấn không dấu."""
    if not text:
        return ""
    replaced = text.replace("đ", "d").replace("Đ", "D")
    nfd = unicodedata.normalize("NFD", replaced)
    return "".join(ch for ch in nfd if unicodedata.category(ch) != "Mn")


def _normalize_tech_tokens(text: str) -> str:
    """Chuẩn hóa các ký hiệu lập trình / khoa học đặc biệt (C++, C#, pH, Ôm/Ohm...)."""
    s = (text or "").lower()
    s = s.replace("c++", " cpp cplusplus ")
    s = s.replace("c#", " csharp ")
    s = re.sub(r"\bngôn ngữ c\b", " ngon_ngu_c ngon ngu c ", s)
    s = re.sub(r"\btrong c\b", " trong_c trong c ngon_ngu_c ", s)
    s = re.sub(r"\bôm\b", " om ohm ", s)
    s = re.sub(r"\bohm\b", " om ohm ", s)
    return s


def _build_dual_search_text(text: str) -> str:
    """Tạo chuỗi tìm kiếm song ngữ có dấu + không dấu cho TfidfVectorizer."""
    norm = _normalize_tech_tokens(text)
    plain = _strip_vi_accents(norm)
    return f"{norm} {plain}"


def _clean_snippet(raw: str, max_len: int = 240) -> str:
    if not raw:
        return ""
    text = re.sub(r"[#*`>]+", " ", raw)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_len:
        return text
    return text[: max_len - 1].rsplit(" ", 1)[0].rstrip(".,;:") + "…"


def _extract_formulas(text: str) -> list[str]:
    if not text:
        return []
    blocks = re.findall(r"\$\$(.+?)\$\$", text, flags=re.DOTALL)
    if blocks:
        return [b.strip() for b in blocks[:2]]
    inlines = re.findall(r"\$([^$\n]{3,90})\$", text)
    return [i.strip() for i in inlines[:2]]


def _safe_json_text(raw_json: Optional[str]) -> str:
    if not raw_json:
        return ""
    try:
        parsed = json.loads(raw_json)
    except Exception:
        return ""
    parts: list[str] = []
    if isinstance(parsed, list):
        for item in parsed[:12]:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                parts.extend(str(v) for v in item.values() if isinstance(v, (str, int, float)))
    elif isinstance(parsed, dict):
        parts.extend(str(v) for v in parsed.values() if isinstance(v, (str, int, float)))
    return " ".join(parts)


def _get_conn_db_key(conn: sqlite3.Connection) -> str:
    try:
        rows = conn.execute("PRAGMA database_list;").fetchall()
        for r in rows:
            if r["name"] == "main":
                return str(r["file"] or core_database.DB_FILE)
    except Exception:
        pass
    return str(core_database.DB_FILE)


def _table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def _load_public_documents(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Đọc toàn bộ tài liệu tri thức công khai từ 4 phân hệ trong SQLite."""
    docs: list[dict[str, Any]] = []

    # 1. Bài học 5E (`lessons`)
    if _table_exists(conn, "lessons"):
        rows = conn.execute(
            """
            SELECT l.lesson_id, l.title, l.content_md, l.engage_prompt, l.yccd_text,
                   t.title AS topic_title, t.grade_level, t.learning_goal,
                   s.code AS subject_code, COALESCE(d.name, s.name) AS discipline_name
            FROM lessons l
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            WHERE l.status = 'PUBLISHED'
            ORDER BY l.lesson_id ASC
            """
        ).fetchall()
        for r in rows:
            body_parts = [
                r["title"] or "",
                r["topic_title"] or "",
                r["discipline_name"] or "",
                r["learning_goal"] or "",
                r["yccd_text"] or "",
                r["engage_prompt"] or "",
                r["content_md"] or "",
            ]
            full_text = "\n".join(p for p in body_parts if p)
            search_text = _build_dual_search_text(
                f"{r['title']} {r['title']} {r['topic_title']} {r['discipline_name']} {full_text}"
            )
            docs.append(
                {
                    "source_type": "LESSON",
                    "source_id": int(r["lesson_id"]),
                    "title": r["title"],
                    "subtitle": f"Bài học 5E · {r['discipline_name']} · Lớp {r['grade_level']}",
                    "category": r["discipline_name"] or r["subject_code"],
                    "route": f"/lessons/{r['lesson_id']}",
                    "snippet": _clean_snippet(r["learning_goal"] or r["engage_prompt"] or r["content_md"] or ""),
                    "body": full_text[:3600],
                    "formulas": _extract_formulas(r["content_md"] or ""),
                    "code_sample": "",
                    "search_text": search_text,
                }
            )

    # 2. 20 Phòng Thí nghiệm ảo (`simulations`)
    if _table_exists(conn, "simulations"):
        rows = conn.execute(
            """
            SELECT sim.sim_id, sim.sim_type, sim.title, sim.guide_text,
                   l.title AS lesson_title, t.grade_level, t.learning_goal,
                   COALESCE(d.name, s.name) AS discipline_name
            FROM simulations sim
            JOIN lessons l ON l.lesson_id = sim.lesson_id
            JOIN topics t ON t.topic_id = l.topic_id
            JOIN stem_subjects s ON s.subject_id = t.subject_id
            LEFT JOIN disciplines d ON d.discipline_id = t.discipline_id
            ORDER BY sim.sim_id ASC
            """
        ).fetchall()
        for r in rows:
            full_text = "\n".join(
                p
                for p in [
                    r["title"] or "",
                    r["sim_type"] or "",
                    r["discipline_name"] or "",
                    r["lesson_title"] or "",
                    r["guide_text"] or "",
                    r["learning_goal"] or "",
                ]
                if p
            )
            search_text = _build_dual_search_text(
                f"{r['title']} {r['title']} {r['discipline_name']} {r['sim_type']} {full_text}"
            )
            docs.append(
                {
                    "source_type": "SIMULATION",
                    "source_id": int(r["sim_id"]),
                    "title": r["title"],
                    "subtitle": f"Phòng Lab Canvas · {r['discipline_name']} · Lớp {r['grade_level']}",
                    "category": r["discipline_name"] or "Phòng Lab",
                    "route": f"/simulations/{r['sim_id']}",
                    "snippet": _clean_snippet(r["guide_text"] or r["learning_goal"] or ""),
                    "body": full_text[:1200],
                    "formulas": _extract_formulas(r["guide_text"] or ""),
                    "code_sample": "",
                    "search_text": search_text,
                }
            )

    # 3. Phân hệ Học Lập trình (`coding_lessons`)
    if _table_exists(conn, "coding_lessons") and _table_exists(conn, "coding_tracks"):
        rows = conn.execute(
            """
            SELECT cl.lesson_id, cl.slug, cl.level_code, cl.title, cl.summary,
                   cl.theory_md, cl.why_written, cl.why_output, cl.common_pitfall,
                   cl.example_code, ct.name AS track_name, ct.slug AS track_slug
            FROM coding_lessons cl
            JOIN coding_tracks ct ON ct.track_id = cl.track_id
            ORDER BY cl.lesson_id ASC
            """
        ).fetchall()
        for r in rows:
            full_text = "\n".join(
                p
                for p in [
                    r["track_name"] or "",
                    r["title"] or "",
                    r["summary"] or "",
                    r["theory_md"] or "",
                    r["why_written"] or "",
                    r["why_output"] or "",
                    r["common_pitfall"] or "",
                ]
                if p
            )
            search_text = _build_dual_search_text(
                f"{r['track_name']} {r['title']} {r['title']} {r['summary']} {full_text} {(r['example_code'] or '')[:350]}"
            )
            docs.append(
                {
                    "source_type": "CODING",
                    "source_id": int(r["lesson_id"]),
                    "title": r["title"],
                    "subtitle": f"Học Lập trình · {r['track_name']} · {r['level_code']}",
                    "category": r["track_name"],
                    "route": f"/coding/lessons/{r['slug']}",
                    "snippet": _clean_snippet(r["summary"] or r["why_written"] or r["theory_md"] or ""),
                    "body": full_text[:1600],
                    "formulas": [],
                    "code_sample": (r["example_code"] or "")[:360].strip(),
                    "search_text": search_text,
                }
            )

    # 4. Phân hệ Tiếng Anh (`english_lessons`)
    if _table_exists(conn, "english_lessons") and _table_exists(conn, "english_tracks"):
        rows = conn.execute(
            """
            SELECT el.lesson_id, el.slug, el.level_code, el.grade_number, el.cert_code,
                   el.cefr_level, el.title, el.summary, el.grammar_md,
                   el.vocab_json, el.formula_json, el.common_mistakes_json,
                   et.name AS track_name
            FROM english_lessons el
            JOIN english_tracks et ON et.track_id = el.track_id
            ORDER BY el.lesson_id ASC
            """
        ).fetchall()
        for r in rows:
            extra_txt = " ".join(
                [
                    _safe_json_text(r["formula_json"]),
                    _safe_json_text(r["common_mistakes_json"]),
                    _safe_json_text(r["vocab_json"]),
                ]
            )
            grade_hint = f"Lớp {r['grade_number']}" if r["grade_number"] else (r["cert_code"] or r["cefr_level"])
            full_text = "\n".join(
                p
                for p in [
                    f"Tiếng Anh {r['track_name']}",
                    r["title"] or "",
                    r["summary"] or "",
                    r["grammar_md"] or "",
                    extra_txt,
                ]
                if p
            )
            search_text = _build_dual_search_text(
                f"tiếng anh english {r['track_name']} {r['title']} {r['title']} {r['summary']} {full_text}"
            )
            docs.append(
                {
                    "source_type": "ENGLISH",
                    "source_id": int(r["lesson_id"]),
                    "title": r["title"],
                    "subtitle": f"Tiếng Anh · {r['track_name']} · {grade_hint} ({r['cefr_level']})",
                    "category": r["track_name"],
                    "route": f"/english/lessons/{r['slug']}",
                    "snippet": _clean_snippet(r["summary"] or r["grammar_md"] or ""),
                    "body": full_text[:1600],
                    "formulas": [],
                    "code_sample": "",
                    "search_text": search_text,
                }
            )

    return docs


def _semantic_chunk_document(doc: dict[str, Any], target_chars: int = 380) -> list[dict[str, Any]]:
    """
    Tách học liệu thành các đoạn tri thức có cấu trúc (Chunks ~250–450 ký tự),
    giữ nguyên trọn vẹn khối công thức KaTeX ($$...$$) và tiêu đề mục Markdown.
    """
    raw_body = (doc.get("body") or doc.get("snippet") or "").strip()
    if not raw_body:
        raw_body = doc.get("title") or ""

    # Bảo vệ khối $$...$$ không bị cắt đôi khi tách đoạn theo dòng trống
    protected = re.sub(
        r"\$\$.*?\$\$",
        lambda m: m.group(0).replace("\n", " "),
        raw_body,
        flags=re.DOTALL,
    )
    paragraphs = [p.strip() for p in re.split(r"\n{1,}", protected) if p.strip()]

    chunk_texts: list[str] = []
    cur_buf = ""
    current_heading = ""
    for para in paragraphs:
        if para.startswith("#"):
            if cur_buf and len(cur_buf) >= 160:
                chunk_texts.append(cur_buf.strip())
                cur_buf = ""
            current_heading = para.lstrip("# ").strip()
            cur_buf = f"{current_heading}: " if current_heading else ""
            continue
        candidate = f"{cur_buf}\n{para}".strip() if cur_buf else para
        if len(candidate) <= target_chars + 90 or len(cur_buf) < 120:
            cur_buf = candidate
        else:
            chunk_texts.append(cur_buf.strip())
            prefix = f"{current_heading}: " if current_heading and len(current_heading) < 80 else ""
            cur_buf = f"{prefix}{para}".strip()
    if cur_buf.strip():
        chunk_texts.append(cur_buf.strip())

    if not chunk_texts:
        chunk_texts = [raw_body[:450]]

    chunks: list[dict[str, Any]] = []
    parent_formulas = doc.get("formulas") or []
    for idx, c_text in enumerate(chunk_texts):
        c_formulas = _extract_formulas(c_text) or parent_formulas
        c_snippet = _clean_snippet(c_text, max_len=260)
        # Ghép tiêu đề + phân môn vào chuỗi tìm kiếm để mỗi chunk giữ đủ ngữ cảnh môn học
        c_search = _build_dual_search_text(
            f"{doc['title']} {doc['title']} {doc['category']} {doc['subtitle']} {c_text}"
        )
        chunks.append(
            {
                "chunk_id": f"{doc['source_type']}:{doc['source_id']}#c{idx}",
                "source_type": doc["source_type"],
                "source_id": doc["source_id"],
                "title": doc["title"],
                "subtitle": doc["subtitle"],
                "category": doc["category"],
                "route": doc["route"],
                "snippet": c_snippet,
                "body": c_text[:1200],
                "formulas": c_formulas[:3],
                "code_sample": doc.get("code_sample") or "",
                "search_text": c_search,
            }
        )
    return chunks


def build_knowledge_index(conn: Optional[sqlite3.Connection] = None) -> dict[str, Any]:
    """
    Xây dựng chỉ mục Hybrid Dense + Sparse Chunked RAG (V8.2):
    - Nhánh Sparse: TF-IDF (word 1-2g có dấu + không dấu) trên toàn bộ Semantic Chunks.
    - Nhánh Dense: TruncatedSVD (LSA Embeddings 96 chiều) + L2 Normalizer, lưu cache rag_semantic_bundle.joblib.
    """
    global _CACHED_INDEX
    owns_conn = conn is None
    active_conn = conn or core_database.get_db_connection()
    try:
        t0 = time.perf_counter()
        db_key = _get_conn_db_key(active_conn)
        docs = _load_public_documents(active_conn)

        chunks: list[dict[str, Any]] = []
        for d in docs:
            chunks.extend(_semantic_chunk_document(d))

        corpus = [c["search_text"] for c in chunks] if chunks else ["stem eduai"]
        vectorizer = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            max_features=20000,
            token_pattern=r"(?u)\b[a-zA-Z0-9À-ỹ_]{1,}\b",
        )
        sparse_matrix = vectorizer.fit_transform(corpus)

        # Huấn luyện không gian nhúng vector đặc LSA (TruncatedSVD 96 chiều + L2 Normalizer)
        max_rank = max(2, min(sparse_matrix.shape[0] - 1, sparse_matrix.shape[1] - 1))
        n_dims = min(TARGET_EMBEDDING_DIMS, max_rank)
        svd: Optional[TruncatedSVD] = None
        normalizer: Optional[Normalizer] = None
        dense_matrix: Optional[np.ndarray] = None
        if sparse_matrix.shape[0] >= 3 and sparse_matrix.shape[1] >= 3:
            svd = TruncatedSVD(n_components=n_dims, random_state=42)
            normalizer = Normalizer(copy=False)
            dense_matrix = normalizer.fit_transform(svd.fit_transform(sparse_matrix)).astype(np.float32)

        breakdown: dict[str, int] = {
            "LESSON": 0,
            "SIMULATION": 0,
            "CODING": 0,
            "ENGLISH": 0,
        }
        for d in docs:
            st = d["source_type"]
            breakdown[st] = breakdown.get(st, 0) + 1

        built_ms = round((time.perf_counter() - t0) * 1000.0, 1)

        # Đóng gói artifact ngữ nghĩa rag_semantic_bundle.joblib (không ghi đè liên tục trong pytest tạm)
        try:
            ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
            is_temp_db = "temp" in db_key.lower() or "pytest" in db_key.lower()
            if (not is_temp_db or not RAG_SEMANTIC_BUNDLE_PATH.exists()) and svd is not None and dense_matrix is not None:
                joblib.dump(
                    {
                        "version": "v8.2.0-hybrid-lsa",
                        "embedding_dims": int(n_dims),
                        "total_documents": len(docs),
                        "indexed_chunks": len(chunks),
                        "vocab_size": int(len(vectorizer.vocabulary_)),
                        "vectorizer": vectorizer,
                        "svd": svd,
                        "normalizer": normalizer,
                        "dense_shape": list(dense_matrix.shape),
                    },
                    RAG_SEMANTIC_BUNDLE_PATH,
                    compress=3,
                )
        except Exception as exc:
            logger.warning("Không lưu được rag_semantic_bundle.joblib: %s", exc)

        idx_obj = {
            "db_key": db_key,
            "docs": docs,
            "chunks": chunks,
            "vectorizer": vectorizer,
            "matrix": sparse_matrix,
            "svd": svd,
            "normalizer": normalizer,
            "dense_matrix": dense_matrix,
            "embedding_dims": int(n_dims if dense_matrix is not None else 0),
            "indexed_chunks": len(chunks),
            "retrieval_mode": "HYBRID_SPARSE_DENSE_RRF",
            "breakdown": breakdown,
            "total_documents": len(docs),
            "vocab_size": int(len(vectorizer.vocabulary_)),
            "built_ms": built_ms,
            "built_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        }
        with _INDEX_LOCK:
            _CACHED_INDEX = idx_obj
        return idx_obj
    finally:
        if owns_conn:
            active_conn.close()


def refresh_index(conn: Optional[sqlite3.Connection] = None) -> dict[str, Any]:
    """Làm mới chỉ mục Vector RAG ngay lập tức từ SQLite hiện hành."""
    return build_knowledge_index(conn=conn)


def ensure_index_ready(conn: Optional[sqlite3.Connection] = None) -> dict[str, Any]:
    """Trả về chỉ mục cache nếu cùng DB; tự động xây mới khi DB thay đổi (hỗ trợ cả pytest isolation)."""
    expected_key = _get_conn_db_key(conn) if conn is not None else str(core_database.DB_FILE)
    with _INDEX_LOCK:
        if _CACHED_INDEX is not None and _CACHED_INDEX.get("db_key") == expected_key and _CACHED_INDEX["total_documents"] > 0:
            return _CACHED_INDEX
    return build_knowledge_index(conn=conn)


def _search_user_private_documents(
    query_dual: str,
    user_id: int,
    conn: Optional[sqlite3.Connection] = None,
) -> list[tuple[float, dict[str, Any]]]:
    """
    Truy hồi ngữ cảnh từ tài liệu cá nhân `study_documents` CHỈ thuộc `user_id` hiện tại.
    Tuyệt đối không trộn vào chỉ mục công khai dùng chung — chống IDOR 100%.
    """
    owns_conn = conn is None
    active_conn = conn or core_database.get_db_connection()
    try:
        if not _table_exists(active_conn, "study_documents"):
            return []
        rows = active_conn.execute(
            """
            SELECT doc_id, filename, file_type, subject_tag, raw_excerpt, summary_json
            FROM study_documents
            WHERE user_id = ?
            ORDER BY doc_id DESC
            LIMIT 25
            """,
            (user_id,),
        ).fetchall()
        if not rows:
            return []

        private_docs: list[dict[str, Any]] = []
        texts: list[str] = []
        for r in rows:
            summary_txt = _safe_json_text(r["summary_json"])
            body = "\n".join(
                p for p in [r["filename"] or "", r["subject_tag"] or "", r["raw_excerpt"] or "", summary_txt] if p
            )
            search_txt = _build_dual_search_text(f"{r['filename']} {r['subject_tag'] or ''} {body}")
            texts.append(search_txt)
            private_docs.append(
                {
                    "source_type": "DOCUMENT",
                    "source_id": int(r["doc_id"]),
                    "title": r["filename"],
                    "subtitle": f"Tài liệu cá nhân ({r['file_type']}) · {r['subject_tag'] or 'Tài liệu AI'}",
                    "category": r["subject_tag"] or "Tài liệu cá nhân",
                    "route": "/documents",
                    "snippet": _clean_snippet(summary_txt or r["raw_excerpt"] or ""),
                    "body": body[:1400],
                    "formulas": _extract_formulas(body),
                    "code_sample": "",
                }
            )

        local_vec = TfidfVectorizer(
            ngram_range=(1, 2),
            sublinear_tf=True,
            token_pattern=r"(?u)\b[a-zA-Z0-9À-ỹ_]{1,}\b",
        )
        mat = local_vec.fit_transform([query_dual] + texts)
        sims = cosine_similarity(mat[0:1], mat[1:]).ravel()
        scored: list[tuple[float, dict[str, Any]]] = []
        for idx, score in enumerate(sims):
            if float(score) >= 0.08:
                scored.append((float(score), private_docs[idx]))
        return scored
    except Exception:
        return []
    finally:
        if owns_conn:
            active_conn.close()


_SUBJECT_BOOST_TOKENS: dict[str, tuple[str, ...]] = {
    "PHYSICS": ("vat ly", "physics"),
    "CHEMISTRY": ("hoa hoc", "chemistry"),
    "BIOLOGY": ("sinh hoc", "biology"),
    "ASTRONOMY": ("thien van", "astronomy"),
    "COMPUTER_SCIENCE": ("tin hoc", "thuat toan", "computer"),
    "ELECTRICAL_ENG": ("dien", "electrical"),
    "MECHANICS_ROBOTICS": ("co khi", "robot", "mechanics"),
    "APPLIED_MATH": ("toan", "math"),
    "CODING_PYTHON": ("python",),
    "CODING_C": ("ngon ngu c", "lap trinh c"),
    "CODING_CPP": ("c++", "cpp"),
    "CODING_JAVA": ("java",),
    "CODING_HTML_CSS": ("html", "css"),
    "ENGLISH": ("tieng anh", "english", "ielts", "vstep"),
}


def retrieve(
    query: str,
    top_k: int = 3,
    user_id: Optional[int] = None,
    conn: Optional[sqlite3.Connection] = None,
    subject_code: Optional[str] = None,
) -> list[dict[str, Any]]:
    """
    Truy hồi Hybrid Dense + Sparse Chunked RAG với Reciprocal Rank Fusion (RRF < 25ms):
    1. Nhánh Sparse: TF-IDF Cosine trên toàn bộ Semantic Chunks (có dấu + không dấu).
    2. Nhánh Dense: Cosine Similarity trên vector đặc 96 chiều LSA (TruncatedSVD).
    3. Hợp nhất hạng RRF: score_RRF(c) = 1/(40 + rank_sparse) + 1/(40 + rank_dense).
    Tự động trộn tài liệu cá nhân `study_documents` CHỈ của `user_id` hiện tại (chống IDOR).
    """
    clean_q = sanitize_text(query) or ""
    if not clean_q.strip():
        return []

    index = ensure_index_ready(conn=conn)
    chunks = index.get("chunks") or index.get("docs") or []
    if not chunks:
        return []

    query_dual = _build_dual_search_text(clean_q)
    q_sparse = index["vectorizer"].transform([query_dual])
    sparse_sims = cosine_similarity(q_sparse, index["matrix"]).ravel()

    # Nhánh Dense LSA 96 chiều
    svd = index.get("svd")
    normalizer = index.get("normalizer")
    dense_mat = index.get("dense_matrix")
    if svd is not None and normalizer is not None and dense_mat is not None:
        q_dense_raw = svd.transform(q_sparse)
        if float(np.linalg.norm(q_dense_raw)) > 1e-9:
            q_dense = normalizer.transform(q_dense_raw).astype(np.float32)
            dense_sims = (dense_mat @ q_dense.T).ravel()
        else:
            dense_sims = np.zeros(len(chunks), dtype=np.float32)
    else:
        dense_sims = np.zeros(len(chunks), dtype=np.float32)

    # Tính thứ hạng (1-based) cho RRF
    n_chunks = len(chunks)
    sparse_order = np.argsort(-sparse_sims)
    dense_order = np.argsort(-dense_sims)
    sparse_rank = np.empty(n_chunks, dtype=np.float64)
    dense_rank = np.empty(n_chunks, dtype=np.float64)
    sparse_rank[sparse_order] = np.arange(1, n_chunks + 1, dtype=np.float64)
    dense_rank[dense_order] = np.arange(1, n_chunks + 1, dtype=np.float64)

    q_plain_tokens = [
        t for t in re.findall(r"[a-z0-9_]{2,}", _strip_vi_accents(_normalize_tech_tokens(clean_q)))
        if t not in _VI_EN_STOPWORDS
    ]
    subj_tokens = _SUBJECT_BOOST_TOKENS.get((subject_code or "").upper(), ())

    # Chỉ chấm chi tiết tập ứng viên top 40 từ mỗi nhánh để đảm bảo tốc độ < 15ms
    candidate_indices = set(sparse_order[:40].tolist()) | set(dense_order[:40].tolist())
    max_possible_rrf = (1.0 / (RRF_K + 1.0)) + (1.0 / (RRF_K + 1.0))

    scored_candidates: list[tuple[float, float, float, float, dict[str, Any]]] = []
    for idx in candidate_indices:
        sp = float(sparse_sims[idx])
        dn = max(0.0, float(dense_sims[idx]))
        if sp <= 0.005 and dn <= 0.15 and not q_plain_tokens:
            continue
        chunk = chunks[idx]
        rrf_val = (1.0 / (RRF_K + float(sparse_rank[idx]))) + (1.0 / (RRF_K + float(dense_rank[idx])))
        # Điểm hiển thị lai kết hợp sparse + dense + chuẩn hóa RRF
        combined = 0.52 * sp + 0.24 * dn + 0.24 * (rrf_val / max_possible_rrf)

        if q_plain_tokens:
            title_plain = _strip_vi_accents(_normalize_tech_tokens(f"{chunk['title']} {chunk['category']}"))
            matched_in_title = sum(1 for tok in q_plain_tokens if tok in title_plain)
            if matched_in_title > 0:
                combined = min(0.99, combined + 0.14 * (matched_in_title / len(q_plain_tokens)))
        if subj_tokens:
            cat_plain = _strip_vi_accents(f"{chunk['category']} {chunk['subtitle']}".lower())
            if any(st in cat_plain for st in subj_tokens):
                combined = min(0.99, combined + 0.08)

        if combined >= 0.05 or sp >= 0.025 or dn >= 0.35:
            scored_candidates.append((combined, rrf_val, sp, dn, chunk))

    # Trộn tài liệu cá nhân của ĐÚNG user_id hiện tại (tuyệt đối không lộ tài liệu người khác)
    if user_id is not None:
        private_hits = _search_user_private_documents(query_dual, user_id=user_id, conn=conn)
        for p_score, p_doc in private_hits:
            p_plain = _strip_vi_accents(_normalize_tech_tokens(f"{p_doc['title']} {p_doc['body']}"))
            tok_ratio = (
                sum(1 for tok in q_plain_tokens if tok in p_plain) / len(q_plain_tokens)
                if q_plain_tokens
                else 0.0
            )
            # Chuẩn hóa điểm tài liệu cá nhân cùng thang với điểm lai RRF của khối công khai
            p_combined = min(0.99, 0.52 * p_score + 0.24 + 0.24 * tok_ratio)
            scored_candidates.append((p_combined, max(0.04, 0.02 + 0.028 * tok_ratio), p_score, 0.0, p_doc))

    scored_candidates.sort(key=lambda tup: tup[0], reverse=True)

    if not scored_candidates and n_chunks > 0:
        best_idx = int(sparse_order[0])
        scored_candidates.append(
            (
                max(0.05, float(sparse_sims[best_idx])),
                1.0 / (RRF_K + 1.0),
                float(sparse_sims[best_idx]),
                float(dense_sims[best_idx]),
                chunks[best_idx],
            )
        )

    results: list[dict[str, Any]] = []
    seen_sources: set[str] = set()
    for combined, rrf_val, sp, dn, doc in scored_candidates:
        dedup_key = f"{doc['source_type']}:{doc['source_id']}"
        if dedup_key in seen_sources:
            continue
        seen_sources.add(dedup_key)
        clipped = min(0.99, max(0.0, float(combined)))
        results.append(
            {
                "source_type": doc["source_type"],
                "source_id": doc["source_id"],
                "chunk_id": doc.get("chunk_id") or dedup_key,
                "title": doc["title"],
                "subtitle": doc["subtitle"],
                "category": doc["category"],
                "snippet": doc["snippet"],
                "body": doc["body"],
                "formulas": doc.get("formulas") or [],
                "code_sample": doc.get("code_sample") or "",
                "similarity_score": round(clipped, 4),
                "similarity_pct": round(clipped * 100.0, 1),
                "rrf_score": round(float(rrf_val), 5),
                "sparse_score": round(float(sp), 4),
                "dense_score": round(float(dn), 4),
                "route": doc["route"],
            }
        )
        if len(results) >= top_k:
            break
    return results


def format_citations(hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Chuyển danh sách đoạn truy hồi sang định dạng thẻ nguồn trích dẫn gọn gàng cho API/UI."""
    return [
        {
            "source_type": h["source_type"],
            "source_id": h["source_id"],
            "title": h["title"],
            "subtitle": h["subtitle"],
            "category": h["category"],
            "snippet": h["snippet"],
            "similarity_score": h["similarity_score"],
            "similarity_pct": h["similarity_pct"],
            "route": h["route"],
        }
        for h in hits
    ]


def _call_groq_true_rag(
    clean_query: str,
    hits: list[dict[str, Any]],
    context_meta: Optional[dict[str, Any]] = None,
    recent_history: Optional[list[dict[str, Any]]] = None,
) -> Optional[str]:
    """True RAG qua Groq LLM: nạp chính 3 đoạn truy hồi từ SQLite làm ngữ cảnh chuẩn chống bịa đặt."""
    api_key = (settings.GROQ_API_KEY or "").strip()
    if not api_key or api_key == "your_groq_api_key_here":
        return None

    rag_context_blocks = []
    for i, h in enumerate(hits[:3], start=1):
        rag_context_blocks.append(
            f"[Nguồn {i}: {h['title']} ({h['subtitle']}) — khớp {h['similarity_pct']}%]\n{h['body'][:550]}"
        )
    rag_context = "\n\n".join(rag_context_blocks)
    page_ctx = ""
    if context_meta and context_meta.get("title"):
        page_ctx = f" Trang đang mở: {context_meta.get('title')}."

    system_prompt = (
        "Bạn là Trợ lý Tri thức STEM-EduAI (True RAG) cho học sinh THCS/THPT Việt Nam. "
        "CHỈ tổng hợp dựa trên các nguồn học liệu trích xuất bên dưới, không bịa đặt công thức ngoài tài liệu. "
        "Trả lời bằng tiếng Việt rõ ràng, ngắn gọn dưới 200 từ, dùng Markdown và LaTeX ($...$ hoặc $$...$$), "
        "kết thúc bằng 1 câu hỏi gợi mở Socratic."
        f"{page_ctx}\n\nHỌC LIỆU TRUY HỒI:\n{rag_context}"
    )

    messages: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
    for item in (recent_history or [])[-4:]:
        messages.append({"role": item["role"], "content": str(item["content"])[:400]})
    messages.append({"role": "user", "content": clean_query})

    try:
        with httpx.Client(timeout=3.8) as client:
            resp = client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={
                    "model": settings.GROQ_MODEL,
                    "messages": messages,
                    "temperature": 0.3,
                    "max_tokens": 440,
                },
            )
            if resp.status_code == 200:
                text = resp.json()["choices"][0]["message"]["content"].strip()
                if text:
                    return sanitize_text(text)
    except Exception as exc:
        logger.warning("Groq True RAG fallback về RAG_LOCAL do: %s", exc)
    return None


def _synthesize_offline_rag_answer(clean_query: str, hits: list[dict[str, Any]]) -> str:
    """Tổng hợp câu trả lời mạch lạc trực tiếp từ các đoạn tri thức truy hồi ngoại tuyến (RAG_LOCAL)."""
    if not hits:
        return (
            f"### Chưa tìm thấy đoạn khớp cao cho: *{clean_query}*\n\n"
            "Hệ thống đã quét toàn bộ Bài học 5E, 20 Phòng Lab, Lập trình và Tiếng Anh nhưng chưa thấy từ khóa sát nghĩa. "
            "Hãy thử gõ rõ tên khái niệm hơn (ví dụ: *định luật Ôm*, *chuyển động ném xiên*, *con trỏ trong C*, *câu điều kiện tiếng Anh*)."
        )

    primary = hits[0]
    lines: list[str] = [
        f"### Tổng hợp từ học liệu STEM-EduAI: *{primary['title']}*",
        "",
        f"**Trọng tâm liên quan nhất** (*{primary['subtitle']}* — độ khớp **{primary['similarity_pct']}%**):",
        primary["snippet"],
    ]

    # Trích công thức KaTeX nếu có trong đoạn tri thức khớp nhất
    formulas: list[str] = []
    for h in hits:
        for f in h.get("formulas") or []:
            if f not in formulas:
                formulas.append(f)
    if formulas:
        lines.append("")
        lines.append("**Công thức trích xuất từ bài học:**")
        for f in formulas[:2]:
            lines.append(f"$${f}$$")

    # Trích ví dụ mã nguồn ngắn nếu nguồn khớp là bài Lập trình
    if primary.get("code_sample"):
        lines.append("")
        lines.append("**Đoạn mã minh họa trích từ bài học:**")
        lines.append(f"```\n{primary['code_sample'][:280]}\n```")

    # Bổ sung ý liên kết từ nguồn thứ 2 & thứ 3
    if len(hits) > 1:
        lines.append("")
        lines.append("**Học liệu mở rộng liên quan:**")
        for extra in hits[1:3]:
            lines.append(f"- **{extra['title']}** (*{extra['subtitle']}*, khớp {extra['similarity_pct']}%): {extra['snippet'][:140]}")

    lines.append("")
    lines.append(
        "> **Gợi ý hành động:** Bấm vào thẻ nguồn trích dẫn bên dưới để mở thẳng bài học đầy đủ hoặc phòng thí nghiệm tương ứng."
    )
    return "\n".join(lines)


def answer_with_rag(
    query: str,
    user_id: Optional[int] = None,
    context_meta: Optional[dict[str, Any]] = None,
    recent_history: Optional[list[dict[str, Any]]] = None,
    top_k: int = 3,
    conn: Optional[sqlite3.Connection] = None,
) -> dict[str, Any]:
    """Chạy toàn bộ luồng RAG (Truy hồi Cosine TF-IDF < 30ms + Tổng hợp Groq True RAG hoặc RAG_LOCAL)."""
    clean_query = sanitize_text(query) or ""
    if len(clean_query.strip()) < 2:
        clean_query = "Tổng quan kiến thức STEM trọng tâm"

    t0 = time.perf_counter()
    hits = retrieve(clean_query, top_k=top_k, user_id=user_id, conn=conn)
    retrieval_ms = round((time.perf_counter() - t0) * 1000.0, 2)

    llm_answer = _call_groq_true_rag(clean_query, hits, context_meta=context_meta, recent_history=recent_history)
    if llm_answer:
        reply_md = llm_answer
        source = "GROQ_RAG"
    else:
        reply_md = _synthesize_offline_rag_answer(clean_query, hits)
        source = "RAG_LOCAL"

    index = ensure_index_ready(conn=conn)
    return {
        "query": clean_query,
        "source": source,
        "reply_md": reply_md,
        "citations": format_citations(hits),
        "retrieval_ms": retrieval_ms,
        "indexed_total": index["total_documents"],
    }


def get_rag_status(
    user_id: Optional[int] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> dict[str, Any]:
    """Thống kê số lượng tài liệu đã lập chỉ mục theo từng phân hệ + tài liệu riêng của người dùng."""
    index = ensure_index_ready(conn=conn)
    user_docs_count = 0
    if user_id is not None:
        owns_conn = conn is None
        active_conn = conn or core_database.get_db_connection()
        try:
            if _table_exists(active_conn, "study_documents"):
                row = active_conn.execute(
                    "SELECT COUNT(*) AS c FROM study_documents WHERE user_id = ?",
                    (user_id,),
                ).fetchone()
                user_docs_count = int((row["c"] if row else 0) or 0)
        finally:
            if owns_conn:
                active_conn.close()

    return {
        "index_ready": True,
        "engine": "Hybrid Dense-Sparse Chunked RAG (TF-IDF + 96-dim TruncatedSVD LSA + RRF)",
        "retrieval_mode": index.get("retrieval_mode", "HYBRID_SPARSE_DENSE_RRF"),
        "total_documents": index["total_documents"],
        "indexed_chunks": int(index.get("indexed_chunks") or index["total_documents"]),
        "embedding_dims": int(index.get("embedding_dims") or TARGET_EMBEDDING_DIMS),
        "semantic_artifact": RAG_SEMANTIC_BUNDLE_PATH.name,
        "vocab_size": index["vocab_size"],
        "built_ms": index["built_ms"],
        "built_at": index["built_at"],
        "breakdown": {
            **index["breakdown"],
            "USER_DOCUMENTS": user_docs_count,
        },
    }


def get_status(
    user_id: Optional[int] = None,
    conn: Optional[sqlite3.Connection] = None,
) -> dict[str, Any]:
    """Alias chuẩn hóa trả trạng thái Hybrid Dense-Sparse RAG."""
    return get_rag_status(user_id=user_id, conn=conn)
