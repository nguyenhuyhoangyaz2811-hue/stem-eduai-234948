import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Award,
  BookMarked,
  Brain,
  CalendarCheck2,
  CheckCircle2,
  ClipboardList,
  Clock,
  Flame,
  FlaskConical,
  Map as MapIcon,
  RefreshCw,
  Sparkles,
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
import SimulationThumbnail from '../components/Simulations/SimulationThumbnail';
import ActivityHeatmap from '../components/UI/ActivityHeatmap';
import DisciplineArt from '../components/UI/DisciplineArt';
import { CardSkeleton } from '../components/UI/Skeleton';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import api from '../services/api';
import {
  COMPETENCY_META,
  DISCIPLINE_META,
  SUBJECT_META,
  formatDateVN,
  getChartPalette,
  getGreetingByHour,
} from '../constants/stemConstants';

const HUB_TABS = [
  { id: 'charts', label: 'Tiến độ & Biểu đồ Bloom' },
  { id: 'labs', label: 'Phòng Lab Nổi bật' },
  { id: 'recent', label: 'Bài học gần đây' },
];

const FEATURED_LAB_TYPES = ['WAVE_INTERFERENCE', 'DNA_TRANSCRIPTION', 'PROBABILITY_GALTON', 'PID_CONTROLLER'];

export default function StudentHubPage() {
  const { user } = useAuth();
  const { isDark } = useTheme();
  const chartPalette = useMemo(() => getChartPalette(isDark), [isDark]);

  const [overview, setOverview] = useState(null);
  const [pedagogy, setPedagogy] = useState(null);
  const [gamification, setGamification] = useState(null);
  const [pathData, setPathData] = useState(null);
  const [portfolio, setPortfolio] = useState(null);
  const [sims, setSims] = useState([]);
  const [activeTab, setActiveTab] = useState('charts');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadHub = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [ovRes, pedRes, gmRes, lpRes, simRes, pfRes] = await Promise.all([
        api.get('/student/overview'),
        api.get('/student/pedagogy-profile'),
        api.get('/student/gamification').catch(() => ({ data: null })),
        api.get('/student/learning-path').catch(() => ({ data: null })),
        api.get('/simulations').catch(() => ({ data: [] })),
        api.get('/student/portfolio').catch(() => ({ data: null })),
      ]);
      setOverview(ovRes.data);
      setPedagogy(pedRes.data);
      setGamification(gmRes.data);
      setPathData(lpRes.data);
      setSims(Array.isArray(simRes.data) ? simRes.data : []);
      setPortfolio(pfRes.data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được dữ liệu góc học tập cá nhân.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHub();
  }, [loadHub]);

  const greeting = getGreetingByHour();
  const focusTask = pedagogy?.today_plan?.[0] || null;
  const latestRec = overview?.latest_ai_rec;
  const compMeta = COMPETENCY_META[latestRec?.competency_level] || COMPETENCY_META.AVERAGE;

  const dueCount = pedagogy?.due_review_count ?? overview?.due_review_count ?? 0;
  const pendingMistakes = overview?.pending_mistakes_count ?? 0;
  const level = gamification?.level;
  const sprintDoneToday = Boolean(gamification?.today_sprint);

  const disciplines = pathData?.disciplines || [];
  const featuredSims = useMemo(() => {
    const picked = sims.filter((s) => FEATURED_LAB_TYPES.includes(s.sim_type));
    return picked.length > 0 ? picked : sims.slice(0, 4);
  }, [sims]);

  const subjectChartData = useMemo(() => {
    return (overview?.subject_progress || []).map((sp) => {
      const pct =
        sp.total_lessons > 0 ? Math.round((sp.completed_lessons / sp.total_lessons) * 100) : 0;
      const scorePct = sp.attempts > 0 ? Math.round(Number(sp.avg_score || 0) * 10) : 0;
      return { code: sp.code, completionPct: pct, scorePct };
    });
  }, [overview]);

  const bloomChartData = useMemo(() => {
    return (pedagogy?.bloom_profile || []).map((item) => ({
      label: item.label,
      accuracyPct: item.accuracy_pct,
    }));
  }, [pedagogy]);

  const tooltipStyle = {
    backgroundColor: chartPalette.tooltipBg,
    borderColor: chartPalette.tooltipBorder,
    color: chartPalette.tooltipText,
    borderRadius: '10px',
    fontSize: '12.5px',
  };

  const recentOrStarter =
    overview?.recent_lessons?.length > 0
      ? overview.recent_lessons
      : overview?.starter_lessons || [];

  return (
    <AppShell title="Góc học tập STEM">
      {/* Bản in Hồ sơ Học tập A4 */}
      <div className="hidden print-only mb-5 pb-3 border-b-2 border-primary">
        <div className="flex justify-between items-start text-[12px]">
          <div>
            <p className="font-bold text-primary">STEM-EduAI V5.0 — HỒ SƠ TIẾN ĐỘ HỌC TẬP CÁ NHÂN</p>
            <p className="text-ink-secondary">
              Học sinh: {user?.full_name} (@{user?.username}) •{' '}
              {user?.grade_level ? `Khối lớp ${user.grade_level}` : 'THCS/THPT'}
            </p>
          </div>
          <p className="text-ink-secondary">Ngày in: {new Date().toLocaleDateString('vi-VN')}</p>
        </div>
      </div>

      {error && (
        <div className="mb-5 p-4 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2 text-[13px] font-medium text-danger">
            <AlertCircle size={17} strokeWidth={1.75} />
            <span>{error}</span>
          </div>
          <button
            type="button"
            onClick={loadHub}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-surface border border-borderline text-[12px] font-semibold text-ink hover:bg-subtle"
          >
            <RefreshCw size={14} strokeWidth={1.75} /> Thử lại
          </button>
        </div>
      )}

      {loading ? (
        <div className="space-y-6">
          <CardSkeleton lines={4} />
          <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-8 gap-3">
            {Array.from({ length: 8 }).map((_, i) => (
              <CardSkeleton key={i} lines={2} />
            ))}
          </div>
          <CardSkeleton lines={5} />
        </div>
      ) : (
        <div className="space-y-7">
          {/* HÀNG 1: HERO ACTION BANNER 2 CỘT EDITORIAL DAYLIGHT (Chào mừng + XP | Thử thách 5 phút cam san hô) */}
          <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <div className="xl:col-span-8 card-paper p-6 flex flex-col justify-between gap-5">
              <div className="space-y-3">
                <div className="flex flex-wrap items-center gap-2 text-[12px]">
                  {level && (
                    <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-primary-soft text-primary font-bold tabular-nums">
                      <Award size={13} strokeWidth={2} />
                      <span>
                        Cấp {level.level_num} • {level.level_title}
                      </span>
                    </span>
                  )}
                  <span className="inline-flex items-center gap-1 text-ink-secondary font-medium tabular-nums">
                    <CalendarCheck2 size={13.5} strokeWidth={1.75} className="text-success" />
                    <span>Chuỗi {overview?.streak_days || 0} ngày</span>
                  </span>
                  {gamification && (
                    <span className="font-mono font-bold text-accent tabular-nums">
                      • {gamification.total_xp} XP
                    </span>
                  )}
                </div>

                <div>
                  <h2 className="font-heading text-[24px] md:text-[26px] font-extrabold text-ink leading-[1.25]">
                    {greeting}, {user?.full_name || 'Học sinh'}
                  </h2>
                  <p className="text-[13.5px] text-ink-secondary mt-1">
                    {focusTask
                      ? `Mục tiêu ưu tiên hôm nay: ${focusTask.title} — ${focusTask.subtitle}`
                      : 'Chọn một môn học bên dưới hoặc mở 20 phòng thí nghiệm ảo để tiếp tục tích lũy XP.'}
                  </p>
                </div>

                {level && (
                  <div className="max-w-md space-y-1">
                    <div className="flex justify-between text-[11.5px] text-ink-muted tabular-nums">
                      <span>Tiến độ lên cấp tiếp theo</span>
                      <span className="font-mono font-semibold text-ink">
                        {gamification.total_xp}/{level.next_level_xp} XP ({level.progress_pct}%)
                      </span>
                    </div>
                    <div className="h-2 w-full rounded-full bg-subtle overflow-hidden">
                      <div
                        className="h-full rounded-full bg-primary transition-all duration-200"
                        style={{ width: `${level.progress_pct}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>

              <div className="no-print flex flex-wrap items-center gap-3">
                <Link
                  to={focusTask?.path || '/student/path'}
                  className="inline-flex items-center gap-2 px-4 py-2.5 rounded-[10px] bg-primary-solid hover:bg-primary-solidhover text-white text-[13.5px] font-semibold transition duration-150"
                >
                  <span>{focusTask?.action_label || 'Mở Cây Lộ trình Kỹ năng'}</span>
                  <ArrowRight size={15} strokeWidth={1.75} />
                </Link>
                <Link
                  to="/student/path"
                  className="inline-flex items-center gap-1.5 px-3.5 py-2.5 rounded-[10px] border border-borderline bg-subtle/60 hover:bg-subtle text-[13px] font-semibold text-ink transition duration-150"
                >
                  <MapIcon size={15} strokeWidth={1.75} className="text-primary" />
                  <span>Xem Bản đồ Kỹ năng</span>
                </Link>
              </div>
            </div>

            {/* Thẻ Daily STEM Sprint 5 Phút nổi bật bằng Cam San hô #EA580C */}
            <div className="no-print xl:col-span-4 card-paper daylight-grid p-6 flex flex-col justify-between gap-4">
              <div className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full bg-accent-soft text-accent text-[11.5px] font-bold">
                    <Flame size={13} strokeWidth={2} />
                    <span>Thử thách 5 phút</span>
                  </span>
                  <span className="font-mono text-[12px] font-bold text-accent tabular-nums">
                    +50 XP
                  </span>
                </div>
                <h3 className="font-heading text-[18px] font-extrabold text-ink leading-snug">
                  {sprintDoneToday
                    ? 'Bạn đã chinh phục Daily Sprint hôm nay!'
                    : 'Đấu trường 5 câu hỏi liên môn hôm nay'}
                </h3>
                <p className="text-[13px] text-ink-secondary leading-relaxed">
                  {sprintDoneToday
                    ? `Kết quả hôm nay: ${gamification.today_sprint.score}/${gamification.today_sprint.total_questions} câu đúng. Mở Đấu trường để xem Bảng Xếp hạng & Huy hiệu.`
                    : 'Kiểm tra phản xạ nhanh qua 5 câu hỏi từ Vật lý, Hóa học, Sinh học, Thiên văn, Tin học, Robotics và Toán.'}
                </p>
              </div>

              <Link
                to="/student/arena"
                className="w-full inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-[10px] bg-accent-solid hover:bg-accent-solidhover text-white text-[13.5px] font-semibold transition duration-150"
              >
                <Flame size={16} strokeWidth={1.75} />
                <span>{sprintDoneToday ? 'Xem Bảng Xếp hạng & Huy hiệu' : 'Bắt đầu 5 phút ngay'}</span>
                <ArrowRight size={15} strokeWidth={1.75} />
              </Link>
            </div>
          </section>

          {/* HÀNG 2: DẢI KHÁM PHÁ 8 MÔN HỌC CHUYÊN SÂU (Compact Discipline Strip) */}
          <section className="space-y-3">
            <div className="flex items-center justify-between gap-2">
              <h2 className="font-heading text-[16.5px] font-bold text-ink">
                Khám phá 8 Môn học STEM Chuyên sâu
              </h2>
              <Link
                to="/curriculum"
                className="no-print text-[12.5px] font-semibold text-primary hover:underline inline-flex items-center gap-1"
              >
                <span>Kho bài học 5E</span>
                <ArrowRight size={14} strokeWidth={1.75} />
              </Link>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-4 xl:grid-cols-8 gap-3">
              {(disciplines.length > 0 ? disciplines : Object.values(DISCIPLINE_META)).map((d) => {
                const color = d.accent_color || d.color || '#1D4ED8';
                const shortLabel = DISCIPLINE_META[d.code]?.shortName || d.name;
                const pct = d.progress_pct ?? 0;
                return (
                  <Link
                    key={d.code}
                    to={`/student/path?discipline=${d.code}`}
                    className="card-paper p-3.5 hover:-translate-y-0.5 hover:border-primary/60 transition duration-150 flex flex-col justify-between gap-2.5"
                  >
                    <div className="flex items-center justify-between gap-1">
                      <DisciplineArt code={d.code} color={color} size={30} />
                      <span className="text-[11px] font-mono font-semibold text-ink-muted tabular-nums">
                        {pct}%
                      </span>
                    </div>
                    <div className="space-y-1.5">
                      <p className="font-heading text-[12.5px] font-bold text-ink leading-tight truncate">
                        {shortLabel}
                      </p>
                      <div className="h-1.5 w-full rounded-full bg-subtle overflow-hidden">
                        <div
                          className="h-full rounded-full"
                          style={{ width: `${Math.max(4, pct)}%`, backgroundColor: color }}
                        />
                      </div>
                    </div>
                  </Link>
                );
              })}
            </div>
          </section>

          {/* HÀNG 3: LƯỚI 12 CỘT (8 Trái 3-Tab | 4 Phải đúng 2 khối gọn) */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
            <section className="xl:col-span-8 card-paper overflow-hidden">
              <div className="no-print px-5 pt-4 pb-3 border-b border-bordersubtle flex flex-wrap items-center justify-between gap-3">
                <div
                  role="tablist"
                  aria-label="Phân tích năng lực và học liệu"
                  className="inline-flex items-center p-1 rounded-[10px] bg-subtle border border-borderline"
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
                        className={`px-3 py-1.5 rounded-lg text-[12.5px] font-semibold transition duration-150 ${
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
                  to="/simulations"
                  className="text-[12.5px] font-semibold text-primary hover:underline inline-flex items-center gap-1"
                >
                  <span>Toàn bộ 20 Phòng Lab</span>
                  <ArrowRight size={14} strokeWidth={1.75} />
                </Link>
              </div>

              {/* TAB 1: Biểu đồ Năng lực 4 trụ cột + Thang Bloom */}
              {activeTab === 'charts' && (
                <div className="p-5 space-y-5">
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <div className="space-y-2">
                      <p className="font-heading text-[14px] font-bold text-ink">
                        Tiến độ & Điểm TB 4 Trụ cột (%)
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
                            <Tooltip contentStyle={tooltipStyle} formatter={(v, n) => [`${v}%`, n]} />
                            <Legend wrapperStyle={{ fontSize: '11.5px', color: chartPalette.axis }} />
                            <Bar dataKey="completionPct" name="Bài học (%)" fill={chartPalette.primary} radius={[4, 4, 0, 0]} />
                            <Bar dataKey="scorePct" name="Điểm TB (%)" fill={chartPalette.accent} radius={[4, 4, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>

                    <div className="space-y-2">
                      <p className="font-heading text-[14px] font-bold text-ink">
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
                            <Tooltip contentStyle={tooltipStyle} formatter={(val) => [`${val}%`, 'Chính xác']} />
                            <Bar dataKey="accuracyPct" name="Chính xác (%)" fill={chartPalette.amber} radius={[4, 4, 0, 0]} maxBarSize={38} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </div>

                  <div className="pt-3 border-t border-bordersubtle text-[12.5px] text-ink-secondary">
                    {pedagogy?.top_error_category ? (
                      <p>
                        <b className="text-danger">Nhóm lỗi cần lưu ý nhất:</b>{' '}
                        {pedagogy.top_error_category.label} ({pedagogy.top_error_category.count} lần —{' '}
                        {pedagogy.top_error_category.pct}%).
                      </p>
                    ) : (
                      <p className="text-ink-muted">
                        Thành thạo Bloom hiện tại: <b className="text-ink">{pedagogy?.overall_mastery_pct ?? 0}%</b> ({overview?.total_submissions || 0} lượt thi • {overview?.total_sim_interactions || 0} phiên Lab).
                      </p>
                    )}
                  </div>
                </div>
              )}

              {/* TAB 2: 4 Phòng Lab mới nổi bật V4.0 */}
              {activeTab === 'labs' && (
                <div className="p-5 grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {featuredSims.map((sim) => (
                    <Link
                      key={sim.sim_id}
                      to={`/simulations/${sim.sim_id}`}
                      className="rounded-[10px] border border-borderline overflow-hidden hover:border-primary/60 transition duration-150 bg-surface flex flex-col"
                    >
                      <SimulationThumbnail simType={sim.sim_type} className="w-full h-28" />
                      <div className="p-3.5 space-y-1">
                        <span className="text-[11px] font-semibold text-primary">
                          {sim.discipline_name || sim.subject_code}
                        </span>
                        <p className="font-heading text-[13.5px] font-bold text-ink leading-snug">
                          {sim.title}
                        </p>
                      </div>
                    </Link>
                  ))}
                </div>
              )}

              {/* TAB 3: Bài học 5E gần đây */}
              {activeTab === 'recent' && (
                <div className="divide-y divide-bordersubtle">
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
                              <span className="w-2 h-2 rounded-full" style={{ backgroundColor: subMeta.accentVar }} />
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
                            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] font-semibold text-ink"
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

            {/* CỘT PHẢI (4/12): Đúng 2 khối cô đọng — (1) Hàng đợi SM-2 & Câu sai | (2) Nhận xét AI */}
            <div className="xl:col-span-4 space-y-5">
              <section className="card-paper p-5 space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <h2 className="font-heading text-[15px] font-bold text-ink">
                    Hàng đợi SM-2 & Câu sai
                  </h2>
                  <span className="text-[11.5px] font-mono text-ink-muted tabular-nums">
                    {dueCount + pendingMistakes} mục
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
                          {dueCount > 0 ? `${dueCount} thẻ đến hạn ôn hôm nay` : 'Đã hoàn thành lịch hôm nay'}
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
                            ? `${pendingMistakes} câu cần khắc phục`
                            : 'Không còn câu sai tồn đọng'}
                        </p>
                      </div>
                    </div>
                    <ArrowRight size={14} strokeWidth={1.75} className="text-ink-muted shrink-0" />
                  </Link>
                </div>

                <Link
                  to={pendingMistakes > 0 ? '/student/mistakes' : '/student/review'}
                  className="no-print w-full inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-[10px] border border-borderline bg-subtle hover:bg-surface text-[12.5px] font-semibold text-ink transition duration-150"
                >
                  <span>{pendingMistakes > 0 ? 'Khắc phục câu sai ngay' : 'Mở phiên ôn SM-2 (+10 XP)'}</span>
                  <ArrowRight size={14} strokeWidth={1.75} />
                </Link>
              </section>

              <section className="card-paper p-5 space-y-3 print-break-inside-avoid">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <Sparkles size={15} strokeWidth={1.75} className="text-ai" />
                    <h2 className="font-heading text-[15px] font-bold text-ink">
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
                      <span className={`px-2 py-0.5 rounded-full font-semibold border ${compMeta.badgeClass}`}>
                        {compMeta.label}
                      </span>
                      <span className="text-ink-secondary truncate">{latestRec.topic_title}</span>
                    </div>
                    <p className="text-[13px] text-ink-secondary leading-relaxed line-clamp-5">
                      {latestRec.ai_feedback}
                    </p>
                  </div>
                ) : (
                  <p className="text-[13px] text-ink-secondary leading-relaxed">
                    Hoàn thành một đề kiểm tra để hệ thống phân tích năng lực và gợi ý lộ trình học tập riêng.
                  </p>
                )}
              </section>
            </div>
          </div>
          {/* HÀNG 4 (V5.0): BẢN ĐỒ NHIỆT CHUYÊN CẦN 12 TUẦN & NHIỆM VỤ LỚP SẮP ĐẾN HẠN */}
          {portfolio && (
            <section className="grid grid-cols-1 xl:grid-cols-12 gap-5 items-start">
              <div className="xl:col-span-8 card-paper p-5 space-y-3">
                <ActivityHeatmap
                  days={portfolio.activity_heatmap}
                  totalActivities={portfolio.total_activities_84d}
                  activeDays={portfolio.active_days_84d}
                  compact
                />
                <div className="no-print pt-2 border-t border-bordersubtle flex justify-end">
                  <Link
                    to="/student/portfolio"
                    className="inline-flex items-center gap-1 text-[12.5px] font-semibold text-primary hover:underline"
                  >
                    <span>Mở Học bạ STEM & Chứng nhận A4</span>
                    <ArrowRight size={14} strokeWidth={1.75} />
                  </Link>
                </div>
              </div>

              <div className="xl:col-span-4 card-paper p-5 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-1.5">
                    <ClipboardList size={15.5} strokeWidth={1.75} className="text-primary" />
                    <h2 className="font-heading text-[14.5px] font-bold text-ink">
                      Nhiệm vụ Lớp học STEM
                    </h2>
                  </div>
                  <Link
                    to="/classrooms"
                    className="no-print text-[12px] font-semibold text-primary hover:underline"
                  >
                    Tất cả lớp
                  </Link>
                </div>

                {portfolio.upcoming_assignments?.length > 0 ? (
                  <div className="divide-y divide-bordersubtle">
                    {portfolio.upcoming_assignments.slice(0, 3).map((asg) => (
                      <Link
                        key={asg.assignment_id}
                        to={`/classrooms/${asg.class_id}`}
                        className="py-2.5 block hover:text-primary transition duration-150 space-y-0.5"
                      >
                        <p className="text-[13px] font-semibold text-ink truncate">{asg.title}</p>
                        <p className="inline-flex items-center gap-1.5 text-[11.5px] text-ink-muted tabular-nums">
                          <Clock size={12} />
                          <span>{asg.class_name}</span>
                          <span>•</span>
                          <span>{asg.my_status?.label || 'Đang thực hiện'}</span>
                        </p>
                      </Link>
                    ))}
                  </div>
                ) : (
                  <p className="text-[12.5px] text-ink-secondary">
                    Chưa có nhiệm vụ lớp sắp đến hạn. Tham gia lớp bằng mã giáo viên cấp (VD: <code className="font-mono font-bold">NCT-10A1</code>).
                  </p>
                )}
              </div>
            </section>
          )}
        </div>
      )}
    </AppShell>
  );
}
