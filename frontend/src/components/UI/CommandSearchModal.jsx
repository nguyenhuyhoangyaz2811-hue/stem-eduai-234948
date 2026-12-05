import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { BookOpen, ClipboardCheck, FlaskConical, Layers, Search, X } from 'lucide-react';
import api from '../../services/api';
import { SUBJECT_META } from '../../constants/stemConstants';
import { Skeleton } from './Skeleton';

export default function CommandSearchModal({ open, onClose }) {
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState({ lessons: [], topics: [], quizzes: [], simulations: [] });
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    if (open) {
      window.setTimeout(() => inputRef.current?.focus(), 30);
    } else {
      setQuery('');
      setResults({ lessons: [], topics: [], quizzes: [], simulations: [] });
      setActiveIndex(0);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const trimmed = query.trim();
    if (!trimmed) {
      setResults({ lessons: [], topics: [], quizzes: [], simulations: [] });
      setLoading(false);
      return undefined;
    }
    setLoading(true);
    const timer = window.setTimeout(async () => {
      try {
        const { data } = await api.get('/search', { params: { q: trimmed } });
        setResults(data);
        setActiveIndex(0);
      } catch {
        setResults({ lessons: [], topics: [], quizzes: [], simulations: [] });
      } finally {
        setLoading(false);
      }
    }, 180);
    return () => window.clearTimeout(timer);
  }, [query, open]);

  const flatItems = useMemo(() => {
    const items = [];
    (results.lessons || []).forEach((l) =>
      items.push({
        key: `lesson-${l.lesson_id}`,
        group: 'Bài học lý thuyết',
        title: l.title,
        meta: `Khối ${l.grade_level}`,
        subjectCode: l.subject_code,
        path: `/lessons/${l.lesson_id}`,
        Icon: BookOpen,
      })
    );
    (results.simulations || []).forEach((s) =>
      items.push({
        key: `sim-${s.sim_id}`,
        group: 'Phòng mô phỏng Canvas',
        title: s.title,
        meta: s.sim_type,
        subjectCode: s.subject_code,
        path: `/simulations/${s.sim_id}`,
        Icon: FlaskConical,
      })
    );
    (results.quizzes || []).forEach((q) =>
      items.push({
        key: `quiz-${q.quiz_id}`,
        group: 'Đề luyện tập & kiểm tra',
        title: q.title,
        meta: `${q.time_limit_min} phút`,
        subjectCode: q.subject_code,
        path: `/quizzes/${q.quiz_id}/result-ai`,
        Icon: ClipboardCheck,
      })
    );
    (results.topics || []).forEach((t) =>
      items.push({
        key: `topic-${t.topic_id}`,
        group: 'Chủ đề chương trình',
        title: t.title,
        meta: `Khối ${t.grade_level}`,
        subjectCode: t.subject_code,
        path: `/curriculum?subject_id=${t.subject_id}`,
        Icon: Layers,
      })
    );
    return items;
  }, [results]);

  const selectItem = (item) => {
    if (!item) return;
    onClose?.();
    navigate(item.path);
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Escape') {
      onClose?.();
    } else if (e.key === 'ArrowDown' && flatItems.length > 0) {
      e.preventDefault();
      setActiveIndex((prev) => (prev + 1) % flatItems.length);
    } else if (e.key === 'ArrowUp' && flatItems.length > 0) {
      e.preventDefault();
      setActiveIndex((prev) => (prev - 1 + flatItems.length) % flatItems.length);
    } else if (e.key === 'Enter' && flatItems[activeIndex]) {
      e.preventDefault();
      selectItem(flatItems[activeIndex]);
    }
  };

  if (!open) return null;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Tìm kiếm nhanh học liệu STEM"
      className="no-print fixed inset-0 z-50 flex items-start justify-center pt-16 px-4 bg-black/60"
      onClick={onClose}
    >
      <div
        className="w-full max-w-xl bg-surface border border-borderline rounded-lg shadow-xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={handleKeyDown}
      >
        <div className="flex items-center gap-2.5 px-3.5 py-2.5 border-b border-borderline bg-subtle/60 focus-within:ring-2 focus-within:ring-inset focus-within:ring-primary/60">
          <Search size={18} strokeWidth={1.75} className="text-ink-muted shrink-0" aria-hidden="true" />
          <input
            ref={inputRef}
            aria-label="Tìm nhanh bài học, chủ đề, đề kiểm tra, phòng mô phỏng"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Tìm nhanh bài học, chủ đề, đề kiểm tra, phòng mô phỏng..."
            className="flex-1 bg-transparent text-[14px] text-ink placeholder:text-ink-muted focus:outline-none"
          />
          <kbd className="hidden sm:inline-block px-1.5 py-0.5 text-[10px] font-mono rounded bg-surface border border-borderline text-ink-muted">
            ESC
          </kbd>
          <button
            type="button"
            onClick={onClose}
            aria-label="Đóng tìm kiếm"
            className="p-1 rounded-lg text-ink-muted hover:text-ink hover:bg-subtle cursor-pointer transition duration-150"
          >
            <X size={16} strokeWidth={1.75} aria-hidden="true" />
          </button>
        </div>

        <div className="max-h-96 overflow-y-auto p-2">
          {!query.trim() ? (
            <div className="px-3 py-6 text-center space-y-1">
              <p className="text-[13px] font-medium text-ink-secondary">
                Nhập từ khóa như &ldquo;ném xiên&rdquo;, &ldquo;Parabol&rdquo;, &ldquo;nhị phân&rdquo;, &ldquo;Ohm&rdquo;
              </p>
              <p className="text-[12px] text-ink-muted">
                Dùng phím mũi tên lên/xuống để di chuyển và Enter để mở ngay
              </p>
            </div>
          ) : loading ? (
            <div className="p-2 space-y-2">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : flatItems.length === 0 ? (
            <div className="px-3 py-6 text-center space-y-2">
              <p className="text-[13px] font-medium text-ink-secondary">
                Không tìm thấy học liệu khớp với từ khóa &ldquo;{query.trim()}&rdquo;
              </p>
              <button
                type="button"
                onClick={() => {
                  onClose?.();
                  navigate('/curriculum');
                }}
                className="inline-flex items-center gap-1.5 text-[12px] font-semibold text-accent hover:underline"
              >
                Xem toàn bộ Danh mục Học liệu STEM
              </button>
            </div>
          ) : (
            <ul className="space-y-1">
              {flatItems.map((item, idx) => {
                const IconComp = item.Icon;
                const subMeta = SUBJECT_META[item.subjectCode] || SUBJECT_META.SCI;
                const isActive = idx === activeIndex;
                return (
                  <li key={item.key}>
                    <button
                      type="button"
                      onClick={() => selectItem(item)}
                      onMouseEnter={() => setActiveIndex(idx)}
                      className={`w-full flex items-center justify-between gap-3 px-3 py-2 rounded-lg text-left transition duration-150 ${
                        isActive ? 'bg-accent-soft text-primary' : 'hover:bg-subtle text-ink'
                      }`}
                    >
                      <div className="flex items-center gap-2.5 min-w-0">
                        <IconComp size={16} strokeWidth={1.75} className="text-primary shrink-0" />
                        <div className="min-w-0">
                          <p className="text-[13px] font-medium truncate">{item.title}</p>
                          <p className="text-[11px] text-ink-muted">
                            {item.group} • {item.meta}
                          </p>
                        </div>
                      </div>
                      <span
                        className={`shrink-0 text-[11px] font-semibold px-2 py-0.5 rounded-full border ${subMeta.badgeClass}`}
                      >
                        {item.subjectCode}
                      </span>
                    </button>
                  </li>
                );
              })}
            </ul>
          )}
        </div>
      </div>
    </div>
  );
}
