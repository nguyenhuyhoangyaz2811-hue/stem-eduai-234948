import React from 'react';
import StemMascot from './StemMascot';

const TONE_BOX = {
  primary:
    'bg-primary-solid text-white border-primary-lip shadow-[0_3px_0_0_var(--color-primary-lip)]',
  accent:
    'bg-accent-solid text-white border-accent-lip shadow-[0_3px_0_0_var(--color-accent-lip)]',
  success:
    'bg-emerald-500 text-white border-emerald-700 shadow-[0_3px_0_0_#047857]',
  amber:
    'bg-amber-400 text-[#1A1D26] border-amber-700 shadow-[0_3px_0_0_#B45309]',
  rose:
    'bg-rose-600 text-white border-rose-800 shadow-[0_3px_0_0_#9F1239]',
};

/**
 * Đầu trang thống nhất cho toàn bộ ứng dụng theo phong cách Tactile Playful Craft V7.1.
 */
export default function PlayfulPageBanner({
  icon: IconComp,
  tone = 'primary',
  badge = '',
  title,
  subtitle = '',
  actions = null,
  mascotMood = '',
  className = '',
}) {
  const boxCls = TONE_BOX[tone] || TONE_BOX.primary;

  return (
    <section
      className={`card-paper p-4 sm:p-5 flex flex-wrap items-center justify-between gap-4 ${className}`}
    >
      <div className="flex items-center gap-3.5 min-w-0 flex-1">
        {IconComp && (
          <div
            className={`w-11 h-11 rounded-[12px] border-2 flex items-center justify-center shrink-0 ${boxCls}`}
          >
            <IconComp size={21} strokeWidth={2.1} aria-hidden="true" />
          </div>
        )}
        <div className="min-w-0 space-y-0.5">
          {badge && (
            <span className="inline-block text-[11px] font-heading font-extrabold uppercase tracking-wider text-primary">
              {badge}
            </span>
          )}
          <h2 className="font-heading text-[20px] md:text-[22px] font-extrabold text-ink leading-tight">
            {title}
          </h2>
          {subtitle && (
            <p className="text-[13.5px] text-ink-secondary leading-snug">{subtitle}</p>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center gap-2.5 shrink-0">
        {mascotMood && (
          <div className="hidden lg:flex">
            <StemMascot size="sm" mood={mascotMood} />
          </div>
        )}
        {actions}
      </div>
    </section>
  );
}
