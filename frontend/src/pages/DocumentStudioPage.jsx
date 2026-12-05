import React, { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Brain,
  CheckCircle2,
  ClipboardCheck,
  Loader2,
  Sparkles,
  Trash2,
  Upload,
  XCircle,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import MathMarkdown from '../components/UI/MathMarkdown';
import EmptyStateCard from '../components/UI/EmptyStateCard';
import PageSkeleton from '../components/UI/PageSkeleton';
import StemMascot from '../components/UI/StemMascot';
import { useToast } from '../components/UI/Toast';
import { formatDateTimeVN, triggerCelebration } from '../constants/stemConstants';
import {
  analyzePastedDocument,
  deleteStudyDocument,
  getStudyDocumentDetail,
  importDocumentToSM2,
  listStudyDocuments,
  uploadStudyDocument,
} from '../services/api';

const MAX_MB = 5;

export default function DocumentStudioPage() {
  const toast = useToast();
  const [docs, setDocs] = useState([]);
  const [selectedDoc, setSelectedDoc] = useState(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);

  // Chế độ nhập liệu: Tải tệp hoặc Dán văn bản
  const [inputMode, setInputMode] = useState('upload');
  const [selectedFile, setSelectedFile] = useState(null);
  const [subjectTag, setSubjectTag] = useState('');
  const [pasteTitle, setPasteTitle] = useState('');
  const [pasteContent, setPasteContent] = useState('');
  const [analyzing, setAnalyzing] = useState(false);
  const [uploadError, setUploadError] = useState('');

  // Không gian làm việc 3 tab
  const [activeTab, setActiveTab] = useState('summary');
  const [flippedCardIdx, setFlippedCardIdx] = useState(null);
  const [importingSm2, setImportingSm2] = useState(false);
  const [quizAnswers, setQuizAnswers] = useState({});
  const [quizSubmitted, setQuizSubmitted] = useState(false);

  const loadList = useCallback(async (autoSelectFirst = true) => {
    setLoadingList(true);
    try {
      const data = await listStudyDocuments();
      const list = Array.isArray(data) ? data : [];
      setDocs(list);
      if (autoSelectFirst && list.length > 0) {
        const detail = await getStudyDocumentDetail(list[0].doc_id);
        setSelectedDoc(detail);
      } else if (list.length === 0) {
        setSelectedDoc(null);
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không tải được kho tài liệu cá nhân.');
    } finally {
      setLoadingList(false);
    }
  }, [toast]);

  useEffect(() => {
    loadList(true);
  }, [loadList]);

  const handleOpenDoc = async (docId) => {
    setLoadingDetail(true);
    setQuizAnswers({});
    setQuizSubmitted(false);
    setFlippedCardIdx(null);
    try {
      const detail = await getStudyDocumentDetail(docId);
      setSelectedDoc(detail);
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không mở được chi tiết tài liệu.');
    } finally {
      setLoadingDetail(false);
    }
  };

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    setUploadError('');
    if (!selectedFile) {
      setUploadError('Vui lòng chọn tệp .pdf, .docx, .txt hoặc .md trước khi phân tích.');
      return;
    }
    if (selectedFile.size > MAX_MB * 1024 * 1024) {
      setUploadError(`Tệp vượt quá giới hạn tối đa ${MAX_MB} MB.`);
      return;
    }
    setAnalyzing(true);
    try {
      const created = await uploadStudyDocument(selectedFile, subjectTag);
      setSelectedFile(null);
      setSubjectTag('');
      setSelectedDoc(created);
      setActiveTab('summary');
      setQuizAnswers({});
      setQuizSubmitted(false);
      await loadList(false);
      toast.success(`Đã phân tích xong "${created.filename}" (${created.word_count} từ).`);
    } catch (err) {
      setUploadError(err.response?.data?.detail || 'Không thể trích xuất nội dung tệp này.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handlePasteSubmit = async (e) => {
    e.preventDefault();
    setUploadError('');
    if (pasteTitle.trim().length < 2 || pasteContent.trim().length < 20) {
      setUploadError('Vui lòng nhập tiêu đề (≥ 2 ký tự) và nội dung đề cương (≥ 20 ký tự).');
      return;
    }
    setAnalyzing(true);
    try {
      const created = await analyzePastedDocument({
        title: pasteTitle.trim(),
        content: pasteContent.trim(),
        subject_tag: subjectTag.trim(),
      });
      setPasteTitle('');
      setPasteContent('');
      setSubjectTag('');
      setSelectedDoc(created);
      setActiveTab('summary');
      setQuizAnswers({});
      setQuizSubmitted(false);
      await loadList(false);
      toast.success(`Đã phân tích đề cương "${created.filename}".`);
    } catch (err) {
      setUploadError(err.response?.data?.detail || 'Không phân tích được văn bản.');
    } finally {
      setAnalyzing(false);
    }
  };

  const handleDelete = async (docId) => {
    try {
      await deleteStudyDocument(docId);
      toast.info('Đã xóa tài liệu khỏi kho cá nhân.');
      const next = docs.filter((d) => d.doc_id !== docId);
      setDocs(next);
      if (selectedDoc?.doc_id === docId) {
        if (next.length > 0) {
          handleOpenDoc(next[0].doc_id);
        } else {
          setSelectedDoc(null);
        }
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không xóa được tài liệu.');
    }
  };

  const handleImportSm2 = async () => {
    if (!selectedDoc || importingSm2) return;
    setImportingSm2(true);
    try {
      const res = await importDocumentToSM2(selectedDoc.doc_id);
      setSelectedDoc((prev) => (prev ? { ...prev, sm2_imported: true } : prev));
      setDocs((prev) =>
        prev.map((d) => (d.doc_id === selectedDoc.doc_id ? { ...d, sm2_imported: true } : d))
      );
      if (res.already_imported) {
        toast.info(res.message);
      } else {
        triggerCelebration();
        toast.success(`${res.message} (+${res.xp_earned} XP)`);
      }
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Không nạp được thẻ sang SM-2.');
    } finally {
      setImportingSm2(false);
    }
  };

  const quizList = selectedDoc?.quiz_questions || [];
  const quizCorrectCount = quizSubmitted
    ? quizList.filter((q, i) => quizAnswers[i] === q.correct_answer).length
    : 0;

  return (
    <AppShell title="Tài liệu AI — Tóm tắt PDF / Word, Thẻ SM-2 & Quiz Tự động">
      <div className="space-y-6">
        {/* Khu vực Tải lên / Dán đề cương */}
        <section className="card-tactile p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="flex items-center gap-3">
              <StemMascot size="sm" mood={analyzing ? 'thinking' : 'wave'} className="hidden sm:inline-flex shrink-0" />
              <div className="space-y-0.5">
                <h2 className="font-heading text-[18px] font-extrabold text-ink">
                  Tải đề cương PDF / Word / TXT hoặc dán ghi chú học tập
                </h2>
                <p className="text-[12.5px] text-ink-secondary">
                  Trích xuất an toàn trong bộ nhớ (≤ {MAX_MB} MB, kiểm tra Magic Bytes) → tự sinh tóm tắt, thẻ ôn SM-2 và 5 câu trắc nghiệm.
                </p>
              </div>
            </div>
            <div className="inline-flex p-0.5 rounded-[10px] bg-subtle border border-borderline">
              <button
                type="button"
                onClick={() => {
                  setInputMode('upload');
                  setUploadError('');
                }}
                className={`px-3 py-1.5 rounded-lg text-[12px] font-semibold transition duration-150 ${
                  inputMode === 'upload' ? 'bg-surface text-primary shadow-sm' : 'text-ink-secondary hover:text-ink'
                }`}
              >
                Tải tệp (.pdf, .docx, .txt)
              </button>
              <button
                type="button"
                onClick={() => {
                  setInputMode('paste');
                  setUploadError('');
                }}
                className={`px-3 py-1.5 rounded-lg text-[12px] font-semibold transition duration-150 ${
                  inputMode === 'paste' ? 'bg-surface text-primary shadow-sm' : 'text-ink-secondary hover:text-ink'
                }`}
              >
                Dán văn bản trực tiếp
              </button>
            </div>
          </div>

          {uploadError && (
            <div className="p-3 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center gap-2 text-[12.5px] font-medium text-danger">
              <AlertCircle size={16} strokeWidth={1.75} className="shrink-0" />
              <span>{uploadError}</span>
            </div>
          )}

          {inputMode === 'upload' ? (
            <form onSubmit={handleUploadSubmit} className="grid grid-cols-1 lg:grid-cols-12 gap-3 items-end">
              <div className="lg:col-span-6">
                <label className="block text-[12px] font-semibold text-ink-secondary mb-1.5">
                  Chọn tệp tài liệu (.pdf, .docx, .txt, .md — tối đa 5 MB)
                </label>
                <label className="flex items-center justify-between gap-3 px-3.5 py-2.5 rounded-[10px] border border-dashed border-borderline bg-subtle/60 hover:border-primary cursor-pointer transition duration-150">
                  <span className="inline-flex items-center gap-2 text-[13px] text-ink truncate">
                    <Upload size={16} strokeWidth={1.75} className="text-primary shrink-0" />
                    <span className="truncate">
                      {selectedFile ? `${selectedFile.name} (${(selectedFile.size / 1024).toFixed(1)} KB)` : 'Bấm chọn tệp từ máy tính...'}
                    </span>
                  </span>
                  <input
                    type="file"
                    accept=".pdf,.docx,.txt,.md"
                    onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
                    className="hidden"
                  />
                </label>
              </div>

              <div className="lg:col-span-3">
                <label htmlFor="doc-subject-tag" className="block text-[12px] font-semibold text-ink-secondary mb-1.5">
                  Môn học / Chủ đề (tùy chọn)
                </label>
                <input
                  id="doc-subject-tag"
                  type="text"
                  value={subjectTag}
                  onChange={(e) => setSubjectTag(e.target.value)}
                  placeholder="VD: Vật lý 10, KHTN 8..."
                  className="w-full px-3 py-2.5 rounded-[10px] border border-borderline bg-surface text-[13px] text-ink"
                />
              </div>

              <div className="lg:col-span-3">
                <button
                  type="submit"
                  disabled={analyzing}
                  className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold disabled:opacity-60 transition duration-150"
                >
                  {analyzing ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}
                  <span>{analyzing ? 'Đang phân tích...' : 'Phân tích tài liệu'}</span>
                </button>
              </div>
            </form>
          ) : (
            <form onSubmit={handlePasteSubmit} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <input
                  type="text"
                  value={pasteTitle}
                  onChange={(e) => setPasteTitle(e.target.value)}
                  placeholder="Tiêu đề đề cương / bài ghi chú..."
                  className="px-3 py-2 rounded-[10px] border border-borderline bg-surface text-[13px] text-ink"
                />
                <input
                  type="text"
                  value={subjectTag}
                  onChange={(e) => setSubjectTag(e.target.value)}
                  placeholder="Môn học / Chủ đề (tùy chọn)"
                  className="px-3 py-2 rounded-[10px] border border-borderline bg-surface text-[13px] text-ink"
                />
              </div>
              <textarea
                rows={4}
                value={pasteContent}
                onChange={(e) => setPasteContent(e.target.value)}
                placeholder="Dán nội dung đề cương ôn tập, bài giảng hoặc tóm tắt kiến thức vào đây (tối thiểu 20 ký tự)..."
                className="w-full px-3.5 py-2.5 rounded-[10px] border border-borderline bg-surface text-[13px] text-ink resize-y"
              />
              <div className="flex justify-end">
                <button
                  type="submit"
                  disabled={analyzing}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold disabled:opacity-60"
                >
                  {analyzing ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} />}
                  <span>{analyzing ? 'Đang phân tích...' : 'Phân tích văn bản'}</span>
                </button>
              </div>
            </form>
          )}
        </section>

        {/* Không gian làm việc 2 cột: Danh sách tài liệu (4/12) & Chi tiết 3 Tab (8/12) */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
          {/* CỘT TRÁI: Kho tài liệu cá nhân */}
          <aside className="lg:col-span-4 card-paper overflow-hidden">
            <div className="px-4 py-3 bg-subtle border-b border-borderline flex items-center justify-between">
              <span className="font-heading text-[14px] font-bold text-ink">
                Kho tài liệu của bạn ({docs.length})
              </span>
            </div>

            {loadingList ? (
              <div className="p-4">
                <PageSkeleton variant="table" />
              </div>
            ) : docs.length === 0 ? (
              <div className="p-4">
                <EmptyStateCard
                  compact
                  mood="thinking"
                  title="Chưa tải tài liệu nào"
                  description="Tải lên tệp PDF/DOCX/TXT hoặc dán đoạn đề cương ở khung trên để AI tóm tắt, tạo Flashcard SM-2 & 5 câu hỏi."
                />
              </div>
            ) : (
              <div className="divide-y divide-bordersubtle">
                {docs.map((d) => {
                  const active = selectedDoc?.doc_id === d.doc_id;
                  return (
                    <div
                      key={d.doc_id}
                      className={`p-3.5 flex items-start justify-between gap-2 transition duration-150 ${
                        active ? 'bg-primary-soft/50' : 'hover:bg-subtle/50'
                      }`}
                    >
                      <button
                        type="button"
                        onClick={() => handleOpenDoc(d.doc_id)}
                        className="text-left min-w-0 flex-1 space-y-1"
                      >
                        <div className="flex flex-wrap items-center gap-1.5 text-[10.5px]">
                          <span className="px-1.5 py-0.5 rounded bg-surface border border-borderline font-mono font-bold text-primary">
                            {d.file_type}
                          </span>
                          <span className="px-1.5 py-0.5 rounded bg-subtle text-ink-muted font-mono">
                            {d.ai_source}
                          </span>
                          {d.sm2_imported && (
                            <span className="text-success font-semibold">• Đã nạp SM-2</span>
                          )}
                        </div>
                        <p className="font-heading text-[13.5px] font-bold text-ink truncate">{d.filename}</p>
                        <p className="text-[11.5px] text-ink-muted tabular-nums">
                          {d.word_count} từ • {formatDateTimeVN(d.created_at)}
                        </p>
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(d.doc_id)}
                        aria-label={`Xóa tài liệu ${d.filename}`}
                        className="p-1.5 rounded-lg text-ink-muted hover:text-danger hover:bg-danger-soft transition duration-150 shrink-0"
                      >
                        <Trash2 size={14.5} strokeWidth={1.75} />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}
          </aside>

          {/* CỘT PHẢI: 3 Tab Tóm tắt | Flashcard → SM-2 | Quiz 5 câu */}
          <section className="lg:col-span-8 card-paper overflow-hidden">
            {loadingDetail ? (
              <div className="p-5">
                <PageSkeleton variant="lesson" />
              </div>
            ) : !selectedDoc ? (
              <div className="p-6">
                <EmptyStateCard
                  mood="thinking"
                  title="Chọn hoặc tải 1 tài liệu để phân tích"
                  description="Chọn đề cương ở cột bên trái hoặc tải tệp mới ở khung phía trên để AI tạo tóm tắt, thẻ ôn SM-2 và bài tập 5 câu."
                />
              </div>
            ) : (
              <>
                <div className="px-5 py-3.5 bg-subtle border-b border-borderline flex flex-wrap items-center justify-between gap-3">
                  <div className="min-w-0">
                    <h3 className="font-heading text-[15.5px] font-bold text-ink truncate">
                      {selectedDoc.filename}
                    </h3>
                    <p className="text-[11.5px] text-ink-muted tabular-nums">
                      {selectedDoc.file_type} • {selectedDoc.word_count} từ • Nguồn xử lý: {selectedDoc.ai_source}
                      {selectedDoc.subject_tag ? ` • ${selectedDoc.subject_tag}` : ''}
                    </p>
                  </div>

                  <div className="inline-flex p-0.5 rounded-[10px] bg-surface border border-borderline">
                    {[
                      { id: 'summary', label: 'Tóm tắt & Khái niệm' },
                      { id: 'flashcards', label: `Flashcard (${selectedDoc.flashcards?.length || 0})` },
                      { id: 'quiz', label: `Quiz (${quizList.length} câu)` },
                    ].map((tb) => (
                      <button
                        key={tb.id}
                        type="button"
                        onClick={() => setActiveTab(tb.id)}
                        className={`px-3 py-1 rounded-lg text-[12px] font-semibold transition duration-150 ${
                          activeTab === tb.id
                            ? 'bg-primary-solid text-white'
                            : 'text-ink-secondary hover:text-ink'
                        }`}
                      >
                        {tb.label}
                      </button>
                    ))}
                  </div>
                </div>

                {/* TAB 1: Tóm tắt & Khái niệm */}
                {activeTab === 'summary' && (
                  <div className="p-5 space-y-5">
                    <div className="space-y-2">
                      <h4 className="font-heading text-[14.5px] font-bold text-ink">
                        Các ý trọng tâm trích xuất từ tài liệu
                      </h4>
                      <ul className="space-y-2">
                        {(selectedDoc.summary_bullets || []).map((b, i) => (
                          <li
                            key={i}
                            className="p-3 rounded-[10px] bg-subtle/50 border border-bordersubtle text-[13.5px] text-ink leading-relaxed flex items-start gap-2.5"
                          >
                            <span className="w-5 h-5 rounded-full bg-primary-soft text-primary font-mono text-[11px] font-bold flex items-center justify-center shrink-0 mt-0.5">
                              {i + 1}
                            </span>
                            <div className="min-w-0 flex-1">
                              <MathMarkdown content={b} />
                            </div>
                          </li>
                        ))}
                      </ul>
                    </div>

                    {selectedDoc.key_concepts?.length > 0 && (
                      <div className="space-y-2">
                        <h4 className="font-heading text-[14.5px] font-bold text-ink">Thuật ngữ &amp; Khái niệm chính</h4>
                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                          {selectedDoc.key_concepts.map((c, idx) => (
                            <div key={idx} className="p-3.5 rounded-[10px] bg-surface border border-borderline space-y-1">
                              <p className="font-heading text-[13.5px] font-bold text-primary">{c.term}</p>
                              <p className="text-[12.5px] text-ink-secondary leading-snug">{c.definition}</p>
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {selectedDoc.raw_excerpt && (
                      <details className="rounded-[10px] border border-borderline bg-subtle/40 p-3.5">
                        <summary className="text-[12.5px] font-semibold text-ink cursor-pointer">
                          Xem trích đoạn văn bản gốc đã làm sạch
                        </summary>
                        <p className="mt-2.5 text-[12.5px] text-ink-secondary whitespace-pre-wrap leading-relaxed">
                          {selectedDoc.raw_excerpt}
                        </p>
                      </details>
                    )}
                  </div>
                )}

                {/* TAB 2: Thẻ Flashcard đẩy thẳng SM-2 */}
                {activeTab === 'flashcards' && (
                  <div className="p-5 space-y-4">
                    <div className="p-4 rounded-[10px] bg-primary-soft/50 border border-primary/25 flex flex-wrap items-center justify-between gap-3">
                      <div className="space-y-0.5">
                        <p className="font-heading text-[14px] font-bold text-ink">
                          Đồng bộ trực tiếp với Hàng đợi Ôn tập Ngắt quãng SM-2
                        </p>
                        <p className="text-[12.5px] text-ink-secondary">
                          Bấm nút bên cạnh để lưu toàn bộ thẻ vào lịch nhắc nhớ SM-2 của bạn (+15 XP).
                        </p>
                      </div>

                      {selectedDoc.sm2_imported ? (
                        <Link
                          to="/student/review"
                          className="btn-tactile-success px-4 py-2 text-[12.5px]"
                        >
                          <CheckCircle2 size={15} />
                          <span>Đã nạp SM-2 • Mở ôn tập</span>
                          <ArrowRight size={14} />
                        </Link>
                      ) : (
                        <button
                          type="button"
                          disabled={importingSm2}
                          onClick={handleImportSm2}
                          className="btn-tactile-primary px-4 py-2 text-[12.5px]"
                        >
                          {importingSm2 ? <Loader2 size={14.5} className="animate-spin" /> : <Brain size={14.5} />}
                          <span>Nạp vào Hàng đợi SM-2 (+15 XP)</span>
                        </button>
                      )}
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5">
                      {(selectedDoc.flashcards || []).map((fc, idx) => {
                        const flipped = flippedCardIdx === idx;
                        return (
                          <button
                            key={idx}
                            type="button"
                            onClick={() => setFlippedCardIdx(flipped ? null : idx)}
                            className={`choice-tactile text-left p-4 min-h-[120px] flex flex-col justify-between gap-2 ${
                              flipped ? 'choice-tactile-correct' : ''
                            }`}
                          >
                            <span className="text-[10.5px] font-bold uppercase tracking-wide text-ink-muted">
                              {flipped ? `Mặt sau (Đáp án) • Thẻ ${idx + 1}` : `Mặt trước (Bấm để lật) • Thẻ ${idx + 1}`}
                            </span>
                            <div className="text-[13px] text-ink leading-relaxed">
                              <MathMarkdown content={flipped ? fc.back : fc.front} />
                            </div>
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}

                {/* TAB 3: Luyện tập 5 câu trắc nghiệm từ tài liệu */}
                {activeTab === 'quiz' && (
                  <div className="p-5 space-y-4">
                    {quizSubmitted && (
                      <div className="card-tactile p-4 bg-primary-soft/50 flex flex-wrap items-center justify-between gap-3">
                        <div className="flex items-center gap-3">
                          <StemMascot
                            size="sm"
                            mood={quizCorrectCount >= Math.ceil(quizList.length * 0.6) ? 'cheer' : 'encourage'}
                          />
                          <span className="font-heading text-[15.5px] font-extrabold text-primary tabular-nums">
                            Kết quả ôn nhanh từ tài liệu: {quizCorrectCount}/{quizList.length} câu đúng
                          </span>
                        </div>
                        <button
                          type="button"
                          onClick={() => {
                            setQuizAnswers({});
                            setQuizSubmitted(false);
                          }}
                          className="btn-tactile-secondary px-3.5 py-1.5 text-[12px]"
                        >
                          Làm lại
                        </button>
                      </div>
                    )}

                    <div className="space-y-4">
                      {quizList.map((q, idx) => {
                        const chosen = quizAnswers[idx];
                        const isRight = quizSubmitted && chosen === q.correct_answer;
                        return (
                          <div key={idx} className="p-4 rounded-[14px] bg-subtle/40 border-2 border-bordersubtle space-y-2.5">
                            <p className="font-semibold text-[13.5px] text-ink leading-snug">{q.question}</p>
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                              {(q.options || []).map((opt) => {
                                const selected = chosen === opt;
                                const highlightCorrect = quizSubmitted && opt === q.correct_answer;
                                const highlightWrong = quizSubmitted && selected && opt !== q.correct_answer;
                                return (
                                  <button
                                    key={opt}
                                    type="button"
                                    disabled={quizSubmitted}
                                    onClick={() => setQuizAnswers((prev) => ({ ...prev, [idx]: opt }))}
                                    className={`choice-tactile text-left px-3.5 py-2.5 text-[12.5px] font-medium ${
                                      highlightCorrect
                                        ? 'choice-tactile-correct text-success font-semibold'
                                        : highlightWrong
                                          ? 'choice-tactile-wrong text-danger'
                                          : selected
                                            ? 'choice-tactile-selected text-primary font-semibold'
                                            : 'text-ink'
                                    }`}
                                  >
                                    {opt}
                                  </button>
                                );
                              })}
                            </div>
                            {quizSubmitted && (
                              <p className="text-[12px] text-ink-secondary pt-1 flex items-start gap-1.5">
                                {isRight ? (
                                  <CheckCircle2 size={14} className="text-success shrink-0 mt-0.5" />
                                ) : (
                                  <XCircle size={14} className="text-danger shrink-0 mt-0.5" />
                                )}
                                <span>{q.explanation}</span>
                              </p>
                            )}
                          </div>
                        );
                      })}
                    </div>

                    {!quizSubmitted && quizList.length > 0 && (
                      <button
                        type="button"
                        onClick={() => {
                          setQuizSubmitted(true);
                          const right = quizList.filter((q, i) => quizAnswers[i] === q.correct_answer).length;
                          if (right >= Math.ceil(quizList.length * 0.6)) {
                            triggerCelebration();
                          }
                        }}
                        className="btn-tactile-primary px-5 py-2.5 text-[13.5px]"
                      >
                        <ClipboardCheck size={16} strokeWidth={2.1} />
                        <span>Chấm điểm 5 câu ôn tập</span>
                      </button>
                    )}
                  </div>
                )}
              </>
            )}
          </section>
        </div>
      </div>
    </AppShell>
  );
}
