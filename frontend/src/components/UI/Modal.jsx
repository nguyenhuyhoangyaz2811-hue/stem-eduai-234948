import React, { useEffect, useRef } from 'react';
import { X } from 'lucide-react';

export default function Modal({ open, title, ariaLabel, onClose, children, maxWidth = 'max-w-lg' }) {
  const closeBtnRef = useRef(null);

  useEffect(() => {
    if (!open) return undefined;
    const prevFocus = document.activeElement;
    closeBtnRef.current?.focus();
    const handleKey = (e) => {
      if (e.key === 'Escape') onClose?.();
    };
    window.addEventListener('keydown', handleKey);
    return () => {
      window.removeEventListener('keydown', handleKey);
      if (prevFocus && typeof prevFocus.focus === 'function') {
        prevFocus.focus();
      }
    };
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
        className={`modal-enter w-full ${maxWidth} max-h-[calc(100vh-1.5rem)] flex flex-col bg-surface border-2 border-borderline rounded-[14px] shadow-xl overflow-hidden`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between px-4 py-3 border-b-2 border-borderline bg-subtle shrink-0">
          <h3 className="font-heading text-[15px] font-extrabold text-primary">{title}</h3>
          <button
            ref={closeBtnRef}
            type="button"
            onClick={onClose}
            aria-label="Đóng hộp thoại"
            className="p-1.5 rounded-lg text-ink-secondary hover:text-ink hover:bg-surface cursor-pointer transition duration-150"
          >
            <X size={16} strokeWidth={2} aria-hidden="true" />
          </button>
        </div>
        <div className="p-4 text-ink overflow-y-auto">{children}</div>
      </div>
    </div>
  );
}
