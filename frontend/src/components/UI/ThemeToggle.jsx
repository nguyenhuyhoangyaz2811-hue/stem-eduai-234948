import React from 'react';
import { Moon, Sun } from 'lucide-react';
import { useTheme } from '../../context/ThemeContext';
import { cn } from '../../constants/stemConstants';

export default function ThemeToggle({ showLabel = true, className }) {
  const { isDark, toggleTheme } = useTheme();
  const label = isDark ? 'Nền sáng' : 'Nền tối';

  return (
    <button
      type="button"
      onClick={toggleTheme}
      aria-label={`Chuyển sang ${label} (Alt + T)`}
      title={`Chuyển sang ${label} (Phím tắt Alt + T)`}
      className={cn(
        'inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-medium text-ink-secondary hover:text-ink transition duration-150 ease-out',
        className
      )}
    >
      {isDark ? (
        <Sun size={15} strokeWidth={1.75} className="text-[#FBBF24] shrink-0" />
      ) : (
        <Moon size={15} strokeWidth={1.75} className="text-primary shrink-0" />
      )}
      {showLabel && <span className="hidden sm:inline">{label}</span>}
    </button>
  );
}
