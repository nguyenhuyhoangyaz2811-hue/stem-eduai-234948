import React, { useEffect } from 'react';
import { X } from 'lucide-react';

export default function Modal({ open, title, ariaLabel, onClose, children, maxWidth = 'max-w-lg' }) {
  useEffect(() => {
    if (!open) return undefined;
    const handleKey = (e) => {
      if (e.key === 'Escape') onClose?.();
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={ariaLabel || (typeof title === 'string' ? title : 'Hộp thoại')}
      className="no-print fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-4 bg-black/60"
      onClick={onClose}
    >
      <div
        className={`modal-enter w-full ${maxWidth} max-h-[calc(100vh-1.5rem)] flex flex-col bg-surface border border-borderline rounded-[10px] shadow-xl overflow-hidden`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-4 py-3 border-b border-borderline bg-subtle shrink-0">
          <h3 className="font-heading text-[15px] font-semibold text-primary">{title}</h3>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng hộp thoại"
            className="p-1 rounded-lg text-ink-secondary hover:text-ink hover:bg-surface transition duration-150"
          >
            <X size={16} strokeWidth={1.75} />
          </button>
        </div>
        <div className="p-4 text-ink overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}
