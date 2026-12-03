import React from 'react';
import { Navigate } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext';

export default function ProtectedRoute({ allowedRoles, children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;
  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 p-6">
        <div className="max-w-md bg-white border border-red-200 rounded-xl p-6 text-center shadow-sm">
          <h2 className="text-lg font-bold text-red-600 mb-2">HTTP 403 — Không đủ quyền truy cập</h2>
          <p className="text-sm text-slate-600 mb-4">
            Vai trò hiện tại <b>{user.role}</b> không được phép vào phân hệ này.
          </p>
          <a href="/curriculum" className="inline-block bg-[#1F4E79] text-white text-sm font-semibold px-4 py-2 rounded-lg">
            Quay về trang Học liệu STEM
          </a>
        </div>
      </div>
    );
  }
  return children;
}
