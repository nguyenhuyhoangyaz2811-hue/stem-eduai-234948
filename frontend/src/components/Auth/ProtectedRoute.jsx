import React from 'react';
import { Link, Navigate } from 'react-router-dom';
import { ShieldAlert } from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export default function ProtectedRoute({ allowedRoles, children }) {
  const { user } = useAuth();
  if (!user) return <Navigate to="/login" replace />;

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    const fallbackPath = user.role === 'STUDENT' ? '/student/home' : '/curriculum';
    return (
      <div className="min-h-screen flex items-center justify-center bg-canvas p-6">
        <div className="max-w-md w-full bg-surface border border-borderline rounded-lg p-6 space-y-4">
          <div className="flex items-center gap-2.5 text-danger">
            <ShieldAlert size={20} strokeWidth={1.75} />
            <h2 className="font-heading text-[18px] font-bold">
              HTTP 403 — Không đủ quyền truy cập
            </h2>
          </div>
          <p className="text-[14px] text-ink-secondary">
            Tài khoản hiện tại có vai trò <b>{user.role}</b>, không nằm trong nhóm được phép mở phân hệ này.
          </p>
          <Link
            to={fallbackPath}
            className="inline-flex items-center justify-center bg-primary-solid hover:bg-primary-solidhover text-white text-[13px] font-semibold px-4 py-2 rounded-lg transition duration-150"
          >
            Quay về trang làm việc chính
          </Link>
        </div>
      </div>
    );
  }
  return children;
}
