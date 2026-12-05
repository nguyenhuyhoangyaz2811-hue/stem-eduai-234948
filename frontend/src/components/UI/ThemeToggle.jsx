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
        'inline-flex items-center gap-1.5 p-1.5 sm:px-2.5 sm:py-1.5 rounded-[10px] border-2 border-borderline bg-subtle/70 hover:bg-subtle text-[12px] font-medium text-ink-secondary hover:text-ink cursor-pointer transition duration-150 ease-out',
        className
      )}
    >
      {isDark ? (
        <Sun size={15} strokeWidth={2} className="text-[#FBBF24] shrink-0" aria-hidden="true" />
      ) : (
        <Moon size={15} strokeWidth={2} className="text-primary shrink-0" aria-hidden="true" />
      )}
      {showLabel && <span className="hidden sm:inline">{label}</span>}
    </button>
  );
}
