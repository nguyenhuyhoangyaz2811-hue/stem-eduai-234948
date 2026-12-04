import React, { useMemo, useState } from 'react';
import { CalendarDays } from 'lucide-react';

const LEVEL_COLORS = [
  'var(--heat-0)',
  'var(--heat-1)',
  'var(--heat-2)',
  'var(--heat-3)',
  'var(--heat-4)',
];

function formatDateDdMmYyyy(isoDate) {
  if (!isoDate) return '';
  const parts = String(isoDate).split('-');
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}/${parts[1]}/${parts[0]}`;
}

/**
 * Biểu đồ Nhiệt Chuyên cần 12 tuần (84 ngày) theo chuẩn Editorial Studio V5.0.
 * Dùng biến CSS --heat-0..4 tương thích cả Nền Sáng và Nền Tối.
 */
export default function ActivityHeatmap({
  days = [],
  totalActivities = 0,
  activeDays = 0,
  compact = false,
  title = 'Nhịp độ chuyên cần 12 tuần gần nhất',
}) {
  const [hovered, setHovered] = useState(null);

  const weeks = useMemo(() => {
    const safeDays = Array.isArray(days) ? days : [];
    const cols = [];
    for (let i = 0; i < safeDays.length; i += 7) {
      cols.push(safeDays.slice(i, i + 7));
    }
    return cols;
  }, [days]);

  const cellSize = compact ? 13 : 16;
  const gap = compact ? 3 : 4;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <CalendarDays size={16} strokeWidth={1.75} className="text-primary shrink-0" />
          <h3 className="font-heading text-[14.5px] font-bold text-ink">{title}</h3>
        </div>
        <div className="flex items-center gap-3 text-[12px] text-ink-secondary tabular-nums">
          <span>
            <b className="text-ink">{totalActivities}</b> hoạt động
          </span>
          <span>•</span>
          <span>
            <b className="text-ink">{activeDays}</b>/84 ngày tích cực
          </span>
        </div>
      </div>

      <div className="overflow-x-auto pb-1">
        <div className="inline-flex items-start gap-2 min-w-max">
          <div
            className="flex flex-col justify-between text-[10px] font-mono text-ink-muted pr-1 select-none"
            style={{ height: `${7 * cellSize + 6 * gap}px` }}
          >
            <span>T2</span>
            <span>T4</span>
            <span>T6</span>
            <span>CN</span>
          </div>

          <div className="flex" style={{ gap: `${gap}px` }} role="grid" aria-label="Bản đồ nhiệt 84 ngày">
            {weeks.map((week, wIdx) => (
              <div key={wIdx} className="flex flex-col" style={{ gap: `${gap}px` }}>
                {week.map((day) => {
                  const lvl = Math.max(0, Math.min(4, Number(day.level || 0)));
                  const isFocused = hovered?.date === day.date;
                  return (
                    <button
                      key={day.date}
                      type="button"
                      onMouseEnter={() => setHovered(day)}
                      onFocus={() => setHovered(day)}
                      onMouseLeave={() => setHovered(null)}
                      onBlur={() => setHovered(null)}
                      aria-label={`Ngày ${formatDateDdMmYyyy(day.date)}: ${day.count} hoạt động`}
                      style={{
                        width: `${cellSize}px`,
                        height: `${cellSize}px`,
                        backgroundColor: LEVEL_COLORS[lvl],
                      }}
                      className={`rounded-[3px] transition-transform duration-100 ${
                        isFocused ? 'ring-2 ring-primary scale-110' : ''
                      }`}
                    />
                  );
                })}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 text-[11.5px] text-ink-muted">
        <div className="min-h-[18px] font-mono tabular-nums">
          {hovered ? (
            <span className="text-ink font-medium">
              {formatDateDdMmYyyy(hovered.date)}: <b>{hovered.count}</b> hoạt động (bài học, Lab, đề thi, nhiệm vụ)
            </span>
          ) : (
            <span>Di chuột qua từng ô để xem số lượng hoạt động theo ngày</span>
          )}
        </div>

        <div className="flex items-center gap-1.5 select-none">
          <span>Ít</span>
          {LEVEL_COLORS.map((c, idx) => (
            <span
              key={idx}
              style={{ backgroundColor: c }}
              className="inline-block w-3 h-3 rounded-[2px] border border-borderline/60"
            />
          ))}
          <span>Nhiều</span>
        </div>
      </div>
    </div>
  );
}
