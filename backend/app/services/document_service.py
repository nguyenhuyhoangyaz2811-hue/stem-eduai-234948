"""
Service Trợ lý Học qua Tài liệu PDF / DOCX / TXT / MD (Document Studio V7.0).
Chống IDOR tuyệt đối (403 + BLOCK_403), trích xuất an toàn trong bộ nhớ và kết nối thẳng SM-2 review_cards.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import HTTPException

from app.ai_engine.document_analyzer import analyze_study_text, validate_and_extract_upload
from app.core.sanitizer import sanitize_text
from app.repositories.base_repo import BaseRepository
from app.schemas.ml_docs import AnalyzeTextDocumentRequest
from app.services.gamification_service import GamificationService


def _safe_json(raw: str | None, default: Any) -> Any:
    if not raw:
        return default
    try:
        return json.loads(raw)
    except Exception:
        return default


def _format_doc_row(row: dict, include_detail: bool = False) -> dict[str, Any]:
    summary_obj = _safe_json(row.get("summary_json"), {})
    flashcards = _safe_json(row.get("flashcards_json"), [])
    quiz = _safe_json(row.get("quiz_json"), [])
    base = {
        "doc_id": row["doc_id"],
        "user_id": row["user_id"],
        "filename": row["filename"],
        "file_type": row["file_type"],
        "word_count": int(row.get("word_count") or 0),
        "subject_tag": row.get("subject_tag") or "",
        "ai_source": row.get("ai_source") or "TFIDF_LOCAL",
        "sm2_imported": bool(row.get("sm2_imported")),
        "flashcards_count": len(flashcards),
        "quiz_count": len(quiz),
        "created_at": row.get("created_at"),
    }
    if include_detail:
        base.update(
            {
                "raw_excerpt": row.get("raw_excerpt") or "",
                "summary_bullets": summary_obj.get("summary_bullets", []),
                "key_concepts": summary_obj.get("key_concepts", []),
                "flashcards": flashcards,
                "quiz_questions": quiz,
            }
        )
    return base


def _require_owner(doc_id: int, current_user: dict, ip_address: str) -> dict:
    row = BaseRepository.fetch_one("SELECT * FROM study_documents WHERE doc_id = ?", (doc_id,))
    if not row:
        raise HTTPException(status_code=404, detail="Không tìm thấy tài liệu học tập.")
    if row["user_id"] != current_user["user_id"]:
        BaseRepository.log_audit(
            user_id=current_user["user_id"],
            action_type="BLOCK_403",
            entity_name="study_documents",
            entity_id=doc_id,
            details=f"Chặn IDOR: {current_user['username']} cố truy cập tài liệu #{doc_id} của user #{row['user_id']}",
            ip_address=ip_address,
        )
        raise HTTPException(status_code=403, detail="Không được phép truy cập tài liệu của người dùng khác.")
    return row


class DocumentService:
    @staticmethod
    def list_my_documents(current_user: dict) -> list[dict[str, Any]]:
        rows = BaseRepository.fetch_all(
            "SELECT * FROM study_documents WHERE user_id = ? ORDER BY doc_id DESC",
            (current_user["user_id"],),
        )
        return [_format_doc_row(r, include_detail=False) for r in rows]

    @staticmethod
    def _save_analyzed_doc(
        current_user: dict,
        filename: str,
        file_type: str,
        clean_text: str,
        subject_tag: str,
    ) -> dict[str, Any]:
        uid = current_user["user_id"]
        clean_tag = (sanitize_text(subject_tag) or "")[:60]
        analysis = analyze_study_text(filename, clean_text, clean_tag)
        word_count = len([w for w in clean_text.split() if w])

        summary_payload = {
            "summary_bullets": analysis.get("summary_bullets", []),
            "key_concepts": analysis.get("key_concepts", []),
        }
        res = BaseRepository.execute(
            """
            INSERT INTO study_documents (
                user_id, filename, file_type, word_count, subject_tag,
                raw_excerpt, summary_json, flashcards_json, quiz_json, ai_source, sm2_imported
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
            """,
            (
                uid,
                filename,
                file_type,
                word_count,
                clean_tag,
                clean_text[:1800],
                json.dumps(summary_payload, ensure_ascii=False),
                json.dumps(analysis.get("flashcards", []), ensure_ascii=False),
                json.dumps(analysis.get("quiz_questions", []), ensure_ascii=False),
                analysis.get("ai_source", "TFIDF_LOCAL"),
            ),
        )
        doc_id = res["lastrowid"]
        row = BaseRepository.fetch_one("SELECT * FROM study_documents WHERE doc_id = ?", (doc_id,))
        return _format_doc_row(row, include_detail=True)

    @staticmethod
    def upload_and_analyze(
        current_user: dict,
        filename: str,
        raw_bytes: bytes,
        subject_tag: str = "",
    ) -> dict[str, Any]:
        safe_name, file_type, clean_text = validate_and_extract_upload(filename, raw_bytes)
        return DocumentService._save_analyzed_doc(
            current_user=current_user,
            filename=safe_name,
            file_type=file_type,
            clean_text=clean_text,
            subject_tag=subject_tag,
        )

    @staticmethod
    def analyze_pasted_text(current_user: dict, payload: AnalyzeTextDocumentRequest) -> dict[str, Any]:
        safe_title = (sanitize_text(payload.title) or "Ghi chú học tập")[:120]
        clean_text = (sanitize_text(payload.content) or "").strip()
        if len(clean_text) < 20:
            raise HTTPException(status_code=400, detail="Nội dung văn bản sau khi làm sạch cần tối thiểu 20 ký tự.")
        return DocumentService._save_analyzed_doc(
            current_user=current_user,
            filename=safe_title,
            file_type="TEXT",
            clean_text=clean_text[:40000],
            subject_tag=payload.subject_tag or "",
        )

    @staticmethod
    def get_document_detail(doc_id: int, current_user: dict, ip_address: str = "127.0.0.1") -> dict[str, Any]:
        row = _require_owner(doc_id, current_user, ip_address)
        return _format_doc_row(row, include_detail=True)

    @staticmethod
    def delete_document(doc_id: int, current_user: dict, ip_address: str = "127.0.0.1") -> dict[str, Any]:
        _require_owner(doc_id, current_user, ip_address)
        BaseRepository.execute("DELETE FROM study_documents WHERE doc_id = ?", (doc_id,))
        return {"deleted": True, "doc_id": doc_id}

    @staticmethod
    def import_flashcards_to_sm2(doc_id: int, current_user: dict, ip_address: str = "127.0.0.1") -> dict[str, Any]:
        row = _require_owner(doc_id, current_user, ip_address)
        uid = current_user["user_id"]
        if bool(row.get("sm2_imported")):
            return {
                "doc_id": doc_id,
                "imported_count": 0,
                "already_imported": True,
                "xp_earned": 0,
                "message": "Bộ thẻ của tài liệu này đã được nạp vào Hàng đợi SM-2 trước đó.",
            }

        flashcards = _safe_json(row.get("flashcards_json"), [])
        imported = 0
        for fc in flashcards:
            front = (sanitize_text(str(fc.get("front", ""))) or "").strip()
            back = (sanitize_text(str(fc.get("back", ""))) or "").strip()
            if not front or not back:
                continue
            BaseRepository.execute(
                """
                INSERT INTO review_cards (user_id, subject_id, source_type, source_question_id, front_md, back_md)
                VALUES (?, NULL, 'FLASHCARD', NULL, ?, ?)
                """,
                (uid, f"[Tài liệu: {row['filename']}] {front}", back),
            )
            imported += 1

        BaseRepository.execute("UPDATE study_documents SET sm2_imported = 1 WHERE doc_id = ?", (doc_id,))
        xp_earned = GamificationService.award_xp(
            user_id=uid,
            event_type="DOC_SM2_IMPORT",
            xp_amount=15,
            description=f"Nạp {imported} thẻ SM-2 từ tài liệu '{row['filename']}'",
            reference_key=f"doc_sm2_{doc_id}",
        )
        return {
            "doc_id": doc_id,
            "imported_count": imported,
            "already_imported": False,
            "xp_earned": xp_earned,
            "message": f"Đã nạp {imported} thẻ ôn tập vào Hàng đợi SM-2.",
        }
