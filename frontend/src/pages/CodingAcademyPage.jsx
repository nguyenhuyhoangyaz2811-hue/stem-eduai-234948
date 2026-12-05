import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Braces,
  CheckCircle2,
  Clock,
  Code2,
  Coffee,
  Cpu,
  Layout,
  Play,
  RefreshCw,
  Search,
  Terminal,
} from 'lucide-react';
import AppShell from '../components/Layout/AppShell';
import PlayfulPageBanner from '../components/UI/PlayfulPageBanner';
import { CardSkeleton } from '../components/UI/Skeleton';
import api from '../services/api';

const TRACK_ICONS = {
  python: Terminal,
  c: Cpu,
  cpp: Braces,
  java: Coffee,
  html_css: Layout,
};

const LEVEL_FILTERS = [
  { code: '', label: 'Tất cả cấp độ', hint: 'Lộ trình đầy đủ' },
  { code: 'PRIMARY', label: 'Tiểu học', hint: 'Chặng 1 • Nhập môn' },
  { code: 'MIDDLE', label: 'THCS', hint: 'Chặng 2 • Nền tảng' },
  { code: 'HIGH', label: 'THPT', hint: 'Chặng 3 • Thuật toán' },
  { code: 'UNIVERSITY', label: 'Đại học', hint: 'Chặng 4 • Chuyên sâu' },
];

const LEVEL_BADGE_CLS = {
  PRIMARY:
    'bg-emerald-50 text-emerald-700 border-emerald-200 dark:bg-emerald-500/15 dark:text-emerald-300 dark:border-emerald-500/30',
  MIDDLE:
    'bg-sky-50 text-sky-700 border-sky-200 dark:bg-sky-500/15 dark:text-sky-300 dark:border-sky-500/30',
  HIGH:
    'bg-blue-50 text-blue-700 border-blue-200 dark:bg-blue-500/15 dark:text-blue-300 dark:border-blue-500/30',
  UNIVERSITY:
    'bg-orange-50 text-orange-700 border-orange-200 dark:bg-orange-500/15 dark:text-orange-300 dark:border-orange-500/30',
};

const STATUS_META = {
  COMPLETED: {
    label: 'Đã hoàn thành',
    cls: 'bg-success-soft text-success border-emerald-300 dark:border-emerald-700/60',
  },
  IN_PROGRESS: {
    label: 'Đang học',
    cls: 'bg-primary-soft text-primary border-primary/30',
  },
  NEXT: {
    label: 'Bắt đầu ngay',
    cls: 'bg-accent-soft text-accent border-orange-300 dark:border-orange-700/60',
  },
  UPCOMING: {
    label: 'Chặng tiếp theo',
    cls: 'bg-subtle text-ink-muted border-borderline',
  },
};

export default function CodingAcademyPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialTrack = searchParams.get('track') || 'python';
  const initialLevel = searchParams.get('level') || '';

  const [tracks, setTracks] = useState([]);
  const [lessons, setLessons] = useState([]);
  const [selectedTrack, setSelectedTrack] = useState(initialTrack);
  const [selectedLevel, setSelectedLevel] = useState(initialLevel);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadData = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const params = {};
      if (selectedTrack && selectedTrack !== 'ALL') params.track_slug = selectedTrack;
      if (selectedLevel) params.level_code = selectedLevel;
      if (searchQuery.trim()) params.q = searchQuery.trim();

      const [trRes, lesRes] = await Promise.all([
        api.get('/coding/tracks'),
        api.get('/coding/lessons', { params }),
      ]);
      setTracks(Array.isArray(trRes.data) ? trRes.data : []);
      setLessons(Array.isArray(lesRes.data) ? lesRes.data : []);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được dữ liệu Phân hệ Học Lập trình.');
    } finally {
      setLoading(false);
    }
  }, [selectedTrack, selectedLevel, searchQuery]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const handleSelectTrack = (slug) => {
    setSelectedTrack(slug);
    const next = {};
    if (slug && slug !== 'ALL') next.track = slug;
    if (selectedLevel) next.level = selectedLevel;
    setSearchParams(next, { replace: true });
  };

  const handleSelectLevel = (level) => {
    setSelectedLevel(level);
    const next = {};
    if (selectedTrack && selectedTrack !== 'ALL') next.track = selectedTrack;
    if (level) next.level = level;
    setSearchParams(next, { replace: true });
  };

  const activeTrackObj = useMemo(
    () => tracks.find((t) => t.slug === selectedTrack) || null,
    [tracks, selectedTrack]
  );

  const totalSummary = useMemo(() => {
    const total = tracks.reduce((sum, t) => sum + (t.total_lessons || 0), 0);
    const done = tracks.reduce((sum, t) => sum + (t.completed_lessons || 0), 0);
    return { total, done, pct: total > 0 ? Math.round((done / total) * 100) : 0 };
  }, [tracks]);

  return (
    <AppShell title="Học Lập trình Từ Số 0 Đến Thành Thạo">
      <div className="space-y-6">
        {/* Khối giới thiệu Tactile + tiến độ tổng + Gấu trúc Pando tập trung */}
        <PlayfulPageBanner
          icon={Code2}
          tone="success"
          badge="Coding Academy • 5 Ngôn ngữ • 4 Cấp độ (Tiểu học → Đại học)"
          title="Hiểu bản chất từng dòng lệnh — không chỉ chép code"
          subtitle="Mỗi bài có sơ đồ SVG, trình chạy từng bước hiển thị biến trong RAM và bài tập tự chấm an toàn."
          mascotMood="focus"
          actions={
            <div className="px-4 py-2.5 rounded-[12px] bg-subtle border-2 border-borderline tabular-nums">
              <p className="text-[10.5px] font-heading font-extrabold uppercase tracking-wide text-ink-muted">
                Tiến độ toàn học viện
              </p>
              <p className="font-heading text-[19px] font-extrabold text-ink leading-tight">
                {totalSummary.done}/{totalSummary.total}{' '}
                <span className="text-[13px] font-bold text-success">bài ({totalSummary.pct}%)</span>
              </p>
            </div>
          }
        />

        {/* 5 Thẻ chọn Ngôn ngữ / Nhánh học */}
        <section className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="font-heading text-[16px] font-bold text-ink">
              1. Chọn ngôn ngữ hoặc nhánh lập trình
            </h3>
            <button
              type="button"
              onClick={() => handleSelectTrack('ALL')}
              className={`px-3 py-1 rounded-[10px] border text-[12px] font-semibold transition duration-150 ${
                selectedTrack === 'ALL'
                  ? 'bg-primary-solid text-white border-primary-solid'
                  : 'bg-surface text-ink-secondary border-borderline hover:bg-subtle hover:text-ink'
              }`}
            >
              Xem tất cả 5 nhánh ({totalSummary.total} bài)
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
            {tracks.map((tr) => {
              const IconComp = TRACK_ICONS[tr.slug] || Code2;
              const active = selectedTrack === tr.slug;
              return (
                <button
                  key={tr.slug}
                  type="button"
                  onClick={() => handleSelectTrack(tr.slug)}
                  style={{ '--card-accent': tr.accent_color }}
                  className={`text-left card-tactile card-interactive p-4 flex flex-col justify-between gap-3 ${
                    active ? 'border-primary border-b-primary bg-primary-soft/35' : ''
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <span
                      className="w-10 h-10 rounded-[12px] border-2 border-black/15 flex items-center justify-center text-white shrink-0"
                      style={{ backgroundColor: tr.accent_color }}
                    >
                      <IconComp size={19} strokeWidth={2} />
                    </span>
                    <span className="px-2 py-0.5 rounded-full bg-subtle border border-bordersubtle text-[11px] font-semibold text-ink-secondary tabular-nums">
                      {tr.completed_lessons}/{tr.total_lessons} bài
                    </span>
                  </div>

                  <div className="space-y-1">
                    <div className="flex items-center gap-1.5">
                      <span className="font-heading text-[15px] font-bold text-ink">{tr.name}</span>
                      <span className="text-[10.5px] font-semibold px-1.5 py-0.2 rounded bg-subtle text-ink-muted">
                        {tr.category === 'WEB_UI' ? 'Giao diện' : 'Ngôn ngữ'}
                      </span>
                    </div>
                    <p className="text-[12px] text-ink-secondary leading-snug line-clamp-2">{tr.tagline}</p>
                  </div>

                  <div className="space-y-1">
                    <div className="flex items-center justify-between text-[11px] text-ink-muted tabular-nums">
                      <span>{tr.total_exercises} bài tập</span>
                      <span className="font-semibold text-ink-secondary">{tr.progress_pct}%</span>
                    </div>
                    <div className="h-1 w-full rounded-full bg-subtle overflow-hidden">
                      <div
                        className="h-full rounded-full transition-all duration-200"
                        style={{
                          width: `${tr.progress_pct > 0 ? Math.max(8, tr.progress_pct) : 0}%`,
                          backgroundColor: tr.accent_color,
                        }}
                      />
                    </div>
                  </div>
                </button>
              );
            })}
          </div>
        </section>

        {/* Thanh lọc 4 cấp độ + ô tìm kiếm */}
        <section className="card-paper p-3.5 flex flex-col md:flex-row md:items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-1.5">
            {LEVEL_FILTERS.map((lv) => {
              const active = selectedLevel === lv.code;
              return (
                <button
                  key={lv.code || 'ALL'}
                  type="button"
                  onClick={() => handleSelectLevel(lv.code)}
                  className={`px-3 py-1.5 rounded-[10px] border text-[12.5px] font-semibold transition duration-150 ${
                    active
                      ? 'bg-primary-solid text-white border-primary-solid'
                      : 'bg-surface text-ink-secondary border-borderline hover:bg-subtle hover:text-ink'
                  }`}
                >
                  {lv.label}
                </button>
              );
            })}
          </div>

          <div className="relative w-full md:w-64">
            <Search
              size={15}
              strokeWidth={1.75}
              className="absolute left-3 top-1/2 -translate-y-1/2 text-ink-muted pointer-events-none"
            />
            <input
              type="search"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Tìm bài học, khái niệm..."
              className="w-full pl-9 pr-3 py-1.5 rounded-[10px] border border-borderline bg-subtle focus:bg-surface text-[13px] text-ink"
            />
          </div>
        </section>

        {error && (
          <div className="p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
            <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
              <AlertCircle size={17} strokeWidth={1.75} />
              <span>{error}</span>
            </div>
            <button
              type="button"
              onClick={loadData}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
            >
              <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
            </button>
          </div>
        )}

        {/* Lộ trình "Từ Con Số 0 Đến Thành Thạo" (CodingRoadmap) */}
        <section className="space-y-3.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="font-heading text-[16.5px] font-bold text-ink">
                {activeTrackObj
                  ? `2. Lộ trình ${activeTrackObj.name}: Từ Số 0 Đến Thành Thạo`
                  : `2. Toàn bộ bài học lập trình (${lessons.length} bài)`}
              </h3>
              <p className="text-[12.5px] text-ink-secondary">
                Học tuần tự từ Chặng 1 (Tiểu học/Nhập môn) đến Chặng 4 (Đại học/Chuyên sâu), hoặc chọn đúng cấp độ của bạn.
              </p>
            </div>
            <span className="text-[12px] font-semibold text-ink-muted tabular-nums">
              Hiển thị {lessons.length} bài học
            </span>
          </div>

          {loading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {Array.from({ length: 4 }).map((_, i) => (
                <CardSkeleton key={i} lines={4} />
              ))}
            </div>
          ) : lessons.length === 0 ? (
            <div className="card-paper p-10 text-center space-y-2">
              <Code2 size={28} strokeWidth={1.5} className="mx-auto text-ink-muted" />
              <p className="font-heading text-[15px] font-semibold text-ink">
                Không tìm thấy bài học phù hợp bộ lọc
              </p>
              <p className="text-[13px] text-ink-muted">
                Thử chọn lại &quot;Tất cả cấp độ&quot; hoặc xóa từ khóa tìm kiếm.
              </p>
            </div>
          ) : (
            <div className="space-y-3">
              {lessons.map((les) => {
                const stMeta = STATUS_META[les.roadmap_status] || STATUS_META.UPCOMING;
                const lvCls = LEVEL_BADGE_CLS[les.level_code] || LEVEL_BADGE_CLS.PRIMARY;
                return (
                  <article
                    key={les.lesson_id}
                    style={{ '--card-accent': les.track_color }}
                    className="card-paper card-interactive p-4 md:p-5 flex flex-col md:flex-row md:items-center justify-between gap-4"
                  >
                    <div className="flex items-start gap-3.5 min-w-0 flex-1">
                      {/* Số thứ tự chặng */}
                      <div
                        className={`w-10 h-10 rounded-[10px] border flex items-center justify-center font-heading text-[14px] font-extrabold shrink-0 tabular-nums ${
                          les.is_completed
                            ? 'bg-success-soft border-emerald-400 text-success'
                            : les.roadmap_status === 'NEXT'
                              ? 'bg-accent-solid border-transparent text-white'
                              : 'bg-subtle border-borderline text-ink'
                        }`}
                      >
                        {les.is_completed ? (
                          <CheckCircle2 size={18} strokeWidth={2} />
                        ) : les.roadmap_status === 'NEXT' ? (
                          <Play size={15} strokeWidth={2.2} fill="currentColor" />
                        ) : (
                          les.order_index
                        )}
                      </div>

                      <div className="space-y-1.5 min-w-0 flex-1">
                        <div className="flex flex-wrap items-center gap-2 text-[11.5px]">
                          <span
                            className="inline-flex items-center gap-1.5 font-bold"
                            style={{ color: les.track_color }}
                          >
                            <span
                              className="w-2 h-2 rounded-full"
                              style={{ backgroundColor: les.track_color }}
                            />
                            {les.track_name}
                          </span>
                          <span className={`px-2 py-0.5 rounded-full border font-semibold ${lvCls}`}>
                            {les.level_label}
                          </span>
                          <span className="text-ink-muted font-medium">{les.stage_label}</span>
                          <span className={`px-2 py-0.5 rounded-full border font-semibold ${stMeta.cls}`}>
                            {stMeta.label}
                          </span>
                        </div>

                        <Link
                          to={`/coding/lessons/${les.slug}`}
                          className="block font-heading text-[15.5px] font-bold text-ink hover:text-primary leading-snug"
                        >
                          {les.title}
                        </Link>

                        <p className="text-[13px] text-ink-secondary leading-relaxed">{les.summary}</p>

                        <div className="flex flex-wrap items-center gap-3.5 text-[12px] text-ink-muted tabular-nums pt-0.5">
                          <span className="inline-flex items-center gap-1">
                            <Clock size={13} strokeWidth={1.75} />
                            <span>{les.duration_min} phút</span>
                          </span>
                          <span>
                            Bài tập: <b className="text-ink">{les.solved_count}/{les.exercise_count}</b> đã giải
                          </span>
                        </div>
                      </div>
                    </div>

                    <div className="shrink-0 flex items-center justify-end">
                      <Link
                        to={`/coding/lessons/${les.slug}`}
                        className={`inline-flex items-center gap-1.5 px-4 py-2 rounded-[10px] text-[13px] font-semibold transition duration-150 ${
                          les.roadmap_status === 'NEXT'
                            ? 'bg-primary-solid hover:bg-primary-solidhover text-white'
                            : 'border border-borderline bg-subtle hover:bg-surface text-ink'
                        }`}
                      >
                        <span>{les.is_completed ? 'Xem lại bài' : 'Vào học & thực hành'}</span>
                        <ArrowRight size={14.5} strokeWidth={1.75} />
                      </Link>
                    </div>
                  </article>
                );
              })}
            </div>
          )}
        </section>
      </div>
    </AppShell>
  );
}
