import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  ClipboardCheck,
  Eye,
  EyeOff,
  FlaskConical,
  GraduationCap,
  Loader2,
  LogIn,
  ShieldCheck,
  Users,
} from 'lucide-react';
import LoginPreviewCanvas from '../components/Auth/LoginPreviewCanvas';
import DisciplineArt from '../components/UI/DisciplineArt';
import StemMascot from '../components/UI/StemMascot';
import ThemeToggle from '../components/UI/ThemeToggle';
import { APP_RELEASE_LABEL, DISCIPLINE_META, GRADE_LEVELS, getDisciplineColor } from '../constants/stemConstants';
import { useAuth } from '../context/AuthContext';
import { useTheme } from '../context/ThemeContext';

const DEMO_STUDENT_ACCOUNTS = [
  {
    key: 'hs_xuatsac',
    name: 'Trần Minh Khôi',
    badge: 'Xuất sắc • Lớp 12',
    badgeCls:
      'bg-emerald-50 text-emerald-800 border-emerald-300 dark:bg-emerald-500/20 dark:text-emerald-300 dark:border-emerald-500/45',
  },
  {
    key: 'hs_kha',
    name: 'Lê Ngọc Bảo Trâm',
    badge: 'Khá • Lớp 10',
    badgeCls:
      'bg-blue-50 text-blue-800 border-blue-300 dark:bg-blue-500/20 dark:text-blue-300 dark:border-blue-500/45',
  },
  {
    key: 'hs_trungbinh',
    name: 'Phạm Gia Huy',
    badge: 'Trung bình • Lớp 9',
    badgeCls:
      'bg-amber-50 text-amber-800 border-amber-300 dark:bg-amber-500/20 dark:text-amber-300 dark:border-amber-500/45',
  },
  {
    key: 'hs_yeu',
    name: 'Đặng Quốc Bảo',
    badge: 'Yếu · Cảnh báo ML • Lớp 11',
    badgeCls:
      'bg-rose-50 text-rose-800 border-rose-300 dark:bg-rose-500/20 dark:text-rose-300 dark:border-rose-500/45',
  },
  {
    key: 'hs_chuyencode',
    name: 'Võ Thanh Tùng',
    badge: 'Chuyên Code • Lớp 12',
    badgeCls:
      'bg-teal-50 text-teal-800 border-teal-300 dark:bg-teal-500/20 dark:text-teal-300 dark:border-teal-500/45',
  },
  {
    key: 'hs_lop6',
    name: 'Nguyễn Minh Anh',
    badge: 'Đầu cấp • Lớp 6',
    badgeCls:
      'bg-green-50 text-green-800 border-green-300 dark:bg-green-500/20 dark:text-green-300 dark:border-green-500/45',
  },
  {
    key: 'hs_nhu',
    name: 'Nguyễn Thị Huỳnh Như',
    badge: 'Mặc định • Lớp 8',
    badgeCls: 'bg-subtle text-ink-secondary border-borderline',
    fullRow: true,
  },
];

const DEMO_STAFF_ACCOUNTS = [
  {
    key: 'gv_phuc',
    name: 'ThS. Võ Văn Phúc',
    badge: 'Giáo viên STEM • Sổ điểm TT22 & Lớp học',
    badgeCls:
      'bg-sky-50 text-sky-800 border-sky-300 dark:bg-sky-500/20 dark:text-sky-300 dark:border-sky-500/45',
  },
  {
    key: 'admin_hoang',
    name: 'Nguyễn Huy Hoàng',
    badge: 'Quản trị viên • Phòng Lab AI & Hệ thống',
    badgeCls:
      'bg-blue-50 text-blue-800 border-blue-300 dark:bg-blue-500/20 dark:text-blue-300 dark:border-blue-500/45',
  },
];

const DISCIPLINE_LIST = Object.values(DISCIPLINE_META);

export default function LoginPage() {
  const { login, register } = useAuth();
  const { isDark } = useTheme();
  const navigate = useNavigate();

  const [mode, setMode] = useState('login');
  const [demoTab, setDemoTab] = useState('students');
  const [identifier, setIdentifier] = useState('hs_xuatsac');
  const [password, setPassword] = useState('123456');
  const [showPwd, setShowPwd] = useState(false);

  const [regUsername, setRegUsername] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regFullName, setRegFullName] = useState('');
  const [regGrade, setRegGrade] = useState(10);
  const [regPassword, setRegPassword] = useState('');

  const [loading, setLoading] = useState(false);
  const [quickLoadingKey, setQuickLoadingKey] = useState('');
  const [error, setError] = useState('');

  const redirectByRole = (role) => {
    if (role === 'ADMIN') navigate('/admin/system');
    else if (role === 'TEACHER') navigate('/teacher/dashboard');
    else navigate('/student/home');
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const loggedInUser = await login(identifier.trim(), password);
      redirectByRole(loggedInUser.role);
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Đăng nhập thất bại. Vui lòng kiểm tra tài khoản hoặc kết nối máy chủ.'
      );
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const createdUser = await register({
        username: regUsername.trim(),
        email: regEmail.trim(),
        full_name: regFullName.trim(),
        grade_level: Number(regGrade),
        password: regPassword,
      });
      redirectByRole(createdUser.role);
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Đăng ký chưa thành công. Vui lòng kiểm tra lại thông tin.'
      );
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = (key) => {
    setMode('login');
    setIdentifier(key);
    setPassword('123456');
    setError('');
  };

  const quickLoginDemo = async (key) => {
    setMode('login');
    setIdentifier(key);
    setPassword('123456');
    setError('');
    setQuickLoadingKey(key);
    setLoading(true);
    try {
      const loggedInUser = await login(key, '123456');
      redirectByRole(loggedInUser.role);
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Đăng nhập nhanh thất bại. Vui lòng kiểm tra kết nối máy chủ.'
      );
    } finally {
      setQuickLoadingKey('');
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-ink grid grid-cols-1 lg:grid-cols-12">
      {/* CỘT TRÁI (7/12 -> 8/12): KHÔNG GIAN SỔ TAY CHẤM BI PLAYFUL DAYLIGHT + LINH VẬT BÍP + CANVAS 4 CHẾ ĐỘ */}
      <section className="hidden lg:flex lg:col-span-7 xl:col-span-8 min-h-screen bg-dot-notebook border-r-2 border-borderline p-8 xl:p-12 flex-col justify-between gap-6">
        <div className="flex items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-[12px] bg-primary-solid border-2 border-primary-lip shadow-[0_3px_0_0_var(--color-primary-lip)] text-white font-heading font-extrabold text-[15px] flex items-center justify-center">
              SE
            </div>
            <div>
              <p className="font-heading text-[17px] font-extrabold text-ink leading-tight">
                STEM-EduAI {APP_RELEASE_LABEL}
              </p>
              <p className="text-[11.5px] text-ink-secondary">
                Đề tài 125 • Khoa CNTT — Trường ĐH Nam Cần Thơ
              </p>
            </div>
          </div>
          <span className="pill-playful px-3 py-1 bg-surface border-borderline border-b-borderstrong text-[11.5px] text-primary">
            Chương trình GDPT 2018 • Khối 6–12
          </span>
        </div>

        <div className="space-y-5 max-w-3xl">
          <div className="flex items-center gap-4">
            <StemMascot size="md" mood="wave" className="shrink-0" />
            <div className="space-y-1.5 min-w-0">
              <h1 className="font-heading text-[26px] xl:text-[32px] font-extrabold text-ink leading-[1.2]">
                Học STEM, Lập trình và Tiếng Anh sinh động cùng Gấu trúc Pando
              </h1>
              <p className="text-[14px] text-ink-secondary leading-relaxed">
                8 môn STEM, 20 phòng thí nghiệm Canvas 60 FPS, Học Lập trình 5 ngôn ngữ, Tiếng Anh Lớp 1–12 luyện nói và lõi AI Machine Learning tự huấn luyện.
              </p>
            </div>
          </div>

          <div className="rounded-[16px] border-2 border-borderline border-b-4 border-b-borderstrong bg-surface overflow-hidden">
            <LoginPreviewCanvas />
          </div>

          {/* Lưới 8 Môn học Chuyên sâu tactile gọn gàng */}
          <div className="grid grid-cols-2 xl:grid-cols-4 gap-2.5">
            {DISCIPLINE_LIST.map((d) => {
              const discColor = getDisciplineColor(d.code, isDark, d.color);
              return (
                <div
                  key={d.code}
                  style={{ '--card-accent': discColor }}
                  className="card-tactile subject-tile px-3 py-2 flex items-center gap-2.5"
                >
                  <span
                    className={`w-8 h-8 rounded-[10px] border ${d.iconBadgeClass || d.softBg} flex items-center justify-center shrink-0`}
                  >
                    <DisciplineArt code={d.code} color={discColor} size={22} />
                  </span>
                  <div className="min-w-0">
                    <p className="font-heading text-[12.5px] font-extrabold text-ink truncate">
                      {d.shortName}
                    </p>
                    <p className="text-[10.5px] font-mono text-ink-muted">{d.subjectCode}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        <div className="pt-4 border-t border-borderline flex flex-wrap items-center justify-between gap-4 text-[12px] text-ink-secondary tabular-nums">
          <span className="inline-flex items-center gap-1.5">
            <FlaskConical size={15} strokeWidth={1.75} className="text-primary" />
            20 phòng mô phỏng 60 FPS & Xưởng Giải tích
          </span>
          <span className="inline-flex items-center gap-1.5">
            <ClipboardCheck size={15} strokeWidth={1.75} className="text-accent" />
            Bài tập 4 định dạng & Thang Bloom
          </span>
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck size={15} strokeWidth={1.75} className="text-success" />
            Bảo mật JWT, Bcrypt & RBAC
          </span>
        </div>
      </section>

      {/* CỘT PHẢI (5/12 -> 4/12): FORM XÁC THỰC SÁNG GỌN */}
      <section className="lg:col-span-5 xl:col-span-4 min-h-screen bg-surface p-6 sm:p-8 xl:p-10 flex flex-col justify-between gap-6">
        <div className="flex items-center justify-between gap-2">
          <div className="flex items-center gap-2 lg:hidden">
            <div className="w-8 h-8 rounded-[10px] bg-primary-solid text-white font-heading font-extrabold text-[13px] flex items-center justify-center">
              SE
            </div>
            <span className="font-heading text-[15px] font-extrabold text-ink">STEM-EduAI</span>
          </div>
          <span className="hidden lg:inline text-[12px] font-medium text-ink-muted">
            Cổng đăng nhập Học sinh & Giáo viên
          </span>
          <ThemeToggle />
        </div>

        <div className="w-full max-w-md mx-auto space-y-5">
          <div className="space-y-1">
            <h2 className="font-heading text-[22px] font-extrabold text-ink">
              {mode === 'login' ? 'Đăng nhập vào không gian học' : 'Tạo tài khoản Học sinh'}
            </h2>
            <p className="text-[13px] text-ink-secondary">
              {mode === 'login'
                ? 'Tiếp tục lộ trình 8 môn học, điểm XP và phòng thí nghiệm ảo của bạn.'
                : 'Đăng ký miễn phí để lưu tiến độ 5E, thẻ công thức SM-2 và điểm thí nghiệm.'}
            </p>
          </div>

          {/* Chuyển đổi tab Đăng nhập / Đăng ký */}
          <div
            role="tablist"
            aria-label="Chế độ xác thực"
            className="grid grid-cols-2 gap-1.5 p-1 bg-subtle border border-borderline rounded-[10px]"
          >
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'login'}
              onClick={() => {
                setMode('login');
                setError('');
              }}
              className={`py-2 rounded-lg text-[13px] font-semibold cursor-pointer transition duration-150 ${
                mode === 'login' ? 'bg-surface text-ink shadow-sm' : 'text-ink-secondary hover:text-ink'
              }`}
            >
              Đăng nhập
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={mode === 'register'}
              onClick={() => {
                setMode('register');
                setError('');
              }}
              className={`py-2 rounded-lg text-[13px] font-semibold cursor-pointer transition duration-150 ${
                mode === 'register' ? 'bg-surface text-ink shadow-sm' : 'text-ink-secondary hover:text-ink'
              }`}
            >
              Đăng ký Học sinh
            </button>
          </div>

          {error && (
            <div className="p-3 rounded-[10px] bg-danger-soft border border-red-300 dark:border-red-800 flex items-start gap-2 text-[12.5px] font-medium text-danger">
              <AlertCircle size={16} strokeWidth={1.75} className="shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {mode === 'login' ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div className="space-y-1.5">
                <label htmlFor="login-id" className="block text-[12.5px] font-semibold text-ink">
                  Tên đăng nhập hoặc Email
                </label>
                <input
                  id="login-id"
                  type="text"
                  autoComplete="username"
                  required
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  placeholder="hs_nhu"
                  className="w-full px-3.5 py-2.5 rounded-[10px] border border-borderline text-[14px] text-ink"
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="login-pwd" className="block text-[12.5px] font-semibold text-ink">
                  Mật khẩu
                </label>
                <div className="relative">
                  <input
                    id="login-pwd"
                    type={showPwd ? 'text' : 'password'}
                    autoComplete="current-password"
                    required
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="••••••"
                    className="w-full pl-3.5 pr-10 py-2.5 rounded-[10px] border border-borderline text-[14px] text-ink"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPwd((p) => !p)}
                    aria-label={showPwd ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded text-ink-muted hover:text-ink cursor-pointer"
                  >
                    {showPwd ? <EyeOff size={16} aria-hidden="true" /> : <Eye size={16} aria-hidden="true" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="btn-tactile-primary w-full py-2.5 text-[14.5px]"
              >
                <span>{loading ? 'Đang xác thực...' : 'Vào không gian học tập'}</span>
                <ArrowRight size={16} strokeWidth={2.2} aria-hidden="true" />
              </button>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label htmlFor="reg-username" className="block text-[12px] font-semibold text-ink">
                    Tên đăng nhập
                  </label>
                  <input
                    id="reg-username"
                    type="text"
                    autoComplete="username"
                    required
                    minLength={3}
                    value={regUsername}
                    onChange={(e) => setRegUsername(e.target.value)}
                    placeholder="hs_minh10"
                    className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                  />
                </div>
                <div className="space-y-1">
                  <label htmlFor="reg-grade" className="block text-[12px] font-semibold text-ink">
                    Khối lớp
                  </label>
                  <select
                    id="reg-grade"
                    value={regGrade}
                    onChange={(e) => setRegGrade(Number(e.target.value))}
                    className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                  >
                    {GRADE_LEVELS.map((g) => (
                      <option key={g} value={g}>
                        Khối lớp {g}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="space-y-1">
                <label htmlFor="reg-fullname" className="block text-[12px] font-semibold text-ink">
                  Họ và tên
                </label>
                <input
                  id="reg-fullname"
                  type="text"
                  autoComplete="name"
                  required
                  value={regFullName}
                  onChange={(e) => setRegFullName(e.target.value)}
                  placeholder="Nguyễn Minh Khôi"
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                />
              </div>

              <div className="space-y-1">
                <label htmlFor="reg-email" className="block text-[12px] font-semibold text-ink">
                  Email
                </label>
                <input
                  id="reg-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={regEmail}
                  onChange={(e) => setRegEmail(e.target.value)}
                  placeholder="khoi@stem.edu.vn"
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                />
              </div>

              <div className="space-y-1">
                <label htmlFor="reg-password" className="block text-[12px] font-semibold text-ink">
                  Mật khẩu (tối thiểu 6 ký tự)
                </label>
                <input
                  id="reg-password"
                  type="password"
                  autoComplete="new-password"
                  required
                  minLength={6}
                  value={regPassword}
                  onChange={(e) => setRegPassword(e.target.value)}
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                />
              </div>

              <button
                type="submit"
                disabled={loading}
                className="btn-tactile-accent w-full py-2.5 text-[14.5px]"
              >
                {loading ? 'Đang tạo tài khoản...' : 'Đăng ký & Bắt đầu học'}
              </button>
            </form>
          )}
        </div>

        {/* Chọn nhanh tài khoản demo 2 tab (Học sinh theo học lực | Giáo viên & Quản trị) */}
        <div className="w-full max-w-md mx-auto pt-4 border-t-2 border-bordersubtle space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11.5px] text-ink-muted">
            <span className="font-heading font-extrabold text-ink">
              Tài khoản trải nghiệm nhanh
            </span>
            <span className="font-mono px-2 py-0.5 rounded-md bg-subtle border border-borderline text-ink-secondary">
              Mật khẩu chung: 123456
            </span>
          </div>

          <div
            role="tablist"
            aria-label="Nhóm tài khoản demo"
            className="grid grid-cols-2 gap-1 p-1 rounded-[12px] bg-subtle border-2 border-borderline"
          >
            <button
              type="button"
              role="tab"
              aria-selected={demoTab === 'students'}
              onClick={() => setDemoTab('students')}
              className={`inline-flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-[9px] text-[12px] font-heading font-extrabold cursor-pointer transition duration-150 ${
                demoTab === 'students'
                  ? 'bg-surface text-primary shadow-sm'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              <GraduationCap size={14} strokeWidth={2.1} aria-hidden="true" />
              <span className="truncate">Học sinh theo học lực</span>
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={demoTab === 'staff'}
              onClick={() => setDemoTab('staff')}
              className={`inline-flex items-center justify-center gap-1.5 py-1.5 px-2 rounded-[9px] text-[12px] font-heading font-extrabold cursor-pointer transition duration-150 ${
                demoTab === 'staff'
                  ? 'bg-surface text-primary shadow-sm'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              <Users size={14} strokeWidth={2.1} aria-hidden="true" />
              <span className="truncate">Giáo viên &amp; Quản trị</span>
            </button>
          </div>

          {demoTab === 'students' ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {DEMO_STUDENT_ACCOUNTS.map((acc) => {
                const selected = mode === 'login' && identifier === acc.key;
                const isQuickBusy = quickLoadingKey === acc.key;
                return (
                  <div
                    key={acc.key}
                    className={`choice-tactile p-2.5 flex flex-col justify-between gap-2 ${
                      selected ? 'choice-tactile-selected' : ''
                    } ${acc.fullRow ? 'sm:col-span-2' : ''}`}
                  >
                    <button
                      type="button"
                      aria-pressed={selected}
                      onClick={() => fillDemo(acc.key)}
                      className="w-full text-left space-y-1.5 cursor-pointer"
                    >
                      <div className="flex items-center justify-between gap-1.5">
                        <span className="font-heading text-[12.5px] font-extrabold text-ink truncate">
                          {acc.name}
                        </span>
                        {selected && (
                          <CheckCircle2
                            size={14}
                            className="text-primary shrink-0"
                            aria-hidden="true"
                          />
                        )}
                      </div>
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full border text-[10.5px] font-heading font-extrabold leading-tight ${acc.badgeCls}`}
                      >
                        {acc.badge}
                      </span>
                    </button>

                    <div className="flex items-center justify-between gap-2 pt-1.5 border-t border-bordersubtle">
                      <span className="text-[10.5px] font-mono text-ink-muted truncate">
                        @{acc.key}
                      </span>
                      <button
                        type="button"
                        disabled={loading}
                        onClick={() => quickLoginDemo(acc.key)}
                        className="inline-flex items-center gap-1 px-2 py-1 rounded-lg bg-primary-soft hover:bg-primary-solid text-primary hover:text-white border border-primary/35 text-[11px] font-heading font-extrabold cursor-pointer transition duration-150 disabled:opacity-55 shrink-0"
                      >
                        {isQuickBusy ? (
                          <Loader2 size={12} className="animate-spin" aria-hidden="true" />
                        ) : (
                          <LogIn size={12} strokeWidth={2.2} aria-hidden="true" />
                        )}
                        <span>{isQuickBusy ? 'Đang vào...' : 'Vào ngay'}</span>
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          ) : (
            <div className="grid grid-cols-1 gap-2">
              {DEMO_STAFF_ACCOUNTS.map((acc) => {
                const selected = mode === 'login' && identifier === acc.key;
                const isQuickBusy = quickLoadingKey === acc.key;
                return (
                  <div
                    key={acc.key}
                    className={`choice-tactile p-3 flex items-center justify-between gap-3 ${
                      selected ? 'choice-tactile-selected' : ''
                    }`}
                  >
                    <button
                      type="button"
                      aria-pressed={selected}
                      onClick={() => fillDemo(acc.key)}
                      className="min-w-0 flex-1 text-left space-y-1 cursor-pointer"
                    >
                      <div className="flex items-center gap-1.5">
                        <span className="font-heading text-[13px] font-extrabold text-ink truncate">
                          {acc.name}
                        </span>
                        <span className="text-[11px] font-mono text-ink-muted shrink-0">
                          @{acc.key}
                        </span>
                      </div>
                      <span
                        className={`inline-block px-2 py-0.5 rounded-full border text-[10.5px] font-heading font-extrabold leading-tight ${acc.badgeCls}`}
                      >
                        {acc.badge}
                      </span>
                    </button>

                    <button
                      type="button"
                      disabled={loading}
                      onClick={() => quickLoginDemo(acc.key)}
                      className="btn-tactile-primary px-3 py-1.5 text-[12px] shrink-0"
                    >
                      {isQuickBusy ? (
                        <Loader2 size={13} className="animate-spin" aria-hidden="true" />
                      ) : (
                        <LogIn size={13} strokeWidth={2.2} aria-hidden="true" />
                      )}
                      <span>{isQuickBusy ? 'Đang vào...' : 'Vào ngay'}</span>
                    </button>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
