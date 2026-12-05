import React, { useEffect, useMemo, useRef, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  BookOpen,
  ClipboardCheck,
  Code2,
  FileText,
  FlaskConical,
  Languages,
  Layers,
  Search,
  X,
} from 'lucide-react';
import api from '../../services/api';
import { SUBJECT_META } from '../../constants/stemConstants';
import EmptyStateCard from './EmptyStateCard';
import { Skeleton } from './Skeleton';

const EMPTY_RESULTS = {
  lessons: [],
  topics: [],
  quizzes: [],
  simulations: [],
  coding: [],
  english: [],
  documents: [],
};

const MODULE_BADGES = {
  CODING: 'bg-success-soft text-success border-emerald-400/60 dark:border-emerald-600/60',
  ENGLISH: 'bg-accent-soft text-accent border-orange-400/60 dark:border-orange-500/60',
  DOCS: 'bg-amberbrand-soft text-ai border-amber-400/60 dark:border-amber-500/60',
};

export default function CommandSearchModal({ open, onClose }) {
  const navigate = useNavigate();
  const inputRef = useRef(null);
  const [query, setQuery] = useState('');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(EMPTY_RESULTS);
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    if (open) {
      window.setTimeout(() => inputRef.current?.focus(), 30);
    } else {
      setQuery('');
      setResults(EMPTY_RESULTS);
      setActiveIndex(0);
    }
  }, [open]);

  useEffect(() => {
    if (!open) return undefined;
    const trimmed = query.trim();
    if (!trimmed) {
      setResults(EMPTY_RESULTS);
      setLoading(false);
      return undefined;
    }
    setLoading(true);
    const timer = window.setTimeout(async () => {
      try {
        const { data } = await api.get('/search', { params: { q: trimmed } });
        setResults({ ...EMPTY_RESULTS, ...(data || {}) });
        setActiveIndex(0);
      } catch {
        setResults(EMPTY_RESULTS);
      } finally {
        setLoading(false);
      }
    }, 180);
    return () => window.clearTimeout(timer);
  }, [query, open]);

  const groupedSections = useMemo(() => {
    const sections = [];

    const lessons = (results.lessons || []).map((l) => ({
      key: `lesson-${l.lesson_id}`,
      group: 'Bài học 5E',
      title: l.title,
      meta: `Khối ${l.grade_level}`,
      badgeLabel: l.subject_code,
      badgeCls: (SUBJECT_META[l.subject_code] || SUBJECT_META.SCI).badgeClass,
      path: `/lessons/${l.lesson_id}`,
      Icon: BookOpen,
    }));
    if (lessons.length) sections.push({ id: 'lessons', label: 'Bài học STEM 5E', items: lessons });

    const sims = (results.simulations || []).map((s) => ({
      key: `sim-${s.sim_id}`,
      group: 'Phòng Lab Canvas',
      title: s.title,
      meta: s.sim_type,
      badgeLabel: s.subject_code,
      badgeCls: (SUBJECT_META[s.subject_code] || SUBJECT_META.SCI).badgeClass,
      path: `/simulations/${s.sim_id}`,
      Icon: FlaskConical,
    }));
    if (sims.length) sections.push({ id: 'simulations', label: '20 Phòng Thí nghiệm Ảo', items: sims });

    const quizzes = (results.quizzes || []).map((q) => ({
      key: `quiz-${q.quiz_id}`,
      group: 'Đề kiểm tra 2025',
      title: q.title,
      meta: `${q.time_limit_min} phút`,
      badgeLabel: q.subject_code,
      badgeCls: (SUBJECT_META[q.subject_code] || SUBJECT_META.SCI).badgeClass,
      path: `/quizzes/${q.quiz_id}/result-ai`,
      Icon: ClipboardCheck,
    }));
    if (quizzes.length) sections.push({ id: 'quizzes', label: 'Đề kiểm tra & Luyện đề', items: quizzes });

    const coding = (results.coding || []).map((c) => ({
      key: `coding-${c.lesson_id}`,
      group: 'Học Lập trình',
      title: c.title,
      meta: `${c.track_name} · ${c.level_code}`,
      badgeLabel: c.track_name,
      badgeCls: MODULE_BADGES.CODING,
      path: `/coding/lessons/${c.slug}`,
      Icon: Code2,
    }));
    if (coding.length) sections.push({ id: 'coding', label: 'Học Lập trình (Coding Academy)', items: coding });

    const english = (results.english || []).map((e) => ({
      key: `english-${e.lesson_id}`,
      group: 'Tiếng Anh',
      title: e.title,
      meta: `${e.track_name} · CEFR ${e.cefr_level}`,
      badgeLabel: e.cert_code || (e.grade_number ? `Lớp ${e.grade_number}` : e.cefr_level),
      badgeCls: MODULE_BADGES.ENGLISH,
      path: `/english/lessons/${e.slug}`,
      Icon: Languages,
    }));
    if (english.length) sections.push({ id: 'english', label: 'Tiếng Anh & Chứng chỉ', items: english });

    const documents = (results.documents || []).map((d) => ({
      key: `doc-${d.doc_id}`,
      group: 'Tài liệu AI của tôi',
      title: d.filename,
      meta: `${d.file_type} · ${d.subject_tag || 'Tài liệu cá nhân'} · ${d.word_count} từ`,
      badgeLabel: d.file_type,
      badgeCls: MODULE_BADGES.DOCS,
      path: '/documents',
      Icon: FileText,
    }));
    if (documents.length) sections.push({ id: 'documents', label: 'Tài liệu AI Cá nhân', items: documents });

    const topics = (results.topics || []).map((t) => ({
      key: `topic-${t.topic_id}`,
      group: 'Chủ đề chương trình',
      title: t.title,
      meta: `Khối ${t.grade_level}`,
      badgeLabel: t.subject_code,
      badgeCls: (SUBJECT_META[t.subject_code] || SUBJECT_META.SCI).badgeClass,
      path: `/curriculum?subject_id=${t.subject_id}`,
      Icon: Layers,
    }));
    if (topics.length) sections.push({ id: 'topics', label: 'Chủ đề GDPT 2018', items: topics });

    return sections;
  }, [results]);

  const flatItems = useMemo(
    () => groupedSections.flatMap((sec) => sec.items),
    [groupedSections]
  );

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

  let runningIndex = -1;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Tìm kiếm toàn cục 6 phân hệ STEM-EduAI"
      className="no-print fixed inset-0 z-50 flex items-start justify-center pt-14 px-4 bg-black/60"
      onClick={onClose}
    >
      <div
        className="w-full max-w-2xl bg-surface border-2 border-borderline border-b-4 border-b-borderstrong rounded-[16px] shadow-xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
        onKeyDown={handleKeyDown}
      >
        <div className="flex items-center gap-2.5 px-4 py-3 border-b border-borderline bg-subtle/60 focus-within:ring-2 focus-within:ring-inset focus-within:ring-primary/60">
          <Search size={18} strokeWidth={2} className="text-primary shrink-0" aria-hidden="true" />
          <input
            ref={inputRef}
            aria-label="Tìm nhanh xuyên suốt Bài 5E, Phòng Lab, Đề thi, Lập trình, Tiếng Anh & Tài liệu cá nhân"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Tìm xuyên 6 phân hệ: Bài 5E, Phòng Lab, Đề thi, Python/C++, IELTS, Tài liệu AI..."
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
            <X size={16} strokeWidth={2} aria-hidden="true" />
          </button>
        </div>

        <div className="max-h-[420px] overflow-y-auto p-2.5">
          {!query.trim() ? (
            <div className="px-3 py-6 text-center space-y-2">
              <p className="text-[13px] font-semibold text-ink-secondary">
                Tìm kiếm xuyên suốt 6 phân hệ: Bài 5E · 20 Phòng Lab · Đề 2025 · Lập trình · Tiếng Anh · Tài liệu AI
              </p>
              <p className="text-[12px] text-ink-muted">
                Thử gõ &ldquo;định luật Ôm&rdquo;, &ldquo;con trỏ&rdquo;, &ldquo;IELTS&rdquo;, &ldquo;LiDAR&rdquo; • Dùng phím ↑ / ↓ và Enter để mở ngay
              </p>
            </div>
          ) : loading ? (
            <div className="p-2 space-y-2">
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
              <Skeleton className="h-10 w-full" />
            </div>
          ) : flatItems.length === 0 ? (
            <div className="p-2">
              <EmptyStateCard
                compact
                mood="thinking"
                title={`Không tìm thấy kết quả cho "${query.trim()}"`}
                description="Thử từ khóa ngắn hơn như tên định luật, con trỏ, IELTS hoặc mở toàn bộ danh mục học liệu."
                actionLabel="Xem toàn bộ Danh mục Học liệu STEM"
                onAction={() => {
                  onClose?.();
                  navigate('/curriculum');
                }}
              />
            </div>
          ) : (
            <div className="space-y-3">
              {groupedSections.map((section) => (
                <div key={section.id} className="space-y-1">
                  <p className="px-2.5 pt-1 text-[10.5px] font-heading font-extrabold uppercase tracking-wider text-ink-muted">
                    {section.label} ({section.items.length})
                  </p>
                  <ul className="space-y-1">
                    {section.items.map((item) => {
                      runningIndex += 1;
                      const idx = runningIndex;
                      const IconComp = item.Icon;
                      const isActive = idx === activeIndex;
                      return (
                        <li key={item.key}>
                          <button
                            type="button"
                            onClick={() => selectItem(item)}
                            onMouseEnter={() => setActiveIndex(idx)}
                            className={`w-full flex items-center justify-between gap-3 px-3 py-2 rounded-[10px] text-left cursor-pointer transition duration-150 ${
                              isActive
                                ? 'bg-primary-soft text-primary border border-primary/40'
                                : 'hover:bg-subtle text-ink border border-transparent'
                            }`}
                          >
                            <div className="flex items-center gap-2.5 min-w-0">
                              <IconComp size={16} strokeWidth={1.9} className="text-primary shrink-0" />
                              <div className="min-w-0">
                                <p className="text-[13px] font-semibold truncate">{item.title}</p>
                                <p className="text-[11px] text-ink-muted truncate">
                                  {item.group} • {item.meta}
                                </p>
                              </div>
                            </div>
                            <span
                              className={`shrink-0 text-[10.5px] font-heading font-bold px-2 py-0.5 rounded-full border ${item.badgeCls}`}
                            >
                              {item.badgeLabel}
                            </span>
                          </button>
                        </li>
                      );
                    })}
                  </ul>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
