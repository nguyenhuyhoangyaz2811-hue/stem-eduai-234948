import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  BookMarked,
  BookOpen,
  Brain,
  CalendarCheck2,
  CheckCircle2,
  Compass,
  FlaskConical,
  RefreshCw,
  Sparkles,
  Target,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import AppShell from '../components/Layout/AppShell';
import { CardSkeleton } from '../components/UI/Skeleton';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import api from '../services/api';
import {
  COMPETENCY_META,
  SUBJECT_META,
  formatDateVN,
  getChartPalette,
  getGreetingByHour,
} from '../constants/stemConstants';

const HUB_TABS = [
  { id: 'pillars', label: '4 Trụ cột STEM' },
  { id: 'charts', label: 'Biểu đồ Năng lực' },
  { id: 'recent', label: 'Bài học gần đây' },
];

export default function StudentHubPage() {
  const { user } = useAuth();
  const { isDark } = useTheme();
  const chartPalette = useMemo(() => getChartPalette(isDark), [isDark]);

  const [overview, setOverview] = useState(null);
  const [pedagogy, setPedagogy] = useState(null);
  const [activeTab, setActiveTab] = useState('pillars');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadOverview = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [ovRes, pedRes] = await Promise.all([
        api.get('/student/overview'),
        api.get('/student/pedagogy-profile'),
      ]);
      setOverview(ovRes.data);
      setPedagogy(pedRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được dữ liệu góc học tập cá nhân.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadOverview();
  }, [loadOverview]);

  const greeting = getGreetingByHour();
  const starterLesson = overview?.starter_lessons?.[0];
  const latestRec = overview?.latest_ai_rec;
  const compMeta = COMPETENCY_META[latestRec?.competency_level] || COMPETENCY_META.AVERAGE;

  const focusTask = pedagogy?.today_plan?.[0] || null;
  const secondaryTasks = (pedagogy?.today_plan || []).slice(1, 3);
  const dueCount = pedagogy?.due_review_count ?? overview?.due_review_count ?? 0;
  const pendingMistakes = overview?.pending_mistakes_count ?? 0;

  const subjectChartData = useMemo(() => {
    return (overview?.subject_progress || []).map((sp) => {
      const pct =
        sp.total_lessons > 0 ? Math.round((sp.completed_lessons / sp.total_lessons) * 100) : 0;
      const scorePct = sp.attempts > 0 ? Math.round(Number(sp.avg_score || 0) * 10) : 0;
      return {
        code: sp.code,
        completionPct: pct,
        scorePct,
      };
    });
  }, [overview]);

  const bloomChartData = useMemo(() => {
    return (pedagogy?.bloom_profile || []).map((item) => ({
      level: item.level,
      label: item.label,
      accuracyPct: item.accuracy_pct,
      total: item.total,
    }));
  }, [pedagogy]);

  const tooltipStyle = {
    backgroundColor: chartPalette.tooltipBg,
    borderColor: chartPalette.tooltipBorder,
    color: chartPalette.tooltipText,
    borderRadius: '8px',
    fontSize: '12.5px',
  };

  const recentOrStarter =
    overview?.recent_lessons?.length > 0
      ? overview.recent_lessons
      : overview?.starter_lessons || [];

  return (
    <AppShell title={`${greeting}, ${user?.full_name || 'Học sinh'}`}>
      {/* Tiêu đề dành riêng cho bản in Hồ sơ Học tập A4 */}
      <div className="hidden print-only mb-5 pb-3 border-b-2 border-primary">
        <div className="flex justify-between items-start text-[12px]">
          <div>
            <p className="font-bold text-primary">
              STEM-EduAI V3.1 — HỒ SƠ TIẾN ĐỘ HỌC TẬP CÁ NHÂN
            </p>
            <p className="text-ink-secondary">
              Học sinh: {user?.full_name} (@{user?.username}) •{' '}
              {user?.grade_level ? `Khối lớp ${user.grade_level}` : 'THCS/THPT'}
            </p>
          </div>
          <p className="text-ink-secondary">Ngày in: {new Date().toLocaleDateString('vi-VN')}</p>
        </div>
      </div>

      {error && (
        <div className="mb-5 p-4 rounded-lg bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
            <AlertCircle size={17} strokeWidth={1.75} />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={loadOverview}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
          >
            <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
          </button>
        </div>
      )}

      {loading ? (
        <div className="space-y-5">
          <CardSkeleton lines={2} />
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6">
            <div className="xl:col-span-8 space-y-5">
              <CardSkeleton lines={3} />
              <CardSkeleton lines={5} />
            </div>
            <div className="xl:col-span-4 space-y-5">
              <CardSkeleton lines={3} />
              <CardSkeleton lines={4} />
            </div>
          </div>
        </div>
      ) : overview && !overview.has_activity ? (
        <section className="bg-surface border border-borderline rounded-lg p-6 md:p-8 grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
          <div className="lg:col-span-8 space-y-3.5">
            <div className="inline-flex items-center gap-2 px-2.5 py-1 rounded-full bg-accent-soft border border-teal-300 dark:border-teal-800 text-[12px] font-semibold text-accent">
              <Compass size={15} strokeWidth={1.75} />
              <span>Bắt đầu lộ trình STEM 5E & 12 Phòng thí nghiệm ảo</span>
            </div>
            <h2 className="font-heading text-[20px] font-bold text-ink">
              Tài khoản chưa ghi nhận bài học hay lượt luyện tập nào
            </h2>
            <p className="text-[14px] text-ink-secondary leading-relaxed">
              Mở bài giảng 5E đầu tiên hoặc thử ngay một trong 12 phòng thí nghiệm mô phỏng để
              khởi tạo hồ sơ năng lực Bloom và lịch ôn tập SM-2 của riêng bạn.
            </p>
            <div className="pt-1 flex flex-wrap items-center gap-3">
              {starterLesson && (
                <Link
                  to={`/lessons/${starterLesson.lesson_id}`}
                  className="inline-flex items-center gap-2 bg-primary-solid hover:bg-primary-solidhover text-white text-[13.5px] font-semibold px-4 py-2.5 rounded-lg transition duration-150"
                >
                  <BookOpen size={16} strokeWidth={1.75} />
                  <span>Học bài 5E đầu tiên</span>
                  <ArrowRight size={16} strokeWidth={1.75} />
                </Link>
              )}
              <Link
                to="/simulations"
                className="inline-flex items-center gap-2 px-4 py-2.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[13px] font-semibold text-ink transition duration-150"
              >
                <FlaskConical size={16} strokeWidth={1.75} className="text-accent" />
                <span>Mở 12 Phòng thí nghiệm ảo</span>
              </Link>
            </div>
          </div>
          <div className="lg:col-span-4 border-t lg:border-t-0 lg:border-l border-borderline pt-4 lg:pt-0 lg:pl-6 space-y-2.5 text-[13px] text-ink-secondary">
            <p className="font-semibold text-ink">Quy trình học hiệu quả:</p>
            <p className="flex items-start gap-2">
              <CheckCircle2 size={15} strokeWidth={1.75} className="text-accent shrink-0 mt-0.5" />
              <span>Đọc lý thuyết 5E kèm công thức KaTeX và ghi chú Cornell.</span>
            </p>
            <p className="flex items-start gap-2">
              <CheckCircle2 size={15} strokeWidth={1.75} className="text-accent shrink-0 mt-0.5" />
              <span>Đo số liệu trực tiếp trên 12 phòng mô phỏng Canvas 60 FPS.</span>
            </p>
            <p className="flex items-start gap-2">
              <CheckCircle2 size={15} strokeWidth={1.75} className="text-accent shrink-0 mt-0.5" />
              <span>Ôn thẻ công thức SM-2 và kiểm tra năng lực theo thang Bloom.</span>
            </p>
          </div>
        </section>
      ) : (
        <div className="space-y-6">
          {/* HÀNG 1: Một dải chỉ số phẳng duy nhất với đường kẻ dọc mảnh (Zero 4-box clutter) */}
          <section className="bg-surface border border-borderline rounded-lg grid grid-cols-2 lg:grid-cols-4 divide-y lg:divide-y-0 lg:divide-x divide-borderline tabular-nums">
            <div className="px-5 py-4">
              <div className="flex items-center gap-1.5 text-[12px] text-ink-muted">
                <CalendarCheck2 size={14} strokeWidth={1.75} className="text-accent" />
                <span>Chuỗi ngày học</span>
              </div>
              <p className="font-heading text-[22px] font-bold text-ink mt-1">
                {overview.streak_days}{' '}
                <span className="text-[12.5px] font-normal text-ink-muted">ngày liên tiếp</span>
              </p>
            </div>

            <Link
              to="/student/review"
              className="px-5 py-4 hover:bg-subtle/60 transition duration-150 block"
            >
              <div className="flex items-center justify-between text-[12px] text-ink-muted">
                <span className="inline-flex items-center gap-1.5">
                  <Brain size={14} strokeWidth={1.75} className="text-ai" />
                  <span>Thẻ SM-2 đến hạn</span>
                </span>
                <ArrowRight size={13} strokeWidth={1.75} />
              </div>
              <p className="font-heading text-[22px] font-bold text-ink mt-1">
                {dueCount}{' '}
                <span className="text-[12.5px] font-normal text-ink-muted">thẻ hôm nay</span>
              </p>
            </Link>

            <div className="px-5 py-4">
              <div className="flex items-center gap-1.5 text-[12px] text-ink-muted">
                <Target size={14} strokeWidth={1.75} className="text-primary" />
                <span>Thành thạo Bloom</span>
              </div>
              <p className="font-heading text-[22px] font-bold text-ink mt-1">
                {pedagogy?.overall_mastery_pct ?? 0}%{' '}
                <span className="text-[12.5px] font-normal text-ink-muted">
                  ({overview.total_submissions} lượt thi)
                </span>
              </p>
            </div>

            <Link
              to="/simulations"
              className="px-5 py-4 hover:bg-subtle/60 transition duration-150 block"
            >
              <div className="flex items-center justify-between text-[12px] text-ink-muted">
                <span className="inline-flex items-center gap-1.5">
                  <FlaskConical size={14} strokeWidth={1.75} className="text-accent" />
                  <span>Phiên thực nghiệm Lab</span>
                </span>
                <ArrowRight size={13} strokeWidth={1.75} />
              </div>
              <p className="font-heading text-[22px] font-bold text-ink mt-1">
                {overview.total_sim_interactions}{' '}
                <span className="text-[12.5px] font-normal text-ink-muted">phiên đo</span>
              </p>
            </Link>
          </section>

          {/* HÀNG 2: Lưới 12 cột (8 Trái / 4 Phải) thoáng đãng, không lồng hộp */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
            {/* CỘT TRÁI (8/12): 1 Hành động ưu tiên duy nhất + Khu vực 3 Tab phân tách */}
            <div className="xl:col-span-8 space-y-6">
              {/* Khối hành động tiếp theo (Single Focus Next Action) */}
              {focusTask && (
                <section className="no-print bg-surface border border-borderline rounded-lg p-5">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                    <div className="space-y-1 min-w-0">
                      <span className="inline-block text-[11px] font-mono font-semibold uppercase tracking-wide text-accent">
                        Việc ưu tiên tiếp theo
                      </span>
                      <h2 className="font-heading text-[16.5px] font-bold text-ink leading-snug">
                        {focusTask.title}
                      </h2>
                      <p className="text-[13px] text-ink-secondary">{focusTask.subtitle}</p>
                    </div>
                    <Link
                      to={focusTask.path}
                      className="shrink-0 inline-flex items-center justify-center gap-1.5 px-4 py-2.5 rounded-lg bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold transition duration-150"
                    >
                      <span>{focusTask.action_label}</span>
                      <ArrowRight size={15} strokeWidth={1.75} />
                    </Link>
                  </div>

                  {secondaryTasks.length > 0 && (
                    <div className="mt-4 pt-3.5 border-t border-bordersubtle flex flex-wrap items-center gap-x-6 gap-y-2 text-[12.5px]">
                      <span className="text-ink-muted font-medium">Kế tiếp:</span>
                      {secondaryTasks.map((t) => (
                        <Link
                          key={t.id}
                          to={t.path}
                          className="inline-flex items-center gap-1 text-ink-secondary hover:text-primary font-medium transition duration-150"
                        >
                          <span>{t.title}</span>
                          <ArrowRight size={12} strokeWidth={1.75} />
                        </Link>
                      ))}
                    </div>
                  )}
                </section>
              )}

              {/* Khu vực 3 Tab phân tách: 4 Trụ cột STEM | Biểu đồ Năng lực | Bài học gần đây */}
              <section className="bg-surface border border-borderline rounded-lg overflow-hidden">
                <div className="no-print px-5 pt-4 pb-3 border-b border-borderline flex flex-wrap items-center justify-between gap-3">
                  <div
                    role="tablist"
                    aria-label="Khu vực học tập chính"
                    className="inline-flex items-center p-1 rounded-lg bg-subtle border border-borderline"
                  >
                    {HUB_TABS.map((tab) => {
                      const active = activeTab === tab.id;
                      return (
                        <button
                          key={tab.id}
                          type="button"
                          role="tab"
                          aria-selected={active}
                          onClick={() => setActiveTab(tab.id)}
                          className={`px-3 py-1.5 rounded-md text-[12.5px] font-semibold transition duration-150 ${
                            active
                              ? 'bg-surface text-ink shadow-sm'
                              : 'text-ink-secondary hover:text-ink'
                          }`}
                        >
                          {tab.label}
                        </button>
                      );
                    })}
                  </div>

                  <Link
                    to={activeTab === 'recent' ? '/curriculum' : '/simulations'}
                    className="text-[12.5px] font-semibold text-accent hover:underline inline-flex items-center gap-1"
                  >
                    <span>
                      {activeTab === 'recent' ? 'Toàn bộ học liệu' : '12 Phòng thí nghiệm'}
                    </span>
                    <ArrowRight size={14} strokeWidth={1.75} />
                  </Link>
                </div>

                {/* TAB 1: 4 Trụ cột STEM (Lưới 2x2 thoáng, chấm màu tinh tế 8px, không viền cầu vồng) */}
                {activeTab === 'pillars' && (
                  <div className="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
                    {(overview.subject_progress || []).map((sp) => {
                      const meta = SUBJECT_META[sp.code] || SUBJECT_META.SCI;
                      const pct =
                        sp.total_lessons > 0
                          ? Math.round((sp.completed_lessons / sp.total_lessons) * 100)
                          : 0;
                      return (
                        <Link
                          key={sp.code}
                          to={sp.subject_id ? `/curriculum?subject_id=${sp.subject_id}` : '/curriculum'}
                          className="p-4 rounded-lg border border-borderline hover:border-ink-muted/50 hover:bg-subtle/40 transition duration-150 flex flex-col justify-between gap-3.5"
                        >
                          <div className="space-y-2.5">
                            <div className="flex items-center justify-between gap-2">
                              <span className="inline-flex items-center gap-2 text-[13.5px] font-heading font-bold text-ink">
                                <span
                                  className="w-2 h-2 rounded-full shrink-0"
                                  style={{ backgroundColor: meta.accentVar }}
                                />
                                <span>{meta.shortLabel}</span>
                              </span>
                              <span className="text-[13px] font-mono font-semibold text-ink tabular-nums">
                                {pct}%
                              </span>
                            </div>

                            <div className="w-full h-1.5 rounded-full bg-subtle overflow-hidden">
                              <div
                                className="h-full rounded-full transition-all duration-150"
                                style={{ width: `${pct}%`, backgroundColor: meta.accentVar }}
                              />
                            </div>
                          </div>

                          <div className="flex items-center justify-between text-[12px] text-ink-secondary tabular-nums">
                            <span>
                              Bài học: <b className="text-ink">{sp.completed_lessons}/{sp.total_lessons}</b>
                            </span>
                            <span>
                              Đạt {sp.passed_quizzes} đề • TB:{' '}
                              <b className="text-ink">{sp.attempts > 0 ? sp.avg_score : '—'}</b>
                            </span>
                          </div>
                        </Link>
                      );
                    })}
                  </div>
                )}

                {/* TAB 2: Biểu đồ Năng lực 2 chiều */}
                {activeTab === 'charts' && (
                  <div className="p-5 space-y-5">
                    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                      <div className="space-y-2">
                        <p className="font-heading text-[13.5px] font-bold text-ink">
                          Tiến độ & Điểm 4 phân môn (%)
                        </p>
                        <div className="h-56 w-full">
                          <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={subjectChartData} barGap={5}>
                              <CartesianGrid strokeDasharray="3 3" stroke={chartPalette.grid} />
                              <XAxis
                                dataKey="code"
                                tick={{ fontSize: 12, fill: chartPalette.axis }}
                                stroke={chartPalette.border}
                              />
                              <YAxis
                                domain={[0, 100]}
                                unit="%"
                                tick={{ fontSize: 11, fill: chartPalette.axis }}
                                stroke={chartPalette.border}
                              />
                              <Tooltip
                                contentStyle={tooltipStyle}
                                formatter={(v, n) => [`${v}%`, n]}
                              />
                              <Legend wrapperStyle={{ fontSize: '11.5px', color: chartPalette.axis }} />
                              <Bar
                                dataKey="completionPct"
                                name="Bài học (%)"
                                fill={chartPalette.primary}
                                radius={[4, 4, 0, 0]}
                              />
                              <Bar
                                dataKey="scorePct"
                                name="Điểm TB (%)"
                                fill={chartPalette.accent}
                                radius={[4, 4, 0, 0]}
                              />
                            </BarChart>
                          </ResponsiveContainer>
                        </div>
                      </div>

                      <div className="space-y-2">
                        <p className="font-heading text-[13.5px] font-bold text-ink">
                          Tỷ lệ chính xác theo Thang tư duy Bloom
                        </p>
                        <div className="h-56 w-full">
                          <ResponsiveContainer width="100%" height="100%">
                            <BarChart data={bloomChartData}>
                              <CartesianGrid strokeDasharray="3 3" stroke={chartPalette.grid} />
                              <XAxis
                                dataKey="label"
                                tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                                stroke={chartPalette.border}
                              />
                              <YAxis
                                domain={[0, 100]}
                                unit="%"
                                tick={{ fontSize: 11, fill: chartPalette.axis }}
                                stroke={chartPalette.border}
                              />
                              <Tooltip
                                contentStyle={tooltipStyle}
                                formatter={(val) => [`${val}%`, 'Độ chính xác']}
                              />
                              <Bar
                                dataKey="accuracyPct"
                                name="Chính xác (%)"
                                fill={chartPalette.amber}
                                radius={[4, 4, 0, 0]}
                                maxBarSize={38}
                              />
                            </BarChart>
                          </ResponsiveContainer>
                        </div>
                      </div>
                    </div>

                    <div className="pt-3 border-t border-bordersubtle text-[12.5px] text-ink-secondary">
                      {pedagogy?.top_error_category ? (
                        <p>
                          <b className="text-danger">Nhóm lỗi thường gặp nhất:</b>{' '}
                          {pedagogy.top_error_category.label} ({pedagogy.top_error_category.count}{' '}
                          lần — {pedagogy.top_error_category.pct}%).
                        </p>
                      ) : (
                        <p className="text-ink-muted">
                          Gắn thẻ nguyên nhân sau khi nộp bài kiểm tra để theo dõi mô thức lỗi sai cá nhân.
                        </p>
                      )}
                    </div>
                  </div>
                )}

                {/* TAB 3: Bài học 5E gần đây */}
                {activeTab === 'recent' && (
                  <div className="divide-y divide-borderline">
                    {recentOrStarter.map((les) => {
                      const subMeta = SUBJECT_META[les.subject_code] || SUBJECT_META.SCI;
                      return (
                        <div
                          key={les.lesson_id}
                          className="px-5 py-3.5 hover:bg-subtle/40 flex flex-wrap items-center justify-between gap-3 transition duration-150"
                        >
                          <div className="space-y-1 min-w-0 flex-1">
                            <div className="flex flex-wrap items-center gap-2 text-[12px] text-ink-muted">
                              <span className="inline-flex items-center gap-1.5 font-semibold text-ink-secondary">
                                <span
                                  className="w-2 h-2 rounded-full"
                                  style={{ backgroundColor: subMeta.accentVar }}
                                />
                                {les.subject_code}
                              </span>
                              <span>•</span>
                              <span>
                                {les.topic_title} (Khối {les.grade_level})
                              </span>
                              {les.is_completed === 1 && (
                                <span className="inline-flex items-center gap-1 text-[11.5px] font-semibold text-success">
                                  <CheckCircle2 size={13} strokeWidth={1.75} /> Hoàn thành
                                </span>
                              )}
                            </div>
                            <Link
                              to={`/lessons/${les.lesson_id}`}
                              className="block font-heading text-[14px] font-semibold text-ink hover:text-primary truncate"
                            >
                              {les.title}
                            </Link>
                          </div>

                          <div className="no-print flex items-center gap-2 shrink-0">
                            {les.sim_id && (
                              <Link
                                to={`/simulations/${les.sim_id}`}
                                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-borderline text-[12px] font-medium text-ink-secondary hover:text-ink hover:bg-subtle"
                              >
                                <FlaskConical size={13} strokeWidth={1.75} />
                                <span>Lab</span>
                              </Link>
                            )}
                            <Link
                              to={`/lessons/${les.lesson_id}`}
                              className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-semibold text-ink transition duration-150"
                            >
                              <span>{les.is_completed ? 'Xem lại' : 'Mở bài'}</span>
                              <ArrowRight size={13} strokeWidth={1.75} />
                            </Link>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </section>
            </div>

            {/* CỘT PHẢI (4/12): Đúng 2 khối gọn nhẹ — (1) Nhắc ôn & Câu sai | (2) Nhận xét AI */}
            <div className="xl:col-span-4 space-y-5">
              <section className="bg-surface border border-borderline rounded-lg p-5 space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-heading text-[14.5px] font-bold text-ink">
                    Nhắc ôn & Câu sai
                  </h2>
                  <span className="text-[11.5px] font-mono text-ink-muted tabular-nums">
                    {dueCount + pendingMistakes} mục cần xử lý
                  </span>
                </div>

                <div className="divide-y divide-bordersubtle border-t border-b border-bordersubtle">
                  <Link
                    to="/student/review"
                    className="py-3 flex items-center justify-between gap-3 hover:text-primary transition duration-150"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <Brain size={16} strokeWidth={1.75} className="text-ai shrink-0" />
                      <div className="min-w-0">
                        <p className="text-[13px] font-semibold text-ink">Thẻ công thức SM-2</p>
                        <p className="text-[12px] text-ink-muted truncate">
                          {dueCount > 0
                            ? `${dueCount} thẻ đến hạn ôn hôm nay`
                            : 'Đã hoàn thành lịch ôn hôm nay'}
                        </p>
                      </div>
                    </div>
                    <ArrowRight size={14} strokeWidth={1.75} className="text-ink-muted shrink-0" />
                  </Link>

                  <Link
                    to="/student/mistakes"
                    className="py-3 flex items-center justify-between gap-3 hover:text-primary transition duration-150"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <BookMarked
                        size={16}
                        strokeWidth={1.75}
                        className={pendingMistakes > 0 ? 'text-danger shrink-0' : 'text-success shrink-0'}
                      />
                      <div className="min-w-0">
                        <p className="text-[13px] font-semibold text-ink">Sổ tay câu làm sai</p>
                        <p className="text-[12px] text-ink-muted truncate">
                          {pendingMistakes > 0
                            ? `${pendingMistakes} câu chưa đánh dấu nắm vững`
                            : 'Không còn câu sai tồn đọng'}
                        </p>
                      </div>
                    </div>
                    <ArrowRight size={14} strokeWidth={1.75} className="text-ink-muted shrink-0" />
                  </Link>
                </div>

                <Link
                  to={pendingMistakes > 0 ? '/student/mistakes' : '/student/review'}
                  className="no-print w-full inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12.5px] font-semibold text-ink transition duration-150"
                >
                  <span>{pendingMistakes > 0 ? 'Ôn lại câu sai ngay' : 'Mở phiên ôn SM-2'}</span>
                  <ArrowRight size={14} strokeWidth={1.75} />
                </Link>
              </section>

              <section className="bg-surface border border-borderline rounded-lg p-5 space-y-3 print-break-inside-avoid">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <Sparkles size={15} strokeWidth={1.75} className="text-ai" />
                    <h2 className="font-heading text-[14.5px] font-bold text-ink">
                      Nhận xét mới nhất từ AI
                    </h2>
                  </div>
                  {latestRec && (
                    <span className="text-[11px] font-mono text-ink-muted tabular-nums">
                      {formatDateVN(latestRec.created_at)}
                    </span>
                  )}
                </div>

                {latestRec ? (
                  <div className="space-y-3">
                    <div className="flex flex-wrap items-center gap-2 text-[12px]">
                      <span
                        className={`px-2 py-0.5 rounded-full font-semibold border ${compMeta.badgeClass}`}
                      >
                        {compMeta.label}
                      </span>
                      <span className="text-ink-secondary truncate">{latestRec.topic_title}</span>
                    </div>

                    <p className="text-[13px] text-ink-secondary leading-relaxed line-clamp-5">
                      {latestRec.ai_feedback}
                    </p>

                    {latestRec.recommended_items_list?.length > 0 && (
                      <ul className="pt-2 border-t border-bordersubtle space-y-1.5 text-[12px] text-ink-secondary">
                        {latestRec.recommended_items_list.slice(0, 2).map((it, idx) => (
                          <li key={idx} className="flex items-start gap-2">
                            <CheckCircle2
                              size={13}
                              strokeWidth={1.75}
                              className="text-accent shrink-0 mt-0.5"
                            />
                            <span className="line-clamp-2">{it}</span>
                          </li>
                        ))}
                      </ul>
                    )}
                  </div>
                ) : (
                  <p className="text-[13px] text-ink-secondary leading-relaxed">
                    Hoàn thành một bài kiểm tra tính giờ để AI đánh giá năng lực và gợi ý lộ trình
                    luyện tập phù hợp.
                  </p>
                )}
              </section>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
