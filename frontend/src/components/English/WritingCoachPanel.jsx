import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  AlertCircle,
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock,
  FileEdit,
  Loader2,
  PenTool,
  Sparkles,
  Wrench,
} from 'lucide-react';
import EmptyStateCard from '../UI/EmptyStateCard';
import PageSkeleton from '../UI/PageSkeleton';
import StemMascot from '../UI/StemMascot';
import { useToast } from '../UI/Toast';
import { formatDateTimeVN } from '../../constants/stemConstants';
import {
  evaluateEnglishWriting,
  getEnglishWritingHistory,
  getEnglishWritingPrompts,
} from '../../services/api';

const CRITERIA_META = [
  { key: 'task_response', label: 'Task Response (Bám đề & Bố cục)', barCls: 'bg-primary-solid' },
  { key: 'coherence_cohesion', label: 'Coherence & Cohesion (Mạch lạc & Từ nối)', barCls: 'bg-emerald-600 dark:bg-emerald-500' },
  { key: 'lexical_resource', label: 'Lexical Resource (Từ vựng Học thuật)', barCls: 'bg-amber-500' },
  { key: 'grammar_accuracy', label: 'Grammar & Accuracy (Ngữ pháp & Chính xác)', barCls: 'bg-orange-600 dark:bg-orange-500' },
];

function countWords(text) {
  const matches = (text || '').match(/[A-Za-z0-9]+(?:'[A-Za-z]+)?/g);
  return matches ? matches.length : 0;
}

export default function WritingCoachPanel() {
  const toast = useToast();
  const [prompts, setPrompts] = useState([]);
  const [history, setHistory] = useState([]);
  const [selectedPromptId, setSelectedPromptId] = useState('');
  const [customMode, setCustomMode] = useState(false);
  const [customExamType, setCustomExamType] = useState('THPT_PARAGRAPH');
  const [customTitle, setCustomTitle] = useState('');
  const [essayText, setEssayText] = useState('');
  const [result, setResult] = useState(null);
  const [loadingInit, setLoadingInit] = useState(true);
  const [evaluating, setEvaluating] = useState(false);
  const [error, setError] = useState('');

  const loadInitial = useCallback(async () => {
    setLoadingInit(true);
    try {
      const [pList, hList] = await Promise.all([
        getEnglishWritingPrompts(),
        getEnglishWritingHistory(8).catch(() => []),
      ]);
      const safePrompts = Array.isArray(pList) ? pList : [];
      setPrompts(safePrompts);
      if (safePrompts.length > 0 && !selectedPromptId) {
        setSelectedPromptId(safePrompts[0].prompt_id);
      }
      const safeHist = Array.isArray(hList) ? hList : [];
      setHistory(safeHist);
      if (safeHist.length > 0 && !result) {
        setResult(safeHist[0]);
      }
    } catch {
      setError('Không tải được ngân hàng đề luyện viết Tiếng Anh.');
    } finally {
      setLoadingInit(false);
    }
  }, [selectedPromptId, result]);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  const activePrompt = useMemo(
    () => prompts.find((p) => p.prompt_id === selectedPromptId) || prompts[0] || null,
    [prompts, selectedPromptId]
  );

  const wordCount = useMemo(() => countWords(essayText), [essayText]);
  const targetWords = customMode ? 150 : activePrompt?.target_words || 150;

  const handleInsertVocab = (phrase) => {
    setEssayText((prev) => {
      const sep = prev && !prev.endsWith(' ') && !prev.endsWith('\n') ? ' ' : '';
      return `${prev}${sep}${phrase}`;
    });
  };

  const handleEvaluate = async (e) => {
    e.preventDefault();
    if (evaluating) return;
    if (wordCount < 20) {
      setError(`Bài viết hiện có ${wordCount} từ — cần tối thiểu 20 từ để AI chấm đủ 4 tiêu chí.`);
      return;
    }
    const examType = customMode ? customExamType : activePrompt?.exam_type || 'IELTS_TASK2';
    const promptTitle = customMode
      ? customTitle.trim() || 'Custom English Writing Topic'
      : activePrompt?.title_vi || 'English Writing Practice';

    setEvaluating(true);
    setError('');
    try {
      const res = await evaluateEnglishWriting({
        exam_type: examType,
        prompt_id: customMode ? null : activePrompt?.prompt_id || null,
        prompt_title: promptTitle,
        essay_text: essayText,
      });
      setResult(res);
      if (res.xp_earned > 0) {
        toast.success(`Đã chấm xong! Đạt ${res.overall_score}/${res.scale_max} (+${res.xp_earned} XP).`);
      } else {
        toast.success(`Đã chấm xong! Điểm tổng: ${res.overall_score}/${res.scale_max}.`);
      }
      const freshHist = await getEnglishWritingHistory(8).catch(() => []);
      setHistory(Array.isArray(freshHist) ? freshHist : []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không thể chấm bài viết lúc này.');
    } finally {
      setEvaluating(false);
    }
  };

  const mascotMood = useMemo(() => {
    if (evaluating) return 'thinking';
    if (!result) return 'wave';
    const ratio = (Number(result.overall_score) || 0) / (Number(result.scale_max) || 10);
    if (ratio >= 0.78) return 'celebrate';
    if (ratio >= 0.62) return 'cheer';
    return 'focus';
  }, [evaluating, result]);

  if (loadingInit) {
    return <PageSkeleton variant="lesson" />;
  }

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      {/* CỘT TRÁI: CHỌN ĐỀ, DÀN Ý, TỪ VỰNG GỢI Ý & KHUNG SOẠN BÀI VIẾT */}
      <section className="lg:col-span-6 card-tactile p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-bordersubtle">
          <div className="flex items-center gap-2">
            <PenTool size={17} strokeWidth={2.1} className="text-primary" />
            <div>
              <h3 className="font-heading text-[15.5px] font-extrabold text-ink">
                Phòng Luyện Viết AI (Chấm 4 Tiêu chí IELTS / VSTEP / THPT)
              </h3>
              <p className="text-[12px] text-ink-secondary">
                Chọn 1 trong 6 đề chuẩn hoặc tự nhập đề • Viết từ 60 từ nhận thưởng <b className="text-accent">+20 XP</b>
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setCustomMode((v) => !v)}
            className="px-3 py-1 rounded-lg border-2 border-borderline bg-subtle hover:bg-surface text-[12px] font-heading font-bold text-ink cursor-pointer transition duration-150"
          >
            {customMode ? 'Chọn đề mẫu (6 đề)' : 'Tự nhập đề riêng'}
          </button>
        </div>

        {!customMode ? (
          <div className="space-y-3">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {prompts.map((pr) => {
                const active = pr.prompt_id === activePrompt?.prompt_id;
                return (
                  <button
                    key={pr.prompt_id}
                    type="button"
                    onClick={() => setSelectedPromptId(pr.prompt_id)}
                    className={`p-3 rounded-[12px] border-2 text-left cursor-pointer transition duration-150 space-y-1 ${
                      active
                        ? 'border-primary bg-primary-soft/60'
                        : 'border-borderline bg-subtle/50 hover:bg-surface'
                    }`}
                  >
                    <span className="inline-block px-2 py-0.5 rounded-md bg-surface border border-borderline text-[10.5px] font-heading font-extrabold text-primary">
                      {pr.badge}
                    </span>
                    <p className="font-heading text-[12.5px] font-bold text-ink leading-snug line-clamp-2">
                      {pr.title_vi}
                    </p>
                  </button>
                );
              })}
            </div>

            {activePrompt && (
              <div className="p-3.5 rounded-[12px] bg-subtle/70 border border-borderline space-y-2.5 text-[12.5px]">
                <p className="font-semibold text-ink leading-relaxed">{activePrompt.prompt_en}</p>
                <div className="space-y-1">
                  <p className="text-[11px] font-heading font-extrabold uppercase tracking-wide text-primary">
                    Dàn ý gợi ý
                  </p>
                  <ul className="space-y-1 text-[12px] text-ink-secondary list-disc pl-4">
                    {(activePrompt.outline_vi || []).map((step, i) => (
                      <li key={i}>{step}</li>
                    ))}
                  </ul>
                </div>
                <div className="space-y-1.5 pt-1">
                  <p className="text-[11px] font-heading font-extrabold uppercase tracking-wide text-ink-muted">
                    Từ vựng ghi điểm (bấm để chèn nhanh vào bài)
                  </p>
                  <div className="flex flex-wrap gap-1.5">
                    {(activePrompt.suggested_vocab || []).map((v) => (
                      <button
                        key={v}
                        type="button"
                        onClick={() => handleInsertVocab(v)}
                        className="px-2 py-0.5 rounded-full bg-surface border border-borderline hover:border-primary text-[11.5px] font-mono text-ink-secondary hover:text-primary cursor-pointer transition duration-150"
                      >
                        + {v}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-12 gap-3">
            <div className="sm:col-span-5 space-y-1">
              <label htmlFor="custom-exam-type" className="block text-[12px] font-semibold text-ink">
                Chế độ thang điểm
              </label>
              <select
                id="custom-exam-type"
                value={customExamType}
                onChange={(e) => setCustomExamType(e.target.value)}
                className="w-full px-3 py-2 rounded-[10px] border-2 border-borderline bg-surface text-[12.5px] text-ink"
              >
                <option value="IELTS_TASK2">IELTS Task 2 (Thang 9.0)</option>
                <option value="VSTEP_ESSAY">VSTEP Luận (Thang 10)</option>
                <option value="VSTEP_LETTER">VSTEP Thư (Thang 10)</option>
                <option value="THPT_PARAGRAPH">THPT Đoạn văn (Thang 10)</option>
                <option value="CUSTOM">Tự do (Thang 10)</option>
              </select>
            </div>
            <div className="sm:col-span-7 space-y-1">
              <label htmlFor="custom-prompt-title" className="block text-[12px] font-semibold text-ink">
                Đề bài của bạn
              </label>
              <input
                id="custom-prompt-title"
                type="text"
                value={customTitle}
                onChange={(e) => setCustomTitle(e.target.value)}
                placeholder="VD: Benefits of learning programming in high school"
                className="w-full px-3 py-2 rounded-[10px] border-2 border-borderline bg-surface text-[12.5px] text-ink"
              />
            </div>
          </div>
        )}

        <form onSubmit={handleEvaluate} className="space-y-3">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center justify-between gap-2 text-[12px] tabular-nums">
              <label htmlFor="english-essay-input" className="font-heading font-extrabold text-ink">
                Bài viết Tiếng Anh của bạn
              </label>
              <span
                className={`px-2 py-0.5 rounded-md border font-mono text-[11.5px] font-bold ${
                  wordCount < 20
                    ? 'bg-danger-soft text-danger border-red-400/60'
                    : wordCount < 60
                      ? 'bg-ai-soft text-ai border-amber-400/60'
                      : 'bg-success-soft text-success border-emerald-400/60'
                }`}
              >
                {wordCount} / ~{targetWords} từ
              </span>
            </div>
            <textarea
              id="english-essay-input"
              rows={9}
              value={essayText}
              onChange={(e) => setEssayText(e.target.value)}
              placeholder="Write your English paragraph or essay here (at least 20 words, 60+ words to earn +20 XP)..."
              className="w-full p-3.5 rounded-[12px] border-2 border-borderline bg-surface text-[13.5px] text-ink leading-relaxed focus:outline-none focus:border-primary"
            />
          </div>

          {error && (
            <div className="p-3 rounded-[10px] bg-danger-soft border border-red-400/60 flex items-center gap-2 text-[12.5px] text-danger font-medium">
              <AlertCircle size={15} className="shrink-0" />
              <span>{error}</span>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-[11.5px] text-ink-muted">
              Tự động phát hiện lỗi hay gặp: <code className="font-mono">although...but</code>,{' '}
              <code className="font-mono">because...so</code>, <code className="font-mono">I am go</code>...
            </p>
            <button
              type="submit"
              disabled={evaluating || wordCount < 20}
              className="btn-tactile-primary px-4 py-2 text-[13px]"
            >
              {evaluating ? <Loader2 size={15} className="animate-spin" /> : <Sparkles size={15} strokeWidth={2.1} />}
              <span>{evaluating ? 'AI đang chấm 4 tiêu chí...' : 'Chấm bài theo 4 tiêu chí'}</span>
            </button>
          </div>
        </form>
      </section>

      {/* CỘT PHẢI: KẾT QUẢ CHẤM 4 TIÊU CHÍ, SỬA LỖI CÂU, BÀI MẪU NÂNG CẤP & LỊCH SỬ */}
      <section className="lg:col-span-6 space-y-5">
        <div className="card-tactile p-5 space-y-4">
          <div className="flex items-start justify-between gap-3">
            <div className="flex items-start gap-3 min-w-0">
              <StemMascot size="sm" mood={mascotMood} className="hidden sm:inline-flex shrink-0" />
              <div className="space-y-1 min-w-0">
                <p className="text-[11px] font-heading font-extrabold uppercase tracking-wide text-primary">
                  Kết quả Chấm bài Viết AI (4 Tiêu chí)
                </p>
                {result ? (
                  <>
                    <p className="font-heading text-[24px] font-extrabold text-ink tabular-nums leading-tight">
                      {result.overall_score}
                      <span className="text-[14px] font-semibold text-ink-muted"> / {result.scale_max}</span>
                    </p>
                    <p className="text-[12.5px] font-semibold text-success">{result.band_label}</p>
                  </>
                ) : (
                  <p className="text-[13px] text-ink-secondary">
                    Gõ bài viết ở khung bên trái rồi bấm &ldquo;Chấm bài theo 4 tiêu chí&rdquo; để nhận phân tích chi tiết cùng Gấu trúc Pando.
                  </p>
                )}
              </div>
            </div>
            {result && (
              <div className="flex flex-col items-end gap-1 shrink-0 tabular-nums">
                <span className="px-2 py-0.5 rounded-md bg-subtle border border-borderline font-mono text-[11px] text-ink-secondary">
                  {result.word_count} từ · {result.ai_source}
                </span>
                {result.xp_earned > 0 && (
                  <span className="pill-playful px-2 py-0.5 bg-amberbrand-soft border-amber-400/70 text-ai font-mono text-[11px]">
                    +{result.xp_earned} XP
                  </span>
                )}
              </div>
            )}
          </div>

          {result && (
            <>
              {/* 4 thanh điểm tiêu chí */}
              <div className="space-y-2.5 pt-2 border-t border-bordersubtle tabular-nums">
                {CRITERIA_META.map((crit) => {
                  const val = Number(result.criteria_scores?.[crit.key] ?? 0);
                  const pct = Math.min(100, Math.max(8, Math.round((val / (result.scale_max || 10)) * 100)));
                  return (
                    <div key={crit.key} className="space-y-1">
                      <div className="flex items-center justify-between text-[12px]">
                        <span className="font-semibold text-ink">{crit.label}</span>
                        <span className="font-mono font-extrabold text-primary">
                          {val.toFixed(1)} / {result.scale_max}
                        </span>
                      </div>
                      <div className="h-2 w-full rounded-full bg-subtle border border-borderline/70 overflow-hidden">
                        <div className={`h-full rounded-full transition-all duration-200 ${crit.barCls}`} style={{ width: `${pct}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>

              {/* Sửa lỗi câu trực tiếp (Inline Corrections) */}
              <div className="pt-3 border-t border-bordersubtle space-y-2">
                <div className="flex items-center gap-1.5 text-[13px] font-heading font-extrabold text-ink">
                  <Wrench size={14.5} className="text-accent" />
                  <span>Sửa lỗi câu trực tiếp ({result.inline_corrections?.length || 0} điểm)</span>
                </div>
                {result.inline_corrections?.length > 0 ? (
                  <div className="space-y-2">
                    {result.inline_corrections.map((corr, idx) => (
                      <div key={idx} className="p-3 rounded-[10px] bg-subtle border border-borderline space-y-1 text-[12px]">
                        <div className="flex flex-wrap items-center gap-1.5 font-mono">
                          <span className="px-1.5 py-0.5 rounded bg-danger-soft text-danger line-through">
                            {corr.original}
                          </span>
                          <ArrowRight size={13} className="text-ink-muted shrink-0" />
                          <span className="px-1.5 py-0.5 rounded bg-success-soft text-success font-bold">
                            {corr.suggested}
                          </span>
                        </div>
                        <p className="text-ink-secondary leading-snug">{corr.reason_vi}</p>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="text-[12.5px] text-success font-medium flex items-center gap-1.5">
                    <CheckCircle2 size={14.5} />
                    <span>Không phát hiện lỗi ngữ pháp phổ biến trong bài viết này!</span>
                  </p>
                )}
              </div>

              {/* Điểm mạnh & Gợi ý nâng band */}
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-2 border-t border-bordersubtle text-[12px]">
                <div className="p-3 rounded-[10px] bg-success-soft/50 border border-emerald-400/50 space-y-1">
                  <p className="font-heading font-extrabold text-success">Điểm mạnh</p>
                  <ul className="space-y-1 text-ink-secondary list-disc pl-4">
                    {(result.strengths_vi || []).map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div className="p-3 rounded-[10px] bg-ai-soft/50 border border-amber-400/50 space-y-1">
                  <p className="font-heading font-extrabold text-ai">Gợi ý nâng điểm</p>
                  <ul className="space-y-1 text-ink-secondary list-disc pl-4">
                    {(result.improvements_vi || []).map((im, i) => (
                      <li key={i}>{im}</li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Bài viết mẫu nâng cấp */}
              {result.upgraded_sample && (
                <div className="p-3.5 rounded-[12px] bg-primary-soft/60 border-2 border-primary/30 space-y-1.5">
                  <p className="inline-flex items-center gap-1.5 text-[12px] font-heading font-extrabold text-primary">
                    <BookOpen size={14} />
                    <span>Đoạn viết mẫu tham khảo (Band cao)</span>
                  </p>
                  <p className="text-[12.5px] text-ink leading-relaxed whitespace-pre-line">
                    {result.upgraded_sample}
                  </p>
                </div>
              )}
            </>
          )}
        </div>

        {/* Lịch sử bài viết đã nộp */}
        <div className="card-paper p-4 space-y-2.5">
          <div className="flex items-center justify-between text-[13px]">
            <span className="inline-flex items-center gap-1.5 font-heading font-extrabold text-ink">
              <FileEdit size={14.5} className="text-primary" />
              <span>Lịch sử bài viết gần đây ({history.length})</span>
            </span>
          </div>
          {history.length === 0 ? (
            <EmptyStateCard
              compact
              mood="thinking"
              title="Chưa có lịch sử bài viết"
              description="Chọn 1 trong 6 đề chuẩn IELTS / VSTEP / THPT bên trái rồi viết từ 60 từ để AI chấm 4 tiêu chí và nhận +20 XP."
            />
          ) : (
            <div className="divide-y divide-bordersubtle">
              {history.map((item) => (
                <button
                  key={item.submission_id}
                  type="button"
                  onClick={() => setResult(item)}
                  className="w-full py-2 text-left flex items-center justify-between gap-2 hover:text-primary cursor-pointer transition duration-150"
                >
                  <div className="min-w-0">
                    <p className="text-[12.5px] font-semibold text-ink truncate">{item.prompt_title}</p>
                    <p className="text-[11px] text-ink-muted inline-flex items-center gap-1.5 tabular-nums">
                      <Clock size={11} />
                      <span>{item.exam_type}</span>
                      <span>•</span>
                      <span>{item.word_count} từ</span>
                      <span>•</span>
                      <span>{formatDateTimeVN(item.created_at)}</span>
                    </p>
                  </div>
                  <span className="px-2 py-0.5 rounded-md bg-primary-soft text-primary font-mono text-[12px] font-extrabold shrink-0 tabular-nums">
                    {item.overall_score}/{item.scale_max}
                  </span>
                </button>
              ))}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
