import React from 'react';
import { Flag, Send } from 'lucide-react';

export default function QuestionNavigator({
  questions,
  answers,
  flaggedIds,
  activeIndex,
  onSelectIndex,
  onRequestSubmit,
  mode = 'EXAM',
  submitting = false,
}) {
  const answeredCount = questions.filter((q) => {
    const val = answers[String(q.question_id)];
    return val !== undefined && val !== null && String(val).trim() !== '';
  }).length;
  const flaggedCount = flaggedIds.size;

  return (
    <aside className="bg-surface border border-borderline rounded-lg p-4 space-y-4 lg:sticky lg:top-20">
      <div className="flex items-center justify-between border-b border-borderline pb-2.5">
        <h3 className="font-heading text-[14px] font-semibold text-primary">
          Bản đồ câu hỏi
        </h3>
        <span className="text-[12px] font-medium text-ink-secondary tabular-nums">
          {answeredCount}/{questions.length} đã làm
        </span>
      </div>

      <div className="grid grid-cols-6 sm:grid-cols-8 lg:grid-cols-5 gap-1.5">
        {questions.map((q, idx) => {
          const val = answers[String(q.question_id)];
          const hasAns = val !== undefined && val !== null && String(val).trim() !== '';
          const isFlagged = flaggedIds.has(q.question_id);
          const isCurrent = idx === activeIndex;

          let btnCls = 'bg-surface text-ink-secondary border-borderline hover:bg-subtle';
          if (isFlagged) {
            btnCls = 'bg-ai-soft text-ai border-amber-300 dark:border-amber-700/80 font-semibold';
          } else if (hasAns) {
            btnCls = 'bg-accent-solid text-white border-accent-solid font-semibold';
          }
          if (isCurrent) {
            btnCls += ' ring-2 ring-primary ring-offset-1 ring-offset-surface';
          }

          return (
            <button
              type="button"
              key={q.question_id}
              onClick={() => onSelectIndex(idx)}
              aria-label={`Chuyển đến câu ${idx + 1}`}
              className={`relative h-8 rounded-lg border text-[12px] tabular-nums transition duration-150 ${btnCls}`}
            >
              {idx + 1}
              {isFlagged && (
                <Flag
                  size={10}
                  strokeWidth={2}
                  className="absolute top-0.5 right-0.5 text-ai"
                />
              )}
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-3 lg:grid-cols-1 gap-1.5 pt-2 border-t border-borderline text-[11.5px] text-ink-secondary">
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-accent-solid inline-block" />
          <span>Đã trả lời ({answeredCount})</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-surface border border-borderline inline-block" />
          <span>Chưa làm ({questions.length - answeredCount})</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-ai-soft border border-amber-300 dark:border-amber-700/80 inline-block" />
          <span>Cắm cờ xem lại ({flaggedCount})</span>
        </div>
      </div>

      <p className="hidden lg:block text-[11px] text-ink-muted leading-snug">
        Phím tắt: <b>←/→</b> chuyển câu • <b>1–4</b> chọn A–D • <b>F</b> cắm cờ
      </p>

      {mode === 'EXAM' && onRequestSubmit && (
        <button
          type="button"
          disabled={submitting}
          onClick={onRequestSubmit}
          className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover disabled:opacity-50 text-white text-[13px] font-semibold transition duration-150"
        >
          <Send size={15} strokeWidth={1.75} />
          {submitting ? 'Đang chấm điểm...' : 'Nộp bài & Chấm điểm'}
        </button>
      )}
    </aside>
  );
}
