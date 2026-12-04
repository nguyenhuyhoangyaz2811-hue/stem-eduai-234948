import React, { createContext, useCallback, useContext, useState } from 'react';
import { AlertCircle, CheckCircle2, Info, X } from 'lucide-react';
import { TOAST_DURATION_MS } from '../../constants/stemConstants';

const ToastContext = createContext(null);

const VARIANT_STYLES = {
  success: {
    box: 'border-emerald-300 dark:border-emerald-700/80 bg-surface text-ink',
    iconCls: 'text-success',
    Icon: CheckCircle2,
  },
  error: {
    box: 'border-red-300 dark:border-red-700/80 bg-surface text-ink',
    iconCls: 'text-danger',
    Icon: AlertCircle,
  },
  info: {
    box: 'border-sky-300 dark:border-sky-700/80 bg-surface text-ink',
    iconCls: 'text-primary',
    Icon: Info,
  },
};

export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);

  const dismiss = useCallback((id) => {
    setToasts((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const showToast = useCallback(
    (message, variant = 'success') => {
      if (!message) return;
      const id = `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
      setToasts((prev) => [...prev.slice(-3), { id, message, variant }]);
      window.setTimeout(() => dismiss(id), TOAST_DURATION_MS);
    },
    [dismiss]
  );

  const success = useCallback((msg) => showToast(msg, 'success'), [showToast]);
  const error = useCallback((msg) => showToast(msg, 'error'), [showToast]);
  const info = useCallback((msg) => showToast(msg, 'info'), [showToast]);

  return (
    <ToastContext.Provider value={{ showToast, success, error, info }}>
      {children}
      <div
        aria-live="polite"
        className="no-print fixed bottom-4 right-4 z-50 flex flex-col gap-2 max-w-sm w-[calc(100vw-2rem)] pointer-events-none"
      >
        {toasts.map((item) => {
          const cfg = VARIANT_STYLES[item.variant] || VARIANT_STYLES.info;
          const IconComp = cfg.Icon;
          return (
            <div
              key={item.id}
              role="status"
              className={`pointer-events-auto flex items-start gap-2.5 px-3.5 py-2.5 rounded-lg border shadow-xl transition duration-150 ease-out ${cfg.box}`}
            >
              <IconComp size={18} strokeWidth={1.75} className={`shrink-0 mt-0.5 ${cfg.iconCls}`} />
              <p className="text-[13px] leading-snug font-medium flex-1">{item.message}</p>
              <button
                type="button"
                onClick={() => dismiss(item.id)}
                aria-label="Đóng thông báo"
                className="text-ink-muted hover:text-ink hover:bg-subtle p-0.5 rounded-lg transition duration-150"
              >
                <X size={16} strokeWidth={1.75} />
              </button>
            </div>
          );
        })}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast() {
  const ctx = useContext(ToastContext);
  if (!ctx) {
    return { showToast: () => {}, success: () => {}, error: () => {}, info: () => {} };
  }
  return ctx;
}
