from fastapi import APIRouter, Depends, File, Form, Request, UploadFile

from app.core.security import get_current_user
from app.schemas.ml_docs import AnalyzeTextDocumentRequest
from app.services.document_service import DocumentService

router = APIRouter(prefix="/api/documents", tags=["15. Trợ lý Học qua Tài liệu PDF / DOCX / TXT V7.0"])


@router.get("")
def list_my_documents(current_user: dict = Depends(get_current_user)):
    """Danh sách kho tài liệu cá nhân của người dùng hiện tại."""
    return DocumentService.list_my_documents(current_user)


@router.post("/upload", status_code=201)
async def upload_study_document(
    file: UploadFile = File(...),
    subject_tag: str = Form(default=""),
    current_user: dict = Depends(get_current_user),
):
    """Tải lên tệp .pdf/.docx/.txt/.md (<= 5MB, kiểm tra Magic Bytes) để tóm tắt, tạo Flashcard & Quiz."""
    raw_bytes = await file.read()
    return DocumentService.upload_and_analyze(
        current_user=current_user,
        filename=file.filename or "tai_lieu.txt",
        raw_bytes=raw_bytes,
        subject_tag=subject_tag,
    )


@router.post("/analyze-text", status_code=201)
def analyze_text_document(
    payload: AnalyzeTextDocumentRequest,
    current_user: dict = Depends(get_current_user),
):
    """Phân tích trực tiếp đoạn văn bản/đề cương dán vào không cần tải tệp."""
    return DocumentService.analyze_pasted_text(current_user, payload)


@router.get("/{doc_id}")
def get_document_detail(
    doc_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return DocumentService.get_document_detail(doc_id, current_user, ip)


@router.delete("/{doc_id}")
def delete_document(
    doc_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    ip = request.client.host if request.client else "127.0.0.1"
    return DocumentService.delete_document(doc_id, current_user, ip)


@router.post("/{doc_id}/import-sm2")
def import_document_flashcards_sm2(
    doc_id: int,
    request: Request,
    current_user: dict = Depends(get_current_user),
):
    """Đẩy bộ Flashcard từ tài liệu vào hàng đợi ôn tập ngắt quãng SM-2 (+15 XP)."""
    ip = request.client.host if request.client else "127.0.0.1"
    return DocumentService.import_flashcards_to_sm2(doc_id, current_user, ip)
