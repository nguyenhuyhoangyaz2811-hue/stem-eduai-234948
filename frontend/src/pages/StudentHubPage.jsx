import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Award,
  BookMarked,
  Brain,
  BrainCircuit,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ClipboardList,
  Clock,
  Code2,
  Compass,
  FileText,
  Flame,
  FlaskConical,
  GraduationCap,
  Languages,
  Map as MapIcon,
  RefreshCw,
  Sparkles,
  TrendingUp,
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
import PageSkeleton from '../components/UI/PageSkeleton';
import StemMascot from '../components/UI/StemMascot';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';
import api, { getMyMLPrediction, getMyMLRecommendations } from '../services/api';
import {
  APP_RELEASE_LABEL,
  COMPETENCY_META,
  DISCIPLINE_BLURBS,
  DISCIPLINE_META,
  KHTN_DISCIPLINES,
  SUBJECT_META,
  THCS_MAX_GRADE,
  formatDateVN,
  getChartPalette,
  getDisciplineColor,
  getEducationLevel,
  getGreetingByHour,
  getTextbookName,
} from '../constants/stemConstants';

const HUB_TABS = [
  { id: 'charts', label: 'Tiến độ & Biểu đồ Bloom' },
  { id: 'labs', label: 'Phòng Lab Nổi bật' },
  { id: 'recent', label: 'Bài học gần đây' },
];

const FEATURED_LAB_TYPES = ['WAVE_INTERFERENCE', 'DNA_TRANSCRIPTION', 'PROBABILITY_GALTON', 'PID_CONTROLLER'];

// 5 ô câu hỏi liên môn của Đấu trường 5 phút
const SPRINT_SLOTS = [
  { code: 'PHYSICS', label: 'Lý' },
  { code: 'CHEMISTRY', label: 'Hóa' },
  { code: 'BIOLOGY', label: 'Sinh' },
  { code: 'COMPUTER_SCIENCE', label: 'Tin' },
  { code: 'APPLIED_MATH', label: 'Toán' },
];

// Dải lối tắt nhanh đa lĩnh vực (STEM · Lập trình · Tiếng Anh · Tài liệu AI)
const QUICK_JUMP_ITEMS = [
  {
    to: '/coding',
    title: 'Học Lập trình',
    sub: 'Python, C, C++, Java & Web',
    Icon: Code2,
    boxCls: 'bg-emerald-500 text-white border-emerald-700 shadow-[0_3px_0_0_#047857]',
    accent: '#059669',
    darkAccent: '#34D399',
  },
  {
    to: '/english',
    title: 'Tiếng Anh & Luyện nói',
    sub: 'Lớp 1–12 · Giao tiếp · IELTS',
    Icon: Languages,
    boxCls: 'bg-orange-500 text-white border-orange-700 shadow-[0_3px_0_0_#C2410C]',
    accent: '#EA580C',
    darkAccent: '#FB923C',
  },
  {
    to: '/simulations',
    title: '20 Phòng Thí nghiệm',
    sub: 'Mô phỏng Canvas 60 FPS',
    Icon: FlaskConical,
    boxCls: 'bg-primary-solid text-white border-primary-lip shadow-[0_3px_0_0_var(--color-primary-lip)]',
    accent: '#2563EB',
    darkAccent: '#60A5FA',
  },
  {
    to: '/documents',
    title: 'Tài liệu AI (PDF/Word)',
    sub: 'Tóm tắt & tạo thẻ SM-2',
    Icon: FileText,
    boxCls: 'bg-amber-400 text-[#1A1D26] border-amber-700 shadow-[0_3px_0_0_#B45309]',
    accent: '#D97706',
    darkAccent: '#FBBF24',
  },
];

// Biểu đồ cột: lề dưới 16px + chiều cao 240px để nhãn trục hoành không bị cắt sát mép khung
const CHART_HEIGHT = 240;
const CHART_MARGIN = { top: 12, right: 12, left: -14, bottom: 16 };

export default function StudentHubPage() {
  const { user, openGradeModal } = useAuth();
  const { isDark } = useTheme();
  const chartPalette = useMemo(() => getChartPalette(isDark), [isDark]);

  const [overview, setOverview] = useState(null);
  const [pedagogy, setPedagogy] = useState(null);
  const [gamification, setGamification] = useState(null);
  const [pathData, setPathData] = useState(null);
  const [portfolio, setPortfolio] = useState(null);
  const [mlPred, setMlPred] = useState(null);
  const [mlRecs, setMlRecs] = useState(null);
  const [showShapDetails, setShowShapDetails] = useState(false);
  const [sims, setSims] = useState([]);
  const [activeTab, setActiveTab] = useState('charts');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadHub = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [ovRes, pedRes, gmRes, lpRes, simRes, pfRes, mlRes, recRes] = await Promise.all([
        api.get('/student/overview'),
        api.get('/student/pedagogy-profile'),
        api.get('/student/gamification').catch(() => ({ data: null })),
        api.get('/student/learning-path').catch(() => ({ data: null })),
        api.get('/simulations').catch(() => ({ data: [] })),
        api.get('/student/portfolio').catch(() => ({ data: null })),
        getMyMLPrediction().catch(() => null),
        getMyMLRecommendations().catch(() => null),
      ]);
      setOverview(ovRes.data);
      setPedagogy(pedRes.data);
      setGamification(gmRes.data);
      setPathData(lpRes.data);
      setSims(Array.isArray(simRes.data) ? simRes.data : []);
      setPortfolio(pfRes.data);
      setMlPred(mlRes);
      setMlRecs(recRes);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không tải được dữ liệu góc học tập cá nhân.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHub();
    // Tải lại toàn bộ dữ liệu khi học sinh đổi khối lớp hoặc bộ SGK (không cần F5)
  }, [loadHub, user?.grade_level, user?.preferred_textbook]);

  const gradeLevel = Number(user?.grade_level) || null;
  const eduLevel = overview?.education_level || getEducationLevel(gradeLevel);
  const isThcs = eduLevel === 'THCS';
  const textbookCode = overview?.preferred_textbook || user?.preferred_textbook || 'KNTT';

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
      // Ưu tiên số bài theo cấp học hiện tại; nếu cấp này chưa có bài thì dùng tổng toàn hệ thống
      const total = sp.level_total_lessons > 0 ? sp.level_total_lessons : sp.total_lessons;
      const done = sp.level_total_lessons > 0 ? sp.level_completed_lessons : sp.completed_lessons;
      const pct = total > 0 ? Math.round((done / total) * 100) : 0;
      const scorePct = sp.attempts > 0 ? Math.round(Number(sp.avg_score || 0) * 10) : 0;
      return { code: sp.code, completionPct: pct, scorePct };
    });
  }, [overview]);

  // Số bài đã xong / tổng bài của từng môn trong cấp học đang chọn (THCS 6–9 hoặc THPT 10–12)
  const disciplineStats = useMemo(() => {
    const stats = {};
    (pathData?.nodes || []).forEach((node) => {
      const code = node.discipline_code;
      if (!stats[code]) stats[code] = { total: 0, done: 0, allTotal: 0, allDone: 0 };
      const entry = stats[code];
      entry.allTotal += 1;
      if (node.is_completed) entry.allDone += 1;
      const inLevel = isThcs ? node.grade_level <= THCS_MAX_GRADE : node.grade_level > THCS_MAX_GRADE;
      if (inLevel) {
        entry.total += 1;
        if (node.is_completed) entry.done += 1;
      }
    });
    return stats;
  }, [pathData, isThcs]);

  const bloomChartData = useMemo(() => {
    return (pedagogy?.bloom_profile || []).map((item) => ({
      label: item.label,
      accuracyPct: item.accuracy_pct,
    }));
  }, [pedagogy]);

  const tooltipStyle = {
    backgroundColor: chartPalette.tooltipBg,
    border: `2px solid ${chartPalette.tooltipBorder}`,
    color: chartPalette.tooltipText,
    borderRadius: '12px',
    fontSize: '12.5px',
    fontWeight: 600,
    padding: '8px 12px',
    boxShadow: isDark ? '0 8px 20px -4px rgba(0,0,0,0.5)' : '0 4px 12px -2px rgba(26,29,38,0.12)',
  };
  const tooltipCursor = { fill: chartPalette.grid, fillOpacity: 0.45 };

  const totalXp = Number(gamification?.total_xp ?? 0);
  const levelFloorXp = Number(level?.current_level_xp ?? 0);
  const levelCeilXp = Number(level?.next_level_xp ?? levelFloorXp + 120);
  const levelSpanXp = Math.max(1, levelCeilXp - levelFloorXp);
  const xpInCurrentLevel = Math.min(levelSpanXp, Math.max(0, totalXp - levelFloorXp));
  const xpProgressPct = level
    ? Math.max(
        0,
        Math.min(100, Number(level.progress_pct ?? Math.round((xpInCurrentLevel / levelSpanXp) * 100)))
      )
    : 0;
  const xpRemaining = level ? Math.max(0, levelCeilXp - totalXp) : 0;
  const xpBarWidth = xpProgressPct > 0 ? Math.max(3, xpProgressPct) : 0;
  const sprintScore = gamification?.today_sprint?.score ?? 0;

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
            <p className="font-bold text-primary">STEM-EduAI {APP_RELEASE_LABEL} — HỒ SƠ TIẾN ĐỘ HỌC TẬP CÁ NHÂN</p>
            <p className="text-ink-secondary">
              Học sinh: {user?.full_name} (@{user?.username}) •{' '}
              {gradeLevel ? `Lớp ${gradeLevel} • ${eduLevel} • SGK ${getTextbookName(textbookCode)}` : 'THCS/THPT'}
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
        <PageSkeleton variant="dashboard" />
      ) : (
        <div className="space-y-7">
          {/* HÀNG 1: HERO CHÀO MỪNG TACTILE PLAYFUL 2 CỘT (Gấu trúc Pando + XP mật ong | Đấu trường 5 phút chấm bi) */}
          <section className="grid grid-cols-1 xl:grid-cols-12 gap-5">
            <div className="xl:col-span-8 card-tactile p-4 sm:p-6 flex flex-col justify-between gap-5">
              <div className="space-y-4">
                <div className="flex flex-wrap items-center gap-2 text-[12px]">
                  {level && (
                    <span className="pill-playful px-2.5 py-0.5 bg-primary-soft border-primary/45 text-primary">
                      <Award size={13.5} strokeWidth={2.2} aria-hidden="true" />
                      <span>
                        Cấp {level.level_num} • {level.level_title}
                      </span>
                    </span>
                  )}
                  {gamification && (
                    <span className="pill-playful px-2.5 py-0.5 bg-amberbrand-soft border-amber-400/70 dark:border-amber-500/45 text-ai">
                      <Sparkles size={13} strokeWidth={2.2} aria-hidden="true" />
                      <span>{totalXp} XP</span>
                    </span>
                  )}
                  {/* Trên <lg Header ẩn pill Chuỗi ngày nên hiển thị gọn tại Hero; từ lg+ tránh lặp với Header */}
                  <span className="pill-playful lg:hidden px-2.5 py-0.5 bg-accent-soft border-orange-300 dark:border-orange-500/45 text-accent">
                    <Flame size={13.5} strokeWidth={2.2} aria-hidden="true" />
                    <span>Chuỗi {overview?.streak_days || 0} ngày</span>
                  </span>
                  {gradeLevel && (
                    <button
                      type="button"
                      onClick={openGradeModal}
                      title="Đổi khối lớp và bộ sách giáo khoa"
                      className="no-print inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg border border-borderline bg-subtle/70 hover:bg-subtle hover:border-primary/60 text-[12px] font-medium text-ink-secondary hover:text-primary cursor-pointer transition duration-150"
                    >
                      <GraduationCap size={13.5} strokeWidth={2} className="text-primary shrink-0" aria-hidden="true" />
                      <span className="truncate max-w-[180px] sm:max-w-none">
                        SGK {getTextbookName(textbookCode)}
                      </span>
                      <span className="font-bold text-primary shrink-0">· Đổi lớp / SGK</span>
                    </button>
                  )}
                </div>

                <div className="flex items-start gap-4">
                  <StemMascot
                    size="md"
                    mood={(overview?.streak_days || 0) >= 2 ? 'cheer' : 'wave'}
                    className="hidden sm:inline-flex shrink-0 mt-0.5"
                  />
                  <div className="min-w-0 flex-1">
                    <h2 className="font-heading text-[22px] sm:text-[24px] md:text-[27px] font-extrabold text-ink leading-[1.2]">
                      {greeting}, {user?.full_name || 'Học sinh'}!
                    </h2>
                    <p className="text-[14px] text-ink-secondary mt-1.5 leading-[1.6] max-w-2xl">
                      {focusTask
                        ? `Mục tiêu ưu tiên hôm nay: ${focusTask.title} — ${focusTask.subtitle}`
                        : 'Chọn một môn học bên dưới hoặc mở 20 phòng thí nghiệm ảo để tiếp tục tích lũy XP.'}
                    </p>
                  </div>
                </div>

                {level && (
                  <div className="max-w-xl space-y-1.5">
                    <div className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-1 text-[12px] text-ink-secondary tabular-nums">
                      <span className="font-heading font-extrabold text-ink">
                        Tiến độ Cấp {level.level_num}: {xpProgressPct}%{' '}
                        <span className="font-sans font-medium text-ink-muted">
                          ({xpInCurrentLevel}/{levelSpanXp} XP chặng này)
                        </span>
                      </span>
                      <span className="font-medium whitespace-nowrap">
                        Tổng <b className="text-ink">{totalXp} / {levelCeilXp} XP</b>
                        {xpRemaining > 0 ? ` · Còn ${xpRemaining} XP` : ''}
                      </span>
                    </div>
                    <div
                      role="progressbar"
                      aria-valuenow={xpProgressPct}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-label={`Tiến độ Cấp ${level.level_num}: đạt ${xpProgressPct}%, tức ${xpInCurrentLevel} trên ${levelSpanXp} XP chặng này, tổng ${totalXp} trên ${levelCeilXp} XP`}
                      className="progress-tactile-track"
                    >
                      <div
                        className="progress-tactile-fill bg-amber-500"
                        style={{ width: `${xpBarWidth}%` }}
                      />
                    </div>
                  </div>
                )}
              </div>

              <div className="no-print flex flex-wrap items-center gap-3">
                <Link
                  to={dueCount > 0 ? '/student/review' : focusTask?.path || '/student/path'}
                  className="btn-tactile-primary px-4 py-2.5 text-[13.5px]"
                >
                  <Brain size={16} strokeWidth={2.1} aria-hidden="true" />
                  <span>{dueCount > 0 ? 'Ôn tập ngay' : focusTask?.action_label || 'Mở Lộ trình Kỹ năng'}</span>
                  {dueCount > 0 && (
                    <span className="px-1.5 py-0.5 rounded-md bg-white/25 text-[11.5px] tabular-nums">{dueCount} thẻ</span>
                  )}
                </Link>
                <Link
                  to="/student/path"
                  className="btn-tactile-secondary px-4 py-2.5 text-[13.5px]"
                >
                  <MapIcon size={16} strokeWidth={2.1} className="text-primary" aria-hidden="true" />
                  <span>Xem Bản đồ Kỹ năng</span>
                </Link>
              </div>
            </div>

            {/* Thẻ Daily STEM Sprint 5 Phút nền sổ tay chấm bi ấm + nút cam san hô tactile */}
            <div className="no-print xl:col-span-4 card-tactile bg-dot-notebook p-4 sm:p-6 flex flex-col justify-between gap-4">
              <div className="space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <span className="pill-playful px-2.5 py-0.5 bg-surface border-orange-300 dark:border-orange-500/45 text-accent text-[11.5px]">
                    <Flame size={13.5} strokeWidth={2.2} aria-hidden="true" />
                    <span>Thử thách 5 phút</span>
                  </span>
                  <span className="pill-playful px-2 py-0.5 bg-amberbrand-soft border-amber-400/70 dark:border-amber-500/45 text-ai font-mono text-[11.5px]">
                    +50 XP
                  </span>
                </div>
                <h3 className="font-heading text-[19px] font-extrabold text-ink leading-snug">
                  {sprintDoneToday
                    ? 'Bạn đã chinh phục Daily Sprint hôm nay'
                    : 'Đấu trường 5 câu hỏi liên môn'}
                </h3>
                <p className="text-[13px] text-ink-secondary leading-relaxed">
                  {sprintDoneToday
                    ? `Kết quả hôm nay: ${sprintScore}/${gamification.today_sprint.total_questions} câu đúng. Mở Đấu trường để xem Bảng xếp hạng và Huy hiệu.`
                    : 'Luyện phản xạ nhanh qua 5 câu hỏi tổng hợp liên môn STEM, mỗi lượt chỉ 5 phút.'}
                </p>
              </div>

              <ol aria-label="5 câu hỏi liên môn hôm nay" className="grid grid-cols-5 gap-2">
                {SPRINT_SLOTS.map((slot, idx) => {
                  const color = getDisciplineColor(slot.code, isDark);
                  const answeredRight = sprintDoneToday && idx < sprintScore;
                  return (
                    <li
                      key={slot.code}
                      className="flex flex-col items-center justify-center gap-1.5 py-2.5 px-1 rounded-[12px] border-2 border-borderline border-b-[3px] border-b-borderstrong bg-surface"
                    >
                      {sprintDoneToday ? (
                        <CheckCircle2
                          size={15}
                          strokeWidth={2.2}
                          className={answeredRight ? 'text-success' : 'text-ink-muted'}
                          aria-hidden="true"
                        />
                      ) : (
                        <span
                          className="w-3 h-3 rounded-full border border-black/15 dark:border-white/25"
                          style={{ backgroundColor: color }}
                          aria-hidden="true"
                        />
                      )}
                      <span className="font-heading text-[11.5px] font-extrabold text-ink leading-none">
                        {slot.label}
                      </span>
                    </li>
                  );
                })}
              </ol>

              <div className="pt-3 border-t border-borderline/75 flex items-center justify-between gap-3">
                <Link
                  to="/student/arena"
                  className="btn-tactile-accent px-4 py-2.5 text-[13.5px]"
                >
                  <Flame size={15.5} strokeWidth={2.2} aria-hidden="true" />
                  <span>{sprintDoneToday ? 'Xem Bảng xếp hạng' : 'Bắt đầu 5 phút'}</span>
                  <ArrowRight size={15} strokeWidth={2.2} aria-hidden="true" />
                </Link>
                <span className="text-[12px] font-heading font-extrabold text-ink-secondary tabular-nums whitespace-nowrap">
                  {sprintDoneToday ? `${sprintScore}/5 đúng` : '5 câu · 5 phút'}
                </span>
              </div>
            </div>
          </section>

          {/* DẢI LỐI TẮT NHANH ĐA LĨNH VỰC (1 CÚ CLICK SANG LẬP TRÌNH · TIẾNG ANH · PHÒNG LAB · TÀI LIỆU AI) */}
          <section aria-label="Lối tắt nhanh đa lĩnh vực" className="no-print grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
            {QUICK_JUMP_ITEMS.map((item) => {
              const IconComp = item.Icon;
              const jumpAccent = isDark ? item.darkAccent : item.accent;
              return (
                <Link
                  key={item.to}
                  to={item.to}
                  style={{ '--card-accent': jumpAccent }}
                  className="card-tactile card-interactive group p-3.5 flex items-center gap-3"
                >
                  <span
                    className={`w-10 h-10 rounded-[12px] border-2 flex items-center justify-center shrink-0 transition-transform duration-150 group-hover:scale-[1.03] ${item.boxCls}`}
                  >
                    <IconComp size={19} strokeWidth={2.1} aria-hidden="true" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="font-heading text-[14px] font-extrabold text-ink truncate leading-tight">
                      {item.title}
                    </p>
                    <p className="text-[11.5px] text-ink-secondary truncate mt-0.5">{item.sub}</p>
                  </div>
                </Link>
              );
            })}
          </section>

          {/* HÀNG 2: LƯỚI 8 MÔN HỌC STEM 4 CỘT × 2 HÀNG (TACTILE SUBJECT TILES) */}
          <section className="space-y-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-baseline gap-2.5">
                <h2 className="font-heading text-[18px] font-extrabold text-ink leading-[1.3]">
                  Khám phá 8 Môn học STEM
                </h2>
                {gradeLevel && (
                  <span className="text-[12.5px] font-medium text-ink-muted">
                    Chương trình Lớp {gradeLevel} • {eduLevel}
                  </span>
                )}
              </div>
              <Link
                to="/curriculum"
                className="no-print text-[13px] font-heading font-extrabold text-primary hover:underline inline-flex items-center gap-1"
              >
                <span>Kho bài học 5E</span>
                <ArrowRight size={14} strokeWidth={2.2} aria-hidden="true" />
              </Link>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
              {(disciplines.length > 0 ? disciplines : Object.values(DISCIPLINE_META)).map((d) => {
                const meta = DISCIPLINE_META[d.code] || {};
                const color = getDisciplineColor(d.code, isDark, d.accent_color);
                const iconBadgeClass = meta.iconBadgeClass || 'bg-primary-soft border-primary/50';
                const iconLip = isDark ? meta.lipDark || color : meta.lipLight || color;
                const shortLabel = meta.shortName || d.name;
                const blurb = DISCIPLINE_BLURBS[d.code] || d.name;
                const stat = disciplineStats[d.code];
                const totalCount =
                  stat && stat.total > 0
                    ? stat.total
                    : stat?.allTotal || d.lesson_count || 0;
                const doneCount =
                  stat && stat.total > 0
                    ? stat.done
                    : stat?.allDone ?? d.completed_lessons ?? 0;
                const pct =
                  totalCount > 0 ? Math.round((doneCount / totalCount) * 100) : d.progress_pct ?? 0;
                const isKhtnSub = isThcs && KHTN_DISCIPLINES.includes(d.code);
                const statusBadge =
                  pct >= 100
                    ? { label: 'Hoàn thành', cls: 'bg-success-soft text-success border-emerald-400/70 dark:border-emerald-500/45' }
                    : pct > 0
                      ? { label: 'Đang học', cls: 'bg-primary-soft text-primary border-primary/45' }
                      : { label: 'Sẵn sàng', cls: 'bg-subtle dark:bg-[#111624]/85 text-ink-secondary border-borderline' };

                return (
                  <Link
                    key={d.code}
                    to={`/student/path?discipline=${d.code}`}
                    style={{ '--card-accent': color }}
                    className="card-tactile card-interactive subject-tile group p-4 flex flex-col justify-between gap-3.5"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <span
                        className={`w-11 h-11 rounded-[12px] border-2 ${iconBadgeClass} flex items-center justify-center shrink-0 transition-transform duration-150 group-hover:scale-[1.04]`}
                        style={{ boxShadow: `0 3px 0 0 ${iconLip}` }}
                      >
                        <DisciplineArt code={d.code} color={color} size={27} />
                      </span>
                      <div className="flex flex-col items-end gap-1">
                        <span className={`px-2 py-0.5 rounded-full border text-[10.5px] font-heading font-extrabold leading-none ${statusBadge.cls}`}>
                          {statusBadge.label}
                        </span>
                        <span className="text-[11px] font-mono font-bold text-ink-muted tabular-nums">
                          {totalCount > 0 ? `${doneCount}/${totalCount} bài` : `${pct}%`}
                        </span>
                      </div>
                    </div>

                    <div className="space-y-1 min-w-0">
                      <div className="flex items-center gap-1.5 flex-wrap">
                        <p className="font-heading text-[15.5px] font-extrabold text-ink leading-[1.3] truncate">
                          {shortLabel}
                        </p>
                        {isKhtnSub && (
                          <span className="px-1.5 py-0.5 rounded-md bg-subtle dark:bg-[#111624]/80 border border-borderline text-[10.5px] font-bold text-ink-secondary leading-none">
                            Thuộc KHTN
                          </span>
                        )}
                      </div>
                      <p className="text-[12.5px] text-ink-secondary leading-snug truncate">
                        {blurb}
                      </p>
                    </div>

                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between text-[11.5px] text-ink-muted tabular-nums">
                        <span>Tiến độ</span>
                        <span className="font-heading font-extrabold text-ink">{pct}%</span>
                      </div>
                      <div
                        role="progressbar"
                        aria-valuenow={pct}
                        aria-valuemin={0}
                        aria-valuemax={100}
                        aria-label={`Tiến độ môn ${shortLabel}: ${pct}%`}
                        className="h-2 w-full rounded-full bg-subtle dark:bg-[#111624] border border-borderline/80 overflow-hidden"
                      >
                        <div
                          className="h-full rounded-full transition-all duration-200 ease-out"
                          style={{ width: `${pct > 0 ? Math.max(8, pct) : 0}%`, backgroundColor: color }}
                        />
                      </div>
                    </div>
                  </Link>
                );
              })}
            </div>
          </section>

          {/* LỘ TRÌNH AI GỢI Ý CÁ NHÂN HÓA HÔM NAY (HYBRID ML RECOMMENDER — TOP 5) */}
          {mlRecs?.recommendations?.length > 0 && (
            <section aria-label="Lộ trình AI gợi ý hôm nay" className="no-print card-tactile p-5 space-y-3.5">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div className="space-y-0.5 min-w-0">
                  <div className="flex flex-wrap items-center gap-2">
                    <Compass size={17} strokeWidth={2.2} className="text-primary shrink-0" aria-hidden="true" />
                    <h2 className="font-heading text-[16.5px] font-extrabold text-ink leading-tight">
                      Lộ trình AI Gợi ý cho bạn hôm nay
                    </h2>
                    <span className="pill-playful px-2 py-0.5 bg-primary-soft border-primary/40 text-primary text-[11px]">
                      Top {mlRecs.recommendations.length} ưu tiên
                    </span>
                  </div>
                  <p className="text-[12.5px] text-ink-secondary leading-relaxed">
                    {mlRecs.strategy_summary_vi}
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-3">
                {mlRecs.recommendations.map((rec, idx) => (
                  <Link
                    key={`${rec.type}-${idx}`}
                    to={rec.target_route || '/student/path'}
                    className="group rounded-[14px] border-2 border-borderline border-b-[3px] border-b-borderstrong bg-surface hover:border-primary/65 p-3.5 flex flex-col justify-between gap-2.5 transition duration-150"
                  >
                    <div className="space-y-2 min-w-0">
                      <div className="flex items-center justify-between gap-1.5 text-[10.5px] tabular-nums">
                        <span className="px-2 py-0.5 rounded-full bg-subtle border border-borderline font-heading font-extrabold text-ink-secondary truncate">
                          {rec.badge}
                        </span>
                        <span className="px-1.5 py-0.5 rounded-md bg-success-soft text-success border border-emerald-400/60 font-mono font-bold shrink-0">
                          {rec.match_score}%
                        </span>
                      </div>
                      <p className="font-heading text-[13px] font-extrabold text-ink group-hover:text-primary leading-snug line-clamp-2">
                        {rec.title}
                      </p>
                      <p className="text-[11.5px] text-ink-secondary leading-snug line-clamp-3">
                        {rec.reason_vi}
                      </p>
                    </div>
                    <div className="pt-2 border-t border-bordersubtle flex items-center justify-between text-[11.5px] font-heading font-extrabold text-primary">
                      <span>Thực hiện ngay</span>
                      <ArrowRight size={13.5} strokeWidth={2.2} className="transition-transform duration-150 group-hover:translate-x-0.5" />
                    </div>
                  </Link>
                ))}
              </div>
            </section>
          )}

          {/* HÀNG 3: LƯỚI 12 CỘT (8 Trái 3-Tab | 4 Phải đúng 2 khối gọn) */}
          <div className="grid grid-cols-1 xl:grid-cols-12 gap-6 items-start">
            <section className="xl:col-span-8 card-paper overflow-hidden">
              <div className="no-print px-4 sm:px-5 pt-4 pb-3 border-b border-bordersubtle flex flex-wrap items-center justify-between gap-3">
                <div
                  role="tablist"
                  aria-label="Phân tích năng lực và học liệu"
                  className="flex flex-wrap sm:inline-flex items-center gap-0.5 p-1 rounded-[10px] bg-subtle border border-borderline max-w-full"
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
                        className={`px-3 py-1.5 rounded-lg text-[12.5px] font-semibold cursor-pointer transition duration-150 ${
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

              {/* TAB 1: Biểu đồ Năng lực 4 trụ cột + 4 mức nhận thức Bộ GD&ĐT */}
              {activeTab === 'charts' && (
                <div className="p-5 space-y-5">
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                    <div className="space-y-2.5">
                      <p className="font-heading text-[14.5px] font-bold text-ink">
                        Tiến độ &amp; Điểm TB 4 Trụ cột (%)
                      </p>
                      <div className="w-full" style={{ height: CHART_HEIGHT }}>
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={subjectChartData} margin={CHART_MARGIN} barGap={6}>
                            <CartesianGrid
                              strokeDasharray="3 3"
                              vertical={false}
                              stroke={chartPalette.grid}
                              strokeOpacity={0.75}
                            />
                            <XAxis
                              dataKey="code"
                              tick={{ fontSize: 12, fill: chartPalette.axis }}
                              tickLine={false}
                              axisLine={{ stroke: chartPalette.border }}
                              dy={6}
                            />
                            <YAxis
                              domain={[0, 100]}
                              unit="%"
                              tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                              tickLine={false}
                              axisLine={false}
                            />
                            <Tooltip
                              contentStyle={tooltipStyle}
                              cursor={tooltipCursor}
                              formatter={(v, n) => [`${v}%`, n]}
                            />
                            <Legend
                              verticalAlign="top"
                              align="right"
                              height={28}
                              iconType="circle"
                              iconSize={8}
                              wrapperStyle={{ fontSize: '12px', color: chartPalette.axis }}
                            />
                            <Bar
                              dataKey="completionPct"
                              name="Bài học (%)"
                              fill={chartPalette.primary}
                              barSize={22}
                              radius={[8, 8, 0, 0]}
                            />
                            <Bar
                              dataKey="scorePct"
                              name="Điểm TB (%)"
                              fill={chartPalette.accent}
                              barSize={22}
                              radius={[8, 8, 0, 0]}
                            />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    </div>

                    <div className="space-y-2.5">
                      <p className="font-heading text-[14.5px] font-bold text-ink">
                        Tỷ lệ đúng theo 4 mức nhận thức
                      </p>
                      <div className="w-full" style={{ height: CHART_HEIGHT }}>
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={bloomChartData} margin={CHART_MARGIN}>
                            <CartesianGrid
                              strokeDasharray="3 3"
                              vertical={false}
                              stroke={chartPalette.grid}
                              strokeOpacity={0.75}
                            />
                            <XAxis
                              dataKey="label"
                              interval={0}
                              tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                              tickLine={false}
                              axisLine={{ stroke: chartPalette.border }}
                              dy={6}
                            />
                            <YAxis
                              domain={[0, 100]}
                              unit="%"
                              tick={{ fontSize: 11.5, fill: chartPalette.axis }}
                              tickLine={false}
                              axisLine={false}
                            />
                            <Tooltip
                              contentStyle={tooltipStyle}
                              cursor={tooltipCursor}
                              formatter={(val) => [`${val}%`, 'Chính xác']}
                            />
                            <Bar
                              dataKey="accuracyPct"
                              name="Chính xác (%)"
                              fill={chartPalette.amber}
                              barSize={28}
                              radius={[8, 8, 0, 0]}
                            />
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

              {mlPred && (
                <section className="card-paper p-5 space-y-3.5 print-break-inside-avoid">
                  <div className="flex items-center justify-between gap-2">
                    <div className="flex items-center gap-1.5 min-w-0">
                      <BrainCircuit size={15.5} strokeWidth={1.75} className="text-primary shrink-0" />
                      <h2 className="font-heading text-[15px] font-bold text-ink truncate">
                        Dự báo Năng lực ML
                      </h2>
                    </div>
                    <span
                      className={`px-2 py-0.5 rounded-full text-[11px] font-bold border shrink-0 ${
                        mlPred.risk_level === 'HIGH_RISK'
                          ? 'bg-danger-soft text-danger border-red-300 dark:border-red-800'
                          : mlPred.risk_level === 'MEDIUM_RISK'
                            ? 'bg-ai-soft text-ai border-amber-300 dark:border-amber-700/60'
                            : 'bg-success-soft text-success border-emerald-300 dark:border-emerald-700/60'
                      }`}
                    >
                      {mlPred.risk_label_vi}
                    </span>
                  </div>

                  <div className="flex items-baseline justify-between gap-3 p-3 rounded-[10px] bg-subtle border border-bordersubtle">
                    <div>
                      <p className="text-[11.5px] font-medium text-ink-muted">
                        Dự báo điểm cuối kỳ (TT22)
                      </p>
                      <p className="font-heading text-[22px] font-extrabold text-ink tabular-nums leading-tight mt-0.5">
                        {Number(mlPred.predicted_final_score || 0).toFixed(1)}
                        <span className="text-[12.5px] font-semibold text-ink-muted"> / 10</span>
                      </p>
                    </div>
                    <div className="text-right">
                      <span className="inline-block px-2 py-0.5 rounded-md bg-surface border border-borderline text-[11.5px] font-bold text-primary">
                        Mức {mlPred.predicted_tt22_label}
                      </span>
                      <p className="text-[10.5px] font-mono text-ink-muted mt-1">
                        Scikit-learn .joblib
                      </p>
                    </div>
                  </div>

                  {mlPred.risk_probabilities && (
                    <div className="space-y-1.5">
                      <div className="h-2 w-full rounded-full bg-subtle overflow-hidden flex">
                        <div
                          className="h-full bg-emerald-600 dark:bg-emerald-500"
                          style={{ width: `${mlPred.risk_probabilities.LOW_RISK || 0}%` }}
                          title={`Ổn định: ${mlPred.risk_probabilities.LOW_RISK || 0}%`}
                        />
                        <div
                          className="h-full bg-amber-500"
                          style={{ width: `${mlPred.risk_probabilities.MEDIUM_RISK || 0}%` }}
                          title={`Cần chú ý: ${mlPred.risk_probabilities.MEDIUM_RISK || 0}%`}
                        />
                        <div
                          className="h-full bg-rose-600 dark:bg-rose-500"
                          style={{ width: `${mlPred.risk_probabilities.HIGH_RISK || 0}%` }}
                          title={`Nguy cơ cao: ${mlPred.risk_probabilities.HIGH_RISK || 0}%`}
                        />
                      </div>
                      <div className="flex justify-between text-[11px] font-mono text-ink-muted tabular-nums">
                        <span>Ổn định {mlPred.risk_probabilities.LOW_RISK ?? 0}%</span>
                        <span>Chú ý {mlPred.risk_probabilities.MEDIUM_RISK ?? 0}%</span>
                        <span>Cao {mlPred.risk_probabilities.HIGH_RISK ?? 0}%</span>
                      </div>
                    </div>
                  )}

                  {mlPred.actionable_gain?.summary_vi && (
                    <div className="p-2.5 rounded-[10px] bg-primary-soft/70 border border-primary/35 flex items-start gap-2 text-[12px]">
                      <TrendingUp size={15} strokeWidth={2.2} className="text-primary shrink-0 mt-0.5" aria-hidden="true" />
                      <p className="text-ink leading-snug">{mlPred.actionable_gain.summary_vi}</p>
                    </div>
                  )}

                  {Array.isArray(mlPred.feature_contributions) && mlPred.feature_contributions.length > 0 && (
                    <div className="border-t border-bordersubtle pt-2.5 space-y-2">
                      <button
                        type="button"
                        aria-expanded={showShapDetails}
                        onClick={() => setShowShapDetails((v) => !v)}
                        className="no-print w-full flex items-center justify-between gap-2 text-[12px] font-heading font-extrabold text-primary hover:underline cursor-pointer"
                      >
                        <span>
                          {showShapDetails
                            ? 'Thu gọn phân tích 3 yếu tố tác động nhất'
                            : 'Xem 3 yếu tố SHAP tác động nhất đến điểm của bạn'}
                        </span>
                        {showShapDetails ? <ChevronUp size={14.5} /> : <ChevronDown size={14.5} />}
                      </button>

                      {showShapDetails && (
                        <div className="space-y-1.5 pt-1 tabular-nums">
                          {mlPred.feature_contributions.slice(0, 3).map((fc) => {
                            const delta = Number(fc.delta_score) || 0;
                            const isPos = delta > 0.01;
                            const isNeg = delta < -0.01;
                            const badgeCls = isPos
                              ? 'bg-success-soft text-success border-emerald-400/60'
                              : isNeg
                                ? 'bg-danger-soft text-danger border-red-400/60'
                                : 'bg-subtle text-ink-muted border-borderline';
                            return (
                              <div
                                key={fc.feature}
                                className="flex items-center justify-between gap-2 px-2.5 py-1.5 rounded-lg bg-subtle border border-bordersubtle text-[11.5px]"
                              >
                                <span className="font-semibold text-ink truncate">{fc.label_vi}</span>
                                <span className={`px-1.5 py-0.5 rounded-md border font-mono text-[11px] font-bold shrink-0 ${badgeCls}`}>
                                  {delta > 0 ? `+${delta.toFixed(2)}đ` : `${delta.toFixed(2)}đ`}
                                </span>
                              </div>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  )}

                  {mlPred.top_factors?.[0] && !mlPred.actionable_gain?.summary_vi && (
                    <div className="text-[12.5px] text-ink-secondary leading-relaxed border-t border-bordersubtle pt-2.5">
                      <span className="font-semibold text-ink">
                        {mlPred.top_factors[0].label} ({mlPred.top_factors[0].value_display}):{' '}
                      </span>
                      <span>{mlPred.top_factors[0].advice}</span>
                    </div>
                  )}

                  <div className="no-print pt-1 flex items-center justify-between gap-2 text-[12px]">
                    <Link
                      to="/documents"
                      className="inline-flex items-center gap-1.5 font-semibold text-primary hover:underline"
                    >
                      <FileText size={13.5} strokeWidth={1.75} />
                      <span>Tài liệu AI (PDF/Word)</span>
                    </Link>
                    {(user?.role === 'TEACHER' || user?.role === 'ADMIN') && (
                      <Link
                        to="/ai-lab"
                        className="inline-flex items-center gap-1 font-semibold text-ink-secondary hover:text-primary"
                      >
                        <span>Phòng Lab ML</span>
                        <ArrowRight size={13} strokeWidth={1.75} />
                      </Link>
                    )}
                  </div>
                </section>
              )}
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
