import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const SUBJECT_CARDS = [
  { code: 'S • Khoa học', desc: 'Vật lý ném xiên, Hóa học phản ứng', border: 'border-sky-400' },
  { code: 'T • Công nghệ', desc: 'Thuật toán sắp xếp & Tư duy số', border: 'border-emerald-400' },
  { code: 'E • Kỹ thuật', desc: 'Mạch điện số & Cổng AND/OR/XOR', border: 'border-amber-400' },
  { code: 'M • Toán học', desc: 'Biến thiên Parabol & Lượng giác', border: 'border-purple-400' },
];

export default function LoginPage() {
  const navigate = useNavigate();
  const { login, register } = useAuth();
  const [mode, setMode] = useState('login');
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const [identifier, setIdentifier] = useState('hs_nhu');
  const [password, setPassword] = useState('123456');
  const [regForm, setRegForm] = useState({
    username: '', email: '', password: '', full_name: '', grade_level: 10,
  });

  const redirectByRole = (role) => {
    if (role === 'ADMIN') navigate('/admin/system');
    else navigate('/curriculum');
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const loggedUser = await login(identifier, password);
      redirectByRole(loggedUser.role);
    } catch (err) {
      setError(err.response?.data?.detail || 'Không thể kết nối máy chủ Backend (port 8000).');
    } finally {
      setLoading(false);
    }
  };

  const handleRegister = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      const createdUser = await register({ ...regForm, grade_level: Number(regForm.grade_level) });
      redirectByRole(createdUser.role);
    } catch (err) {
      setError(err.response?.data?.detail || 'Đăng ký thất bại, kiểm tra lại thông tin.');
    } finally {
      setLoading(false);
    }
  };

  const fillDemo = (userKey) => {
    setMode('login');
    setIdentifier(userKey);
    setPassword('123456');
    setError('');
  };

  return (
    <div className="min-h-screen bg-slate-100 flex items-center justify-center p-4">
      <div className="max-w-5xl w-full bg-white rounded-2xl shadow-lg overflow-hidden grid grid-cols-1 md:grid-cols-2 border border-slate-200">
        {/* Cột trái thương hiệu STEM-EduAI */}
        <div className="bg-[#1F4E79] text-white p-8 md:p-10 flex flex-col justify-between">
          <div>
            <span className="inline-block bg-[#0F766E] text-xs font-bold px-3 py-1 rounded-full mb-4">
              ĐỀ TÀI 125 • CNTT
            </span>
            <h1 className="text-3xl font-bold mb-2">STEM-EduAI</h1>
            <p className="text-lg text-sky-100 font-medium mb-4">Nền tảng Học STEM Thông minh</p>
            <p className="text-sm text-sky-200 leading-relaxed mb-8">
              Tích hợp Phòng thí nghiệm mô phỏng HTML5 Canvas, Kiểm tra chấm điểm tự động & Trí tuệ nhân tạo gợi ý lộ trình bài tập cá nhân hóa.
            </p>
            <div className="grid grid-cols-2 gap-3">
              {SUBJECT_CARDS.map((card) => (
                <div key={card.code} className={`bg-white/5 border ${card.border} rounded-xl p-3`}>
                  <p className="text-sm font-bold">{card.code}</p>
                  <p className="text-xs text-sky-200 mt-1">{card.desc}</p>
                </div>
              ))}
            </div>
          </div>
          <p className="text-xs text-sky-300 mt-8">
            Trường Đại học Nam Cần Thơ • Xác thực JWT Token (24h) & Mã hóa mật khẩu bcrypt
          </p>
        </div>

        {/* Cột phải Form Đăng nhập / Đăng ký */}
        <div className="p-8 md:p-10">
          <div className="grid grid-cols-2 gap-2 mb-6 bg-slate-100 p-1 rounded-xl">
            <button
              type="button"
              onClick={() => { setMode('login'); setError(''); }}
              className={`py-2 text-sm font-semibold rounded-lg transition ${
                mode === 'login' ? 'bg-[#1F4E79] text-white' : 'text-slate-600'
              }`}
            >
              Đăng nhập
            </button>
            <button
              type="button"
              onClick={() => { setMode('register'); setError(''); }}
              className={`py-2 text-sm font-semibold rounded-lg transition ${
                mode === 'register' ? 'bg-[#1F4E79] text-white' : 'text-slate-600'
              }`}
            >
              Đăng ký Học sinh
            </button>
          </div>

          {error && (
            <div className="mb-4 p-3 rounded-lg bg-red-50 border border-red-200 text-xs font-medium text-red-700">
              {error}
            </div>
          )}

          {mode === 'login' ? (
            <form onSubmit={handleLogin} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Email hoặc Tên đăng nhập *</label>
                <input
                  value={identifier}
                  onChange={(e) => setIdentifier(e.target.value)}
                  required
                  className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:ring-2 focus:ring-[#0F766E] outline-none"
                  placeholder="hs_nhu hoặc email..."
                />
              </div>
              <div>
                <label className="block text-xs font-semibold text-slate-700 mb-1">Mật khẩu (bcrypt) *</label>
                <input
                  type="password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  className="w-full px-3.5 py-2.5 rounded-lg border border-slate-300 text-sm focus:ring-2 focus:ring-[#0F766E] outline-none"
                />
              </div>
              <button
                disabled={loading}
                className="w-full bg-[#0F766E] hover:bg-teal-800 text-white font-semibold py-2.5 rounded-lg text-sm transition"
              >
                {loading ? 'Đang xác thực...' : 'ĐĂNG NHẬP HỆ THỐNG'}
              </button>

              <div className="pt-4 border-t border-slate-200">
                <p className="text-xs font-semibold text-slate-500 mb-2">
                  Tài khoản Demo phân quyền nhanh (mật khẩu mặc định: 123456):
                </p>
                <div className="grid grid-cols-3 gap-2">
                  <button type="button" onClick={() => fillDemo('hs_nhu')} className="text-xs py-2 rounded-lg border border-[#1F4E79] text-[#1F4E79] font-semibold hover:bg-sky-50">
                    Học sinh
                  </button>
                  <button type="button" onClick={() => fillDemo('gv_phuc')} className="text-xs py-2 rounded-lg border border-[#0F766E] text-[#0F766E] font-semibold hover:bg-teal-50">
                    Giáo viên
                  </button>
                  <button type="button" onClick={() => fillDemo('admin_hoang')} className="text-xs py-2 rounded-lg border border-[#B45309] text-[#B45309] font-semibold hover:bg-amber-50">
                    Quản trị
                  </button>
                </div>
              </div>
            </form>
          ) : (
            <form onSubmit={handleRegister} className="space-y-3">
              <input
                placeholder="Họ và tên *"
                required
                value={regForm.full_name}
                onChange={(e) => setRegForm({ ...regForm, full_name: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
              <div className="grid grid-cols-2 gap-2">
                <input
                  placeholder="Tên đăng nhập *"
                  required
                  value={regForm.username}
                  onChange={(e) => setRegForm({ ...regForm, username: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                />
                <select
                  value={regForm.grade_level}
                  onChange={(e) => setRegForm({ ...regForm, grade_level: e.target.value })}
                  className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
                >
                  {[6, 7, 8, 9, 10, 11, 12].map((g) => (
                    <option key={g} value={g}>Khối lớp {g}</option>
                  ))}
                </select>
              </div>
              <input
                type="email"
                placeholder="Email *"
                required
                value={regForm.email}
                onChange={(e) => setRegForm({ ...regForm, email: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
              <input
                type="password"
                placeholder="Mật khẩu (>= 6 ký tự) *"
                required
                minLength={6}
                value={regForm.password}
                onChange={(e) => setRegForm({ ...regForm, password: e.target.value })}
                className="w-full px-3 py-2 rounded-lg border border-slate-300 text-sm"
              />
              <button
                disabled={loading}
                className="w-full bg-[#0F766E] hover:bg-teal-800 text-white font-semibold py-2.5 rounded-lg text-sm"
              >
                {loading ? 'Đang tạo tài khoản...' : 'TẠO TÀI KHOẢN HỌC SINH'}
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}
