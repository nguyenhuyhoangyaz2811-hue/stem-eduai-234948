import React from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import StemMascot from './StemMascot';
import { cn } from '../../constants/stemConstants';

/**
 * Thẻ Trạng thái Trống có Linh vật Gấu trúc Pando (STEM-EduAI V8.0-C).
 * Dùng chung cho mọi màn hình chưa có dữ liệu hoặc đã hoàn thành sạch nhiệm vụ.
 */
export default function EmptyStateCard({
  mood = 'thinking',
  title,
  description,
  actionLabel = '',
  actionTo = '',
  onAction = null,
  secondaryActionLabel = '',
  onSecondaryAction = null,
  compact = false,
  className = '',
}) {
  return (
    <div
      className={cn(
        'card-tactile text-center flex flex-col items-center justify-center',
        compact ? 'p-5 space-y-2.5' : 'p-7 sm:p-9 space-y-3.5',
        className
      )}
    >
      <StemMascot size={compact ? 'sm' : 'md'} mood={mood} />

      <div className="space-y-1.5 max-w-md">
        <h3
          className={cn(
            'font-heading font-bold text-ink',
            compact ? 'text-[15px]' : 'text-[18px]'
          )}
        >
          {title}
        </h3>
        {description && (
          <p className={cn('text-ink-secondary leading-relaxed', compact ? 'text-[12.5px]' : 'text-[13.5px]')}>
            {description}
          </p>
        )}
      </div>

      {(actionLabel || secondaryActionLabel) && (
        <div className="pt-1 flex flex-wrap items-center justify-center gap-2.5">
          {actionLabel && actionTo && (
            <Link
              to={actionTo}
              className="btn-tactile-primary inline-flex items-center gap-2 px-4 py-2 rounded-[12px] border-2 text-[13px] font-heading font-extrabold"
            >
              <span>{actionLabel}</span>
              <ArrowRight size={15} strokeWidth={2.2} aria-hidden="true" />
            </Link>
          )}
          {actionLabel && !actionTo && typeof onAction === 'function' && (
            <button
              type="button"
              onClick={onAction}
              className="btn-tactile-primary inline-flex items-center gap-2 px-4 py-2 rounded-[12px] border-2 text-[13px] font-heading font-extrabold cursor-pointer"
            >
              <span>{actionLabel}</span>
              <ArrowRight size={15} strokeWidth={2.2} aria-hidden="true" />
            </button>
          )}
          {secondaryActionLabel && typeof onSecondaryAction === 'function' && (
            <button
              type="button"
              onClick={onSecondaryAction}
              className="btn-tactile-secondary inline-flex items-center gap-2 px-4 py-2 rounded-[12px] border-2 text-[13px] font-heading font-extrabold cursor-pointer"
            >
              <span>{secondaryActionLabel}</span>
            </button>
          )}
        </div>
      )}
    </div>
  );
}
