import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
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

  const visibleNav = NAV_ITEMS.filter((item) => !user || item.roles.includes(user.role));

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-64 bg-[#1F4E79] text-white flex flex-col p-4 shrink-0">
        <h1 className="text-xl font-bold tracking-tight">STEM-EduAI</h1>
        <p className="text-xs text-sky-200 mb-6">Hệ thống hỗ trợ học STEM</p>
        <nav className="flex-1 space-y-1.5">
          {visibleNav.map((item) => {
            const active = pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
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

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-14 bg-white border-b border-slate-200 px-6 flex items-center justify-between">
          <h2 className="text-base md:text-lg font-bold text-[#1F4E79] truncate">{title}</h2>
          <button
            onClick={handleLogout}
            className="text-xs font-semibold text-red-600 bg-red-50 hover:bg-red-100 px-3 py-1.5 rounded-md border border-red-200"
          >
            Đăng xuất
          </button>
        </header>
        <main className="p-6 flex-1">{children}</main>
      </div>
    </div>
  );
}
