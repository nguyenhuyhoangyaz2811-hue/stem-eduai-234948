import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  Award,
  BarChart3,
  BookMarked,
  BookOpen,
  Brain,
  BrainCircuit,
  Calculator,
  ChevronDown,
  ClipboardCheck,
  Code2,
  Compass,
  FileSpreadsheet,
  FileText,
  Flame,
  FlaskConical,
  FunctionSquare,
  GraduationCap,
  Keyboard,
  Languages,
  LogOut,
  Map as MapIcon,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Printer,
  Search,
  ShieldCheck,
  Timer,
  Users,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import api from '../../services/api';
import CommandSearchModal from '../UI/CommandSearchModal';
import ConfettiBurst from '../UI/ConfettiBurst';
import GradeProfileModal from '../UI/GradeProfileModal';
import PandoTutorWidget from '../UI/PandoTutorWidget';
import ShortcutHelpModal from '../UI/ShortcutHelpModal';
import StemToolkitModal from '../UI/StemToolkitModal';
import ThemeToggle from '../UI/ThemeToggle';
import { getEducationLevel, getTextbookName } from '../../constants/stemConstants';

const NAV_ICON_TONES = {
  stem: 'bg-blue-50 text-blue-600 border-blue-200/90 dark:bg-blue-500/20 dark:text-blue-300 dark:border-blue-400/45',
  code: 'bg-emerald-50 text-emerald-700 border-emerald-200/90 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-400/45',
  english: 'bg-orange-50 text-orange-700 border-orange-200/90 dark:bg-orange-500/20 dark:text-orange-300 dark:border-orange-400/45',
  ai: 'bg-amber-50 text-amber-700 border-amber-200/90 dark:bg-amber-500/20 dark:text-amber-300 dark:border-amber-400/45',
  profile: 'bg-rose-50 text-rose-700 border-rose-200/90 dark:bg-rose-500/20 dark:text-rose-300 dark:border-rose-400/45',
  manage: 'bg-sky-50 text-sky-700 border-sky-200/90 dark:bg-sky-500/20 dark:text-sky-300 dark:border-sky-400/45',
};

const NAV_GROUPS = [
  {
    id: 'explore',
    label: 'HỌC TẬP & LỚP HỌC',
    items: [
      {
        path: '/student/home',
        label: 'Góc học tập',
        roles: ['STUDENT'],
        tone: 'stem',
        Icon: Compass,
      },
      {
        path: '/classrooms',
        label: 'Lớp học STEM',
        roles: ['STUDENT', 'TEACHER', 'ADMIN'],
        matchPrefix: ['/classrooms'],
        tone: 'stem',
        Icon: Users,
      },
      {
        path: '/student/path',
        label: 'Lộ trình Kỹ năng',
        roles: ['STUDENT', 'TEACHER'],
        tone: 'stem',
        Icon: MapIcon,
      },
      {
        path: '/curriculum',
        label: '8 Môn học (5E)',
        roles: ['STUDENT', 'TEACHER', 'ADMIN'],
        matchPrefix: ['/curriculum', '/lessons/'],
        excludeSubstring: '/simulation',
        tone: 'stem',
        Icon: BookOpen,
      },
      {
        path: '/coding',
        label: 'Học Lập trình',
        roles: ['STUDENT', 'TEACHER', 'ADMIN'],
        matchPrefix: ['/coding'],
        tone: 'code',
        Icon: Code2,
      },
      {
        path: '/english',
        label: 'Học Tiếng Anh',
        roles: ['STUDENT', 'TEACHER', 'ADMIN'],
        matchPrefix: ['/english'],
        tone: 'english',
        Icon: Languages,
      },
    ],
  },
  {
    id: 'practice',
    label: 'THỰC NGHIỆM & CÔNG CỤ',
    items: [
      {
        path: '/simulations',
        label: '20 Phòng Thí nghiệm',
        roles: ['STUDENT', 'TEACHER', 'ADMIN'],
        matchPrefix: ['/simulations'],
        matchSubstring: '/simulation',
        tone: 'stem',
        Icon: FlaskConical,
      },
      {
        path: '/sandbox',
        label: 'Xưởng Đồ thị & Mã giả',
        roles: ['STUDENT', 'TEACHER', 'ADMIN'],
        tone: 'code',
        Icon: FunctionSquare,
      },
      {
        path: '/student/review',
        label: 'Ôn công thức SM-2',
        roles: ['STUDENT', 'TEACHER'],
        tone: 'ai',
        Icon: Brain,
      },
      {
        path: '/student/focus',
        label: 'Phòng Tập trung',
        roles: ['STUDENT', 'TEACHER', 'ADMIN'],
        tone: 'ai',
        Icon: Timer,
      },
      {
        path: '/documents',
        label: 'Tài liệu AI',
        roles: ['STUDENT', 'TEACHER', 'ADMIN'],
        matchPrefix: ['/documents'],
        tone: 'ai',
        Icon: FileText,
      },
      {
        path: '/quizzes',
        label: 'Đề kiểm tra AI',
        roles: ['STUDENT', 'TEACHER'],
        matchPrefix: ['/quizzes'],
        tone: 'english',
        Icon: ClipboardCheck,
      },
    ],
  },
  {
    id: 'profile',
    label: 'HỒ SƠ & THI ĐUA',
    items: [
      {
        path: '/student/portfolio',
        label: 'Học bạ & Chứng nhận',
        roles: ['STUDENT', 'TEACHER'],
        tone: 'profile',
        Icon: Award,
      },
      {
        path: '/student/arena',
        label: 'Thử thách 5 phút',
        roles: ['STUDENT', 'TEACHER'],
        tone: 'english',
        Icon: Flame,
      },
      {
        path: '/student/mistakes',
        label: 'Sổ tay câu sai',
        roles: ['STUDENT'],
        tone: 'profile',
        Icon: BookMarked,
      },
    ],
  },
  {
    id: 'manage',
    label: 'GIẢNG DẠY & QUẢN TRỊ',
    items: [
      {
        path: '/teacher/quizzes-master-detail',
        label: 'Soạn đề & Bloom',
        roles: ['TEACHER', 'ADMIN'],
        tone: 'manage',
        Icon: FileSpreadsheet,
      },
      {
        path: '/teacher/dashboard',
        label: 'Dashboard Sư phạm',
        roles: ['TEACHER', 'ADMIN'],
        tone: 'manage',
        Icon: BarChart3,
      },
      {
        path: '/ai-lab',
        label: 'Phòng Lab AI & ML',
        roles: ['TEACHER', 'ADMIN'],
        matchPrefix: ['/ai-lab'],
        tone: 'ai',
        Icon: BrainCircuit,
      },
      {
        path: '/admin/system',
        label: 'Quản trị Hệ thống',
        roles: ['ADMIN'],
        tone: 'manage',
        Icon: ShieldCheck,
      },
    ],
  },
];

function isNavItemActive(pathname, item) {
  if (item.excludeSubstring && pathname.includes(item.excludeSubstring)) return false;
  if (item.matchSubstring && pathname.includes(item.matchSubstring)) return true;
  if (item.matchPrefix && item.matchPrefix.some((p) => pathname.startsWith(p))) return true;
  return pathname === item.path;
}

export default function AppShell({
  title,
  actions,
  forceCollapsed = false,
  presenterMode = false,
  children,
}) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { user, logout, gradeModalOpen, openGradeModal, closeGradeModal } = useAuth();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(
    () => localStorage.getItem('stem_sidebar_collapsed') === 'true'
  );
  const [searchOpen, setSearchOpen] = useState(false);
  const [toolkitOpen, setToolkitOpen] = useState(false);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [xpBadge, setXpBadge] = useState(null);
  const [streakDays, setStreakDays] = useState(null);
  const menuRef = useRef(null);

  const effectiveCollapsed = forceCollapsed || collapsed;

  const visibleGroups = NAV_GROUPS.map((g) => ({
    ...g,
    items: g.items.filter((item) => !user || item.roles.includes(user.role)),
  })).filter((g) => g.items.length > 0);

  useEffect(() => {
    if (!user || user.role !== 'STUDENT') return;
    Promise.all([
      api.get('/student/gamification').catch(() => null),
      api.get('/student/overview').catch(() => null),
    ]).then(([gmRes, ovRes]) => {
      if (gmRes?.data) {
        setXpBadge({
          xp: gmRes.data?.total_xp ?? 0,
          levelTitle: gmRes.data?.level?.level_title || 'Tập sự STEM',
        });
      }
      if (ovRes?.data) {
        setStreakDays(Number(ovRes.data?.streak_days ?? 0));
      }
    });
  }, [user]);

  const toggleCollapsed = useCallback(() => {
    setCollapsed((prev) => {
      const next = !prev;
      localStorage.setItem('stem_sidebar_collapsed', String(next));
      return next;
    });
  }, []);

  useEffect(() => {
    const handleGlobalKey = (e) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setSearchOpen((prev) => !prev);
        return;
      }
      if (e.altKey && !e.ctrlKey && !e.metaKey && e.key.toLowerCase() === 'c') {
        e.preventDefault();
        setToolkitOpen((prev) => !prev);
        return;
      }
      const tag = document.activeElement?.tagName;
      if (tag === 'INPUT' || tag === 'TEXTAREA' || tag === 'SELECT') return;

      if (!e.ctrlKey && !e.metaKey && !e.altKey && e.key === '[') {
        e.preventDefault();
        toggleCollapsed();
      } else if (!e.ctrlKey && !e.metaKey && !e.altKey && e.key === '?') {
        e.preventDefault();
        setShortcutsOpen((prev) => !prev);
      } else if (e.key === 'Escape') {
        setMenuOpen(false);
        setMobileOpen(false);
      }
    };
    window.addEventListener('keydown', handleGlobalKey);
    return () => window.removeEventListener('keydown', handleGlobalKey);
  }, [toggleCollapsed]);

  useEffect(() => {
    if (!menuOpen) return undefined;
    const handleClickOutside = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setMenuOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [menuOpen]);

  const handleLogout = () => {
    setMenuOpen(false);
    logout();
    navigate('/login');
  };

  const userInitial = (user?.full_name || user?.username || 'S').trim().charAt(0).toUpperCase();
  const isStudent = user?.role === 'STUDENT';
  const gradeLabel = user?.grade_level
    ? `Lớp ${user.grade_level} • ${user.education_level || getEducationLevel(user.grade_level)}`
    : 'Chọn lớp';

  return (
    <div className="min-h-screen flex bg-canvas text-ink">
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:px-3.5 focus:py-2 focus:rounded-[10px] focus:bg-primary-solid focus:text-white focus:font-heading focus:font-extrabold focus:text-[13px] focus:shadow-lg"
      >
        Chuyển tới nội dung chính
      </a>

      {/* Sidebar Sáng Playful Daylight (#FFFFFF Light / Cozy Midnight Dark) — ẩn hoàn toàn trong Chế độ Trình chiếu */}
      {!presenterMode && (
      <aside
        aria-label="Điều hướng chính"
        className={`no-print fixed inset-y-0 left-0 z-40 bg-sidebar text-ink border-r-2 border-borderline flex flex-col px-2.5 py-3 transition-all duration-150 ease-out shrink-0 ${
          mobileOpen ? 'translate-x-0 w-[264px]' : '-translate-x-full w-[264px]'
        } md:static md:translate-x-0 ${effectiveCollapsed ? 'md:w-[76px]' : 'md:w-[260px] lg:w-[264px]'}`}
      >
        <div
          className={`flex items-center pb-3.5 mb-3 border-b-2 border-bordersubtle ${
            effectiveCollapsed ? 'md:justify-center' : 'justify-between px-1'
          }`}
        >
          <Link to="/" className="flex items-center gap-2.5 min-w-0 group">
            <div className="w-9 h-9 rounded-[12px] bg-primary-solid border-2 border-primary-lip shadow-[0_3px_0_0_var(--color-primary-lip)] flex items-center justify-center font-heading font-extrabold text-[14px] text-white shrink-0 transition-transform duration-150 group-active:translate-y-[1px]">
              SE
            </div>
            <div className={effectiveCollapsed ? 'md:hidden min-w-0' : 'min-w-0'}>
              <span className="font-heading text-[16.5px] font-extrabold tracking-tight block truncate text-ink">
                STEM-EduAI
              </span>
              <span className="text-[11px] font-medium text-ink-muted block whitespace-nowrap">
                STEM · Code · Tiếng Anh
              </span>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            aria-label="Đóng menu điều hướng"
            className="md:hidden p-1.5 rounded-lg text-ink-muted hover:text-ink hover:bg-subtle cursor-pointer"
          >
            <X size={18} strokeWidth={2} aria-hidden="true" />
          </button>
        </div>

        <nav className="flex-1 space-y-4 overflow-y-auto pr-0.5">
          {visibleGroups.map((group, groupIdx) => (
            <div
              key={group.id}
              className={`space-y-1 ${
                groupIdx > 0 && !effectiveCollapsed ? 'pt-3 border-t border-bordersubtle/90' : ''
              }`}
            >
              {!effectiveCollapsed && (
                <p className="px-2 pb-1 text-[10.5px] font-heading font-extrabold tracking-wider uppercase text-ink-muted">
                  {group.label}
                </p>
              )}
              {group.items.map((item) => {
                const active = isNavItemActive(pathname, item);
                const IconComp = item.Icon;
                const iconBoxCls = NAV_ICON_TONES[item.tone] || NAV_ICON_TONES.stem;
                return (
                  <Link
                    key={item.path}
                    to={item.path}
                    aria-current={active ? 'page' : undefined}
                    title={effectiveCollapsed ? item.label : undefined}
                    onClick={() => setMobileOpen(false)}
                    className={`relative flex items-center gap-2 px-2 py-1.5 rounded-[12px] text-[13px] leading-snug transition-all duration-150 ease-out border-2 ${
                      effectiveCollapsed ? 'md:justify-center md:px-0' : ''
                    } ${
                      active
                        ? 'bg-primary-soft text-primary font-heading font-extrabold border-primary/55 border-b-[3px] border-b-primary shadow-[0_1px_0_0_rgba(37,99,235,0.12)]'
                        : 'border-transparent text-ink-secondary font-medium hover:bg-subtle hover:text-ink'
                    }`}
                  >
                    {active && !effectiveCollapsed && (
                      <span
                        aria-hidden="true"
                        className="absolute left-0 top-2 bottom-2 w-[3px] rounded-r-full bg-primary-solid"
                      />
                    )}
                    <span
                      className={`w-7 h-7 rounded-[9px] border flex items-center justify-center shrink-0 transition-colors duration-150 ${
                        active
                          ? 'bg-primary-solid text-white border-primary-lip shadow-[0_2px_0_0_var(--color-primary-lip)]'
                          : iconBoxCls
                      }`}
                    >
                      <IconComp size={15} strokeWidth={2} aria-hidden="true" />
                    </span>
                    <span className={effectiveCollapsed ? 'md:hidden whitespace-nowrap' : 'whitespace-nowrap'}>
                      {item.label}
                    </span>
                  </Link>
                );
              })}
            </div>
          ))}
        </nav>

        {user && (
          <div
            className={`pt-3 mt-3 border-t border-bordersubtle ${effectiveCollapsed ? 'md:flex md:justify-center' : ''}`}
          >
            <button
              type="button"
              disabled={!isStudent}
              onClick={isStudent ? openGradeModal : undefined}
              aria-label={isStudent ? 'Đổi khối lớp và bộ SGK' : undefined}
              title={
                isStudent
                  ? `${user.full_name} — ${gradeLabel}. Bấm để đổi khối lớp & Bộ SGK`
                  : `${user.full_name} (@${user.username})`
              }
              className={`w-full flex items-center gap-2.5 p-1.5 rounded-[10px] text-left transition duration-150 ease-out ${
                effectiveCollapsed ? 'md:justify-center md:w-auto' : ''
              } ${isStudent ? 'hover:bg-subtle cursor-pointer' : 'cursor-default'}`}
            >
              <span className="w-8 h-8 rounded-[10px] bg-primary-soft border border-primary/20 flex items-center justify-center font-heading text-[13px] font-bold text-primary shrink-0">
                {userInitial}
              </span>
              <span className={effectiveCollapsed ? 'md:hidden min-w-0 flex-1' : 'min-w-0 flex-1'}>
                <span className="block text-[12.5px] font-semibold text-ink truncate">{user.full_name}</span>
                <span className="block text-[11px] text-ink-muted truncate tabular-nums">
                  {isStudent
                    ? `${gradeLabel} • ${user.preferred_textbook || 'KNTT'}`
                    : xpBadge
                      ? `${xpBadge.levelTitle} • ${xpBadge.xp} XP`
                      : user.role}
                </span>
              </span>
              {isStudent && (
                <GraduationCap
                  size={15}
                  strokeWidth={1.75}
                  className={`text-ink-muted shrink-0 ${effectiveCollapsed ? 'md:hidden' : ''}`}
                  aria-hidden="true"
                />
              )}
            </button>
          </div>
        )}
      </aside>
      )}

      {mobileOpen && !presenterMode && (
        <div
          onClick={() => setMobileOpen(false)}
          className="no-print fixed inset-0 bg-black/40 z-30 md:hidden"
        />
      )}

      {/* Vùng nội dung chính max-w-[1520px] sáng rõ */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Header 56px tối giản: Trái (Toggle + Tiêu đề 1 dòng) | Phải (Trạng thái + Tiện ích gọn) */}
        <header className="no-print sticky top-0 z-20 h-14 bg-surface border-b-2 border-borderline px-3 sm:px-4 md:px-6 lg:px-8 flex items-center justify-between gap-2 sm:gap-3">
          <div className="flex items-center gap-2 sm:gap-2.5 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Mở menu điều hướng"
              className="md:hidden p-1.5 rounded-[10px] border-2 border-borderline text-ink hover:bg-subtle cursor-pointer shrink-0"
            >
              <Menu size={18} strokeWidth={2} aria-hidden="true" />
            </button>

            {!presenterMode && (
            <button
              type="button"
              onClick={toggleCollapsed}
              aria-label={effectiveCollapsed ? 'Mở rộng thanh điều hướng' : 'Thu gọn thanh điều hướng'}
              title={effectiveCollapsed ? 'Mở rộng Sidebar ([)' : 'Thu gọn Sidebar ([)'}
              className="hidden md:inline-flex items-center justify-center p-1.5 rounded-[10px] border-2 border-borderline bg-subtle/70 hover:bg-subtle text-ink-secondary hover:text-ink cursor-pointer transition duration-150 shrink-0"
            >
              {effectiveCollapsed ? (
                <PanelLeftOpen size={17} strokeWidth={1.9} aria-hidden="true" />
              ) : (
                <PanelLeftClose size={17} strokeWidth={1.9} aria-hidden="true" />
              )}
            </button>
            )}

            <h1 className="font-heading text-[15.5px] sm:text-[17px] md:text-[18px] font-extrabold text-ink truncate">
              {title}
            </h1>
          </div>

          <div className="flex items-center gap-1.5 sm:gap-2 shrink-0">
            {/* 0a. Pill Chuỗi ngày học sinh động (chỉ học sinh, hiển thị từ lg+ để gọn mobile) */}
            {isStudent && streakDays !== null && (
              <Link
                to="/student/arena"
                title={`Chuỗi học tập ${streakDays} ngày liên tiếp — Mở Đấu trường 5 phút`}
                className="pill-playful hidden lg:inline-flex px-2.5 py-1 bg-accent-soft border-orange-300 dark:border-orange-500/45 text-accent text-[12px] hover:brightness-95 dark:hover:brightness-110"
              >
                <Flame size={14} strokeWidth={2.2} aria-hidden="true" />
                <span>{streakDays} ngày</span>
              </Link>
            )}

            {/* 0b. Pill Khối lớp (chỉ học sinh): bấm để đổi lớp 6–12 & Bộ SGK */}
            {isStudent && (
              <button
                type="button"
                onClick={openGradeModal}
                aria-label={`Đang học ${gradeLabel}. Bấm để đổi khối lớp và bộ SGK`}
                title="Đổi khối lớp & Bộ SGK"
                className="pill-playful pl-2 sm:pl-2.5 pr-1.5 sm:pr-2 py-1 border-primary/45 bg-primary-soft hover:border-primary text-[11.5px] sm:text-[12px] text-primary"
              >
                <GraduationCap size={14} strokeWidth={2.1} aria-hidden="true" />
                <span className="sm:hidden">{user?.grade_level ? `Lớp ${user.grade_level}` : 'Lớp'}</span>
                <span className="hidden sm:inline">{gradeLabel}</span>
                <ChevronDown size={13} strokeWidth={2.1} aria-hidden="true" />
              </button>
            )}

            {/* 1. Ô tìm kiếm Ctrl K */}
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              aria-label="Tìm nhanh"
              className="inline-flex items-center gap-2 p-1.5 sm:px-2.5 sm:py-1.5 rounded-[10px] border-2 border-borderline bg-subtle/60 hover:bg-subtle text-[12px] font-medium text-ink-secondary hover:text-ink cursor-pointer transition duration-150"
            >
              <Search size={14.5} strokeWidth={2} aria-hidden="true" />
              <span className="hidden sm:inline">Tìm nhanh</span>
              <kbd className="hidden lg:inline px-1.5 py-0.5 text-[10px] font-mono bg-surface border border-borderline rounded">
                Ctrl K
              </kbd>
            </button>

            {/* 2. Bộ Công cụ Tính toán STEM & Bảng Tuần hoàn Mini (Alt + C — ẩn trên <640px vì đã có trong Avatar menu) */}
            <button
              type="button"
              onClick={() => setToolkitOpen(true)}
              aria-label="Mở Bộ Công cụ STEM"
              title="Máy tính khoa học, Đổi đơn vị & Bảng Tuần hoàn (Alt + C)"
              className="hidden sm:inline-flex items-center justify-center p-1.5 rounded-[10px] border-2 border-borderline bg-subtle/60 hover:bg-subtle text-ink-secondary hover:text-primary cursor-pointer transition duration-150"
            >
              <Calculator size={16} strokeWidth={2} aria-hidden="true" />
            </button>

            {/* 3. Nút đổi Sáng / Tối (Alt + T) */}
            <ThemeToggle />

            {/* 4. Avatar Dropdown (XP, Phím tắt, In A4, Đăng xuất) */}
            <div className="relative" ref={menuRef}>
              <button
                type="button"
                onClick={() => setMenuOpen((prev) => !prev)}
                aria-expanded={menuOpen}
                aria-haspopup="menu"
                aria-label="Menu tài khoản"
                className="inline-flex items-center gap-1.5 sm:gap-2 p-1 sm:pl-1.5 sm:pr-2.5 sm:py-1 rounded-[10px] border-2 border-borderline bg-subtle/60 hover:bg-subtle text-[12.5px] font-medium text-ink cursor-pointer transition duration-150"
              >
                <span className="w-6 h-6 rounded-md bg-primary-solid text-white font-heading text-[12px] font-bold flex items-center justify-center">
                  {userInitial}
                </span>
                <span className="hidden sm:inline max-w-[115px] truncate">
                  {user?.full_name || user?.username}
                </span>
                <ChevronDown size={14} strokeWidth={1.75} className="hidden sm:inline text-ink-muted" aria-hidden="true" />
              </button>

              {menuOpen && (
                <div
                  role="menu"
                  className="absolute right-0 mt-1.5 w-60 rounded-[10px] bg-surface border border-borderline shadow-xl py-1.5 z-50"
                >
                  {user && (
                    <div className="px-3.5 py-2.5 border-b border-bordersubtle space-y-0.5">
                      <p className="text-[12.5px] font-semibold text-ink truncate">
                        {user.full_name}
                      </p>
                      <p className="text-[11px] text-ink-muted truncate">
                        @{user.username} • {user.role}
                      </p>
                      {isStudent && (
                        <p className="text-[11.5px] font-medium text-ink-secondary truncate tabular-nums">
                          {gradeLabel} • {getTextbookName(user.preferred_textbook)}
                        </p>
                      )}
                      {xpBadge && (
                        <p className="text-[11.5px] font-semibold text-accent pt-0.5 tabular-nums">
                          {xpBadge.levelTitle} — {xpBadge.xp} XP
                        </p>
                      )}
                    </div>
                  )}

                  {isStudent && (
                    <button
                      type="button"
                      role="menuitem"
                      onClick={() => {
                        setMenuOpen(false);
                        openGradeModal();
                      }}
                      className="w-full px-3.5 py-2 text-left text-[12.5px] font-semibold text-primary hover:bg-subtle flex items-center gap-2"
                    >
                      <GraduationCap size={14} strokeWidth={1.75} />
                      <span>Đổi khối lớp &amp; Bộ SGK</span>
                    </button>
                  )}

                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setMenuOpen(false);
                      setToolkitOpen(true);
                    }}
                    className="w-full px-3.5 py-2 text-left text-[12.5px] text-ink hover:bg-subtle flex items-center justify-between gap-2"
                  >
                    <span className="inline-flex items-center gap-2">
                      <Calculator size={14} strokeWidth={1.75} className="text-ink-secondary" />
                      <span>Bộ Công cụ STEM</span>
                    </span>
                    <kbd className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-subtle border border-borderline text-ink-muted">
                      Alt+C
                    </kbd>
                  </button>

                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setMenuOpen(false);
                      setShortcutsOpen(true);
                    }}
                    className="w-full px-3.5 py-2 text-left text-[12.5px] text-ink hover:bg-subtle flex items-center justify-between gap-2"
                  >
                    <span className="inline-flex items-center gap-2">
                      <Keyboard size={14} strokeWidth={1.75} className="text-ink-secondary" />
                      <span>Phím tắt học tập</span>
                    </span>
                    <kbd className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-subtle border border-borderline text-ink-muted">
                      ?
                    </kbd>
                  </button>

                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setMenuOpen(false);
                      window.print();
                    }}
                    className="w-full px-3.5 py-2 text-left text-[12.5px] text-ink hover:bg-subtle flex items-center gap-2"
                  >
                    <Printer size={14} strokeWidth={1.75} className="text-ink-secondary" />
                    <span>In báo cáo A4</span>
                  </button>

                  <div className="my-1 border-t border-bordersubtle" />

                  <button
                    type="button"
                    role="menuitem"
                    onClick={handleLogout}
                    className="w-full px-3.5 py-2 text-left text-[12.5px] font-medium text-danger hover:bg-danger-soft flex items-center gap-2"
                  >
                    <LogOut size={14} strokeWidth={1.75} />
                    <span>Đăng xuất</span>
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main
          id="main-content"
          className={`w-full mx-auto px-3 py-5 sm:px-4 sm:py-6 md:px-6 lg:px-8 flex-1 ${
            presenterMode ? 'max-w-full' : 'max-w-[1520px]'
          }`}
        >
          {actions && (
            <div className="no-print mb-4 flex flex-wrap items-center justify-end gap-2">
              {actions}
            </div>
          )}
          {children}
        </main>
      </div>

      <ConfettiBurst />
      <CommandSearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
      <StemToolkitModal open={toolkitOpen} onClose={() => setToolkitOpen(false)} />
      <ShortcutHelpModal open={shortcutsOpen} onClose={() => setShortcutsOpen(false)} />
      {isStudent && <GradeProfileModal open={gradeModalOpen} onClose={closeGradeModal} />}
      {user && !presenterMode && <PandoTutorWidget pageTitle={title} />}
    </div>
  );
}
