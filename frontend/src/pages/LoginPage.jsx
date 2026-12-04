import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  Atom,
  Binary,
  CheckCircle2,
  ClipboardCheck,
  Cpu,
  Eye,
  EyeOff,
  FlaskConical,
  GraduationCap,
  ShieldCheck,
  Sigma,
} from 'lucide-react';
import LoginPreviewCanvas from '../components/Auth/LoginPreviewCanvas';
import ThemeToggle from '../components/UI/ThemeToggle';
import { useAuth } from '../context/AuthContext';
import { GRADE_LEVELS } from '../constants/stemConstants';

const PILLAR_CARDS = [
  {
    code: 'SCI',
    title: 'Khoa học tự nhiên',
    detail: 'Cơ học ném xiên, bảo toàn cơ năng, động hóa học & hiệu suất va chạm',
    accentColor: '#2DD4BF',
    Icon: Atom,
  },
  {
    code: 'TECH',
    title: 'Công nghệ & Tin học',
    detail: 'Tìm kiếm nhị phân O(log n), so sánh Bubble Sort & Selection Sort',
    accentColor: '#38BDF8',
    Icon: Binary,
  },
  {
    code: 'ENG',
    title: 'Kỹ thuật điện – số',
    detail: 'Định luật Ohm, mạch cầu phân áp cảm biến, đại số Boole & cổng Logic',
    accentColor: '#FBBF24',
    Icon: Cpu,
  },
  {
    code: 'MATH',
    title: 'Toán học ứng dụng',
    detail: 'Khảo sát biến thiên Parabol, dao động điều hòa & hàm lượng giác',
    accentColor: '#FB7185',
    Icon: Sigma,
  },
];

const DEMO_ACCOUNTS = [
  { key: 'hs_nhu', roleLabel: 'Học sinh', handle: '@hs_nhu', accent: 'border-l-[#0D7A6F]' },
  { key: 'gv_phuc', roleLabel: 'Giáo viên', handle: '@gv_phuc', accent: 'border-l-[#0369A1]' },
  { key: 'admin_hoang', roleLabel: 'Quản trị', handle: '@admin_hoang', accent: 'border-l-[#B45309]' },
];

export default function LoginPage() {
  const navigate = useNavigate();
  const { login, register } = useAuth();

  const [mode, setMode] = useState('login');
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState('');
  const [fieldErrors, setFieldErrors] = useState({});
  const [loading, setLoading] = useState(false);

  const [identifier, setIdentifier] = useState('hs_nhu');
  const [password, setPassword] = useState('123456');
  const [regForm, setRegForm] = useState({
    username: '',
    email: '',
    password: '',
    full_name: '',
    grade_level: 10,
  });

  const redirectByRole = (role) => {
    if (role === 'ADMIN') navigate('/admin/system');
    else if (role === 'TEACHER') navigate('/teacher/dashboard');
    else navigate('/student/home');
  };

  const validateLoginFields = () => {
    const errs = {};
    if (identifier.trim().length < 3) {
      errs.identifier = 'Tên đăng nhập hoặc email cần tối thiểu 3 ký tự.';
    }
    if (password.length < 6) {
      errs.password = 'Mật khẩu cần tối thiểu 6 ký tự.';
    }
    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const validateRegisterFields = () => {
    const errs = {};
    if (regForm.full_name.trim().length < 2) {
      errs.full_name = 'Vui lòng nhập đầy đủ họ và tên.';
    }
    if (regForm.username.trim().length < 3) {
      errs.username = 'Tên đăng nhập cần tối thiểu 3 ký tự.';
    }
    if (!regForm.email.includes('@')) {
      errs.email = 'Địa chỉ email không hợp lệ.';
    }
    if (regForm.password.length < 6) {
      errs.reg_password = 'Mật khẩu cần tối thiểu 6 ký tự.';
    }
    setFieldErrors(errs);
    return Object.keys(errs).length === 0;
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    if (!validateLoginFields()) return;
    setLoading(true);
    try {
      const loggedUser = await login(identifier, password);
      redirectByRole(loggedUser.role);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không thể kết nối máy chủ Backend (cổng 8000).');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    if (!validateRegisterFields()) return;
    setLoading(true);
    try {
      const createdUser = await register({
        ...regForm,
        grade_level: Number(regForm.grade_level),
      });
      redirectByRole(createdUser.role);
    } catch (err) {
      setError(
        err.response?.data?.detail || 'Đăng ký không thành công, vui lòng kiểm tra lại thông tin.'
      );
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = (userKey) => {
    setMode('login');
    setIdentifier(userKey);
    setPassword('123456');
    setError('');
    setFieldErrors({});
  };

  return (
    <div className="min-h-screen w-full grid grid-cols-1 lg:grid-cols-12 bg-surface text-ink">
      {/* Banner rút gọn trên Mobile (< 1024px) để ưu tiên Form đăng nhập ngay màn hình đầu */}
      <div className="lg:hidden lab-blueprint-grid text-white px-5 py-4 border-b border-white/10 flex items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-semibold text-teal-300 block">
            ĐỀ TÀI 125 • ĐH NAM CẦN THƠ
          </span>
          <h1 className="font-heading text-[18px] font-bold">
            STEM-EduAI — Học tập & Thực nghiệm Số
          </h1>
        </div>
        <ThemeToggle showLabel={false} className="bg-white/10 border-white/20 text-white hover:bg-white/20 hover:text-white" />
      </div>

      {/* CỘT TRÁI (7/12 -> 8/12): KHÔNG GIAN TRÌNH DIỄN PHÒNG LAB TRÀN 100VH TRÊN DESKTOP */}
      <section className="hidden lg:flex lg:col-span-7 xl:col-span-8 lab-blueprint-grid text-white p-8 xl:p-12 flex-col justify-between">
        <div className="space-y-6 max-w-4xl">
          <div className="flex items-center justify-between gap-4">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-[12px] font-medium text-slate-200">
              <GraduationCap size={15} strokeWidth={1.75} className="text-teal-300" />
              <span>Đề tài 125 • Khoa Công nghệ Thông tin — Trường Đại học Nam Cần Thơ</span>
            </div>
          </div>

          <div className="space-y-2.5">
            <h1 className="font-heading text-[28px] xl:text-[32px] leading-tight font-bold tracking-tight text-white">
              Không gian Học liệu Lý thuyết, Phòng Mô phỏng & Luyện tập STEM Khối 6–12
            </h1>
            <p className="text-[14.5px] text-slate-300 leading-relaxed max-w-3xl">
              Đọc chuyên đề công thức chuẩn KaTeX, kiểm chứng trực tiếp định luật trên HTML5 Canvas 60 FPS,
              rèn luyện 4 dạng câu hỏi và theo dõi sổ tay câu sai theo chương trình GDPT 2018.
            </p>
          </div>

          {/* Khung Canvas Mô phỏng trực tiếp 3 chế độ ngay trên màn hình đăng nhập */}
          <LoginPreviewCanvas />

          {/* Lưới 4 phân môn S - T - E - M có thanh màu riêng */}
          <div className="grid grid-cols-2 gap-3.5 pt-1">
            {PILLAR_CARDS.map((card) => {
              const IconComp = card.Icon;
              return (
                <div
                  key={card.code}
                  className="p-3.5 rounded-lg bg-[#0B1C2E]/90 border border-white/10 flex items-start gap-3"
                >
                  <div className="p-2 rounded-lg bg-white/5 border border-white/10 shrink-0 mt-0.5">
                    <IconComp size={17} strokeWidth={1.75} style={{ color: card.accentColor }} />
                  </div>
                  <div className="min-w-0">
                    <p className="font-heading text-[13.5px] font-bold text-white">
                      {card.code} • {card.title}
                    </p>
                    <p className="text-[12px] text-slate-300 mt-0.5 leading-snug">{card.detail}</p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Thanh thông số kỹ thuật chân trang */}
        <div className="pt-5 border-t border-white/10 flex flex-wrap items-center justify-between gap-4 text-[12px] text-slate-300 tabular-nums">
          <span className="inline-flex items-center gap-1.5">
            <FlaskConical size={15} strokeWidth={1.75} className="text-teal-300" />
            12 phòng mô phỏng 60 FPS
          </span>
          <span className="inline-flex items-center gap-1.5">
            <ClipboardCheck size={15} strokeWidth={1.75} className="text-sky-300" />
            Bài tập 4 định dạng (MCQ, Nhập số, Điền khuyết, Đúng/Sai)
          </span>
          <span className="inline-flex items-center gap-1.5">
            <ShieldCheck size={15} strokeWidth={1.75} className="text-amber-300" />
            Bảo mật JWT, Bcrypt & Phân quyền RBAC
          </span>
        </div>
      </section>

      {/* CỘT PHẢI (5/12 -> 4/12): KHÔNG GIAN XÁC THỰC TRÀN CHIỀU CAO 100VH */}
      <section className="lg:col-span-5 xl:col-span-4 min-h-[calc(100vh-76px)] lg:min-h-screen bg-surface border-l border-borderline p-6 sm:p-8 xl:p-10 flex flex-col justify-between gap-6">
        {/* Header nhỏ của cột phải */}
        <div className="hidden lg:flex items-center justify-between pb-4 border-b border-bordersubtle">
          <div>
            <span className="font-heading text-[16px] font-bold text-primary block">
              STEM-EduAI v2.1
            </span>
            <span className="text-[11.5px] text-ink-muted">Cổng đăng nhập học sinh & giáo viên</span>
          </div>
          <ThemeToggle />
        </div>

        {/* Cụm Form chính ở trung tâm cột phải */}
        <div className="w-full max-w-md mx-auto my-auto space-y-5">
          <div className="space-y-1">
            <h2 className="font-heading text-[22px] font-bold text-ink">
              {mode === 'login' ? 'Đăng nhập tài khoản' : 'Đăng ký tài khoản Học sinh'}
            </h2>
            <p className="text-[13px] text-ink-secondary">
              {mode === 'login'
                ? 'Nhập tên đăng nhập hoặc email nhà trường cấp để tiếp tục bài học.'
                : 'Tạo tài khoản mới dành cho học sinh THCS & THPT (khối lớp 6–12).'}
            </p>
          </div>

          <div className="grid grid-cols-2 gap-1.5 p-1 bg-subtle border border-borderline rounded-lg">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError('');
                setFieldErrors({});
              }}
              className={`py-2 text-[13px] font-semibold rounded-lg transition duration-150 ${
                mode === 'login'
                  ? 'bg-primary-solid text-white'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              Đăng nhập
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError('');
                setFieldErrors({});
              }}
              className={`py-2 text-[13px] font-semibold rounded-lg transition duration-150 ${
                mode === 'register'
                  ? 'bg-primary-solid text-white'
                  : 'text-ink-secondary hover:text-ink'
              }`}
            >
              Đăng ký Học sinh
            </button>
          </div>

          {error && (
            <div className="p-3 rounded-lg bg-danger-soft border border-[#FCA5A5] dark:border-danger/40 flex items-start gap-2 text-[12.5px] font-medium text-danger">
              <AlertCircle size={16} strokeWidth={1.75} className="shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}

          {mode === 'login' ? (
            <form onSubmit={handleLogin} noValidate className="space-y-4">
              <div>
                <label
                  htmlFor="login-identifier"
                  className="block text-[12.5px] font-semibold text-ink mb-1.5"
                >
                  Email hoặc Tên đăng nhập *
                </label>
                <input
                  id="login-identifier"
                  value={identifier}
                  onChange={(e) => {
                    setIdentifier(e.target.value);
                    if (fieldErrors.identifier) setFieldErrors({ ...fieldErrors, identifier: '' });
                  }}
                  required
                  className="w-full px-3.5 py-2.5 rounded-lg border border-borderline text-[14px] text-ink bg-surface"
                  placeholder="Ví dụ: hs_nhu hoặc email..."
                />
                {fieldErrors.identifier && (
                  <p className="mt-1 text-[12px] text-danger">{fieldErrors.identifier}</p>
                )}
              </div>

              <div>
                <label
                  htmlFor="login-password"
                  className="block text-[12.5px] font-semibold text-ink mb-1.5"
                >
                  Mật khẩu *
                </label>
                <div className="relative">
                  <input
                    id="login-password"
                    type={showPassword ? 'text' : 'password'}
                    value={password}
                    onChange={(e) => {
                      setPassword(e.target.value);
                      if (fieldErrors.password) setFieldErrors({ ...fieldErrors, password: '' });
                    }}
                    required
                    className="w-full pl-3.5 pr-10 py-2.5 rounded-lg border border-borderline text-[14px] text-ink bg-surface"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((p) => !p)}
                    aria-label={showPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded text-ink-muted hover:text-ink"
                  >
                    {showPassword ? (
                      <EyeOff size={16} strokeWidth={1.75} />
                    ) : (
                      <Eye size={16} strokeWidth={1.75} />
                    )}
                  </button>
                </div>
                {fieldErrors.password && (
                  <p className="mt-1 text-[12px] text-danger">{fieldErrors.password}</p>
                )}
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full inline-flex items-center justify-center gap-2 bg-accent-solid hover:bg-accent-solidhover disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg text-[14px] transition duration-150"
              >
                <span>{loading ? 'Đang xác thực...' : 'Vào không gian học tập'}</span>
                <ArrowRight size={16} strokeWidth={1.75} />
              </button>
            </form>
          ) : (
            <form onSubmit={handleRegister} noValidate className="space-y-3.5">
              <div>
                <label
                  htmlFor="reg-fullname"
                  className="block text-[12px] font-semibold text-ink mb-1"
                >
                  Họ và tên học sinh *
                </label>
                <input
                  id="reg-fullname"
                  required
                  placeholder="Nguyễn Văn An"
                  value={regForm.full_name}
                  onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-borderline text-[13.5px]"
                />
                {fieldErrors.full_name && (
                  <p className="mt-1 text-[11.5px] text-danger">{fieldErrors.full_name}</p>
                )}
              </div>

              <div className="grid grid-cols-2 gap-2.5">
                <div>
                  <label
                    htmlFor="reg-username"
                    className="block text-[12px] font-semibold text-ink mb-1"
                  >
                    Tên đăng nhập *
                  </label>
                  <input
                    id="reg-username"
                    required
                    placeholder="hs_vanan"
                    value={regForm.username}
                    onChange={(e) => setRegForm({ ...regForm, username: e.target.value })}
                    className="w-full px-3 py-2 rounded-lg border border-borderline text-[13.5px]"
                  />
                  {fieldErrors.username && (
                    <p className="mt-1 text-[11.5px] text-danger">{fieldErrors.username}</p>
                  )}
                </div>
                <div>
                  <label
                    htmlFor="reg-grade"
                    className="block text-[12px] font-semibold text-ink mb-1"
                  >
                    Khối lớp *
                  </label>
                  <select
                    id="reg-grade"
                    value={regForm.grade_level}
                    onChange={(e) => setRegForm({ ...regForm, grade_level: e.target.value })}
                    className="w-full px-2.5 py-2 rounded-lg border border-borderline text-[13.5px] bg-surface"
                  >
                    {GRADE_LEVELS.map((g) => (
                      <option key={g} value={g}>
                        Khối lớp {g}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div>
                <label htmlFor="reg-email" className="block text-[12px] font-semibold text-ink mb-1">
                  Địa chỉ Email *
                </label>
                <input
                  id="reg-email"
                  type="email"
                  required
                  placeholder="vanan.10a1@dnc.edu.vn"
                  value={regForm.email}
                  onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-borderline text-[13.5px]"
                />
                {fieldErrors.email && (
                  <p className="mt-1 text-[11.5px] text-danger">{fieldErrors.email}</p>
                )}
              </div>

              <div>
                <label
                  htmlFor="reg-password"
                  className="block text-[12px] font-semibold text-ink mb-1"
                >
                  Mật khẩu (tối thiểu 6 ký tự) *
                </label>
                <div className="relative">
                  <input
                    id="reg-password"
                    type={showPassword ? 'text' : 'password'}
                    required
                    value={regForm.password}
                    onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                    className="w-full pl-3 pr-10 py-2 rounded-lg border border-borderline text-[13.5px]"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((p) => !p)}
                    aria-label={showPassword ? 'Ẩn mật khẩu' : 'Hiện mật khẩu'}
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded text-ink-muted hover:text-ink"
                  >
                    {showPassword ? (
                      <EyeOff size={15} strokeWidth={1.75} />
                    ) : (
                      <Eye size={15} strokeWidth={1.75} />
                    )}
                  </button>
                </div>
                {fieldErrors.reg_password && (
                  <p className="mt-1 text-[11.5px] text-danger">{fieldErrors.reg_password}</p>
                )}
              </div>

              <button
                type="submit"
                disabled={loading}
                className="w-full bg-accent-solid hover:bg-accent-solidhover disabled:opacity-50 text-white font-semibold py-2.5 rounded-lg text-[13.5px] transition duration-150"
              >
                {loading ? 'Đang khởi tạo...' : 'Tạo tài khoản Học sinh'}
              </button>
            </form>
          )}
        </div>

        {/* Cụm Tài khoản kiểm thử nhanh ở chân cột phải */}
        <div className="w-full max-w-md mx-auto pt-4 border-t border-bordersubtle space-y-2.5">
          <div className="flex items-center justify-between text-[12px]">
            <span className="font-semibold text-ink-secondary">Tài khoản kiểm thử nhanh</span>
            <span className="text-ink-muted">
              Mật khẩu: <code className="font-mono font-semibold text-ink">123456</code>
            </span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {DEMO_ACCOUNTS.map((acc) => {
              const selected = mode === 'login' && identifier === acc.key;
              return (
                <button
                  type="button"
                  key={acc.key}
                  onClick={() => fillDemo(acc.key)}
                  className={`p-2.5 rounded-lg border text-left transition duration-150 ${
                    selected
                      ? 'bg-accent-soft border-accent ring-1 ring-accent'
                      : 'bg-subtle hover:bg-surface border-borderline'
                  }`}
                >
                  <div className="flex items-center justify-between gap-1">
                    <span className="text-[12px] font-bold text-ink">{acc.roleLabel}</span>
                    {selected && (
                      <CheckCircle2 size={13} strokeWidth={2} className="text-accent shrink-0" />
                    )}
                  </div>
                  <span className="text-[11px] font-mono text-ink-muted block truncate">
                    {acc.handle}
                  </span>
                </button>
              );
            })}
          </div>
        </div>
      </section>
    </div>
  );
}
