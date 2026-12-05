import React, { useEffect, useState } from 'react';
import { ChevronLeft, ChevronRight, Play, RotateCcw, Terminal } from 'lucide-react';

export default function CodeStepperPanel({ code = '', traceSteps = [], trackName = 'Code' }) {
  const [stepIdx, setStepIdx] = useState(0);

  // Đặt lại bước đầu khi chuyển sang bài học khác
  useEffect(() => {
    setStepIdx(0);
  }, [code]);

  const lines = String(code || '').split('\n');
  const totalSteps = traceSteps.length;
  const activeStep = totalSteps > 0 ? traceSteps[Math.min(stepIdx, totalSteps - 1)] : null;
  const prevStep = stepIdx > 0 ? traceSteps[stepIdx - 1] : null;
  const activeLine = activeStep?.line ?? null;
  const varEntries = Object.entries(activeStep?.variables || {});
  const outputLines = activeStep?.output || [];

  return (
    <section className="card-paper overflow-hidden">
      <div className="px-4 py-3 bg-subtle border-b border-borderline flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Play size={15} strokeWidth={1.75} className="text-primary" aria-hidden="true" />
          <h3 className="font-heading text-[14.5px] font-bold text-ink">
            Ví dụ {trackName} — Chạy từng bước
          </h3>
        </div>

        {totalSteps > 0 && (
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[12px] font-mono text-ink-muted mr-1 tabular-nums">
              Bước {stepIdx + 1}/{totalSteps}
            </span>
            <button
              type="button"
              disabled={stepIdx === 0}
              onClick={() => setStepIdx((i) => Math.max(0, i - 1))}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg border border-borderline bg-surface hover:bg-subtle text-[12px] font-semibold text-ink disabled:opacity-45 disabled:cursor-not-allowed transition duration-150"
            >
              <ChevronLeft size={14} strokeWidth={1.75} />
              <span>Lùi bước</span>
            </button>
            <button
              type="button"
              disabled={stepIdx >= totalSteps - 1}
              onClick={() => setStepIdx((i) => Math.min(totalSteps - 1, i + 1))}
              className="inline-flex items-center gap-1 px-2.5 py-1 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[12px] font-semibold disabled:opacity-45 disabled:cursor-not-allowed transition duration-150"
            >
              <span>Chạy từng bước</span>
              <ChevronRight size={14} strokeWidth={1.75} />
            </button>
            <button
              type="button"
              onClick={() => setStepIdx(0)}
              aria-label="Đặt lại trình chạy từng bước"
              title="Đặt lại từ dòng đầu"
              className="inline-flex items-center justify-center p-1.5 rounded-lg border border-borderline bg-surface hover:bg-subtle text-ink-secondary hover:text-ink transition duration-150"
            >
              <RotateCcw size={13.5} strokeWidth={1.75} />
            </button>
          </div>
        )}
      </div>

      {/* Khối mã nguồn có đánh số dòng & tô sáng dòng đang thực thi */}
      <div className="grid grid-cols-1 lg:grid-cols-12 divide-y lg:divide-y-0 lg:divide-x divide-bordersubtle">
        <div className="lg:col-span-7 overflow-x-auto bg-canvas/50 py-3">
          <pre className="font-mono text-[12.5px] leading-[1.65] m-0">
            {lines.map((lineText, idx) => {
              const lineNum = idx + 1;
              const isCurrent = activeLine === lineNum;
              return (
                <div
                  key={lineNum}
                  className={`flex items-baseline px-3 transition-colors duration-150 ${
                    isCurrent
                      ? 'bg-primary-soft border-l-[3px] border-primary font-semibold text-ink'
                      : 'border-l-[3px] border-transparent text-ink-secondary'
                  }`}
                >
                  <span className="w-7 shrink-0 select-none text-right pr-3 text-[11px] text-ink-muted tabular-nums">
                    {lineNum}
                  </span>
                  <code className="whitespace-pre text-ink">{lineText || ' '}</code>
                </div>
              );
            })}
          </pre>
        </div>

        {/* Trạng thái bộ nhớ & Màn hình kết quả theo đúng bước đang dừng */}
        <div className="lg:col-span-5 p-4 space-y-4 bg-surface">
          {activeStep && (
            <div className="p-3 rounded-[10px] bg-primary-soft/60 border border-primary/25 space-y-1">
              <p className="text-[11px] font-bold uppercase tracking-wide text-primary tabular-nums">
                Đang chạy dòng {activeStep.line}
              </p>
              <p className="text-[12.5px] text-ink leading-relaxed">{activeStep.explain}</p>
            </div>
          )}

          <div className="space-y-1.5">
            <p className="text-[11.5px] font-bold uppercase tracking-wide text-ink-muted">
              Bảng giá trị biến trong RAM
            </p>
            {varEntries.length === 0 ? (
              <p className="text-[12px] text-ink-muted italic">Chưa có biến nào được tạo ở bước này.</p>
            ) : (
              <div className="border border-borderline rounded-[10px] divide-y divide-bordersubtle overflow-hidden text-[12px] font-mono">
                {varEntries.map(([k, v]) => {
                  const changed = prevStep && prevStep.variables?.[k] !== v;
                  return (
                    <div
                      key={k}
                      className={`px-3 py-1.5 flex items-center justify-between gap-2 ${
                        changed ? 'bg-accent-soft/70' : 'bg-subtle/40'
                      }`}
                    >
                      <span className="font-semibold text-ink-secondary truncate">{k}</span>
                      <span className={`font-bold tabular-nums ${changed ? 'text-accent' : 'text-ink'}`}>
                        {String(v)}
                      </span>
                    </div>
                  );
                })}
              </div>
            )}
          </div>

          <div className="space-y-1.5">
            <p className="inline-flex items-center gap-1.5 text-[11.5px] font-bold uppercase tracking-wide text-ink-muted">
              <Terminal size={13} strokeWidth={1.75} />
              <span>Kết quả màn hình (Console)</span>
            </p>
            <div className="min-h-[54px] px-3 py-2.5 rounded-[10px] bg-[#111520] text-[#E5E7EB] font-mono text-[12.5px] space-y-0.5">
              {outputLines.length === 0 ? (
                <span className="text-[#6B7280] text-[12px]">(Chưa in ra màn hình ở bước này)</span>
              ) : (
                outputLines.map((out, i) => (
                  <div key={i} className="whitespace-pre-wrap">
                    {out}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
