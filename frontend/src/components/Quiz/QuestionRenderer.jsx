import React, { useEffect, useState } from 'react';
import {
  AlertCircle,
  CheckCircle2,
  Flag,
  HelpCircle,
  Lightbulb,
  Send,
  XCircle,
} from 'lucide-react';
import MathMarkdown from '../UI/MathMarkdown';
import StemMascot from '../UI/StemMascot';
import api from '../../services/api';
import {
  BLOOM_META,
  DIFFICULTY_META,
  EXAM_PART_META,
  QUESTION_TYPES,
} from '../../constants/stemConstants';

function isValidNumericInput(raw) {
  if (raw === undefined || raw === null || String(raw).trim() === '') return true;
  const normalized = String(raw).trim().replace(/\s+/g, '').replace(',', '.');
  if (normalized === '-' || normalized === '.') return false;
  if ((normalized.match(/\./g) || []).length > 1) return false;
  return !Number.isNaN(Number(normalized)) && Number.isFinite(Number(normalized));
}

function getTfGroupCount(val) {
  if (!val || typeof val !== 'object') return 0;
  return ['a', 'b', 'c', 'd'].filter((k) => val[k] === true || val[k] === false).length;
}

export default function QuestionRenderer({
  question,
  index,
  value,
  onChange,
  mode = 'EXAM',
  quizId,
  flagged = false,
  onToggleFlag,
  practiceFeedback,
  onPracticeCheck,
  checkingPractice = false,
}) {
  const [socraticHints, setSocraticHints] = useState([]);
  const [loadingHint, setLoadingHint] = useState(false);

  // Đặt lại danh sách gợi ý Socratic khi chuyển sang câu hỏi khác
  useEffect(() => {
    setSocraticHints([]);
    setLoadingHint(false);
  }, [question.question_id]);

  const qtype = (question.question_type || 'MCQ').toUpperCase();
  const typeMeta = QUESTION_TYPES[qtype] || QUESTION_TYPES.MCQ;
  const diffMeta = DIFFICULTY_META[question.difficulty] || DIFFICULTY_META.MEDIUM;
  const bloomCode = (question.bloom_level || 'UNDERSTAND').toUpperCase();
  const bloomMeta = BLOOM_META[bloomCode] || BLOOM_META.UNDERSTAND;
  const examPart = Number(
    question.exam_part || (qtype === 'MCQ' ? 1 : qtype.startsWith('TRUE_FALSE') ? 2 : 3)
  );
  const partMeta = EXAM_PART_META[examPart] || EXAM_PART_META[1];

  const numericInvalid = qtype === 'NUMERIC' && value && !isValidNumericInput(value);
  const tfGroupAnswered = qtype === 'TRUE_FALSE_GROUP' ? getTfGroupCount(value) : 0;
  const hasAnswerValue =
    qtype === 'TRUE_FALSE_GROUP'
      ? tfGroupAnswered > 0
      : value !== undefined && value !== null && String(value).trim() !== '';

  const nextSocraticLevel = socraticHints.length + 1;
  const targetQuizId = quizId || question.quiz_id;

  const handleSelectTfSubItem = (subKey, boolVal) => {
    const currentObj = value && typeof value === 'object' ? value : {};
    onChange(question.question_id, {
      ...currentObj,
      [subKey]: boolVal,
    });
  };

  const handleRequestSocraticHint = async () => {
    if (nextSocraticLevel > 3 || loadingHint || !targetQuizId) return;
    setLoadingHint(true);
    try {
      const { data } = await api.post(`/quizzes/${targetQuizId}/socratic-hint`, {
        question_id: question.question_id,
        level: nextSocraticLevel,
      });
      setSocraticHints((prev) => [...prev, data]);
    } catch {
      if (question.hint && socraticHints.length === 0) {
        setSocraticHints([
          {
            level: 1,
            level_label: 'Tầng 1 — Định hướng tư duy',
            hint_text: question.hint,
            source: 'PEDAGOGY_FALLBACK',
          },
        ]);
      }
    } finally {
      setLoadingHint(false);
    }
  };

  return (
    <article className="card-paper p-4 md:p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 pb-3 border-b border-borderline">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-heading text-[14px] font-bold text-primary">
            Câu {index + 1}
          </span>
          <span className="text-[11px] font-semibold px-2 py-0.5 rounded-full bg-primary-soft text-primary border border-blue-200 dark:border-blue-800">
            {partMeta.shortTitle}
          </span>
          <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-subtle text-ink-secondary border border-borderline">
            {typeMeta.shortLabel}
          </span>
          <span
            className={`text-[11px] font-semibold px-2 py-0.5 rounded-full border ${bloomMeta.badgeClass}`}
          >
            Mức: {bloomMeta.label}
          </span>
          <span
            className={`text-[11px] font-semibold px-2 py-0.5 rounded-full border ${diffMeta.badgeClass}`}
          >
            {diffMeta.label}
          </span>
          <span className="text-[11px] text-ink-muted tabular-nums">
            Trọng số {question.weight}
          </span>
        </div>

        <div className="flex items-center gap-2">
          {mode === 'PRACTICE' && targetQuizId && (
            <button
              type="button"
              disabled={loadingHint || nextSocraticLevel > 3}
              onClick={handleRequestSocraticHint}
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-[12px] font-semibold transition duration-150 disabled:opacity-50 ${
                socraticHints.length > 0
                  ? 'bg-ai-soft border-amber-300 dark:border-amber-700/80 text-ai'
                  : 'bg-surface border-borderline text-ink-secondary hover:bg-subtle hover:text-ink'
              }`}
            >
              <Lightbulb size={14} strokeWidth={1.75} />
              <span>
                {loadingHint
                  ? 'Đang mở gợi ý...'
                  : nextSocraticLevel <= 3
                    ? `Xin gợi ý Socratic (Tầng ${nextSocraticLevel}/3)`
                    : 'Đã mở đủ 3 tầng gợi ý'}
              </span>
            </button>
          )}

          {onToggleFlag && (
            <button
              type="button"
              onClick={() => onToggleFlag(question.question_id)}
              title="Phím tắt F: đánh dấu xem lại"
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border text-[12px] font-medium transition duration-150 ${
                flagged
                  ? 'bg-ai-soft border-amber-300 dark:border-amber-700/80 text-ai'
                  : 'bg-surface border-borderline text-ink-secondary hover:bg-subtle'
              }`}
            >
              <Flag size={14} strokeWidth={1.75} />
              {flagged ? 'Đã cắm cờ' : 'Cắm cờ'}
            </button>
          )}
        </div>
      </div>

      <div className="text-[14px] leading-relaxed text-ink font-medium">
        <MathMarkdown content={question.content} />
      </div>

      {/* Khung Gia sư Socratic 3 tầng mở tuần tự trong chế độ Luyện tập */}
      {mode === 'PRACTICE' && socraticHints.length > 0 && (
        <div className="space-y-2">
          <div className="flex items-center gap-2.5">
            <StemMascot size="sm" mood="thinking" />
            <p className="font-heading text-[12.5px] font-extrabold text-ai">
              Pando gợi ý tư duy theo phương pháp Socratic (không lộ đáp án trực tiếp)
            </p>
          </div>
          {socraticHints.map((h) => (
            <div
              key={h.level}
              className="p-3 rounded-[12px] bg-ai-soft border-2 border-amber-300 dark:border-amber-700/80 text-[13px] text-ink space-y-1"
            >
              <div className="flex items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-heading font-extrabold text-ai text-[12px]">
                  <HelpCircle size={14} strokeWidth={2} />
                  <span>{h.level_label || `Gợi ý Socratic Tầng ${h.level}`}</span>
                </span>
                <span className="text-[10.5px] font-mono px-1.5 py-0.5 rounded bg-surface/80 border border-borderline text-ink-muted">
                  {h.source}
                </span>
              </div>
              <MathMarkdown content={h.hint_text} />
            </div>
          ))}
        </div>
      )}

      {/* PHẦN I: TRẮC NGHIỆM 4 LỰA CHỌN A/B/C/D */}
      {qtype === 'MCQ' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {['A', 'B', 'C', 'D'].map((opt, optIdx) => {
            const optText = question[`option_${opt.toLowerCase()}`];
            const selected = String(value || '').toUpperCase() === opt;
            return (
              <button
                type="button"
                key={opt}
                onClick={() => onChange(question.question_id, opt)}
                className={`choice-tactile flex items-start gap-2.5 text-left px-3.5 py-3 text-[13.5px] ${
                  selected ? 'choice-tactile-selected text-ink font-semibold' : 'text-ink'
                }`}
              >
                <span
                  className={`shrink-0 w-7 h-7 rounded-[9px] flex items-center justify-center font-heading text-[12.5px] font-extrabold border-2 ${
                    selected
                      ? 'bg-primary-solid text-white border-primary-lip'
                      : 'bg-subtle text-primary border-borderline'
                  }`}
                >
                  {opt}
                </span>
                <span className="flex-1 pt-0.5 leading-snug">
                  <MathMarkdown content={optText} inline />
                </span>
                <span className="text-[11px] font-mono shrink-0 pt-1 text-ink-muted">
                  [{optIdx + 1}]
                </span>
              </button>
            );
          })}
        </div>
      )}

      {/* PHẦN II: TRẮC NGHIỆM ĐÚNG/SAI CHÙM 4 Ý a, b, c, d (CHUẨN BỘ GD&ĐT 2025) */}
      {qtype === 'TRUE_FALSE_GROUP' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 px-3 py-2 rounded-[10px] bg-subtle border border-borderline text-[12px]">
            <span className="text-ink-secondary tabular-nums">
              Thang điểm lũy tiến 2025: <b>1 ý = 0,1</b> · <b>2 ý = 0,25</b> · <b>3 ý = 0,5</b> ·{' '}
              <b>4 ý = 1,0</b> (× trọng số câu)
            </span>
            <span
              className={`font-semibold tabular-nums px-2 py-0.5 rounded-full text-[11px] border ${
                tfGroupAnswered === 4
                  ? 'bg-success-soft text-success border-emerald-300 dark:border-emerald-800'
                  : 'bg-surface text-ink-secondary border-borderline'
              }`}
            >
              Đã chọn {tfGroupAnswered}/4 ý
            </span>
          </div>

          <div className="border border-borderline rounded-[10px] overflow-hidden divide-y divide-borderline">
            {(question.sub_items || []).map((item) => {
              const chosen = value && typeof value === 'object' ? value[item.key] : undefined;
              return (
                <div
                  key={item.key}
                  className="p-3 sm:px-4 sm:py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-surface hover:bg-subtle/40 transition duration-150"
                >
                  <div className="flex items-start gap-2.5 min-w-0 flex-1 text-[13.5px] text-ink">
                    <span className="shrink-0 w-6 h-6 rounded-md bg-subtle border border-borderline text-primary font-mono font-bold text-[12px] flex items-center justify-center uppercase">
                      {item.key}
                    </span>
                    <div className="leading-relaxed min-w-0">
                      <MathMarkdown content={item.text} inline />
                    </div>
                  </div>

                  <div className="grid grid-cols-2 sm:flex items-center gap-2 shrink-0 sm:w-auto">
                    <button
                      type="button"
                      onClick={() => handleSelectTfSubItem(item.key, true)}
                      aria-pressed={chosen === true}
                      className={`choice-tactile px-4 py-1.5 text-[12.5px] font-heading font-extrabold ${
                        chosen === true
                          ? 'choice-tactile-selected text-primary'
                          : 'text-ink-secondary'
                      }`}
                    >
                      Đúng
                    </button>
                    <button
                      type="button"
                      onClick={() => handleSelectTfSubItem(item.key, false)}
                      aria-pressed={chosen === false}
                      className={`choice-tactile px-4 py-1.5 text-[12.5px] font-heading font-extrabold ${
                        chosen === false
                          ? 'bg-accent-soft border-accent shadow-[0_3px_0_0_var(--color-accent-lip)] text-accent'
                          : 'text-ink-secondary'
                      }`}
                    >
                      Sai
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* PHẦN III: TRẢ LỜI NGẮN — NHẬP ĐÁP SỐ */}
      {qtype === 'NUMERIC' && (
        <div className="space-y-1.5 max-w-md">
          <label
            htmlFor={`num-input-${question.question_id}`}
            className="block text-[12px] font-medium text-ink-secondary"
          >
            Nhập kết quả trả lời ngắn (chấp nhận dấu chấm hoặc dấu phẩy thập phân):
          </label>
          <div className="flex items-center gap-2">
            <input
              id={`num-input-${question.question_id}`}
              type="text"
              inputMode="decimal"
              value={value ?? ''}
              onChange={(e) => onChange(question.question_id, e.target.value)}
              placeholder="Ví dụ: 91.84 hoặc 91,84"
              className={`flex-1 px-3 py-2 rounded-[10px] border text-[14px] tabular-nums bg-subtle focus:bg-surface ${
                numericInvalid ? 'border-danger text-danger' : 'border-borderline text-ink'
              }`}
            />
            {question.unit && (
              <span className="px-3 py-2 rounded-[10px] bg-subtle border border-borderline text-[13px] font-mono font-medium text-primary">
                {question.unit}
              </span>
            )}
          </div>
          {question.tolerance !== undefined && question.tolerance !== null && Number(question.tolerance) > 0 && (
            <p className="text-[11.5px] text-ink-muted tabular-nums">
              Sai số cho phép: ±{question.tolerance} {question.unit || ''}
            </p>
          )}
          {numericInvalid && (
            <p className="flex items-center gap-1.5 text-[12px] font-medium text-danger">
              <AlertCircle size={14} strokeWidth={1.75} />
              Vui lòng chỉ nhập số hợp lệ (có thể kèm dấu âm, dấu thập phân hoặc ký hiệu khoa học).
            </p>
          )}
        </div>
      )}

      {/* PHẦN III: TRẢ LỜI NGẮN — ĐIỀN KHUYẾT */}
      {qtype === 'FILL_BLANK' && (
        <div className="space-y-1.5 max-w-lg">
          <label
            htmlFor={`blank-input-${question.question_id}`}
            className="block text-[12px] font-medium text-ink-secondary"
          >
            Điền thuật ngữ, ký hiệu hoặc công thức ngắn gọn:
          </label>
          <input
            id={`blank-input-${question.question_id}`}
            type="text"
            value={value ?? ''}
            onChange={(e) => onChange(question.question_id, e.target.value)}
            placeholder="Nhập câu trả lời ngắn..."
            className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[14px] text-ink bg-subtle focus:bg-surface"
          />
        </div>
      )}

      {/* ĐÚNG / SAI ĐƠN (TƯƠNG THÍCH NGƯỢC V2–V5) */}
      {qtype === 'TRUE_FALSE' && (
        <div className="grid grid-cols-2 gap-3 max-w-md">
          {[
            { code: 'TRUE', label: 'Đúng (True)' },
            { code: 'FALSE', label: 'Sai (False)' },
          ].map((item) => {
            const selected = String(value || '').toUpperCase() === item.code;
            return (
              <button
                type="button"
                key={item.code}
                onClick={() => onChange(question.question_id, item.code)}
                className={`choice-tactile px-4 py-2.5 text-[13.5px] font-heading font-extrabold ${
                  selected ? 'choice-tactile-selected text-primary' : 'text-ink'
                }`}
              >
                {item.label}
              </button>
            );
          })}
        </div>
      )}

      {/* KIỂM TRA TỨC THÌ TRONG CHẾ ĐỘ LUYỆN TẬP */}
      {mode === 'PRACTICE' && onPracticeCheck && (
        <div className="pt-2 flex flex-col gap-3">
          <div>
            <button
              type="button"
              disabled={checkingPractice || numericInvalid || !hasAnswerValue}
              onClick={() => onPracticeCheck(question.question_id)}
              className="btn-tactile-accent px-4 py-2 text-[13px]"
            >
              <Send size={14.5} strokeWidth={2.1} />
              {checkingPractice ? 'Đang kiểm tra...' : 'Kiểm tra ngay câu này'}
            </button>
          </div>

          {practiceFeedback && (
            <div
              className={`p-4 rounded-[14px] border-2 text-[13px] space-y-2.5 ${
                practiceFeedback.is_correct
                  ? 'bg-success-soft border-emerald-400 dark:border-emerald-700 text-ink'
                  : practiceFeedback.score_ratio > 0
                    ? 'bg-ai-soft border-amber-400 dark:border-amber-700/80 text-ink'
                    : 'bg-danger-soft border-red-300 dark:border-red-800 text-ink'
              }`}
            >
              <div className="flex items-center gap-3">
                <StemMascot
                  size="sm"
                  mood={practiceFeedback.is_correct ? 'cheer' : 'encourage'}
                  className="shrink-0"
                />
                <div className="flex flex-wrap items-center gap-1.5 font-heading font-extrabold text-[14px]">
                  {practiceFeedback.is_correct ? (
                    <>
                      <CheckCircle2 size={17} strokeWidth={2.2} className="text-success" />
                      <span className="text-success">Chính xác hoàn toàn!</span>
                    </>
                  ) : (
                    <>
                      <XCircle size={17} strokeWidth={2.2} className="text-danger" />
                      <span className="text-danger">
                        {practiceFeedback.format_error ||
                          (qtype === 'TRUE_FALSE_GROUP'
                            ? `Đúng ${practiceFeedback.correct_count ?? 0}/4 ý (đạt ${Math.round(
                                (practiceFeedback.score_ratio || 0) * 100
                              )}% điểm câu)`
                            : 'Chưa đúng rồi, xem gợi ý bên dưới để rút kinh nghiệm nhé!')}
                      </span>
                    </>
                  )}
                  <span className="font-sans text-[13px] text-ink-secondary font-normal ml-1">
                    • Đáp án chuẩn: <b>{practiceFeedback.correct_display}</b>
                  </span>
                </div>
              </div>

              {qtype === 'TRUE_FALSE_GROUP' && Array.isArray(practiceFeedback.sub_results) && (
                <div className="divide-y divide-borderline rounded-lg border border-borderline bg-surface/90 overflow-hidden text-[12.5px]">
                  {practiceFeedback.sub_results.map((sr) => (
                    <div key={sr.key} className="px-3 py-2 space-y-0.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-semibold text-ink">
                          Ý {sr.key}) <MathMarkdown content={sr.text} inline />
                        </span>
                        <span
                          className={`text-[11px] font-bold px-2 py-0.5 rounded-full ${
                            sr.is_correct
                              ? 'bg-success-soft text-success'
                              : 'bg-danger-soft text-danger'
                          }`}
                        >
                          Em chọn: {sr.chosen_label} · Chuẩn: {sr.expected_label}
                        </span>
                      </div>
                      {sr.explanation && (
                        <p className="text-[12px] text-ink-secondary">
                          <MathMarkdown content={sr.explanation} inline />
                        </p>
                      )}
                    </div>
                  ))}
                </div>
              )}

              <div className="text-ink-secondary pt-1 border-t border-borderline">
                <span className="font-semibold text-ink">Giải thích: </span>
                <MathMarkdown content={practiceFeedback.explanation} inline />
              </div>
            </div>
          )}
        </div>
      )}
    </article>
  );
}
