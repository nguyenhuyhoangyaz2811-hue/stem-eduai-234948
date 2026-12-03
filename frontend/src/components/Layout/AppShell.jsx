import React from 'react';
import { Link, useLocation } from 'react-router-dom';

const NAV_ITEMS = [
  { path: '/lessons/1/simulation', label: 'Phòng Mô phỏng STEM' },
  { path: '/quizzes/1/result-ai', label: 'Bài kiểm tra & AI Gợi ý' },
  { path: '/teacher/quizzes-master-detail', label: 'Quản lý Đề thi (Master–Detail)' },
  { path: '/teacher/dashboard', label: 'Dashboard & Báo cáo' },
  { path: '/admin/system', label: 'Quản trị Hệ thống (Admin)' },
];

export default function AppShell({ title, children }) {
  const { pathname } = useLocation();
  return (
    <div className="min-h-screen flex bg-slate-50">
      <aside className="w-60 bg-[#1F4E79] text-white flex flex-col p-4">
        <h1 className="text-xl font-bold tracking-tight">STEM-EduAI</h1>
        <p className="text-xs text-sky-200 mb-6">Hệ thống hỗ trợ học STEM</p>
        <nav className="flex-1 space-y-2">
          {NAV_ITEMS.map((item) => {
            const active = pathname === item.path;
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`block px-3 py-2.5 rounded-lg text-sm font-medium transition ${
                  active ? 'bg-[#0F766E] text-white' : 'text-slate-200 hover:bg-white/10'
                }`}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>
        <div className="pt-4 border-t border-white/15 text-xs text-sky-200">
          Nguyễn Huy Hoàng • 234948
        </div>
      </aside>
      <div className="flex-1 flex flex-col">
        <header className="h-14 bg-white border-b border-slate-200 px-6 flex items-center justify-between">
          <h2 className="text-lg font-bold text-[#1F4E79]">{title}</h2>
          <Link to="/login" className="text-xs font-semibold text-red-600 bg-red-50 px-3 py-1.5 rounded-md border border-red-200">
            Đăng xuất
          </Link>
        </header>
        <main className="p-6 flex-1">{children}</main>
      </div>
    </div>
  );
}
