import React, { useMemo, useState } from 'react';
import { AlertCircle, Check, GraduationCap, Loader2, BookOpen } from 'lucide-react';
import Modal from './Modal';
import { useToast } from './Toast';
import { useAuth } from '../../context/AuthContext';
import {
  GRADE_GROUPS,
  TEXTBOOKS,
  cn,
  getEducationLevel,
  getStoredTextbook,
  getTextbookName,
} from '../../constants/stemConstants';

function extractErrorMessage(err) {
  const detail = err?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  if (Array.isArray(detail) && detail.length > 0) {
    return 'Giá trị chọn không hợp lệ. Vui lòng chọn lại khối lớp từ 6 đến 12 và một trong 3 bộ SGK.';
  }
  if (!err?.response) return 'Không kết nối được máy chủ. Lớp học hiện tại của em được giữ nguyên, vui lòng thử lại.';
  return 'Chưa lưu được thay đổi. Vui lòng thử lại sau ít giây.';
}

/** Mô tả ngắn hệ thống sẽ ưu tiên học liệu nào sau khi lưu */
function buildPreview(grade, textbook) {
  const level = getEducationLevel(grade);
  const textbookName = getTextbookName(textbook);
  if (level === 'THCS') {
    return `Ưu tiên bài 5E, phòng Lab và đề kiểm tra Khối ${grade} (THCS): môn tích hợp KHTN cùng Toán, Tin học, Công nghệ, đối chiếu bài theo SGK ${textbookName}.`;
  }
  return `Ưu tiên bài 5E, phòng Lab và đề chuẩn 2025 Khối ${grade} (THPT): Vật lý, Hóa học, Sinh học, Toán, Tin học, Công nghệ, đối chiếu bài theo SGK ${textbookName}.`;
}

function GradeProfileForm({ onClose }) {
  const { user, updateUserProfile } = useAuth();
  const toast = useToast();

  const initialGrade = Number(user?.grade_level) || 10;
  const initialTextbook = user?.preferred_textbook || getStoredTextbook();

  const [grade, setGrade] = useState(initialGrade);
  const [textbook, setTextbook] = useState(initialTextbook);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState('');

  const preview = useMemo(() => buildPreview(grade, textbook), [grade, textbook]);
  const changed = grade !== initialGrade || textbook !== initialTextbook;

  const handleSave = async () => {
    // Không thay đổi gì thì đóng gọn, không gọi API thừa
    if (!changed) {
      onClose();
      return;
    }
    setSaving(true);
    setError('');
    try {
      const patch = {};
      if (grade !== initialGrade) patch.grade_level = grade;
      if (textbook !== initialTextbook) patch.preferred_textbook = textbook;
      const saved = await updateUserProfile(patch);
      toast.success(
        `Đã chuyển sang Lớp ${saved.grade_level} • ${saved.education_level} — SGK ${getTextbookName(saved.preferred_textbook)}.`
      );
      onClose();
    } catch (err) {
      setError(extractErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <div className="space-y-5">
      <p className="text-[13px] text-ink-secondary leading-relaxed">
        Chọn đúng lớp và bộ sách em đang học trên trường. Góc học tập, Kho bài học 5E, Lộ trình kỹ năng và Phòng thí
        nghiệm sẽ đổi theo ngay, không cần tải lại trang.
      </p>

      {GRADE_GROUPS.map((group) => (
        <fieldset key={group.id} className="space-y-2">
          <legend className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5 w-full">
            <span className="font-heading text-[13.5px] font-bold text-ink">{group.label}</span>
            <span className="text-[12px] font-medium text-ink-muted tabular-nums">{group.range}</span>
          </legend>
          <p className="text-[12px] text-ink-secondary leading-snug">{group.description}</p>
          <div className={cn('grid gap-2', group.grades.length === 4 ? 'grid-cols-4' : 'grid-cols-3')}>
            {group.grades.map((g) => {
              const active = grade === g;
              return (
                <button
                  key={g}
                  type="button"
                  aria-pressed={active}
                  disabled={saving}
                  onClick={() => setGrade(g)}
                  className={cn(
                    'relative flex items-center justify-center gap-1 px-2 py-3 rounded-[10px] border text-[13.5px] font-semibold tabular-nums transition duration-150 ease-out disabled:opacity-60 disabled:cursor-not-allowed',
                    active
                      ? 'border-primary bg-primary-soft text-primary'
                      : 'border-borderline bg-surface text-ink hover:border-primary/50 hover:bg-subtle'
                  )}
                >
                  {active && <Check size={14} strokeWidth={2.25} aria-hidden="true" />}
                  <span>Lớp {g}</span>
                </button>
              );
            })}
          </div>
        </fieldset>
      ))}

      <fieldset className="space-y-2">
        <legend className="font-heading text-[13.5px] font-bold text-ink">Bộ sách giáo khoa</legend>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
          {TEXTBOOKS.map((tb) => {
            const active = textbook === tb.code;
            return (
              <button
                key={tb.code}
                type="button"
                aria-pressed={active}
                disabled={saving}
                onClick={() => setTextbook(tb.code)}
                className={cn(
                  'text-left px-3 py-2.5 rounded-[10px] border transition duration-150 ease-out disabled:opacity-60 disabled:cursor-not-allowed',
                  active
                    ? 'border-primary bg-primary-soft'
                    : 'border-borderline bg-surface hover:border-primary/50 hover:bg-subtle'
                )}
              >
                <span
                  className={cn(
                    'flex items-center justify-between gap-1 text-[12px] font-bold tabular-nums',
                    active ? 'text-primary' : 'text-ink-muted'
                  )}
                >
                  {tb.shortLabel}
                  {active && <Check size={13} strokeWidth={2.25} aria-hidden="true" />}
                </span>
                <span className="block text-[12.5px] font-semibold text-ink leading-snug mt-0.5">{tb.name}</span>
              </button>
            );
          })}
        </div>
      </fieldset>

      <div className="flex items-start gap-2.5 px-3 py-2.5 rounded-[10px] bg-subtle border border-bordersubtle">
        <BookOpen size={16} strokeWidth={1.75} className="text-primary shrink-0 mt-0.5" aria-hidden="true" />
        <p className="text-[12.5px] text-ink-secondary leading-relaxed">
          <span className="font-semibold text-ink">Sau khi lưu: </span>
          {preview}
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2 px-3 py-2.5 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 text-[12.5px] font-medium text-danger"
        >
          <AlertCircle size={15} strokeWidth={1.75} className="shrink-0 mt-0.5" aria-hidden="true" />
          <span>{error}</span>
        </div>
      )}

      <div className="flex items-center justify-end gap-2 pt-1">
        <button
          type="button"
          onClick={onClose}
          disabled={saving}
          className="px-3.5 py-2 rounded-[10px] border border-borderline bg-surface hover:bg-subtle text-[13px] font-semibold text-ink transition duration-150 disabled:opacity-60"
        >
          Hủy
        </button>
        <button
          type="button"
          onClick={handleSave}
          disabled={saving}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold transition duration-150 disabled:opacity-70 disabled:cursor-not-allowed"
        >
          {saving && <Loader2 size={15} strokeWidth={2} className="animate-spin" aria-hidden="true" />}
          <span>{saving ? 'Đang lưu...' : 'Lưu thay đổi'}</span>
        </button>
      </div>
    </div>
  );
}

export default function GradeProfileModal({ open, onClose }) {
  return (
    <Modal
      open={open}
      onClose={onClose}
      maxWidth="max-w-xl"
      title={
        <span className="inline-flex items-center gap-2">
          <GraduationCap size={17} strokeWidth={1.75} aria-hidden="true" />
          <span>Đổi khối lớp &amp; Bộ SGK</span>
        </span>
      }
    >
      <GradeProfileForm onClose={onClose} />
    </Modal>
  );
}
