import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { Menu, X } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

const NAV_ITEMS = [
  { path: '/curriculum', label: 'Danh mục & Bài học STEM', roles: ['STUDENT', 'TEACHER', 'ADMIN'] },
  { path: '/lessons/1/simulation', label: 'Phòng Mô phỏng Canvas', roles: ['STUDENT', 'TEACHER', 'ADMIN'] },
  { path: '/quizzes/1/result-ai', label: 'Bài kiểm tra & AI Gợi ý', roles: ['STUDENT', 'TEACHER'] },
  { path: '/teacher/quizzes-master-detail', label: 'Quản lý Đề thi (Master–Detail)', roles: ['TEACHER', 'ADMIN'] },
  { path: '/teacher/dashboard', label: 'Dashboard & Báo cáo', roles: ['TEACHER', 'ADMIN'] },
  { path: '/admin/system', label: 'Quản trị Hệ thống (Admin)', roles: ['ADMIN'] },
];

export default function AppShell({ title, children }) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const visibleNav = NAV_ITEMS.filter((item) => !user || item.roles.includes(user.role));

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Sidebar Desktop + Drawer Mobile (tự ẩn khi in A4) */}
      <aside
        className={`no-print fixed inset-y-0 left-0 z-40 w-64 bg-[#1F4E79] text-white flex flex-col p-4 transition-transform md:static md:translate-x-0 shrink-0 ${
          mobileOpen ? 'translate-x-0' : '-translate-x-full'
        }`}
      >
        <div className="flex items-center justify-between mb-1">
          <h1 className="text-xl font-bold tracking-tight">STEM-EduAI</h1>
          <button onClick={() => setMobileOpen(false)} className="md:hidden text-sky-200">
            <X size={20} />
          </button>
        </div>
        <p className="text-xs text-sky-200 mb-6">Phiên bản Beta • Đề tài 125</p>

        <nav className="flex-1 space-y-1.5">
          {visibleNav.map((item) => {
            const active = pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                onClick={() => setMobileOpen(false)}
                className={`block px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  active ? 'bg-[#0F766E] text-white shadow-sm' : 'text-slate-200 hover:bg-white/10'
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        {user && (
          <div className="pt-4 border-t border-white/15 text-xs space-y-0.5">
            <p className="font-semibold text-white">{user.full_name}</p>
            <p className="text-sky-200">Vai trò: {user.role}</p>
            <p className="text-sky-300/80">@{user.username}</p>
          </div>
        )}
      </aside>

      {mobileOpen && (
        <div
          onClick={() => setMobileOpen(false)}
          className="no-print fixed inset-0 bg-black/40 z-30 md:hidden"
        />
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="no-print h-14 bg-white border-b border-slate-200 px-4 md:px-6 flex items-center justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0">
            <button
              onClick={() => setMobileOpen(true)}
              className="md:hidden p-1.5 rounded-lg border border-slate-200 text-[#1F4E79]"
            >
              <Menu size={18} />
            </button>
            <h2 className="text-sm md:text-lg font-bold text-[#1F4E79] truncate">{title}</h2>
          </div>
          <button
            onClick={handleLogout}
            className="shrink-0 text-xs font-semibold text-red-600 bg-red-50 hover:bg-red-100 px-3 py-1.5 rounded-md border border-red-200"
          >
            Đăng xuất
          </button>
        </header>
        <main className="p-4 md:p-6 flex-1">{children}</main>
      </div>
    </div>
  );
}
