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
  ShieldCheck,
} from 'lucide-react';
import LoginPreviewCanvas from '../components/Auth/LoginPreviewCanvas';
import DisciplineArt from '../components/UI/DisciplineArt';
import StemMascot from '../components/UI/StemMascot';
import ThemeToggle from '../components/UI/ThemeToggle';
import { DISCIPLINE_META, GRADE_LEVELS } from '../constants/stemConstants';
import { useAuth } from '../context/AuthContext';

const DEMO_ACCOUNTS = [
  { key: 'hs_nhu', roleLabel: 'Học sinh', handle: 'hs_nhu • Lớp 8' },
  { key: 'gv_phuc', roleLabel: 'Giáo viên', handle: 'gv_phuc • STEM' },
  { key: 'admin_hoang', roleLabel: 'Quản trị', handle: 'admin_hoang' },
];

const DISCIPLINE_LIST = Object.values(DISCIPLINE_META);

export default function LoginPage() {
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const [mode, setMode] = useState('login');
  const [identifier, setIdentifier] = useState('hs_nhu');
  const [password, setPassword] = useState('123456');
  const [showPwd, setShowPwd] = useState(false);

  const [regUsername, setRegUsername] = useState('');
  const [regEmail, setRegEmail] = useState('');
  const [regFullName, setRegFullName] = useState('');
  const [regGrade, setRegGrade] = useState(10);
  const [regPassword, setRegPassword] = useState('');

  const [loading, setLoading] = useState(false);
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
                STEM-EduAI V7.1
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
                Học STEM, Lập trình và Tiếng Anh sinh động cùng trợ lý Bíp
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
            {DISCIPLINE_LIST.map((d) => (
              <div
                key={d.code}
                className="card-tactile px-3 py-2 flex items-center gap-2.5"
              >
                <span className={`w-8 h-8 rounded-[10px] ${d.softBg} flex items-center justify-center shrink-0`}>
                  <DisciplineArt code={d.code} color={d.color} size={22} />
                </span>
                <div className="min-w-0">
                  <p className="font-heading text-[12.5px] font-extrabold text-ink truncate">
                    {d.shortName}
                  </p>
                  <p className="text-[10.5px] font-mono text-ink-muted">{d.subjectCode}</p>
                </div>
              </div>
            ))}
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
          <div className="grid grid-cols-2 gap-1.5 p-1 bg-subtle border border-borderline rounded-[10px]">
            <button
              type="button"
              onClick={() => {
                setMode('login');
                setError('');
              }}
              className={`py-2 rounded-lg text-[13px] font-semibold transition duration-150 ${
                mode === 'login' ? 'bg-surface text-ink shadow-sm' : 'text-ink-secondary hover:text-ink'
              }`}
            >
              Đăng nhập
            </button>
            <button
              type="button"
              onClick={() => {
                setMode('register');
                setError('');
              }}
              className={`py-2 rounded-lg text-[13px] font-semibold transition duration-150 ${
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
                    className="absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded text-ink-muted hover:text-ink"
                  >
                    {showPwd ? <EyeOff size={16} /> : <Eye size={16} />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={loading}
                className="btn-tactile-primary w-full py-2.5 text-[14.5px]"
              >
                <span>{loading ? 'Đang xác thực...' : 'Vào không gian học tập'}</span>
                <ArrowRight size={16} strokeWidth={2.2} />
              </button>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-3">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div className="space-y-1">
                  <label className="block text-[12px] font-semibold text-ink">Tên đăng nhập</label>
                  <input
                    type="text"
                    required
                    minLength={3}
                    value={regUsername}
                    onChange={(e) => setRegUsername(e.target.value)}
                    placeholder="hs_minh10"
                    className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                  />
                </div>
                <div className="space-y-1">
                  <label className="block text-[12px] font-semibold text-ink">Khối lớp</label>
                  <select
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
                <label className="block text-[12px] font-semibold text-ink">Họ và tên</label>
                <input
                  type="text"
                  required
                  value={regFullName}
                  onChange={(e) => setRegFullName(e.target.value)}
                  placeholder="Nguyễn Minh Khôi"
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                />
              </div>

              <div className="space-y-1">
                <label className="block text-[12px] font-semibold text-ink">Email</label>
                <input
                  type="email"
                  required
                  value={regEmail}
                  onChange={(e) => setRegEmail(e.target.value)}
                  placeholder="khoi@stem.edu.vn"
                  className="w-full px-3 py-2 rounded-[10px] border border-borderline text-[13.5px]"
                />
              </div>

              <div className="space-y-1">
                <label className="block text-[12px] font-semibold text-ink">Mật khẩu (tối thiểu 6 ký tự)</label>
                <input
                  type="password"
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

        {/* Chọn nhanh tài khoản demo */}
        <div className="w-full max-w-md mx-auto pt-4 border-t-2 border-bordersubtle space-y-2.5">
          <div className="flex items-center justify-between text-[11.5px] text-ink-muted">
            <span className="font-heading font-extrabold">Tài khoản trải nghiệm nhanh</span>
            <span className="font-mono">Mật khẩu: 123456</span>
          </div>
          <div className="grid grid-cols-3 gap-2">
            {DEMO_ACCOUNTS.map((acc) => {
              const selected = mode === 'login' && identifier === acc.key;
              return (
                <button
                  type="button"
                  key={acc.key}
                  onClick={() => fillDemo(acc.key)}
                  className={`choice-tactile p-2.5 text-left ${selected ? 'choice-tactile-selected' : ''}`}
                >
                  <div className="flex items-center justify-between gap-1">
                    <span className="font-heading text-[12px] font-extrabold text-ink">{acc.roleLabel}</span>
                    {selected && <CheckCircle2 size={13.5} className="text-primary shrink-0" />}
                  </div>
                  <span className="text-[10.5px] font-mono text-ink-muted block truncate">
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
