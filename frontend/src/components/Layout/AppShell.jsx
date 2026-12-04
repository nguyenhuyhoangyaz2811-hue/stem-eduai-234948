import React, { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import {
  BarChart3,
  BookMarked,
  BookOpen,
  Brain,
  ChevronDown,
  ClipboardCheck,
  Compass,
  FileSpreadsheet,
  FlaskConical,
  Keyboard,
  LogOut,
  Menu,
  PanelLeftClose,
  PanelLeftOpen,
  Printer,
  Search,
  ShieldCheck,
  X,
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';
import CommandSearchModal from '../UI/CommandSearchModal';
import ShortcutHelpModal from '../UI/ShortcutHelpModal';
import ThemeToggle from '../UI/ThemeToggle';

const NAV_ITEMS = [
  {
    path: '/student/home',
    label: 'Góc học tập cá nhân',
    roles: ['STUDENT'],
    Icon: Compass,
  },
  {
    path: '/student/review',
    label: 'Ôn tập SM-2 & Công thức',
    roles: ['STUDENT', 'TEACHER'],
    Icon: Brain,
  },
  {
    path: '/curriculum',
    label: 'Danh mục & Bài học 5E',
    roles: ['STUDENT', 'TEACHER', 'ADMIN'],
    matchPrefix: ['/curriculum', '/lessons/'],
    excludeSubstring: '/simulation',
    Icon: BookOpen,
  },
  {
    path: '/simulations',
    label: 'Phòng Thí nghiệm Ảo',
    roles: ['STUDENT', 'TEACHER', 'ADMIN'],
    matchPrefix: ['/simulations'],
    matchSubstring: '/simulation',
    Icon: FlaskConical,
  },
  {
    path: '/quizzes',
    label: 'Luyện tập & Kiểm tra AI',
    roles: ['STUDENT', 'TEACHER'],
    matchPrefix: ['/quizzes'],
    Icon: ClipboardCheck,
  },
  {
    path: '/student/mistakes',
    label: 'Sổ tay câu sai',
    roles: ['STUDENT'],
    Icon: BookMarked,
  },
  {
    path: '/teacher/quizzes-master-detail',
    label: 'Soạn Đề & Ma trận Bloom',
    roles: ['TEACHER', 'ADMIN'],
    Icon: FileSpreadsheet,
  },
  {
    path: '/teacher/dashboard',
    label: 'Dashboard Sư phạm lớp',
    roles: ['TEACHER', 'ADMIN'],
    Icon: BarChart3,
  },
  {
    path: '/admin/system',
    label: 'Quản trị Hệ thống',
    roles: ['ADMIN'],
    Icon: ShieldCheck,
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
  children,
}) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(
    () => localStorage.getItem('stem_sidebar_collapsed') === 'true'
  );
  const [searchOpen, setSearchOpen] = useState(false);
  const [shortcutsOpen, setShortcutsOpen] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const menuRef = useRef(null);

  const effectiveCollapsed = forceCollapsed || collapsed;
  const visibleNav = NAV_ITEMS.filter((item) => !user || item.roles.includes(user.role));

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

  return (
    <div className="min-h-screen flex bg-canvas text-ink">
      {/* Sidebar Desktop gọn gàng (hỗ trợ thu gọn 72px bằng phím '[') + Mobile Drawer */}
      <aside
        aria-label="Điều hướng chính"
        className={`no-print fixed inset-y-0 left-0 z-40 bg-sidebar text-white border-r border-white/10 flex flex-col p-3 transition-all duration-150 ease-out shrink-0 ${
          mobileOpen ? 'translate-x-0 w-64' : '-translate-x-full w-64'
        } md:static md:translate-x-0 ${effectiveCollapsed ? 'md:w-[72px]' : 'md:w-60'}`}
      >
        <div
          className={`flex items-center pb-3.5 mb-3 border-b border-white/10 ${
            effectiveCollapsed ? 'md:justify-center' : 'justify-between px-1'
          }`}
        >
          <Link to="/" className="flex items-center gap-2.5 min-w-0">
            <div className="w-8 h-8 rounded-lg bg-[#0D7A6F] flex items-center justify-center font-heading font-bold text-[14px] text-white shrink-0">
              SE
            </div>
            <div className={effectiveCollapsed ? 'md:hidden min-w-0' : 'min-w-0'}>
              <span className="font-heading text-[15.5px] font-bold tracking-tight block truncate text-white">
                STEM-EduAI
              </span>
              <span className="text-[11px] text-slate-300 block truncate">
                Học liệu 5E & 12 Lab
              </span>
            </div>
          </Link>
          <button
            type="button"
            onClick={() => setMobileOpen(false)}
            aria-label="Đóng menu điều hướng"
            className="md:hidden p-1 rounded-lg text-slate-300 hover:text-white"
          >
            <X size={18} strokeWidth={1.75} />
          </button>
        </div>

        <nav className="flex-1 space-y-1">
          {visibleNav.map((item) => {
            const active = isNavItemActive(pathname, item);
            const IconComp = item.Icon;
            return (
              <Link
                key={item.path}
                to={item.path}
                title={effectiveCollapsed ? item.label : undefined}
                onClick={() => setMobileOpen(false)}
                className={`flex items-center gap-2.5 px-3 py-2.5 rounded-lg text-[13.5px] font-medium transition duration-150 ease-out ${
                  effectiveCollapsed ? 'md:justify-center md:px-0' : ''
                } ${
                  active
                    ? 'bg-[#0D7A6F] text-white'
                    : 'text-slate-300 hover:bg-white/10 hover:text-white'
                }`}
              >
                <IconComp size={18} strokeWidth={1.75} className="shrink-0" />
                <span className={effectiveCollapsed ? 'md:hidden truncate' : 'truncate'}>
                  {item.label}
                </span>
              </Link>
            );
          })}
        </nav>

        {user && (
          <div
            className={`pt-3 mt-3 border-t border-white/10 flex items-center gap-2.5 ${
              effectiveCollapsed ? 'md:justify-center' : 'px-1'
            }`}
          >
            <div
              title={`${user.full_name} (@${user.username})`}
              className="w-8 h-8 rounded-lg bg-white/10 border border-white/15 flex items-center justify-center font-heading text-[13px] font-bold text-teal-300 shrink-0"
            >
              {userInitial}
            </div>
            <div className={effectiveCollapsed ? 'md:hidden min-w-0 flex-1' : 'min-w-0 flex-1'}>
              <p className="text-[12.5px] font-semibold text-white truncate">{user.full_name}</p>
              <p className="text-[11px] text-slate-300 truncate">
                {user.role}
                {user.grade_level ? ` • Khối ${user.grade_level}` : ''}
              </p>
            </div>
          </div>
        )}
      </aside>

      {mobileOpen && (
        <div
          onClick={() => setMobileOpen(false)}
          className="no-print fixed inset-0 bg-black/55 z-30 md:hidden"
        />
      )}

      {/* Vùng nội dung chính max-w-[1520px] thoáng đãng */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Header 56px tinh gọn tuyệt đối: Trái (Toggle + Tiêu đề 1 dòng) | Phải (Tối đa 3 phần tử: Search, Theme, User Menu) */}
        <header className="no-print sticky top-0 z-20 h-14 bg-surface border-b border-borderline px-4 md:px-6 lg:px-8 flex items-center justify-between gap-3">
          <div className="flex items-center gap-2.5 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Mở menu điều hướng"
              className="md:hidden p-1.5 rounded-lg border border-borderline text-ink hover:bg-subtle"
            >
              <Menu size={18} strokeWidth={1.75} />
            </button>

            <button
              type="button"
              onClick={toggleCollapsed}
              aria-label={effectiveCollapsed ? 'Mở rộng thanh điều hướng' : 'Thu gọn thanh điều hướng'}
              title={effectiveCollapsed ? 'Mở rộng Sidebar ([)' : 'Thu gọn Sidebar ([)'}
              className="hidden md:inline-flex items-center justify-center p-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-ink-secondary hover:text-ink transition duration-150"
            >
              {effectiveCollapsed ? (
                <PanelLeftOpen size={17} strokeWidth={1.75} />
              ) : (
                <PanelLeftClose size={17} strokeWidth={1.75} />
              )}
            </button>

            <h1 className="font-heading text-[16px] md:text-[17.5px] font-bold text-ink truncate">
              {title}
            </h1>
          </div>

          <div className="flex items-center gap-2 shrink-0">
            {/* Phần tử 1: Tìm nhanh Ctrl K */}
            <button
              type="button"
              onClick={() => setSearchOpen(true)}
              className="inline-flex items-center gap-2 px-2.5 py-1.5 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12px] text-ink-secondary hover:text-ink transition duration-150"
            >
              <Search size={15} strokeWidth={1.75} />
              <span className="hidden sm:inline">Tìm nhanh</span>
              <kbd className="hidden md:inline px-1.5 py-0.5 text-[10px] font-mono bg-surface border border-borderline rounded">
                Ctrl K
              </kbd>
            </button>

            {/* Phần tử 2: Chuyển Sáng / Tối */}
            <ThemeToggle />

            {/* Phần tử 3: Menu tài khoản gộp Phím tắt, In A4 và Đăng xuất */}
            <div className="relative" ref={menuRef}>
              <button
                type="button"
                onClick={() => setMenuOpen((prev) => !prev)}
                aria-expanded={menuOpen}
                aria-haspopup="menu"
                aria-label="Menu tài khoản"
                className="inline-flex items-center gap-2 pl-1.5 pr-2.5 py-1 rounded-lg border border-borderline bg-subtle hover:bg-surface text-[12.5px] font-medium text-ink transition duration-150"
              >
                <span className="w-6 h-6 rounded-md bg-primary-solid text-white font-heading text-[12px] font-bold flex items-center justify-center">
                  {userInitial}
                </span>
                <span className="hidden sm:inline max-w-[120px] truncate">
                  {user?.full_name || user?.username}
                </span>
                <ChevronDown size={14} strokeWidth={1.75} className="text-ink-muted" />
              </button>

              {menuOpen && (
                <div
                  role="menu"
                  className="absolute right-0 mt-1.5 w-56 rounded-lg bg-surface border border-borderline shadow-lg py-1.5 z-50"
                >
                  {user && (
                    <div className="px-3 py-2 border-b border-bordersubtle">
                      <p className="text-[12.5px] font-semibold text-ink truncate">
                        {user.full_name}
                      </p>
                      <p className="text-[11px] text-ink-muted truncate">
                        @{user.username} • {user.role}
                        {user.grade_level ? ` (Khối ${user.grade_level})` : ''}
                      </p>
                    </div>
                  )}

                  <button
                    type="button"
                    role="menuitem"
                    onClick={() => {
                      setMenuOpen(false);
                      setShortcutsOpen(true);
                    }}
                    className="w-full px-3 py-2 text-left text-[12.5px] text-ink hover:bg-subtle flex items-center justify-between gap-2"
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
                    className="w-full px-3 py-2 text-left text-[12.5px] text-ink hover:bg-subtle flex items-center gap-2"
                  >
                    <Printer size={14} strokeWidth={1.75} className="text-ink-secondary" />
                    <span>In báo cáo A4</span>
                  </button>

                  <div className="my-1 border-t border-bordersubtle" />

                  <button
                    type="button"
                    role="menuitem"
                    onClick={handleLogout}
                    className="w-full px-3 py-2 text-left text-[12.5px] font-medium text-danger hover:bg-danger-soft flex items-center gap-2"
                  >
                    <LogOut size={14} strokeWidth={1.75} />
                    <span>Đăng xuất</span>
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        <main className="w-full max-w-[1520px] mx-auto px-4 py-5 md:px-6 lg:px-8 flex-1">
          {/* Nút tác vụ riêng của trang (nếu có) đặt gọn trong nội dung thay vì nhồi lên Header */}
          {actions && (
            <div className="no-print mb-4 flex flex-wrap items-center justify-end gap-2">
              {actions}
            </div>
          )}
          {children}
        </main>
      </div>

      <CommandSearchModal open={searchOpen} onClose={() => setSearchOpen(false)} />
      <ShortcutHelpModal open={shortcutsOpen} onClose={() => setShortcutsOpen(false)} />
    </div>
  );
}
