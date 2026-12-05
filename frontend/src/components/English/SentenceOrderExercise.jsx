import React, { useEffect, useState } from 'react';
import { RotateCcw, X } from 'lucide-react';

/**
 * Bài tập sắp xếp mảnh từ thành câu Tiếng Anh hoàn chỉnh (SENTENCE_ORDER).
 * Theo dõi theo chỉ số mảnh để hỗ trợ an toàn cả câu có từ lặp lại; tự xuống dòng gọn ở màn hình 360px.
 */
export default function SentenceOrderExercise({ words = [], exerciseKey, onChange }) {
  const [selectedIndices, setSelectedIndices] = useState([]);

  useEffect(() => {
    setSelectedIndices([]);
    onChange?.([]);
  }, [exerciseKey]);

  const emit = (nextIndices) => {
    setSelectedIndices(nextIndices);
    onChange?.(nextIndices.map((idx) => words[idx]));
  };

  const handlePick = (idx) => {
    if (selectedIndices.includes(idx)) return;
    emit([...selectedIndices, idx]);
  };

  const handleRemove = (idx) => {
    emit(selectedIndices.filter((item) => item !== idx));
  };

  const handleReset = () => {
    emit([]);
  };

  return (
    <div className="space-y-3">
      {/* Khung câu đang ghép */}
      <div className="space-y-1.5">
        <div className="flex items-center justify-between gap-2">
          <span className="text-[12px] font-semibold text-ink-secondary">
            Câu bạn đang ghép (bấm vào từ để gỡ ra)
          </span>
          {selectedIndices.length > 0 && (
            <button
              type="button"
              onClick={handleReset}
              className="inline-flex items-center gap-1 text-[11.5px] font-semibold text-ink-muted hover:text-ink"
            >
              <RotateCcw size={12.5} strokeWidth={1.75} />
              <span>Đặt lại</span>
            </button>
          )}
        </div>

        <div className="min-h-[64px] p-3 rounded-[14px] border-2 border-dashed border-borderstrong bg-canvas/80 flex flex-wrap items-center gap-2">
          {selectedIndices.length === 0 ? (
            <span className="text-[12.5px] text-ink-muted">
              Bấm lần lượt các mảnh từ bên dưới theo đúng thứ tự câu Tiếng Anh...
            </span>
          ) : (
            selectedIndices.map((wordIdx) => (
              <button
                key={`placed-${wordIdx}`}
                type="button"
                onClick={() => handleRemove(wordIdx)}
                className="choice-tactile choice-tactile-selected inline-flex items-center gap-1.5 px-3 py-1.5 text-primary font-heading text-[13.5px] font-extrabold"
              >
                <span>{words[wordIdx]}</span>
                <X size={13} strokeWidth={2.2} aria-hidden="true" />
              </button>
            ))
          )}
        </div>
      </div>

      {/* Kho mảnh từ xáo trộn */}
      <div className="space-y-1.5">
        <span className="text-[12px] font-semibold text-ink-muted">Các mảnh từ gợi ý</span>
        <div className="flex flex-wrap gap-2">
          {words.map((word, idx) => {
            const used = selectedIndices.includes(idx);
            return (
              <button
                key={`bank-${idx}`}
                type="button"
                disabled={used}
                onClick={() => handlePick(idx)}
                className={
                  used
                    ? 'px-3 py-1.5 rounded-[12px] border-2 border-bordersubtle bg-subtle text-ink-muted/40 font-heading text-[13.5px] font-bold cursor-not-allowed line-through'
                    : 'choice-tactile px-3.5 py-1.5 text-ink font-heading text-[13.5px] font-extrabold hover:text-primary'
                }
              >
                {word}
              </button>
            );
          })}
        </div>
      </div>
    </div>
  );
}
