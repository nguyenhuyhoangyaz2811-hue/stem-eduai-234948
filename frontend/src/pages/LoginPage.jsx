import React from 'react';
import { Link } from 'react-router-dom';

export default function LoginPage() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-100 p-6">
      <div className="max-w-md w-full bg-white rounded-xl shadow-sm border border-slate-200 p-8">
        <span className="inline-block text-xs font-bold px-2.5 py-1 rounded-full bg-teal-50 text-[#0F766E] mb-3">ĐỀ TÀI 125 • STEM-EduAI</span>
        <h1 className="text-2xl font-bold text-[#1F4E79] mb-2">UI-01: Đăng nhập & Đăng ký (FR-01)</h1>
        <p className="text-sm text-slate-600 mb-6">Khung màn hình đăng nhập JWT / RBAC — triển khai chi tiết tại Sprint G3.1.</p>
        <Link to="/lessons/1/simulation" className="block w-full text-center bg-[#0F766E] text-white font-semibold py-2.5 rounded-lg">
          Vào không gian học STEM (Demo)
        </Link>
      </div>
    </div>
  );
}
