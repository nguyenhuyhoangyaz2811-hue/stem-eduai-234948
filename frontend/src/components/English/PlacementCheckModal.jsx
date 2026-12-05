import React, { useEffect, useState } from 'react';
import { Award, CheckCircle2, Compass, Loader2, XCircle } from 'lucide-react';
import Modal from '../UI/Modal';
import { useToast } from '../UI/Toast';
import { getEnglishPlacement, submitEnglishPlacement } from '../../services/api';

const COMM_LEVEL_LABELS = {
  ZERO: 'Cấp 0 — Mất gốc hoàn toàn (Pre-A1)',
  BASIC: 'Cấp 1 — Giao tiếp Sơ cấp (A1)',
  CONVERSATIONAL: 'Cấp 2 — Giao tiếp Ổn áp (A2)',
  CONFIDENT: 'Cấp 3 — Phản xạ Tự tin & Học thuật (B1)',
};

export default function PlacementCheckModal({ open, onClose, onApplied }) {
  const toast = useToast();
  const [questions, setQuestions] = useState([]);
  const [answers, setAnswers] = useState({});
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [applying, setApplying] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!open) return;
    setResult(null);
    setAnswers({});
    setError('');
    setLoading(true);
    getEnglishPlacement()
      .then((data) => setQuestions(Array.isArray(data) ? data : []))
      .catch(() => setError('Không tải được bộ 5 câu kiểm tra trình độ.'))
      .finally(() => setLoading(false));
  }, [open]);

  const answeredCount = Object.keys(answers).length;

  const handleSubmit = async () => {
    setSubmitting(true);
    setError('');
    try {
      const data = await submitEnglishPlacement(answers, false);
      setResult(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không chấm được bài kiểm tra trình độ.');
    } finally {
      setSubmitting(false);
    }
  };

  const handleApplyRecommendation = async () => {
    setApplying(true);
    setError('');
    try {
      const data = await submitEnglishPlacement(answers, true);
      toast.success(`Đã áp dụng lộ trình gợi ý (${data.cefr_level}) vào không gian học Tiếng Anh.`);
      onApplied?.(data.applied_prefs);
      onClose();
    } catch (err) {
      setError(err.response?.data?.detail || 'Chưa lưu được lộ trình gợi ý.');
    } finally {
      setApplying(false);
    }
  };

  return (
    <Modal
      open={open}
      onClose={onClose}
      maxWidth="max-w-2xl"
      ariaLabel="Kiểm tra xếp trình độ Tiếng Anh nhanh 5 câu"
      title={
        <span className="inline-flex items-center gap-2">
          <Compass size={17} strokeWidth={1.75} aria-hidden="true" />
          <span>Kiểm tra xếp trình độ Tiếng Anh (5 câu — 2 phút)</span>
        </span>
      }
    >
      <div className="space-y-4">
        {error && (
          <div className="p-3 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 text-[12.5px] font-medium text-danger">
            {error}
          </div>
        )}

        {loading ? (
          <div className="py-10 flex items-center justify-center gap-2 text-[13px] text-ink-secondary">
            <Loader2 size={16} className="animate-spin text-primary" />
            <span>Đang chuẩn bị 5 câu đánh giá Pre-A1 → B1+...</span>
          </div>
        ) : !result ? (
          <>
            <p className="text-[13px] text-ink-secondary leading-relaxed">
              Trả lời nhanh 5 câu hỏi tăng dần độ khó để hệ thống ước lượng bậc CEFR và gợi ý đúng lộ trình phù hợp nhất
              với bạn.
            </p>

            <div className="space-y-3.5">
              {questions.map((q) => (
                <div key={q.qid} className="p-3.5 rounded-[10px] bg-subtle/60 border border-bordersubtle space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <p className="text-[13px] font-semibold text-ink leading-snug">{q.prompt}</p>
                    <span className="shrink-0 px-2 py-0.5 rounded-full bg-surface border border-borderline text-[11px] font-mono font-bold text-primary">
                      {q.cefr}
                    </span>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {q.options.map((opt) => {
                      const active = answers[q.qid] === opt;
                      return (
                        <button
                          key={opt}
                          type="button"
                          onClick={() => setAnswers((prev) => ({ ...prev, [q.qid]: opt }))}
                          className={`text-left px-3 py-2 rounded-[10px] border text-[12.5px] font-medium transition duration-150 ${
                            active
                              ? 'bg-primary-soft border-primary text-primary font-semibold'
                              : 'bg-surface border-borderline text-ink hover:bg-subtle'
                          }`}
                        >
                          {opt}
                        </button>
                      );
                    })}
                  </div>
                </div>
              ))}
            </div>

            <div className="flex items-center justify-between gap-3 pt-2 border-t border-bordersubtle">
              <span className="text-[12px] text-ink-muted tabular-nums">
                Đã chọn: <b className="text-ink">{answeredCount}/{questions.length}</b> câu
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={onClose}
                  className="px-3.5 py-2 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[13px] font-semibold text-ink"
                >
                  Đóng
                </button>
                <button
                  type="button"
                  disabled={submitting || answeredCount === 0}
                  onClick={handleSubmit}
                  className="inline-flex items-center gap-2 px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold disabled:opacity-50 transition duration-150"
                >
                  {submitting && <Loader2 size={14.5} className="animate-spin" />}
                  <span>Xem kết quả xếp lớp</span>
                </button>
              </div>
            </div>
          </>
        ) : (
          <div className="space-y-4">
            <div className="p-4 rounded-[10px] bg-primary-soft/60 border border-primary/30 space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 font-heading text-[15px] font-extrabold text-primary">
                  <Award size={17} strokeWidth={1.75} />
                  <span>Trình độ ước lượng: {result.cefr_level}</span>
                </span>
                <span className="px-2.5 py-0.5 rounded-full bg-surface border border-borderline text-[12px] font-mono font-bold text-ink tabular-nums">
                  Đúng {result.score}/{result.total} câu
                </span>
              </div>
              <p className="text-[13px] text-ink leading-relaxed">{result.summary_vi}</p>
              <p className="text-[12px] font-semibold text-ink-secondary">
                Mức gợi ý: {COMM_LEVEL_LABELS[result.recommended_comm_level] || result.recommended_comm_level}
              </p>
            </div>

            <div className="space-y-2 max-h-56 overflow-y-auto pr-1">
              {result.details?.map((d, idx) => (
                <div
                  key={d.qid}
                  className="p-3 rounded-[10px] bg-subtle/50 border border-bordersubtle flex items-start gap-2.5 text-[12.5px]"
                >
                  {d.is_correct ? (
                    <CheckCircle2 size={16} className="text-success shrink-0 mt-0.5" />
                  ) : (
                    <XCircle size={16} className="text-danger shrink-0 mt-0.5" />
                  )}
                  <div className="space-y-0.5">
                    <p className="font-semibold text-ink">
                      Câu {idx + 1} ({d.cefr}) — Đáp án đúng: <span className="text-primary">{d.correct_answer}</span>
                    </p>
                    <p className="text-ink-secondary leading-snug">{d.explain}</p>
                  </div>
                </div>
              ))}
            </div>

            <div className="flex flex-wrap items-center justify-end gap-2 pt-2 border-t border-bordersubtle">
              <button
                type="button"
                onClick={onClose}
                className="px-3.5 py-2 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[13px] font-semibold text-ink"
              >
                Để sau
              </button>
              <button
                type="button"
                disabled={applying}
                onClick={handleApplyRecommendation}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold disabled:opacity-60 transition duration-150"
              >
                {applying && <Loader2 size={14.5} className="animate-spin" />}
                <span>Áp dụng lộ trình gợi ý</span>
              </button>
            </div>
          </div>
        )}
      </div>
    </Modal>
  );
}
